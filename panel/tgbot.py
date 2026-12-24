"""isile 1.10.8: Telegram management bot.

A long-polling bot (no webhook, no extra dependency: only urllib) that gives the panel admins a monitoring and management
interface inside Telegram. Rules:
  * Only the @usernames listed in the panel are served; everybody else (and every group chat) is ignored silently.
    The first time a listed username talks to the bot its numeric Telegram id is pinned, so a later owner of a released
    username cannot take its place. Removing the username from the panel releases the pin.
  * Two roles: the owner (every permission) and sub-admins whose permissions the owner picks one by one in the panel.
    A sub-admin never sees, and cannot trigger by a crafted button, anything outside the permissions granted to him;
    the permissions are read from the database at every update, so a change in the panel applies at once.
  * A sub-admin can also be limited: the longest validity and the biggest quota he can enter, how many accounts he may create
    (per 7 days, per 30 days or in total, deleted ones still count) and whether he only manages the accounts he created himself.
  * An optional password (hash only) can be required even from listed admins; a login lasts the chosen time.
  * The bot never reads the Telegram token back to the web UI and never does the sensitive things (reset, uninstall,
    security settings): those need the panel.
It reuses the panel's own request handlers (accounts, settings, components, api links, system) so every rule and every
side effect is exactly the one of the web panel. This file owns the bot, the /api/tgbot endpoints and nothing else;
app.py only calls setup(globals()) and start().
"""
import re,os,json,time,html,secrets,threading,traceback
from urllib.request import urlopen,Request
from urllib.error import HTTPError,URLError
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from werkzeug.security import generate_password_hash,check_password_hash
from flask import jsonify,request
import apisub

A=None  # the namespace of app.py (set by setup)
class _NS:
    def __init__(s,g):
        s.__dict__["_g"]=g
    def __getattr__(s,k):
        try:
            return s._g[k]
        except KeyError:
            raise AttributeError(k)
API="https://api.telegram.org"
TOKEN_RE=re.compile(r"^[0-9]{6,12}:[A-Za-z0-9_-]{30,60}$")
USER_RE=re.compile(r"^[A-Za-z][A-Za-z0-9_]{4,31}$")
PW_RE=re.compile(r"^[\x21-\x7e]{4,64}$")
TTLS=(3600,43200,86400,604800)
TTL_DEF=43200
MAX_ADMINS=20
PAGE=8
TL=threading.local()   # the admin of the update being handled (the polling thread handles one update at a time)
# (group, icon, [(permission, on by default for a new sub-admin)]). The sensitive ones (protocols, API, panel settings, system,
# logs) are off by default. A permission with a dependency is dropped when its parent is missing (see DEPS).
PERMS=[("stats","📊",[("stats.view",1)]),
 ("acc","👥",[("acc.view",1),("acc.create",1),("acc.toggle",1),("acc.renew",1),("acc.quota",1),("acc.reset",1),("acc.monthly",1),("acc.regen",1),("acc.info",1),("acc.note",1),("acc.delete",1)]),
 ("node","🌍",[("node.view",0)]),
 ("proto","🧩",[("proto.view",0),("proto.toggle",0)]),
 ("api","🔌",[("api.view",0),("api.switch",0),("api.create",0),("api.edit",0),("api.security",0),("api.delete",0)]),
 ("set","⚙️",[("set.view",0),("set.cap",0),("set.conn",0),("set.public",0),("set.banner",0)]),
 ("sys","🛠",[("sys.view",0),("sys.restart",0),("sys.update",0)]),
 ("logs","📜",[("logs.view",0)])]
ALL=[k for g in PERMS for k,_ in g[2]]
DEF=[k for g in PERMS for k,d in g[2] if d]
DEPS={k:g[2][0][0] for g in PERMS if g[0]!="stats" and g[0]!="logs" for k,_ in g[2][1:]}
DEPS.pop("acc.create",None)
PL={"stats.view":"عرض إحصائيات الخادم","acc.view":"عرض الحسابات ومراقبتها (القوائم والبحث والمتصلون)","acc.create":"إنشاء حسابات","acc.toggle":"تفعيل الحسابات وتعطيلها","acc.renew":"تجديد الحسابات وتمديدها","acc.quota":"تعديل الحصة وحد المتصلين","acc.reset":"تصفير الاستهلاك","acc.monthly":"التصفير الشهري التلقائي","acc.regen":"توليد كلمة مرور أو UUID جديد","acc.info":"عرض بيانات الاتصال","acc.note":"تعديل الملاحظات","acc.delete":"حذف الحسابات",
 "node.view":"عرض الخوادم واختيار الخادم عند إنشاء الحساب","proto.view":"عرض البروتوكولات والتركيبات","proto.toggle":"تفعيل التركيبات وتعطيلها",
 "api.view":"عرض روابط API والاشتراك","api.switch":"تشغيل API والاشتراك وإيقافهما","api.create":"إضافة روابط API","api.edit":"تعديل الرابط (الاسم والحالة والبنية)","api.security":"تشفير الرابط وكلمة مروره وتجديده","api.delete":"حذف روابط API",
 "set.view":"عرض إعدادات اللوحة","set.cap":"السقف الشهري وأساسه","set.conn":"طريقة عدّ المتصلين","set.public":"الصفحة العامة للحساب","set.banner":"رسالة ترحيب SSH",
 "sys.view":"عرض قسم النظام والإصدارات","sys.restart":"إعادة تشغيل اللوحة","sys.update":"تحديث اللوحة","logs.view":"عرض السجلات"}
PG={"stats":"📊 الإحصائيات","acc":"👥 الحسابات","node":"🌍 الخوادم","proto":"🧩 البروتوكولات","api":"🔌 API والاشتراك","set":"⚙️ إعدادات اللوحة","sys":"🛠 النظام","logs":"📜 السجلات"}
LGN={"install":"التثبيت والتحديث","audit":"سجل التدقيق (إجراءات المشرفين)","panel":"اللوحة","xray":"Xray","ssh":"SSH","bridge":"جسر SSH WebSocket","mux":"منسّق SSH SSL","stunnel":"stunnel","nginx":"nginx (الخدمة)","nginx_err":"nginx (الأخطاء)","nginx_acc":"nginx (الوصول)","udpcustom":"UDP Custom","vaydns":"VayDNS","slowdns":"SlowDNS"}
PERIOD={"week":7*86400,"month":30*86400}
PER_T={"week":"أسبوعياً (آخر 7 أيام)","month":"شهرياً (آخر 30 يوماً)","total":"في المجموع"}
LIM0={"max_days":0,"max_gb":0.0,"cap_n":0,"cap_per":"month","own":False}
ST={"running":False,"error":"","ok":0}
AUTH=None
AUTH_L=threading.Lock()
PWF={}      # uid -> [wrong passwords, first]
CONV={}     # uid -> pending text prompt
WIZ={}      # uid -> account being created
SRCH={}     # uid -> last search text
NL=threading.Lock()
PN={"ssh":"SSH","vless":"VLESS","vmess":"VMess","trojan":"Trojan"}
TN={"ws":"WebSocket","ssl":"SSL","direct":"Direct","udp":"UDP Custom","grpc":"gRPC","xhttp":"XHTTP","dns":"VayDNS","slowdns":"SlowDNS"}
STT={"active":"نشط","disabled":"معطّل","expired":"منتهي","limit":"تجاوز الحد"}
STE={"active":"🟢","disabled":"⏸","expired":"⌛","limit":"⛔"}
ERR={"bad_proto":"بروتوكول غير صالح","bad_name":"الاسم: أحرف إنجليزية صغيرة وأرقام و _ بطول 3-20 ويبدأ بحرف","name_taken":"الاسم مستخدم","name_reserved":"الاسم محجوز في النظام","bad_values":"قيم غير صالحة","past_date":"يجب أن يكون تاريخ الانتهاء في المستقبل","bad_uuid":"UUID غير صالح","bad_secret":"كلمة المرور: 6-64 حرفاً من A-Za-z0-9@#%_.+=-","not_found":"غير موجود","system":"خطأ في النظام","combo_disabled":"هذه التركيبة معطّلة أو غير مثبتة","busy":"توجد عملية جارية، انتظر انتهاءها","bad_channel":"نسخة غير صالحة","too_many":"تجاوزت الحد المسموح","api_bad_enc_key":"مفتاح التشفير: 8-128 رمزاً من الحروف الإنجليزية والأرقام والرموز بلا مسافات","api_bad_password":"كلمة المرور: 4-64 رمزاً بلا مسافات","unavailable":"تعذّر الوصول إلى المصدر"}
CLB={"sshws":"SSH WebSocket","sshssl":"SSH SSL","sshdirect":"SSH Direct","sshudp":"SSH UDP Custom","vless":"VLESS","vmess":"VMess","trojan":"Trojan","sshdns":"SSH VayDNS","vlessdns":"VLESS VayDNS","vmessdns":"VMess VayDNS","trojandns":"Trojan VayDNS","sshslowdns":"SSH SlowDNS"}
MLB={"tls":"TLS","plain":"بدون TLS","udp":"UDP"}
WHY={"not_installed":"المكوّن غير مثبّت. ثبّته من اللوحة ← البروتوكولات","no_tls":"تحتاج نطاقاً مع TLS","no_domain":"تحتاج نطاق نفق DNS","disabled":""}
CMODES={"sessions":"الجلسات","ips":"عناوين IP","active":"النشطون الآن","hwid":"معرّف الجهاز (HWID)"}
SVN={"xray":"Xray","nginx":"Nginx","vpnbridge":"جسر WS","vpnmux":"Mux","vpnstunnel":"Stunnel","ssh":"SSH","panel":"اللوحة","udp-custom":"UDP Custom","vaydns":"VayDNS","slowdns":"SlowDNS"}
PTN={"ssh":"SSH","http":"HTTP","https":"HTTPS","panel":"اللوحة","udp":"UDP","dns":"DNS"}
IL={"ssh_tls":"SSH عبر TLS","ssh_plain":"SSH عادي","ssl_tls":"SSH SSL","direct_addr":"عنوان SSH المباشر","udp_addr":"عنوان UDP Custom","udp_port":"منفذ UDP","dns_ssh":"SSH VayDNS","sdns_ssh":"SSH SlowDNS","app_link":"رابط التطبيق","app_link_tls":"رابط التطبيق (TLS)","app_link_plain":"رابط التطبيق (بدون TLS)","user":"المستخدم","pass":"كلمة المرور","uuid":"UUID","payload":"Payload","sni":"SNI","link_tls":"رابط (TLS)","link_plain":"رابط (بدون TLS)","dns_link_tls":"رابط VayDNS (TLS)","dns_link_plain":"رابط VayDNS","grpc_service":"اسم خدمة gRPC","xhttp_path":"مسار XHTTP","page":"صفحة الحساب"}
PROMPTS={"search":"🔎 أرسل جزءاً من اسم الحساب أو ملاحظته للبحث:","w_name":"✍️ أرسل اسم الحساب (أحرف إنجليزية صغيرة وأرقام و _ بطول 3-20، يبدأ بحرف):","w_days":"✍️ أرسل عدد الأيام (0 = بلا انتهاء):","w_quota":"✍️ أرسل الحصة بالـ GB (0 = بلا حد، ويقبل كسوراً مثل 2.5):","w_limit":"✍️ أرسل حد المتصلين (0 = بلا حد):","x_rn":"✍️ أرسل عدد الأيام المراد إضافتها:","x_q":"✍️ أرسل الحصة الجديدة بالـ GB (0 = بلا حد):","x_cl":"✍️ أرسل حد المتصلين الجديد (0 = بلا حد):","x_nt":"✍️ أرسل الملاحظة الجديدة (حتى 100 حرف، وأرسل - لمسحها):","g_cap":"✍️ أرسل السقف الشهري بالـ GB (0 = بلا سقف):","k_name":"✍️ أرسل الاسم الجديد للرابط:","k_ek":"✍️ أرسل مفتاح التشفير (8-128 رمزاً من الحروف الإنجليزية والأرقام والرموز بلا مسافات):","k_pw":"✍️ أرسل كلمة المرور (4-64 رمزاً بلا مسافات):"}

# ---------------- helpers ----------------
class TgErr(Exception):
    def __init__(s,desc,code=0,retry=0):
        Exception.__init__(s,desc)
        s.desc=desc
        s.code=code
        s.retry=retry
def esc(s):
    return html.escape(str(s),quote=False)
def tg(tok,method,params=None,timeout=15):
    req=Request("%s/bot%s/%s"%(API,tok,method),data=json.dumps(params or {}).encode(),headers={"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=timeout) as r:
            body=r.read()
    except HTTPError as e:
        body=e.read()
    except (URLError,OSError,ValueError) as e:
        raise TgErr("network: %s"%str(getattr(e,"reason",e)).replace(tok,"***"),-1)
    try:
        j=json.loads(body)
    except ValueError:
        raise TgErr("bad response",-2)
    if not j.get("ok"):
        raise TgErr(str(j.get("description","")),int(j.get("error_code",0)),int((j.get("parameters") or {}).get("retry_after",0)))
    return j["result"]
def kb(*rows):
    out=[]
    for r in rows:
        if r:
            out.append([{"text":b[0],"callback_data":b[1]} for b in r])
    return {"inline_keyboard":out}
def plain(t):
    return html.unescape(re.sub(r"<[^>]+>","",t))
def send(tok,chat,text,mk=None):
    p={"chat_id":chat,"text":text[:4000],"parse_mode":"HTML","disable_web_page_preview":True}
    if mk:
        p["reply_markup"]=mk
    try:
        return tg(tok,"sendMessage",p)["message_id"]
    except TgErr as e:
        if "parse entities" not in e.desc:
            raise
        p["text"]=plain(text)[:4000]
        p.pop("parse_mode")
        return tg(tok,"sendMessage",p)["message_id"]
def edit(tok,chat,mid,text,mk=None):
    p={"chat_id":chat,"message_id":mid,"text":text[:4000],"parse_mode":"HTML","disable_web_page_preview":True,"reply_markup":mk or {"inline_keyboard":[]}}
    try:
        tg(tok,"editMessageText",p)
    except TgErr as e:
        if "not modified" in e.desc:
            return mid
        if "parse entities" in e.desc:
            p["text"]=plain(text)[:4000]
            p.pop("parse_mode")
            tg(tok,"editMessageText",p)
            return mid
        if e.code==400:
            return send(tok,chat,text,mk)
        raise
    return mid
def delmsg(tok,chat,mid):
    try:
        tg(tok,"deleteMessage",{"chat_id":chat,"message_id":mid})
    except TgErr:
        pass
def ans(tok,cid,text="",alert=False):
    try:
        tg(tok,"answerCallbackQuery",{"callback_query_id":cid,"text":text[:190],"show_alert":bool(alert)})
    except TgErr:
        pass
def show(ctx,text,mk=None):
    if ctx.get("mid"):
        ctx["mid"]=edit(ctx["tok"],ctx["chat"],ctx["mid"],text,mk)
    else:
        ctx["mid"]=send(ctx["tok"],ctx["chat"],text,mk)
def icall(fn,body=None,*args,method="POST"):
    """Run a panel request handler (without its login check) inside a fake request. Returns (status, json)."""
    f=getattr(fn,"__wrapped__",fn)
    with A.app.test_request_context("/",method=method,json=body):
        r=A.app.make_response(f(*args))
        return r.status_code,(r.get_json(silent=True) or {})
def etext(j):
    c=j.get("error","error")
    d=j.get("detail")
    return "❌ "+ERR.get(c,str(c))+((" ("+str(d)+")") if d and c in ("system","combo_disabled") else "")
def fb(n):
    n=float(n or 0)
    for u in ("B","KB","MB","GB","TB"):
        if n<1024 or u=="TB":
            return "%d B"%n if u=="B" else "%.2f %s"%(n,u)
        n/=1024
def bar(p,w=10):
    p=max(0.0,min(100.0,float(p or 0)))
    k=int(round(p/100*w))
    return "▰"*k+"▱"*(w-k)
def spark(v):
    m=max(v) if v else 0
    return "".join("▁▂▃▄▅▆▇█"[min(7,int(x/m*7.999))] if m and x else "▁" for x in v)
def fdur(s):
    s=int(s)
    d,h,m=s//86400,s%86400//3600,s%3600//60
    return ("%d يوم "%d if d else "")+"%d س %d د"%(h,m)
def tz():
    try:
        return ZoneInfo(A.panel_tz())
    except Exception:
        return timezone.utc
def fdate(ts):
    return datetime.fromtimestamp(ts,tz()).strftime("%Y-%m-%d")
def fclock():
    return datetime.now(tz()).strftime("%H:%M:%S")
def left(ts):
    d=int((ts-time.time())//86400)
    if ts<=time.time():
        return "منتهٍ منذ %d يوم"%(-d) if d<0 else "انتهى اليوم"
    return "بعد %d يوم"%d if d>0 else "ينتهي اليوم"
def fnum(v):
    return ("%g"%v)
# ---------------- settings and sessions ----------------
def admins():
    return [x for x in A.get("tg_admins","").lower().split(",") if x]
def pw_on():
    return A.get("tg_pw_on","0")=="1" and bool(A.get("tg_pw_hash",""))
def pw_ttl():
    try:
        v=int(A.get("tg_pw_ttl",str(TTL_DEF)))
    except ValueError:
        v=TTL_DEF
    return v if v in TTLS else TTL_DEF
def auth_map():
    global AUTH
    with AUTH_L:
        if AUTH is None:
            try:
                AUTH={str(k):int(v) for k,v in json.loads(A.get("tg_auth","{}")).items()}
            except Exception:
                AUTH={}
        return AUTH
def auth_save():
    with AUTH_L:
        now=time.time()
        for k in [k for k,v in AUTH.items() if v<=now]:
            AUTH.pop(k,None)
        A.put("tg_auth",json.dumps(AUTH))
def authed(uid):
    return (not pw_on()) or auth_map().get(str(uid),0)>time.time()
def revoke(uid=None):
    m=auth_map()
    if uid is None:
        m.clear()
    else:
        m.pop(str(uid),None)
    auth_save()
def pins():
    try:
        return {str(k):int(v) for k,v in json.loads(A.get("tg_pins","{}")).items()}
    except Exception:
        return {}
def norm(perms):
    """Known permissions only, in catalogue order, and none whose parent permission is missing."""
    s={p for p in perms if p in ALL}
    for k,par in DEPS.items():
        if k in s and par not in s:
            s.discard(k)
    return [k for k in ALL if k in s]
def acl_all():
    try:
        d=json.loads(A.get("tg_acl","{}"))
        return d if isinstance(d,dict) else {}
    except ValueError:
        return {}
def acl_of(un):
    """(role, permissions) of a listed admin. An admin from before roles existed has no entry and stays an owner."""
    e=acl_all().get(un)
    if not isinstance(e,dict) or e.get("r") not in ("owner","sub"):
        return "owner",list(ALL)
    if e["r"]=="owner":
        return "owner",list(ALL)
    return "sub",norm(e.get("p") or [])
def norm_lim(x):
    """Limits of a sub-admin, always valid (0 = no limit)."""
    x=x if isinstance(x,dict) else {}
    def num(k,mx,conv):
        try:
            v=conv(x.get(k) or 0)
        except (TypeError,ValueError):
            v=0
        return min(max(v,0),mx)
    return {"max_days":num("max_days",3650,int),"max_gb":round(num("max_gb",100000,float),2),"cap_n":num("cap_n",100000,int),
            "cap_per":x.get("cap_per") if x.get("cap_per") in ("week","month","total") else "month","own":bool(x.get("own"))}
def lim_of(un):
    e=acl_all().get(un)
    if not isinstance(e,dict) or e.get("r")!="sub":
        return dict(LIM0)
    return norm_lim(e.get("lim"))
def lim():
    c=getattr(TL,"ctx",None)
    return c["lim"] if c and c["role"]!="owner" else {}
def created_n(un,per):
    c=A.db()
    try:
        if per=="total":
            return c.execute("SELECT COUNT(*) n FROM tg_created WHERE who=?",(un,)).fetchone()["n"]
        return c.execute("SELECT COUNT(*) n FROM tg_created WHERE who=? AND ts>?",(un,int(time.time())-PERIOD[per])).fetchone()["n"]
    finally:
        c.close()
def used_all(un):
    return {k:created_n(un,k) for k in ("week","month","total")}
def fwait(sec):
    sec=max(60,int(sec))
    d,h,m=sec//86400,sec%86400//3600,sec%3600//60
    return ("%d يوم "%d if d else "")+("%d س "%h if h else "")+("%d د"%m if not d else "")
def cap_check(ctx):
    """'' when the admin may create another account, else the reason (deleted accounts still count)."""
    l=ctx["lim"] if ctx["role"]!="owner" else {}
    n=l.get("cap_n",0)
    if not n:
        return ""
    per=l.get("cap_per","month")
    if created_n(ctx["un"],per)<n:
        return ""
    msg="⛔ بلغت حدّ إنشاء الحسابات: %d حساباً %s."%(n,PER_T[per])
    if per!="total":
        c=A.db()
        try:
            r=c.execute("SELECT MIN(ts) t FROM tg_created WHERE who=? AND ts>?",(ctx["un"],int(time.time())-PERIOD[per])).fetchone()
        finally:
            c.close()
        if r and r["t"]:
            msg+=" يتاح لك الإنشاء مجدداً بعد %s."%fwait(r["t"]+PERIOD[per]-time.time())
    return msg
def chk_days(d):
    mx=lim().get("max_days",0)
    if mx and (d<=0 or d>mx):
        return "مدة الحساب لا تتجاوز %d يوماً، ولا يُسمح بحساب بلا انتهاء."%mx
    return ""
def chk_gb(g):
    mx=lim().get("max_gb",0)
    if mx and (g<=0 or g>mx):
        return "الحصة لا تتجاوز %s GB، ولا يُسمح بحساب بلا حد."%fnum(mx)
    return ""
def lim_lines(ctx):
    l=ctx["lim"] if ctx["role"]!="owner" else {}
    L=[]
    if l.get("max_days"):
        L.append("⏳ أعلى مدة للحساب: %d يوماً"%l["max_days"])
    if l.get("max_gb"):
        L.append("📦 أعلى حصة للحساب: %s GB"%fnum(l["max_gb"]))
    if l.get("cap_n"):
        L.append("🧮 حد الإنشاء: %d حساباً %s · استخدمت %d"%(l["cap_n"],PER_T[l["cap_per"]],created_n(ctx["un"],l["cap_per"])))
    if l.get("own"):
        L.append("👤 تدير الحسابات التي أنشأتها أنت فقط")
    return L
def can(p):
    c=getattr(TL,"ctx",None)
    return bool(c) and (c["role"]=="owner" or p in c["perms"])
def can_any(*ps):
    return any(can(p) for p in ps)
def who(tok,frm,chat):
    """The admin behind an update, or None (the update is then ignored without any reply)."""
    if not frm or frm.get("is_bot") or not chat or chat.get("type")!="private":
        return None
    un=str(frm.get("username") or "").lower()
    if not un or un not in admins():
        return None
    uid=int(frm["id"])
    p=pins()
    if un in p and p[un]!=uid:
        A.audit("tg-denied","@%s id mismatch"%un)
        return None
    if un not in p:
        p[un]=uid
        A.put("tg_pins",json.dumps(p))
    role,perms=acl_of(un)
    return {"lim":lim_of(un) if role=="sub" else dict(LIM0),"tok":tok,"chat":int(chat["id"]),"uid":uid,"un":un,"name":str(frm.get("first_name") or un),"role":role,"perms":set(perms),"mid":None,"toast":"","alert":False}
def aud(ctx,ev,detail=""):
    A.audit("tg-"+ev,"@%s(%s) %s"%(ctx["un"],ctx["role"],detail))
def role_t(ctx):
    return "👑 مالك اللوحة" if ctx["role"]=="owner" else "🧑‍💼 مشرف فرعي"
def deny(ctx,p):
    ctx["toast"]="⛔ لا تملك صلاحية: "+PL.get(p,p)
    ctx["alert"]=True
    A.audit("tg-denied","@%s %s"%(ctx["un"],p))
# ---------------- accounts ----------------
def acc_rows():
    now=int(time.time())
    c=A.db()
    out=[]
    try:
        for r in c.execute("SELECT * FROM accounts ORDER BY created DESC"):
            st=A.calc(r,now)
            cn=A.CONN.get(r["name"],{})
            live=A.is_live(r["name"],r["proto"],st,cn.get("sess",0))
            o={k:r[k] for k in ("name","proto","transport","tls","expires","quota","up","down","note","created","conn_limit","manual","monthly","node","creator")}
            o.update(status=st,live=live,conn=cn.get("n",0))
            out.append(o)
    finally:
        c.close()
    me=getattr(TL,"ctx",None)
    if me and me["role"]!="owner" and me["lim"].get("own"):   # "my accounts only": nothing else is visible or reachable
        out=[r for r in out if r["creator"]==me["un"]]
    return out
def acc_exists(name):
    c=A.db()
    try:
        return bool(c.execute("SELECT 1 FROM accounts WHERE name=?",(name,)).fetchone())
    finally:
        c.close()
def get_acc(name):
    if not A.NAME_RE.fullmatch(str(name or "")):
        return None
    for r in acc_rows():
        if r["name"]==name:
            return r
    return None
def kind_of(r):
    s=PN.get(r["proto"],r["proto"])+" · "+TN.get(r["transport"],r["transport"])
    if r["transport"] in ("ws","grpc","xhttp","dns") and not (r["proto"]=="ssh" and r["transport"]=="dns"):
        s+=" · "+{"tls":"TLS","plain":"بدون TLS","both":"TLS + عادي"}.get(r["tls"],"")
    return s
def acc_label(r,flt=""):
    used=r["up"]+r["down"]
    if flt=="on":
        u,d=A.speed_of(r["name"])
        extra="↓ %s ↑ %s"%(fb(d)+"/s",fb(u)+"/s")
    else:
        extra=fb(used)+((" / "+fb(r["quota"])) if r["quota"] else "")
    ico="🟢" if r["live"] else STE.get(r["status"],"⚪") if r["status"]!="active" else "⚪"
    return "%s %s · %s · %s"%(ico,r["name"],PN.get(r["proto"],""),extra)
def home():
    c=TL.ctx
    t="🛡 <b>لوحة isile</b> <code>v%s</code>\n%s · 🌐 <code>%s</code>"%(esc(A.VERSION),role_t(c),esc(A.host() or "—"))
    if can("acc.view"):
        rows=acc_rows()
        t+="\n\n👥 الحسابات: <b>%d</b> · 🟢 المتصلون الآن: <b>%d</b>"%(len(rows),sum(1 for r in rows if r["live"]))
    sec=[]
    if can("stats.view"):
        sec.append(("📊 إحصائيات الخادم","s"))
    if can_any("acc.view","acc.create"):
        sec.append(("👥 الحسابات","a"))
    if can("node.view") and A.nodes.all_nodes():
        sec.append(("🌍 الخوادم","nd"))
    if can("api.view"):
        sec.append(("🔌 API والاشتراك","k"))
    if can("proto.view"):
        sec.append(("🧩 البروتوكولات","c"))
    if can("set.view"):
        sec.append(("⚙️ إعدادات اللوحة","g"))
    if can("sys.view"):
        sec.append(("🛠 النظام","y"))
    if can("logs.view"):
        sec.append(("📜 السجلات","lg"))
    t+="\n\n"+("اختر قسماً من الأزرار:" if sec else "⚠️ لا توجد أقسام متاحة لحسابك حالياً. راجع مالك اللوحة.")
    return t,kb([("🛡 صلاحياتي","me")],*[sec[i:i+2] for i in range(0,len(sec),2)],[("🔒 قفل البوت","o")] if pw_on() else None)
def perm_count(ctx):
    return len(ALL) if ctx["role"]=="owner" else len([k for k in ALL if k in ctx["perms"]])
def welcome(ctx):
    n=perm_count(ctx)
    t=["👋 أهلاً بك <b>%s</b>"%esc(ctx["name"]),"أنا بوت إدارة لوحة <b>isile</b> <code>v%s</code>"%esc(A.VERSION),"","🔐 <b>حالتك:</b> "+role_t(ctx)]
    if ctx["role"]=="owner":
        t.append("✅ كل الصلاحيات مفعّلة (%d من %d)"%(n,len(ALL)))
    else:
        t+=["✅ الصلاحيات المفعّلة لك: <b>%d</b> من %d"%(n,len(ALL)),"ℹ️ يحدد مالك اللوحة صلاحياتك، وأي تغيير يسري فوراً."]
        if lim_lines(ctx):
            t.append("🔒 لديك قيود إضافية (مدة وحصة وسقف إنشاء)، تجدها في «صلاحياتي».")
    t+=["","اضغط «صلاحياتي» لتفاصيل ما يحق لك، أو افتح لوحة الإدارة."]
    return "\n".join(t),kb([("🛡 صلاحياتي","me")],[("📋 فتح لوحة الإدارة","h")],[("🔒 قفل البوت","o")] if pw_on() else None)
def me_screen(ctx):
    n=perm_count(ctx)
    L=["🛡 <b>صلاحياتي</b>","","🔐 الحالة: <b>%s</b>"%role_t(ctx),"✅ المفعّل: <b>%d</b> من %d"%(n,len(ALL))]
    if ctx["role"]=="owner":
        L.append("\n👑 المالك يملك كل الأقسام والإجراءات.")
    else:
        ll=lim_lines(ctx)
        L.append("\n<b>🔒 القيود</b>")
        L+=ll if ll else ["بلا قيود إضافية."]
        for g,ico,items in PERMS:
            L.append("\n<b>%s</b>"%PG[g])
            for k,_ in items:
                L.append(("✅ " if k in ctx["perms"] else "⛔ ")+PL[k])
    return "\n".join(L),kb([("📋 فتح لوحة الإدارة","h")],[("👋 الرئيسية","w")])
def lock_screen(note=""):
    return "🔐 <b>البوت محمي بكلمة مرور</b>\n"+(note+"\n" if note else "")+"أرسل كلمة المرور للمتابعة.",None
def stats_screen():
    if "l" not in A.CPU:
        A.cpu_pct()
        A.cpu_cores()
        time.sleep(0.6)
    s,j=icall(A.stats,None,method="GET")
    back=kb([("🔄 تحديث","s"),("🏠 الرئيسية","h")])
    if s!=200:
        return "❌ تعذّر قراءة الإحصائيات",back
    rows=acc_rows()
    cnt={k:sum(1 for r in rows if r["status"]==k) for k in STT}
    on=sum(1 for r in rows if r["live"])
    mp=100*j["mem_used"]/j["mem_total"] if j["mem_total"] else 0
    dp=100*j["disk_used"]/j["disk_total"] if j["disk_total"] else 0
    L=["📊 <b>إحصائيات الخادم</b>  <code>%s</code>"%fclock(),"",
       "🖥 المعالج: <b>%s%%</b> (%d نواة)\n%s"%(j["cpu"],j["cores"],bar(j["cpu"])),
       "🧠 الذاكرة: <b>%s</b> / %s (%d%%)\n%s"%(fb(j["mem_used"]),fb(j["mem_total"]),mp,bar(mp)),
       "💽 القرص: <b>%s</b> / %s (%d%%)\n%s"%(fb(j["disk_used"]),fb(j["disk_total"]),dp,bar(dp)),
       "⚖️ الحِمل: %s"%" · ".join("%.2f"%x for x in j["load"]),
       "⏱ مدة التشغيل: %s"%fdur(j["uptime"]),
       "🌐 الشبكة منذ الإقلاع: ↓ %s  ↑ %s"%(fb(j["net_rx"]),fb(j["net_tx"]))]
    cap=j.get("cap_gb") or 0
    if cap:
        cp=100*j["month_used"]/(cap*A.GB)
        L.append("📅 استهلاك الشهر: <b>%s</b> / %s GB (%d%%)\n%s"%(fb(j["month_used"]),fnum(cap),cp,bar(cp)))
    else:
        L.append("📅 استهلاك الشهر: <b>%s</b>"%fb(j["month_used"]))
    d=j.get("days") or {}
    if d.get("rx"):
        t=d["today"]
        vals=[d["rx"][i]+d["tx"][i] for i in range(max(0,t-7),t)]
        L.append("📈 آخر %d أيام: %s  (اليوم %s)"%(len(vals),spark(vals),fb(vals[-1] if vals else 0)))
    L+=["","👥 الحسابات: <b>%d</b> — 🟢 نشط %d · ⏸ معطّل %d · ⌛ منتهي %d · ⛔ تجاوز %d"%(len(rows),cnt["active"],cnt["disabled"],cnt["expired"],cnt["limit"]),
        "🔗 المتصلون الآن: <b>%d</b> حساب"%on]
    sv=[("✅" if v=="ok" else "⚠️" if v=="warn" else "⏸")+" "+SVN.get(k,k) for k,v in j["services"].items() if v!="bad"]
    L+=["","🧩 الخدمات: "+" · ".join(sv)]
    pt=[("✅" if p["listening"] else "❌")+" %s %d"%(PTN.get(p["k"],p["k"]),p["port"]) for p in j["ports"] if p["enabled"]]
    if pt:
        L.append("🔓 المنافذ: "+" · ".join(pt))
    return "\n".join(L),back
def acc_menu():
    if not can("acc.view"):
        return "👥 <b>الحسابات</b>\n\nيمكنك إنشاء حسابات فقط؛ عرض الحسابات وإدارتها غير متاح لك.",kb([("➕ إنشاء حساب","n:start")],[("🏠 الرئيسية","h")])
    rows=acc_rows()
    on=sum(1 for r in rows if r["live"])
    cnt={k:sum(1 for r in rows if r["status"]==k) for k in STT}
    t="👥 <b>الحسابات</b>\n\nالإجمالي: <b>%d</b> · 🟢 المتصلون الآن: <b>%d</b>\n🟢 نشط %d · ⏸ معطّل %d · ⌛ منتهي %d · ⛔ تجاوز %d"%(len(rows),on,cnt["active"],cnt["disabled"],cnt["expired"],cnt["limit"])
    return t,kb([("➕ إنشاء حساب","n:start"),("🔎 بحث","l:s:0")] if can("acc.create") else [("🔎 بحث","l:s:0")],[("📋 الكل","l:all:0"),("🟢 المتصلون","l:on:0")],
                [("SSH","l:ssh:0"),("VLESS","l:vless:0"),("VMess","l:vmess:0"),("Trojan","l:trojan:0")],
                [("📈 الأعلى استهلاكاً","l:top:0"),("⚠️ تحتاج انتباه","l:warn:0")],[("🚫 غير النشطة","l:bad:0")],
                *srv_filter_rows(),[("🏠 الرئيسية","h")])
def srv_filter_rows():
    ns=A.nodes.all_nodes()
    if not ns or not can("node.view"):
        return []
    b=[(A.nodes.label(""),"l:@:0")]+[(A.nodes.label(n["id"]),"l:@%s:0"%n["id"]) for n in ns][:7]
    return [b[i:i+2] for i in range(0,len(b),2)]
def acc_list(ctx,flt,page):
    rows=acc_rows()
    now=time.time()
    q=SRCH.get(ctx["uid"],"").lower() if flt=="q" else ""
    def keep(r):
        used=r["up"]+r["down"]
        if flt.startswith("@"):
            return r["node"]==flt[1:]
        if flt in PN:
            return r["proto"]==flt
        if flt=="on":
            return r["live"]
        if flt=="bad":
            return r["status"]!="active"
        if flt=="warn":
            return r["status"]=="active" and ((r["expires"] and r["expires"]-now<3*86400) or (r["quota"] and used>=0.9*r["quota"]))
        if flt=="q":
            return q in r["name"] or q in (r["note"] or "").lower()
        return True
    sel=[r for r in rows if keep(r)]
    if flt=="top":
        sel.sort(key=lambda r:-(r["up"]+r["down"]))
        sel=sel[:40]
    titles={"all":"كل الحسابات","on":"المتصلون الآن","bad":"الحسابات غير النشطة","warn":"تحتاج انتباه (تنتهي خلال 3 أيام أو استهلكت 90%)","top":"الأعلى استهلاكاً","q":"نتائج البحث: "+esc(q)}
    title=titles.get(flt) or (("🌍 "+esc(A.nodes.label(flt[1:]))) if flt.startswith("@") else PN.get(flt,flt))
    pages=max(1,(len(sel)+PAGE-1)//PAGE)
    page=min(max(page,0),pages-1)
    chunk=sel[page*PAGE:(page+1)*PAGE]
    nav=[]
    if page>0:
        nav.append(("◀️","l:%s:%d"%(flt,page-1)))
    nav.append(("%d/%d"%(page+1,pages),"l:%s:%d"%(flt,page)))
    if page<pages-1:
        nav.append(("▶️","l:%s:%d"%(flt,page+1)))
    t="👥 <b>%s</b> — %d حساب"%(title,len(sel))+("" if sel else "\n\nلا توجد حسابات مطابقة.")
    return t,kb(*[[(acc_label(r,flt),"d:"+r["name"])] for r in chunk],nav if len(sel)>PAGE else None,[("◀️ الحسابات","a"),("🏠 الرئيسية","h")])
def acc_detail(name):
    r=get_acc(name)
    if not r:
        return "❌ الحساب غير موجود",kb([("◀️ الحسابات","a")])
    used=r["up"]+r["down"]
    L=["👤 <b>%s</b>  %s %s"%(esc(r["name"]),STE.get(r["status"],""),STT.get(r["status"],"")),"",
       "🔌 النوع: %s"%esc(kind_of(r))]
    if r["live"]:
        u,d=A.speed_of(name)
        L.append("📶 الاتصال: 🟢 متصل"+(" (%d جلسة)"%r["conn"] if r["proto"]=="ssh" and r["conn"] else "")+((" · ↓ %s/s ↑ %s/s"%(fb(d),fb(u))) if u+d else ""))
    else:
        L.append("📶 الاتصال: ⚪ غير متصل")
    if r["quota"]:
        p=100*used/r["quota"]
        L.append("📦 الاستهلاك: <b>%s</b> / %s (%d%%)\n%s"%(fb(used),fb(r["quota"]),p,bar(p)))
    else:
        L.append("📦 الاستهلاك: <b>%s</b> (بلا حد)"%fb(used))
    L.append("   ↓ %s · ↑ %s"%(fb(r["down"]),fb(r["up"])))
    L.append("⏳ الانتهاء: "+(("%s (%s)"%(fdate(r["expires"]),left(r["expires"]))) if r["expires"] else "بلا انتهاء"))
    if r["proto"]=="ssh":
        L.append("👥 حد المتصلين: "+(str(r["conn_limit"]) if r["conn_limit"] else "بلا حد"))
    L.append("🔁 التصفير الشهري: "+("مفعّل" if r["monthly"] else "معطّل"))
    if r["node"] or A.nodes.all_nodes():
        L.append("🌍 الخادم: "+esc(A.nodes.label(r["node"])))
    if r["creator"] and TL.ctx["role"]=="owner":
        L.append("👤 أنشأه: @"+esc(r["creator"]))
    L.append("🗓 أُنشئ: "+fdate(r["created"]))
    if r["note"]:
        L.append("📝 "+esc(r["note"]))
    rows=[]
    def add(perm,*bs):
        if can(perm):
            rows.append(list(bs))
    add("acc.toggle",("▶️ تفعيل" if r["manual"] else "⏸ تعطيل","x:%s:tg"%name))
    if can("acc.toggle") and can("acc.reset"):
        rows[-1].append(("♻️ تصفير الاستهلاك","x:%s:rs"%name))
    elif can("acc.reset"):
        rows.append([("♻️ تصفير الاستهلاك","x:%s:rs"%name)])
    tw=[b for p,b in ((  "acc.renew",("📅 تجديد","x:%s:rn"%name)),("acc.quota",("📦 تعديل الحصة","x:%s:q"%name))) if can(p)]
    if tw:
        rows.append(tw)
    tw=[b for p,b in (("acc.quota",("👥 حد المتصلين","x:%s:cl"%name) if r["proto"]=="ssh" else None),("acc.note",("📝 ملاحظة","x:%s:nt"%name))) if b and can(p)]
    if tw:
        rows.append(tw)
    tw=[b for p,b in (("acc.monthly",("🔁 الشهري: "+("إيقاف" if r["monthly"] else "تفعيل"),"x:%s:mr"%name)),("acc.regen",("🔑 كلمة مرور جديدة" if r["proto"] in ("ssh","trojan") else "🔑 UUID جديد","x:%s:rg"%name))) if can(p)]
    if tw:
        rows.append(tw)
    tw=[b for p,b in (("acc.info",("🔗 بيانات الاتصال","x:%s:nf"%name)),("acc.delete",("🗑 حذف","x:%s:dl"%name))) if can(p)]
    if tw:
        rows.append(tw)
    mk=kb(*rows,[("🔄 تحديث","d:"+name),("◀️ القائمة","a")])
    return "\n".join(L),mk
def confirm(text,yes,no,label="✅ نعم، تابع"):
    return text,kb([(label,yes),("❌ إلغاء",no)])
def ask_text(ctx,k,a,back,err=""):
    CONV[ctx["uid"]]={"k":k,"a":a,"back":back,"mid":ctx.get("mid"),"ts":time.time()}
    return (("⚠️ "+err+"\n\n") if err else "")+PROMPTS[k],kb([("❌ إلغاء",back)])
def acc_action(ctx,name,act,arg):
    r=get_acc(name)
    if not r:
        ctx["toast"]="الحساب غير موجود"
        ctx["alert"]=True
        return acc_menu()
    back="d:"+name
    def edit_acc(body,ok):
        s,j=icall(A.edit,body,name,method="PATCH")
        if s>=400:
            ctx["toast"]=etext(j)[2:]
            ctx["alert"]=True
        else:
            ctx["toast"]=ok
            aud(ctx,"account-edit","%s %s"%(name,",".join(sorted(body))))
        return acc_detail(name)
    if act=="tg":
        return edit_acc({"manual":0 if r["manual"] else 1},"تم التفعيل" if r["manual"] else "تم التعطيل")
    if act=="rs":
        if not arg:
            return confirm("♻️ تصفير استهلاك <b>%s</b> (%s)؟"%(esc(name),fb(r["up"]+r["down"])),"x:%s:rs:y"%name,back)
        return edit_acc({"reset":1},"تم تصفير الاستهلاك")
    if act=="rn":
        if not arg:
            cur=("الانتهاء الحالي: %s"%fdate(r["expires"])) if r["expires"] else "الحساب بلا انتهاء حالياً"
            mx=lim().get("max_days",0)
            vals=[d for d in (7,30,90,365) if not mx or d<=mx]
            if mx and mx not in vals:
                vals.append(mx)
            b=[("+%d يوماً"%d,"x:%s:rn:%d"%(name,d)) for d in vals]
            rows=[b[i:i+2] for i in range(0,len(b),2)]
            rows.append(([("♾ بلا انتهاء","x:%s:rn:0"%name)] if not mx else [])+[("✍️ عدد مخصص","x:%s:rn:c"%name)])
            return "📅 <b>تجديد %s</b>\n%s\nيُضاف إلى تاريخ الانتهاء الحالي (أو من اليوم إن كان منتهياً):"%(esc(name),cur)+(("\n🔒 أعلى مدة تضيفها: %d يوماً"%mx) if mx else ""),kb(*rows,[("◀️ رجوع",back)])
        if arg[0]=="c":
            return ask_text(ctx,"x_rn",name,back)
        return renew(ctx,name,r,int(arg[0]),edit_acc)
    if act=="mr":
        return edit_acc({"monthly":0 if r["monthly"] else 1},"أُوقف التصفير الشهري" if r["monthly"] else "سيُصفَّر الاستهلاك مع بداية كل شهر")
    if act=="q":
        return ask_text(ctx,"x_q",name,back)
    if act=="cl":
        return ask_text(ctx,"x_cl",name,back)
    if act=="nt":
        return ask_text(ctx,"x_nt",name,back)
    if act=="rg":
        if not arg:
            return confirm("🔑 توليد %s جديد لـ <b>%s</b>؟\nيتوقف القديم فوراً وعلى المستخدم أخذ البيانات الجديدة."%("UUID" if r["proto"] in ("vless","vmess") else "كلمة مرور",esc(name)),"x:%s:rg:y"%name,back)
        s,j=icall(A.edit,{"regen":1},name,method="PATCH")
        if s>=400:
            ctx["toast"]=etext(j)[2:]
            ctx["alert"]=True
            return acc_detail(name)
        aud(ctx,"account-regen",name)
        ctx["toast"]="تم التوليد"
        info_send(ctx,name)
        return acc_detail(name)
    if act=="dl":
        if not arg:
            return confirm("🗑 حذف <b>%s</b> نهائياً؟\nلا يمكن التراجع."%esc(name),"x:%s:dl:y"%name,back,"🗑 نعم، احذف")
        s,j=icall(A.delete,None,name,method="DELETE")
        if s>=400:
            ctx["toast"]=etext(j)[2:]
            ctx["alert"]=True
            return acc_detail(name)
        aud(ctx,"account-delete",name)
        ctx["toast"]="تم الحذف"
        return acc_menu()
    if act=="nf":
        info_send(ctx,name)
        ctx["toast"]="أُرسلت بيانات الاتصال"
        return None
    return acc_detail(name)
def renew(ctx,name,r,days,edit_acc):
    e=chk_days(days)
    if e:
        ctx["toast"]=e
        ctx["alert"]=True
        return acc_detail(name)
    if days==0:
        return edit_acc({"expires":0},"أصبح بلا انتهاء")
    now=int(time.time())
    base=r["expires"] if r["expires"] and r["expires"]>now else now
    new=base+days*86400
    if new>now+3650*86400:
        ctx["toast"]="التاريخ يتجاوز 10 سنوات"
        ctx["alert"]=True
        return acc_detail(name)
    return edit_acc({"expires":new},"ينتهي الآن في "+fdate(new))
def info_send(ctx,name):
    s,j=icall(A.info,None,name,method="GET")
    if s!=200:
        return
    parts=[]
    cur="🔗 <b>بيانات اتصال %s</b>\n⚠️ سرّية: لا تشاركها إلا مع صاحب الحساب."%esc(name)
    for it in j.get("items",[]):
        v=str(it.get("value",""))
        if not v:
            continue
        blk="\n\n<b>%s</b>\n<code>%s</code>"%(esc(IL.get(it.get("k"),it.get("k"))),esc(v[:900]))
        if len(cur)+len(blk)>3600:
            parts.append(cur)
            cur=""
        cur+=blk
    parts.append(cur)
    for i,p in enumerate(parts):
        send(ctx["tok"],ctx["chat"],p,kb([("🗑 حذف هذه الرسالة","e")]))
    aud(ctx,"account-info",name)
# ---------------- create account wizard ----------------
def tls_for(proto,tr,nid=""):
    t_on=A.nodes.tls_on(nid) if nid else A.tls_on()
    denied=(lambda ks:A.nodes.keys_denied(nid,ks)) if nid else A.keys_denied
    if proto=="ssh":
        if tr in ("udp","direct","dns","slowdns"):
            c=["plain"]
        elif tr=="ssl":
            c=["tls"] if t_on else []
        else:
            c=["both","tls","plain"] if t_on else ["plain"]
    else:
        c=["tls","plain"] if t_on else ["plain"]
    for m in c:
        if not denied(A.acct_keys(proto,tr,m)):
            return m
    return None
def wiz_node_screen():
    ns=[n for n in A.nodes.all_nodes() if n["enabled"] and A.nodes.usable(n["id"])]
    rows=[[(A.nodes.label(""),"n:v:-")]]+[[(A.nodes.label(n["id"])+("" if A.nodes.online(n) else " (غير متصل)"),"n:v:"+n["id"])] for n in ns]
    return "➕ <b>إنشاء حساب</b>\n\n🌍 اختر الخادم الذي يُنشأ عليه الحساب:",kb(*rows,[("❌ إلغاء","a")])
def wiz_summary(w):
    return ("➕ <b>إنشاء حساب</b>\n\n"+(("🌍 الخادم: %s\n"%esc(A.nodes.label(w["node"]))) if w.get("node") or A.nodes.all_nodes() else "")+"🔌 النوع: %s\n👤 الاسم: <code>%s</code>\n⏳ المدة: %s\n📦 الحصة: %s%s"%(
        esc(PN[w["proto"]]+" · "+TN.get(w["transport"],"")),esc(w["name"]),("%d يوم"%w["days"]) if w["days"] else "بلا انتهاء",
        ("%s GB"%fnum(w["quota"])) if w["quota"] else "بلا حد",
        ("\n👥 حد المتصلين: %s"%(w["limit"] or "بلا حد")) if w["proto"]=="ssh" else "")+"\n🔁 التصفير الشهري: "+("مفعّل" if w.get("monthly") else "معطّل"))
def wiz_name_screen():
    return "➕ <b>إنشاء حساب</b>\n\nاختر اسم الحساب:",kb([("🎲 اسم عشوائي","n:rn"),("✍️ كتابة اسم","n:nm")],[("❌ إلغاء","a")])
def wiz_days_screen():
    mx=lim().get("max_days",0)
    vals=[d for d in (7,30,90,365) if not mx or d<=mx]
    if mx and mx not in vals:
        vals.append(mx)
    b=[("%d يوماً"%d,"n:d:%d"%d) for d in vals]
    rows=[b[i:i+3] for i in range(0,len(b),3)]
    if not mx:
        rows.append([("♾ بلا انتهاء","n:d:0")])
    return "⏳ <b>مدة الحساب</b>"+(("\n🔒 أعلى مدة مسموحة لك: %d يوماً"%mx) if mx else ""),kb(*rows,[("✍️ عدد أيام مخصص","n:dc")],[("❌ إلغاء","a")])
def wiz_quota_screen():
    mx=lim().get("max_gb",0)
    vals=[g for g in (5,10,50,100) if not mx or g<=mx]
    if mx and mx not in vals:
        vals.append(mx)
    b=[("%s GB"%fnum(g),"n:q:%s"%fnum(g)) for g in vals]
    rows=[b[i:i+3] for i in range(0,len(b),3)]
    if not mx:
        rows.insert(0,[("♾ بلا حد","n:q:0")])
    return "📦 <b>حصة الترافيك</b>"+(("\n🔒 أعلى حصة مسموحة لك: %s GB"%fnum(mx)) if mx else ""),kb(*rows,[("✍️ حصة مخصصة","n:qc")],[("❌ إلغاء","a")])
def wiz_monthly_screen():
    return "🔁 <b>تصفير الاستهلاك شهرياً؟</b>\nعند بداية كل شهر جديد يعود استهلاك الحساب إلى الصفر تلقائياً.",kb([("✅ نعم","n:m:1"),("🚫 لا","n:m:0")],[("❌ إلغاء","a")])
def wiz_limit_screen():
    return "👥 <b>حد المتصلين معاً</b>",kb([("♾ بلا حد","n:c:0"),("1","n:c:1"),("2","n:c:2"),("3","n:c:3")],[("✍️ رقم مخصص","n:cc")],[("❌ إلغاء","a")])
def wiz_confirm_screen(w):
    return wiz_summary(w),kb([("✅ إنشاء الحساب","n:ok")],[("❌ إلغاء","a")])
def wiz_next(w):
    """The screen of the first missing step."""
    if "node" not in w:
        if can("node.view") and any(n["enabled"] and A.nodes.usable(n["id"]) for n in A.nodes.all_nodes()):
            return wiz_node_screen()
        w["node"]=""
    if "proto" not in w:
        return "➕ <b>إنشاء حساب</b>\n\nاختر نوع الحساب:",kb([("SSH","n:p:ssh"),("VLESS","n:p:vless")],[("VMess","n:p:vmess"),("Trojan","n:p:trojan")],[("❌ إلغاء","a")])
    if "transport" not in w:
        trs=("ws","ssl","direct","udp","dns","slowdns") if w["proto"]=="ssh" else ("ws","grpc","xhttp","dns")
        ok=[t for t in trs if tls_for(w["proto"],t,w.get("node",""))]
        if not ok:
            return "⚠️ لا توجد تركيبة مفعّلة لهذا النوع. فعّلها من قسم 🧩 البروتوكولات.",kb([("◀️ رجوع","n:start")],[("❌ إلغاء","a")])
        rows=[ok[i:i+2] for i in range(0,len(ok),2)]
        return "➕ <b>إنشاء حساب %s</b>\n\nاختر طريقة الاتصال:"%PN[w["proto"]],kb(*[[(TN[t],"n:t:"+t) for t in r] for r in rows],[("❌ إلغاء","a")])
    if "name" not in w:
        return wiz_name_screen()
    if "days" not in w:
        return wiz_days_screen()
    if "quota" not in w:
        return wiz_quota_screen()
    if "monthly" not in w:
        if can("acc.monthly"):
            return wiz_monthly_screen()
        w["monthly"]=0
    if w["proto"]=="ssh" and "limit" not in w:
        return wiz_limit_screen()
    return wiz_confirm_screen(w)
def wiz(ctx,p):
    uid=ctx["uid"]
    st=p[0] if p else "start"
    if st=="start":
        e=cap_check(ctx)
        if e:
            ctx["toast"]=e
            ctx["alert"]=True
            return acc_menu()
        WIZ[uid]={}
    w=WIZ.get(uid)
    if w is None:
        return acc_menu()
    try:
        if st=="v":
            nid="" if p[1]=="-" else p[1]
            if nid and not (A.nodes.usable(nid) and A.nodes.row_of(nid)["enabled"]):
                ctx["toast"]="هذا الخادم غير متاح"
                ctx["alert"]=True
            else:
                w.clear()
                w["node"]=nid
        elif st=="p":
            nid=w.get("node","")
            w.clear()
            w["node"]=nid
            w["proto"]=p[1] if p[1] in PN else "ssh"
        elif st=="t":
            m=tls_for(w["proto"],p[1],w.get("node",""))
            if not m:
                ctx["toast"]="هذه التركيبة غير متاحة"
                ctx["alert"]=True
            else:
                w["transport"]=p[1]
                w["tls"]=m
        elif st=="rn":
            for _ in range(20):
                n="u"+"".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(7))
                if not acc_exists(n):
                    w["name"]=n
                    break
        elif st=="nm":
            return ask_text(ctx,"w_name",None,"n:x")
        elif st=="d":
            e=chk_days(int(p[1]))
            if e:
                ctx["toast"]=e
                ctx["alert"]=True
            else:
                w["days"]=int(p[1])
        elif st=="dc":
            return ask_text(ctx,"w_days",None,"n:x")
        elif st=="q":
            e=chk_gb(float(p[1]))
            if e:
                ctx["toast"]=e
                ctx["alert"]=True
            else:
                w["quota"]=float(p[1])
        elif st=="qc":
            return ask_text(ctx,"w_quota",None,"n:x")
        elif st=="m":
            w["monthly"]=1 if p[1]=="1" else 0
        elif st=="c":
            w["limit"]=int(p[1])
        elif st=="cc":
            return ask_text(ctx,"w_limit",None,"n:x")
        elif st=="ok":
            return wiz_create(ctx,w)
    except (ValueError,IndexError):
        pass
    return wiz_next(w)
def wiz_create(ctx,w):
    uid=ctx["uid"]
    if not all(k in w for k in ("proto","transport","name","days","quota")):
        return wiz_next(w)
    e=cap_check(ctx) or chk_days(w["days"]) or chk_gb(w["quota"])
    if e:
        WIZ.pop(uid,None)
        ctx["toast"]=e
        ctx["alert"]=True
        return acc_menu()
    body={"proto":w["proto"],"name":w["name"],"days":w["days"],"quota_gb":w["quota"],"conn_limit":w.get("limit",0),"transport":w["transport"],"tls":w["tls"],"monthly":w.get("monthly",0),"node":w.get("node",""),"note":"","_creator":ctx["un"]}
    s,j=icall(A.create,body)
    if s>=400:
        ctx["toast"]=etext(j)[2:]
        ctx["alert"]=True
        if j.get("error") in ("name_taken","bad_name","name_reserved"):
            w.pop("name",None)
        return wiz_next(w)
    WIZ.pop(uid,None)
    c=A.db()
    try:
        c.execute("INSERT INTO tg_created(who,name,ts) VALUES(?,?,?)",(ctx["un"],w["name"],int(time.time())))
        c.commit()
    finally:
        c.close()
    aud(ctx,"account-create","%s %s"%(w["name"],w["proto"]))
    ctx["toast"]="✅ تم إنشاء الحساب"
    if can("acc.view"):
        return acc_detail(w["name"])
    return "✅ <b>تم إنشاء الحساب</b> <code>%s</code>"%esc(w["name"]),kb([("➕ إنشاء حساب آخر","n:start")],[("🏠 الرئيسية","h")])
def wiz_text(ctx,k,text):
    w=WIZ.setdefault(ctx["uid"],{})
    if k=="w_name":
        n=text.strip().lower()
        if not A.NAME_RE.fullmatch(n):
            return ask_text(ctx,k,None,"n:x","الاسم غير صالح")
        if n in A.RESERVED or acc_exists(n):
            return ask_text(ctx,k,None,"n:x","الاسم مستخدم")
        w["name"]=n
    else:
        try:
            v=float(text.replace(",","."))
        except ValueError:
            return ask_text(ctx,k,None,"n:x","أرسل رقماً")
        if k=="w_days":
            if not 0<=v<=3650:
                return ask_text(ctx,k,None,"n:x","من 0 إلى 3650")
            if chk_days(int(v)):
                return ask_text(ctx,k,None,"n:x",chk_days(int(v)))
            w["days"]=int(v)
        elif k=="w_quota":
            if not 0<=v<=100000:
                return ask_text(ctx,k,None,"n:x","من 0 إلى 100000")
            if chk_gb(v):
                return ask_text(ctx,k,None,"n:x",chk_gb(v))
            w["quota"]=v
        else:
            if not 0<=v<=A.CONN_MAX:
                return ask_text(ctx,k,None,"n:x","من 0 إلى %d"%A.CONN_MAX)
            w["limit"]=int(v)
    return wiz_next(w)
# ---------------- protocols / combinations ----------------
def combo_screen():
    ci=A.combo_info()
    L=["🧩 <b>البروتوكولات والتركيبات</b>","","🟢 مفعّلة وجاهزة · 🔴 أوقفتها · ⚪ غير متاحة (غير مثبتة أو تحتاج نطاقاً)","اضغط تركيبة لتفعيلها أو تعطيلها. التعطيل يمنع إنشاء حسابات جديدة بها."]
    btn=[]
    for i,c in enumerate(ci):
        ico="🟢" if c["enabled"] and c["avail"] else "🔴" if not c["enabled"] else "⚪"
        btn.append((ico+" "+CLB.get(c["p"],c["p"])+" · "+MLB.get(c["m"],c["m"]),"c:t:%d"%i))
    if not can("proto.toggle"):
        L=L[:3]+["للعرض فقط؛ تفعيل التركيبات وتعطيلها غير متاح لك.","","\n".join(b[0] for b in btn)]
        return "\n".join(L),kb([("🏠 الرئيسية","h")])
    rows=[btn[i:i+2] for i in range(0,len(btn),2)]
    return "\n".join(L),kb(*rows,[("🏠 الرئيسية","h")])
def combo_route(ctx,p):
    if not p:
        return combo_screen()
    ci=A.combo_info()
    try:
        c=ci[int(p[1])]
    except (ValueError,IndexError):
        return combo_screen()
    name=CLB.get(c["p"],c["p"])+" · "+MLB.get(c["m"],c["m"])
    if p[0]=="t":
        if c["why"]=="not_installed":
            ctx["toast"]=WHY["not_installed"]
            ctx["alert"]=True
            return combo_screen()
        if c["enabled"]:
            return confirm("🔴 تعطيل <b>%s</b>؟\nلن يمكن إنشاء حسابات جديدة بها، وتُوقف خدمتها إن لم تبق تركيبة أخرى تستخدمها."%esc(name),"c:y:%s"%p[1],"c")
        p=["y",p[1]]
    if p[0]=="y":
        s,j=icall(A.combo_set,{"key":c["k"],"enabled":not c["enabled"]})
        if s>=400:
            ctx["toast"]=etext(j)[2:]
            ctx["alert"]=True
        else:
            aud(ctx,"combo","%s %s"%(c["k"],"off" if c["enabled"] else "on"))
            ctx["toast"]=("عُطّلت: " if c["enabled"] else "فُعّلت: ")+name
            n=[x for x in A.combo_info() if x["k"]==c["k"]]
            if n and n[0]["enabled"] and n[0]["why"] in WHY and WHY[n[0]["why"]]:
                ctx["toast"]+=" — "+WHY[n[0]["why"]]
    return combo_screen()
# ---------------- API links ----------------
def api_snap():
    return icall(apisub.admin_get,None,method="GET")[1]
def api_screen():
    s=api_snap()
    L=["🔌 <b>API ورابط الاشتراك</b>","","API: %s · الاشتراك: %s"%("🟢 مفعّل" if s.get("api_on") else "🔴 معطّل","🟢 مفعّل" if s.get("sub_on") else "🔴 معطّل")]
    rows=[[("🔴 تعطيل API" if s.get("api_on") else "🟢 تفعيل API","k:a:%d"%(0 if s.get("api_on") else 1)),("🔴 تعطيل الاشتراك" if s.get("sub_on") else "🟢 تفعيل الاشتراك","k:u:%d"%(0 if s.get("sub_on") else 1))]] if can("api.switch") else []
    if s.get("api_on"):
        L.append("روابط API: <b>%d</b>"%len(s["keys"]))
        for k in s["keys"]:
            rows.append([("%s %s · %d طلب"%("🔗" if k["enabled"] else "⏸",k["name"],k["hits"]),"k:K:"+k["id"])])
        if can("api.create"):
            rows.append([("➕ إضافة رابط API","k:new")])
    L.append("\nℹ️ إعداد الكونفيجات التي تصل كل رابط يتم من اللوحة.")
    return "\n".join(L),kb(*rows,[("🏠 الرئيسية","h")])
def key_screen(kid):
    s=api_snap()
    k=next((x for x in s.get("keys",[]) if x["id"]==kid),None)
    if not k:
        return api_screen()
    last=fdate(k["last"]) if k["last"] else "لم يُستخدم"
    L=["🔗 <b>%s</b> %s"%(esc(k["name"]),"🟢" if k["enabled"] else "⏸ متوقف"),"","<code>%s</code>"%esc(k["url"]),"",
       "📈 الطلبات: %d · آخر استخدام: %s"%(k["hits"],last),"📦 الكونفيجات المرسلة: %d"%k["configs"],
       "🧱 البنية: %s"%("JSON" if k["structure"]=="json" else "روابط"),
       "🔒 التشفير: %s"%("مفعّل" if k["enc_on"] else "معطّل"),"🔑 كلمة المرور: %s"%("مفعّلة" if k["pw_on"] else "معطّلة")]
    i=kid
    rows=[]
    if can("api.edit"):
        rows.append([("▶️ تشغيل" if not k["enabled"] else "⏸ إيقاف","k:K:%s:en"%i),("✏️ تسمية","k:K:%s:nm"%i)])
        rows.append([("🧱 البنية: "+("روابط" if k["structure"]=="json" else "JSON"),"k:K:%s:st"%i)])
    if can("api.security"):
        rows.append([("🔒 التشفير","k:K:%s:ek"%i),("🔑 كلمة المرور","k:K:%s:pw"%i)])
    tw=[b for p,b in (("api.security",("🔄 رابط جديد","k:K:%s:rg"%i)),("api.delete",("🗑 حذف","k:K:%s:dl"%i))) if can(p)]
    if tw:
        rows.append(tw)
    mk=kb(*rows,[("◀️ API","k"),("🏠","h")])
    return "\n".join(L),mk
def secret_msg(ctx,title,val,note):
    send(ctx["tok"],ctx["chat"],"%s\n<code>%s</code>\n\n%s"%(title,esc(val),note),kb([("🗑 حذف هذه الرسالة","e")]))
def api_route(ctx,p):
    if not p:
        return api_screen()
    k=p[0]
    def done(s,j,ok,back):
        if s>=400:
            ctx["toast"]=etext(j)[2:]
            ctx["alert"]=True
        else:
            ctx["toast"]=ok
        return back
    if k in ("a","u"):
        s,j=icall(apisub.admin_settings,{"api_on" if k=="a" else "sub_on":p[1]=="1"})
        aud(ctx,"api-settings","%s=%s"%(k,p[1]))
        done(s,j,"تم",None)
        return api_screen()
    if k=="new":
        s,j=icall(apisub.key_new,{})
        aud(ctx,"api-key-new")
        done(s,j,"أُضيف رابط جديد",None)
        return api_screen()
    if k!="K" or len(p)<2:
        return api_screen()
    kid=p[1]
    if not apisub.ID_RE.fullmatch(kid):
        return api_screen()
    act=p[2] if len(p)>2 else ""
    snap=api_snap()
    key=next((x for x in snap.get("keys",[]) if x["id"]==kid),None)
    if not key:
        return api_screen()
    back="k:K:"+kid
    def patch(body,ok):
        s,j=icall(apisub.key_edit,body,kid,method="PATCH")
        aud(ctx,"api-key-edit","%s %s"%(key["name"],",".join(sorted(x for x in body if x not in ("password","enc_key")))))
        done(s,j,ok,None)
        return key_screen(kid)
    if act=="":
        return key_screen(kid)
    if act=="en":
        return patch({"enabled":not key["enabled"]},"تم")
    if act=="nm":
        return ask_text(ctx,"k_name",kid,back)
    if act=="st":
        return patch({"structure":"links" if key["structure"]=="json" else "json"},"تم تغيير البنية")
    if act=="ek":
        if len(p)==3:
            rows=[[("🎲 توليد مفتاح عشوائي","k:K:%s:ek:g"%kid),("✍️ إدخال مفتاح","k:K:%s:ek:m"%kid)]]
            if key["enc_on"]:
                rows.append([("🚫 تعطيل التشفير","k:K:%s:ek:o"%kid)])
            elif key["enc_key"]:
                rows.append([("🔒 تفعيل بالمفتاح المحفوظ","k:K:%s:ek:e"%kid)])
            return "🔒 <b>تشفير بيانات الرابط</b> (AES-256-GCM)\nالحالة: %s\nالتطبيق المستقبِل يحتاج المفتاح نفسه، وتغيير المفتاح يوقف فك التشفير في التطبيقات التي تحمل القديم."%("مفعّل" if key["enc_on"] else "معطّل"),kb(*rows,[("◀️ رجوع",back)])
        a=p[3]
        if a=="g":
            ek=secrets.token_urlsafe(18)
            r=patch({"enc_key":ek,"enc_on":True},"فُعّل التشفير")
            secret_msg(ctx,"🔒 مفتاح التشفير الجديد لـ <b>%s</b>"%esc(key["name"]),ek,"احفظه الآن وضعه في التطبيق ثم احذف الرسالة.")
            return r
        if a=="m":
            return ask_text(ctx,"k_ek",kid,back)
        if a=="o":
            return patch({"enc_on":False},"عُطّل التشفير")
        if a=="e":
            return patch({"enc_on":True},"فُعّل التشفير")
    if act=="pw":
        if len(p)==3:
            rows=[[("🎲 توليد كلمة مرور","k:K:%s:pw:g"%kid),("✍️ إدخال كلمة مرور","k:K:%s:pw:m"%kid)]]
            if key["pw_on"]:
                rows.append([("🚫 تعطيل كلمة المرور","k:K:%s:pw:o"%kid)])
            return "🔑 <b>كلمة مرور الرابط</b>\nالحالة: %s\nلا يرسل الرابط أي بيانات قبل أن يرسل التطبيق كلمة المرور الصحيحة، ويُحظر العنوان مؤقتاً بعد %d محاولات خاطئة."%("مفعّلة" if key["pw_on"] else "معطّلة",apisub.PW_TRIES),kb(*rows,[("◀️ رجوع",back)])
        a=p[3]
        if a=="g":
            pw="".join(secrets.choice(A.ALNUM) for _ in range(12))
            r=patch({"password":pw,"pw_on":True},"فُعّلت كلمة المرور")
            secret_msg(ctx,"🔑 كلمة مرور <b>%s</b>"%esc(key["name"]),pw,"احفظها الآن ثم احذف الرسالة؛ لا تُعرض مرة أخرى.")
            return r
        if a=="m":
            return ask_text(ctx,"k_pw",kid,back)
        if a=="o":
            return patch({"pw_on":False},"عُطّلت كلمة المرور")
    if act=="rg":
        if len(p)==3:
            return confirm("🔄 رابط جديد لـ <b>%s</b>؟\nيتوقف الرابط القديم فوراً وتحتاج التطبيقات الرابط الجديد."%esc(key["name"]),"k:K:%s:rg:y"%kid,back)
        return patch({"regen":True},"تم توليد رابط جديد")
    if act=="dl":
        if len(p)==3:
            return confirm("🗑 حذف الرابط <b>%s</b> نهائياً؟"%esc(key["name"]),"k:K:%s:dl:y"%kid,back,"🗑 نعم، احذف")
        s,j=icall(apisub.key_del,None,kid)
        aud(ctx,"api-key-delete",key["name"])
        done(s,j,"تم الحذف",None)
        return api_screen()
    return key_screen(kid)
def api_text(ctx,k,kid,text):
    body={"k_name":{"name":text[:40]},"k_ek":{"enc_key":text,"enc_on":True},"k_pw":{"password":text,"pw_on":True}}[k]
    s,j=icall(apisub.key_edit,body,kid,method="PATCH")
    if s>=400:
        return ask_text(ctx,k,kid,"k:K:"+kid,etext(j)[2:])
    aud(ctx,"api-key-edit",k)
    ctx["toast"]="تم الحفظ"
    return key_screen(kid)
# ---------------- panel settings ----------------
def set_screen():
    s=A.gets("cap_gb","cap_basis","conn_mode","public_page","public_token","banner_on")
    m=A.month_info()
    cap=float(s.get("cap_gb") or 0)
    basis=s.get("cap_basis","total")
    cm=s.get("conn_mode","ips")
    cm=cm if cm in A.CONN_MODES else "ips"
    pub=s.get("public_page","0")=="1"
    tokm=s.get("public_token","0")=="1"
    bn=s.get("banner_on","1")=="1"
    L=["⚙️ <b>إعدادات اللوحة</b>","",
       "📅 السقف الشهري: <b>%s</b> · الأساس: %s\n   المستهلك: %s"%((fnum(cap)+" GB") if cap else "بلا سقف","الصادر فقط" if basis=="out" else "الصادر + الوارد",fb(m["month_used"])),
       "🔢 عدّ المتصلين: <b>%s</b>"%CMODES.get(cm,cm),
       "🌐 صفحة الحساب العامة: %s%s"%("🟢 مفعّلة" if pub else "🔴 معطّلة",(" · الرابط: "+("بالرمز" if tokm else "بالاسم")) if pub else ""),
       "📢 رسالة ترحيب SSH: %s"%("🟢 مفعّلة" if bn else "🔴 معطّلة"),
       "","ℹ️ المظهر والأمان والنطاق والمنفذ وإعادة الضبط والحذف من اللوحة نفسها."]
    rows=[]
    if can("set.cap"):
        rows.append([("✏️ السقف الشهري","g:cap"),("📐 اجعل الأساس: "+("الإجمالي" if basis=="out" else "الصادر فقط"),"g:basis:"+("total" if basis=="out" else "out"))])
    if can("set.conn"):
        rows.append([("🔢 طريقة عدّ المتصلين","g:cm")])
    if can("set.public"):
        rows.append([("🌐 الصفحة العامة: "+("تعطيل" if pub else "تفعيل"),"g:pub:%d"%(0 if pub else 1)),("🔑 اجعل الرابط "+("بالاسم" if tokm else "بالرمز"),"g:tok:%d"%(0 if tokm else 1))])
    if can("set.banner"):
        rows.append([("📢 رسالة الترحيب: "+("تعطيل" if bn else "تفعيل"),"g:bn:%d"%(0 if bn else 1))])
    return "\n".join(L),kb(*rows,[("🏠 الرئيسية","h")])
def set_apply(ctx,body,ok):
    s,j=icall(A.settings_set,body)
    if s>=400:
        ctx["toast"]=etext(j)[2:]
        ctx["alert"]=True
    else:
        ctx["toast"]=ok
        aud(ctx,"settings",",".join(sorted(body)))
def set_route(ctx,p):
    if not p:
        return set_screen()
    k=p[0]
    if k=="cap":
        return ask_text(ctx,"g_cap",None,"g")
    if k=="basis":
        set_apply(ctx,{"cap_basis":p[1]},"تم")
    elif k=="pub":
        set_apply(ctx,{"public_page":p[1]=="1"},"تم")
    elif k=="tok":
        set_apply(ctx,{"public_token":p[1]=="1"},"تم")
    elif k=="bn":
        set_apply(ctx,{"banner_on":p[1]=="1"},"تم")
    elif k=="cm":
        if len(p)==1:
            cur=A.get("conn_mode","ips")
            return "🔢 <b>طريقة عدّ المتصلين</b>\nتحدد ما يُحتسب كاتصال لحدّ المتصلين في حسابات SSH.",kb(*[[(("✅ " if cur==m else "")+CMODES[m],"g:cm:"+m)] for m in A.CONN_MODES],[("◀️ رجوع","g")])
        set_apply(ctx,{"conn_mode":p[1]},"تم")
    return set_screen()
# ---------------- system ----------------
def sys_screen():
    s,j=icall(A.latest_version,None,method="GET")
    repo,b=A.repo_info()
    ch=A.channel_of(b)
    st=j.get("stable") or "—"
    lt=j.get("latest") or "—"
    busy=A.job_busy()
    L=["🛠 <b>النظام</b>","","الإصدار الحالي: <code>%s</code> (%s)"%(esc(A.VERSION),"المستقر" if ch=="stable" else "العام"),"آخر مستقر: <code>%s</code>"%esc(st),"آخر عام: <code>%s</code>"%esc(lt)]
    if busy:
        L.append("\n⏳ توجد عملية تحديث أو تثبيت جارية الآن.")
    L.append("\nℹ️ إعادة الضبط والحذف والأمان تحتاج الدخول إلى اللوحة.")
    return "\n".join(L),kb([("🔄 إعادة تشغيل اللوحة","y:rs")] if can("sys.restart") else None,[("⬆️ تحديث اللوحة","y:up")] if can("sys.update") else None,[("🔃 تحديث الشاشة","y"),("🏠 الرئيسية","h")])
def set_notice(ctx,kind):
    with NL:
        A.put("tg_notice",json.dumps({"chat":ctx["chat"],"kind":kind,"ver":A.VERSION,"ts":int(time.time())}))
    threading.Thread(target=job_watch,args=(ctx["tok"],ctx["chat"],kind),daemon=True).start()
def take_notice():
    with NL:
        n=A.get("tg_notice","")
        if not n:
            return None
        A.put("tg_notice","")
    try:
        return json.loads(n)
    except ValueError:
        return None
def read_rc():
    try:
        with open(A.RCF) as f:
            return int(f.read().strip() or 1)
    except (OSError,ValueError):
        return 1
def consume_job():
    for f in (A.JOBF,A.RCF):
        try:
            os.unlink(f)
        except OSError:
            pass
def job_text(kind,n,rc):
    if kind=="update":
        if rc==0 or A.VERSION!=n.get("ver"):
            return "✅ <b>اكتمل التحديث</b>\nالإصدار: <code>%s</code> ← <code>%s</code>"%(esc(n.get("ver","?")),esc(A.VERSION))
        if rc is not None:
            return "❌ <b>فشل التحديث</b> (رمز %s)\nتفاصيل السجل في اللوحة ← النظام ← السجلات ← التثبيت."%rc
        return "ℹ️ اللوحة تعمل الآن بالإصدار <code>%s</code>"%esc(A.VERSION)
    return "✅ <b>أُعيد تشغيل اللوحة</b> وهي تعمل الآن (<code>%s</code>)"%esc(A.VERSION)
def job_watch(tok,chat,kind):
    """Reports the end of a restart/update that did not restart this very process (a failed update, for example)."""
    end=time.time()+900
    while time.time()<end:
        time.sleep(3)
        if os.path.exists(A.RCF):
            rc=read_rc()
            n=take_notice()
            consume_job()
            if n:
                try:
                    send(tok,chat,job_text(kind,n,rc),kb([("🏠 الرئيسية","h")]))
                except TgErr:
                    pass
            return
def notice_boot():
    n=A.get("tg_notice","")
    if not n:
        return
    try:
        j=json.loads(n)
        kind=j.get("kind","restart")
    except ValueError:
        take_notice()
        return
    rc=None
    end=time.time()+(90 if kind=="update" else 25)
    while time.time()<end:
        if os.path.exists(A.RCF):
            rc=read_rc()
            break
        if not os.path.exists(A.JOBF):
            break
        time.sleep(2)
    j=take_notice()
    if not j:
        return
    if rc is not None:
        consume_job()
    tok=A.get("tg_token","")
    if not TOKEN_RE.fullmatch(tok):
        return
    try:
        send(tok,int(j["chat"]),job_text(kind,j,rc),kb([("🏠 الرئيسية","h")]))
    except Exception:
        pass
def sys_route(ctx,p):
    if not p:
        return sys_screen()
    k=p[0]
    if k=="rs":
        if len(p)==1:
            if A.job_busy():
                ctx["toast"]=ERR["busy"]
                ctx["alert"]=True
                return sys_screen()
            return confirm("🔄 إعادة تشغيل اللوحة وخدماتها؟\nتنقطع الاتصالات لثوانٍ وسأرسل لك رسالة عند العودة.","y:rs:y","y")
        s,j=icall(A.sys_restart)
        if s>=400:
            ctx["toast"]=etext(j)[2:]
            ctx["alert"]=True
            return sys_screen()
        aud(ctx,"system-restart")
        set_notice(ctx,"restart")
        return "⏳ <b>جارٍ إعادة التشغيل…</b>\nسأخبرك عندما تعود اللوحة.",None
    if k=="up":
        if len(p)==1:
            if A.job_busy():
                ctx["toast"]=ERR["busy"]
                ctx["alert"]=True
                return sys_screen()
            s,j=icall(A.latest_version,None,method="GET")
            return "⬆️ <b>تحديث اللوحة</b>\nالإصدار الحالي: <code>%s</code>\nاختر القناة:"%esc(A.VERSION),kb([("🛡 مستقر · %s"%(j.get("stable") or "—"),"y:up:stable")],[("🧪 عام · %s"%(j.get("latest") or "—"),"y:up:latest")],[("◀️ رجوع","y")])
        ch=p[1]
        if ch not in ("stable","latest"):
            return sys_screen()
        if len(p)==2:
            return confirm("⬆️ تحديث اللوحة من القناة <b>%s</b>؟\nتبقى الحسابات والإعدادات، وتنقطع الاتصالات لثوانٍ، وسأخبرك بالنتيجة."%("المستقرة" if ch=="stable" else "العامة"),"y:up:%s:y"%ch,"y")
        s,j=icall(A.sys_update,{"channel":ch})
        if s>=400:
            ctx["toast"]=etext(j)[2:]
            ctx["alert"]=True
            return sys_screen()
        aud(ctx,"system-update",ch)
        set_notice(ctx,"update")
        return "⏳ <b>جارٍ التحديث…</b>\nقد يستغرق دقيقة أو أكثر، وسأخبرك عند الانتهاء.",None
    return sys_screen()
# ---------------- servers ----------------
def nodes_screen(nid=""):
    ns=A.nodes.all_nodes()
    if nid:
        r=A.nodes.row_of(nid)
        if r:
            return node_detail(r)
    L=["🌍 <b>الخوادم</b>","","%s · الرئيسي"%esc(A.nodes.label(""))]
    rows=[]
    for n in ns:
        st="⏳" if not n["sec_hash"] else "🟢" if A.nodes.online(n) else "🔴"
        k=sum(1 for r in acc_rows() if r["node"]==n["id"])
        L.append("%s %s · %d حساب"%(st,esc(A.nodes.label(n["id"])),k))
        rows.append([("%s %s"%(st,A.nodes.label(n["id"])),"nd:"+n["id"])])
    if not ns:
        L.append("\nلا توجد خوادم إضافية. تُضاف من اللوحة ← الخوادم.")
    return "\n".join(L),kb(*rows,[("🔄 تحديث","nd"),("🏠 الرئيسية","h")])
def node_detail(r):
    rep=A.nodes.report_of(r)
    st=rep.get("stats") or {}
    state="⏳ بانتظار الربط" if not r["sec_hash"] else "🟢 متصل" if A.nodes.online(r) else "🔴 غير متصل (آخر اتصال %s)"%(fdate(r["last"]) if r["last"] else "—")
    L=["🌍 <b>%s</b>  <code>%s</code>"%(esc(A.nodes.label(r["id"])),fclock()),"",state,"🏷 الاسم: %s"%esc(r["name"]),"📡 العنوان: <code>%s</code>"%esc((rep.get("profile") or {}).get("host") or r["ip"] or "—"),"🧩 الإصدار: <code>%s</code>"%esc(r["ver"] or "—")]
    if st:
        mp=100*st["mem_used"]/st["mem_total"] if st.get("mem_total") else 0
        dp=100*st["disk_used"]/st["disk_total"] if st.get("disk_total") else 0
        L+=["","🖥 المعالج: <b>%s%%</b>\n%s"%(st["cpu"],bar(st["cpu"])),"🧠 الذاكرة: <b>%s</b> / %s (%d%%)\n%s"%(fb(st["mem_used"]),fb(st["mem_total"]),mp,bar(mp)),"💽 القرص: <b>%s</b> / %s (%d%%)\n%s"%(fb(st["disk_used"]),fb(st["disk_total"]),dp,bar(dp)),"⏱ مدة التشغيل: %s"%fdur(st["uptime"]),"📅 استهلاك الشهر: <b>%s</b>"%fb(st.get("month_used",0))]
    return "\n".join(L),kb([("🔄 تحديث","nd:"+r["id"])],[("👥 حسابات هذا الخادم","l:@%s:0"%r["id"])] if can("acc.view") else None,[("◀️ الخوادم","nd"),("🏠 الرئيسية","h")])
# ---------------- logs ----------------
def logs_screen():
    ids=[x["id"] for x in A.log_sources()]
    return "📜 <b>السجلات</b>\n\nاختر سجلاً لعرض آخر أسطره (للقراءة فقط).\n⚠️ قد تحتوي السجلات عناوين IP وأسماء حسابات.",kb(*[[(LGN.get(i,i),"lg:"+i)] for i in ids],[("🏠 الرئيسية","h")])
def log_view(i):
    if i not in A.LOGS:
        return logs_screen()
    lines=A.log_text(i,60).splitlines()
    out=[]
    n=0
    for l in reversed(lines):
        e=esc(l[:300])
        if n+len(e)+1>3300:
            break
        out.append(e)
        n+=len(e)+1
    body="\n".join(reversed(out)) or "— السجل فارغ —"
    return "📜 <b>%s</b>  <code>%s</code>\n<pre>%s</pre>"%(esc(LGN.get(i,i)),fclock(),body),kb([("🔄 تحديث","lg:"+i),("◀️ السجلات","lg")],[("🏠 الرئيسية","h")])
# ---------------- dispatch ----------------
def need_of(p):
    """The permission an action of the buttons needs: a name, a tuple (any of them) or None. Checked before the action runs,
    so a crafted callback of a button that was never shown to the admin is refused too."""
    k=p[0]
    n=len(p)
    if k=="s":
        return "stats.view"
    if k=="a":
        return ("acc.view","acc.create")
    if k in ("l","d"):
        return "acc.view"
    if k=="x":
        return {"tg":"acc.toggle","rs":"acc.reset","rn":"acc.renew","q":"acc.quota","cl":"acc.quota","nt":"acc.note","rg":"acc.regen","dl":"acc.delete","nf":"acc.info","mr":"acc.monthly"}.get(p[2] if n>2 else "","acc.view")
    if k=="n":
        return "acc.create"
    if k=="c":
        return "proto.toggle" if n>1 and p[1] in ("t","y") else "proto.view"
    if k=="k":
        if n==1:
            return "api.view"
        if p[1] in ("a","u"):
            return "api.switch"
        if p[1]=="new":
            return "api.create"
        act=p[3] if n>3 else ""
        return {"en":"api.edit","nm":"api.edit","st":"api.edit","ek":"api.security","pw":"api.security","rg":"api.security","dl":"api.delete"}.get(act,"api.view")
    if k=="g":
        sub=p[1] if n>1 else ""
        return {"cap":"set.cap","basis":"set.cap","cm":"set.conn","pub":"set.public","tok":"set.public","bn":"set.banner"}.get(sub,"set.view")
    if k=="y":
        sub=p[1] if n>1 else ""
        return {"rs":"sys.restart","up":"sys.update"}.get(sub,"sys.view")
    if k=="lg":
        return "logs.view"
    if k=="nd":
        return "node.view"
    return None
TEXT_NEED={"search":"acc.view","w_name":"acc.create","w_days":"acc.create","w_quota":"acc.create","w_limit":"acc.create","x_rn":"acc.renew","x_q":"acc.quota","x_cl":"acc.quota","x_nt":"acc.note","g_cap":"set.cap","k_name":"api.edit","k_ek":"api.security","k_pw":"api.security"}
def route_cb(ctx,d):
    p=d.split(":")
    k=p[0]
    uid=ctx["uid"]
    CONV.pop(uid,None)
    if k!="n":
        WIZ.pop(uid,None)
    need=need_of(p)
    if need:
        names=need if isinstance(need,tuple) else (need,)
        if not can_any(*names):
            deny(ctx,names[0])
            return home()
    if k=="me":
        return me_screen(ctx)
    if k=="w":
        return welcome(ctx)
    if k=="lg":
        return log_view(p[1]) if len(p)>1 else logs_screen()
    if k=="nd":
        return nodes_screen(p[1] if len(p)>1 else "")
    if k=="s":
        return stats_screen()
    if k=="a":
        return acc_menu()
    if k=="l":
        if p[1]=="s":
            return ask_text(ctx,"search",None,"a")
        return acc_list(ctx,p[1],int(p[2]))
    if k=="d":
        return acc_detail(p[1])
    if k=="x":
        return acc_action(ctx,p[1],p[2],p[3:])
    if k=="n":
        if p[1]=="x":
            return wiz_next(WIZ.setdefault(uid,{}))
        return wiz(ctx,p[1:])
    if k=="k":
        return api_route(ctx,p[1:])
    if k=="c":
        return combo_route(ctx,p[1:])
    if k=="g":
        return set_route(ctx,p[1:])
    if k=="y":
        return sys_route(ctx,p[1:])
    if k=="o":
        revoke(uid)
        return lock_screen("تم قفل البوت.")
    if k=="e":
        delmsg(ctx["tok"],ctx["chat"],ctx["mid"])
        ctx["mid"]=None
        return None
    return home()
def text_in(ctx,cv,text):
    k=cv["k"]
    a=cv.get("a")
    uid=ctx["uid"]
    need=TEXT_NEED.get(k)
    if need and not can(need):
        deny(ctx,need)
        return home()
    if k.startswith("x_") and not get_acc(a):
        ctx["toast"]="الحساب غير موجود"
        ctx["alert"]=True
        return home()
    if k=="search":
        SRCH[uid]=text[:40]
        return acc_list(ctx,"q",0)
    if k.startswith("w_"):
        return wiz_text(ctx,k,text)
    if k.startswith("k_"):
        return api_text(ctx,k,a,text)
    if k=="x_nt":
        s,j=icall(A.edit,{"note":"" if text.strip()=="-" else text.strip()[:100]},a,method="PATCH")
        ctx["toast"]="تم الحفظ"
        return acc_detail(a)
    if k in ("x_rn","x_q","x_cl","g_cap"):
        try:
            v=float(text.replace(",","."))
        except ValueError:
            return ask_text(ctx,k,a,cv["back"],"أرسل رقماً")
        if k=="x_rn":
            r=get_acc(a)
            if not r or not 0<=v<=3650:
                return ask_text(ctx,k,a,cv["back"],"من 0 إلى 3650")
            def e(body,ok):
                s,j=icall(A.edit,body,a,method="PATCH")
                aud(ctx,"account-edit",a)
                return acc_detail(a)
            return renew(ctx,a,r,int(v),e)
        if k=="g_cap":
            set_apply(ctx,{"cap_gb":v},"تم")
            return set_screen()
        if k=="x_q" and chk_gb(v):
            return ask_text(ctx,k,a,cv["back"],chk_gb(v))
        s,j=icall(A.edit,{"quota_gb" if k=="x_q" else "conn_limit":v},a,method="PATCH")
        if s>=400:
            return ask_text(ctx,k,a,cv["back"],etext(j)[2:])
        aud(ctx,"account-edit","%s %s"%(a,k))
        return acc_detail(a)
    return home()
def try_login(ctx,text):
    uid=ctx["uid"]
    now=time.time()
    f=PWF.get(uid,[0,now])
    if now-f[1]>900:
        f=[0,now]
    if f[0]>=5:
        show(ctx,*lock_screen("⛔ محاولات كثيرة، حاول بعد %d دقيقة."%max(1,int((900-(now-f[1]))//60)+1)))
        return
    if check_password_hash(A.get("tg_pw_hash",""),text):
        PWF.pop(uid,None)
        m=auth_map()
        m[str(uid)]=int(now)+pw_ttl()
        auth_save()
        aud(ctx,"login")
        ctx["mid"]=None
        show(ctx,*welcome(ctx))
        return
    PWF[uid]=[f[0]+1,f[1]]
    aud(ctx,"login-failed")
    show(ctx,*lock_screen("❌ كلمة المرور غير صحيحة (%d/5)."%(f[0]+1)))
def on_message(tok,m):
    ctx=who(tok,m.get("from"),m.get("chat"))
    if not ctx:
        return
    TL.ctx=ctx
    text=(m.get("text") or "").strip()
    mid=m.get("message_id")
    uid=ctx["uid"]
    if not text:
        return
    if pw_on() and not authed(uid):
        if text.startswith("/"):
            show(ctx,*lock_screen())
            return
        delmsg(tok,ctx["chat"],mid)
        try_login(ctx,text)
        return
    cv=CONV.get(uid)
    if text.startswith("/") or not cv or time.time()-cv["ts"]>600:
        CONV.pop(uid,None)
        WIZ.pop(uid,None)
        cmd=text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
        show(ctx,*(home() if cmd=="/menu" else welcome(ctx)))
        return
    CONV.pop(uid,None)
    delmsg(tok,ctx["chat"],mid)
    ctx["mid"]=cv.get("mid")
    scr=text_in(ctx,cv,text)
    if scr:
        show(ctx,*scr)
def on_cb(tok,q):
    m=q.get("message") or {}
    ctx=who(tok,q.get("from"),m.get("chat"))
    if not ctx:
        return
    TL.ctx=ctx
    ctx["mid"]=m.get("message_id")
    if not ctx["mid"]:
        return
    if pw_on() and not authed(ctx["uid"]):
        ans(tok,q["id"],"🔐 أرسل كلمة المرور أولاً",True)
        show(ctx,*lock_screen())
        return
    try:
        scr=route_cb(ctx,str(q.get("data") or ""))
    except TgErr:
        raise
    except Exception:
        traceback.print_exc()
        ctx["toast"]="❌ خطأ داخلي"
        ctx["alert"]=True
        scr=None
    if scr and ctx.get("mid"):
        show(ctx,*scr)
    ans(tok,q["id"],ctx["toast"],ctx["alert"])
def handle(tok,u):
    if "callback_query" in u:
        on_cb(tok,u["callback_query"])
    elif "message" in u:
        on_message(tok,u["message"])
# ---------------- polling loop ----------------
def offset_get(bid):
    v=A.get("tg_off","")
    b,_,n=v.partition(":")
    return int(n) if b==bid and n.isdigit() else None
def loop():
    delay=3
    while True:
        try:
            tok=A.get("tg_token","")
            if A.get("tg_on","0")!="1" or not TOKEN_RE.fullmatch(tok):
                ST.update(running=False,error="" if A.get("tg_on","0")!="1" else "token")
                time.sleep(3)
                continue
            bid=tok.split(":")[0]
            p={"timeout":20,"allowed_updates":["message","callback_query"]}
            off=offset_get(bid)
            if off is not None:
                p["offset"]=off
            ups=tg(tok,"getUpdates",p,timeout=35)
            ST.update(running=True,error="",ok=time.time())
            delay=3
            for u in ups:
                A.put("tg_off","%s:%d"%(bid,u["update_id"]+1))  # confirmed before it is handled, so a restart never replays it
                if A.get("tg_on","0")!="1" or A.get("tg_token","")!=tok:
                    break
                try:
                    handle(tok,u)
                except TgErr as e:
                    if e.code==429 and e.retry:
                        time.sleep(min(e.retry,30))
                except Exception:
                    traceback.print_exc()
        except TgErr as e:
            ST.update(running=False,error="token" if e.code==401 else "net" if e.code<0 else "other")
            if e.code==409:
                try:
                    tg(A.get("tg_token",""),"deleteWebhook")
                except Exception:
                    pass
            time.sleep(max(e.retry,delay) if e.retry else delay)
            delay=min(60,delay*2)
        except Exception:
            ST.update(running=False,error="other")
            traceback.print_exc()
            time.sleep(delay)
            delay=min(60,delay*2)
def start():
    threading.Thread(target=loop,daemon=True,name="tgbot").start()
    threading.Thread(target=notice_boot,daemon=True,name="tgbot-notice").start()
# ---------------- web panel endpoints ----------------
def view():
    try:
        bot=json.loads(A.get("tg_bot","{}"))
    except ValueError:
        bot={}
    linked=bool(TOKEN_RE.fullmatch(A.get("tg_token","")))
    return {"on":A.get("tg_on","0")=="1" and linked,"linked":linked,"bot":bot if linked else {},"admins":admins(),"pw_on":A.get("tg_pw_on","0")=="1","pw_set":bool(A.get("tg_pw_hash","")),"pw_ttl":pw_ttl(),"ttls":list(TTLS),"running":bool(ST["running"]),"error":ST["error"],
        "acl":{u:dict(zip(("role","perms"),acl_of(u)),limits=lim_of(u),used=used_all(u)) for u in admins()},
        "perms":[{"g":g,"items":[{"k":k,"d":d} for k,d in items]} for g,_,items in PERMS],"deps":DEPS,"defaults":DEF}
def web_get():
    return jsonify(view())
def web_link():
    d=request.get_json(silent=True) or {}
    tok=str(d.get("token","")).strip()
    if not TOKEN_RE.fullmatch(tok):
        return A.err("bot_token")
    try:
        me=tg(tok,"getMe")
    except TgErr as e:
        if e.code==401:
            return A.err("bot_token")
        return A.err("bot_unreachable",502)
    try:
        tg(tok,"deleteWebhook",{"drop_pending_updates":True})
        tg(tok,"setMyCommands",{"commands":[{"command":"start","description":"فتح القائمة الرئيسية"},{"command":"menu","description":"القائمة الرئيسية"}]})
    except TgErr:
        pass
    A.puts({"tg_token":tok,"tg_bot":json.dumps({"id":me.get("id"),"username":me.get("username",""),"name":me.get("first_name","")}),"tg_on":"1","tg_off":""})
    A.audit("tgbot-link","@%s"%me.get("username",""))
    return jsonify(view())
def web_unlink():
    A.puts({"tg_token":"","tg_bot":"{}","tg_on":"0","tg_off":""})
    A.audit("tgbot-unlink")
    return jsonify(view())
def acl_merge(final,old,change):
    """The new ACL for the final admin list. A listed admin from before roles existed is frozen as an owner; a newly added one is
    a sub-admin with the default permissions, or the owner when the panel has no owner yet. `change` is {user:{role,perms}}."""
    cur=acl_all()
    out={}
    for u in final:
        e=cur.get(u)
        if isinstance(e,dict) and e.get("r") in ("owner","sub"):
            out[u]={"r":e["r"],"p":norm(e.get("p") or []),"lim":norm_lim(e.get("lim"))}
        elif u in old:
            out[u]={"r":"owner","p":list(ALL),"lim":dict(LIM0)}
    if change is not None:
        if not isinstance(change,dict):
            return None
        for u,e in change.items():
            u=str(u).strip().lstrip("@").lower()
            if u not in final or not isinstance(e,dict) or e.get("role") not in ("owner","sub"):
                return None
            perms=e.get("perms")
            if perms is not None and not isinstance(perms,list):
                return None
            lm=norm_lim(e["limits"]) if "limits" in e else (out[u]["lim"] if u in out else dict(LIM0))
            out[u]={"r":e["role"],"p":norm(perms if perms is not None else DEF),"lim":lm}
    for u in final:
        if u not in out:
            out[u]={"r":"owner","p":list(ALL),"lim":dict(LIM0)} if not any(v["r"]=="owner" for v in out.values()) else {"r":"sub","p":norm(DEF),"lim":dict(LIM0)}
    return out
def web_settings():
    d=request.get_json(silent=True) or {}
    upd={}
    if "admins" in d:
        raw=d["admins"] if isinstance(d["admins"],list) else []
        out=[]
        for x in raw:
            u=str(x).strip().lstrip("@").lower()
            if not USER_RE.fullmatch(u):
                return A.err("bot_admin")
            if u not in out:
                out.append(u)
        if len(out)>MAX_ADMINS:
            return A.err("too_many")
        pn=pins()
        old=admins()
        gone=[u for u in old if u not in out]
        for u in gone:
            if u in pn:
                revoke(pn.pop(u))
        upd["tg_admins"]=",".join(out)
        upd["tg_pins"]=json.dumps(pn)
        acl_new=acl_merge(out,old,d.get("acl"))
        if acl_new is None:
            return A.err("bad_values")
        upd["tg_acl"]=json.dumps(acl_new)
    elif "acl" in d:
        acl_new=acl_merge(admins(),admins(),d.get("acl"))
        if acl_new is None:
            return A.err("bad_values")
        upd["tg_acl"]=json.dumps(acl_new)
    pw=str(d.get("password") or "").strip() if "password" in d else ""
    if pw and not PW_RE.fullmatch(pw):
        return A.err("bot_pw")
    if "pw_ttl" in d:
        try:
            tl=int(d["pw_ttl"])
        except (TypeError,ValueError):
            return A.err("bad_values")
        if tl not in TTLS:
            return A.err("bad_values")
        upd["tg_pw_ttl"]=str(tl)
    pwon=bool(d["pw_on"]) if "pw_on" in d else A.get("tg_pw_on","0")=="1"
    if pwon and not pw and not A.get("tg_pw_hash",""):
        return A.err("bot_pw_needed")
    if pw:
        upd["tg_pw_hash"]=generate_password_hash(pw)
    if "pw_on" in d or pw:
        upd["tg_pw_on"]="1" if pwon else "0"
    if "on" in d:
        if d["on"] and not TOKEN_RE.fullmatch(A.get("tg_token","")):
            return A.err("bot_not_linked")
        upd["tg_on"]="1" if d["on"] else "0"
    if upd:
        A.puts(upd)
        if "tg_pw_hash" in upd or "tg_pw_on" in upd:
            revoke()
        A.audit("tgbot-settings",",".join(sorted(k for k in upd if k not in ("tg_pw_hash",))))
        if "tg_acl" in upd:
            A.audit("tgbot-acl",json.dumps({u:(v["r"],len(v["p"])) for u,v in json.loads(upd["tg_acl"]).items()}))
    return jsonify(view())
def setup(g):
    global A
    A=_NS(g)
    app=A.app
    def route(path,fn,methods):
        app.add_url_rule(path,"tgbot_"+fn.__name__,A.auth(fn),methods=methods)
    c=A.db()
    try:
        c.execute("CREATE TABLE IF NOT EXISTS tg_created(id INTEGER PRIMARY KEY AUTOINCREMENT,who TEXT NOT NULL,name TEXT NOT NULL,ts INTEGER NOT NULL)")
        c.execute("CREATE INDEX IF NOT EXISTS tg_created_who ON tg_created(who,ts)")
        c.commit()
    finally:
        c.close()
    route("/api/tgbot",web_get,["GET"])
    route("/api/tgbot/link",web_link,["POST"])
    route("/api/tgbot/unlink",web_unlink,["POST"])
    route("/api/tgbot/settings",web_settings,["POST"])
