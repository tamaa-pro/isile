"""isile 1.11.0: several servers (nodes) managed from one panel.

How it works
  * The panel you already use is the master. Every extra server runs the same code in "node mode" (no web interface):
    its agent connects OUT to the master every few seconds, so a node needs no open port and works behind NAT.
  * The master is the single source of truth for accounts (the `accounts.node` column says where an account lives: '' is the
    master itself). Each poll the node tells the master which accounts and revisions it has, and the master answers with the
    accounts to add or change and the names to drop. The node applies them with the very same machinery the master uses
    (system users, Xray, nftables, quotas, expiry), and reports usage, live connections, statistics and its own connection
    details back. Usage the node reports is accepted only for the counter generation the master knows (`ctr`), so a reset on
    the master can never be undone by a late report.
  * Joining: the panel shows one install command with a one-time token. The node installer registers with it once and receives
    a long secret (only its hash is kept on the master); the token is then dead.
  * Master -> node commands (restart, update, switch a combination) are queued and delivered with the next poll.
This file holds both sides: the /api/nodes admin endpoints and /node/v1/* for the master, and the agent loop for a node.
"""
import re,os,json,time,hashlib,hmac,secrets,ssl,shlex,threading,traceback,http.client
from urllib.parse import urlsplit
from flask import jsonify,request,Response

A=None
class _NS:
    def __init__(s,g):
        s.__dict__["_g"]=g
    def __getattr__(s,k):
        try:
            return s._g[k]
        except KeyError:
            raise AttributeError(k)
NID_RE=re.compile(r"^n[0-9a-f]{6}$")
NAME_RE=re.compile(r"^[A-Za-z0-9_.-]{3,20}$")
DOM_RE=re.compile(r"^([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$")
FP_RE=re.compile(r"^[0-9a-fA-F]{64}$")
MAX_NODES=50
ONLINE_S=20
EVERY=3
FAILS={}        # ip -> [count, first]  (wrong node tokens / secrets)
NLIVE={}        # node id -> {"t": time, "lv": {account: [n, sess, speed up, speed down, flow]}}
NODE_ERR={}     # node id -> last apply errors reported by the node
NODEM=[False]   # this process is a node
AGENT={"err":"","ok":0,"url":""}
def sha(x):
    return hashlib.sha256(str(x).encode()).hexdigest()
def icall(fn,body=None,*args,method="POST"):
    f=getattr(fn,"__wrapped__",fn)
    with A.app.test_request_context("/",method=method,json=body):
        r=A.app.make_response(f(*args))
        return r.status_code,(r.get_json(silent=True) or {})
def init_tables():
    c=A.db()
    try:
        c.executescript("""
CREATE TABLE IF NOT EXISTS nodes(id TEXT PRIMARY KEY,name TEXT NOT NULL,tag TEXT NOT NULL DEFAULT '',flag TEXT NOT NULL DEFAULT '',note TEXT NOT NULL DEFAULT '',domain TEXT NOT NULL DEFAULT '',reg_hash TEXT NOT NULL DEFAULT '',reg_exp INTEGER NOT NULL DEFAULT 0,sec_hash TEXT NOT NULL DEFAULT '',created INTEGER NOT NULL,last INTEGER NOT NULL DEFAULT 0,enabled INTEGER NOT NULL DEFAULT 1,ip TEXT NOT NULL DEFAULT '',ver TEXT NOT NULL DEFAULT '',report TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS node_cmd(id INTEGER PRIMARY KEY AUTOINCREMENT,node TEXT NOT NULL,op TEXT NOT NULL,body TEXT NOT NULL DEFAULT '{}',created INTEGER NOT NULL,state TEXT NOT NULL DEFAULT 'new',result TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS node_links(name TEXT PRIMARY KEY,rev INTEGER NOT NULL,sig TEXT NOT NULL DEFAULT '',items TEXT NOT NULL DEFAULT '[]');
CREATE INDEX IF NOT EXISTS node_cmd_node ON node_cmd(node,state);""")
        c.commit()
    finally:
        c.close()
# ---------------- master: lookups used by app.py ----------------
def row_of(nid):
    if not NID_RE.fullmatch(str(nid or "")):
        return None
    c=A.db()
    try:
        return c.execute("SELECT * FROM nodes WHERE id=?",(nid,)).fetchone()
    finally:
        c.close()
IP4_RE=re.compile(r"^(\d{1,3}\.){3}\d{1,3}$")
KEY_RE=re.compile(r"^[A-Za-z0-9+/=_.-]{0,128}$")
ARG_RE=re.compile(r"^[A-Za-z0-9 ./:=,@?&%+~_\[\]-]{0,200}$")
def _host_ok(v):
    return isinstance(v,str) and (v=="" or bool(DOM_RE.fullmatch(v) or IP4_RE.fullmatch(v)))
def clean_profile(p):
    """The profile a node reports, reduced to values of the expected shape (or None): a node must not be able to put anything else
    into the links and commands the master hands out for its accounts."""
    if not isinstance(p,dict):
        return None
    vd=p.get("vd") if isinstance(p.get("vd"),dict) else {}
    sd=p.get("sd") if isinstance(p.get("sd"),dict) else {}
    args=vd.get("args") if isinstance(vd.get("args"),list) else []
    adv=vd.get("adv") if isinstance(vd.get("adv"),list) else []
    try:
        port=int(p.get("ssh_port"))
        adv=[int(adv[0]),int(adv[1])] if len(adv)>=2 else [0,0]
    except (TypeError,ValueError):
        return None
    if not _host_ok(p.get("host")) or not _host_ok(p.get("ip")) or not 1<=port<=65535:
        return None
    for dom in (vd.get("domain",""),sd.get("domain","")):
        if not _host_ok(dom):
            return None
    for k in (vd.get("pub",""),sd.get("pub","")):
        if not isinstance(k,str) or not KEY_RE.fullmatch(k):
            return None
    args=[str(x) for x in args[:3]]+[""]*(3-len(args[:3]))
    if not all(ARG_RE.fullmatch(x) for x in args):
        args=["","",""]   # unusual characters: the client details fall back to the defaults instead of being passed on
    return {"host":p["host"],"ip":p["ip"],"tls_on":bool(p.get("tls_on")),"ssh_port":port,"vd":{"domain":vd.get("domain",""),"pub":vd.get("pub",""),"args":args,"adv":adv},"sd":{"domain":sd.get("domain",""),"pub":sd.get("pub","")}}
def report_of(row):
    try:
        j=json.loads(row["report"] or "{}")
        return j if isinstance(j,dict) else {}
    except ValueError:
        return {}
def usable(nid):
    """A node accounts can be created on: it exists, is enabled and has registered and reported once."""
    r=row_of(nid)
    return bool(r and r["enabled"] and r["sec_hash"] and report_of(r).get("profile"))
def online(row):
    return bool(row["sec_hash"]) and time.time()-row["last"]<=ONLINE_S
def profile(nid):
    r=row_of(nid)
    return report_of(r).get("profile") if r else None
def tls_on(nid):
    p=profile(nid)
    return bool(p and p.get("tls_on"))
def keys_denied(nid,keys):
    """The first combination key the node does not offer (not installed, switched off or without TLS), or ''."""
    r=row_of(nid)
    have={x.get("k"):x for x in report_of(r).get("combos",[])} if r else {}
    for k in keys:
        x=have.get(k)
        if not x or not x.get("enabled") or not x.get("avail"):
            return k
    return ""
def live_of(nid,name):
    e=NLIVE.get(nid)
    if not e or time.time()-e["t"]>ONLINE_S*2:
        return None
    return e["lv"].get(name)
def remote_info(r):
    """The info response of an account that lives on a node: the links the node built for it (cached), plus the master-side items."""
    nid=r["node"]
    nr=row_of(nid)
    name=r["name"]
    if not nr or not online(nr):
        return A.err("node_offline",503)
    lk=None
    end=time.time()+10
    while True:
        c=A.db()
        try:
            lk=c.execute("SELECT rev,items FROM node_links WHERE name=?",(name,)).fetchone()
        finally:
            c.close()
        if (lk and lk["rev"]==r["rev"]) or time.time()>end:
            break
        time.sleep(0.5)
    if not lk or lk["rev"]!=r["rev"]:
        return A.err("node_pending",503)
    try:
        items=json.loads(lk["items"])
    except ValueError:
        items=[]
    items+=A.apisub.info_items(r)
    if A.public_on() or r["public"]:
        items.insert(0,{"k":"page","value":A.page_url(r["ptoken"] if A.token_mode() else name),"rows":1})
    lv=live_of(nid,name) or [0,0,0,0,0]
    return jsonify(flow=bool(lv[4]),conn=lv[0],conn_x=0,conn_ips=[],conn_by={},conn_hw=[],conn_mode=A.CONN_MODE[0],conn_limit=r["conn_limit"],items=items,node=nid)
def label(nid):
    """Display name of a server for lists and the bot: flag + tag/name."""
    if not nid:
        s=A.gets("main_name","main_tag","main_flag")
        return ((s.get("main_flag","")+" ") if s.get("main_flag") else "")+(s.get("main_tag") or s.get("main_name") or "الخادم الرئيسي")
    r=row_of(nid)
    if not r:
        return nid
    return ((r["flag"]+" ") if r["flag"] else "")+(r["tag"] or r["name"])
def all_nodes():
    c=A.db()
    try:
        return c.execute("SELECT * FROM nodes ORDER BY created").fetchall()
    finally:
        c.close()
# ---------------- master: admin endpoints ----------------
def main_json():
    s=A.gets("main_name","main_tag","main_flag")
    return {"name":s.get("main_name") or "","tag":s.get("main_tag") or "","flag":s.get("main_flag") or "","host":A.host(),"ver":A.VERSION,"tls_on":A.tls_on()}
def node_json(c,r):
    rep=report_of(r)
    cmds=[{"id":x["id"],"op":x["op"],"state":x["state"],"result":x["result"],"t":x["created"]} for x in c.execute("SELECT * FROM node_cmd WHERE node=? ORDER BY id DESC LIMIT 5",(r["id"],))]
    p=rep.get("profile") or {}
    return {"id":r["id"],"name":r["name"],"tag":r["tag"],"flag":r["flag"],"note":r["note"],"domain":r["domain"],"enabled":bool(r["enabled"]),
            "registered":bool(r["sec_hash"]),"online":online(r),"last":r["last"],"ip":r["ip"],"ver":r["ver"],"reg_exp":r["reg_exp"] if r["reg_hash"] else 0,
            "accounts":c.execute("SELECT COUNT(*) n FROM accounts WHERE node=?",(r["id"],)).fetchone()["n"],
            "stats":rep.get("stats"),"combos":rep.get("combos",[]),"tls_on":bool(p.get("tls_on")),"host":p.get("host",""),"errors":NODE_ERR.get(r["id"],[]),"cmds":cmds}
def web_list():
    c=A.db()
    try:
        return jsonify(main=main_json(),nodes=[node_json(c,r) for r in c.execute("SELECT * FROM nodes ORDER BY created")])
    finally:
        c.close()
def clean_meta(d,creating):
    out={}
    for k,mx in (("name",40),("tag",40),("note",200)):
        if k in d or (creating and k=="name"):
            v=re.sub(r"[\x00-\x1f\x7f]"," ",str(d.get(k) or "")).strip()[:mx]
            if k=="name" and not v:
                return None
            out[k]=v
    if "flag" in d:
        v=re.sub(r"[\x00-\x1f\x7f<>\"'&]","",str(d.get("flag") or "")).strip()
        out["flag"]=v[:12]
    return out
def install_cmd(nid,token,url,domain,fp):
    repo,branch=A.repo_info()
    env=[("ISILE_NODE_URL",url),("ISILE_NODE_ID",nid),("ISILE_NODE_TOKEN",token)]
    if domain:
        env.append(("ISILE_NODE_DOMAIN",domain))
    if fp:
        env.append(("ISILE_NODE_FP",fp.lower()))
    env+=[("VPNPANEL_REPO",repo),("VPNPANEL_BRANCH",branch)]
    return " ".join("%s=%s"%(k,shlex.quote(v)) for k,v in env)+" bash <(curl -fsSL https://raw.githubusercontent.com/%s/%s/install.sh)"%(repo,branch)
def clean_url(u):
    u=str(u or "").strip().rstrip("/")
    p=urlsplit(u)
    if p.scheme not in ("http","https") or not p.hostname or p.path not in ("","/") or p.query or p.fragment or p.username:
        return None
    return "%s://%s%s"%(p.scheme,p.netloc,"")
def web_new():
    d=request.get_json(silent=True) or {}
    meta=clean_meta(d,True)
    url=clean_url(d.get("url"))
    domain=str(d.get("domain") or "").strip().lower()
    fp=str(d.get("fp") or "").strip().replace(":","")
    if meta is None:
        return A.err("bad_values")
    if not url:
        return A.err("bad_url")
    if domain and not DOM_RE.fullmatch(domain):
        return A.err("bad_domain")
    if fp and not FP_RE.fullmatch(fp):
        return A.err("bad_values")
    nid="n"+secrets.token_hex(3)
    token=secrets.token_urlsafe(24)
    c=A.db()
    try:
        if c.execute("SELECT COUNT(*) n FROM nodes").fetchone()["n"]>=MAX_NODES:
            return A.err("too_many")
        c.execute("INSERT INTO nodes(id,name,tag,flag,note,domain,reg_hash,reg_exp,created) VALUES(?,?,?,?,?,?,?,?,?)",(nid,meta["name"],meta.get("tag",""),meta.get("flag",""),meta.get("note",""),domain,sha(token),int(time.time())+86400,int(time.time())))
        c.commit()
        A.audit("node-new","%s %s"%(nid,meta["name"]))
        return jsonify(ok=True,node=node_json(c,c.execute("SELECT * FROM nodes WHERE id=?",(nid,)).fetchone()),command=install_cmd(nid,token,url,domain,fp),http=url.startswith("http://"))
    finally:
        c.close()
def web_edit(nid):
    r=row_of(nid)
    if not r:
        return A.err("not_found",404)
    d=request.get_json(silent=True) or {}
    meta=clean_meta(d,False)
    if meta is None:
        return A.err("bad_values")
    if "enabled" in d:
        meta["enabled"]=1 if d["enabled"] else 0
    if meta:
        c=A.db()
        try:
            c.execute("UPDATE nodes SET "+",".join(k+"=?" for k in meta)+" WHERE id=?",list(meta.values())+[nid])
            c.commit()
        finally:
            c.close()
        A.audit("node-edit","%s %s"%(nid,",".join(sorted(meta))))
    return jsonify(ok=True)
def web_main():
    d=request.get_json(silent=True) or {}
    meta=clean_meta(d,False)
    if meta is None:
        return A.err("bad_values")
    A.puts({"main_"+k:v for k,v in meta.items() if k in ("name","tag","flag")})
    A.audit("node-main-edit",",".join(sorted(meta)))
    return jsonify(ok=True)
def web_token(nid):
    """A new one-time token. The node must join again; its old secret stops working at once."""
    r=row_of(nid)
    if not r:
        return A.err("not_found",404)
    d=request.get_json(silent=True) or {}
    url=clean_url(d.get("url"))
    domain=str(d.get("domain") if "domain" in d else r["domain"]).strip().lower()
    fp=str(d.get("fp") or "").strip().replace(":","")
    if not url:
        return A.err("bad_url")
    if domain and not DOM_RE.fullmatch(domain):
        return A.err("bad_domain")
    if fp and not FP_RE.fullmatch(fp):
        return A.err("bad_values")
    token=secrets.token_urlsafe(24)
    c=A.db()
    try:
        c.execute("UPDATE nodes SET reg_hash=?,reg_exp=?,sec_hash='',domain=? WHERE id=?",(sha(token),int(time.time())+86400,domain,nid))
        c.commit()
    finally:
        c.close()
    A.audit("node-token",nid)
    return jsonify(ok=True,command=install_cmd(nid,token,url,domain,fp),http=url.startswith("http://"))
def web_delete(nid):
    r=row_of(nid)
    if not r:
        return A.err("not_found",404)
    force=bool((request.get_json(silent=True) or {}).get("force"))
    with A.LOCK:
        c=A.db()
        try:
            n=c.execute("SELECT COUNT(*) n FROM accounts WHERE node=?",(nid,)).fetchone()["n"]
            if n and not force:
                return A.err("node_has_accounts",409,str(n))
            for a in c.execute("SELECT name FROM accounts WHERE node=?",(nid,)).fetchall():
                A.apisub.on_delete(c,a["name"])
            c.execute("DELETE FROM accounts WHERE node=?",(nid,))
            c.execute("DELETE FROM nodes WHERE id=?",(nid,))
            c.execute("DELETE FROM node_cmd WHERE node=?",(nid,))
            c.execute("DELETE FROM node_links WHERE name NOT IN (SELECT name FROM accounts)")
            c.commit()
        finally:
            c.close()
    NLIVE.pop(nid,None)
    A.audit("node-delete","%s accounts=%d"%(nid,n))
    return jsonify(ok=True)
CMD_OPS=("restart","update","combo_set","refresh")
def web_cmd(nid):
    r=row_of(nid)
    if not r or not r["sec_hash"]:
        return A.err("not_found",404)
    d=request.get_json(silent=True) or {}
    op=d.get("op")
    body=d.get("body") if isinstance(d.get("body"),dict) else {}
    if op not in CMD_OPS:
        return A.err("bad_values")
    if op=="update" and body.get("channel") not in ("stable","latest"):
        return A.err("bad_channel")
    if op=="combo_set" and (not isinstance(body.get("key"),str) or "enabled" not in body):
        return A.err("bad_values")
    c=A.db()
    try:
        if c.execute("SELECT 1 FROM node_cmd WHERE node=? AND state IN ('new','sent') AND op IN ('restart','update')",(nid,)).fetchone() and op in ("restart","update"):
            return A.err("busy",409)
        cur=c.execute("INSERT INTO node_cmd(node,op,body,created) VALUES(?,?,?,?)",(nid,op,json.dumps({"key":body.get("key"),"enabled":bool(body.get("enabled")),"channel":body.get("channel")}),int(time.time())))
        c.commit()
        cid=cur.lastrowid
    finally:
        c.close()
    A.audit("node-cmd","%s %s"%(nid,op))
    return jsonify(ok=True,id=cid)
# ---------------- master: what the nodes call ----------------
def fail(ip):
    f=FAILS.get(ip)
    now=time.time()
    if len(FAILS)>5000:
        for k in [k for k,v in FAILS.items() if now-v[1]>300]:
            FAILS.pop(k,None)
        if len(FAILS)>5000:
            FAILS.clear()
    if not f or now-f[1]>300:
        f=[0,now]
    f[0]+=1
    FAILS[ip]=f
def blocked(ip):
    f=FAILS.get(ip)
    return bool(f and time.time()-f[1]<=300 and f[0]>=20)
def web_register():
    ip=A.client_ip()
    if blocked(ip):
        return A.err("too_many",429)
    d=request.get_json(silent=True) or {}
    nid=str(d.get("id") or "")
    tok=str(d.get("token") or "")
    r=row_of(nid)
    ok=bool(r and r["reg_hash"] and not r["sec_hash"] and r["reg_exp"]>=time.time() and hmac.compare_digest(sha(tok),r["reg_hash"]))
    if not ok:
        fail(ip)
        return A.err("denied",403)
    secret=secrets.token_urlsafe(32)
    c=A.db()
    try:
        c.execute("UPDATE nodes SET sec_hash=?,reg_hash='',reg_exp=0,last=?,ip=?,ver=? WHERE id=?",(sha(secret),int(time.time()),re.sub(r"[^0-9A-Fa-f:.]","",str(d.get("ip") or ip))[:45],str(d.get("ver") or "")[:20],nid))
        c.commit()
    finally:
        c.close()
    A.audit("node-registered","%s ip=%s"%(nid,ip))
    return jsonify(ok=True,secret=secret,every=EVERY)
def node_auth():
    ip=A.client_ip()
    if blocked(ip):
        return None
    h=request.headers.get("Authorization","")
    if not h.startswith("Bearer ") or "." not in h:
        fail(ip)
        return None
    nid,_,sec=h[7:].partition(".")
    r=row_of(nid)
    if not r or not r["sec_hash"] or not hmac.compare_digest(sha(sec),r["sec_hash"]):
        fail(ip)
        return None
    return r
def web_poll():
    r=node_auth()
    if not r:
        return A.err("denied",403)
    if request.content_length and request.content_length>8*1024*1024:
        return A.err("bad_values",413)
    d=request.get_json(silent=True) or {}
    nid=r["id"]
    now=int(time.time())
    have=d.get("have") if isinstance(d.get("have"),dict) else {}
    sets={"last":now,"ver":str(d.get("ver") or r["ver"])[:20]}
    rep=d.get("rep")
    if isinstance(rep,dict):
        try:
            rep["profile"]=clean_profile(rep.get("profile"))
            txt=json.dumps(rep)
            if len(txt)<400000:
                sets["report"]=txt
                ip=str((rep.get("profile") or {}).get("ip") or "")
                if re.fullmatch(r"[0-9.]{7,15}",ip):
                    sets["ip"]=ip
        except (TypeError,ValueError):
            pass
    lv={}
    if isinstance(d.get("live"),dict):
        for n,v in list(d["live"].items())[:5000]:
            if isinstance(v,list) and len(v)>=5 and A.NAME_RE.fullmatch(str(n)):
                try:
                    lv[n]=[int(v[0]),int(v[1]),int(v[2]),int(v[3]),1 if v[4] else 0]
                except (TypeError,ValueError,OverflowError):
                    pass
    NLIVE[nid]={"t":time.time(),"lv":lv}
    errs=d.get("errs")
    NODE_ERR[nid]=[str(x)[:200] for x in errs[:10]] if isinstance(errs,list) else []
    out={"ok":True,"every":EVERY,"upsert":[],"drop":[],"cmds":[],"need_links":[]}
    with A.LOCK:
        c=A.db()
        try:
            c.execute("UPDATE nodes SET "+",".join(k+"=?" for k in sets)+" WHERE id=?",list(sets.values())+[nid])
            if isinstance(d.get("usage"),dict):
                for n,u in list(d["usage"].items())[:20000]:
                    try:
                        c.execute("UPDATE accounts SET up=?,down=? WHERE name=? AND node=? AND ctr=? AND ?>=0 AND ?>=0",(int(u["u"]),int(u["d"]),str(n),nid,int(u["c"]),int(u["u"]),int(u["d"])))
                    except (KeyError,TypeError,ValueError,OverflowError):
                        pass
            if isinstance(d.get("links"),dict):
                for n,v in list(d["links"].items())[:200]:
                    try:
                        if c.execute("SELECT 1 FROM accounts WHERE name=? AND node=?",(str(n),nid)).fetchone():
                            c.execute("INSERT OR REPLACE INTO node_links(name,rev,sig,items) VALUES(?,?,?,?)",(str(n),int(v["rev"]),str(v.get("sig",""))[:20],json.dumps(v["items"])[:60000]))
                    except (KeyError,TypeError,ValueError):
                        pass
            if isinstance(d.get("res"),list):
                for x in d["res"][:20]:
                    try:
                        c.execute("UPDATE node_cmd SET state=?,result=? WHERE id=? AND node=?",("done" if x.get("ok") else "err",str(x.get("result") or "")[:300],int(x["id"]),nid))
                    except (KeyError,TypeError,ValueError):
                        pass
            rows=c.execute("SELECT * FROM accounts WHERE node=?",(nid,)).fetchall()
            names=set()
            for a in rows:
                names.add(a["name"])
                if have.get(a["name"])!=a["rev"]:
                    out["upsert"].append({k:a[k] for k in ("name","proto","secret","created","expires","quota","up","down","note","manual","tls","transport","conn_limit","public","ptoken","rev","ctr")})
            out["drop"]=[n for n in have if n not in names]
            for x in c.execute("SELECT id,op,result,created FROM node_cmd WHERE node=? AND state='sent' AND op IN ('restart','update')",(nid,)).fetchall():
                # the node restarts while running these, so it cannot report them: it is back when it polls again after a while
                if now-x["created"]>=25 and (x["op"]=="restart" or sets["ver"]!=x["result"].replace("ver:","")):
                    c.execute("UPDATE node_cmd SET state='done',result='' WHERE id=?",(x["id"],))
            for x in c.execute("SELECT id,op,body FROM node_cmd WHERE node=? AND state='new' ORDER BY id",(nid,)).fetchall():
                out["cmds"].append({"id":x["id"],"op":x["op"],"body":json.loads(x["body"] or "{}")})
                c.execute("UPDATE node_cmd SET state='sent',result=? WHERE id=?",("ver:"+r["ver"],x["id"]))
            sig=str(report_of(r).get("psig") or "")
            if isinstance(rep,dict):
                sig=str(rep.get("psig") or sig)
            links={x["name"]:x for x in c.execute("SELECT name,rev,sig FROM node_links").fetchall()}
            for a in rows:
                k=links.get(a["name"])
                if not k or k["rev"]!=a["rev"] or (sig and k["sig"]!=sig):
                    out["need_links"].append(a["name"])
                    if len(out["need_links"])>=40:
                        break
            c.execute("UPDATE node_cmd SET state='err',result='timeout' WHERE node=? AND state='sent' AND created<?",(nid,now-1800))
            c.commit()
        finally:
            c.close()
    return jsonify(out)
# ---------------- node: the agent ----------------
def agent_conf():
    return A.gets("node_url","node_id","node_secret","node_fp")
def call(path,body,secret=None,fp="",timeout=25):
    """POST json to the master. With a fingerprint the certificate is pinned (self-signed masters), otherwise it is verified normally."""
    u=urlsplit(AGENT["url"])
    data=json.dumps(body).encode()
    hdr={"Content-Type":"application/json","User-Agent":"isile-node"}
    if secret:
        hdr["Authorization"]="Bearer "+secret
    if u.scheme=="https":
        ctx=ssl.create_default_context()
        if fp:
            ctx.check_hostname=False
            ctx.verify_mode=ssl.CERT_NONE
        conn=http.client.HTTPSConnection(u.hostname,u.port or 443,timeout=timeout,context=ctx)
    else:
        conn=http.client.HTTPConnection(u.hostname,u.port or 80,timeout=timeout)
    try:
        conn.connect()
        if u.scheme=="https" and fp:
            if not hmac.compare_digest(hashlib.sha256(conn.sock.getpeercert(True)).hexdigest(),fp.lower()):
                raise RuntimeError("the master certificate does not match the pinned fingerprint")
        conn.request("POST",u.path.rstrip("/")+path,body=data,headers=hdr)
        resp=conn.getresponse()
        raw=resp.read(32*1024*1024)
        try:
            j=json.loads(raw)
        except ValueError:
            j={}
        return resp.status,j
    finally:
        conn.close()
def join_cli():
    """app.py node-join: register this server with the master using the one-time token of the install command."""
    url=clean_url(os.environ.get("ISILE_NODE_URL"))
    nid=os.environ.get("ISILE_NODE_ID","")
    tok=os.environ.get("ISILE_NODE_TOKEN","")
    fp=os.environ.get("ISILE_NODE_FP","").replace(":","")
    if not url or not NID_RE.fullmatch(nid) or not tok or (fp and not FP_RE.fullmatch(fp)):
        print("invalid node settings (ISILE_NODE_URL / ISILE_NODE_ID / ISILE_NODE_TOKEN)")
        return 2
    AGENT["url"]=url
    ip=A.get("server_ip","")
    try:
        st,j=call("/node/v1/register",{"id":nid,"token":tok,"ip":ip,"ver":A.VERSION},None,fp,30)
    except Exception as e:
        print("cannot reach the master at %s: %s"%(url,e))
        return 3
    if st!=200 or not j.get("secret"):
        print("the master refused this server (%s): the token is wrong, already used or older than 24 hours. Create a new command in the panel."%(j.get("error") or st))
        return 4
    A.puts({"node_mode":"1","node_url":url,"node_id":nid,"node_secret":j["secret"],"node_fp":fp})
    print("joined the master as %s"%nid)
    return 0
def build_report():
    s,j=icall(A.stats,None,method="GET")
    ip=A.get("server_ip","")
    prof={"host":A.host(),"ip":ip,"tls_on":A.tls_on(),"ssh_port":A.ssh_port(),"vd":{"domain":"","pub":"","args":["","",""],"adv":[0,0]},"sd":{"domain":"","pub":""}}
    try:
        prof["vd"]={"domain":A.vaydns_domain() or "","pub":A.vaydns_pub() or "","args":[str(x or "") for x in A.vaydns_client_args(ip or A.host())],"adv":[A.vaydns_adv()[0] or 0,A.vaydns_adv()[1] or 0]}
        prof["sd"]={"domain":A.slowdns_domain() or "","pub":A.slowdns_pub() or ""}
    except Exception:
        pass
    combos=[{"k":x["k"],"p":x["p"],"m":x["m"],"enabled":bool(x["enabled"]),"avail":bool(x["avail"]),"why":x.get("why","")} for x in A.combo_info()]
    return {"stats":j if s==200 else None,"combos":combos,"profile":prof,"psig":hashlib.sha1(json.dumps(prof,sort_keys=True).encode()).hexdigest()[:12],"ver":A.VERSION}
def row_ok(row):
    """Shape check of an account row received from the master, before it touches system users, Xray or the database."""
    try:
        pr=row["proto"]
        sec=str(row["secret"])
        if not A.NAME_RE.fullmatch(str(row["name"])) or pr not in A.PROTOS:
            return False
        if pr in A.V2[:2]:
            if not A.UUID_RE.fullmatch(sec):
                return False
        elif not A.SECRET_RE.fullmatch(sec):
            return False
        if row["tls"] not in ("tls","plain","both") or row["transport"] not in A.TRANSPORTS:
            return False
        if not re.fullmatch(r"[0-9a-f]{24}",str(row["ptoken"])):
            return False
        for k in ("created","expires","quota","up","down","conn_limit","public","manual","rev","ctr"):
            if int(row[k])<0:
                return False
        return len(str(row["note"] or ""))<=100
    except (KeyError,TypeError,ValueError):
        return False
def apply_row(c,row,ex,errs):
    if not row_ok(row):
        errs.append("%s: rejected (unexpected values)"%str(row.get("name") if isinstance(row,dict) else "?")[:30])
        return False
    name=row["name"]
    cols=("proto","secret","created","expires","quota","note","manual","tls","transport","conn_limit","public","ptoken","rev","ctr")
    if ex is None:
        uid=None
        if row["proto"]=="ssh":
            if A.sysuser_exists(name):
                errs.append("%s: a system user with this name already exists"%name)
                return False
            try:
                uid=A.next_uid(c)
                A.ssh_add(name,row["secret"],uid)
            except RuntimeError as e:
                errs.append("%s: %s"%(name,e))
                return False
        c.execute("INSERT INTO accounts(name,uid,up,down,status,monthly,mkey,node,"+",".join(cols)+") VALUES(?,?,?,?,'active',0,'','',"+",".join("?" for _ in cols)+")",[name,uid,int(row["up"]),int(row["down"])]+[row[k] for k in cols])
        return row["proto"]=="ssh"
    sets={k:row[k] for k in cols if k!="proto"}
    if int(row["ctr"])!=int(ex["ctr"]):
        sets["up"]=int(row["up"])
        sets["down"]=int(row["down"])
    c.execute("UPDATE accounts SET "+",".join(k+"=?" for k in sets)+" WHERE name=?",list(sets.values())+[name])
    if ex["proto"]=="ssh" and row["secret"]!=ex["secret"]:
        A.ssh_pass(name,row["secret"])
    return ex["proto"]=="ssh"
def apply_sync(upsert,drop):
    errs=[]
    with A.LOCK:
        c=A.db()
        try:
            A.collect(c)
            ssh=False
            for row in upsert:
                try:
                    ex=c.execute("SELECT * FROM accounts WHERE name=?",(row["name"],)).fetchone()
                    ssh=apply_row(c,row,ex,errs) or ssh
                except Exception as e:
                    errs.append("%s: %s"%(row.get("name"),e))
            for n in drop:
                if not A.NAME_RE.fullmatch(str(n)):
                    continue
                ex=c.execute("SELECT proto FROM accounts WHERE name=?",(n,)).fetchone()
                if ex:
                    if ex["proto"]=="ssh":
                        A.ssh_del(n)
                        ssh=True
                    c.execute("DELETE FROM accounts WHERE name=?",(n,))
            c.commit()
            if ssh:
                A.nft_apply(c)
            A.reconcile(c)
        finally:
            c.close()
    return errs
def run_cmd(x):
    op=x.get("op")
    b=x.get("body") or {}
    try:
        if op=="restart":
            s,j=icall(A.sys_restart)
        elif op=="update":
            s,j=icall(A.sys_update,{"channel":b.get("channel")})
        elif op=="combo_set":
            s,j=icall(A.combo_set,{"key":b.get("key"),"enabled":bool(b.get("enabled"))})
        elif op=="refresh":
            s,j=200,{}
            AGENT["force"]=True
        else:
            return {"id":x["id"],"ok":False,"result":"unknown"}
        return {"id":x["id"],"ok":s<400,"result":str(j.get("error") or "")}
    except Exception as e:
        return {"id":x["id"],"ok":False,"result":str(e)[:200]}
def poll_once(state):
    cf=agent_conf()
    AGENT["url"]=cf.get("node_url","")
    if not AGENT["url"] or not cf.get("node_id") or not cf.get("node_secret"):
        raise RuntimeError("not joined")
    c=A.db()
    try:
        rows=c.execute("SELECT name,proto,rev,ctr,up,down,status FROM accounts").fetchall()
    finally:
        c.close()
    have={r["name"]:r["rev"] for r in rows}
    usage={}
    full=time.time()-state["full"]>60 or AGENT.get("force")
    for r in rows:
        k=(r["up"],r["down"],r["ctr"])
        if full or state["u"].get(r["name"])!=k:
            usage[r["name"]]={"u":r["up"],"d":r["down"],"c":r["ctr"]}
    live={}
    for r in rows:
        cn=A.CONN.get(r["name"],{})
        if A.is_live(r["name"],r["proto"],r["status"],cn.get("sess",0)):
            su,sd=A.speed_of(r["name"])
            live[r["name"]]=[cn.get("n",0),cn.get("sess",0),su,sd,1 if A.is_flow(r["name"],r["proto"],True) else 0]
    body={"ver":A.VERSION,"have":have,"usage":usage,"live":live,"res":state["res"],"errs":state["errs"]}
    if full or time.time()-state["rep"]>15:
        body["rep"]=build_report()
        state["psig"]=body["rep"]["psig"]
    if state["links"]:
        body["links"]=state["links"]
    st,j=call("/node/v1/poll",body,cf["node_id"]+"."+cf["node_secret"],cf.get("node_fp",""))
    if st==403:
        raise RuntimeError("the master refused this server (secret revoked): join again with a new command")
    if st!=200 or not j.get("ok"):
        raise RuntimeError("master answered %s"%st)
    state["res"]=[]
    state["links"]={}
    state["u"].update({n:(u["u"],u["d"],u["c"]) for n,u in usage.items()})
    if "rep" in body:
        state["rep"]=time.time()
    if full:
        state["full"]=time.time()
        AGENT["force"]=False
    if j.get("upsert") or j.get("drop"):
        state["errs"]=apply_sync(j.get("upsert") or [],j.get("drop") or [])
        for n in j.get("drop") or []:
            state["u"].pop(n,None)
    for x in j.get("cmds") or []:
        state["res"].append(run_cmd(x))
    links={}
    for n in (j.get("need_links") or [])[:40]:
        c=A.db()
        try:
            r=c.execute("SELECT rev FROM accounts WHERE name=?",(n,)).fetchone()
        finally:
            c.close()
        if not r:
            continue
        s,i=icall(A.info,None,n,method="GET")
        if s==200:
            links[n]={"rev":r["rev"],"sig":state.get("psig",""),"items":[x for x in i.get("items",[]) if x.get("k") not in ("page","sub_link")]}
    state["links"]=links
    AGENT.update(err="",ok=time.time())
    return int(j.get("every") or EVERY)
def agent_loop():
    state={"full":0,"rep":0,"u":{},"res":[],"errs":[],"links":{},"psig":""}
    time.sleep(4)
    delay=EVERY
    while True:
        try:
            delay=poll_once(state)
        except Exception as e:
            AGENT["err"]=str(e)[:200]
            delay=30 if ("refused" in AGENT["err"] or "not joined" in AGENT["err"]) else min(30,max(EVERY,delay)*2)
        time.sleep(delay)
def start_agent():
    NODEM[0]=True
    threading.Thread(target=agent_loop,daemon=True,name="node-agent").start()
# ---------------- setup ----------------
def setup(g):
    global A
    A=_NS(g)
    app=A.app
    init_tables()
    def route(path,fn,methods,auth=True):
        app.add_url_rule(path,"nodes_"+fn.__name__,A.auth(fn) if auth else fn,methods=methods)
    route("/api/nodes",web_list,["GET"])
    route("/api/nodes",web_new,["POST"])
    route("/api/nodes/main",web_main,["PATCH"])
    route("/api/nodes/<nid>",web_edit,["PATCH"])
    route("/api/nodes/<nid>",web_delete,["DELETE"])
    route("/api/nodes/<nid>/token",web_token,["POST"])
    route("/api/nodes/<nid>/cmd",web_cmd,["POST"])
    route("/node/v1/register",web_register,["POST"],False)
    route("/node/v1/poll",web_poll,["POST"],False)
