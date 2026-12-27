"""isile 1.13.0: link between the panel and the Isile Panel Android app.

Everything about the app lives in this file: the key files, the linked apps, the end-to-end encrypted channel and the terminal.

Master switch
  The whole feature is OFF by default. While it is off every /app/v1/* address answers exactly like an address that does not exist
  (a plain 404), no terminal is alive and no app session is accepted: the panel behaves as it did before this section existed.
  Turning it on needs the admin password (and the 2FA code when 2FA is on) and can be limited in time (it switches itself off).
  Emergency switch from the server terminal:  /opt/vpnpanel/venv/bin/python /opt/vpnpanel/panel/app.py applink-off

Key file (*.isilekey, JSON, downloaded from the panel)
  {"isile":1,"id":<key id>,"key":<32 random bytes, base64url>,"url":<panel address>,"name":..,"ss":<self-signed TLS>,"exp":..,"term":..}
  The key never travels: it is only used to derive an AES-256-GCM key (HKDF-SHA256).

Linking  POST /app/v1/link   {"k":<key id>,"n":<nonce>,"c":<AES-GCM(ek, {ts,user,hwid,dev})>}
  A request that decrypts proves the app owns the key file. The panel then checks the admin account name, the HWID (device id, stable
  across reinstalls) and the device limit of the key, and answers (encrypted with ek) with a session id and a random session key.
Session  POST /app/v1/s      {"s":<session id>,"n":..,"c":<AES-GCM(session key, {ts,op,...})>}
  Every request and every answer is encrypted and authenticated with the session key (so it is safe even over plain HTTP), with a
  timestamp window and a replay cache. Operations: ping, api (the panel's own /api/* endpoints), term.* (a root shell on a PTY).
"""
import re,os,json,time,hmac,base64,secrets,threading,subprocess,pty,select,fcntl,termios,struct,signal
from flask import request,jsonify,Response
from werkzeug.exceptions import NotFound,MethodNotAllowed
from werkzeug.routing import RequestRedirect
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

A=None
class _NS:
    def __init__(s,g):
        s.__dict__["_g"]=g
    def __getattr__(s,k):
        try:
            return s._g[k]
        except KeyError:
            raise AttributeError(k)
KID_RE=re.compile(r"^[0-9a-f]{10}$")
HWID_RE=re.compile(r"^[0-9a-f]{32}$")
SID_RE=re.compile(r"^[0-9a-f]{32}$")
SESSION_TTL=6*3600
SKEW=300
ONLINE_S=90
TERM_MAX=4
TERM_PER_APP=2
TERM_BUF=262144
TERM_IDLE=120
DENY_PREFIX=("/api/applink","/api/logout","/api/password","/api/2fa","/api/hwid","/api/public","/api/system/uninstall","/api/system/reset","/api/panel-domain","/api/panel-port")
SEEN={}          # nonce -> expiry (replay cache)
SEEN_LOCK=threading.Lock()
TERMS={}         # terminal id -> Term
TLOCK=threading.Lock()
LASTSAVE={}      # app id -> last time `last` was written

# ---------------------------------------------------------------- storage
def init_tables():
    c=A.db()
    try:
        c.executescript("""CREATE TABLE IF NOT EXISTS applink_keys(id TEXT PRIMARY KEY,label TEXT NOT NULL DEFAULT '',secret TEXT NOT NULL,created INTEGER NOT NULL,expires INTEGER NOT NULL DEFAULT 0,max_dev INTEGER NOT NULL DEFAULT 1,term INTEGER NOT NULL DEFAULT 0,strict INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL DEFAULT 'active',last INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS applink_apps(id TEXT PRIMARY KEY,kid TEXT NOT NULL,hwid TEXT NOT NULL,name TEXT NOT NULL DEFAULT '',model TEXT NOT NULL DEFAULT '',os TEXT NOT NULL DEFAULT '',appver TEXT NOT NULL DEFAULT '',ip TEXT NOT NULL DEFAULT '',created INTEGER NOT NULL,last INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL DEFAULT 'ok',sid TEXT NOT NULL DEFAULT '',skey TEXT NOT NULL DEFAULT '',sexp INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS applink_apps_kid ON applink_apps(kid);
CREATE INDEX IF NOT EXISTS applink_apps_sid ON applink_apps(sid);""")
        try:
            c.execute("ALTER TABLE applink_keys ADD COLUMN caps TEXT")
        except Exception:
            pass
        c.commit()
    finally:
        c.close()
def wipe():
    """Used by the system reset: forget every key, app and setting of this feature."""
    kill_terms()
    c=A.db()
    try:
        c.execute("DELETE FROM applink_keys")
        c.execute("DELETE FROM applink_apps")
        c.execute("DELETE FROM settings WHERE k IN ('applink_on','applink_until')")
        c.commit()
    finally:
        c.close()
def on():
    if A.get("applink_on","0")!="1":
        return False
    try:
        u=int(A.get("applink_until","0") or 0)
    except ValueError:
        u=0
    if u and time.time()>=u:
        set_on(False)
        return False
    return True
def set_on(v,hours=0):
    A.puts({"applink_on":"1" if v else "0","applink_until":str(int(time.time()+hours*3600)) if v and hours else "0"})
    if not v:
        kill_terms()
        with SEEN_LOCK:
            SEEN.clear()
        c=A.db()
        try:
            c.execute("UPDATE applink_apps SET sid='',skey='',sexp=0")
            c.commit()
        finally:
            c.close()
def b64(x):
    return base64.b64encode(x).decode()
def unb64(x):
    return base64.b64decode(x,validate=True)
def b64u(x):
    return base64.urlsafe_b64encode(x).decode().rstrip("=")
def unb64u(x):
    return base64.urlsafe_b64decode(x+"="*(-len(x)%4))
def link_key(secret):
    return HKDF(algorithm=hashes.SHA256(),length=32,salt=None,info=b"isile-link-v1").derive(unb64u(secret))
def seal(k,aad,obj):
    n=os.urandom(12)
    return {"n":b64(n),"c":b64(AESGCM(k).encrypt(n,json.dumps(obj,separators=(",",":")).encode(),aad))}
def unseal(k,aad,d):
    n=unb64(str(d.get("n","")))
    if len(n)!=12:
        raise ValueError("nonce")
    o=json.loads(AESGCM(k).decrypt(n,unb64(str(d.get("c",""))),aad))
    if not isinstance(o,dict):
        raise ValueError("shape")
    return o,str(d.get("n"))
def fresh(ts,nonce):
    """Timestamp window and replay cache. True when the message is new."""
    now=time.time()
    try:
        if abs(now-float(ts))>SKEW:
            return False
    except (TypeError,ValueError):
        return False
    with SEEN_LOCK:
        if len(SEEN)>20000:
            for k in [k for k,v in SEEN.items() if v<now]:
                SEEN.pop(k,None)
            if len(SEEN)>20000:
                SEEN.clear()
        if nonce in SEEN:
            return False
        SEEN[nonce]=now+2*SKEW
    return True
def deny(status=403):
    time.sleep(0.25)
    return jsonify(e="denied"),status
def base_url():
    u=A.page_url("")
    u=u[:-1] if u.endswith("/") else u
    if "//:" in u or u.split("//",1)[-1].startswith(":"):
        u=request.host_url.rstrip("/")
    return u
def key_row(kid):
    if not KID_RE.fullmatch(str(kid or "")):
        return None
    c=A.db()
    try:
        return c.execute("SELECT * FROM applink_keys WHERE id=?",(kid,)).fetchone()
    finally:
        c.close()
def key_ok(k):
    return bool(k and k["state"]=="active" and (not k["expires"] or k["expires"]>time.time()))
# ---------------------------------------------------------------- public: link
def link():
    ip=A.client_ip()
    fk="app:"+ip
    if A.blocked(fk):
        return jsonify(e="too_many"),429
    d=request.get_json(silent=True)
    if not isinstance(d,dict):
        return deny(400)
    kid=str(d.get("k",""))
    k=key_row(kid)
    if not key_ok(k):
        A.fail(fk)
        return deny()
    aad=b"link|"+kid.encode()
    ek=link_key(k["secret"])
    try:
        p,nonce=unseal(ek,aad,d)
    except Exception:
        A.fail(fk)
        return deny()
    def reply(o):
        return jsonify(seal(ek,b"linkr|"+kid.encode(),o))
    if not fresh(p.get("ts"),nonce):
        return reply({"e":"clock","now":int(time.time())})
    user=str(p.get("user",""))
    hwid=str(p.get("hwid","")).lower()
    if not HWID_RE.fullmatch(hwid):
        return reply({"e":"bad_hwid"})
    if not hmac.compare_digest(user.encode(),A.get("admin_user","").encode()):
        A.fail(fk)
        A.audit("applink-bad-user",kid)
        return reply({"e":"bad_user"})
    dev=p.get("dev") if isinstance(p.get("dev"),dict) else {}
    cl=lambda v,n:re.sub(r"[\x00-\x1f\x7f<>]"," ",str(v or ""))[:n]
    now=int(time.time())
    sid=secrets.token_hex(16)
    skey=b64(os.urandom(32))
    with A.LOCK:
        c=A.db()
        try:
            r=c.execute("SELECT * FROM applink_apps WHERE kid=? AND hwid=?",(kid,hwid)).fetchone()
            if not r:
                if k["strict"]:
                    A.audit("applink-not-allowed",kid)
                    return reply({"e":"not_allowed"})
                n=c.execute("SELECT COUNT(*) n FROM applink_apps WHERE kid=?",(kid,)).fetchone()["n"]
                if n>=k["max_dev"]:
                    A.audit("applink-device-limit",kid)
                    return reply({"e":"device_limit"})
                aid=secrets.token_hex(5)
                c.execute("INSERT INTO applink_apps(id,kid,hwid,name,model,os,appver,ip,created,last,state,sid,skey,sexp) VALUES(?,?,?,?,?,?,?,?,?,?,'ok',?,?,?)",(aid,kid,hwid,cl(dev.get("name"),40),cl(dev.get("model"),60),cl(dev.get("os"),30),cl(dev.get("ver"),20),ip[:45],now,now,sid,skey,now+SESSION_TTL))
                A.audit("applink-new-app",kid+" "+hwid[:8])
            else:
                aid=r["id"]
                c.execute("UPDATE applink_apps SET name=CASE WHEN ?!='' THEN ? ELSE name END,model=?,os=?,appver=?,ip=?,last=?,state='ok',sid=?,skey=?,sexp=? WHERE id=?",(cl(dev.get("name"),40),cl(dev.get("name"),40),cl(dev.get("model"),60),cl(dev.get("os"),30),cl(dev.get("ver"),20),ip[:45],now,sid,skey,now+SESSION_TTL,aid))
                A.audit("applink-relink",kid+" "+hwid[:8])
            c.execute("UPDATE applink_keys SET last=? WHERE id=?",(now,kid))
            c.commit()
        finally:
            c.close()
    A.FAILS.pop(fk,None)
    return reply({"ok":1,"sid":sid,"skey":skey,"ttl":SESSION_TTL,"now":now,"app":aid,"panel":{"version":A.VERSION,"host":A.host(),"user":A.get("admin_user",""),"term":bool(k["term"]),"caps":sorted(caps_of(k)),"tls":A.panel_https()}})
# ---------------------------------------------------------------- terminal
class Term:
    def __init__(s,tid,aid,cols,rows):
        s.id=tid
        s.aid=aid
        s.buf=bytearray()
        s.base=0
        s.closed=False
        s.last=time.time()
        s.cv=threading.Condition()
        m,sl=pty.openpty()
        s.fd=m
        s.size(cols,rows,sl)
        env={"TERM":"xterm-256color","LANG":"C.UTF-8","HOME":"/root","USER":"root","LOGNAME":"root","PATH":"/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin","SHELL":"/bin/bash","COLORTERM":"truecolor"}
        sh="/bin/bash" if os.path.exists("/bin/bash") else "/bin/sh"
        try:
            s.proc=subprocess.Popen([sh,"-l"],stdin=sl,stdout=sl,stderr=sl,env=env,cwd="/root" if os.path.isdir("/root") else "/",start_new_session=True,close_fds=True,preexec_fn=lambda:fcntl.ioctl(0,termios.TIOCSCTTY,0))
        finally:
            os.close(sl)
        threading.Thread(target=s.reader,daemon=True).start()
    def size(s,cols,rows,fd=None):
        try:
            fcntl.ioctl(fd if fd is not None else s.fd,termios.TIOCSWINSZ,struct.pack("HHHH",rows,cols,0,0))
        except OSError:
            pass
    def reader(s):
        while True:
            try:
                r,_,_=select.select([s.fd],[],[],1.0)
                if not r:
                    if s.proc.poll() is not None:
                        break
                    continue
                d=os.read(s.fd,8192)
                if not d:
                    break
            except OSError:
                break
            with s.cv:
                s.buf+=d
                if len(s.buf)>TERM_BUF:
                    cut=len(s.buf)-TERM_BUF
                    del s.buf[:cut]
                    s.base+=cut
                s.cv.notify_all()
        with s.cv:
            s.closed=True
            s.cv.notify_all()
    def read(s,off,wait):
        s.last=time.time()
        end=time.time()+wait
        with s.cv:
            while True:
                tot=s.base+len(s.buf)
                if off<s.base:
                    off=s.base
                if tot>off or s.closed:
                    break
                left=end-time.time()
                if left<=0:
                    break
                s.cv.wait(left)
            tot=s.base+len(s.buf)
            data=bytes(s.buf[off-s.base:]) if tot>off else b""
            return data,s.base+len(s.buf),s.closed
    def write(s,d):
        s.last=time.time()
        try:
            while d:
                n=os.write(s.fd,d)
                d=d[n:]
        except OSError:
            pass
    def kill(s):
        try:
            os.killpg(s.proc.pid,signal.SIGHUP)
        except (OSError,ProcessLookupError):
            pass
        try:
            s.proc.kill()
        except OSError:
            pass
        try:
            s.proc.wait(timeout=2)
        except Exception:
            pass
        try:
            os.close(s.fd)
        except OSError:
            pass
        s.closed=True
def kill_terms(aid=None):
    with TLOCK:
        ts=[TERMS.pop(i) for i in [i for i,t in TERMS.items() if aid is None or t.aid==aid]]
    for t in ts:
        t.kill()
def app_ids_of(kid):
    c=A.db()
    try:
        return {r["id"] for r in c.execute("SELECT id FROM applink_apps WHERE kid=?",(kid,))}
    finally:
        c.close()
def kill_key_terms(kid):
    ids=app_ids_of(kid)
    with TLOCK:
        ts=[TERMS.pop(i) for i in [i for i,t in TERMS.items() if t.aid in ids]]
    for t in ts:
        t.kill()
def reaper():
    while True:
        time.sleep(15)
        try:
            if not on():
                kill_terms()
            now=time.time()
            with TLOCK:
                ts=[TERMS.pop(i) for i in [i for i,t in TERMS.items() if now-t.last>TERM_IDLE or (t.closed and now-t.last>20)]]
            for t in ts:
                t.kill()
        except Exception:
            pass
def term_get(tid,aid):
    with TLOCK:
        t=TERMS.get(str(tid))
    return t if t and t.aid==aid else None
def op_term(op,p,app,k):
    if not k["term"]:
        return {"e":"forbidden"}
    aid=app["id"]
    if op=="term.open":
        try:
            cols=max(20,min(300,int(p.get("cols",80))))
            rows=max(5,min(120,int(p.get("rows",24))))
        except (TypeError,ValueError):
            return {"e":"bad_values"}
        with TLOCK:
            # a terminal nobody has polled for 20 s is an orphan (its app closed it while the open request was still in flight): reclaim it before refusing
            now=time.time()
            full=len(TERMS)>=TERM_MAX or sum(1 for t in TERMS.values() if t.aid==aid)>=TERM_PER_APP
            dead=[TERMS.pop(i) for i in [i for i,t in TERMS.items() if now-t.last>20 and (t.aid==aid or full)]] if full else []
            mine=sum(1 for t in TERMS.values() if t.aid==aid)
            over=len(TERMS)>=TERM_MAX or mine>=TERM_PER_APP
            tid=secrets.token_hex(8)
        for t in dead:
            t.kill()
        if over:
            return {"e":"term_limit"}
        try:
            t=Term(tid,aid,cols,rows)
        except Exception as e:
            return {"e":"system","detail":str(e)[:120]}
        with TLOCK:
            TERMS[tid]=t
        A.audit("applink-term-open",aid)
        return {"ok":1,"id":tid}
    t=term_get(p.get("id"),aid)
    if not t:
        return {"e":"not_found"}
    if op=="term.out":
        try:
            off=max(0,int(p.get("off",0)))
            wait=max(0.0,min(8.0,float(p.get("wait",0))))
        except (TypeError,ValueError):
            return {"e":"bad_values"}
        data,no,closed=t.read(off,wait)
        return {"ok":1,"d":b64(data),"off":no,"closed":closed}
    if op=="term.in":
        try:
            d=unb64(str(p.get("d","")))
        except Exception:
            return {"e":"bad_values"}
        t.write(d[:65536])
        return {"ok":1}
    if op=="term.size":
        try:
            t.size(max(20,min(300,int(p.get("cols")))),max(5,min(120,int(p.get("rows")))))
        except (TypeError,ValueError):
            return {"e":"bad_values"}
        return {"ok":1}
    if op=="term.close":
        with TLOCK:
            TERMS.pop(t.id,None)
        t.kill()
        return {"ok":1}
    return {"e":"bad_op"}
# ---------------------------------------------------------------- api proxy
# What a key may do besides the basics. "term" (terminal) is a column of its own; a new key starts with only "write" ticked.
CAPS=("write","logs","settings","domain","system","comps","nodes","api","bot","sec","host")
def caps_of(k):
    try:
        v=k["caps"]
    except (IndexError,KeyError,TypeError):
        v=None
    if v is None:
        return {x for x in CAPS if x not in ("sec","host")}      # keys made before capabilities existed keep what they could do (not the security area, not hosting)
    return {x for x in str(v).split(",") if x in CAPS}
def caps_clean(v):
    if not isinstance(v,(list,tuple)):
        return ""
    return ",".join(x for x in CAPS if x in set(map(str,v)))
def need_caps(only,m,body):
    seg=only.split("/")[2]
    if seg=="tgbot":
        return {"bot"}
    if seg=="apicfg":
        return {"api"}
    if seg=="nodes":
        return {"nodes"}
    if seg=="logs":
        return {"logs"}
    if seg=="sessions":
        return {"sec"}
    if seg=="hosting":
        return {"host"}
    if seg in ("components","vaydns","slowdns"):
        return set() if m=="GET" else {"comps"}
    if seg=="domain":
        return set() if m=="GET" else {"domain"}
    if seg=="system":
        return set() if m=="GET" else {"system"}
    if seg=="accounts":
        return set() if m=="GET" else {"write"}
    if seg=="settings":
        if m=="GET":
            return set()
        return {"sec"} if isinstance(body,dict) and "sess_mode" in body else {"settings"}
    return set()
# The app may reach only these areas of the panel's API (an allow-list, so a route added in the future is closed to the app until it is listed here).
ALLOW_AREA=("stats","settings","logs","domain","system","components","vaydns","slowdns","accounts","apicfg","tgbot","nodes","sessions","hosting")
def op_api(p,k):
    m=str(p.get("m","GET")).upper()
    path=str(p.get("p",""))
    if m not in ("GET","POST","PATCH","PUT","DELETE") or not path.startswith("/api/") or len(path)>400 or ".." in path:
        return {"e":"bad_values"}
    only=path.split("?",1)[0]
    parts=only.split("/")
    if len(parts)<3 or parts[2] not in ALLOW_AREA or any(only==x or only.startswith(x+"/") for x in DENY_PREFIX):
        return {"e":"forbidden"}
    try:
        ep,args=A.app.url_map.bind("localhost").match(only,method=m)
    except (NotFound,MethodNotAllowed,RequestRedirect):
        return {"e":"not_found","s":404}
    view=A.app.view_functions.get(ep)
    f=getattr(view,"__wrapped__",None)   # only routes protected by @auth are reachable
    if f is None:
        return {"e":"forbidden"}
    body=p.get("b")
    miss=need_caps(only,m,body)-caps_of(k)
    if miss:
        return {"e":"no_cap","detail":sorted(miss)[0]}
    if m!="GET":
        A.audit("applink-api","%s %s"%(m,only[:120]))   # every change made from the app leaves a trace in the panel's audit log
    kw={"method":m,"headers":{"X-Real-IP":A.client_ip()}}
    if body is not None:
        kw["json"]=body
    with A.app.test_request_context(path,**kw):
        r=A.app.make_response(f(**args))
        st=r.status_code
        if r.mimetype=="application/json":
            return {"ok":1,"s":st,"j":r.get_json(silent=True)}
        return {"ok":1,"s":st,"t":r.get_data(as_text=True)[:600000],"ct":r.mimetype,"cd":r.headers.get("Content-Disposition","")}
# ---------------------------------------------------------------- public: session channel
def session():
    ip=A.client_ip()
    fk="app:"+ip
    if A.blocked(fk):
        return jsonify(e="too_many"),429
    d=request.get_json(silent=True)
    if not isinstance(d,dict):
        return deny(400)
    sid=str(d.get("s",""))
    if not SID_RE.fullmatch(sid):
        A.fail(fk)
        return deny()
    c=A.db()
    try:
        app=c.execute("SELECT * FROM applink_apps WHERE sid=?",(sid,)).fetchone()
        k=c.execute("SELECT * FROM applink_keys WHERE id=?",(app["kid"],)).fetchone() if app else None
    finally:
        c.close()
    now=int(time.time())
    if not app or not app["skey"]:
        A.fail(fk)
        return jsonify(e="session"),401
    if app["sexp"]<=now or app["state"]!="ok" or not key_ok(k):
        return jsonify(e="session"),401
    sk=unb64(app["skey"])
    try:
        p,nonce=unseal(sk,b"s|"+sid.encode(),d)
    except Exception:
        A.fail(fk)
        return deny()
    def reply(o):
        return jsonify(seal(sk,b"r|"+sid.encode(),o))
    if not fresh(p.get("ts"),nonce):
        return reply({"e":"clock","now":now})
    if now-LASTSAVE.get(app["id"],0)>10:
        LASTSAVE[app["id"]]=now
        c=A.db()
        try:
            c.execute("UPDATE applink_apps SET last=?,ip=? WHERE id=?",(now,ip[:45],app["id"]))
            c.commit()
        finally:
            c.close()
    op=str(p.get("op",""))
    try:
        if op=="ping":
            return reply({"ok":1,"now":now,"version":A.VERSION,"exp":app["sexp"]})
        if op=="api":
            return reply(op_api(p,k))
        if op.startswith("term."):
            return reply(op_term(op,p,app,k))
        if op=="unlink":
            c=A.db()
            try:
                c.execute("UPDATE applink_apps SET sid='',skey='',sexp=0 WHERE id=?",(app["id"],))
                c.commit()
            finally:
                c.close()
            kill_terms(aid=app["id"])
            return reply({"ok":1})
    except Exception as e:
        return reply({"e":"system","detail":str(e)[:120]})
    return reply({"e":"bad_op"})
# ---------------------------------------------------------------- admin (web panel session)
def label_of(v):
    return re.sub(r"[\x00-\x1f\x7f<>]"," ",str(v or "")).strip()[:40]
def key_json(r,n):
    return {"id":r["id"],"label":r["label"],"created":r["created"],"expires":r["expires"],"max_dev":r["max_dev"],"term":bool(r["term"]),"caps":sorted(caps_of(r)),"strict":bool(r["strict"]),"state":r["state"],"valid":key_ok(r),"last":r["last"],"apps":n}
def web_get():
    c=A.db()
    try:
        ks=c.execute("SELECT * FROM applink_keys ORDER BY created DESC").fetchall()
        ap=c.execute("SELECT * FROM applink_apps ORDER BY created DESC").fetchall()
    finally:
        c.close()
    cnt={}
    for a in ap:
        cnt[a["kid"]]=cnt.get(a["kid"],0)+1
    lab={k["id"]:k["label"] for k in ks}
    now=int(time.time())
    try:
        until=int(A.get("applink_until","0") or 0)
    except ValueError:
        until=0
    with TLOCK:
        tn=len(TERMS)
    return jsonify(enabled=on(),until=until,now=now,url=base_url(),terms=tn,keys=[key_json(k,cnt.get(k["id"],0)) for k in ks],
        apps=[{"id":a["id"],"kid":a["kid"],"key":lab.get(a["kid"],""),"hwid":a["hwid"],"name":a["name"],"model":a["model"],"os":a["os"],"ver":a["appver"],"ip":a["ip"],"created":a["created"],"last":a["last"],"state":a["state"],"online":bool(a["sid"] and a["sexp"]>now and now-a["last"]<=ONLINE_S)} for a in ap])
def web_toggle():
    d=request.get_json(silent=True) or {}
    if d.get("on"):
        e=A.pw_check(str(d.get("password",""))) or A.code_check(d.get("code"))
        if e:
            return A.err(e,429 if e=="too_many" else 400)
        try:
            h=int(d.get("hours") or 0)
        except (TypeError,ValueError):
            return A.err("bad_values")
        if not 0<=h<=720:
            return A.err("bad_values")
        set_on(True,h)
        A.audit("applink-on",str(h))
    else:
        set_on(False)
        A.audit("applink-off")
    return jsonify(ok=True)
def web_key_new():
    d=request.get_json(silent=True) or {}
    label=label_of(d.get("label"))
    try:
        days=int(d.get("days") or 0)
        md=int(d.get("max_dev") or 1)
    except (TypeError,ValueError):
        return A.err("bad_values")
    if not label or not 0<=days<=3650 or not 1<=md<=20:
        return A.err("bad_values")
    kid=secrets.token_hex(5)
    now=int(time.time())
    c=A.db()
    try:
        c.execute("INSERT INTO applink_keys(id,label,secret,created,expires,max_dev,term,strict,caps) VALUES(?,?,?,?,?,?,?,?,?)",(kid,label,b64u(os.urandom(32)),now,now+days*86400 if days else 0,md,1 if d.get("term",False) else 0,1 if d.get("strict") else 0,caps_clean(d.get("caps") if "caps" in d else ["write"])))
        c.commit()
    finally:
        c.close()
    A.audit("applink-key-new",kid)
    return jsonify(ok=True,id=kid)
def web_key_edit(kid):
    r=key_row(kid)
    if not r:
        return A.err("not_found",404)
    d=request.get_json(silent=True) or {}
    sets={}
    try:
        if "label" in d:
            l=label_of(d["label"])
            if not l:
                return A.err("bad_values")
            sets["label"]=l
        if "max_dev" in d:
            m=int(d["max_dev"])
            if not 1<=m<=20:
                return A.err("bad_values")
            sets["max_dev"]=m
        if "days" in d and d["days"] is not None:
            days=int(d["days"])
            if not 0<=days<=3650:
                return A.err("bad_values")
            sets["expires"]=int(time.time())+days*86400 if days else 0
    except (TypeError,ValueError):
        return A.err("bad_values")
    for f in ("term","strict"):
        if f in d:
            sets[f]=1 if d[f] else 0
    if "caps" in d:
        sets["caps"]=caps_clean(d["caps"])
    if "state" in d:
        if d["state"] not in ("active","off"):
            return A.err("bad_values")
        sets["state"]=d["state"]
    if sets:
        c=A.db()
        try:
            c.execute("UPDATE applink_keys SET "+",".join(k+"=?" for k in sets)+" WHERE id=?",list(sets.values())+[kid])
            if sets.get("state")=="off":
                c.execute("UPDATE applink_apps SET sid='',skey='',sexp=0 WHERE kid=?",(kid,))
            c.commit()
        finally:
            c.close()
        if sets.get("state")=="off" or sets.get("term")==0:
            kill_key_terms(kid)
        A.audit("applink-key-edit",kid)
    return jsonify(ok=True)
def web_key_renew(kid):
    r=key_row(kid)
    if not r:
        return A.err("not_found",404)
    d=request.get_json(silent=True) or {}
    try:
        days=int(d.get("days") or 0)
    except (TypeError,ValueError):
        return A.err("bad_values")
    if not 0<=days<=3650:
        return A.err("bad_values")
    kill_key_terms(kid)
    c=A.db()
    try:
        c.execute("UPDATE applink_keys SET secret=?,expires=?,state='active' WHERE id=?",(b64u(os.urandom(32)),int(time.time())+days*86400 if days else 0,kid))
        c.execute("UPDATE applink_apps SET sid='',skey='',sexp=0 WHERE kid=?",(kid,))
        c.commit()
    finally:
        c.close()
    A.audit("applink-key-renew",kid)
    return jsonify(ok=True)
def web_key_del(kid):
    if not key_row(kid):
        return A.err("not_found",404)
    kill_key_terms(kid)
    c=A.db()
    try:
        c.execute("DELETE FROM applink_apps WHERE kid=?",(kid,))
        c.execute("DELETE FROM applink_keys WHERE id=?",(kid,))
        c.commit()
    finally:
        c.close()
    A.audit("applink-key-del",kid)
    return jsonify(ok=True)
def web_key_file(kid):
    r=key_row(kid)
    if not r:
        return A.err("not_found",404)
    o={"isile":1,"id":r["id"],"key":r["secret"],"url":base_url(),"name":r["label"],"host":A.host(),"ss":bool(A.panel_https() and not A.tls_on()),"exp":r["expires"],"term":bool(r["term"]),"created":r["created"]}
    slug=re.sub(r"[^A-Za-z0-9_-]+","-",r["label"]).strip("-")[:24] or r["id"]
    A.audit("applink-key-download",kid)
    return Response(json.dumps(o,indent=1),mimetype="application/octet-stream",headers={"Content-Disposition":'attachment; filename="isile-%s.isilekey"'%slug})
def web_app_new():
    d=request.get_json(silent=True) or {}
    kid=str(d.get("kid",""))
    hwid=str(d.get("hwid","")).strip().lower()
    r=key_row(kid)
    if not r:
        return A.err("not_found",404)
    if not HWID_RE.fullmatch(hwid):
        return A.err("bad_hwid")
    with A.LOCK:
        c=A.db()
        try:
            if c.execute("SELECT 1 FROM applink_apps WHERE kid=? AND hwid=?",(kid,hwid)).fetchone():
                return A.err("name_taken")
            if c.execute("SELECT COUNT(*) n FROM applink_apps WHERE kid=?",(kid,)).fetchone()["n"]>=r["max_dev"]:
                return A.err("device_limit")
            c.execute("INSERT INTO applink_apps(id,kid,hwid,name,created,state) VALUES(?,?,?,?,?,'pending')",(secrets.token_hex(5),kid,hwid,label_of(d.get("name")),int(time.time())))
            c.commit()
        finally:
            c.close()
    A.audit("applink-app-add",kid+" "+hwid[:8])
    return jsonify(ok=True)
def web_app_del(aid):
    if not re.fullmatch(r"[0-9a-f]{10}",aid):
        return A.err("bad_values")
    kill_terms(aid=aid)
    c=A.db()
    try:
        n=c.execute("DELETE FROM applink_apps WHERE id=?",(aid,)).rowcount
        c.commit()
    finally:
        c.close()
    if not n:
        return A.err("not_found",404)
    A.audit("applink-app-del",aid)
    return jsonify(ok=True)
def gate():
    if request.path.startswith("/app/v1/") and not on():
        raise NotFound()
def setup(g):
    global A
    A=_NS(g)
    app=A.app
    def route(path,fn,methods,auth=True,name=None):
        app.add_url_rule(path,"applink_"+(name or fn.__name__),A.auth(fn) if auth else fn,methods=methods)
    route("/api/applink",web_get,["GET"])
    route("/api/applink/toggle",web_toggle,["POST"])
    route("/api/applink/keys",web_key_new,["POST"])
    route("/api/applink/keys/<kid>",web_key_edit,["PATCH"])
    route("/api/applink/keys/<kid>",web_key_del,["DELETE"],name="web_key_del")
    route("/api/applink/keys/<kid>/renew",web_key_renew,["POST"])
    route("/api/applink/keys/<kid>/file",web_key_file,["GET"])
    route("/api/applink/apps",web_app_new,["POST"])
    route("/api/applink/apps/<aid>",web_app_del,["DELETE"])
    route("/app/v1/link",link,["POST"],auth=False)
    route("/app/v1/s",session,["POST"],auth=False)
    app.before_request(gate)
    threading.Thread(target=reaper,daemon=True).start()
