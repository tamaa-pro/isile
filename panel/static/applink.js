'use strict';
/* isile 1.13.0: "App link" page (Isile Panel Android app): master switch, key files and linked apps. Backend: applink.py
   Loaded after i18n.js and before app.js (it only uses app.js helpers when a function runs). */
Object.assign(I18N.ar,{
nav_applink:'ربط التطبيق',al_title:'ربط التطبيق',al_hint:'اربط تطبيق Isile Panel للأندرويد بهذه اللوحة. الميزة معطّلة افتراضياً، وعند تعطيلها تُغلق كل منافذ التطبيق وتعود اللوحة كأن هذا القسم غير موجود.',
al_master:'تفعيل ربط التطبيق',al_master_on:'مفعّل: منافذ التطبيق مفتوحة',al_master_off:'معطّل: كل منافذ التطبيق مغلقة (تعطيل كامل)',al_until:'يتعطل تلقائياً {0}',al_dur:'مدة التفعيل',al_dur_0:'حتى أُعطّله',al_dur_1:'ساعة',al_dur_6:'6 ساعات',al_dur_24:'24 ساعة',
al_on_t:'تفعيل ربط التطبيق',al_on_h:'سيفتح هذا منافذ الاتصال الخاصة بالتطبيق. أدخل كلمة مرور المشرف للتأكيد. عطّله متى انتهيت من الربط لتبقى اللوحة محمية.',al_pw:'كلمة مرور المشرف',al_code:'رمز التحقق بخطوتين (إن كان مفعّلاً)',al_enable:'تفعيل',al_disable_c:'تعطيل الربط؟ تُغلق منافذ التطبيق وتُقطع الطرفيات المفتوحة وتنتهي جلسات التطبيقات فوراً.',al_disable:'تعطيل',
al_off_note:'الربط معطّل. يمكنك تجهيز المفاتيح الآن لكنها لن تعمل قبل التفعيل.',al_terms:'طرفيات مفتوحة: {0}',al_url:'عنوان اللوحة في ملف المفتاح',
al_keys:'مفاتيح التحقق',al_key_new:'مفتاح جديد',al_key_label:'اسم المفتاح',al_key_label_ph:'مثلاً: هاتفي',al_key_days:'مدة الصلاحية (أيام، 0 = بلا نهاية)',al_key_dev:'أقصى عدد أجهزة',al_key_term:'السماح بالطرفية',al_caps:'الصلاحيات الحساسة',al_caps_h:'ما يستطيع التطبيق فعله بهذا المفتاح. أطفئ ما لا تحتاجه.',al_cap_write:'إدارة الحسابات (إنشاء وتعديل وحذف)',al_cap_logs:'السجلات',al_cap_settings:'إعدادات اللوحة (الحدود والصفحة العامة واللافتة)',al_cap_domain:'النطاق والشهادة',al_cap_system:'تحديث اللوحة وإعادة تشغيل الخدمات',al_cap_comps:'المكونات (تثبيت وإزالة وضبط)',al_cap_nodes:'الخوادم الفرعية',al_cap_api:'واجهة API والاشتراك',al_cap_bot:'بوت تيليجرام',al_cap_sec:'إعدادات الأمان (جلسات الويب ونمط الجلسة)',al_cap_host:'الاستضافة (تشغيل مشاريع Python وPHP على الخادم)',al_key_strict:'الأجهزة المضافة يدوياً فقط',al_key_strict_h:'لا يُربط إلا جهاز أضفتَ HWID الخاص به مسبقاً.',
al_latest:'تنزيل آخر إصدار من التطبيق',al_latest_fail:'تعذر جلب آخر إصدار، تم فتح صفحة الإصدارات',al_key_empty:'لا توجد مفاتيح. أنشئ مفتاحاً ثم نزّل ملفه وأدخله في التطبيق.',al_download:'تنزيل الملف',al_renew:'تجديد',al_renew_t:'تجديد المفتاح',al_renew_h:'يُولَّد سر جديد ويبطل الملف القديم وتنتهي جلسات أجهزته. على كل تطبيق إدخال الملف الجديد.',al_renew_days:'صلاحية المفتاح الجديد (أيام، 0 = بلا نهاية)',al_edit:'تعديل',al_delete:'حذف',al_delete_key:'حذف المفتاح «{0}» مع كل التطبيقات المرتبطة به؟',
al_k_active:'فعّال',al_k_off:'موقوف',al_k_expired:'منتهٍ',al_k_pause:'إيقاف',al_k_resume:'استئناف',al_expires:'ينتهي',al_never:'بلا نهاية',al_devices:'الأجهزة',al_term:'الطرفية',al_yes:'مسموحة',al_no:'ممنوعة',al_strict:'يدوي فقط',al_last:'آخر استخدام',al_created:'أُنشئ',
al_apps:'التطبيقات المتصلة',al_app_add:'إضافة تطبيق',al_app_empty:'لا توجد تطبيقات مرتبطة بعد.',al_app_online:'متصل',al_app_offline:'غير متصل',al_app_pending:'بانتظار الربط',al_hwid:'HWID',al_hwid_h:'معرّف الجهاز: 32 خانة تظهر في شاشة الربط بالتطبيق.',al_app_key:'المفتاح',al_app_dev:'الجهاز',al_app_name:'اسم (اختياري)',al_app_ip:'آخر عنوان',al_app_ver:'إصدار التطبيق',al_app_del:'إزالة التطبيق',al_app_del_c:'إزالة هذا التطبيق؟ تنتهي جلسته وتُغلق طرفياته ويتحرر مكانه في المفتاح.',
al_ago_n:'الآن',al_s:'منذ {0} ث',al_m:'منذ {0} د',al_h:'منذ {0} س',al_d:'منذ {0} يوم',al_saved:'تم الحفظ',al_created_ok:'تم إنشاء المفتاح',al_pick_key:'اختر المفتاح',
e_device_limit:'بلغ المفتاح أقصى عدد من الأجهزة',e_bad_hwid:'HWID غير صالح (32 خانة hex)',e_forbidden:'غير مسموح'
});
Object.assign(I18N.en,{
nav_applink:'App link',al_title:'App link',al_hint:'Link the Isile Panel Android app to this panel. The feature is off by default, and while it is off every app port is closed and the panel behaves as if this section did not exist.',
al_master:'Enable app link',al_master_on:'On: the app ports are open',al_master_off:'Off: every app port is closed (fully disabled)',al_until:'Switches off by itself {0}',al_dur:'For how long',al_dur_0:'Until I turn it off',al_dur_1:'1 hour',al_dur_6:'6 hours',al_dur_24:'24 hours',
al_on_t:'Enable app link',al_on_h:'This opens the connection ports used by the app. Enter the admin password to confirm. Turn it off when you are done linking to keep the panel protected.',al_pw:'Admin password',al_code:'Two-step code (if enabled)',al_enable:'Enable',al_disable_c:'Disable the link? The app ports close, open terminals are cut and every app session ends at once.',al_disable:'Disable',
al_off_note:'The link is off. You can prepare keys now, but they will not work until you enable it.',al_terms:'Open terminals: {0}',al_url:'Panel address written in the key file',
al_keys:'Verification keys',al_key_new:'New key',al_key_label:'Key name',al_key_label_ph:'e.g. My phone',al_key_days:'Validity (days, 0 = never)',al_key_dev:'Max devices',al_key_term:'Allow the terminal',al_caps:'Sensitive permissions',al_caps_h:'What the app may do with this key. Turn off what it does not need.',al_cap_write:'Manage accounts (create, edit, delete)',al_cap_logs:'Logs',al_cap_settings:'Panel settings (limits, public page, banner)',al_cap_domain:'Domain and certificate',al_cap_system:'Update the panel and restart services',al_cap_comps:'Components (install, remove, configure)',al_cap_nodes:'Servers',al_cap_api:'API and subscription',al_cap_bot:'Telegram bot',al_cap_sec:'Security settings (web sessions and session mode)',al_cap_host:'Hosting (run Python and PHP projects on the server)',al_key_strict:'Manually added devices only',al_key_strict_h:'Only a device whose HWID you added beforehand can link.',
al_latest:'Download the latest app version',al_latest_fail:'Could not fetch the latest version, opened the releases page',al_key_empty:'No keys yet. Create one, download its file and enter it in the app.',al_download:'Download file',al_renew:'Renew',al_renew_t:'Renew the key',al_renew_h:'A new secret is generated, the old file stops working and its devices’ sessions end. Every app must enter the new file.',al_renew_days:'Validity of the new key (days, 0 = never)',al_edit:'Edit',al_delete:'Delete',al_delete_key:'Delete the key “{0}” and every app linked with it?',
al_k_active:'Active',al_k_off:'Paused',al_k_expired:'Expired',al_k_pause:'Pause',al_k_resume:'Resume',al_expires:'Expires',al_never:'Never',al_devices:'Devices',al_term:'Terminal',al_yes:'Allowed',al_no:'Blocked',al_strict:'Manual only',al_last:'Last used',al_created:'Created',
al_apps:'Connected apps',al_app_add:'Add app',al_app_empty:'No app is linked yet.',al_app_online:'Online',al_app_offline:'Offline',al_app_pending:'Waiting to link',al_hwid:'HWID',al_hwid_h:'The device id: 32 characters shown on the app’s link screen.',al_app_key:'Key',al_app_dev:'Device',al_app_name:'Name (optional)',al_app_ip:'Last address',al_app_ver:'App version',al_app_del:'Remove app',al_app_del_c:'Remove this app? Its session ends, its terminals close and its place in the key is freed.',
al_ago_n:'now',al_s:'{0}s ago',al_m:'{0}m ago',al_h:'{0}h ago',al_d:'{0}d ago',al_saved:'Saved',al_created_ok:'Key created',al_pick_key:'Pick the key',
e_device_limit:'The key reached its maximum number of devices',e_bad_hwid:'Invalid HWID (32 hex characters)',e_forbidden:'Not allowed'
});
const alAgo=ts=>{if(!ts)return t('al_never');const s=Math.max(0,Math.floor(Date.now()/1000-ts));return s<10?t('al_ago_n'):s<60?t('al_s',s):s<3600?t('al_m',Math.floor(s/60)):s<86400?t('al_h',Math.floor(s/3600)):t('al_d',Math.floor(s/86400))};
const alDate=ts=>ts?new Date(ts*1000).toLocaleString(LANG==='ar'?'ar-u-nu-latn':'en-GB',{dateStyle:'medium',timeStyle:'short'}):t('al_never');
const alDownload=id=>{const a=el('a',{href:'/api/applink/keys/'+id+'/file',download:''});document.body.append(a);a.click();a.remove()};
const AL_CAPS=['write','logs','settings','domain','system','comps','nodes','api','bot','sec','host'];
const AL_REL='https://github.com/tamaa-pro/isile/releases';
async function alLatest(){
try{const r=await fetch('https://api.github.com/repos/tamaa-pro/isile/releases?per_page=30',{headers:{Accept:'application/vnd.github+json'}});
if(!r.ok)throw 0;const list=await r.json();
const rel=list.filter(x=>!x.draft&&!x.prerelease&&String(x.name||'').replace(/[\s_-]/g,'').toLowerCase()==='isilepanel').sort((a,b)=>String(b.published_at).localeCompare(String(a.published_at)))[0];
const a=rel&&(rel.assets||[]).find(x=>/\.apk$/i.test(x.name)&&String(x.browser_download_url).startsWith(AL_REL+'/download/'));
if(!a)throw 0;window.open(a.browser_download_url,'_blank','noopener')}
catch(e){toast(t('al_latest_fail'));window.open(AL_REL+'?q=IsilePanel','_blank','noopener')}}
const alNum=(v,d)=>el('input',{type:'number',min:0,inputmode:'numeric',value:String(v),dir:'ltr'});
function alEnable(){
let hours=0,done=false;
const pw=el('input',{type:'password',autocomplete:'off',dir:'ltr'});
const code=el('input',{inputmode:'numeric',maxlength:8,autocomplete:'off',dir:'ltr'});
const sg=seg([{v:0,l:t('al_dur_0')},{v:1,l:t('al_dur_1')},{v:6,l:t('al_dur_6')},{v:24,l:t('al_dur_24')}],0,v=>{hours=v});
const d=modal(t('al_on_t'),el('div',{class:'form'},el('div',{class:'muted sm'},t('al_on_h')),field(t('al_pw'),pw),field(t('al_code'),code),el('div',{class:'f'},el('span',{},t('al_dur')),sg)),[btn(t('al_enable'),'power-off',async()=>{
try{await api('POST','/api/applink/toggle',{on:true,hours,password:pw.value,code:code.value});done=true;d.close();viewApplink()}catch(e){terr(e)}},'pri')]);
d.addEventListener('close',()=>{if(!done&&PAGE==='applink')viewApplink()})}
function alKeyForm(o){
const label=el('input',{maxlength:40,placeholder:t('al_key_label_ph'),value:o.label||''});
const days=alNum(o.days!==undefined?o.days:0);
const dev=alNum(o.max_dev||1);
let term=!!o.term,strict=!!o.strict;const caps=new Set(o.caps||['write']);
const els=[field(t('al_key_label'),label),field(t('al_key_days'),days),field(t('al_key_dev'),dev),
el('div',{class:'f'},el('div',{class:'kv'},el('span',{},t('al_key_term')),sw(term,v=>{term=v}))),
el('div',{class:'f'},el('div',{class:'kv'},el('span',{},t('al_key_strict')),sw(strict,v=>{strict=v})),el('small',{class:'muted'},t('al_key_strict_h'))),el('div',{class:'f'},el('b',{},t('al_caps')),el('small',{class:'muted'},t('al_caps_h')),...AL_CAPS.map(c=>el('div',{class:'kv'},el('span',{},t('al_cap_'+c)),sw(caps.has(c),v=>{v?caps.add(c):caps.delete(c)}))))];
return{els,get:()=>({label:label.value.trim(),days:parseInt(days.value||'0',10),max_dev:parseInt(dev.value||'1',10),term,strict,caps:[...caps]})}}
function alKeyNew(){
const f=alKeyForm({});
const d=modal(t('al_key_new'),el('div',{class:'form'},...f.els),[btn(t('create'),'plus',async()=>{
try{await api('POST','/api/applink/keys',f.get());d.close();toast(t('al_created_ok'));viewApplink()}catch(e){terr(e)}},'pri')])}
function alKeyEdit(k){
const f=alKeyForm({label:k.label,max_dev:k.max_dev,term:k.term,strict:k.strict,caps:k.caps,days:undefined});
const d=modal(t('al_edit'),el('div',{class:'form'},...f.els.filter((_,i)=>i!==1)),[btn(t('save'),'floppy-disk',async()=>{
const m=f.get();
try{await api('PATCH','/api/applink/keys/'+k.id,{label:m.label,max_dev:m.max_dev,term:m.term,strict:m.strict,caps:m.caps});d.close();toast(t('al_saved'));viewApplink()}catch(e){terr(e)}},'pri')])}
function alKeyRenew(k){
const days=alNum(0);
const d=modal(t('al_renew_t'),el('div',{class:'form'},el('div',{class:'muted sm'},t('al_renew_h')),field(t('al_renew_days'),days)),[btn(t('al_renew'),'rotate',async()=>{
try{await api('POST','/api/applink/keys/'+k.id+'/renew',{days:parseInt(days.value||'0',10)});d.close();toast(t('al_saved'));viewApplink()}catch(e){terr(e)}},'pri')])}
function alKeyDel(k){ask(t('al_delete_key',k.label),t('al_delete'),async()=>{try{await api('DELETE','/api/applink/keys/'+k.id);toast(t('deleted'));viewApplink()}catch(e){terr(e);return false}},{danger:true})}
async function alKeyToggle(k){try{await api('PATCH','/api/applink/keys/'+k.id,{state:k.state==='active'?'off':'active'});viewApplink()}catch(e){terr(e)}}
function alAppAdd(keys){
if(!keys.length){toast(t('al_key_empty'));return}
let kid=keys[0].id;
const hw=el('input',{dir:'ltr',maxlength:32,autocomplete:'off',spellcheck:'false'});
const nm=el('input',{maxlength:40});
const pick=dd(keys.map(k=>({v:k.id,l:k.label})),kid,v=>{kid=v},220);
const d=modal(t('al_app_add'),el('div',{class:'form'},el('div',{class:'f'},el('span',{},t('al_app_key')),pick),field(t('al_hwid'),hw,t('al_hwid_h')),field(t('al_app_name'),nm)),[btn(t('create'),'plus',async()=>{
try{await api('POST','/api/applink/apps',{kid,hwid:hw.value.trim(),name:nm.value.trim()});d.close();toast(t('al_saved'));viewApplink()}catch(e){terr(e)}},'pri')])}
function alAppDel(a){ask(t('al_app_del_c'),t('al_app_del'),async()=>{try{await api('DELETE','/api/applink/apps/'+a.id);toast(t('deleted'));viewApplink()}catch(e){terr(e);return false}},{danger:true})}
function alKeyCard(k){
const st=!k.valid?(k.state==='off'?pill('off',t('al_k_off')):pill('bad',t('al_k_expired'))):pill('ok',t('al_k_active'));
return sec('key',k.label,
el('div',{class:'kv'},el('span',{},'ID'),el('b',{class:'ltr'},k.id)),
el('div',{class:'kv'},el('span',{},t('al_keys')),st),
el('div',{class:'kv'},el('span',{},t('al_expires')),el('b',{},alDate(k.expires))),
el('div',{class:'kv'},el('span',{},t('al_devices')),el('b',{class:'ltr'},k.apps+' / '+k.max_dev+(k.strict?' · '+t('al_strict'):''))),
el('div',{class:'kv'},el('span',{},t('al_term')),k.term?pill('warn',t('al_yes')):pill('off',t('al_no'))),el('div',{class:'kv'},el('span',{},t('al_caps')),el('span',{class:'ltr'},(k.caps||[]).length+' / '+AL_CAPS.length)),
el('div',{class:'kv'},el('span',{},t('al_last')),el('b',{},alAgo(k.last))),
el('div',{class:'row'},btn(t('al_download'),'download',()=>alDownload(k.id),'pri'),btn(t('al_renew'),'rotate',()=>alKeyRenew(k)),btn(t('al_edit'),'pen-to-square',()=>alKeyEdit(k)),btn(k.state==='active'?t('al_k_pause'):t('al_k_resume'),k.state==='active'?'pause':'play',()=>alKeyToggle(k)),btn(t('al_delete'),'trash',()=>alKeyDel(k),'dgr')))}
function alAppCard(a){
const st=a.state==='pending'?pill('warn',t('al_app_pending')):a.online?pill('ok',t('al_app_online')):pill('off',t('al_app_offline'));
return sec('mobile-screen-button',a.name||a.model||'—',
el('div',{class:'kv'},el('span',{},t('al_app_dev')),el('b',{class:'ltr'},[a.model,a.os&&'Android '+a.os].filter(Boolean).join(' · ')||'—')),
el('div',{class:'kv'},el('span',{},t('al_hwid')),el('b',{class:'ltr',style:'cursor:pointer;word-break:break-all',title:t('copy'),onclick:()=>copy(a.hwid)},a.hwid)),
el('div',{class:'kv'},el('span',{},t('al_app_key')),el('b',{},a.key||'—')),
el('div',{class:'kv'},el('span',{},t('al_app_ip')+' · '+t('al_app_ver')),el('span',{class:'ltr'},(a.ip||'—')+' · '+(a.ver||'—'))),
el('div',{class:'kv'},el('span',{},t('al_last')),el('span',{},alAgo(a.last)+' '),st),
el('div',{class:'row'},btn(t('al_app_del'),'trash',()=>alAppDel(a),'dgr')))}
let ALTM=null;
async function viewApplink(){
const v=$('#view');if(!v)return;
const r=await api('GET','/api/applink');
const sub=r.enabled?(r.until?t('al_until',alDate(r.until)):t('al_master_on')):t('al_master_off');
const master=sec('power-off',t('al_master'),
el('div',{class:'kv'},el('span',{},sub),sw(r.enabled,on=>{if(on)alEnable();else{const q=ask(t('al_disable_c'),t('al_disable'),async()=>{try{await api('POST','/api/applink/toggle',{on:false})}catch(e){terr(e);return false}},{danger:true});q.addEventListener('close',()=>{if(PAGE==='applink')viewApplink()})}})),
r.enabled?el('div',{class:'kv'},el('span',{},t('al_terms',r.terms)),el('span',{})):el('div',{class:'hint'},ic('circle-info'),t('al_off_note')),
el('div',{class:'kv'},el('span',{},t('al_url')),el('b',{class:'ltr',style:'word-break:break-all'},r.url)));
const head=el('div',{class:'nd-head'},el('div',{class:'nd-hd'},el('h2',{class:'nd-t'},ic('mobile-screen-button'),t('al_title')),el('div',{class:'nd-h2'},t('al_hint'))),btn(t('al_latest'),'download',alLatest,''));
const kh=el('div',{class:'nd-head nd-gap'},el('div',{class:'nd-hd'},el('h2',{class:'nd-t'},ic('key'),t('al_keys'))),btn(t('al_key_new'),'plus',alKeyNew,'pri'));
const ah=el('div',{class:'nd-head nd-gap'},el('div',{class:'nd-hd'},el('h2',{class:'nd-t'},ic('mobile-screen-button'),t('al_apps'))),btn(t('al_app_add'),'plus',()=>alAppAdd(r.keys),''));
v.replaceChildren(...[head,el('div',{class:'ndgrid'},master),kh,el('div',{class:'ndgrid'},...r.keys.map(alKeyCard)),r.keys.length?null:el('div',{class:'empty'},t('al_key_empty')),ah,el('div',{class:'ndgrid'},...r.apps.map(alAppCard)),r.apps.length?null:el('div',{class:'empty'},t('al_app_empty'))].filter(Boolean));
clearInterval(ALTM);
ALTM=setInterval(()=>{if(PAGE!=='applink'||document.hidden||document.querySelector('dialog[open], .modal'))return;viewApplink().catch(()=>{})},10000)}
