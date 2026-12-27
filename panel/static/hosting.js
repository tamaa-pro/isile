'use strict';
/* isile 1.13.0: "Hosting" page: static sites, Python and PHP projects with files, log, libraries, variables and media. Backend: hosting.py */
Object.assign(I18N.ar,{
nav_hosting:"الاستضافة",
ho_title:"استضافة المشاريع",
ho_hint:"موقع ثابت أو تطبيق Python أو PHP أو بوت تيليجرام يعمل على هذا الخادم برابط خاص. كل مشروع معزول بمستخدم مستقل وحدود موارد.",
ho_off_t:"الاستضافة غير مفعّلة",
ho_off_h:"تشغّل الاستضافة أكواداً يكتبها مديرو اللوحة على هذا الخادم. كل مشروع يعمل بمستخدم نظام مستقل بلا صلاحيات، ولا يصل إلى ملفات اللوحة أو إلى منافذ الخادم المحلية، وله حدود للذاكرة والمعالج. لا يتغير شيء في اتصالات VPN.",
ho_enable:"تفعيل الاستضافة",
ho_enabling:"جارٍ التجهيز…",
ho_disable:"إيقاف الاستضافة",
ho_disable_c:"تتوقف كل المشاريع ويُغلق عنوان /app/. تبقى ملفاتك محفوظة.",
ho_new:"مشروع جديد",
ho_name:"اسم المشروع",
ho_name_h:"أحرف إنجليزية صغيرة وأرقام وشرطة، من 3 إلى 25.",
ho_type:"النوع",
ho_t_static:"موقع ثابت",
ho_t_python:"Python",
ho_t_php:"PHP",
ho_php_missing:"PHP غير مثبّت على الخادم.",
ho_php_install:"تثبيت PHP",
ho_empty:"لا توجد مشاريع بعد.",
ho_manage:"إدارة",
ho_open:"فتح",
ho_url:"الرابط",
ho_running:"يعمل",
ho_stopped:"متوقف",
ho_failed:"فشل",
ho_static:"ثابت",
ho_start:"تشغيل",
ho_stop:"إيقاف",
ho_restart:"إعادة تشغيل",
ho_delete:"حذف المشروع",
ho_delete_c:"اكتب اسم المشروع «{0}» لتأكيد الحذف النهائي لملفاته وبياناته.",
ho_tab_over:"نظرة عامة",
ho_tab_files:"الملفات",
ho_tab_logs:"السجل",
ho_tab_libs:"المكتبات",
ho_tab_env:"المتغيرات",
ho_tab_media:"الوسائط",
ho_mem:"الذاكرة",
ho_used:"المساحة",
ho_restarts:"إعادة التشغيل",
ho_auto:"تشغيل تلقائي مع الخادم",
ho_entry:"ملف البداية",
ho_docroot:"مجلد الموقع",
ho_lim_mem:"حد الذاكرة (MB)",
ho_lim_cpu:"حد المعالج (%)",
ho_save:"حفظ",
ho_saved:"تم الحفظ",
ho_f_new:"ملف جديد",
ho_f_dir:"مجلد جديد",
ho_f_up:"رفع ملف",
ho_f_name:"الاسم",
ho_f_edit:"تحرير",
ho_f_ren:"إعادة تسمية",
ho_f_del:"حذف",
ho_f_unzip:"فك الضغط",
ho_f_del_c:"حذف «{0}» نهائياً؟",
ho_f_empty:"المجلد فارغ.",
ho_f_up_ing:"رفع {0}%…",
ho_f_big:"الملف كبير على المحرر",
ho_f_bin:"ملف ثنائي لا يمكن تحريره هنا",
ho_logs_empty:"لا يوجد سجل بعد.",
ho_refresh:"تحديث",
ho_pkg:"اسم المكتبة",
ho_pkg_h:"مثل requests أو aiogram==3.4.1",
ho_pip_install:"تثبيت",
ho_pip_req:"تثبيت requirements.txt",
ho_pip_un:"إزالة",
ho_pip_busy:"جارٍ التنفيذ…",
ho_pip_list:"المثبّتة",
ho_pip_none:"لم تُثبَّت مكتبات بعد.",
ho_env_h:"تُحفظ القيم مشفّرة الوصول على الخادم ولا تُعرض مرة أخرى. استخدمها للتوكنات (مثل BOT_TOKEN). يتلقاها البرنامج كمتغيرات بيئة بعد إعادة تشغيله.",
ho_env_key:"الاسم (أحرف كبيرة)",
ho_env_val:"القيمة",
ho_env_set:"حفظ",
ho_env_none:"لا متغيرات.",
ho_env_len:"{0} حرفاً",
ho_env_ph:"تعيين",
ho_media_h:"ارفع صورة أو فيديو لتحصل على رابط عام دائم. الصيغ: jpg, png, gif, webp, mp4, webm, mov, mp3, ogg, pdf.",
ho_media_up:"رفع وسائط",
ho_media_none:"لا وسائط بعد.",
ho_note_py:"يستمع تطبيقك على HOST و PORT من المتغيرات، ويُعرض عبر /app/الاسم/. الاتصالات الطويلة (WebSocket) غير مدعومة.",
e_hosting_off:"الاستضافة غير مفعّلة",
e_exists:"الاسم مستخدم",
e_too_many_projects:"بلغت الحد الأقصى من المشاريع",
e_php_missing:"PHP غير مثبّت",
e_start_failed:"تعذر التشغيل، راجع السجل",
e_quota_full:"امتلأت مساحة المشروع",
e_too_big:"الملف كبير",
e_bad_path:"مسار غير صالح",
e_offset:"انقطع الرفع، أعد المحاولة",
e_bad_zip:"ملف zip غير صالح",
e_zip_too_big:"الأرشيف كبير",
e_binary_file:"ملف ثنائي",
e_too_many:"بلغت الحد الأقصى",
e_busy:"عملية أخرى قيد التنفيذ",
e_php_failed:"فشل تثبيت PHP",
e_firewall_failed:"تعذر تجهيز قواعد الجدار الناري",
e_nginx_failed:"تعذر تحديث إعدادات nginx",
e_disk_full:"القرص ممتلئ"
});
Object.assign(I18N.en,{
nav_hosting:"Hosting",
ho_title:"Project hosting",
ho_hint:"A static site, a Python app, PHP or a Telegram bot running on this server with its own address. Every project is isolated by its own user and resource limits.",
ho_off_t:"Hosting is off",
ho_off_h:"Hosting runs code that panel admins write, on this server. Each project runs as its own unprivileged system user, cannot reach the panel files or the server's local ports, and has memory and CPU limits. Nothing changes in the VPN connections.",
ho_enable:"Turn hosting on",
ho_enabling:"Setting up…",
ho_disable:"Turn hosting off",
ho_disable_c:"All projects stop and the /app/ address closes. Your files stay.",
ho_new:"New project",
ho_name:"Project name",
ho_name_h:"Lowercase letters, digits and dashes, 3 to 25.",
ho_type:"Type",
ho_t_static:"Static site",
ho_t_python:"Python",
ho_t_php:"PHP",
ho_php_missing:"PHP is not installed on the server.",
ho_php_install:"Install PHP",
ho_empty:"No projects yet.",
ho_manage:"Manage",
ho_open:"Open",
ho_url:"Address",
ho_running:"Running",
ho_stopped:"Stopped",
ho_failed:"Failed",
ho_static:"Static",
ho_start:"Start",
ho_stop:"Stop",
ho_restart:"Restart",
ho_delete:"Delete project",
ho_delete_c:"Type the project name “{0}” to delete its files and data for good.",
ho_tab_over:"Overview",
ho_tab_files:"Files",
ho_tab_logs:"Log",
ho_tab_libs:"Libraries",
ho_tab_env:"Variables",
ho_tab_media:"Media",
ho_mem:"Memory",
ho_used:"Space",
ho_restarts:"Restarts",
ho_auto:"Start automatically with the server",
ho_entry:"Start file",
ho_docroot:"Site folder",
ho_lim_mem:"Memory limit (MB)",
ho_lim_cpu:"CPU limit (%)",
ho_save:"Save",
ho_saved:"Saved",
ho_f_new:"New file",
ho_f_dir:"New folder",
ho_f_up:"Upload file",
ho_f_name:"Name",
ho_f_edit:"Edit",
ho_f_ren:"Rename",
ho_f_del:"Delete",
ho_f_unzip:"Extract",
ho_f_del_c:"Delete “{0}” for good?",
ho_f_empty:"This folder is empty.",
ho_f_up_ing:"Uploading {0}%…",
ho_f_big:"The file is too big for the editor",
ho_f_bin:"A binary file cannot be edited here",
ho_logs_empty:"No log yet.",
ho_refresh:"Refresh",
ho_pkg:"Package name",
ho_pkg_h:"Like requests or aiogram==3.4.1",
ho_pip_install:"Install",
ho_pip_req:"Install requirements.txt",
ho_pip_un:"Remove",
ho_pip_busy:"Working…",
ho_pip_list:"Installed",
ho_pip_none:"No libraries installed yet.",
ho_env_h:"Values are stored root-only on the server and never shown again. Use them for tokens (like BOT_TOKEN). The program receives them as environment variables after a restart.",
ho_env_key:"Name (capitals)",
ho_env_val:"Value",
ho_env_set:"Save",
ho_env_none:"No variables.",
ho_env_len:"{0} characters",
ho_env_ph:"Set",
ho_media_h:"Upload a picture or video to get a permanent public link. Formats: jpg, png, gif, webp, mp4, webm, mov, mp3, ogg, pdf.",
ho_media_up:"Upload media",
ho_media_none:"No media yet.",
ho_note_py:"Your app listens on HOST and PORT from the environment and is shown at /app/name/. Long connections (WebSocket) are not supported.",
e_hosting_off:"Hosting is off",
e_exists:"The name is taken",
e_too_many_projects:"Project limit reached",
e_php_missing:"PHP is not installed",
e_start_failed:"Could not start, see the log",
e_quota_full:"The project space is full",
e_too_big:"The file is too big",
e_bad_path:"Invalid path",
e_offset:"The upload was interrupted, try again",
e_bad_zip:"Invalid zip file",
e_zip_too_big:"The archive is too big",
e_binary_file:"Binary file",
e_too_many:"Limit reached",
e_busy:"Another operation is running",
e_php_failed:"PHP installation failed",
e_firewall_failed:"Could not set up the firewall rules",
e_nginx_failed:"Could not update the nginx settings",
e_disk_full:"The disk is full"
});
const HO=(m,p,b)=>api(m,'/api/hosting'+p,b);
const hoQ=s=>encodeURIComponent(s);
const hoFmtB=n=>bytes(n||0);
let HOTM=null;
function hoPill(p){if(p.type==='static')return pill('ok',t('ho_static'));if(p.state==='active')return pill('ok',t('ho_running'));if(p.state==='failed')return pill('warn',t('ho_failed'));return pill('off',t('ho_stopped'))}
function hoOff(r){
const b=btn(t('ho_enable'),'power-off',async()=>{try{await HO('POST','/enable');hoWait()}catch(e){terr(e)}},'pri');
return el('div',{class:'ndgrid'},sec('cloud',t('ho_off_t'),el('div',{class:'hint'},ic('circle-info'),t('ho_off_h')),b))}
function hoWait(){
const v=$('#view');if(!v)return;
const box=el('div',{class:'empty'},ic('spinner'),' ',t('ho_enabling'));v.replaceChildren(box);
const poll=async()=>{if(PAGE!=='hosting')return;try{const r=await HO('GET','');if(r.setup.state==='busy'){setTimeout(poll,1500);return}if(r.setup.state==='error'){toast(tx('e_'+r.setup.log)!=='e_'+r.setup.log?tx('e_'+r.setup.log):r.setup.log)}viewHosting()}catch(e){terr(e)}};
setTimeout(poll,1200)}
function hoNew(r){
const name=el('input',{maxlength:25,placeholder:'my-project',dir:'ltr',autocapitalize:'none'});
let type='static';
const opts=[{v:'static',l:t('ho_t_static')},{v:'python',l:t('ho_t_python')}];
if(r.php)opts.push({v:'php',l:t('ho_t_php')});
const sg=seg(opts,type,v=>{type=v});
const d=modal(t('ho_new'),el('div',{class:'form'},field(t('ho_name'),name,t('ho_name_h')),el('div',{class:'f'},el('span',{},t('ho_type')),sg),r.php?null:el('div',{class:'hint'},ic('circle-info'),t('ho_php_missing'))),
[btn(t('create'),'plus',async()=>{try{await HO('POST','/projects',{name:name.value.trim().toLowerCase(),type});d.close();viewHosting()}catch(e){terr(e)}},'pri')])}
function hoCard(p,r){
const act=(op)=>async()=>{try{await HO('POST','/projects/'+p.name+'/action',{op});viewHosting()}catch(e){terr(e)}};
const bar=el('div',{class:'btns'});
if(p.type!=='static')bar.append(p.state==='active'?btn(t('ho_stop'),'stop',act('stop'),''):btn(t('ho_start'),'play',act('start'),'pri'),btn(t('ho_restart'),'rotate',act('restart'),''));
bar.append(btn(t('ho_manage'),'sliders',()=>hoManage(p.name),'pri'));
return el('div',{class:'card nd'},
el('div',{class:'nd-top'},el('b',{},p.name),el('span',{class:'ltr muted'},' '+t('ho_t_'+p.type)),hoPill(p)),
el('div',{class:'kv'},el('span',{},t('ho_url')),el('a',{class:'ltr',href:p.url,target:'_blank',rel:'noopener noreferrer',style:'word-break:break-all'},p.url)),
p.type!=='static'?el('div',{class:'kv'},el('span',{},t('ho_mem')),el('b',{class:'ltr'},hoFmtB(p.mem)+' / '+p.mem_limit+' MB')):null,bar)}
async function viewHosting(){
const v=$('#view');if(!v)return;
const r=await HO('GET','');
if(!r.on){clearInterval(HOTM);v.replaceChildren(el('div',{class:'nd-head'},el('div',{class:'nd-hd'},el('h2',{class:'nd-t'},ic('cloud'),t('ho_title')),el('div',{class:'nd-h2'},t('ho_hint')))),hoOff(r));if(r.setup.state==='busy')hoWait();return}
const head=el('div',{class:'nd-head'},el('div',{class:'nd-hd'},el('h2',{class:'nd-t'},ic('cloud'),t('ho_title')),el('div',{class:'nd-h2'},t('ho_hint'))),btn(t('ho_new'),'plus',()=>hoNew(r),'pri'));
const extra=[];
if(!r.php)extra.push(el('div',{class:'hint'},ic('circle-info'),t('ho_php_missing')+' ',btn(t('ho_php_install'),'download',async()=>{try{await HO('POST','/php');hoWait()}catch(e){terr(e)}},'')));
const off=btn(t('ho_disable'),'power-off',()=>ask(t('ho_disable_c'),t('ho_disable'),async()=>{try{await HO('POST','/disable',{confirm:'yes'});hoWait()}catch(e){terr(e);return false}},{danger:true}),'');
v.replaceChildren(head,...extra,r.projects.length?el('div',{class:'ndgrid'},...r.projects.map(p=>hoCard(p,r))):el('div',{class:'empty'},t('ho_empty')),el('div',{class:'btns',style:'margin-top:18px'},off));
clearInterval(HOTM);
HOTM=setInterval(()=>{if(PAGE!=='hosting'||document.hidden||document.querySelector('dialog[open]'))return;viewHosting().catch(()=>{})},8000)}
// ---------------------------------------------------------------- one project
async function hoManage(name){
let tab='over',p=await HO('GET','/projects/'+name);
const body=el('div',{class:'form'});
const tabs=[{v:'over',l:t('ho_tab_over')},{v:'files',l:t('ho_tab_files')},{v:'logs',l:t('ho_tab_logs')}];
if(p.type==='python')tabs.push({v:'libs',l:t('ho_tab_libs')});
if(p.type!=='static')tabs.push({v:'env',l:t('ho_tab_env')});
tabs.push({v:'media',l:t('ho_tab_media')});
const render=async()=>{body.replaceChildren();try{
if(tab==='over')hoOver(body,p,async()=>{p=await HO('GET','/projects/'+name);render()},d);
else if(tab==='files')await hoFiles(body,p,'');
else if(tab==='logs')await hoLogs(body,p);
else if(tab==='libs')await hoLibs(body,p);
else if(tab==='env')hoEnv(body,p,async()=>{p=await HO('GET','/projects/'+name);render()});
else await hoMedia(body,p)}catch(e){terr(e)}};
const sg=seg(tabs,tab,v=>{tab=v;render()});
const d=modal(p.name,el('div',{},sg,body),[],'wide');
d.addEventListener('close',()=>{if(PAGE==='hosting')viewHosting().catch(()=>{})});
render()}
function hoOver(box,p,reload,dlg){
const entry=p.type==='python'?el('input',{value:p.entry,dir:'ltr',maxlength:100}):p.type==='php'?el('input',{value:p.docroot,dir:'ltr',maxlength:100}):null;
const mem=el('input',{type:'number',min:64,max:1024,value:p.mem_limit,dir:'ltr'});
const cpu=el('input',{type:'number',min:10,max:100,value:p.cpu_limit,dir:'ltr'});
let auto=p.auto;
box.append(el('div',{class:'kv'},el('span',{},t('ho_url')),el('b',{class:'ltr',style:'word-break:break-all'},p.url)),
el('div',{class:'kv'},el('span',{},t('ho_used')),el('b',{class:'ltr'},hoFmtB(p.used))),
p.type!=='static'?el('div',{class:'kv'},el('span',{},t('ho_mem')),el('b',{class:'ltr'},hoFmtB(p.mem)+' / '+p.mem_limit+' MB')):null,
p.type!=='static'?el('div',{class:'kv'},el('span',{},t('ho_restarts')),el('b',{class:'ltr'},String(p.restarts))):null,
p.type==='python'?el('div',{class:'hint'},ic('circle-info'),t('ho_note_py')):null,
entry?field(p.type==='python'?t('ho_entry'):t('ho_docroot'),entry):null,
p.type!=='static'?field(t('ho_lim_mem'),mem):null,p.type!=='static'?field(t('ho_lim_cpu'),cpu):null,
p.type!=='static'?el('div',{class:'f'},el('div',{class:'kv'},el('span',{},t('ho_auto')),sw(auto,v=>{auto=v}))):null,
el('div',{class:'btns'},btn(t('ho_save'),'floppy-disk',async()=>{try{const b={auto};if(p.type==='python')b.entry=entry.value.trim();if(p.type==='php')b.docroot=entry.value.trim();if(p.type!=='static'){b.mem=parseInt(mem.value,10);b.cpu=parseInt(cpu.value,10)}await HO('PATCH','/projects/'+p.name,b);toast(t('ho_saved'));reload()}catch(e){terr(e)}},'pri'),
btn(t('ho_open'),'arrow-up-right-from-square',()=>window.open(p.url,'_blank','noopener,noreferrer'),''),
btn(t('ho_delete'),'trash',()=>{const c=el('input',{dir:'ltr',autocapitalize:'none'});const q=modal(t('ho_delete'),el('div',{class:'form'},el('div',{class:'muted sm'},t('ho_delete_c',p.name)),c),[btn(t('ho_delete'),'trash',async()=>{try{await HO('DELETE','/projects/'+p.name,{confirm:c.value.trim()});q.close();dlg.close();viewHosting()}catch(e){terr(e)}},'dng')])},'dng')))}
async function hoLogs(box,p){
if(p.type==='static'){box.append(el('div',{class:'empty'},t('ho_logs_empty')));return}
const r=await HO('GET','/projects/'+p.name+'/logs?n=300');
const pre=el('pre',{class:'ltr',style:'max-height:50vh;overflow:auto;white-space:pre-wrap;word-break:break-word;font-size:12px;background:var(--bg2,#0003);padding:10px;border-radius:12px'},r.text||t('ho_logs_empty'));
box.append(btn(t('ho_refresh'),'rotate',async()=>{box.replaceChildren();await hoLogs(box,p)},''),pre);pre.scrollTop=pre.scrollHeight}
// files
async function hoFiles(box,p,path){
const r=await HO('GET','/projects/'+p.name+'/files?path='+hoQ(path));
const up=parentOf(path);
const go=pth=>{box.replaceChildren();hoFiles(box,p,pth).catch(terr)};
const crumb=el('div',{class:'kv'},el('b',{class:'ltr'},'/'+path),path?btn('..','arrow-up',()=>go(up),''):el('span',{}));
const bar=el('div',{class:'btns'},btn(t('ho_f_new'),'file',()=>hoName(t('ho_f_new'),'',async n=>{await HO('PUT','/projects/'+p.name+'/file',{path:join(path,n),content:''});go(path)}),''),
btn(t('ho_f_dir'),'folder-plus',()=>hoName(t('ho_f_dir'),'',async n=>{await HO('POST','/projects/'+p.name+'/mkdir',{path:join(path,n)});go(path)}),''),
btn(t('ho_f_up'),'upload',()=>{const i=el('input',{type:'file',multiple:true});i.onchange=async()=>{for(const f of i.files){try{await hoUpload(p.name,join(path,f.name),f,pc=>toast(t('ho_f_up_ing',pc)))}catch(e){terr(e);break}}go(path)};i.click()},''));
const list=el('div',{class:'ndgrid'});
if(!r.items.length)list.append(el('div',{class:'empty'},t('ho_f_empty')));
for(const it of r.items){
const row=el('div',{class:'kv'},it.kind==='dir'?el('a',{href:'javascript:void 0',class:'ltr',onclick:()=>go(join(path,it.name))},ic('folder'),' '+it.name):el('span',{class:'ltr'},ic(it.kind==='link'?'link':'file'),' '+it.name+(it.kind==='file'?'  ·  '+hoFmtB(it.size):'')));
const a=el('div',{class:'btns'});
if(it.kind==='file')a.append(btn('','pen',async()=>{try{const f=await HO('GET','/projects/'+p.name+'/file?path='+hoQ(join(path,it.name)));hoEdit(p,join(path,it.name),f.content)}catch(e){terr(e)}},''));
if(it.kind==='file'&&/\.zip$/i.test(it.name))a.append(btn('','file-zipper',async()=>{try{await HO('POST','/projects/'+p.name+'/unzip',{path:join(path,it.name)});go(path)}catch(e){terr(e)}},''));
if(it.kind!=='link')a.append(btn('','i-cursor',()=>hoName(t('ho_f_ren'),it.name,async n=>{await HO('POST','/projects/'+p.name+'/rename',{path:join(path,it.name),to:join(path,n)});go(path)}),''));
a.append(btn('','trash',()=>ask(t('ho_f_del_c',it.name),t('ho_f_del'),async()=>{try{await HO('POST','/projects/'+p.name+'/remove',{path:join(path,it.name)});go(path)}catch(e){terr(e);return false}},{danger:true}),'dng'));
list.append(el('div',{class:'card nd'},row,a))}
box.append(crumb,bar,list)}
const join=(a,b)=>a?a+'/'+b:b;
const parentOf=p=>p.split('/').slice(0,-1).join('/');
function hoName(title,val,fn){const i=el('input',{value:val,dir:'ltr',maxlength:120,autocapitalize:'none'});const d=modal(title,el('div',{class:'form'},field(t('ho_f_name'),i)),[btn(t('save'),'floppy-disk',async()=>{try{await fn(i.value.trim());d.close()}catch(e){terr(e)}},'pri')])}
function hoEdit(p,path,content){
const ta=el('textarea',{dir:'ltr',spellcheck:false,style:'width:100%;min-height:50vh;font-family:ui-monospace,monospace;font-size:13px;tab-size:4'});ta.value=content;
const d=modal(path,ta,[btn(t('save'),'floppy-disk',async()=>{try{await HO('PUT','/projects/'+p.name+'/file',{path,content:ta.value});toast(t('ho_saved'));d.close()}catch(e){terr(e)}},'pri')],'wide')}
async function hoUpload(name,path,file,onp,kind,ext){
const CH=24*1024;let off=0,id='';
const b64=u8=>{let s='';for(let i=0;i<u8.length;i+=8192)s+=String.fromCharCode.apply(null,u8.subarray(i,i+8192));return btoa(s)};
let out=null;
do{const end=Math.min(off+CH,file.size);const u8=new Uint8Array(await file.slice(off,end).arrayBuffer());const fin=end>=file.size;
const body=kind==='media'?{ext,id,offset:off,data:b64(u8),final:fin}:{path,offset:off,data:b64(u8),final:fin};
out=await HO('POST','/projects/'+name+(kind==='media'?'/media':'/upload'),body);if(out.id)id=out.id;off=end;if(onp)onp(Math.floor(off*100/Math.max(1,file.size)))}while(off<file.size);
if(file.size===0){out=await HO('POST','/projects/'+name+(kind==='media'?'/media':'/upload'),kind==='media'?{ext,offset:0,data:'',final:true}:{path,offset:0,data:'',final:true})}
return out}
// libraries
async function hoLibs(box,p){
const r=await HO('GET','/projects/'+p.name+'/pip?list=1');
const pkg=el('input',{dir:'ltr',maxlength:80,placeholder:'requests',autocapitalize:'none'});
const run=async(op,arg)=>{try{await HO('POST','/projects/'+p.name+'/pip',{op,pkg:arg});hoLibPoll(box,p)}catch(e){terr(e)}};
box.append(field(t('ho_pkg'),pkg,t('ho_pkg_h')),el('div',{class:'btns'},btn(t('ho_pip_install'),'download',()=>run('install',pkg.value.trim()),'pri'),btn(t('ho_pip_req'),'list',()=>run('requirements',''),'')));
if(r.job)box.append(el('div',{class:'hint'},ic(r.job.state==='busy'?'spinner':'circle-info'),r.job.state==='busy'?t('ho_pip_busy'):'',el('pre',{class:'ltr',style:'white-space:pre-wrap;max-height:30vh;overflow:auto;font-size:12px'},r.job.log||'')));
box.append(el('b',{},t('ho_pip_list')));
if(!r.libs.length)box.append(el('div',{class:'empty'},t('ho_pip_none')));
for(const l of r.libs)box.append(el('div',{class:'kv'},el('span',{class:'ltr'},l.name+' '+l.version),btn('','trash',()=>run('uninstall',l.name),'dng')));
if(r.job&&r.job.state==='busy')hoLibPoll(box,p)}
function hoLibPoll(box,p){setTimeout(async()=>{if(!box.isConnected)return;box.replaceChildren();try{await hoLibs(box,p)}catch(e){terr(e)}},2500)}
// variables
function hoEnv(box,p,reload){
box.append(el('div',{class:'hint'},ic('circle-info'),t('ho_env_h')));
if(!p.env.length)box.append(el('div',{class:'empty'},t('ho_env_none')));
for(const e of p.env)box.append(el('div',{class:'kv'},el('b',{class:'ltr'},e.k),el('span',{class:'muted'},t('ho_env_len',e.len)),btn('','pen',()=>hoEnvSet(p,e.k,reload),''),btn('','trash',async()=>{try{await HO('POST','/projects/'+p.name+'/env/delete',{key:e.k});reload()}catch(x){terr(x)}},'dng')));
box.append(el('div',{class:'btns'},btn(t('ho_env_ph'),'plus',()=>hoEnvSet(p,'',reload),'pri')))}
function hoEnvSet(p,key,reload){
const k=el('input',{value:key,dir:'ltr',maxlength:40,autocapitalize:'characters',readonly:!!key});
const val=el('input',{type:'password',dir:'ltr',maxlength:4096,autocomplete:'off'});
const d=modal(t('ho_tab_env'),el('div',{class:'form'},field(t('ho_env_key'),k),field(t('ho_env_val'),val)),[btn(t('ho_env_set'),'floppy-disk',async()=>{try{await HO('POST','/projects/'+p.name+'/env',{key:k.value.trim().toUpperCase(),value:val.value});d.close();reload()}catch(e){terr(e)}},'pri')])}
// media
async function hoMedia(box,p){
const r=await HO('GET','/projects/'+p.name+'/media');
box.append(el('div',{class:'hint'},ic('circle-info'),t('ho_media_h')),el('div',{class:'btns'},btn(t('ho_media_up'),'upload',()=>{const i=el('input',{type:'file',accept:'image/*,video/*,audio/*,application/pdf'});i.onchange=async()=>{const f=i.files[0];if(!f)return;const ext=(f.name.split('.').pop()||'').toLowerCase();try{const o=await hoUpload(p.name,'',f,pc=>toast(t('ho_f_up_ing',pc)),'media',ext);if(o&&o.url)copy(o.url)}catch(e){terr(e)}box.replaceChildren();hoMedia(box,p)};i.click()},'pri')));
if(!r.items.length)box.append(el('div',{class:'empty'},t('ho_media_none')));
for(const m of r.items)box.append(el('div',{class:'card nd'},el('div',{class:'kv'},el('span',{class:'ltr',style:'word-break:break-all'},m.name+'  ·  '+hoFmtB(m.size))),el('div',{class:'btns'},btn('','copy',()=>copy(m.url),''),btn('','arrow-up-right-from-square',()=>window.open(m.url,'_blank','noopener,noreferrer'),''),btn('','trash',async()=>{try{await HO('POST','/projects/'+p.name+'/media/delete',{name:m.name});box.replaceChildren();hoMedia(box,p)}catch(e){terr(e)}},'dng'))))}
