"""isile 1.13.0: hosting of small projects (static sites, Python apps/bots, PHP) next to the VPN.

Design (safety first, nothing here touches the VPN ports, stunnel, the mux or the panel's own login):
  * Every project runs under its OWN system user (ih-<name>) in a sandboxed systemd unit: no privileges, read-only system, only its own
    folder writable, memory/CPU/process limits, no access to the panel's folders, and nftables rules (own table, separate from every
    other feature) that stop it from connecting to this server's own addresses or private networks. Internet access stays open.
  * Static projects and media links are served by hosting_web.py (unprivileged, refuses hidden/source/database files and symlinks);
    Python and PHP projects listen on 127.0.0.1 and hosting_web.py forwards /app/<name>/... to them. nginx only gets one location
    (/app/) through an include file, and only while hosting is on.
  * The panel (root) touches project files only through directory file descriptors with O_NOFOLLOW, so a project can never make the
    panel read or overwrite something outside its folder by planting a symlink. Secrets (environment variables) are kept in a root-only
    file and are never sent back to a browser or the app.
All of it is optional: nothing is installed or changed until the administrator turns hosting on.
"""
import os,re,io,json,stat,time,errno,base64,shutil,secrets,zipfile,threading,subprocess,pwd
from flask import jsonify,request

A=None
class _NS:
    def __init__(s,g):
        s.__dict__["_g"]=g
    def __getattr__(s,k):
        try:
            return s._g[k]
        except KeyError:
            raise AttributeError(k)

ROOT="/var/lib/isile-hosting"
PROJ=ROOT+"/projects"
META=ROOT+"/meta"
MEDIA=ROOT+"/media"
ETC="/etc/isile-hosting"
ENVD=ETC+"/env"
NGX=ETC+"/nginx"
SYSD="/etc/systemd/system"
NAME_RE=re.compile(r"^[a-z][a-z0-9-]{1,23}[a-z0-9]$")
RESERVED={"api","static","admin","panel","media","app","default","isile","root","www","web","test"}
TYPES=("static","python","php")
ENTRY_RE=re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]{0,99}$")
ENV_KEY_RE=re.compile(r"^[A-Z][A-Z0-9_]{0,39}$")
ENV_DENY=("LD_","PYTHON","ISILE_","PATH","HOME","USER","LOGNAME","SHELL","PORT","HOST","TMPDIR","LANG","LC_","NOTIFY","INVOCATION","JOURNAL","SYSTEMD","LISTEN","MEMORY","CREDENTIALS","MANAGERPID","SHLVL","VIRTUAL_ENV","PHP_","PWD","OLDPWD")
PKG_RE=re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,60}(\[[A-Za-z0-9,._-]{1,40}\])?((==|>=|<=|~=|!=|<|>)[A-Za-z0-9.*+!_-]{1,30})?$")
MEDIA_EXT={"jpg","jpeg","png","gif","webp","mp4","webm","mov","mp3","ogg","pdf"}
PORT_LO,PORT_HI=18100,18999
MAX_PROJECTS=20
MAX_TEXT=2*1024*1024            # biggest file the editor opens or saves
MAX_CHUNK=24*1024               # bytes per upload piece (base64 plus the link's own wrapping stays under the 64 KB request limit)
MAX_PROJECT_BYTES=500*1024*1024
MAX_ZIP_BYTES=300*1024*1024
MAX_ZIP_FILES=5000
MAX_MEDIA_BYTES=80*1024*1024
MAX_ENV=30
LOCK=threading.RLock()
JOBS={}          # project -> {"op","state","log","t"}  (pip jobs)
SETUP={"state":"idle","log":"","t":0}   # enabling hosting / installing PHP

class HErr(Exception):
    def __init__(s,code,status=400):
        s.code=code
        s.status=status

def api(f):
    """Turns HErr into the panel's error reply and logs unexpected failures as a plain 'system' error."""
    import functools
    @functools.wraps(f)
    def w(*a,**k):
        try:
            return f(*a,**k)
        except HErr as e:
            return A.err(e.code,e.status)
        except PermissionError:
            return A.err("bad_path",400)
        except OSError as e:
            if e.errno in (errno.ELOOP,errno.ENOTDIR,errno.EISDIR):
                return A.err("bad_path",400)
            if e.errno==errno.ENOENT:
                return A.err("not_found",404)
            if e.errno==errno.ENOSPC:
                return A.err("disk_full",507)
            return A.err("system",500,str(e.strerror or "")[:80])
    return w

def sh(cmd,timeout=30,inp=None,env=None):
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout,input=inp,env=env)
        return r.returncode,(r.stdout or "")+(r.stderr or "")
    except subprocess.TimeoutExpired:
        return 124,"timeout"
    except OSError as e:
        return 127,str(e)

def d_json():
    d=request.get_json(silent=True)
    return d if isinstance(d,dict) else {}

def is_on():
    return A.get("hosting_on","0")=="1"

# ------------------------------------------------------------------ names, users, meta
def valid_name(n):
    return isinstance(n,str) and bool(NAME_RE.match(n)) and n not in RESERVED

def uname(n):
    return "ih-"+n

def user_ids(n):
    try:
        p=pwd.getpwnam(uname(n))
        return p.pw_uid,p.pw_gid
    except KeyError:
        raise HErr("not_found",404)

def meta_path(n):
    return "%s/%s.json"%(META,n)

def load_meta(n):
    if not valid_name(n):
        raise HErr("not_found",404)
    try:
        with open(meta_path(n),encoding="utf-8") as f:
            m=json.load(f)
        if isinstance(m,dict) and m.get("name")==n:
            return m
    except (OSError,ValueError):
        pass
    raise HErr("not_found",404)

def save_meta(m):
    tmp=meta_path(m["name"])+".tmp"
    with open(tmp,"w",encoding="utf-8") as f:
        json.dump(m,f,ensure_ascii=False)
    os.chmod(tmp,0o644)
    os.replace(tmp,meta_path(m["name"]))

def all_meta():
    out=[]
    try:
        names=sorted(os.listdir(META))
    except OSError:
        return out
    for fn in names:
        if fn.endswith(".json") and valid_name(fn[:-5]):
            try:
                out.append(load_meta(fn[:-5]))
            except HErr:
                pass
    return out

def free_port():
    used={m.get("port") for m in all_meta()}
    for p in range(PORT_LO,PORT_HI+1):
        if p not in used:
            return p
    raise HErr("too_many_projects")

def unit(n):
    return "isile-host@%s.service"%n

def proj_dir(n):
    return "%s/%s"%(PROJ,n)

def modes(m):
    pub=m.get("type")=="static"
    return (0o755 if pub else 0o750),(0o644 if pub else 0o640)

# ------------------------------------------------------------------ file access: directory descriptors, never following links
def split_rel(rel):
    if not isinstance(rel,str) or len(rel)>400:
        raise HErr("bad_path")
    parts=[p for p in rel.replace("\\","/").split("/") if p not in ("",".")]
    if len(parts)>14 or any(p==".." or "\x00" in p or len(p)>120 for p in parts):
        raise HErr("bad_path")
    return parts

def open_dir(n,parts,make=False,m=None):
    """Opens the project folder and walks down `parts`, refusing symlinks; creates missing folders when make=True."""
    fd=os.open(proj_dir(n),os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for p in parts:
            try:
                nfd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            except FileNotFoundError:
                if not make:
                    raise
                dm,_=modes(m)
                os.mkdir(p,dm,dir_fd=fd)
                uid,gid=user_ids(n)
                nfd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
                os.fchown(nfd,uid,gid)
                os.fchmod(nfd,dm)
            os.close(fd)
            fd=nfd
        return fd
    except BaseException:
        os.close(fd)
        raise

def tree_size(fd,limit,depth=0):
    """Bytes under an open directory (links are counted as themselves, never followed)."""
    total=0
    if depth>30:
        return total
    for name in os.listdir(fd):
        try:
            st=os.stat(name,dir_fd=fd,follow_symlinks=False)
        except OSError:
            continue
        if stat.S_ISDIR(st.st_mode):
            try:
                sub=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            except OSError:
                continue
            try:
                total+=tree_size(sub,limit-total,depth+1)
            finally:
                os.close(sub)
        else:
            total+=st.st_size
        if total>limit:
            return total
    return total

def used_bytes(n):
    try:
        fd=os.open(proj_dir(n),os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    except OSError:
        return 0
    try:
        return tree_size(fd,MAX_PROJECT_BYTES*2)
    finally:
        os.close(fd)

def media_dir(n,make=False):
    p="%s/%s"%(MEDIA,n)
    if make:
        os.makedirs(p,0o755,exist_ok=True)
    return p

def media_used(n):
    t=0
    try:
        for fn in os.listdir(media_dir(n)):
            try:
                t+=os.lstat("%s/%s/%s"%(MEDIA,n,fn)).st_size
            except OSError:
                pass
    except OSError:
        pass
    return t

def check_quota(n,extra):
    if used_bytes(n)+extra>MAX_PROJECT_BYTES:
        raise HErr("quota_full",413)

def rmtree_at(dfd,name,depth=0):
    if depth>40:
        raise HErr("bad_path")
    st=os.stat(name,dir_fd=dfd,follow_symlinks=False)
    if stat.S_ISDIR(st.st_mode):
        sub=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=dfd)
        try:
            for x in os.listdir(sub):
                rmtree_at(sub,x,depth+1)
        finally:
            os.close(sub)
        os.rmdir(name,dir_fd=dfd)
    else:
        os.unlink(name,dir_fd=dfd)

def write_stream(n,m,parts,src,limit,mode_override=None):
    """Creates/overwrites project/<parts> from a file-like object, owned by the project user. Returns bytes written."""
    if not parts:
        raise HErr("bad_path")
    uid,gid=user_ids(n)
    dfd=open_dir(n,parts[:-1],True,m)
    try:
        try:
            st=os.stat(parts[-1],dir_fd=dfd,follow_symlinks=False)
            if not stat.S_ISREG(st.st_mode):
                raise HErr("bad_path")
        except FileNotFoundError:
            pass
        tmp=".w-%s"%secrets.token_hex(5)
        fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=dfd)
        done=0
        try:
            while True:
                b=src.read(65536)
                if not b:
                    break
                done+=len(b)
                if done>limit:
                    raise HErr("too_big",413)
                os.write(fd,b)
            os.fchown(fd,uid,gid)
            os.fchmod(fd,mode_override or modes(m)[1])
        except BaseException:
            os.close(fd)
            try:
                os.unlink(tmp,dir_fd=dfd)
            except OSError:
                pass
            raise
        os.close(fd)
        os.rename(tmp,parts[-1],src_dir_fd=dfd,dst_dir_fd=dfd)
        return done
    finally:
        os.close(dfd)

# ------------------------------------------------------------------ environment variables (root-only file)
def env_path(n):
    return "%s/%s.env"%(ENVD,n)

def env_load(n):
    out={}
    try:
        with open(env_path(n),encoding="utf-8") as f:
            for line in f:
                mm=re.match(r'^([A-Z][A-Z0-9_]*)="(.*)"\n?$',line)
                if mm:
                    out[mm.group(1)]=mm.group(2).replace('\\"','"').replace("\\\\","\\")
    except OSError:
        pass
    return out

def env_save(n,d):
    os.makedirs(ENVD,0o700,exist_ok=True)
    tmp=env_path(n)+".tmp"
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        for k in sorted(d):
            f.write('%s="%s"\n'%(k,d[k].replace("\\","\\\\").replace('"','\\"')))
    os.replace(tmp,env_path(n))

# ------------------------------------------------------------------ systemd / firewall provisioning
UNIT_TEMPLATE="""[Unit]
Description=isile hosted project %i
After=network.target
[Service]
Type=simple
WorkingDirectory=/var/lib/isile-hosting/projects/%i
EnvironmentFile=-/etc/isile-hosting/env/%i.env
ExecStart=/usr/bin/python3 __BASE__/hosting_run.py %i
Restart=on-failure
RestartSec=3
StartLimitIntervalSec=120
StartLimitBurst=6
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
RestrictNamespaces=yes
RestrictRealtime=yes
RestrictSUIDSGID=yes
LockPersonality=yes
SystemCallArchitectures=native
SystemCallFilter=@system-service
SystemCallErrorNumber=EPERM
CapabilityBoundingSet=
AmbientCapabilities=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
ReadWritePaths=/var/lib/isile-hosting/projects/%i
InaccessiblePaths=-/var/lib/vpnpanel -/etc/vpnpanel -/etc/letsencrypt -/root -/etc/isile-hosting -/var/lib/isile-hosting/media
TasksMax=96
LimitNOFILE=2048
LimitCORE=0
"""
WEB_UNIT="""[Unit]
Description=isile hosting web server
After=network.target
[Service]
User=ihweb
Group=ihweb
ExecStart=/usr/bin/python3 __BASE__/hosting_web.py
Restart=always
RestartSec=2
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictNamespaces=yes
RestrictSUIDSGID=yes
LockPersonality=yes
CapabilityBoundingSet=
AmbientCapabilities=
RestrictAddressFamilies=AF_INET AF_UNIX
SystemCallFilter=@system-service
InaccessiblePaths=-/var/lib/vpnpanel -/etc/vpnpanel -/etc/letsencrypt -/root -/etc/isile-hosting/env
MemoryMax=256M
TasksMax=200
[Install]
WantedBy=multi-user.target
"""
FW_UNIT="""[Unit]
Description=isile hosting firewall rules
After=network-pre.target
Before=network.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=-/usr/sbin/nft -f /etc/isile-hosting/fw.nft
ExecStop=-/usr/sbin/nft delete table inet isile_host
[Install]
WantedBy=multi-user.target
"""
NGINX_SNIPPET="""# managed by isile hosting: public address of hosted projects
location ^~ /app/ {
    proxy_pass http://127.0.0.1:18080;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header Connection "";
    client_max_body_size 20m;
    proxy_read_timeout 60s;
    proxy_buffering on;
}
"""

def write_if_changed(path,text,mode=0o644):
    try:
        with open(path,encoding="utf-8") as f:
            if f.read()==text:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path),exist_ok=True)
    tmp=path+".tmp"
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,mode)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp,path)
    return True

def ensure_system_user():
    try:
        pwd.getpwnam("ihweb")
    except KeyError:
        sh(["useradd","--system","--no-create-home","--shell","/usr/sbin/nologin","ihweb"])

def write_firewall():
    """One nftables table of its own: projects may reach the internet but not this server's addresses or private networks."""
    uids=[]
    for m in all_meta():
        try:
            uids.append(pwd.getpwnam(uname(m["name"])).pw_uid)
        except KeyError:
            pass
    if uids:
        ids=", ".join(str(u) for u in sorted(set(uids)))
        body=("table inet isile_host\ndelete table inet isile_host\ntable inet isile_host {\n chain out {\n  type filter hook output priority 0; policy accept;\n"
              "  ct state established,related accept\n"
              "  meta skuid { %s } ip daddr { 127.0.0.53, 127.0.0.1 } udp dport 53 accept\n"
              "  meta skuid { %s } ip daddr { 127.0.0.53, 127.0.0.1 } tcp dport 53 accept\n"
              "  meta skuid { %s } fib daddr type local drop\n"
              "  meta skuid { %s } ip daddr { 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 169.254.0.0/16, 100.64.0.0/10 } drop\n"
              "  meta skuid { %s } ip6 daddr { fc00::/7, fe80::/10 } drop\n }\n}\n")%((ids,)*5)
    else:
        body="table inet isile_host\ndelete table inet isile_host\n"
    write_if_changed(ETC+"/fw.nft",body)
    rc,out=sh(["nft","-f",ETC+"/fw.nft"])
    if rc!=0:
        raise HErr("firewall_failed",500)

def apply_limits(m):
    n=m["name"]
    d="%s/isile-host@%s.service.d"%(SYSD,n)
    os.makedirs(d,exist_ok=True)
    mem=max(64,min(1024,int(m.get("mem",256))))
    cpu=max(10,min(100,int(m.get("cpu",50))))
    write_if_changed(d+"/10-project.conf","[Service]\nUser=%s\nGroup=%s\nMemoryMax=%dM\nMemorySwapMax=0\nCPUQuota=%d%%\n"%(uname(n),uname(n),mem,cpu))

def render_nginx():
    dom=A.get("domain","")
    rc,out=sh(["bash",A.BASE+"/setdomain.sh","--render",dom],timeout=60)
    return rc==0

def provision():
    """Idempotent: creates folders, units, firewall table and the nginx include, then starts the web server."""
    with LOCK:
        for p,mode in ((ROOT,0o755),(PROJ,0o755),(META,0o755),(MEDIA,0o755),(ETC,0o755),(ENVD,0o700),(NGX,0o755)):
            os.makedirs(p,exist_ok=True)
            os.chmod(p,mode)
        ensure_system_user()
        ch=False
        ch|=write_if_changed(SYSD+"/isile-host@.service",UNIT_TEMPLATE.replace("__BASE__",A.BASE))
        ch|=write_if_changed(SYSD+"/isile-hosting-web.service",WEB_UNIT.replace("__BASE__",A.BASE))
        ch|=write_if_changed(SYSD+"/isile-hosting-fw.service",FW_UNIT)
        for m in all_meta():
            apply_limits(m)
        write_firewall()
        write_if_changed(ROOT+"/web.json",json.dumps({"tls":bool(A.tls_on())}))
        os.chmod(ROOT+"/web.json",0o644)
        snippet_new=write_if_changed(NGX+"/app.conf",NGINX_SNIPPET)
        sh(["systemctl","daemon-reload"])
        sh(["systemctl","enable","--now","isile-hosting-fw.service"])
        sh(["systemctl","enable","--now","isile-hosting-web.service"])
        if ch:
            sh(["systemctl","restart","isile-hosting-web.service"])
        if snippet_new or not os.path.exists(NGX+"/.rendered"):
            if render_nginx():
                open(NGX+"/.rendered","w").close()
            else:
                raise HErr("nginx_failed",500)

def deprovision():
    with LOCK:
        for m in all_meta():
            sh(["systemctl","stop",unit(m["name"])])
        sh(["systemctl","disable","--now","isile-hosting-web.service"])
        try:
            os.unlink(NGX+"/app.conf")
            os.unlink(NGX+"/.rendered")
        except OSError:
            pass
        render_nginx()
        sh(["nft","delete","table","inet","isile_host"])
        sh(["systemctl","disable","--now","isile-hosting-fw.service"])

def run_setup(fn):
    with LOCK:
        if SETUP["state"]=="busy":
            raise HErr("busy",409)
        SETUP.update(state="busy",log="",t=int(time.time()))
    def job():
        try:
            fn()
            SETUP.update(state="done")
        except HErr as e:
            SETUP.update(state="error",log=e.code)
        except Exception as e:
            SETUP.update(state="error",log=str(e)[:300])
    threading.Thread(target=job,daemon=True).start()

# ------------------------------------------------------------------ project status
def status(n):
    rc,out=sh(["systemctl","show",unit(n),"--property=ActiveState,SubState,MainPID,MemoryCurrent,NRestarts,ActiveEnterTimestamp,UnitFileState,Result"],timeout=10)
    d={}
    for line in out.splitlines():
        if "=" in line:
            k,v=line.split("=",1)
            d[k]=v
    mem=d.get("MemoryCurrent","")
    return {"state":d.get("ActiveState","inactive"),"sub":d.get("SubState",""),"pid":int(d.get("MainPID","0") or 0),
            "mem":int(mem) if mem.isdigit() else 0,"restarts":int(d.get("NRestarts","0") or 0),"since":d.get("ActiveEnterTimestamp",""),
            "enabled":d.get("UnitFileState","")=="enabled","result":d.get("Result","")}

def base_url():
    dom=A.get("domain","")
    host=dom or A.get("server_ip","")
    return ("https://" if A.tls_on() and dom else "http://")+host

def summary(m,full=False):
    n=m["name"]
    st=status(n) if m["type"]!="static" else {"state":"static","sub":"","pid":0,"mem":0,"restarts":0,"since":"","enabled":True,"result":""}
    o={"name":n,"type":m["type"],"entry":m.get("entry",""),"docroot":m.get("docroot","."),"auto":bool(m.get("auto",True)),"port":m.get("port"),
       "created":m.get("created",0),"mem_limit":m.get("mem",256),"cpu_limit":m.get("cpu",50),"url":"%s/app/%s/"%(base_url(),n),**st}
    if full:
        o["used"]=used_bytes(n)
        o["media_used"]=media_used(n)
        o["env"]=[{"k":k,"len":len(v)} for k,v in sorted(env_load(n).items())]
        o["job"]=JOBS.get(n)
    return o

# ------------------------------------------------------------------ templates for a new project
TEMPLATES={
 "static":{"index.html":"<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Hello</title></head>\n<body><h1>It works</h1></body></html>\n"},
 "python":{"main.py":"import os\nfrom http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\n\n\nclass H(BaseHTTPRequestHandler):\n    def do_GET(self):\n        body = b'Hello from isile hosting'\n        self.send_response(200)\n        self.send_header('Content-Type', 'text/plain; charset=utf-8')\n        self.send_header('Content-Length', str(len(body)))\n        self.end_headers()\n        self.wfile.write(body)\n\n\n# the panel gives you HOST (127.0.0.1) and PORT; the public address is /app/<project>/ (ISILE_BASE)\nThreadingHTTPServer((os.environ['HOST'], int(os.environ['PORT'])), H).serve_forever()\n","requirements.txt":"# one package per line, then press \"Install requirements\"\n"},
 "php":{"index.php":"<?php\necho 'Hello from isile hosting';\n"},
}

# ------------------------------------------------------------------ API
@api
def api_state():
    on=is_on()
    return jsonify(on=on,php=os.path.exists("/usr/bin/php"),tls=bool(A.tls_on()),domain=A.get("domain",""),base=base_url(),setup=dict(SETUP),
                   limits={"projects":MAX_PROJECTS,"project_mb":MAX_PROJECT_BYTES//1048576,"media_mb":MAX_MEDIA_BYTES//1048576,"chunk":MAX_CHUNK,"text":MAX_TEXT},
                   projects=[summary(m) for m in all_meta()] if on else [])

@api
def api_enable():
    if is_on() and SETUP["state"]!="error":
        return jsonify(ok=True)
    def go():
        provision()
        A.put("hosting_on","1")
        A.audit("hosting-on","")
    run_setup(go)
    return jsonify(ok=True)

@api
def api_disable():
    d=d_json()
    if d.get("confirm")!="yes":
        raise HErr("bad_values")
    def go():
        deprovision()
        A.put("hosting_on","0")
        A.audit("hosting-off","")
    run_setup(go)
    return jsonify(ok=True)

@api
def api_php_install():
    def go():
        rc,out=sh(["apt-get","install","-y","--no-install-recommends","php-cli","php-sqlite3","php-curl","php-mbstring","php-xml","php-zip","php-gd"],timeout=900,env=dict(os.environ,DEBIAN_FRONTEND="noninteractive"))
        if rc!=0 or not os.path.exists("/usr/bin/php"):
            raise HErr("php_failed")
        A.audit("hosting-php","")
    run_setup(go)
    return jsonify(ok=True)

def need_on():
    if not is_on():
        raise HErr("hosting_off",409)

@api
def api_create():
    need_on()
    d=d_json()
    n=str(d.get("name","")).strip().lower()
    t=d.get("type")
    if not valid_name(n) or t not in TYPES:
        raise HErr("bad_values")
    if t=="php" and not os.path.exists("/usr/bin/php"):
        raise HErr("php_missing",409)
    with LOCK:
        if os.path.exists(meta_path(n)):
            raise HErr("exists",409)
        if len(all_meta())>=MAX_PROJECTS:
            raise HErr("too_many_projects")
        port=free_port()
        rc,out=sh(["useradd","--system","--user-group","--no-create-home","--shell","/usr/sbin/nologin",uname(n)])
        if rc!=0:
            raise HErr("system",500)
        try:
            uid,gid=user_ids(n)
            m={"name":n,"type":t,"entry":"main.py" if t=="python" else ("index.php" if t=="php" else ""),"docroot":".","port":port,"auto":True,"created":int(time.time()),"mem":256,"cpu":50}
            dm,fm=modes(m)
            os.mkdir(proj_dir(n),dm)
            os.chown(proj_dir(n),uid,gid)
            os.chmod(proj_dir(n),dm)
            for fn,txt in TEMPLATES[t].items():
                import io as _io
                write_stream(n,m,[fn],_io.BytesIO(txt.encode()),MAX_TEXT)
            save_meta(m)
            apply_limits(m)
            write_firewall()
            sh(["systemctl","daemon-reload"])
        except BaseException:
            sh(["userdel",uname(n)])
            shutil.rmtree(proj_dir(n),ignore_errors=True)
            raise
    A.audit("hosting-create",n)
    return jsonify(ok=True,project=summary(m,True))

@api
def api_get(n):
    need_on()
    return jsonify(summary(load_meta(n),True))

@api
def api_patch(n):
    need_on()
    m=load_meta(n)
    d=d_json()
    if "entry" in d and m["type"]=="python":
        e=str(d["entry"]).strip()
        if not ENTRY_RE.match(e) or ".." in e.split("/"):
            raise HErr("bad_values")
        m["entry"]=e
    if "docroot" in d and m["type"]=="php":
        e=str(d["docroot"]).strip() or "."
        if (e!="." and not ENTRY_RE.match(e)) or ".." in e.split("/"):
            raise HErr("bad_values")
        m["docroot"]=e
    for k,lo,hi in (("mem",64,1024),("cpu",10,100)):
        if k in d:
            try:
                v=int(d[k])
            except (TypeError,ValueError):
                raise HErr("bad_values")
            if not lo<=v<=hi:
                raise HErr("bad_values")
            m[k]=v
    if "auto" in d:
        m["auto"]=bool(d["auto"])
        if m["type"]!="static":
            sh(["systemctl","enable" if m["auto"] else "disable",unit(n)])
    save_meta(m)
    apply_limits(m)
    sh(["systemctl","daemon-reload"])
    A.audit("hosting-edit",n)
    return jsonify(ok=True)

@api
def api_delete(n):
    need_on()
    m=load_meta(n)
    d=d_json()
    if d.get("confirm")!=n:
        raise HErr("bad_values")
    with LOCK:
        if m["type"]!="static":
            sh(["systemctl","disable","--now",unit(n)])
        try:
            os.unlink(meta_path(n))
        except OSError:
            pass
        for p in ("%s/isile-host@%s.service.d"%(SYSD,n),):
            shutil.rmtree(p,ignore_errors=True)
        for p in (env_path(n),):
            try:
                os.unlink(p)
            except OSError:
                pass
        pfd=os.open(PROJ,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            try:
                rmtree_at(pfd,n)
            except FileNotFoundError:
                pass
        finally:
            os.close(pfd)
        mfd=os.open(MEDIA,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            try:
                rmtree_at(mfd,n)
            except FileNotFoundError:
                pass
        finally:
            os.close(mfd)
        sh(["userdel",uname(n)])
        sh(["systemctl","daemon-reload"])
        write_firewall()
    JOBS.pop(n,None)
    A.audit("hosting-delete",n)
    return jsonify(ok=True)

@api
def api_action(n):
    need_on()
    m=load_meta(n)
    if m["type"]=="static":
        raise HErr("bad_values")
    op=d_json().get("op")
    if op not in ("start","stop","restart"):
        raise HErr("bad_values")
    if op!="stop":
        sh(["systemctl","reset-failed",unit(n)])
    rc,out=sh(["systemctl",op,unit(n)],timeout=40)
    if rc!=0:
        raise HErr("start_failed" if op!="stop" else "system",500)
    return jsonify(ok=True,status=status(n))

CTRL=re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
@api
def api_logs(n):
    need_on()
    m=load_meta(n)
    if m["type"]=="static":
        return jsonify(text="")
    try:
        k=max(20,min(500,int(request.args.get("n","200"))))
    except ValueError:
        k=200
    rc,out=sh(["journalctl","-u",unit(n),"-n",str(k),"--no-pager","-o","short-iso"],timeout=15)
    return jsonify(text=CTRL.sub("",out)[-60000:])

@api
def api_files(n):
    need_on()
    m=load_meta(n)
    parts=split_rel(request.args.get("path",""))
    fd=open_dir(n,parts)
    try:
        items=[]
        for name in sorted(os.listdir(fd),key=str.lower)[:1000]:
            try:
                st=os.stat(name,dir_fd=fd,follow_symlinks=False)
            except OSError:
                continue
            kind="dir" if stat.S_ISDIR(st.st_mode) else ("file" if stat.S_ISREG(st.st_mode) else "link")
            items.append({"name":name,"kind":kind,"size":st.st_size if kind=="file" else 0,"mtime":int(st.st_mtime)})
        items.sort(key=lambda x:(x["kind"]!="dir",x["name"].lower()))
        return jsonify(path="/".join(parts),items=items)
    finally:
        os.close(fd)

@api
def api_file_get(n):
    need_on()
    load_meta(n)
    parts=split_rel(request.args.get("path",""))
    if not parts:
        raise HErr("bad_path")
    dfd=open_dir(n,parts[:-1])
    try:
        fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW,dir_fd=dfd)
    finally:
        os.close(dfd)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise HErr("bad_path")
        if st.st_size>MAX_TEXT:
            raise HErr("too_big",413)
        raw=os.read(fd,MAX_TEXT+1)
    finally:
        os.close(fd)
    try:
        return jsonify(path="/".join(parts),content=raw.decode("utf-8"),size=len(raw))
    except UnicodeDecodeError:
        raise HErr("binary_file")

@api
def api_file_put(n):
    need_on()
    m=load_meta(n)
    d=d_json()
    parts=split_rel(d.get("path",""))
    c=d.get("content")
    if not parts or not isinstance(c,str):
        raise HErr("bad_values")
    raw=c.encode("utf-8")
    if len(raw)>MAX_TEXT:
        raise HErr("too_big",413)
    check_quota(n,len(raw))
    write_stream(n,m,parts,io.BytesIO(raw),MAX_TEXT)
    return jsonify(ok=True,size=len(raw))

@api
def api_mkdir(n):
    need_on()
    m=load_meta(n)
    parts=split_rel(d_json().get("path",""))
    if not parts:
        raise HErr("bad_path")
    os.close(open_dir(n,parts,True,m))
    return jsonify(ok=True)

@api
def api_remove(n):
    need_on()
    load_meta(n)
    parts=split_rel(d_json().get("path",""))
    if not parts:
        raise HErr("bad_path")
    dfd=open_dir(n,parts[:-1])
    try:
        rmtree_at(dfd,parts[-1])
    finally:
        os.close(dfd)
    return jsonify(ok=True)

@api
def api_rename(n):
    need_on()
    load_meta(n)
    d=d_json()
    a=split_rel(d.get("path",""))
    b=split_rel(d.get("to",""))
    if not a or not b or a==b or b[:len(a)]==a:
        raise HErr("bad_path")
    da=open_dir(n,a[:-1])
    try:
        db=open_dir(n,b[:-1])
        try:
            os.stat(a[-1],dir_fd=da,follow_symlinks=False)
            try:
                os.stat(b[-1],dir_fd=db,follow_symlinks=False)
                raise HErr("exists",409)
            except FileNotFoundError:
                pass
            os.rename(a[-1],b[-1],src_dir_fd=da,dst_dir_fd=db)
        finally:
            os.close(db)
    finally:
        os.close(da)
    return jsonify(ok=True)

@api
def api_upload(n):
    """One piece of a file (base64 in JSON, so it fits the app link too). offset must equal what the server already holds."""
    need_on()
    m=load_meta(n)
    d=d_json()
    parts=split_rel(d.get("path",""))
    if not parts:
        raise HErr("bad_path")
    try:
        off=int(d.get("offset",0))
        raw=base64.b64decode(str(d.get("data","")),validate=True)
    except (TypeError,ValueError):
        raise HErr("bad_values")
    if len(raw)>MAX_CHUNK or off<0:
        raise HErr("bad_values")
    uid,gid=user_ids(n)
    check_quota(n,len(raw))
    dfd=open_dir(n,parts[:-1],True,m)
    try:
        part=".upl-%s.part"%re.sub(r"[^A-Za-z0-9]","",parts[-1])[:40]
        fd=os.open(part,os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600,dir_fd=dfd)
        try:
            have=os.fstat(fd).st_size
            if off==0 and have:
                os.ftruncate(fd,0)
                have=0
            if have!=off:
                raise HErr("offset",409)
            if off+len(raw)>MAX_PROJECT_BYTES:
                raise HErr("quota_full",413)
            os.lseek(fd,off,os.SEEK_SET)
            os.write(fd,raw)
            os.fchown(fd,uid,gid)
            os.fchmod(fd,modes(m)[1])
        finally:
            os.close(fd)
        size=off+len(raw)
        if d.get("final"):
            try:
                st=os.stat(parts[-1],dir_fd=dfd,follow_symlinks=False)
                if stat.S_ISDIR(st.st_mode):
                    raise HErr("bad_path")
            except FileNotFoundError:
                pass
            os.rename(part,parts[-1],src_dir_fd=dfd,dst_dir_fd=dfd)
        return jsonify(ok=True,size=size)
    finally:
        os.close(dfd)

@api
def api_unzip(n):
    need_on()
    m=load_meta(n)
    parts=split_rel(d_json().get("path",""))
    if not parts or not parts[-1].lower().endswith(".zip"):
        raise HErr("bad_values")
    dfd=open_dir(n,parts[:-1])
    try:
        fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW,dir_fd=dfd)
    finally:
        os.close(dfd)
    count=0
    total=0
    with os.fdopen(fd,"rb") as fh:
        try:
            z=zipfile.ZipFile(fh)
        except zipfile.BadZipFile:
            raise HErr("bad_zip")
        infos=z.infolist()
        if len(infos)>MAX_ZIP_FILES or sum(i.file_size for i in infos)>MAX_ZIP_BYTES:
            raise HErr("zip_too_big",413)
        check_quota(n,sum(i.file_size for i in infos))
        for i in infos:
            name=i.filename.replace("\\","/")
            if name.startswith("/") or ":" in name.split("/")[0]:
                raise HErr("bad_zip")
            rel=[p for p in name.split("/") if p not in ("",".")]
            if not rel:
                continue
            if any(p==".." or "\x00" in p or len(p)>120 for p in rel) or len(rel)>14:
                raise HErr("bad_zip")
            mode=(i.external_attr>>16)&0o170000
            if mode==stat.S_IFLNK:
                continue                      # links are never created
            target=parts[:-1]+rel
            if i.is_dir():
                os.close(open_dir(n,target,True,m))
                continue
            with z.open(i) as src:
                total+=write_stream(n,m,target,src,MAX_ZIP_BYTES)
            count+=1
    return jsonify(ok=True,files=count)

# ---- environment variables
@api
def api_env_set(n):
    need_on()
    load_meta(n)
    d=d_json()
    k=str(d.get("key",""))
    v=d.get("value")
    if not ENV_KEY_RE.match(k) or k.startswith(ENV_DENY) or not isinstance(v,str) or len(v)>4096 or "\n" in v or "\r" in v or "\x00" in v:
        raise HErr("bad_values")
    cur=env_load(n)
    if k not in cur and len(cur)>=MAX_ENV:
        raise HErr("too_many")
    cur[k]=v
    env_save(n,cur)
    A.audit("hosting-env",n+":"+k)
    return jsonify(ok=True)

@api
def api_env_del(n):
    need_on()
    load_meta(n)
    k=str(d_json().get("key",""))
    cur=env_load(n)
    if k in cur:
        cur.pop(k)
        env_save(n,cur)
    return jsonify(ok=True)

# ---- libraries (pip) in the project's own virtual environment, run as the project's user inside a sandbox
def sandbox_cmd(n,cmd,mem="512M",secs=900):
    p=proj_dir(n)
    return ["systemd-run","--quiet","--wait","--collect","--pipe","-p","User="+uname(n),"-p","Group="+uname(n),"-p","WorkingDirectory="+p,"-p","ReadWritePaths="+p,
            "-p","ProtectSystem=strict","-p","PrivateTmp=yes","-p","NoNewPrivileges=yes","-p","MemoryMax="+mem,"-p","TasksMax=128","-p","RuntimeMaxSec=%d"%secs,
            "-p","UMask=0027","-E","HOME="+p+"/.home","-E","PIP_DISABLE_PIP_VERSION_CHECK=1","-E","PIP_NO_INPUT=1","-E","PATH=/usr/local/bin:/usr/bin:/bin","--"]+cmd

def pip_job(n,op,arg):
    j={"op":op,"arg":arg,"state":"busy","log":"","t":int(time.time())}
    with LOCK:
        cur=JOBS.get(n)
        if cur and cur["state"]=="busy":
            raise HErr("busy",409)
        JOBS[n]=j
    def go():
        try:
            p=proj_dir(n)
            os.makedirs(p+"/.home",exist_ok=True)
            uid,gid=user_ids(n)
            os.chown(p+"/.home",uid,gid)
            if not os.path.exists(p+"/.venv/bin/python"):
                rc,out=sh(sandbox_cmd(n,["/usr/bin/python3","-m","venv",p+"/.venv"],secs=300),timeout=330)
                if rc!=0:
                    j.update(state="error",log=CTRL.sub("",out)[-3000:])
                    return
            py=p+"/.venv/bin/python"
            if op=="install":
                cmd=[py,"-m","pip","install","--no-cache-dir",arg]
            elif op=="uninstall":
                cmd=[py,"-m","pip","uninstall","-y",arg]
            else:
                cmd=[py,"-m","pip","install","--no-cache-dir","-r","requirements.txt"]
            rc,out=sh(sandbox_cmd(n,cmd),timeout=960)
            j.update(state="done" if rc==0 else "error",log=CTRL.sub("",out)[-4000:])
        except Exception as e:
            j.update(state="error",log=str(e)[:300])
    threading.Thread(target=go,daemon=True).start()

@api
def api_pip_start(n):
    need_on()
    m=load_meta(n)
    if m["type"]!="python":
        raise HErr("bad_values")
    d=d_json()
    op=d.get("op")
    arg=str(d.get("pkg",""))
    if op in ("install","uninstall"):
        if not PKG_RE.match(arg) or arg.startswith("-"):
            raise HErr("bad_values")
    elif op=="requirements":
        arg=""
        fd=open_dir(n,[])
        try:
            os.close(os.open("requirements.txt",os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd))
        except OSError:
            raise HErr("not_found",404)
        finally:
            os.close(fd)
    else:
        raise HErr("bad_values")
    pip_job(n,op,arg)
    A.audit("hosting-pip",n+":"+op+":"+arg)
    return jsonify(ok=True)

@api
def api_pip_get(n):
    need_on()
    m=load_meta(n)
    libs=[]
    p=proj_dir(n)
    if m["type"]=="python" and os.path.exists(p+"/.venv/bin/python") and request.args.get("list")=="1":
        rc,out=sh(sandbox_cmd(n,[p+"/.venv/bin/python","-m","pip","list","--format=json"],secs=60),timeout=70)
        if rc==0:
            try:
                libs=[{"name":x["name"],"version":x["version"]} for x in json.loads(out)][:300]
            except (ValueError,KeyError,TypeError):
                libs=[]
    return jsonify(job=JOBS.get(n),libs=libs)

# ---- media: pictures / videos kept under a public link
@api
def api_media_list(n):
    need_on()
    load_meta(n)
    items=[]
    try:
        for fn in sorted(os.listdir(media_dir(n))):
            try:
                st=os.lstat("%s/%s/%s"%(MEDIA,n,fn))
            except OSError:
                continue
            if stat.S_ISREG(st.st_mode):
                items.append({"name":fn,"size":st.st_size,"mtime":int(st.st_mtime),"url":"%s/app/%s/_media/%s"%(base_url(),n,fn)})
    except OSError:
        pass
    return jsonify(items=items,used=media_used(n),limit=MAX_MEDIA_BYTES)

@api
def api_media_upload(n):
    need_on()
    load_meta(n)
    d=d_json()
    ext=str(d.get("ext","")).lower().lstrip(".")
    if ext not in MEDIA_EXT:
        raise HErr("bad_values")
    try:
        off=int(d.get("offset",0))
        raw=base64.b64decode(str(d.get("data","")),validate=True)
    except (TypeError,ValueError):
        raise HErr("bad_values")
    if len(raw)>MAX_CHUNK or off<0:
        raise HErr("bad_values")
    key=str(d.get("id",""))
    if off==0:
        key=secrets.token_urlsafe(9).replace("=","")
    if not re.match(r"^[A-Za-z0-9_-]{6,64}$",key):
        raise HErr("bad_values")
    if media_used(n)+len(raw)>MAX_MEDIA_BYTES or off+len(raw)>MAX_MEDIA_BYTES:
        raise HErr("quota_full",413)
    base=media_dir(n,True)
    part="%s/.%s.part"%(base,key)
    fd=os.open(part,os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:
        have=os.fstat(fd).st_size
        if have!=off:
            raise HErr("offset",409)
        os.lseek(fd,off,os.SEEK_SET)
        os.write(fd,raw)
        os.fchmod(fd,0o644)
    finally:
        os.close(fd)
    out={"ok":True,"id":key,"size":off+len(raw)}
    if d.get("final"):
        fn="%s.%s"%(key,ext)
        os.rename(part,"%s/%s"%(base,fn))
        out["name"]=fn
        out["url"]="%s/app/%s/_media/%s"%(base_url(),n,fn)
    return jsonify(out)

@api
def api_media_del(n):
    need_on()
    load_meta(n)
    fn=str(d_json().get("name",""))
    if not re.match(r"^[A-Za-z0-9_-]{6,64}\.[a-z0-9]{2,5}$",fn):
        raise HErr("bad_values")
    try:
        os.unlink("%s/%s/%s"%(MEDIA,n,fn))
    except FileNotFoundError:
        pass
    return jsonify(ok=True)

def setup(g):
    global A
    A=_NS(g)
    app=A.app
    def route(path,fn,methods):
        app.add_url_rule(path,"hosting_"+fn.__name__,A.auth(fn),methods=methods)
    route("/api/hosting",api_state,["GET"])
    route("/api/hosting/enable",api_enable,["POST"])
    route("/api/hosting/disable",api_disable,["POST"])
    route("/api/hosting/php",api_php_install,["POST"])
    route("/api/hosting/projects",api_create,["POST"])
    P="/api/hosting/projects/<n>"
    route(P,api_get,["GET"])
    route(P,api_patch,["PATCH"])
    route(P,api_delete,["DELETE"])
    route(P+"/action",api_action,["POST"])
    route(P+"/logs",api_logs,["GET"])
    route(P+"/files",api_files,["GET"])
    route(P+"/file",api_file_get,["GET"])
    route(P+"/file",api_file_put,["PUT"])
    route(P+"/mkdir",api_mkdir,["POST"])
    route(P+"/remove",api_remove,["POST"])
    route(P+"/rename",api_rename,["POST"])
    route(P+"/upload",api_upload,["POST"])
    route(P+"/unzip",api_unzip,["POST"])
    route(P+"/env",api_env_set,["POST"])
    route(P+"/env/delete",api_env_del,["POST"])
    route(P+"/pip",api_pip_start,["POST"])
    route(P+"/pip",api_pip_get,["GET"])
    route(P+"/media",api_media_list,["GET"])
    route(P+"/media",api_media_upload,["POST"])
    route(P+"/media/delete",api_media_del,["POST"])
    if is_on():
        def again():
            try:
                provision()
            except Exception:
                pass
        threading.Thread(target=again,daemon=True).start()
