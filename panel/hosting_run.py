#!/usr/bin/env python3
"""isile hosting: starts one project. Runs as the project's own unprivileged user (systemd drops privileges before this starts).

Usage: hosting_run.py <project-name>
The project's settings come from the world-readable meta file (no secrets in it); secrets arrive as environment variables
that systemd read from a root-only file. Nothing is run through a shell.
"""
import json,os,re,sys
ROOT="/var/lib/isile-hosting"
NAME_RE=re.compile(r"^[a-z][a-z0-9-]{1,23}[a-z0-9]$")
ENTRY_RE=re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]{0,99}$")
PHP_DENY="exec,passthru,shell_exec,system,proc_open,popen,pcntl_exec,pcntl_fork,dl,putenv,mail,symlink,link,posix_kill,posix_setuid,ini_set_unsafe"
def main():
    if len(sys.argv)!=2 or not NAME_RE.match(sys.argv[1]):
        sys.exit("bad project name")
    name=sys.argv[1]
    with open("%s/meta/%s.json"%(ROOT,name),encoding="utf-8") as f:
        m=json.load(f)
    proj="%s/projects/%s"%(ROOT,name)
    port=int(m["port"])
    if not 18100<=port<=18999:
        sys.exit("bad port")
    env={"PATH":"/usr/local/bin:/usr/bin:/bin","HOME":proj+"/.home","LANG":"C.UTF-8","TMPDIR":"/tmp",
         "HOST":"127.0.0.1","PORT":str(port),"ISILE_PROJECT":name,"ISILE_BASE":"/app/"+name}
    for k,v in os.environ.items():                     # the secrets and variables the owner set (systemd loaded them as root)
        if re.match(r"^[A-Z][A-Z0-9_]{0,39}$",k) and k not in env and not k.startswith(("LD_","PYTHON","ISILE_","NOTIFY","INVOCATION","JOURNAL","SYSTEMD","LISTEN","MEMORY","CREDENTIALS","MANAGERPID","SHLVL")):
            env[k]=v
    os.makedirs(env["HOME"],mode=0o700,exist_ok=True)
    os.umask(0o027)
    os.chdir(proj)
    if m["type"]=="python":
        entry=m.get("entry") or "main.py"
        if not ENTRY_RE.match(entry) or ".." in entry.split("/") or not os.path.isfile(entry):
            sys.exit("entry file not found: %s"%entry)
        py=proj+"/.venv/bin/python"
        if not os.path.exists(py):
            py="/usr/bin/python3"
        env["VIRTUAL_ENV"]=proj+"/.venv"
        env["PATH"]=proj+"/.venv/bin:"+env["PATH"]
        env["PYTHONUNBUFFERED"]="1"
        env["PYTHONDONTWRITEBYTECODE"]="1"
        os.execve(py,[py,"-u",entry],env)
    if m["type"]=="php":
        doc=m.get("docroot") or "."
        if not ENTRY_RE.match(doc) and doc!="." or ".." in doc.split("/") or not os.path.isdir(doc):
            sys.exit("document folder not found")
        env["PHP_CLI_SERVER_WORKERS"]="4"
        argv=["/usr/bin/php","-d","display_errors=0","-d","log_errors=1","-d","error_log=/dev/stderr","-d","expose_php=0",
              "-d","open_basedir=%s:/tmp"%proj,"-d","disable_functions="+PHP_DENY,"-d","allow_url_include=0",
              "-d","upload_tmp_dir=/tmp","-d","session.save_path=/tmp","-d","memory_limit=128M","-d","max_execution_time=30",
              "-S","127.0.0.1:%d"%port,"-t",doc]
        os.execve("/usr/bin/php",argv,env)
    sys.exit("this project type is served without a process")
main()
