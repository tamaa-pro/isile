#!/usr/bin/env python3
"""isile hosting: the small public web server for /app/<project>/ (nginx hands it the requests on 127.0.0.1:18080).

It serves static projects and the media links itself and forwards everything else to the project's own process on
127.0.0.1:<port>. It never executes anything, runs as an unprivileged user, and refuses paths that could expose source
code, databases, secrets or other folders (hidden names, .env, .py, .db, symlinks, ..).
"""
import http.client,json,mimetypes,os,re,socket,sys,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import unquote,urlsplit
ROOT=os.environ.get("ISILE_HOSTING_ROOT","/var/lib/isile-hosting")
PORT=int(os.environ.get("ISILE_WEB_PORT","18080"))
NAME_RE=re.compile(r"^[a-z][a-z0-9-]{1,23}[a-z0-9]$")
HOP={"connection","keep-alive","proxy-authenticate","proxy-authorization","te","trailers","transfer-encoding","upgrade","proxy-connection"}
BLOCK_EXT={".py",".pyc",".pyw",".env",".db",".sqlite",".sqlite3",".db-wal",".db-shm",".ini",".cfg",".toml",".yml",".yaml",".log",".sh",".key",".pem",".bak",".sql",".lock",".md"}
BLOCK_NAMES={"requirements.txt","package.json","composer.json","composer.lock","dockerfile","makefile","venv",".venv","__pycache__","node_modules"}
MEDIA_OK={".jpg":"image/jpeg",".jpeg":"image/jpeg",".png":"image/png",".gif":"image/gif",".webp":"image/webp",".mp4":"video/mp4",".webm":"video/webm",".mov":"video/quicktime",".mp3":"audio/mpeg",".ogg":"audio/ogg",".pdf":"application/pdf"}
MAX_BODY=20*1024*1024
CACHE={}
def meta(name):
    now=time.time()
    c=CACHE.get(name)
    if c and now-c[0]<2:
        return c[1]
    try:
        with open("%s/meta/%s.json"%(ROOT,name),encoding="utf-8") as f:
            m=json.load(f)
    except (OSError,ValueError):
        m=None
    CACHE[name]=(now,m)
    if len(CACHE)>500:
        CACHE.clear()
    return m
def cfg():
    try:
        with open(ROOT+"/web.json",encoding="utf-8") as f:
            return json.load(f)
    except (OSError,ValueError):
        return {}
def bad_part(p):
    low=p.lower()
    return p.startswith(".") or low in BLOCK_NAMES or os.path.splitext(low)[1] in BLOCK_EXT or "\\" in p or "\x00" in p
def safe_file(base,rel,static_ok):
    """Opens base/rel for reading without ever following a symlink; returns (fd, size) or None."""
    parts=[x for x in rel.split("/") if x]
    if any(x in (".","..") for x in parts):
        return None
    if static_ok and any(bad_part(x) for x in parts):
        return None
    try:
        dfd=os.open(base,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    except OSError:
        return None
    try:
        for i,x in enumerate(parts):
            last=i==len(parts)-1
            fl=os.O_RDONLY|os.O_NOFOLLOW|(0 if last else os.O_DIRECTORY)
            nfd=os.open(x,fl,dir_fd=dfd)
            os.close(dfd)
            dfd=nfd
        st=os.fstat(dfd)
        import stat
        if stat.S_ISDIR(st.st_mode):
            nfd=os.open("index.html",os.O_RDONLY|os.O_NOFOLLOW,dir_fd=dfd)
            os.close(dfd)
            dfd=nfd
            st=os.fstat(dfd)
        if not stat.S_ISREG(st.st_mode):
            os.close(dfd)
            return None
        return dfd,st.st_size,st.st_mtime
    except OSError:
        try:
            os.close(dfd)
        except OSError:
            pass
        return None
class H(BaseHTTPRequestHandler):
    server_version="isile"
    sys_version=""
    protocol_version="HTTP/1.1"
    def log_message(self,*a):
        pass
    def page(self,code,text):
        b=("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%d</title><body style='font:16px system-ui;background:#0b0d14;color:#cbd2e6;display:grid;place-items:center;height:100vh;margin:0'><div>%s</div>"%(code,text)).encode()
        self.send_response(code)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(b)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.send_header("Connection","close" if self.command!="HEAD" and code>=400 else "keep-alive")
        self.end_headers()
        if self.command!="HEAD":
            self.wfile.write(b)
        if code>=400:
            self.close_connection=True
    def route(self):
        u=urlsplit(self.path)
        path=u.path
        m=re.match(r"^/app/([a-z0-9-]+)(/.*)?$",path)
        if not m or not NAME_RE.match(m.group(1)):
            return self.page(404,"Not found")
        name,rest=m.group(1),unquote(m.group(2) or "/")
        if "\x00" in rest:
            return self.page(400,"Bad request")
        pm=meta(name)
        if not pm:
            return self.page(404,"Not found")
        if not m.group(2):
            self.send_response(301)
            self.send_header("Location","/app/%s/%s"%(name,("?"+u.query) if u.query else ""))
            self.send_header("Content-Length","0")
            self.end_headers()
            return
        if rest.startswith("/_media/") and self.command in ("GET","HEAD"):
            return self.media(name,rest[len("/_media/"):])
        t=pm.get("type")
        if t=="static":
            if self.command not in ("GET","HEAD"):
                return self.page(405,"Method not allowed")
            return self.static(name,rest)
        parts=[x for x in rest.split("/") if x]
        if t=="php" and any(bad_part(x) and not x.lower().endswith(".php") for x in parts):
            return self.page(404,"Not found")
        if any(x.startswith(".") for x in parts):
            return self.page(404,"Not found")
        return self.proxy(name,pm,u)
    def static(self,name,rest):
        r=safe_file("%s/projects/%s"%(ROOT,name),rest,True)
        if not r:
            return self.page(404,"Not found")
        fd,size,mt=r
        ctype=mimetypes.guess_type(rest if not rest.endswith("/") else "index.html")[0] or "application/octet-stream"
        if rest.endswith("/") or not os.path.splitext(rest)[1]:
            ctype=ctype if os.path.splitext(rest)[1] else "text/html"
        self.send_response(200)
        self.send_header("Content-Type",ctype+("; charset=utf-8" if ctype.startswith("text/") or ctype in ("application/javascript","application/json") else ""))
        self.send_header("Content-Length",str(size))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","public, max-age=60")
        self.end_headers()
        self.copy(fd,size)
    def copy(self,fd,size):
        try:
            if self.command=="HEAD":
                return
            left=size
            while left>0:
                b=os.read(fd,min(65536,left))
                if not b:
                    break
                self.wfile.write(b)
                left-=len(b)
        finally:
            os.close(fd)
    def media(self,name,fn):
        if not re.match(r"^[A-Za-z0-9_-]{6,64}\.[a-z0-9]{2,5}$",fn):
            return self.page(404,"Not found")
        ct=MEDIA_OK.get(os.path.splitext(fn)[1].lower())
        if not ct:
            return self.page(404,"Not found")
        r=safe_file("%s/media/%s"%(ROOT,name),fn,False)
        if not r:
            return self.page(404,"Not found")
        fd,size,mt=r
        rng=self.headers.get("Range","")
        start,end=0,size-1
        mm=re.match(r"^bytes=(\d*)-(\d*)$",rng)
        code=200
        if mm and (mm.group(1) or mm.group(2)):
            if mm.group(1):
                start=int(mm.group(1))
                end=int(mm.group(2)) if mm.group(2) else size-1
            else:
                start=max(0,size-int(mm.group(2)))
            end=min(end,size-1)
            if start>end or start>=size:
                os.close(fd)
                self.send_response(416)
                self.send_header("Content-Range","bytes */%d"%size)
                self.send_header("Content-Length","0")
                self.end_headers()
                return
            code=206
        self.send_response(code)
        self.send_header("Content-Type",ct)
        self.send_header("Content-Length",str(end-start+1))
        self.send_header("Accept-Ranges","bytes")
        if code==206:
            self.send_header("Content-Range","bytes %d-%d/%d"%(start,end,size))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","sandbox; default-src 'none'; img-src 'self'; media-src 'self'")
        self.send_header("Cache-Control","public, max-age=3600")
        self.end_headers()
        try:
            if self.command!="HEAD":
                os.lseek(fd,start,os.SEEK_SET)
                left=end-start+1
                while left>0:
                    b=os.read(fd,min(65536,left))
                    if not b:
                        break
                    self.wfile.write(b)
                    left-=len(b)
        finally:
            os.close(fd)
    def proxy(self,name,pm,u):
        port=int(pm.get("port",0))
        if not 18100<=port<=18999:
            return self.page(502,"This project has no running process")
        try:
            n=int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self.page(400,"Bad request")
        if n<0 or n>MAX_BODY:
            return self.page(413,"Request too large")
        body=self.rfile.read(n) if n else None
        hd={}
        for k,v in self.headers.items():
            if k.lower() in HOP or k.lower() in ("host","content-length","x-forwarded-for","x-forwarded-proto","x-forwarded-prefix","x-real-ip","x-forwarded-host"):
                continue
            hd[k]=v
        c=cfg()
        hd["Host"]=self.headers.get("Host","")
        hd["X-Forwarded-For"]=self.headers.get("X-Real-IP") or self.client_address[0]
        hd["X-Real-IP"]=hd["X-Forwarded-For"]
        hd["X-Forwarded-Proto"]="https" if c.get("tls") else "http"
        hd["X-Forwarded-Host"]=self.headers.get("Host","")
        hd["X-Forwarded-Prefix"]="/app/"+name
        if body is not None:
            hd["Content-Length"]=str(len(body))
        target=u.path[len("/app/"+name):] or "/"
        if u.query:
            target+="?"+u.query
        try:
            cn=http.client.HTTPConnection("127.0.0.1",port,timeout=30)
            cn.request(self.command,target,body=body,headers=hd)
            r=cn.getresponse()
        except (OSError,http.client.HTTPException):
            return self.page(502,"The project is not running")
        try:
            self.send_response(r.status)
            clen=None
            for k,v in r.getheaders():
                kl=k.lower()
                if kl in HOP or kl in ("server","date","content-length"):
                    continue
                self.send_header(k,v)
            self.send_header("X-Content-Type-Options","nosniff")
            data=r.read(MAX_BODY*5+1)
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            if self.command!="HEAD":
                self.wfile.write(data)
        except (OSError,http.client.HTTPException):
            self.close_connection=True
        finally:
            cn.close()
    do_GET=do_POST=do_PUT=do_PATCH=do_DELETE=do_OPTIONS=do_HEAD=route
def main():
    srv=ThreadingHTTPServer(("127.0.0.1",PORT),H)
    srv.daemon_threads=True
    srv.request_queue_size=64
    srv.serve_forever()
if __name__=="__main__":
    main()
