import os,sys,re,io,gzip,struct,glob,json,time,uuid,hmac,base64,socket,calendar,secrets,shutil,sqlite3,tempfile,ipaddress,functools,threading,traceback,subprocess
from datetime import timedelta,datetime,timezone
from zoneinfo import ZoneInfo,available_timezones
from shlex import quote as shq
from urllib.parse import quote
from urllib.request import urlopen,Request
from flask import Flask,request,session,jsonify,render_template,redirect,Response,has_request_context
from werkzeug.security import generate_password_hash,check_password_hash
import sshconn
import apisub
import hosting
import tgbot
import nodes
import applink
BASE=os.path.dirname(os.path.abspath(__file__))
APPDIR=os.path.dirname(BASE)
DATA="/var/lib/vpnpanel"
DBP=DATA+"/panel.db"
JOBF=DATA+"/job.json"
RCF=DATA+"/job.rc"
LOGF="/var/log/isile-install.log"
AUDIT="/var/log/isile-audit.log"
ARCH="/var/log/isile-archive"
ARCH_KEEP=5
SELFSIGNED_CERT="/etc/vpnpanel/selfsigned/cert.pem"
BANNER_TXT="/etc/vpnpanel/banner.txt"
BANNER_CONF="/etc/ssh/sshd_config.d/99-zvpnpanel-banner.conf"
BANNER_MAX=2000
DEFAULT_BANNER="<font color=\"#00FF00\">━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\nisile: The server has been contacted ᐠ( ᐢ ᵕ ᐢ )ᐟ\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━</font>"
DECOY_RE=re.compile(r"^https?://[A-Za-z0-9.-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~%/?=&:@+-]*)?$")
DECOY_MAX=300
LOGS={"install":("file",LOGF),"audit":("file",AUDIT),"panel":("unit",["vpnpanel"]),"xray":("unit",["xray"]),"ssh":("unit",["ssh","sshd"]),"bridge":("unit",["vpnbridge"]),"mux":("unit",["vpnmux"]),"stunnel":("unit",["vpnstunnel"]),"nginx":("unit",["nginx"]),"nginx_err":("file","/var/log/nginx/error.log"),"nginx_acc":("file","/var/log/nginx/access.log"),"udpcustom":("unit",["udp-custom"]),"vaydns":("unit",["vaydns"]),"slowdns":("unit",["slowdns"])}
XCONF="/usr/local/etc/xray/config.json"
XBIN="/usr/local/bin/xray"
XAPI="127.0.0.1:10085"
UID0=20000
UID1=60000
GB=1073741824
V2=("vless","vmess","trojan")
PROTOS=("ssh",)+V2
MODES=("tls","plain")
TRANSPORTS=("ws","ssl","direct","udp","grpc","xhttp","dns","slowdns")
V2NETS=("ws","grpc","xhttp")
UNITDIR="/etc/systemd/system"
UDPC_DIR="/usr/local/lib/isile/udp-custom"
UDPC_BIN=UDPC_DIR+"/udp-custom"
UDPC_CONF=UDPC_DIR+"/config.json"
UDPC_INFO="/etc/vpnpanel/udp-custom.info"
UDPC_PORT=36712
VAYDNS_DIR="/usr/local/lib/isile/vaydns"
VAYDNS_BIN=VAYDNS_DIR+"/vaydns-server"
VAYDNS_PUB=VAYDNS_DIR+"/server.pub"
VAYDNS_ENV="/etc/vpnpanel/vaydns.env"
VAYDNS_INFO="/etc/vpnpanel/vaydns.info"
VAYDNS_PORT=53
VAYDNS_UDP=5300
VAYDNS_LOCAL=7000
SLOWDNS_DIR="/usr/local/lib/isile/slowdns"
SLOWDNS_BIN=SLOWDNS_DIR+"/vaydns-server"
SLOWDNS_PUB=SLOWDNS_DIR+"/server.pub"
SLOWDNS_ENV="/etc/vpnpanel/slowdns.env"
SLOWDNS_INFO="/etc/vpnpanel/slowdns.info"
SLOWDNS_UDP=5301
SLOWDNS_LOCAL=7001
DNS_ZONES="/etc/vpnpanel/dnszones"
COMBOS=(("sshws","tls","wsbridge"),("sshws","plain","wsbridge"),("sshssl","tls","sshssl"),("sshdirect","plain","sshdirect"),("sshudp","udp","udpcustom"),("vless","tls","xray"),("vless","plain","xray"),("vmess","tls","xray"),("vmess","plain","xray"),("trojan","tls","xray"),("trojan","plain","xray"),("sshdns","plain","vaydns"),("vlessdns","tls","vaydns"),("vlessdns","plain","vaydns"),("vmessdns","tls","vaydns"),("vmessdns","plain","vaydns"),("trojandns","tls","vaydns"),("trojandns","plain","vaydns"),("sshslowdns","plain","slowdns"))
COMBO_REQ={"vlessdns":"xray","vmessdns":"xray","trojandns":"xray"}
COMP_UNIT={"wsbridge":"vpnbridge","sshssl":"vpnmux","sshdirect":"ssh","udpcustom":"udp-custom","xray":"xray","vaydns":"vaydns","slowdns":"slowdns"}
REMOVABLE=("wsbridge","udpcustom","xray","vaydns","slowdns")
PORTS={("vless","tls"):10001,("trojan","tls"):10002,("vmess","tls"):10003,("vless","plain"):10011,("trojan","plain"):10012,("vmess","plain"):10013}
XPORTS={("vless","tls"):10201,("trojan","tls"):10202,("vmess","tls"):10203,("vless","plain"):10211,("trojan","plain"):10212,("vmess","plain"):10213}
GPORTS={("vless","tls"):10101,("trojan","tls"):10102,("vmess","tls"):10103,("vless","plain"):10111,("trojan","plain"):10112,("vmess","plain"):10113}
NAME_RE=re.compile(r"^[a-z][a-z0-9_]{2,19}$")
SECRET_RE=re.compile(r"^[A-Za-z0-9@#%_.+=-]{6,64}$")
UUID_RE=re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
DOMAIN_RE=re.compile(r"^([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$")
EMAIL_RE=re.compile(r"^[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
ALNUM="abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
LOCK=threading.RLock()
FAILS={}
CPU={}
ACTIVE={}
SEEN={}      # account -> last time it was seen connected (memory only, starts empty after a restart)
ACTIVE_MIN=1024
ACTIVE_TTL=25
RUN=None
SPEED={}
SP_B={}
SP_T=time.time()
SPEED_TTL=30
RESERVED=("login","api","static")
TOKEN_RE=re.compile(r"^[0-9a-f]{24}$")
CONN={}
SSH_OVER={}
CONN_MAX=1000
try:
    with open(BASE+"/VERSION") as f:
        VERSION=f.read().strip()
except OSError:
    VERSION="0"
app=Flask(__name__,template_folder=BASE+"/templates",static_folder=BASE+"/static",static_url_path="/static")
def db():
    c=sqlite3.connect(DBP,timeout=30)
    c.row_factory=sqlite3.Row
    return c
def init_db():
    os.makedirs(DATA,mode=0o700,exist_ok=True)
    c=db()
    c.executescript("""CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS accounts(name TEXT PRIMARY KEY,proto TEXT NOT NULL,secret TEXT NOT NULL,uid INTEGER,created INTEGER NOT NULL,expires INTEGER NOT NULL DEFAULT 0,quota INTEGER NOT NULL DEFAULT 0,up INTEGER NOT NULL DEFAULT 0,down INTEGER NOT NULL DEFAULT 0,status TEXT NOT NULL DEFAULT 'active',manual INTEGER NOT NULL DEFAULT 0,note TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS daily(d TEXT PRIMARY KEY,rx INTEGER NOT NULL DEFAULT 0,tx INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,created INTEGER NOT NULL,last INTEGER NOT NULL,exp INTEGER NOT NULL DEFAULT 0,ended INTEGER NOT NULL DEFAULT 0,why TEXT NOT NULL DEFAULT '',ip TEXT NOT NULL DEFAULT '',dev TEXT NOT NULL DEFAULT '',os TEXT NOT NULL DEFAULT '',br TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS login_log(ts INTEGER NOT NULL,ok INTEGER NOT NULL,ip TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS login_log_ts ON login_log(ts);""")
    cols={r["name"] for r in c.execute("PRAGMA table_info(accounts)")}
    if "tls" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN tls TEXT NOT NULL DEFAULT 'tls'")
    if "transport" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN transport TEXT NOT NULL DEFAULT 'ws'")
    if "conn_limit" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN conn_limit INTEGER NOT NULL DEFAULT 0")
    if "public" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN public INTEGER NOT NULL DEFAULT 0")
    if "ptoken" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN ptoken TEXT NOT NULL DEFAULT ''")
    if "monthly" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN monthly INTEGER NOT NULL DEFAULT 0")
    if "mkey" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN mkey TEXT NOT NULL DEFAULT ''")
    if "creator" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN creator TEXT NOT NULL DEFAULT ''")
    if "node" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN node TEXT NOT NULL DEFAULT ''")
    if "rev" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN rev INTEGER NOT NULL DEFAULT 1")
    if "ctr" not in cols:
        c.execute("ALTER TABLE accounts ADD COLUMN ctr INTEGER NOT NULL DEFAULT 0")
    for r in c.execute("SELECT name FROM accounts WHERE ptoken=''").fetchall():
        c.execute("UPDATE accounts SET ptoken=? WHERE name=?",(new_token(),r["name"]))
    c.execute("UPDATE accounts SET transport='direct',tls='plain' WHERE proto='ssh' AND transport='ssl' AND tls='plain'")
    c.execute("UPDATE accounts SET tls='tls' WHERE proto='ssh' AND transport='ssl' AND tls!='tls'")
    c.execute("UPDATE accounts SET tls='plain' WHERE proto='ssh' AND transport IN ('dns','slowdns','direct') AND tls!='plain'")
    # 1.9.5: the VayDNS Direct (SOCKS5) account type was removed; its accounts cannot work any more
    c.execute("DELETE FROM accounts WHERE proto='socks'")
    c.execute("DELETE FROM settings WHERE k='socks_base'")
    if not c.execute("SELECT 1 FROM settings WHERE k='banner_on'").fetchone():
        br=c.execute("SELECT v FROM settings WHERE k='banner'").fetchone()
        if br is not None and br["v"]=="":
            c.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('banner',?)",(DEFAULT_BANNER,))
            c.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('banner_on','0')")
        elif br is not None:
            c.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('banner_on','1')")
    c.execute("DROP TABLE IF EXISTS v2block")
    c.execute("UPDATE accounts SET conn_limit=0 WHERE proto!='ssh' AND conn_limit!=0")
    c.commit()
    c.close()
    os.chmod(DBP,0o600)
    if not get("secret_key"):
        put("secret_key",secrets.token_hex(32))
    if not get("sess_ver"):
        rotate_sessions()
def new_token():
    return secrets.token_hex(12)
def rotate_sessions(why="password"):
    put("sess_ver",secrets.token_hex(16))
    end_sessions(why)
def end_sessions(why,sid=None):
    """Mark open sessions as ended (all of them, or only sid). Returns how many were closed."""
    now=int(time.time())
    c=db()
    try:
        if sid:
            n=c.execute("UPDATE sessions SET ended=?,why=? WHERE id=? AND ended=0",(now,why,sid)).rowcount
        else:
            n=c.execute("UPDATE sessions SET ended=?,why=? WHERE ended=0",(now,why)).rowcount
        c.commit()
    except sqlite3.Error:
        n=0
    finally:
        c.close()
    return n
def get(k,d=None):
    c=db()
    r=c.execute("SELECT v FROM settings WHERE k=?",(k,)).fetchone()
    c.close()
    return r["v"] if r else d
def gets(*keys):
    c=db()
    r={x["k"]:x["v"] for x in c.execute("SELECT k,v FROM settings WHERE k IN (%s)"%",".join("?"*len(keys)),keys)}
    c.close()
    return r
def put(k,v):
    puts({k:v})
def puts(d):
    c=db()
    c.executemany("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",[(k,str(v)) for k,v in d.items()])
    c.commit()
    c.close()
    apisub.init_tables()
    applink.init_tables()
def host():
    return get("domain","") or get("server_ip","")
def tls_on():
    return bool(get("domain",""))
def panel_https():
    return tls_on() or (get("selfsigned","0")=="1" and os.path.isfile(SELFSIGNED_CERT))
def panel_domain():
    """Optional subdomain that serves the panel on port 443 instead of the panel port ('' when not set)."""
    return get("panel_domain","")
def panel_domain_on():
    """True while the panel is really served from its subdomain (main domain set and the subdomain certificate present)."""
    pd=panel_domain()
    return bool(pd and tls_on() and pd!=get("domain","") and os.path.exists("/etc/letsencrypt/live/%s/fullchain.pem"%pd))
def under_tunnel(d):
    """True when d is a DNS tunnel domain or lives below one (its DNS answers belong to the tunnel server)."""
    for t in (vaydns_domain(),slowdns_domain()):
        if t and (d==t or d.endswith("."+t)):
            return True
    return False
def panel_port():
    """Panel port chosen at install or from the terminal menu (nginx listens on it). Default 2080."""
    v=get("port_panel","")
    return int(v) if re.fullmatch(r"[0-9]{2,5}",v or "") and 1024<=int(v)<=65535 else 2080
def sh(args,inp=None):
    return subprocess.run(args,input=inp,capture_output=True,text=True,timeout=40)
def gen_pass():
    return "".join(secrets.choice(ALNUM) for _ in range(14))
def calc(r,now):
    if r["manual"]:
        return "disabled"
    if r["expires"] and r["expires"]<=now:
        return "expired"
    if r["quota"] and r["up"]+r["down"]>=r["quota"]:
        return "limit"
    return "active"
def sysuser_exists(n):
    return sh(["getent","passwd",n]).returncode==0
def next_uid(c):
    m=c.execute("SELECT MAX(uid) m FROM accounts").fetchone()["m"]
    u=max(UID0,(m or 0)+1)
    while sh(["getent","passwd",str(u)]).returncode==0:
        u+=1
    if u>=UID1:
        raise RuntimeError("no free uid")
    return u
def _pw_safe(n,pw):
    # chpasswd reads "name:password" lines: a newline or colon in either value must never reach it
    if not NAME_RE.fullmatch(str(n)) or not SECRET_RE.fullmatch(str(pw)):
        raise RuntimeError("bad account values")
def ssh_add(n,pw,uid):
    _pw_safe(n,pw)
    r=sh(["useradd","-M","-N","-g","vpnusers","-s","/usr/sbin/nologin","-u",str(uid),n])
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or "useradd failed")
    r=sh(["chpasswd"],inp=n+":"+pw+"\n")
    if r.returncode:
        sh(["userdel","-f",n])
        raise RuntimeError(r.stderr.strip() or "chpasswd failed")
def ssh_pass(n,pw):
    _pw_safe(n,pw)
    sh(["chpasswd"],inp=n+":"+pw+"\n")
    sh(["pkill","-KILL","-u",n])
def ssh_lock(n,lock):
    sh(["usermod","-L" if lock else "-U",n])
    if lock:
        sh(["pkill","-KILL","-u",n])
def ssh_del(n):
    r=sh(["id","-u",n])
    if r.returncode==0 and r.stdout.strip().isdigit() and UID0<=int(r.stdout.strip())<UID1:
        sh(["pkill","-KILL","-u",n])
        time.sleep(0.3)
        sh(["userdel","-f",n])
DNSSIG=[None]
def dns_servers():
    v4=["127.0.0.0/8"]
    v6=["::1"]
    try:
        with open("/etc/resolv.conf") as f:
            lines=f.read().splitlines()
    except OSError:
        lines=[]
    for l in lines:
        m=re.match(r"\s*nameserver\s+(\S+)",l)
        if not m or "%" in m.group(1):
            continue
        try:
            ip=ipaddress.ip_address(m.group(1))
        except ValueError:
            continue
        if ip.is_loopback or ip.is_link_local and ip.version==6:
            continue
        a=str(ip)
        if ip.version==4:
            if a not in v4:
                v4.append(a)
        elif a not in v6:
            v6.append(a)
    return v4,v6
def dns_sig():
    v4,v6=dns_servers()
    return (tuple(v4),tuple(v6))
def nft_apply(c):
    uids=[r["uid"] for r in c.execute("SELECT uid FROM accounts WHERE proto='ssh' AND uid IS NOT NULL")]
    rng="meta skuid >= %d meta skuid < %d"%(UID0,UID1)
    L=["table inet vpnacct","delete table inet vpnacct","table inet vpnacct {"]
    for u in uids:
        L.append(" counter cu%d { }"%u)
        L.append(" counter cd%d { }"%u)
    L.append(" chain out {")
    L.append("  type filter hook output priority -150; policy accept;")
    ns4,ns6=dns_servers()
    DNSSIG[0]=(tuple(ns4),tuple(ns6))
    L.append("  "+rng+" meta l4proto { tcp, udp } th dport 53 ip daddr { %s } accept"%", ".join(ns4))
    L.append("  "+rng+" meta l4proto { tcp, udp } th dport 53 ip6 daddr { %s } accept"%", ".join(ns6))
    if comp_installed("udpcustom"):
        L.append("  "+rng+" ip daddr 127.0.0.1 tcp dport 7300 accept")
    L.append("  "+rng+" ip daddr { 0.0.0.0/8, 10.0.0.0/8, 100.64.0.0/10, 127.0.0.0/8, 169.254.0.0/16, 172.16.0.0/12, 192.168.0.0/16 } drop")
    L.append("  "+rng+" ip6 daddr { ::1, fc00::/7, fe80::/10 } drop")
    for u in uids:
        L.append('  meta skuid %d counter name "cu%d" ct mark set %d'%(u,u,u))
    L.append(" }")
    L.append(" chain in {")
    L.append("  type filter hook input priority -150; policy accept;")
    for u in uids:
        L.append('  ct mark %d counter name "cd%d"'%(u,u))
    L.append(" }")
    L.append("}")
    r=sh(["nft","-f","-"],inp="\n".join(L)+"\n")
    if r.returncode:
        print("nft error:",r.stderr,file=sys.stderr)
def harvest_nft():
    r=sh(["nft","-j","reset","counters","table","inet","vpnacct"])
    out={}
    if r.returncode:
        return out
    try:
        items=json.loads(r.stdout or "{}").get("nftables",[])
    except ValueError:
        return out
    for it in items:
        k=it.get("counter")
        if not k:
            continue
        m=re.match(r"c([ud])(\d+)$",k.get("name",""))
        if m:
            out.setdefault(int(m.group(2)),[0,0])[0 if m.group(1)=="u" else 1]+=int(k.get("bytes",0))
    return out
def unit_exists(n):
    return os.path.exists("%s/%s.service"%(UNITDIR,n))
def comp_installed(c):
    if c=="xray":
        return unit_exists("xray") and os.path.exists(XBIN)
    if c=="udpcustom":
        return unit_exists("udp-custom") and os.path.exists(UDPC_BIN)
    if c=="wsbridge":
        return unit_exists("vpnbridge")
    if c=="vaydns":
        return unit_exists("vaydns") and os.path.exists(VAYDNS_BIN)
    if c=="slowdns":
        return unit_exists("slowdns") and os.path.exists(SLOWDNS_BIN)
    return True
def combos_off():
    return {x for x in get("combos_off","").split(",") if x}
def comp_combos(c):
    return [p+":"+m for p,m,k in COMBOS if k==c]
def comp_enabled(c,off=None):
    off=combos_off() if off is None else off
    ks=comp_combos(c)
    if c=="xray" and comp_installed("vaydns"):
        ks=ks+[p+":"+m for p,m,k in COMBOS if p in COMBO_REQ]
    return any(k not in off for k in ks)
def comp_on(c):
    return comp_installed(c) and comp_enabled(c)
def svc_active(u):
    return sh(["systemctl","is-active","--quiet",u]).returncode==0
def block_state(c,off=None):
    if not comp_installed(c):
        return "bad"
    if not comp_enabled(c,off):
        return "off"
    return "ok" if svc_active(COMP_UNIT[c]) else "warn"
def udp_port():
    try:
        with open(UDPC_CONF) as f:
            m=re.search(r":(\d{1,5})$",str(json.load(f).get("listen","")))
        if m and 0<int(m.group(1))<65536:
            return int(m.group(1))
    except (OSError,ValueError,AttributeError):
        pass
    return UDPC_PORT
def udpc_info():
    o={}
    try:
        with open(UDPC_INFO) as f:
            for l in f:
                k,_,v=l.partition("=")
                if k in ("url","sha256"):
                    o[k]=v.strip()
    except OSError:
        return None
    return o or None
def vaydns_domain():
    return get("vaydns_domain","")
def slowdns_domain():
    return get("slowdns_domain","")
def dns_pub(path):
    try:
        with open(path) as f:
            v=f.read().strip()
        return v if re.match(r"^[A-Za-z0-9+/=_-]{16,200}$",v) else ""
    except OSError:
        return ""
def vaydns_pub():
    return dns_pub(VAYDNS_PUB)
def slowdns_pub():
    return dns_pub(SLOWDNS_PUB)
# Client-side options shown to users. The record type must match the server: vaydns-server answers only its configured
# -record-type (see vaydns_env_write), so changing it here restarts the server with the same value. Transport = how the CLIENT reaches a DNS resolver: udp, dot (TCP 853) or doh (HTTPS).
VAYDNS_TRANSPORTS=("udp","dot","doh")
VAYDNS_RTYPES=("txt","null","cname","mx","ns","srv","caa","a","aaaa")
RES_HOST_RE=re.compile(r"^(?:[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?|\[[0-9A-Fa-f:.]{2,45}\])(?::(\d{1,5}))?$")
DOH_RE=re.compile(r"^https://[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?(?::(\d{1,5}))?(?:/[A-Za-z0-9._~%!$&'()*+,;=:@/-]{0,200})?$")
def vaydns_resolver_ok(tr,rs):
    if not rs:
        return True
    m=(DOH_RE if tr=="doh" else RES_HOST_RE).fullmatch(rs)
    if not m:
        return False
    return m.group(1) is None or 0<int(m.group(1))<65536
def vaydns_client():
    tr=get("vaydns_transport","udp")
    if tr not in VAYDNS_TRANSPORTS:
        tr="udp"
    rt=get("vaydns_rtype","")
    if rt not in VAYDNS_RTYPES:
        rt=""
    rs=get("vaydns_resolver","")
    if not vaydns_resolver_ok(tr,rs):
        rs=""
    return tr,rs,rt
# VayDNS session timing: -idle-timeout and -keepalive exist on BOTH server and client and must be identical on both (keepalive < idle-timeout);
# -mtu (max UDP payload of the server's responses) is a server-only flag. 0 = not set, the engine default applies.
VAYDNS_IDLE_DEF=10
VAYDNS_KEEP_DEF=2
VAYDNS_MTU_DEF=1232
VAYDNS_IDLE_RANGE=(2,86400)
VAYDNS_KEEP_RANGE=(1,86399)
VAYDNS_MTU_RANGE=(512,1452)
def vaydns_int(v,rng):
    """'' or 0 -> 0 (default); an int inside rng -> that int; anything else -> None."""
    try:
        n=int(str(v).strip() or 0)
    except (TypeError,ValueError):
        return None
    if n==0:
        return 0
    return n if rng[0]<=n<=rng[1] else None
def vaydns_timing_ok(idle,keep):
    return (keep or VAYDNS_KEEP_DEF)<(idle or VAYDNS_IDLE_DEF)
def vaydns_adv():
    idle=vaydns_int(get("vaydns_idle",""),VAYDNS_IDLE_RANGE) or 0
    keep=vaydns_int(get("vaydns_keepalive",""),VAYDNS_KEEP_RANGE) or 0
    mtu=vaydns_int(get("vaydns_mtu",""),VAYDNS_MTU_RANGE) or 0
    if not vaydns_timing_ok(idle,keep):
        idle=keep=0
    return idle,keep,mtu
def vaydns_client_flags():
    idle,keep,_=vaydns_adv()
    return (" -idle-timeout %ds"%idle if idle else "")+(" -keepalive %ds"%keep if keep else "")
def vaydns_server_opts():
    idle,keep,mtu=vaydns_adv()
    return " ".join(x for x in ("-idle-timeout %ds"%idle if idle else "","-keepalive %ds"%keep if keep else "","-mtu %d"%mtu if mtu else "") if x)
def vaydns_client_args(ip):
    """(transport flag, resolver, record type). Without a resolver the client talks straight to this server over UDP 53."""
    tr,rs,rt=vaydns_client()
    if not rs:
        return "-udp","%s:%d"%(ip,VAYDNS_PORT),rt
    return "-"+tr,rs,rt
def dns_info(path):
    o={}
    try:
        with open(path) as f:
            for l in f:
                k,_,v=l.partition("=")
                if k in ("url","sha256"):
                    o[k]=v.strip()
    except OSError:
        return None
    return o or None
def vaydns_info():
    return dns_info(VAYDNS_INFO)
def slowdns_info():
    return dns_info(SLOWDNS_INFO)
def dns_env_write(path,var,d,extra=""):
    try:
        if d:
            txt="%s=%s\n"%(var,d)+extra
            try:
                with open(path) as f:
                    if f.read()==txt:
                        return False
            except OSError:
                pass
            os.makedirs(os.path.dirname(path),exist_ok=True)
            tmp=path+".tmp"
            with open(tmp,"w") as f:
                f.write(txt)
            os.chmod(tmp,0o644)
            os.replace(tmp,path)
            return True
        if os.path.exists(path):
            os.unlink(path)
            return True
    except OSError:
        traceback.print_exc()
    return False
def vaydns_env_write():
    # The server ONLY answers queries whose QTYPE equals its own -record-type (default txt) and replies NXDOMAIN to
    # anything else, so the record type chosen for the clients must also be passed to vaydns-server.
    return dns_env_write(VAYDNS_ENV,"VAYDNS_DOMAIN",vaydns_domain(),"VAYDNS_RTYPE=%s\nVAYDNS_OPTS=%s\n"%(vaydns_client()[2] or "txt",vaydns_server_opts()))
def slowdns_env_write():
    return dns_env_write(SLOWDNS_ENV,"SLOWDNS_DOMAIN",slowdns_domain())
def dns_zones_write(off=None):
    """UDP 53 is shared: the DNS front in vpnmux routes each query to the tunnel server that owns its domain."""
    if not (comp_installed("vaydns") or comp_installed("slowdns")):
        return
    z=[]
    if comp_installed("vaydns") and comp_enabled("vaydns",off) and vaydns_domain():
        z.append("%s %d"%(vaydns_domain(),VAYDNS_UDP))
    if comp_installed("slowdns") and comp_enabled("slowdns",off) and slowdns_domain():
        z.append("%s %d"%(slowdns_domain(),SLOWDNS_UDP))
    txt="".join(x+"\n" for x in z)
    try:
        try:
            with open(DNS_ZONES) as f:
                if f.read()==txt:
                    return
        except OSError:
            pass
        os.makedirs(os.path.dirname(DNS_ZONES),exist_ok=True)
        tmp=DNS_ZONES+".tmp"
        with open(tmp,"w") as f:
            f.write(txt)
        os.chmod(tmp,0o644)
        os.replace(tmp,DNS_ZONES)
    except OSError:
        traceback.print_exc()
def dns_unit_sync(comp,ch,dom,off):
    if comp_enabled(comp,off) and dom:
        if not svc_active(comp):
            sh(["systemctl","enable","--now",comp])
        elif ch:
            sh(["systemctl","restart",comp])
    else:
        sh(["systemctl","disable","--now",comp])
def vaydns_sync(off=None):
    if not comp_installed("vaydns"):
        return
    dns_unit_sync("vaydns",vaydns_env_write(),vaydns_domain(),off)
def slowdns_sync(off=None):
    if not comp_installed("slowdns"):
        return
    dns_unit_sync("slowdns",slowdns_env_write(),slowdns_domain(),off)
def combo_info(off=None):
    off=combos_off() if off is None else off
    t=tls_on()
    tdoms={"vaydns":vaydns_domain(),"slowdns":slowdns_domain()}
    inst={c:comp_installed(c) for c in COMP_UNIT}
    out=[]
    for p,m,c in COMBOS:
        k=p+":"+m
        why=""
        if not inst[c] or (p in COMBO_REQ and not inst[COMBO_REQ[p]]):
            why="not_installed"
        elif k in off:
            why="disabled"
        elif m=="tls" and not t:
            why="no_tls"
        elif c in tdoms and not tdoms[c]:
            why="no_domain"
        out.append({"k":k,"p":p,"m":m,"c":c,"enabled":k not in off,"installed":inst[c],"avail":not why,"why":why})
    return out
def acct_keys(proto,transport,tls):
    if proto=="ssh":
        if transport=="udp":
            return ["sshudp:udp"]
        if transport=="direct":
            return ["sshdirect:plain"]
        if transport in ("dns","slowdns"):
            return [("sshdns" if transport=="dns" else "sshslowdns")+":plain"]
        if transport=="ssl":
            return ["sshssl:tls"]
        base="sshws" if transport=="ws" else "sshdns" if transport=="dns" else "sshslowdns" if transport=="slowdns" else "sshssl"
    else:
        base=proto+"dns" if transport=="dns" else proto
    return [base+":"+m for m in (MODES if tls=="both" else (tls,))]
def keys_denied(keys):
    off=combos_off()
    cm={p+":"+m:c for p,m,c in COMBOS}
    for k in keys:
        c=cm.get(k)
        if not c or not comp_installed(c) or k in off:
            return k
        if c=="vaydns":
            b=k.split(":")[0]
            if not vaydns_domain() or (b in COMBO_REQ and not comp_installed(COMBO_REQ[b])):
                return k
        if c=="slowdns" and not slowdns_domain():
            return k
    return ""
def expected_units():
    u=["vpnpanel","nginx","vpnmux"]
    if comp_on("wsbridge"):
        u.append("vpnbridge")
    if comp_on("xray"):
        u.append("xray")
    if comp_on("udpcustom"):
        u.append("udp-custom")
    if comp_on("vaydns") and vaydns_domain():
        u.append("vaydns")
    if comp_on("slowdns") and slowdns_domain():
        u.append("slowdns")
    try:
        if os.path.getsize("/etc/vpnpanel/stunnel.conf")>0:
            u.append("vpnstunnel")
    except OSError:
        pass
    return u
def xray_running():
    return sh(["systemctl","is-active","--quiet","xray"]).returncode==0
def harvest_xray():
    out={}
    if not xray_running():
        return out
    r=sh([XBIN,"api","statsquery","-s",XAPI,"-pattern","user>>>","-reset=true"])
    if r.returncode:
        return out
    try:
        arr=json.loads(r.stdout or "{}").get("stat",[])
    except ValueError:
        return out
    for s in arr:
        m=re.match(r"user>>>(.+)>>>traffic>>>(uplink|downlink)$",s.get("name",""))
        if m:
            out.setdefault(m.group(1),[0,0])[0 if m.group(2)=="uplink" else 1]+=int(s.get("value",0) or 0)
    return out
# ---- UDP Custom: per-account sessions (from its log) and usage (nft counters per client ip:port) ----
import ipaddress
UDPS={}   # src -> [user, udp-custom pid, last inbound packet, last data burst, first seen] (times are 0 until proven)
UDPEND={}
# udp-custom does not always log "Client disconnected" (client left the network, NAT timeout, restart), so a session that
# stays in the log forever would be counted forever. A session is alive only while packets from its address keep arriving
# (counted by nft); it is dropped after UDP_IDLE seconds of silence and forgotten after UDP_PURGE.
UDP_IDLE=90
UDP_PURGE=900
UDP_BURST=1024
UDP_ACT_WIN=25
RE_UTS=re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(Z|[+-]\d\d:?\d\d)?")
def udp_ts(l):
    m=RE_UTS.match(l)
    if not m:
        return None
    z=m.group(2) or "+0000"
    z="+0000" if z=="Z" else z.replace(":","")
    try:
        return datetime.strptime(m.group(1)+z,"%Y-%m-%dT%H:%M:%S%z").timestamp()
    except ValueError:
        return None
UDPS_LOCK=threading.Lock()
UDP_MAIN=[None]
UDP_INIT=[False]
UDP_LAST={}
RE_USRC=re.compile(r"\[src:([^\]]+)\]")
RE_UUSER=re.compile(r"\[user:([^\]]+)\]")
RE_UPID=re.compile(r"udp-custom\[(\d+)\]")
RE_UNAME=re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
def udp_line(l):
    s=RE_USRC.search(l)
    if not s:
        return
    src=s.group(1)
    p=RE_UPID.search(l)
    pid=p.group(1) if p else ""
    with UDPS_LOCK:
        if "Client connected" in l:
            u=RE_UUSER.search(l)
            if u and RE_UNAME.fullmatch(u.group(1)):
                now=time.time()
                ts=udp_ts(l)
                fresh=ts is None or now-ts<UDP_IDLE
                old=UDPS.get(src)
                if old and old[0]==u.group(1) and old[1]==pid:
                    if fresh:
                        old[2]=max(old[2],ts or now)
                else:
                    # a line replayed from the journal (panel start) proves nothing: the session must show traffic first
                    UDPS[src]=[u.group(1),pid,(ts or now) if fresh else 0.0,0.0,now]
        elif "Client disconnected" in l:
            v=UDPS.pop(src,None)
            if v:
                UDPEND[src]=v[0]
def udp_sessions():
    """Every session still tracked (nft counters are kept for these)."""
    with UDPS_LOCK:
        m=UDP_MAIN[0]
        return [(s,v[0]) for s,v in UDPS.items() if m is None or not v[1] or v[1]==m]
def udp_live():
    """Sessions that are really alive: [(src, user, time of the last data burst)]."""
    now=time.time()
    with UDPS_LOCK:
        m=UDP_MAIN[0]
        return [(s,v[0],v[3]) for s,v in UDPS.items() if (m is None or not v[1] or v[1]==m) and now-v[2]<UDP_IDLE]
def udp_follow():
    while True:
        try:
            if comp_installed("udpcustom"):
                p=subprocess.Popen(["journalctl","-u","udp-custom","-n","3000","-f","-o","short-iso","--no-pager"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,errors="replace")
                for l in p.stdout:
                    udp_line(l)
                p.wait()
            else:
                time.sleep(30)
        except Exception:
            traceback.print_exc()
        time.sleep(5)
def udp_split(src):
    h,_,p=src.rpartition(":")
    h=h.strip("[]")
    ip=ipaddress.ip_address(h)
    return ("ip6" if ip.version==6 else "ip"),str(ip),int(p)
def harvest_udp():
    out={}
    if not comp_installed("udpcustom"):
        return out
    try:
        m=sh(["systemctl","show","-p","MainPID","--value","udp-custom"]).stdout.strip()
        UDP_MAIN[0]=m if m and m!="0" else None
    except Exception:
        pass
    lp=udp_port()
    if not UDP_INIT[0]:
        r=sh(["nft","-f","-"],inp="table inet vpnudp\ndelete table inet vpnudp\ntable inet vpnudp {\n chain in { type filter hook input priority -150; policy accept; }\n chain out { type filter hook output priority -150; policy accept; }\n}\n")
        if r.returncode:
            return out
        UDP_INIT[0]=True
        UDP_LAST.clear()
    now_t=time.time()
    with UDPS_LOCK:
        for src in [x for x,v in UDPS.items() if now_t-max(v[2],v[4])>UDP_PURGE]:
            UDPS.pop(src,None)
        UDPEND.clear()
    cur=dict(udp_sessions())
    r=sh(["nft","-j","-a","list","table","inet","vpnudp"])
    if r.returncode:
        UDP_INIT[0]=False
        return out
    have={}
    try:
        items=json.loads(r.stdout or "{}").get("nftables",[])
    except ValueError:
        items=[]
    for it in items:
        ru=it.get("rule")
        if not ru:
            continue
        cm=(ru.get("comment") or "").split("|")
        if len(cm)!=4 or cm[0]!="udp":
            continue
        b=0
        for e in ru.get("expr",[]):
            if "counter" in e:
                b=int(e["counter"].get("bytes",0))
        have[(cm[2],cm[3])]=(ru.get("handle"),ru.get("chain"),b,cm[1])
    cmds=[]
    for key,(h,ch,b,u) in have.items():
        last=UDP_LAST.get(key,0)
        d=b-last if b>=last else b
        UDP_LAST[key]=b
        if d>0:
            with UDPS_LOCK:
                e=UDPS.get(key[0])
                if e:
                    if key[1]=="i":
                        e[2]=now_t
                    if d>=UDP_BURST:
                        e[3]=now_t
            o=out.setdefault(u,[0,0])
            o[0 if key[1]=="i" else 1]+=d
        if key[0] not in cur:
            cmds.append("delete rule inet vpnudp %s handle %s"%(ch,h))
            UDP_LAST.pop(key,None)
    for src,u in cur.items():
        if (src,"i") in have:
            continue
        try:
            fam,ip,pt=udp_split(src)
        except ValueError:
            continue
        cmds.append('add rule inet vpnudp in %s saddr %s udp sport %d udp dport %d counter comment "udp|%s|%s|i"'%(fam,ip,pt,lp,u,src))
        cmds.append('add rule inet vpnudp out %s daddr %s udp dport %d udp sport %d counter comment "udp|%s|%s|o"'%(fam,ip,pt,lp,u,src))
    if cmds:
        r=sh(["nft","-f","-"],inp="\n".join(cmds)+"\n")
        if r.returncode:
            print("nft udp error:",r.stderr,file=sys.stderr)
    return {k:(v[0],v[1]) for k,v in out.items()}
def collect(c):
    global SPEED,SP_T
    with LOCK:
        x=harvest_xray()
        for n,(u,d) in harvest_udp().items():
            o=x.get(n,(0,0))
            x[n]=(o[0]+u,o[1]+d)
        s=harvest_nft()
        um={r["uid"]:r["name"] for r in c.execute("SELECT name,uid FROM accounts WHERE uid IS NOT NULL")}
        now=time.time()
        got={}
        for n,(u,d) in x.items():
            c.execute("UPDATE accounts SET up=up+?,down=down+? WHERE name=?",(u,d,n))
            g=got.setdefault(n,[0,0])
            g[0]+=u
            g[1]+=d
            if u+d>=ACTIVE_MIN:
                ACTIVE[n]=now
        for uid,(u,d) in s.items():
            n=um.get(uid)
            if n:
                c.execute("UPDATE accounts SET up=up+?,down=down+? WHERE name=?",(u,d,n))
                g=got.setdefault(n,[0,0])
                g[0]+=u
                g[1]+=d
                if u+d>=ACTIVE_MIN:
                    ACTIVE[n]=now
        c.commit()
        for n,(u,d) in got.items():
            b=SP_B.setdefault(n,[0,0])
            b[0]+=u
            b[1]+=d
        if now-SP_T>=8:
            dt=now-SP_T
            SPEED={n:(b[0]/dt,b[1]/dt,now) for n,b in SP_B.items()}
            SP_B.clear()
            SP_T=now
def is_live(n,proto,status,conn):
    if status!="active":
        return False
    if proto=="ssh":
        return conn>0
    return time.time()-ACTIVE.get(n,0)<ACTIVE_TTL
def last_seen(n):
    return int(max(SEEN.get(n,0),ACTIVE.get(n,0)))
def is_flow(n,proto,live):
    """Connected AND data moving: for SSH at least one session passed data in the last seconds (an idle session is only connected)."""
    if not live:
        return False
    return CONN.get(n,{}).get("act",0)>0 if proto=="ssh" else True
def speed_of(n):
    sp=SPEED.get(n)
    if not sp or time.time()-sp[2]>SPEED_TTL:
        return 0,0
    return int(sp[0]),int(sp[1])
def page_url(key):
    if panel_domain_on():
        return "https://%s/%s"%(panel_domain(),key)
    return "%s://%s:%d/%s"%("https" if panel_https() else "http",host(),panel_port(),key)
def public_on():
    return get("public_page","0")=="1"
def token_mode():
    return get("public_token","0")=="1"
PUB_GROUPS=(("state",("name","status","conn")),("time",("left","expires","created")),("data",("used","limit","remaining","percent","updown","speed")),("dev",("dev_limit","dev_active","via","seen")),("acc",("protocol","server","location")))
PUB_FIELDS=tuple(f for g in PUB_GROUPS for f in g[1])
PUB_STYLES=("classic","sections","visual")
def pub_style():
    v=get("public_style","visual")
    return v if v in PUB_STYLES else "sections"
def pub_hidden():
    return {f for f in get("public_hide","").split(",") if f in PUB_FIELDS}
def pub_restrict_own():
    return get("public_restrict","1")=="1"
def pub_visible(r):
    """Fields of the public page an account may show: an account whose own page switch is on is exempt from the list when the
    "restrict individually enabled pages" option is off."""
    if r["public"] and not pub_restrict_own():
        return list(PUB_FIELDS)
    h=pub_hidden()
    return [f for f in PUB_FIELDS if f not in h]
def public_row(key):
    key=(key or "").lower()
    c=db()
    try:
        if TOKEN_RE.fullmatch(key):
            r=c.execute("SELECT * FROM accounts WHERE ptoken=?",(key,)).fetchone()
        elif NAME_RE.fullmatch(key) and key not in RESERVED and not token_mode():
            r=c.execute("SELECT * FROM accounts WHERE name=?",(key,)).fetchone()
        else:
            r=None
    finally:
        c.close()
    if r and (public_on() or r["public"]):
        return r
    return None
def client_of(r):
    if r["proto"]=="trojan":
        return {"password":r["secret"],"email":r["name"],"level":0}
    o={"id":r["secret"],"email":r["name"],"level":0}
    if r["proto"]=="vmess":
        o["alterId"]=0
    return o
def placeholder(sk,p,m):
    h=uuid.uuid5(uuid.NAMESPACE_URL,sk+p+m)
    e="placeholder-%s-%s"%(p,m)
    if p=="trojan":
        return {"password":h.hex,"email":e,"level":0}
    o={"id":str(h),"email":e,"level":0}
    if p=="vmess":
        o["alterId"]=0
    return o
def xray_conf(c):
    sk=get("secret_key")
    cl={(p,m,n):[] for p in V2 for m in MODES for n in V2NETS}
    for r in c.execute("SELECT * FROM accounts WHERE status='active' AND node='' AND proto IN ('vless','vmess','trojan') ORDER BY name"):
        net=r["transport"] if r["transport"] in V2NETS else "ws"
        for m in (MODES if r["tls"]=="both" else (r["tls"],)):
            if (r["proto"],m,net) in cl:
                cl[(r["proto"],m,net)].append(client_of(r))
    inb=[{"tag":"api","listen":"127.0.0.1","port":10085,"protocol":"dokodemo-door","settings":{"address":"127.0.0.1"}}]
    for p in V2:
        for m in MODES:
            for net in V2NETS:
                st={"clients":cl[(p,m,net)] or [placeholder(sk,p,m+"-"+net if net!="ws" else m)]}
                if p=="vless":
                    st["decryption"]="none"
                if net=="ws":
                    ss={"network":"ws","wsSettings":{"path":"/"+p}}
                    tag,port=p+"-"+m,PORTS[(p,m)]
                elif net=="grpc":
                    ss={"network":"grpc","grpcSettings":{"serviceName":p+"-grpc"}}
                    tag,port=p+"-"+m+"-grpc",GPORTS[(p,m)]
                else:
                    ss={"network":"xhttp","xhttpSettings":{"path":"/"+p+"-xhttp","mode":"auto"}}
                    tag,port=p+"-"+m+"-xhttp",XPORTS[(p,m)]
                inb.append({"tag":tag,"listen":"127.0.0.1","port":port,"protocol":p,"settings":st,"streamSettings":ss})
    return {
        "log":{"access":"none","loglevel":"warning"},
        "stats":{},
        "api":{"tag":"api","services":["StatsService","HandlerService","RoutingService"]},
        "policy":{"levels":{"0":{"statsUserUplink":True,"statsUserDownlink":True}}},
        "inbounds":inb,
        "outbounds":[{"tag":"direct","protocol":"freedom"},{"tag":"block","protocol":"blackhole"}],
        "routing":{"domainStrategy":"IPIfNonMatch","rules":[
            {"type":"field","inboundTag":["api"],"outboundTag":"api"},
            {"type":"field","ip":["geoip:private"],"outboundTag":"block"}]}}
def read_cfg():
    try:
        with open(XCONF) as f:
            return json.load(f)
    except (OSError,ValueError):
        return None
def write_cfg_text(txt):
    try:
        with open(XCONF) as f:
            if f.read()==txt:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(XCONF),exist_ok=True)
    tmp=XCONF+".tmp"
    with open(tmp,"w") as f:
        f.write(txt)
    os.chmod(tmp,0o640)
    shutil.chown(tmp,"root","xray")
    os.replace(tmp,XCONF)
    return True
def write_xray_conf(c):
    return write_cfg_text(json.dumps(xray_conf(c),indent=1,sort_keys=True))
def cfg_clients(cfg):
    out={}
    for ib in cfg.get("inbounds",[]):
        cl=ib.get("settings",{}).get("clients")
        if cl is not None:
            out[ib["tag"]]={x["email"]:x for x in cl if not x["email"].startswith("placeholder-")}
    return out
def cfg_struct(cfg):
    o=json.loads(json.dumps(cfg))
    for ib in o.get("inbounds",[]):
        if "clients" in ib.get("settings",{}):
            ib["settings"]["clients"]=[]
    return o
def restart_xray(c):
    if not comp_on("xray"):
        return
    if xray_running():
        collect(c)
    sh(["systemctl","restart","xray"])
def hot(rm,add):
    return False
    for tag,emails in rm.items():
        r=sh([XBIN,"api","rmu","-s",XAPI,"-tag="+tag]+emails)
        if r.returncode:
            print("xray rmu failed:",r.stdout,r.stderr,file=sys.stderr)
            return False
    for tag,cl in add.items():
        p=tag.split("-")[0]
        st={"clients":cl}
        if p=="vless":
            st["decryption"]="none"
        fd,path=tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd,"w") as f:
            json.dump({"inbounds":[{"tag":tag,"protocol":p,"settings":st}]},f)
        r=sh([XBIN,"api","adu","-s",XAPI,path])
        os.unlink(path)
        if r.returncode:
            print("xray adu failed:",r.stdout,r.stderr,file=sys.stderr)
            return False
    return True
def xray_sync(c):
    global RUN
    with LOCK:
        if not comp_on("xray"):
            return
        cfg=xray_conf(c)
        old=read_cfg()
        run=xray_running()
        want=cfg_clients(cfg)
        if run and RUN is None and old is not None:
            RUN=cfg_clients(old)
        write_cfg_text(json.dumps(cfg,indent=1,sort_keys=True))
        if not run or old is None or RUN is None or cfg_struct(old)!=cfg_struct(cfg):
            restart_xray(c)
            RUN=want
            return
        rm={}
        add={}
        for tag,w in want.items():
            cur=RUN.get(tag,{})
            for e,x in cur.items():
                if w.get(e)!=x:
                    rm.setdefault(tag,[]).append(e)
            for e,x in w.items():
                if cur.get(e)!=x:
                    add.setdefault(tag,[]).append(x)
        if not rm and not add:
            return
        if not hot(rm,add):
            restart_xray(c)
        RUN=want
def reconcile(c):
    with LOCK:
        now=int(time.time())
        for r in c.execute("SELECT * FROM accounts").fetchall():
            new=calc(r,now)
            if new==r["status"]:
                continue
            c.execute("UPDATE accounts SET status=? WHERE name=?",(new,r["name"]))
            c.commit()
            if r["proto"]=="ssh" and not r["node"]:
                ssh_lock(r["name"],new!="active")
        c.commit()
        xray_sync(c)
def month_key():
    return pnow().strftime("%Y-%m")
def monthly_reset(c):
    """Accounts with the monthly switch on get their usage back to zero when a new month starts (panel time zone).
    Turning the switch on mid-month only records the current month, it never resets at once."""
    if nodes.NODEM[0]:
        return
    cur=month_key()
    with LOCK:
        rows=c.execute("SELECT name,mkey FROM accounts WHERE monthly=1 AND mkey!=?",(cur,)).fetchall()
        if not rows:
            return
        collect(c)
        for r in rows:
            if r["mkey"]:
                c.execute("UPDATE accounts SET up=0,down=0,mkey=?,rev=rev+1,ctr=ctr+1 WHERE name=?",(cur,r["name"]))
                audit("account-monthly-reset",r["name"])
            else:
                c.execute("UPDATE accounts SET mkey=? WHERE name=?",(cur,r["name"]))
        c.commit()
        reconcile(c)
def apply_components(c):
    with LOCK:
        off=combos_off()
        for comp in ("wsbridge","udpcustom"):
            if not comp_installed(comp):
                continue
            u=COMP_UNIT[comp]
            if comp_enabled(comp,off):
                if not svc_active(u):
                    sh(["systemctl","enable","--now",u])
            else:
                sh(["systemctl","disable","--now",u])
        dns_zones_write(off)
        vaydns_sync(off)
        slowdns_sync(off)
        if comp_installed("xray"):
            if comp_enabled("xray",off):
                sh(["systemctl","enable","xray"])
                xray_sync(c)
            else:
                if xray_running():
                    collect(c)
                sh(["systemctl","disable","--now","xray"])
DAYS={"last":""}
def pnow():
    try:
        z=ZoneInfo(panel_tz())
    except Exception:
        z=timezone.utc
    return datetime.now(z)
def daily_add(drx,dtx):
    if drx<=0 and dtx<=0:
        return
    n=pnow()
    d=n.strftime("%Y-%m-%d")
    c=db()
    try:
        c.execute("INSERT INTO daily(d,rx,tx) VALUES(?,?,?) ON CONFLICT(d) DO UPDATE SET rx=rx+excluded.rx,tx=tx+excluded.tx",(d,max(0,drx),max(0,dtx)))
        if DAYS["last"]!=d:
            c.execute("DELETE FROM daily WHERE d<?",((n-timedelta(days=400)).strftime("%Y-%m-%d"),))
            DAYS["last"]=d
        c.commit()
    finally:
        c.close()
def month_days():
    n=pnow()
    dim=calendar.monthrange(n.year,n.month)[1]
    rx=[0]*dim
    tx=[0]*dim
    c=db()
    try:
        for r in c.execute("SELECT d,rx,tx FROM daily WHERE d LIKE ?",("%04d-%02d-%%"%(n.year,n.month),)):
            i=int(r["d"][8:10])-1
            if 0<=i<dim:
                rx[i]=r["rx"]
                tx[i]=r["tx"]
    finally:
        c.close()
    return {"y":n.year,"m":n.month,"today":n.day,"dim":dim,"rx":rx,"tx":tx}
def track_traffic():
    rx,tx=net_totals()
    s=gets("month","m_rx","m_tx","m_off","last_rx","last_tx")
    cur=time.strftime("%Y-%m",time.gmtime())
    m_rx=int(s.get("m_rx",0))
    m_tx=int(s.get("m_tx",0))
    off=int(s.get("m_off",0))
    if s.get("month")!=cur:
        m_rx=m_tx=off=0
    drx=dtx=0
    if "last_rx" in s:
        lr=int(s["last_rx"])
        lt=int(s["last_tx"])
        drx=rx-lr if rx>=lr else rx
        dtx=tx-lt if tx>=lt else tx
        m_rx+=drx
        m_tx+=dtx
    puts({"month":cur,"m_rx":m_rx,"m_tx":m_tx,"m_off":off,"last_rx":rx,"last_tx":tx})
    try:
        daily_add(drx,dtx)
    except Exception:
        traceback.print_exc()
CONN_MODES=("sessions","ips","active","hwid")
CONN_KEY={"sessions":"sess","ips":"ips","active":"act","hwid":"hw"}
CONN_MODE=["ips"]
CONN_TOTAL={"n":0,"sess":0,"ips":0,"act":0,"hw":0}
# ---- HWID counting: the account owner's own app reports a permanent device id ----
# The app calls /api/hwid every ~30 s while its tunnel is up (and once more with bye=1 when it disconnects).
# A device is connected while its last beat is younger than HW_TTL; many sessions of one device share one id and count once.
HW={}          # account -> {hwid: [first beat, last beat, client ip, beats]}
HW_LOCK=threading.Lock()
HW_TTL=75
HW_MAX=64      # distinct ids kept per account (a flood cannot grow the table)
HW_RE=re.compile(r"^[A-Za-z0-9._:-]{8,128}$")
HW_RATE={}     # ip -> [requests in the window, window start]
HW_BAD={}      # ip -> [rejected requests, first]
def hw_live(n,now=None):
    now=now or time.time()
    with HW_LOCK:
        return {h:list(v) for h,v in HW.get(n,{}).items() if now-v[1]<=HW_TTL}
def hw_purge(now):
    with HW_LOCK:
        for n in list(HW):
            d=HW[n]
            for h in [h for h,v in d.items() if now-v[1]>HW_TTL*4]:
                d.pop(h,None)
            if not d:
                HW.pop(n,None)
        for tbl,win in ((HW_RATE,60),(HW_BAD,600)):
            for k in [k for k,v in tbl.items() if now-v[1]>win]:
                tbl.pop(k,None)
def hw_list(d):
    return sorted(([h,v[2],int(v[0]),int(v[1])] for h,v in d.items()),key=lambda x:x[2])
def conn_merge(ss,lg):
    """sshd sessions of one account (+ its live UDP Custom log sessions [(ip, last data burst)]) -> one session list.
    UDP Custom that reaches sshd is already among the sshd sessions (adding the log again would count it twice);
    when no sshd session stands behind it the log sessions are the only record."""
    ua=[s for s in ss if s["via"]=="udp"]
    rest=[s for s in ss if s["via"]!="udp"]
    now=time.time()
    if any(s["age"]>4 for s in ua):
        ips=[]
        for ip,_ in lg:
            if ip not in ips:
                ips.append(ip)
        ips=ips[:len(ua)]
        for i,s in enumerate(ua):
            s["ip"]=ips[min(i,len(ips)-1)] if ips else "-"
        out=rest+ua
    else:
        out=rest+[{"pid":None,"st":0,"ip":ip,"via":"udp","act":now-dt<UDP_ACT_WIN,"age":9999.0} for ip,dt in lg]
    out.sort(key=lambda s:(s["st"],s["pid"] or 0))
    return out
def conn_counts(ss):
    ips=set()
    unk=0
    act=0
    by={}
    for s in ss:
        if s["ip"] in ("-",""):
            unk+=1
        else:
            ips.add(s["ip"])
        if s["act"]:
            act+=1
        by[s["via"]]=by.get(s["via"],0)+1
    return {"sess":len(ss),"ips":len(ips)+unk,"act":act,"ip_list":sorted(ips),"unk":unk,"by":by}
def conn_over(ss,L,mode):
    """(number of connections in the limit's own unit, sessions to cut): the oldest L stay."""
    es=[s for s in ss if s["pid"]]
    if mode=="ips":
        groups=[]
        idx={}
        for s in es:
            k=s["ip"] if s["ip"] not in ("-","") else ("pid",s["pid"])
            if k not in idx:
                idx[k]=len(groups)
                groups.append([])
            groups[idx[k]].append(s)
        return len(groups),[s for g in groups[L:] for s in g]
    return len(es),es[L:]
def conn_cycle():
    global CONN
    c=db()
    try:
        rows=c.execute("SELECT name,proto,uid,status,conn_limit,transport FROM accounts WHERE node=''").fetchall()
        m=c.execute("SELECT v FROM settings WHERE k='conn_mode'").fetchone()
    finally:
        c.close()
    mode=m["v"] if m and m["v"] in CONN_MODES else "ips"
    CONN_MODE[0]=mode
    key=CONN_KEY[mode]
    srows=[r for r in rows if r["proto"]=="ssh"]
    um={r["uid"]:r for r in srows if r["uid"] is not None}
    scanned=sshconn.scan(um)
    udp={}
    for src,u,dt in udp_live():
        udp.setdefault(u,[]).append((src.rpartition(":")[0].strip("[]"),dt))
    new={}
    all_ips=set()
    tot={"sess":0,"ips":0,"act":0,"hw":0}
    for r in srows:
        n=r["name"]
        ss=[dict(x) for x in scanned.get(r["uid"],[])] if r["uid"] is not None else []
        lg=udp.get(n,[])
        if not ss and not lg:
            continue
        ss=conn_merge(ss,lg)
        e=conn_counts(ss)
        e["hw"]=e["ips"]
        if mode=="hwid" and r["transport"]!="udp":
            # sessions of one device share its id: the count is the live ids (never more than the real sshd sessions);
            # a UDP Custom session, or an account whose app does not report ids yet, keeps the IP counting
            real=[x for x in ss if x["via"]!="udp"]
            hwl=hw_live(n)
            if hwl and real:
                e["hw"]=min(len(hwl),len(real))+len({x["ip"] for x in ss if x["via"]=="udp"})
                e["hwm"]=True
                e["hwl"]=hw_list(hwl)
        e["n"]=e[key]
        new[n]=e
        all_ips.update(e["ip_list"])
        tot["sess"]+=e["sess"]
        tot["act"]+=e["act"]
        tot["ips"]+=e["unk"]
        tot["hw"]+=e["hw"]
        L=r["conn_limit"]
        if L and r["status"]=="active":
            if mode=="hwid" and e.get("hwm"):
                es=[x for x in ss if x["pid"]]
                cnt=e["hw"]
                over=es[-(cnt-L):] if cnt>L and es else []
            else:
                cnt,over=conn_over(ss,L,"ips" if mode=="hwid" else mode)
            if cnt>L:
                SSH_OVER[n]=SSH_OVER.get(n,0)+1
                if SSH_OVER[n]>=2:
                    for s in over:
                        sshconn.kill(s["pid"])
            else:
                SSH_OVER.pop(n,None)
        else:
            SSH_OVER.pop(n,None)
    now=time.time()
    if mode=="hwid":
        for r in rows:
            if r["proto"] in ("vless","vmess","trojan") and r["status"]=="active":
                hwl=hw_live(r["name"],now)
                if hwl:
                    ipl=sorted({v[2] for v in hwl.values() if v[2] not in ("-","")})
                    new[r["name"]]={"sess":0,"ips":len(ipl),"act":0,"ip_list":ipl,"unk":0,"by":{},"hw":len(hwl),"n":len(hwl),"hwm":True,"hwl":hw_list(hwl)}
                    tot["hw"]+=len(hwl)
    hw_purge(now)
    tot["ips"]+=len(all_ips)
    tot["n"]=tot[key]
    for n in [n for n in SSH_OVER if n not in new]:
        SSH_OVER.pop(n,None)
    CONN_TOTAL.clear()
    CONN_TOTAL.update(tot)
    for n,v in new.items():
        if v.get("sess",0)>0 or v.get("hw",0)>0:
            SEEN[n]=now
    if len(SEEN)>CONN_MAX*20:
        SEEN.clear()
    CONN=new
def conn_x(n):
    cn=CONN.get(n,{})
    return {"sessions":cn.get("sess",0),"ips":cn.get("ips",0),"active":cn.get("act",0),"hwid":cn.get("hw",0) if cn.get("hwm") else None}
def conn_worker():
    while True:
        time.sleep(1)
        try:
            conn_cycle()
        except Exception:
            traceback.print_exc()
def worker():
    n=0
    while True:
        time.sleep(10)
        n+=1
        try:
            track_traffic()
            with LOCK:
                c=db()
                try:
                    collect(c)
                    if dns_sig()!=DNSSIG[0]:
                        nft_apply(c)
                    if n%3==0:
                        monthly_reset(c)
                        reconcile(c)
                finally:
                    c.close()
        except Exception:
            traceback.print_exc()
def err(code,status=400,detail=None):
    return jsonify(error=code,detail=detail),status
TZ_AREAS=("Africa","America","Antarctica","Arctic","Asia","Atlantic","Australia","Europe","Indian","Pacific")
TZ_LIST=[]
def tz_ok(n):
    try:
        ZoneInfo(n)
        return True
    except Exception:
        return False
def tz_list():
    if not TZ_LIST:
        try:
            TZ_LIST.extend(sorted(n for n in available_timezones() if n.split("/")[0] in TZ_AREAS and "/" in n))
        except Exception:
            pass
    return TZ_LIST
def server_tz():
    v=""
    try:
        with open("/etc/timezone") as f:
            v=f.read().strip()
    except OSError:
        pass
    if not v:
        try:
            p=os.path.realpath("/etc/localtime")
            if "/zoneinfo/" in p:
                v=p.split("/zoneinfo/",1)[1]
        except OSError:
            pass
    return v if v and tz_ok(v) else "UTC"
def tz_region():
    v=get("tz","")
    return v if v and tz_ok(v) else server_tz()
def panel_tz():
    return "UTC" if get("tz_utc","0")=="1" else tz_region()
def midnight_exp():
    try:
        z=ZoneInfo(panel_tz())
    except Exception:
        z=timezone.utc
    m=(datetime.now(z)+timedelta(days=1)).replace(hour=0,minute=0,second=0,microsecond=0)
    return int(m.timestamp())
SESS_MODES={"midnight":0,"24h":86400,"48h":172800,"7d":604800,"never":-1}
def sess_mode():
    v=get("sess_mode","midnight")
    return v if v in SESS_MODES else "midnight"
def session_exp():
    m=sess_mode()
    if m=="midnight":
        return midnight_exp()
    if m=="never":
        return 0
    return int(time.time())+SESS_MODES[m]
def ua_info(ua):
    ua=str(ua or "")[:400]
    l=ua.lower()
    if "ipad" in l or "tablet" in l or ("android" in l and "mobile" not in l):
        dev="tablet"
    elif "iphone" in l or "ipod" in l or "mobi" in l:
        dev="mobile"
    elif ua:
        dev="desktop"
    else:
        dev="unknown"
    if "windows" in l:
        o="Windows"
    elif "android" in l:
        o="Android"
    elif "iphone" in l or "ipad" in l or "ipod" in l:
        o="iOS"
    elif "cros" in l:
        o="ChromeOS"
    elif "mac os x" in l or "macintosh" in l:
        o="macOS"
    elif "linux" in l or "x11" in l:
        o="Linux"
    else:
        o=""
    br=""
    for key,name in (("edgios/","Edge"),("edga/","Edge"),("edg/","Edge"),("opr/","Opera"),("opios/","Opera"),("samsungbrowser/","Samsung Internet"),("fxios/","Firefox"),("firefox/","Firefox"),("crios/","Chrome"),("chrome/","Chrome"),("version/","Safari")):
        i=l.find(key)
        if i>=0:
            if name=="Safari" and "safari/" not in l:
                continue
            m=re.match(r"\d+",l[i+len(key):])
            br=name+(" "+m.group(0) if m else "")
            break
    if not br:
        if "curl/" in l:
            br="curl"
        elif ua:
            br=re.sub(r"[^A-Za-z0-9 ._/+-]","",ua.split(" ")[0])[:24]
    return dev,o,br
def log_login(ok,ip):
    try:
        now=int(time.time())
        c=db()
        c.execute("INSERT INTO login_log(ts,ok,ip) VALUES(?,?,?)",(now,1 if ok else 0,ip[:45]))
        c.execute("DELETE FROM login_log WHERE ts<?",(now-30*86400,))
        c.commit()
        c.close()
    except sqlite3.Error:
        pass
def create_session(sid,ip):
    now=int(time.time())
    dev,o,br=ua_info(request.headers.get("User-Agent",""))
    c=db()
    c.execute("DELETE FROM sessions WHERE created<? AND (ended>0 OR (exp>0 AND exp<?))",(now-30*86400,now))
    c.execute("INSERT INTO sessions(id,created,last,exp,ended,why,ip,dev,os,br) VALUES(?,?,?,?,0,'',?,?,?,?)",(sid,now,now,session_exp(),ip[:45],dev,o,br))
    c.commit()
    c.close()
def valid_session():
    sid=session.get("sid")
    sv=get("sess_ver","")
    if not (session.get("u") and sid and sv and hmac.compare_digest(str(session.get("sv","")),sv)):
        return False
    now=int(time.time())
    c=db()
    try:
        r=c.execute("SELECT exp,ended,last FROM sessions WHERE id=?",(str(sid),)).fetchone()
        if not r or r["ended"] or (r["exp"] and r["exp"]<=now):
            return False
        if now-r["last"]>=30:
            c.execute("UPDATE sessions SET last=? WHERE id=?",(now,str(sid)))
            c.commit()
    finally:
        c.close()
    return True
# ---- two-step verification (TOTP, RFC 6238: SHA-1, 6 digits, 30 s) ----
TOTP_PENDING={}
def totp_secret():
    return get("totp_secret","")
def totp_at(secret,counter):
    key=base64.b32decode(secret)
    h=hmac.new(key,struct.pack(">Q",counter),"sha1").digest()
    o=h[-1]&15
    return "%06d"%((struct.unpack(">I",h[o:o+4])[0]&0x7fffffff)%1000000)
def totp_verify(secret,code,last=0):
    code=re.sub(r"\s","",str(code or ""))
    if not re.fullmatch(r"[0-9]{6}",code):
        return None
    c=int(time.time()//30)
    hit=None
    for k in (-1,0,1):
        if hmac.compare_digest(totp_at(secret,c+k),code) and c+k>last:
            hit=c+k
    return hit
def code_check(code):
    """Second factor for sensitive actions. Returns '' when 2FA is off or the code is right."""
    sec=totp_secret()
    if not sec:
        return ""
    key="2fa:"+client_ip()
    if blocked(key):
        return "too_many"
    if totp_verify(sec,code) is None:
        fail(key)
        audit("2fa-check-failed")
        return "bad_code"
    FAILS.pop(key,None)
    return ""
def qr_uri(text):
    try:
        import segno
        buf=io.BytesIO()
        segno.make(text,error="m").save(buf,kind="svg",scale=5,border=2,dark="#000000",light="#ffffff",xmldecl=False)
        return "data:image/svg+xml;base64,"+base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return ""
def audit(ev,detail=""):
    try:
        ip=client_ip() if has_request_context() else "-"
        line="%s ip=%s %s %s"%(time.strftime("%Y-%m-%d %H:%M:%S%z"),re.sub(r"[^0-9A-Fa-f:.\-]","",ip)[:45] or "-",ev,re.sub(r"[\x00-\x1f\x7f]"," ",str(detail))[:200])
        try:
            if os.path.getsize(AUDIT)>10*1024*1024:
                os.replace(AUDIT,AUDIT+".1")
        except OSError:
            pass
        fd=os.open(AUDIT,os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600)
        with os.fdopen(fd,"a",encoding="utf-8") as f:
            f.write(line+"\n")
    except Exception:
        pass
def pw_check(pw):
    key="pw:"+client_ip()
    if blocked(key):
        return "too_many"
    if check_password_hash(get("admin_hash",""),pw):
        FAILS.pop(key,None)
        return ""
    fail(key)
    audit("password-check-failed")
    return "wrong_password"
def auth(f):
    @functools.wraps(f)
    def w(*a,**k):
        if not valid_session():
            return err("unauthorized",401)
        if request.method!="GET" and not hmac.compare_digest(request.headers.get("X-CSRF",""),session.get("csrf","")):
            return err("csrf",403)
        return f(*a,**k)
    return w
def client_ip():
    return request.headers.get("X-Real-IP") or request.remote_addr or "-"
def blocked(ip):
    f=FAILS.get(ip)
    return bool(f and f[0]>=5 and time.time()-f[1]<900)
def fail(ip):
    now=time.time()
    for k in [k for k,v in FAILS.items() if now-v[1]>900]:
        FAILS.pop(k,None)
    if len(FAILS)>20000:
        FAILS.clear()
    f=FAILS.get(ip,[0,now])
    FAILS[ip]=[f[0]+1,now]
@app.before_request
def node_gate():
    if nodes.NODEM[0] and not (request.path=="/login" and request.method=="GET"):
        return Response("This server is managed by a master panel.",404)
@app.after_request
def headers(r):
    if request.path.startswith("/static/fa/"):
        r.headers["Cache-Control"]="public, max-age=604800"
    else:
        r.headers["Cache-Control"]="no-store"
    return r
def login_page(step=1,e="",code=200):
    return render_template("login.html",csrf=session["csrf"],err=e,version=VERSION,step=step),code
def finish_login(ip,u=""):
    FAILS.pop(ip,None)
    session.clear()
    session.permanent=True
    sid=secrets.token_hex(16)
    session["u"]=1
    session["sid"]=sid
    session["csrf"]=secrets.token_hex(16)
    session["sv"]=get("sess_ver","")
    create_session(sid,ip)
    log_login(True,ip)
    audit("login-ok",u[:32])
    return redirect("/")
@app.route("/login",methods=["GET","POST"])
def login():
    if not session.get("csrf"):
        session["csrf"]=secrets.token_hex(16)
    if request.method=="GET":
        session.pop("p2",None)
        return login_page()
    ip=client_ip()
    step2=request.form.get("step")=="2"
    if blocked(ip):
        return login_page(2 if step2 and session.get("p2") else 1,"too_many",429)
    if not hmac.compare_digest(request.form.get("csrf",""),session["csrf"]):
        return login_page(1,"session_expired",403)
    if step2:
        p=session.get("p2")
        sec=totp_secret()
        if not p or p.get("exp",0)<time.time() or not sec:
            session.pop("p2",None)
            return login_page(1,"session_expired",403)
        n=totp_verify(sec,request.form.get("code",""),int(get("totp_last","0") or 0))
        if n is None:
            fail(ip)
            log_login(False,ip)
            audit("login-2fa-failed")
            p["n"]=p.get("n",0)+1
            time.sleep(0.5)
            if p["n"]>=5:
                session.pop("p2",None)
                return login_page(1,"bad_code",401)
            session["p2"]=p
            return login_page(2,"bad_code",401)
        put("totp_last",n)
        session.pop("p2",None)
        return finish_login(ip,"2fa")
    u=request.form.get("username","")
    p=request.form.get("password","")
    ok_u=hmac.compare_digest(u.encode(),get("admin_user","").encode())
    ok_p=check_password_hash(get("admin_hash",""),p)
    if ok_u and ok_p:
        if totp_secret():
            session["p2"]={"exp":time.time()+300,"n":0}
            return login_page(2)
        return finish_login(ip,u)
    fail(ip)
    log_login(False,ip)
    audit("login-failed",u[:32])
    time.sleep(0.5)
    return login_page(1,"bad_login",401)
@app.get("/")
def index():
    if not valid_session():
        return redirect("/login")
    return render_template("index.html",csrf=session["csrf"],domain=get("domain",""),version=VERSION,tz=panel_tz())
@app.post("/api/logout")
@auth
def logout():
    audit("logout")
    end_sessions("logout",session.get("sid"))
    session.clear()
    return jsonify(ok=True)
@app.post("/api/password")
@auth
def change_password():
    d=request.get_json(silent=True) or {}
    old=str(d.get("old",""))
    new=str(d.get("new",""))
    e=pw_check(old) or code_check(d.get("code"))
    if e:
        return err(e,429 if e=="too_many" else 400)
    if len(new)<10 or len(new)>128:
        return err("short_password")
    put("admin_hash",generate_password_hash(new))
    rotate_sessions()
    audit("password-changed")
    session.clear()
    return jsonify(ok=True)
@app.get("/api/sessions")
@auth
def sessions_get():
    rng=request.args.get("range")
    span=7*86400 if rng=="7d" else 86400
    now=int(time.time())
    cut=now-span
    cur=session.get("sid")
    c=db()
    try:
        rows=c.execute("SELECT * FROM sessions WHERE created>=? OR last>=? OR (ended=0 AND (exp=0 OR exp>?)) ORDER BY created DESC LIMIT 200",(cut,cut,now)).fetchall()
        st=c.execute("SELECT SUM(ok=1) AS a,SUM(ok=0) AS b FROM login_log WHERE ts>=?",(cut,)).fetchone()
    finally:
        c.close()
    out=[]
    for r in rows:
        live=not r["ended"] and (not r["exp"] or r["exp"]>now)
        out.append({"id":r["id"],"created":r["created"],"last":r["last"],"exp":r["exp"],"ended":r["ended"],"why":r["why"] if r["ended"] else ("expired" if not live else ""),"live":live,"current":r["id"]==cur,"ip":r["ip"],"dev":r["dev"],"os":r["os"],"br":r["br"]})
    return jsonify(sessions=out,ok_n=int(st["a"] or 0),fail_n=int(st["b"] or 0),now=now,mode=sess_mode(),totp_on=bool(totp_secret()))
@app.post("/api/sessions/close")
@auth
def sessions_close():
    d=request.get_json(silent=True) or {}
    sid=str(d.get("id",""))
    if not re.fullmatch(r"[0-9a-f]{32}",sid):
        return err("bad_values")
    if not end_sessions("closed",sid):
        return err("not_found",404)
    audit("session-closed","current" if sid==session.get("sid") else "other")
    if sid==session.get("sid"):
        session.clear()
    return jsonify(ok=True)
@app.post("/api/sessions/clear")
@auth
def sessions_clear():
    c=db()
    try:
        n=c.execute("DELETE FROM sessions WHERE id!=?",(str(session.get("sid")),)).rowcount
        c.commit()
    finally:
        c.close()
    audit("sessions-cleared",str(n))
    return jsonify(ok=True,n=n)
@app.post("/api/2fa/setup")
@auth
def tfa_setup():
    if totp_secret():
        return err("tfa_on")
    sec=base64.b32encode(secrets.token_bytes(20)).decode()
    sid=session.get("sid")
    now=time.time()
    for k in [k for k,v in TOTP_PENDING.items() if v[1]<now]:
        TOTP_PENDING.pop(k,None)
    TOTP_PENDING[sid]=(sec,now+600)
    issuer="isile"+((" "+host()) if host() else "")
    label=quote(issuer+":"+get("admin_user","admin"))
    uri="otpauth://totp/%s?secret=%s&issuer=%s&algorithm=SHA1&digits=6&period=30"%(label,sec,quote(issuer))
    return jsonify(secret=sec,uri=uri,qr=qr_uri(uri))
@app.post("/api/2fa/enable")
@auth
def tfa_enable():
    d=request.get_json(silent=True) or {}
    p=TOTP_PENDING.get(session.get("sid"))
    if totp_secret():
        return err("tfa_on")
    if not p or p[1]<time.time():
        return err("session_expired")
    key="2fa:"+client_ip()
    if blocked(key):
        return err("too_many",429)
    n=totp_verify(p[0],d.get("code"))
    if n is None:
        fail(key)
        return err("bad_code")
    FAILS.pop(key,None)
    puts({"totp_secret":p[0],"totp_last":n})
    TOTP_PENDING.pop(session.get("sid"),None)
    audit("2fa-enabled")
    return jsonify(ok=True)
@app.post("/api/2fa/disable")
@auth
def tfa_disable():
    d=request.get_json(silent=True) or {}
    e=pw_check(str(d.get("password","")))
    if e:
        return err(e,429 if e=="too_many" else 400)
    c=db()
    c.execute("DELETE FROM settings WHERE k IN ('totp_secret','totp_last')")
    c.commit()
    c.close()
    audit("2fa-disabled")
    return jsonify(ok=True)
def cpu_pct():
    with open("/proc/stat") as f:
        v=[int(x) for x in f.readline().split()[1:]]
    idle=v[3]+v[4]
    tot=sum(v)
    last=CPU.get("l")
    CPU["l"]=(idle,tot)
    if not last or tot==last[1]:
        return 0.0
    return round(max(0.0,min(100.0,100*(1-(idle-last[0])/(tot-last[1])))),1)
def cpu_cores():
    out=[]
    last=CPU.get("c",{})
    cur={}
    with open("/proc/stat") as f:
        for l in f:
            p=l.split()
            if not p or not p[0].startswith("cpu") or not p[0][3:].isdigit():
                continue
            v=[int(x) for x in p[1:]]
            idle=v[3]+v[4]
            tot=sum(v)
            cur[p[0]]=(idle,tot)
            o=last.get(p[0])
            out.append(0.0 if not o or tot==o[1] else round(max(0.0,min(100.0,100*(1-(idle-o[0])/(tot-o[1])))),1))
    CPU["c"]=cur
    return out
def net_totals():
    rx=tx=0
    with open("/proc/net/dev") as f:
        for l in list(f)[2:]:
            n,_,v=l.partition(":")
            if n.strip()=="lo":
                continue
            p=v.split()
            if len(p)>=9:
                rx+=int(p[0])
                tx+=int(p[8])
    return rx,tx
def month_info():
    s=gets("m_rx","m_tx","m_off","cap_gb","cap_basis")
    rx=int(s.get("m_rx",0))
    tx=int(s.get("m_tx",0))
    off=int(s.get("m_off",0))
    basis=s.get("cap_basis","total")
    used=max(0,(tx if basis=="out" else rx+tx)+off)
    return {"month_rx":rx,"month_tx":tx,"month_used":used,"cap_gb":float(s.get("cap_gb",0) or 0),"cap_basis":basis}
SSHP={"v":None}
def ssh_port():
    if SSHP["v"] is None:
        p=22
        try:
            m=re.search(r"^port (\d+)",sh(["sshd","-T"]).stdout,re.M)
            if m:
                p=int(m.group(1))
        except Exception:
            pass
        SSHP["v"]=p
    return SSHP["v"]
def listening_ports():
    out=set()
    for f in ("/proc/net/tcp","/proc/net/tcp6"):
        try:
            with open(f) as fh:
                for l in list(fh)[1:]:
                    p=l.split()
                    if len(p)<4 or p[3]!="0A":
                        continue
                    a,_,pt=p[1].rpartition(":")
                    if a in ("0100007F","00000000000000000000000001000000"):
                        continue
                    out.add(int(pt,16))
        except OSError:
            pass
    return out
def listening_udp():
    out=set()
    for f in ("/proc/net/udp","/proc/net/udp6"):
        try:
            with open(f) as fh:
                for l in list(fh)[1:]:
                    p=l.split()
                    if len(p)<4 or p[3]!="07":
                        continue
                    a,_,pt=p[1].rpartition(":")
                    if a in ("0100007F","00000000000000000000000001000000"):
                        continue
                    out.add(int(pt,16))
        except OSError:
            pass
    return out
def ports_info():
    ls=listening_ports()
    t=tls_on()
    rows=[("ssh",ssh_port(),True,ls),("http",80,True,ls),("https",443,t,ls)]
    if not panel_domain_on():
        rows.append(("panel",panel_port(),True,ls))
    if comp_installed("udpcustom"):
        rows.append(("udp",udp_port(),comp_on("udpcustom"),listening_udp()))
    if comp_installed("vaydns") or comp_installed("slowdns"):
        v_on=comp_on("vaydns") and bool(vaydns_domain())
        s_on=comp_on("slowdns") and bool(slowdns_domain())
        lu=listening_udp()
        up=(v_on and VAYDNS_UDP in lu) or (s_on and SLOWDNS_UDP in lu)
        rows.append(("dns",VAYDNS_PORT,v_on or s_on,{VAYDNS_PORT} if up else set()))
    return [{"k":k,"port":p,"enabled":en,"listening":en and p in l} for k,p,en,l in rows]
@app.get("/api/stats")
@auth
def stats():
    mem={}
    with open("/proc/meminfo") as f:
        for l in f:
            k,v=l.split(":",1)
            mem[k]=int(v.split()[0])*1024
    du=shutil.disk_usage("/")
    off=combos_off()
    run=lambda u:"ok" if svc_active(u) else "warn"
    sv={"xray":block_state("xray",off),"nginx":run("nginx"),"vpnbridge":block_state("wsbridge",off),"vpnmux":run("vpnmux")}
    if tls_on():
        sv["vpnstunnel"]=run("vpnstunnel")
    sv["ssh"]="ok" if any(svc_active(s) for s in ("ssh","ssh.socket")) else "warn"
    sv["panel"]="ok"
    sv["udp-custom"]=block_state("udpcustom",off)
    sv["vaydns"]=block_state("vaydns",off)
    sv["slowdns"]=block_state("slowdns",off)
    with open("/proc/uptime") as f:
        up=float(f.read().split()[0])
    rx,tx=net_totals()
    o=dict(version=VERSION,cpu=cpu_pct(),core_pct=cpu_cores(),cores=os.cpu_count() or 1,load=list(os.getloadavg()),mem_total=mem.get("MemTotal",0),mem_used=mem.get("MemTotal",0)-mem.get("MemAvailable",0),disk_total=du.total,disk_used=du.used,uptime=up,net_rx=rx,net_tx=tx,ts=time.time(),services=sv,domain=get("domain",""),host=host(),tls_on=tls_on())
    o.update(month_info())
    o["conn_total"]=dict(CONN_TOTAL)
    o["conn_mode"]=CONN_MODE[0]
    o["ports"]=ports_info()
    o["days"]=month_days()
    return jsonify(o)
def cert_info(dom):
    p="/etc/letsencrypt/live/%s/fullchain.pem"%dom
    if not dom or not os.path.exists(p):
        return None
    r=sh(["openssl","x509","-enddate","-noout","-in",p])
    m=re.search(r"notAfter=(.+)",r.stdout)
    if not m:
        return None
    try:
        e=datetime.strptime(m.group(1).strip(),"%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return {"expires":int(e.timestamp()),"days_left":int((e-datetime.now(timezone.utc)).total_seconds()//86400)}
CF_NETS=['173.245.48.0/20', '103.21.244.0/22', '103.22.200.0/22', '103.31.4.0/22', '141.101.64.0/18', '108.162.192.0/18', '190.93.240.0/20', '188.114.96.0/20', '197.234.240.0/22', '198.41.128.0/17', '162.158.0.0/15', '104.16.0.0/13', '104.24.0.0/14', '172.64.0.0/13', '131.0.72.0/22']
CF_HTTPS_PORTS=(443,2053,2083,2087,2096,8443)
def is_cf(ips):
    """True when any of the addresses belongs to Cloudflare (the domain is behind its orange-cloud proxy)."""
    import ipaddress
    nets=[ipaddress.ip_network(n) for n in CF_NETS]
    for a in ips:
        try:
            if any(ipaddress.ip_address(a) in n for n in nets):
                return True
        except ValueError:
            pass
    return False
def dns_of(dom):
    try:
        return sorted({a[4][0] for a in socket.getaddrinfo(dom,None,socket.AF_INET)})
    except (socket.gaierror,UnicodeError):
        return []
@app.get("/api/settings")
@auth
def settings_get():
    s=gets("cap_gb","cap_basis")
    o={"domain":get("domain",""),"panel_domain":panel_domain(),"panel_domain_on":panel_domain_on(),"server_ip":get("server_ip",""),"tls_on":tls_on(),"public_page":public_on(),"public_token":token_mode(),"public_style":pub_style(),"public_hide":sorted(pub_hidden()),"public_restrict":pub_restrict_own(),"public_groups":[[g,list(f)] for g,f in PUB_GROUPS],"banner":get("banner",DEFAULT_BANNER),"banner_on":get("banner_on","1")=="1","banner_default":DEFAULT_BANNER,"decoy_on":get("decoy_on","0")=="1","decoy_url":get("decoy_url",""),"tz":panel_tz(),"tz_region":tz_region(),"tz_utc":get("tz_utc","0")=="1","tz_list":tz_list(),"totp_on":bool(totp_secret()),"sess_mode":sess_mode(),"conn_mode":(lambda v:v if v in CONN_MODES else "ips")(get("conn_mode","ips")),"channel":channel_of(repo_info()[1])}
    o.update(month_info())
    return jsonify(o)
@app.post("/api/settings")
@auth
def settings_set():
    d=request.get_json(silent=True) or {}
    upd={}
    try:
        if d.get("cap_gb") not in (None,""):
            v=float(d["cap_gb"])
            if not 0<=v<=10000000:
                return err("bad_values")
            upd["cap_gb"]=v
        if d.get("used_gb") not in (None,""):
            v=float(d["used_gb"])
            if not 0<=v<=10000000:
                return err("bad_values")
            m=month_info()
            basis=d.get("cap_basis") if d.get("cap_basis") in ("out","total") else m["cap_basis"]
            base=m["month_tx"] if basis=="out" else m["month_rx"]+m["month_tx"]
            upd["m_off"]=int(v*GB)-base
    except (TypeError,ValueError):
        return err("bad_values")
    if d.get("cap_basis") in ("out","total"):
        upd["cap_basis"]=d["cap_basis"]
    if d.get("reset"):
        upd.update({"m_rx":0,"m_tx":0,"m_off":0})
        n=pnow()
        c=db()
        c.execute("DELETE FROM daily WHERE d LIKE ?",("%04d-%02d-%%"%(n.year,n.month),))
        c.commit()
        c.close()
    if "tz" in d:
        v=str(d["tz"]).strip()
        if v and not (v.split("/")[0] in TZ_AREAS and tz_ok(v)):
            return err("bad_tz")
        upd["tz"]=v
    if "tz_utc" in d:
        upd["tz_utc"]="1" if d["tz_utc"] else "0"
    if "sess_mode" in d:
        if d["sess_mode"] not in SESS_MODES:
            return err("bad_values")
        upd["sess_mode"]=d["sess_mode"]
    if "conn_mode" in d:
        if d["conn_mode"] not in CONN_MODES:
            return err("bad_values")
        upd["conn_mode"]=d["conn_mode"]
    if "public_page" in d:
        upd["public_page"]="1" if d["public_page"] else "0"
    if "public_token" in d:
        upd["public_token"]="1" if d["public_token"] else "0"
    if "public_style" in d:
        if d["public_style"] not in PUB_STYLES:
            return err("bad_values")
        upd["public_style"]=d["public_style"]
    if "public_hide" in d:
        if not isinstance(d["public_hide"],list) or any(f not in PUB_FIELDS for f in d["public_hide"]):
            return err("bad_values")
        upd["public_hide"]=",".join(f for f in PUB_FIELDS if f in d["public_hide"])
    if "public_restrict" in d:
        upd["public_restrict"]="1" if d["public_restrict"] else "0"
    dy={}
    if "decoy_on" in d:
        dy["decoy_on"]="1" if d["decoy_on"] else "0"
    if "decoy_url" in d:
        u=str(d["decoy_url"] or "").strip()
        if u and (len(u)>DECOY_MAX or not DECOY_RE.fullmatch(u)):
            return err("bad_decoy_url")
        dy["decoy_url"]=u
    if "banner" in d or "banner_on" in d:
        on=bool(d["banner_on"]) if "banner_on" in d else get("banner_on","1")=="1"
        txt=clean_banner(d["banner"]) if "banner" in d else get("banner",DEFAULT_BANNER)
        if txt is None:
            return err("bad_values")
        e=apply_banner(txt if on else "")
        if e:
            return err("system",400,e)
        upd["banner"]=txt
        upd["banner_on"]="1" if on else "0"
    if upd:
        puts(upd)
        audit("settings",",".join(sorted(upd)))
    if dy:
        old={k:get(k,"") for k in dy}
        puts(dy)
        e=decoy_apply()
        if e:
            puts(old)
            decoy_apply()
            return err("system",400,e)
    return jsonify(ok=True)
def decoy_apply():
    """Re-render the nginx config (it reads decoy_on / decoy_url from the database) and reload nginx."""
    try:
        r=sh(["bash",BASE+"/setdomain.sh","--render",get("domain","")])
        if r.returncode:
            return ((r.stderr or r.stdout or "nginx").strip()[-300:])
        r=sh(["systemctl","reload","nginx"])
        if r.returncode:
            return ((r.stderr or r.stdout or "nginx reload").strip()[-300:])
    except Exception as e:
        return str(e)[:300]
    return ""
def clean_banner(v):
    if not isinstance(v,str):
        return None
    v=v.replace("\r\n","\n").replace("\r","\n")
    v="".join(ch for ch in v if ch in "\n\t" or ch>=" " and ch!="\x7f").strip()
    return v if len(v)<=BANNER_MAX else None
def apply_banner(txt):
    old=None
    try:
        with open(BANNER_CONF) as f:
            old=f.read()
    except OSError:
        pass
    try:
        if txt:
            os.makedirs(os.path.dirname(BANNER_TXT),exist_ok=True)
            with open(BANNER_TXT,"w",encoding="utf-8") as f:
                f.write(txt+"\n")
            os.chmod(BANNER_TXT,0o644)
            with open(BANNER_CONF,"w") as f:
                f.write("Match Group vpnusers\nBanner %s\n"%BANNER_TXT)
        else:
            for p in (BANNER_CONF,BANNER_TXT):
                if os.path.exists(p):
                    os.unlink(p)
    except OSError as e:
        return str(e)
    r=sh(["sshd","-t"])
    if r.returncode:
        try:
            if old is None:
                if os.path.exists(BANNER_CONF):
                    os.unlink(BANNER_CONF)
            else:
                with open(BANNER_CONF,"w") as f:
                    f.write(old)
        except OSError:
            pass
        return ((r.stderr or r.stdout or "").strip()[-300:]) or "sshd rejected the configuration"
    sh(["systemctl","reload","ssh"])
    return ""
def banner_boot():
    on=get("banner_on","1")=="1"
    txt=get("banner",DEFAULT_BANNER) if on else ""
    try:
        if txt:
            with open(BANNER_TXT,encoding="utf-8") as f:
                same=f.read()==txt+"\n" and os.path.exists(BANNER_CONF)
        else:
            same=not os.path.exists(BANNER_CONF)
    except OSError:
        same=False
    if not same:
        apply_banner(txt)
def log_sources():
    out=[]
    for k,(kind,src) in LOGS.items():
        if kind=="file":
            try:
                out.append({"id":k,"kind":"file","size":os.path.getsize(src)})
            except OSError:
                pass
        elif k=="stunnel":
            if os.path.exists("/etc/vpnpanel/stunnel.conf") and os.path.getsize("/etc/vpnpanel/stunnel.conf")>0:
                out.append({"id":k,"kind":"unit"})
        elif k in ("udpcustom","vaydns","slowdns"):
            if comp_installed(k):
                out.append({"id":k,"kind":"unit"})
        else:
            out.append({"id":k,"kind":"unit"})
    return out
def log_text(k,n,full=False):
    kind,src=LOGS[k]
    if kind=="file":
        lim=10*1024*1024 if full else 262144
        try:
            with open(src,"rb") as f:
                f.seek(0,2)
                size=f.tell()
                f.seek(max(0,size-lim))
                data=f.read()
        except OSError:
            return ""
        txt=data.decode("utf-8","replace")
        if size>lim:
            txt=txt.split("\n",1)[-1]
        if not full:
            txt="\n".join(txt.splitlines()[-n:])
        return txt
    args=["journalctl","--no-pager","-q","-o","short-iso","-n",str(n)]
    for u in src:
        args+=["-u",u]
    since=get("logclr_"+k)
    if since:
        args+=["--since",time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(int(since)))]
    try:
        r=subprocess.run(args,capture_output=True,text=True,errors="replace",timeout=40)
    except subprocess.TimeoutExpired:
        return ""
    return "\n".join(l for l in r.stdout.splitlines() if not l.startswith("-- "))
def archive_log(k,src):
    try:
        if os.path.getsize(src)==0:
            return ""
        os.makedirs(ARCH,mode=0o700,exist_ok=True)
        os.chmod(ARCH,0o700)
        dst="%s/%s-%s.log.gz"%(ARCH,k,time.strftime("%Y%m%d-%H%M%S"))
        with open(src,"rb") as a,gzip.open(dst,"wb",compresslevel=6) as b:
            shutil.copyfileobj(a,b)
        os.chmod(dst,0o600)
        for p in sorted(glob.glob("%s/%s-*.log.gz"%(ARCH,k)))[:-ARCH_KEEP]:
            os.unlink(p)
    except OSError as e:
        return str(e)
    return ""
@app.get("/api/logs")
@auth
def logs_list():
    return jsonify(items=log_sources())
@app.get("/api/logs/<k>")
@auth
def logs_view(k):
    if k not in LOGS:
        return err("not_found",404)
    try:
        n=max(10,min(2000,int(request.args.get("n",500))))
    except ValueError:
        n=500
    return jsonify(text=log_text(k,n))
@app.get("/api/logs/<k>/download")
@auth
def logs_download(k):
    if k not in LOGS:
        return err("not_found",404)
    txt=log_text(k,50000,True)
    name="isile-%s-%s.log"%(k,time.strftime("%Y%m%d-%H%M%S"))
    return Response(txt+"\n",mimetype="text/plain; charset=utf-8",headers={"Content-Disposition":'attachment; filename="%s"'%name})
@app.post("/api/logs/<k>/clear")
@auth
def logs_clear(k):
    if k not in LOGS:
        return err("not_found",404)
    kind,src=LOGS[k]
    if kind=="file":
        ae=archive_log(k,src)
        audit("log-clear",k+(" (archive failed: %s)"%ae if ae else " (archived)"))
        try:
            open(src,"w").close()
        except OSError as e:
            return err("system",500,str(e))
    else:
        audit("log-clear",k+" (journal hidden from panel only)")
        put("logclr_"+k,int(time.time()))
    return jsonify(ok=True)
@app.get("/api/domain")
@auth
def domain_get():
    cur=get("domain","")
    cand=str(request.args.get("d","")).strip().lower() or cur
    if cand and not DOMAIN_RE.fullmatch(cand):
        return err("bad_domain")
    ip=get("server_ip","")
    dns=dns_of(cand) if cand else []
    pp=panel_port()
    pcur=panel_domain()
    pcand=str(request.args.get("p","")).strip().lower() or pcur
    if pcand and not DOMAIN_RE.fullmatch(pcand):
        return err("bad_domain")
    pdns=dns_of(pcand) if pcand else []
    pd=dict(domain=pcur,on=panel_domain_on(),candidate=pcand,dns=pdns,match=bool(ip and ip in pdns),cf=is_cf(pdns),cert=cert_info(pcand))
    return jsonify(domain=cur,candidate=cand,server_ip=ip,dns=dns,match=bool(ip and ip in dns),cert=cert_info(cand),cf=is_cf(dns),panel_port=pp,cf_port_ok=pp in CF_HTTPS_PORTS,pd=pd)
def start_job(kind,cmd):
    if os.path.exists(RCF):
        os.unlink(RCF)
    with open(JOBF,"w") as f:
        json.dump({"kind":kind,"started":time.time()},f)
    r=sh(["systemd-run","--no-block","--collect","--quiet","bash","-c","%s; echo $? > %s"%(cmd,RCF)])
    if r.returncode:
        if os.path.exists(JOBF):
            os.unlink(JOBF)
        return ((r.stderr or r.stdout or "").strip()[-300:]) or "systemd-run failed"
    return ""
@app.post("/api/domain")
@auth
def domain_set():
    d=request.get_json(silent=True) or {}
    dom=str(d.get("domain","")).strip().lower()
    email=str(d.get("email","")).strip()
    if not DOMAIN_RE.fullmatch(dom):
        return err("bad_domain")
    if email and not EMAIL_RE.fullmatch(email):
        return err("bad_email")
    if dom in (vaydns_domain(),slowdns_domain(),panel_domain()):
        return err("domain_same")
    if job_busy():
        return err("busy",409)
    audit("domain-set",dom)
    e=start_job("domain","bash %s/setdomain.sh %s %s"%(BASE,shq(dom),shq(email)))
    if e:
        return err("system",500,e)
    return jsonify(ok=True)
@app.post("/api/panel-domain")
@auth
def panel_domain_set():
    """Set (or clear with an empty value) the panel subdomain. Issues its own certificate and moves the panel from the port to 443."""
    d=request.get_json(silent=True) or {}
    dom=str(d.get("domain","")).strip().lower()
    email=str(d.get("email","")).strip()
    if job_busy():
        return err("busy",409)
    if not dom:
        if not panel_domain():
            return jsonify(ok=True)
        audit("panel-domain-off",panel_domain())
        e=start_job("paneldomain","bash %s/setdomain.sh --panel-off"%shq(BASE))
        if e:
            return err("system",500,e)
        return jsonify(ok=True)
    if not DOMAIN_RE.fullmatch(dom):
        return err("bad_domain")
    if email and not EMAIL_RE.fullmatch(email):
        return err("bad_email")
    if not tls_on():
        return err("pd_need_domain")
    if dom==get("domain","") or under_tunnel(dom):
        return err("pd_same")
    audit("panel-domain-set",dom)
    e=start_job("paneldomain","bash %s/setdomain.sh --panel %s %s"%(shq(BASE),shq(dom),shq(email)))
    if e:
        return err("system",500,e)
    return jsonify(ok=True)
def port_problem(p):
    """Returns the error code explaining why p cannot be the panel port, or '' when it can."""
    if not isinstance(p,int) or not 1024<=p<=65535:
        return "bad_port"
    if p==panel_port():
        return "port_same"
    if p==ssh_port():
        return "port_ssh"
    if 10000<=p<=10299 or p in (8000,7000,7001,5300,5301,5302,36712):
        return "port_reserved"
    sk=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    try:
        sk.bind(("0.0.0.0",p))
    except OSError:
        return "port_used"
    finally:
        sk.close()
    return ""
@app.post("/api/panel-port")
@auth
def panel_port_set():
    d=request.get_json(silent=True) or {}
    try:
        p=int(str(d.get("port","")).strip())
    except ValueError:
        return err("bad_port")
    if panel_domain_on():
        return err("pd_active")
    e=port_problem(p)
    if e:
        return err(e)
    audit("panel-port",str(p))
    e=start_job("port",": > %s; /usr/local/bin/isile port %d >>%s 2>&1"%(LOGF,p,LOGF))
    if e:
        return err("system",500,e)
    return jsonify(ok=True,port=p)
STABLE_BRANCH="latest-stable-version"
LATEST_BRANCH="main"
def repo_info():
    """(repository, branch) the panel was installed or last updated from (/opt/vpnpanel/.repo)."""
    r,b="tamaa-pro/isile",LATEST_BRANCH
    try:
        with open(os.path.join(os.path.dirname(BASE),".repo")) as f:
            p=f.read().split()
        if p and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",p[0]):
            r=p[0]
        if len(p)>1 and re.fullmatch(r"[A-Za-z0-9_./-]+",p[1]):
            b=p[1]
    except Exception:
        pass
    return r,b
def channel_of(b):
    return "stable" if b==STABLE_BRANCH else "latest"
def fetch_ver(repo,branch):
    try:
        req=Request("https://raw.githubusercontent.com/%s/%s/panel/VERSION?t=%d"%(repo,branch,int(time.time()*1000)),headers={"User-Agent":"isile","Cache-Control":"no-cache, no-store","Pragma":"no-cache"})
        with urlopen(req,timeout=6) as r:
            v=r.read(256).decode("utf-8","replace").strip().splitlines()[0].strip()
    except Exception:
        return ""
    return v if re.fullmatch(r"[0-9A-Za-z .+_-]{1,32}",v) else ""
@app.get("/api/system/latest")
@auth
def latest_version():
    repo,b=repo_info()
    out={}
    def go(k,br):
        out[k]=fetch_ver(repo,br)
    ts=[threading.Thread(target=go,args=(k,br),daemon=True) for k,br in (("stable",STABLE_BRANCH),("latest",LATEST_BRANCH))]
    for t in ts:
        t.start()
    for t in ts:
        t.join(8)
    st,lt=out.get("stable",""),out.get("latest","")
    if not st and not lt:
        return err("unavailable",502)
    return jsonify(stable=st,latest=lt,channel=channel_of(b))
@app.post("/api/system/restart")
@auth
def sys_restart():
    us=[u for c,u in (("xray","xray"),("wsbridge","vpnbridge"),("udpcustom","udp-custom"),("vaydns","vaydns"),("slowdns","slowdns")) if comp_on(c) and (c!="vaydns" or vaydns_domain()) and (c!="slowdns" or slowdns_domain())]+["nginx","vpnmux"]
    audit("system-restart")
    e=start_job("restart","sleep 1; systemctl restart %s; if [ -s /etc/vpnpanel/stunnel.conf ]; then systemctl restart vpnstunnel; fi; systemctl restart vpnpanel"%" ".join(us))
    if e:
        return err("system",500,e)
    return jsonify(ok=True)
@app.post("/api/system/update")
@auth
def sys_update():
    d=request.get_json(silent=True) or {}
    ch=str(d.get("channel","")).strip()
    if ch not in ("","stable","latest"):
        return err("bad_channel")
    audit("system-update",ch or "current")
    e=start_job("update","/usr/local/bin/isile update %s"%ch)
    if e:
        return err("system",500,e)
    return jsonify(ok=True)
@app.post("/api/system/uninstall")
@auth
def sys_uninstall():
    d=request.get_json(silent=True) or {}
    e=pw_check(str(d.get("password",""))) or code_check(d.get("code"))
    if e:
        return err(e,429 if e=="too_many" else 400)
    audit("system-uninstall")
    e=start_job("uninstall","/usr/local/bin/isile uninstall --yes")
    if e:
        return err("system",500,e)
    return jsonify(ok=True)
def do_reset():
    """Delete every account and reset usage and settings. Returns '' or an error text."""
    with LOCK:
        c=db()
        try:
            for r in c.execute("SELECT name,proto FROM accounts WHERE node=''").fetchall():
                if r["proto"]=="ssh":
                    ssh_del(r["name"])
            c.execute("DELETE FROM accounts")
            apisub.on_reset(c)
            c.execute("DELETE FROM daily")
            c.execute("DELETE FROM settings WHERE k IN ('cap_gb','cap_basis','public_page','public_token','public_style','public_hide','public_restrict','banner','banner_on')")
            c.commit()
            puts({"m_rx":0,"m_tx":0,"m_off":0})
            apply_banner(DEFAULT_BANNER)
            nft_apply(c)
            xray_sync(c)
        except Exception as e:
            traceback.print_exc()
            return str(e)[-300:] or "error"
        finally:
            c.close()
        for m in (CONN,ACTIVE,SPEED,SP_B,SSH_OVER):
            m.clear()
    return ""
@app.post("/api/system/reset")
@auth
def sys_reset():
    d=request.get_json(silent=True) or {}
    e=pw_check(str(d.get("password",""))) or code_check(d.get("code"))
    if e:
        return err(e,429 if e=="too_many" else 400)
    audit("system-reset")
    e=do_reset()
    if e:
        return err("system",500,e)
    return jsonify(ok=True)
@app.get("/api/system/job")
@auth
def sys_job():
    if not os.path.exists(JOBF):
        return jsonify(state="none")
    try:
        with open(JOBF) as f:
            j=json.load(f)
    except (OSError,ValueError):
        return jsonify(state="none")
    if os.path.exists(RCF):
        try:
            with open(RCF) as f:
                rc=int(f.read().strip() or 1)
        except (OSError,ValueError):
            rc=1
        try:
            with open(LOGF) as f:
                tail="".join(f.readlines()[-14:])
        except OSError:
            tail=""
        for p in (JOBF,RCF):
            if os.path.exists(p):
                os.unlink(p)
        return jsonify(state="done",kind=j.get("kind"),rc=rc,log=tail)
    if time.time()-j.get("started",0)>900:
        os.unlink(JOBF)
        return jsonify(state="none")
    return jsonify(state="running",kind=j.get("kind"))
def job_busy():
    if not os.path.exists(JOBF) or os.path.exists(RCF):
        return False
    try:
        with open(JOBF) as f:
            return time.time()-json.load(f).get("started",0)<900
    except (OSError,ValueError):
        return False
def comp_accounts(c,comp):
    q={"xray":"proto IN ('vless','vmess','trojan')","wsbridge":"proto='ssh' AND transport='ws'","udpcustom":"proto='ssh' AND transport='udp'","vaydns":"transport='dns'","slowdns":"transport='slowdns'"}.get(comp)
    if not q:
        return 0
    return c.execute("SELECT COUNT(*) n FROM accounts WHERE node='' AND ("+q+")").fetchone()["n"]
@app.get("/api/components")
@auth
def comps_get():
    off=combos_off()
    c=db()
    try:
        comps={}
        for k in COMP_UNIT:
            o={"installed":comp_installed(k),"removable":k in REMOVABLE,"state":block_state(k,off),"accounts":comp_accounts(c,k)}
            if k=="udpcustom":
                o["port"]=udp_port()
                o["info"]=udpc_info()
            if k=="vaydns":
                o["domain"]=vaydns_domain()
                o["pubkey"]=vaydns_pub()
                o["port"]=VAYDNS_PORT
                o["server_ip"]=get("server_ip","")
                o["info"]=vaydns_info()
                o["transport"],o["resolver"],o["rtype"]=vaydns_client()
                o["idle"],o["keepalive"],o["mtu"]=vaydns_adv()
                o["defaults"]={"idle":VAYDNS_IDLE_DEF,"keepalive":VAYDNS_KEEP_DEF,"mtu":VAYDNS_MTU_DEF,"mtu_range":VAYDNS_MTU_RANGE}
            if k=="slowdns":
                o["domain"]=slowdns_domain()
                o["pubkey"]=slowdns_pub()
                o["port"]=VAYDNS_PORT
                o["server_ip"]=get("server_ip","")
                o["info"]=slowdns_info()
            comps[k]=o
    finally:
        c.close()
    return jsonify(combos=combo_info(off),comps=comps,tls_on=tls_on(),busy=job_busy())
@app.post("/api/components/combo")
@auth
def combo_set():
    d=request.get_json(silent=True) or {}
    k=str(d.get("key",""))
    if k not in {p+":"+m for p,m,c in COMBOS}:
        return err("bad_values")
    with LOCK:
        off=combos_off()
        if d.get("enabled"):
            off.discard(k)
        else:
            off.add(k)
        put("combos_off",",".join(sorted(off)))
        c=db()
        try:
            apply_components(c)
        finally:
            c.close()
    return jsonify(ok=True)
@app.post("/api/vaydns/config")
@auth
def vaydns_config():
    d=request.get_json(silent=True) or {}
    if not comp_installed("vaydns"):
        return err("not_found",404)
    dom=None
    if "domain" in d:
        dom=str(d.get("domain","")).strip().lower()
        if dom and not DOMAIN_RE.fullmatch(dom):
            return err("bad_domain")
        if dom and (dom in (get("domain",""),slowdns_domain(),panel_domain()) or (panel_domain() and panel_domain().endswith("."+dom))):
            return err("domain_same")
    tr=rs=rt=None
    if "transport" in d:
        tr=str(d.get("transport","")).strip().lower()
        if tr not in VAYDNS_TRANSPORTS:
            return err("bad_values")
    if "resolver" in d:
        rs=str(d.get("resolver","")).strip()
    if "rtype" in d:
        rt=str(d.get("rtype","")).strip().lower()
        if rt and rt not in VAYDNS_RTYPES:
            return err("bad_values")
    idle=keep=mtu=None
    if "idle" in d or "keepalive" in d:
        idle=vaydns_int(d.get("idle",get("vaydns_idle","")),VAYDNS_IDLE_RANGE)
        keep=vaydns_int(d.get("keepalive",get("vaydns_keepalive","")),VAYDNS_KEEP_RANGE)
        if idle is None or keep is None:
            return err("bad_values")
        if not vaydns_timing_ok(idle,keep):
            return err("bad_timing")
    if "mtu" in d:
        mtu=vaydns_int(d.get("mtu"),VAYDNS_MTU_RANGE)
        if mtu is None:
            return err("bad_mtu")
    ntr=tr if tr is not None else get("vaydns_transport","udp")
    nrs=rs if rs is not None else get("vaydns_resolver","")
    if nrs and not vaydns_resolver_ok(ntr,nrs):
        return err("bad_values")
    with LOCK:
        if dom is not None:
            put("vaydns_domain",dom)
        if tr is not None:
            put("vaydns_transport",tr)
        if rs is not None:
            put("vaydns_resolver",rs)
        if rt is not None:
            put("vaydns_rtype",rt)
        if idle is not None:
            put("vaydns_idle",str(idle) if idle else "")
            put("vaydns_keepalive",str(keep) if keep else "")
        if mtu is not None:
            put("vaydns_mtu",str(mtu) if mtu else "")
        c=db()
        try:
            apply_components(c)
        finally:
            c.close()
    return jsonify(ok=True)
@app.post("/api/slowdns/config")
@auth
def slowdns_config():
    d=request.get_json(silent=True) or {}
    dom=str(d.get("domain","")).strip().lower()
    if dom and not DOMAIN_RE.fullmatch(dom):
        return err("bad_domain")
    if dom and (dom in (get("domain",""),vaydns_domain(),panel_domain()) or (panel_domain() and panel_domain().endswith("."+dom))):
        return err("domain_same")
    if not comp_installed("slowdns"):
        return err("not_found",404)
    with LOCK:
        put("slowdns_domain",dom)
        c=db()
        try:
            apply_components(c)
        finally:
            c.close()
    return jsonify(ok=True)
@app.post("/api/components/<comp>/<action>")
@auth
def comp_action(comp,action):
    if comp not in REMOVABLE or action not in ("install","uninstall"):
        return err("not_found",404)
    d=request.get_json(silent=True) or {}
    if comp=="udpcustom" and action=="install" and not d.get("ack"):
        return err("ack_required")
    if action=="install" and comp_installed(comp):
        return err("bad_values")
    if job_busy():
        return err("busy",409)
    if action=="install":
        off=combos_off()-set(comp_combos(comp))
        put("combos_off",",".join(sorted(off)))
    cmd=": > %s; bash %s/components.sh %s %s >>%s 2>&1"%(shq(LOGF),shq(BASE),action,comp,shq(LOGF))
    if comp in ("xray","vaydns","slowdns") and action=="install":
        cmd+=" && systemctl restart vpnpanel"
    e=start_job("component",cmd)
    if e:
        return err("system",500,e)
    return jsonify(ok=True)
@app.get("/api/accounts")
@auth
def lst():
    c=db()
    rows=[]
    for r in c.execute("SELECT * FROM accounts ORDER BY created DESC"):
        o={k:r[k] for k in ("name","proto","status","manual","created","expires","quota","up","down","note","tls","transport","public","monthly","node","creator")}
        cn=CONN.get(r["name"],{})
        o["conn"]=cn.get("n",0)
        o["conn_x"]=conn_x(r["name"])
        o["conn_mode"]=CONN_MODE[0]
        o["conn_limit"]=r["conn_limit"]
        o["active"]=is_live(r["name"],r["proto"],r["status"],cn.get("sess",0))
        o["flow"]=is_flow(r["name"],r["proto"],o["active"])
        o["sp_up"],o["sp_down"]=speed_of(r["name"]) if o["active"] else (0,0)
        if r["node"]:
            lv=nodes.live_of(r["node"],r["name"])
            o["conn"],o["conn_x"],o["active"],o["flow"]=(lv[0] if lv else 0),0,bool(lv),bool(lv and lv[4])
            o["sp_up"],o["sp_down"]=(lv[2],lv[3]) if lv else (0,0)
        rows.append(o)
    c.close()
    return jsonify(rows)
def dns_head():
    td=vaydns_domain()
    pub=vaydns_pub()
    ip=get("server_ip","") or host()
    fl,rs,rt=vaydns_client_args(ip)
    cmd="vaydns-client %s %s -pubkey %s -domain %s%s%s -listen 127.0.0.1:%d"%(fl,rs,pub or "PUBKEY",td or "DOMAIN"," -record-type "+rt if rt else "",vaydns_client_flags(),VAYDNS_LOCAL)
    return [{"k":"dns_domain","value":td or "-","rows":1},{"k":"dns_pubkey","value":pub or "-","rows":2},{"k":"dns_cmd","value":cmd,"rows":4}]
def app_link(n,s,host,port,tail,q=""):
    """Link the Isile app imports (LinkParser.fromSsh): ssh://user:pass@host:port?query#name"""
    return "ssh://%s:%s@%s:%d%s#%s"%(quote(n,safe=""),quote(s,safe=""),host,port,"?"+q if q else "",quote(n+tail,safe=""))
IPV4_RE=re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")
def slowdns_isile(n,s):
    """ssh://user:pass@tunnel-domain:22?dns=slowdns&resolver=SERVER_IP:53&pubkey=.. (the SlowDNS resolver must be an IPv4 address)"""
    td=slowdns_domain()
    pub=slowdns_pub()
    ip=get("server_ip","") or host()
    if not (td and pub and IPV4_RE.fullmatch(ip or "")):
        return None
    return app_link(n,s,td,22,"-SlowDNS","dns=slowdns&resolver=%s:%d&pubkey=%s"%(ip,VAYDNS_PORT,pub))
def dns_isile(n,s):
    """Link the Isile app imports: ssh://user:pass@tunnel-domain:22?dns=vaydns&transport=..&resolver=..&pubkey=..&rtype=.."""
    td=vaydns_domain()
    pub=vaydns_pub()
    if not (td and pub):
        return None
    ip=get("server_ip","") or host()
    fl,rs,rt=vaydns_client_args(ip)
    q="dns=vaydns&transport=%s&resolver=%s&pubkey=%s"%(fl[1:],quote(rs,safe=""),pub)
    if rt:
        q+="&rtype="+rt
    idle,keep,_=vaydns_adv()
    if idle:
        q+="&idle=%d"%idle
    if keep:
        q+="&keepalive=%d"%keep
    return app_link(n,s,td,22,"-VayDNS",q)
def slowdns_head():
    td=slowdns_domain()
    pub=slowdns_pub()
    ip=get("server_ip","") or host()
    return [{"k":"dns_domain","value":td or "-","rows":1},{"k":"dns_pubkey","value":pub or "-","rows":2},{"k":"sdns_cmd","value":"dnstt-client -udp %s:%d -pubkey %s %s 127.0.0.1:%d"%(ip,VAYDNS_PORT,pub or "PUBKEY",td or "DOMAIN",SLOWDNS_LOCAL),"rows":4}]
def vmess_link(n,s,dom,tls,grpc=False,dns=False,xhttp=False):
    o={"v":"2","ps":n+("-DNS" if dns else "")+("-TLS" if tls else "-80"),"add":"127.0.0.1" if dns else dom,"port":str(VAYDNS_LOCAL) if dns else "443" if tls else "80","id":s,"aid":"0","scy":"auto","net":"grpc" if grpc else "xhttp" if xhttp else "ws","type":"gun" if grpc else "auto" if xhttp else "none","host":"" if grpc else dom,"path":"vmess-grpc" if grpc else "/vmess-xhttp" if xhttp else "/vmess","tls":"tls" if tls else "","sni":dom if tls else "","alpn":"h2" if (grpc or xhttp) and tls else ""}
    return "vmess://"+base64.b64encode(json.dumps(o,separators=(",",":")).encode()).decode()
@app.get("/api/accounts/<name>/info")
@auth
def info(name):
    c=db()
    r=c.execute("SELECT * FROM accounts WHERE name=?",(name,)).fetchone()
    c.close()
    if not r:
        return err("not_found",404)
    if r["node"]:
        return nodes.remote_info(r)
    dom=host()
    t_on=tls_on()
    s=r["secret"]
    n=r["name"]
    h=quote(n,safe="")
    items=[]
    p=r["proto"]
    if p=="ssh" and r["transport"]=="udp":
        up=udp_port()
        items=[{"k":"udp_addr","value":"%s:%d@%s:%s"%(dom,up,n,s),"rows":2},{"k":"udp_port","value":str(up),"rows":1},{"k":"user","value":n,"rows":1},{"k":"pass","value":s,"rows":1}]
    elif p=="ssh" and r["transport"]=="dns":
        items=dns_head()
        il=dns_isile(n,s)
        if il:
            items.append({"k":"app_link","value":il,"rows":3})
        items.append({"k":"dns_ssh","value":"127.0.0.1:%d@%s:%s"%(VAYDNS_LOCAL,n,s),"rows":2})
        if t_on:
            items.append({"k":"sni","value":dom,"rows":1})
        items+=[{"k":"user","value":n,"rows":1},{"k":"pass","value":s,"rows":1}]
    elif p=="ssh" and r["transport"]=="slowdns":
        items=slowdns_head()
        il=slowdns_isile(n,s)
        if il:
            items.append({"k":"app_link","value":il,"rows":3})
        items.append({"k":"sdns_ssh","value":"127.0.0.1:%d@%s:%s"%(SLOWDNS_LOCAL,n,s),"rows":2})
        if t_on:
            items.append({"k":"sni","value":dom,"rows":1})
        items+=[{"k":"user","value":n,"rows":1},{"k":"pass","value":s,"rows":1}]
    elif p=="ssh" and r["transport"]=="direct":
        sp=ssh_port()
        items=[{"k":"direct_addr","value":"%s:%d@%s:%s"%(dom,sp,n,s),"rows":2},{"k":"app_link","value":app_link(n,s,dom,sp,"-Direct"),"rows":2},{"k":"user","value":n,"rows":1},{"k":"pass","value":s,"rows":1}]
    elif p=="ssh" and r["transport"]=="ssl":
        if t_on:
            items.append({"k":"ssl_tls","value":"%s:443@%s:%s"%(dom,n,s),"rows":2})
            items.append({"k":"app_link","value":app_link(n,s,dom,443,"-SSL","tls=1&sni="+dom),"rows":2})
            items.append({"k":"sni","value":dom,"rows":1})
        items+=[{"k":"user","value":n,"rows":1},{"k":"pass","value":s,"rows":1}]
    elif p=="ssh":
        items=[{"k":"payload","value":"GET / HTTP/1.1[crlf]Host: %s[crlf]Upgrade: websocket[crlf][crlf]"%dom,"rows":3},{"k":"user","value":n,"rows":1},{"k":"pass","value":s,"rows":1}]
        apps=[]
        if r["tls"] in ("plain","both"):
            items.insert(0,{"k":"ssh_plain","value":"%s:80@%s:%s"%(dom,n,s),"rows":2})
            apps.append({"k":"app_link_plain","value":app_link(n,s,dom,80,"-WS-80","ws=1&host="+dom),"rows":2})
        if t_on and r["tls"] in ("tls","both"):
            items.insert(0,{"k":"ssh_tls","value":"%s:443@%s:%s"%(dom,n,s),"rows":2})
            apps.insert(0,{"k":"app_link_tls","value":app_link(n,s,dom,443,"-WS-TLS","ws=1&host=%s&tls=1&sni=%s"%(dom,dom)),"rows":2})
        items[len(apps):len(apps)]=apps
    else:
        dns=r["transport"]=="dns"
        if dns:
            items=dns_head()
        for m in (MODES if r["tls"]=="both" else (r["tls"],)):
            tls=m=="tls"
            if tls and not t_on:
                continue
            grpc=r["transport"]=="grpc"
            xhttp=r["transport"]=="xhttp"
            tail=h+("-DNS" if dns else "")+("-TLS" if tls else "-80")
            addr="127.0.0.1" if dns else dom
            port=VAYDNS_LOCAL if dns else 443 if tls else 80
            sec="sni=%s&fp=chrome&%s"%(dom,"alpn=h2&" if (grpc or xhttp) else "") if tls else ""
            if grpc:
                net="type=grpc&serviceName=%s-grpc&mode=gun"%p
            elif xhttp:
                net="type=xhttp&host=%s&path=%%2F%s-xhttp&mode=auto"%(dom,p)
            else:
                net="type=ws&host=%s&path=%%2F%s"%(dom,p)
            if p=="vmess":
                v=vmess_link(n,s,dom,tls,grpc,dns,xhttp)
            elif p=="vless":
                v="vless://%s@%s:%d?encryption=none&security=%s&%s%s#%s"%(s,addr,port,"tls" if tls else "none",sec,net,tail)
            else:
                v="trojan://%s@%s:%d?security=%s&%s%s#%s"%(quote(s,safe=""),addr,port,"tls" if tls else "none",sec,net,tail)
            items.append({"k":("dns_link_" if dns else "link_")+("tls" if tls else "plain"),"value":v,"rows":4})
        items.append({"k":"pass" if p=="trojan" else "uuid","value":s,"rows":1})
        if r["transport"]=="grpc":
            items.append({"k":"grpc_service","value":p+"-grpc","rows":1})
        if r["transport"]=="xhttp":
            items.append({"k":"xhttp_path","value":"/"+p+"-xhttp","rows":1})
    items+=apisub.info_items(r)
    if public_on() or r["public"]:
        items.insert(0,{"k":"page","value":page_url(r["ptoken"] if token_mode() else n),"rows":1})
    cn=CONN.get(n,{})
    act=is_live(n,r["proto"],r["status"],cn.get("sess",0))
    spu,spd=speed_of(n) if act else (0,0)
    return jsonify(flow=is_flow(n,r["proto"],act),conn=cn.get("n",0),conn_x=conn_x(n),conn_ips=cn.get("ip_list",[]),conn_by=cn.get("by",{}),conn_hw=cn.get("hwl",[]),conn_mode=CONN_MODE[0],conn_limit=r["conn_limit"],items=items,active=act,sp_up=spu,sp_down=spd,status=r["status"],up=r["up"],down=r["down"],quota=r["quota"],created=r["created"],expires=r["expires"],proto=p,transport=r["transport"],tls=r["tls"],tls_on=t_on,host=dom,server_ip=get("server_ip",""),note=r["note"],dns_ok=bool(slowdns_domain() and slowdns_pub()) if r["transport"]=="slowdns" else bool(vaydns_domain() and vaydns_pub()))
def parse_common(d,creating):
    try:
        out={}
        now=int(time.time())
        if d.get("expires") not in (None,""):
            e=int(d["expires"])
            if e<0 or e>now+3650*86400:
                return None
            out["expires"]=e
        elif creating or d.get("days") not in (None,""):
            days=int(d.get("days") or 0)
            if not 0<=days<=3650:
                return None
            out["expires"]=now+days*86400 if days else 0
        if creating or d.get("quota_gb") not in (None,""):
            q=float(d.get("quota_gb") or 0)
            if not 0<=q<=100000:
                return None
            out["quota"]=int(q*GB)
        if creating or d.get("conn_limit") not in (None,""):
            cl=int(d.get("conn_limit") or 0)
            if not 0<=cl<=CONN_MAX:
                return None
            out["conn_limit"]=cl
        if creating or "monthly" in d:
            out["monthly"]=1 if d.get("monthly") else 0
        return out
    except (TypeError,ValueError):
        return None
@app.post("/api/accounts")
@auth
def create():
    d=request.get_json(silent=True) or {}
    proto=d.get("proto")
    name=str(d.get("name","")).strip().lower()
    if proto not in PROTOS:
        return err("bad_proto")
    if not NAME_RE.fullmatch(name):
        return err("bad_name")
    if name in RESERVED:
        return err("name_reserved")
    creator=str(d.get("_creator") or "")   # the bot sets it to the Telegram admin who creates the account
    if not re.fullmatch(r"[a-z][a-z0-9_]{4,31}",creator):
        creator=""
    nid=str(d.get("node") or "").strip()
    if nid and not nodes.usable(nid):
        return err("bad_node")
    t_on=nodes.tls_on(nid) if nid else tls_on()
    pc=parse_common(d,True)
    if pc is None:
        return err("bad_values")
    if proto!="ssh":
        pc["conn_limit"]=0
    if pc["expires"] and pc["expires"]<=int(time.time()):
        return err("past_date")
    tls=d.get("tls","both" if proto=="ssh" else "tls")
    if tls not in ("tls","plain","both"):
        return err("bad_values")
    transport=d.get("transport","ws")
    if transport not in TRANSPORTS:
        return err("bad_values")
    if proto!="ssh" and transport=="slowdns":
        return err("bad_values")
    elif proto!="ssh":
        transport=transport if transport in ("grpc","xhttp","dns") else "ws"
    elif transport in ("grpc","xhttp"):
        return err("bad_values")
    if transport in ("udp","direct") or (proto=="ssh" and transport in ("dns","slowdns")):
        tls="plain"
    elif transport=="ssl":
        tls="tls"
        if not t_on:
            return err("combo_disabled",400,"sshssl:tls")
    dk=nodes.keys_denied(nid,acct_keys(proto,transport,tls)) if nid else keys_denied(acct_keys(proto,transport,tls))
    if dk:
        return err("combo_disabled",400,dk)
    sec=str(d.get("secret") or "").strip()
    if proto in ("vless","vmess"):
        sec=sec.lower() or str(uuid.uuid4())
        if not UUID_RE.fullmatch(sec):
            return err("bad_uuid")
    else:
        sec=sec or gen_pass()
        if not SECRET_RE.fullmatch(sec):
            return err("bad_secret")
    note=str(d.get("note") or "")[:100]
    pub=1 if d.get("public") else 0
    with LOCK:
        c=db()
        try:
            if c.execute("SELECT 1 FROM accounts WHERE name=?",(name,)).fetchone():
                return err("name_taken")
            uid=None
            if proto=="ssh" and not nid:
                if sysuser_exists(name):
                    return err("name_reserved")
                try:
                    uid=next_uid(c)
                    ssh_add(name,sec,uid)
                except RuntimeError as e:
                    return err("system",400,str(e))
            now=int(time.time())
            c.execute("INSERT INTO accounts(name,proto,secret,uid,created,expires,quota,note,status,tls,transport,conn_limit,public,ptoken,monthly,mkey,node,creator) VALUES(?,?,?,?,?,?,?,?,'active',?,?,?,?,?,?,?,?,?)",(name,proto,sec,uid,now,pc["expires"],pc["quota"],note,tls,transport,pc["conn_limit"],pub,new_token(),pc.get("monthly",0),month_key() if pc.get("monthly") else "",nid,creator))
            c.commit()
            audit("account-create","%s %s%s"%(name,proto,(" node="+nid) if nid else ""))
            if nid:
                pass
            elif proto=="ssh":
                collect(c)
                nft_apply(c)
            else:
                xray_sync(c)
        finally:
            c.close()
    return jsonify(ok=True,name=name)
@app.patch("/api/accounts/<name>")
@auth
def edit(name):
    d=request.get_json(silent=True) or {}
    with LOCK:
        c=db()
        try:
            r=c.execute("SELECT * FROM accounts WHERE name=?",(name,)).fetchone()
            if not r:
                return err("not_found",404)
            if not r["node"]:
                collect(c)
            sets={}
            sec=None
            if d.get("regen"):
                sec=str(uuid.uuid4()) if r["proto"] in ("vless","vmess") else gen_pass()
            elif d.get("secret"):
                sec=str(d["secret"]).strip()
                if r["proto"] in ("vless","vmess"):
                    sec=sec.lower()
                    if not UUID_RE.fullmatch(sec):
                        return err("bad_uuid")
                elif not SECRET_RE.fullmatch(sec):
                    return err("bad_secret")
            if sec:
                sets["secret"]=sec
            pc=parse_common(d,False)
            if pc is None:
                return err("bad_values")
            if "expires" in pc:
                sets["expires"]=pc["expires"]
            if "quota" in pc:
                sets["quota"]=pc["quota"]
            if "conn_limit" in pc and r["proto"]=="ssh":
                sets["conn_limit"]=pc["conn_limit"]
            if "monthly" in pc and pc["monthly"]!=r["monthly"]:
                sets["monthly"]=pc["monthly"]
                sets["mkey"]=month_key() if pc["monthly"] else ""
            if d.get("tls"):
                if d["tls"] not in ("tls","plain","both"):
                    return err("bad_values")
                sets["tls"]=d["tls"]
            if d.get("transport"):
                okt=V2NETS+("dns",) if r["proto"]!="ssh" else ("ws","ssl","direct","udp","dns","slowdns")
                if d["transport"] not in okt:
                    return err("bad_values")
                sets["transport"]=d["transport"]
            ntr=sets.get("transport",r["transport"])
            if r["proto"]=="ssh" and ntr in ("udp","direct","dns","slowdns"):
                sets["tls"]="plain"
            elif r["proto"]=="ssh" and ntr=="ssl":
                sets["tls"]="tls"
                if ntr!=r["transport"] and not (nodes.tls_on(r["node"]) if r["node"] else tls_on()):
                    return err("combo_disabled",400,"sshssl:tls")
            ntls=sets.get("tls",r["tls"])
            if (ntls,ntr)!=(r["tls"],r["transport"]):
                dk=nodes.keys_denied(r["node"],acct_keys(r["proto"],ntr,ntls)) if r["node"] else keys_denied(acct_keys(r["proto"],ntr,ntls))
                if dk:
                    return err("combo_disabled",400,dk)
            if "note" in d:
                sets["note"]=str(d.get("note") or "")[:100]
            if "manual" in d:
                sets["manual"]=1 if d["manual"] else 0
            if "public" in d:
                sets["public"]=1 if d["public"] else 0
            if d.get("reset"):
                sets["up"]=0
                sets["down"]=0
                sets["ctr"]=r["ctr"]+1
            if sets:
                sets["rev"]=r["rev"]+1
                c.execute("UPDATE accounts SET "+",".join(k+"=?" for k in sets)+" WHERE name=?",list(sets.values())+[name])
                c.commit()
            if sets:
                audit("account-edit","%s %s"%(name,",".join(k for k in sorted(sets) if k not in ("up","down","mkey","rev","ctr"))))
            if sec and r["proto"]=="ssh" and not r["node"]:
                ssh_pass(name,sec)
            reconcile(c)
        finally:
            c.close()
    return jsonify(ok=True)
@app.delete("/api/accounts/<name>")
@auth
def delete(name):
    with LOCK:
        c=db()
        try:
            r=c.execute("SELECT * FROM accounts WHERE name=?",(name,)).fetchone()
            if not r:
                return err("not_found",404)
            rem=bool(r["node"])
            if not rem:
                collect(c)
            if r["proto"]=="ssh" and not rem:
                ssh_del(name)
            c.execute("DELETE FROM accounts WHERE name=?",(name,))
            c.execute("DELETE FROM node_links WHERE name=?",(name,))
            apisub.on_delete(c,name)
            c.commit()
            audit("account-delete",name)
            if rem:
                pass
            elif r["proto"]=="ssh":
                nft_apply(c)
            else:
                xray_sync(c)
        finally:
            c.close()
    return jsonify(ok=True)
GEO=[0,False]
def geo_lookup(ip):
    for url in ("https://ipwho.is/%s"%ip,"https://ipapi.co/%s/json/"%ip):
        try:
            with urlopen(Request(url,headers={"User-Agent":"isile"}),timeout=5) as r:
                cc=str(json.loads(r.read(65536).decode("utf-8","replace")).get("country_code","")).upper()
            if re.fullmatch(r"^[A-Z]{2}$",cc):
                return cc
        except Exception:
            pass
    return ""
def geo_job(ip):
    try:
        cc=geo_lookup(ip)
        if cc:
            puts({"geo_ip":ip,"geo_cc":cc})
    finally:
        GEO[0]=time.time()
        GEO[1]=False
def server_cc():
    ip=get("server_ip","")
    if not ip:
        return ""
    g=gets("geo_ip","geo_cc")
    if g.get("geo_ip")==ip and g.get("geo_cc"):
        return g["geo_cc"]
    if not GEO[1] and time.time()-GEO[0]>600:
        GEO[1]=True
        threading.Thread(target=geo_job,args=(ip,),daemon=True).start()
    return ""
def hwid_limited(ip):
    now=time.time()
    if len(HW_RATE)>5000:
        for k in [k for k,v in HW_RATE.items() if now-v[1]>60]:
            HW_RATE.pop(k,None)
        if len(HW_RATE)>5000:
            HW_RATE.clear()
    if len(HW_BAD)>5000:
        for k in [k for k,v in HW_BAD.items() if now-v[1]>600]:
            HW_BAD.pop(k,None)
        if len(HW_BAD)>5000:
            HW_BAD.clear()
    r=HW_RATE.get(ip)
    if not r or now-r[1]>60:
        r=HW_RATE[ip]=[0,now]
    r[0]+=1
    b=HW_BAD.get(ip)
    return r[0]>600 or bool(b and b[0]>=20 and now-b[1]<600)
def hwid_bad(ip):
    now=time.time()
    b=HW_BAD.get(ip)
    if not b or now-b[1]>600:
        b=HW_BAD[ip]=[0,now]
    b[0]+=1
@app.route("/api/hwid",methods=["GET","POST"])
def hwid_beat():
    """Device beacon of the owner's own app: u=account name (optional for V2Ray, found from k), h=device id, and either k=account secret or sig+ts
    (sig = hex HMAC-SHA256 keyed by the secret over "u|h|ts", ts = unix seconds); bye=1 reports a disconnect."""
    ip=client_ip()
    if hwid_limited(ip):
        return err("too_many",429)
    d=request.get_json(silent=True)
    d=d if isinstance(d,dict) else {}
    g=lambda k:str(d.get(k) if d.get(k) is not None else request.values.get(k,"")).strip()
    u,h=g("u"),g("h")
    if (u and not RE_UNAME.fullmatch(u)) or not HW_RE.fullmatch(h):
        hwid_bad(ip)
        return err("bad_request",400)
    c=db()
    try:
        if u:
            r=c.execute("SELECT name,proto,secret,status,transport FROM accounts WHERE name=?",(u,)).fetchone()
        else:
            # V2Ray apps do not know the account name: the UUID / password identifies it (k only, no signature)
            rs=c.execute("SELECT name,proto,secret,status,transport FROM accounts WHERE secret=? AND proto IN ('vless','vmess','trojan')",(g("k"),)).fetchall() if g("k") else []
            r=rs[0] if len(rs)==1 else None
            u=r["name"] if r else ""
    finally:
        c.close()
    ok=False
    if r:
        k,sig,ts=g("k"),g("sig"),g("ts")
        if k:
            ok=hmac.compare_digest(k.encode(),r["secret"].encode())
        elif sig and ts.isdigit() and abs(time.time()-int(ts))<=300:
            want=hmac.new(r["secret"].encode(),("%s|%s|%s"%(u,h,ts)).encode(),"sha256").hexdigest()
            ok=hmac.compare_digest(sig.lower().encode(),want.encode())
    if not ok:
        hwid_bad(ip)
        return err("denied",403)
    if r["status"]!="active":
        return err("inactive",403)
    if r["proto"]=="ssh" and r["transport"]=="udp":
        return jsonify(ok=True,counted=False,ttl=HW_TTL)
    now=time.time()
    with HW_LOCK:
        t=HW.setdefault(u,{})
        if g("bye") in ("1","true"):
            t.pop(h,None)
        else:
            v=t.get(h)
            if v and now-v[1]<=HW_TTL*4:
                v[1],v[2],v[3]=now,ip,v[3]+1
            else:
                if len(t)>=HW_MAX:
                    t.pop(min(t,key=lambda x:t[x][1]),None)
                t[h]=[now,now,ip,1]
    resp=jsonify(ok=True,counted=CONN_MODE[0]=="hwid",ttl=HW_TTL)
    resp.headers["Cache-Control"]="no-store"
    return resp
@app.get("/api/public/<name>")
def public_api(name):
    r=public_row(name)
    if not r:
        return err("not_found",404)
    name=r["name"]
    vis=pub_visible(r)
    cn=CONN.get(name,{})
    act=is_live(name,r["proto"],r["status"],cn.get("sess",0))
    now=int(time.time())
    used=r["up"]+r["down"]
    o={"style":pub_style(),"fields":vis,"now":now}
    if "name" in vis:
        o["name"]=name
    def has(*k):
        return any(x in vis for x in k)
    if "status" in vis:
        o["status"]=r["status"]
    if "conn" in vis:
        o["active"]=act
        o["flow"]=is_flow(name,r["proto"],act)
    if has("left"):
        o["left"]=max(0,r["expires"]-now) if r["expires"] else None
        o["span"]=max(0,r["expires"]-r["created"]) if r["expires"] else None
    if "expires" in vis:
        o["expires"]=r["expires"]
    if "created" in vis:
        o["created"]=r["created"]
    if "used" in vis:
        o["used"]=used
    if "limit" in vis:
        o["quota"]=r["quota"]
    if "remaining" in vis:
        o["rem"]=max(0,r["quota"]-used) if r["quota"] else -1
    if "percent" in vis:
        o["pct"]=round(used/r["quota"]*100,1) if r["quota"] else -1
    if "updown" in vis:
        o["up"]=r["up"]
        o["down"]=r["down"]
    if "speed" in vis:
        spu,spd=speed_of(name) if act else (0,0)
        o["sp_up"]=spu
        o["sp_down"]=spd
    if has("dev_limit","dev_active"):
        o["counted"]=r["proto"]=="ssh" or CONN_MODE[0]=="hwid"
        if "dev_limit" in vis:
            o["conn_limit"]=r["conn_limit"]
        if "dev_active" in vis:
            o["conn"]=cn.get("n",0)
    if "via" in vis:
        o["via"]={"proto":r["proto"],"transport":r["transport"],"tls":r["tls"]} if is_live(name,r["proto"],r["status"],cn.get("sess",0)) else None
    if "seen" in vis:
        o["seen"]=now if act else last_seen(name)
    if "protocol" in vis:
        o["protocol"]={"proto":r["proto"],"transport":r["transport"],"tls":r["tls"]}
    if "server" in vis:
        try:
            prof=nodes.profile(r["node"]) if r["node"] else None
        except (KeyError,IndexError):
            prof=None
        o["server"]=(prof or {}).get("host") or host()
    if "location" in vis:
        o["cc"]=server_cc()
    return jsonify(o)
@app.get("/<name>")
def public_page(name):
    name=name.lower()
    res=apisub.handle(name)  # API and subscription links share the /<hash> form
    if res is not None:
        return res
    if name in RESERVED or not public_row(name):
        return "Not found",404
    return render_template("public.html",name=name,version=VERSION,tz=panel_tz())
apisub.setup(globals())
tgbot.setup(globals())
nodes.setup(globals())
hosting.setup(globals())
applink.setup(globals())
def main():
    cmd=sys.argv[1] if len(sys.argv)>1 else "serve"
    init_db()
    if cmd=="setup":
        put("admin_user",os.environ["VPN_ADMIN_USER"])
        put("admin_hash",generate_password_hash(os.environ["VPN_ADMIN_PASS"]))
        puts({"domain":os.environ.get("VPN_DOMAIN",""),"server_ip":os.environ.get("VPN_SERVER_IP","")})
        pdv=os.environ.get("VPN_PANEL_DOMAIN","").strip().lower()
        if pdv and DOMAIN_RE.fullmatch(pdv) and os.environ.get("VPN_DOMAIN","") and pdv!=os.environ.get("VPN_DOMAIN",""):
            put("panel_domain",pdv)
        if re.fullmatch(r"[0-9]{4,5}",os.environ.get("VPN_PANEL_PORT","")) and 1024<=int(os.environ["VPN_PANEL_PORT"])<=65535:
            put("port_panel",os.environ["VPN_PANEL_PORT"])
        c=db()
        write_xray_conf(c)
        c.close()
        return
    if cmd=="setadmin":
        if os.environ.get("VPN_ADMIN_USER"):
            put("admin_user",os.environ["VPN_ADMIN_USER"])
        if os.environ.get("VPN_ADMIN_PASS"):
            put("admin_hash",generate_password_hash(os.environ["VPN_ADMIN_PASS"]))
        if os.environ.get("VPN_ADMIN_USER") or os.environ.get("VPN_ADMIN_PASS"):
            rotate_sessions()
        return
    if cmd=="applink-off":
        put("applink_on","0")
        audit("applink-disabled-terminal")
        return
    if cmd=="rm2fa":
        c=db()
        c.execute("DELETE FROM settings WHERE k IN ('totp_secret','totp_last')")
        c.commit()
        c.close()
        audit("2fa-disabled-terminal")
        return
    if cmd=="tfa-gen":
        sec=base64.b32encode(secrets.token_bytes(20)).decode()
        issuer="isile"+((" "+host()) if host() else "")
        print(sec)
        print("otpauth://totp/%s?secret=%s&issuer=%s&algorithm=SHA1&digits=6&period=30"%(quote(issuer+":"+get("admin_user","admin")),sec,quote(issuer)))
        return
    if cmd=="tfa-on":
        sec=os.environ.get("TFA_SECRET","")
        if not re.fullmatch(r"[A-Z2-7]{32}",sec):
            sys.exit(2)
        n=totp_verify(sec,os.environ.get("TFA_CODE",""))
        if n is None:
            sys.exit(1)
        puts({"totp_secret":sec,"totp_last":n})
        audit("2fa-enabled-terminal")
        return
    if cmd=="cfip":
        sys.exit(0 if is_cf(sys.argv[2:]) else 1)
    if cmd=="comps":
        c=db()
        try:
            for k in REMOVABLE:
                print(k,int(comp_installed(k)),block_state(k),comp_accounts(c,k))
        finally:
            c.close()
        return
    if cmd=="combos-on":
        k=sys.argv[2] if len(sys.argv)>2 else ""
        if k not in REMOVABLE:
            sys.exit(2)
        put("combos_off",",".join(sorted(combos_off()-set(comp_combos(k)))))
        return
    if cmd=="reset":
        e=do_reset()
        if e:
            print(e,file=sys.stderr)
            sys.exit(1)
        audit("system-reset-terminal")
        return
    if cmd=="node-join":
        sys.exit(nodes.join_cli())
    if cmd=="setselfsigned":
        put("selfsigned","1")
        return
    if cmd=="setserver":
        if os.environ.get("VPN_SERVER_IP"):
            put("server_ip",os.environ["VPN_SERVER_IP"])
        return
    if cmd=="setdomain":
        put("domain",os.environ["VPN_DOMAIN"])
        return
    if cmd=="setpaneldomain":
        v=os.environ.get("VPN_PANEL_DOMAIN","").strip().lower()
        if v and not DOMAIN_RE.fullmatch(v):
            sys.exit(2)
        put("panel_domain",v)
        return
    if cmd=="svcs":
        print(" ".join(expected_units()))
        return
    if cmd=="applycomps":
        c=db()
        try:
            apply_components(c)
        finally:
            c.close()
        return
    app.config.update(SECRET_KEY=get("secret_key"),SESSION_COOKIE_NAME="vpnsid",SESSION_COOKIE_SECURE=panel_https(),SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Strict",MAX_CONTENT_LENGTH=65536,PERMANENT_SESSION_LIFETIME=timedelta(days=360))
    with LOCK:
        c=db()
        nft_apply(c)
        reconcile(c)
        try:
            apply_components(c)
        except Exception:
            traceback.print_exc()
        try:
            banner_boot()
        except Exception:
            traceback.print_exc()
        c.close()
    threading.Thread(target=worker,daemon=True).start()
    threading.Thread(target=conn_worker,daemon=True).start()
    threading.Thread(target=udp_follow,daemon=True).start()
    if get("node_mode")=="1":
        nodes.start_agent()
    else:
        tgbot.start()
    from waitress import serve
    serve(app,host="127.0.0.1",port=8000,threads=16)
if __name__=="__main__":
    main()
