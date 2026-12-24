'use strict';
/* isile 1.11.0: "Servers" page: extra servers (nodes) managed from this panel, and the server picker of the account form.
   Loaded after i18n.js and before app.js (it only uses app.js helpers when a function runs). Backend: nodes.py */
Object.assign(I18N.ar,{
nav_nodes:'الخوادم',nd_title:'الخوادم',nd_hint:'أضف خوادم أخرى وأدرها كلها من هذه اللوحة، ثم اختر الخادم عند إنشاء كل حساب.',
nd_add:'إضافة خادم',nd_main:'هذا الخادم (الرئيسي)',nd_main_t:'الخادم الرئيسي',nd_online:'متصل',nd_offline:'غير متصل',nd_wait:'بانتظار الربط',nd_never:'لم يتصل بعد',
nd_s_ago:'منذ {0} ث',nd_m_ago:'منذ {0} د',nd_h_ago:'منذ {0} س',nd_d_ago:'منذ {0} يوم',
nd_ip:'العنوان',nd_ver:'الإصدار',nd_accounts:'الحسابات',nd_cpu:'المعالج',nd_mem:'الذاكرة',nd_disk:'القرص',nd_up:'مدة التشغيل',nd_month:'استهلاك الشهر',nd_seen:'آخر اتصال',
nd_manage:'إدارة',nd_edit:'تعديل',nd_delete:'حذف',nd_rejoin:'ربط من جديد',nd_empty:'لا توجد خوادم إضافية بعد. اضغط «إضافة خادم» لربط أول خادم.',
nd_name:'اسم الخادم',nd_name_ph:'مثلاً: فرنسا 1',nd_tag:'الوسم (الموقع)',nd_tag_ph:'مثلاً: فرنسا',nd_flag:'العلم',nd_note:'ملاحظة',nd_enabled:'متاح لإنشاء حسابات جديدة',
nd_domain:'نطاق الخادم (اختياري)',nd_domain_h:'نطاق يشير إلى هذا الخادم الجديد للحصول على TLS. اتركه فارغاً لاستخدام العنوان بدون TLS.',
nd_url:'عنوان هذه اللوحة كما يراه الخادم الجديد',nd_url_h:'يتصل الخادم الجديد بهذا العنوان بنفسه، فلا يحتاج منفذاً مفتوحاً. يجب أن يصل إليه من الإنترنت.',
nd_fp:'بصمة الشهادة (لشهادة موقّعة ذاتياً فقط)',nd_fp_h:'SHA-256 للشهادة بصيغة hex. اتركه فارغاً إن كان للوحة شهادة عادية.',
nd_cmd_t:'أمر التثبيت',nd_cmd_h:'نفّذ هذا الأمر كمستخدم root على خادم Ubuntu جديد. يثبّت كل شيء ويربطه بهذه اللوحة ويتحقق من الاتصال تلقائياً. الرمز صالح 24 ساعة ولمرة واحدة.',
nd_cmd_http:'تنبيه: عنوان اللوحة بدون HTTPS، فسيمر سر الربط دون تشفير. الأفضل استخدام عنوان HTTPS.',nd_cmd_wait:'بانتظار أن يتصل الخادم الجديد…',nd_joined:'تم ربط الخادم بنجاح',
nd_created:'أُنشئ الخادم',nd_saved:'تم الحفظ',nd_queued:'أُرسل الأمر وسينفَّذ خلال ثوانٍ',nd_copy:'نسخ الأمر',
nd_restart:'إعادة تشغيل الخادم الفرعي',nd_restart_c:'إعادة تشغيل اللوحة والخدمات على هذا الخادم؟ تنقطع الاتصالات لثوانٍ.',nd_update:'تحديث الخادم الفرعي',nd_update_c:'تحديث هذا الخادم من القناة المختارة؟ تنقطع الاتصالات لثوانٍ.',
nd_stable:'مستقر',nd_latest:'عام',nd_combos:'التركيبات على هذا الخادم',nd_combos_h:'تفعيل تركيبة أو تعطيلها يسري على هذا الخادم وحده.',nd_cmds:'آخر الأوامر',nd_errors:'أخطاء المزامنة الأخيرة',
nd_delete_c:'حذف الخادم «{0}» من اللوحة؟ يبقى ما ثبّتّه عليه (يمكنك إزالته بنفسه)، ويتوقف عن الاتصال بهذه اللوحة.',nd_delete_f:'على هذا الخادم {0} حساب. الحذف يحذفها كلها من اللوحة ومن الخادم. متابعة؟',
nd_rejoin_c:'إنشاء أمر ربط جديد؟ يتوقف الخادم عن العمل مع هذه اللوحة حتى تنفّذ الأمر الجديد عليه.',
nd_na:'غير متاح بعد',nd_save:'حفظ',nd_cmd_state_new:'بالانتظار',nd_cmd_state_sent:'أُرسل',nd_cmd_state_done:'تم',nd_cmd_state_err:'فشل',
f_server:'الخادم',f_server_hint:'الخادم الذي يُنشأ عليه الحساب. التركيبات المتاحة تتبع الخادم المختار.',
e_bad_node:'الخادم غير متاح لإنشاء الحسابات (غير مربوط بعد أو معطّل)',e_node_offline:'الخادم الفرعي غير متصل بهذه اللوحة الآن',e_node_pending:'لم يجهّز الخادم الفرعي بيانات هذا الحساب بعد، حاول بعد لحظات',
e_bad_url:'عنوان اللوحة غير صالح (مثال: https://panel.example.com)',e_bad_domain:'النطاق غير صالح',e_node_has_accounts:'على الخادم حسابات'
});
Object.assign(I18N.en,{
nav_nodes:'Servers',nd_title:'Servers',nd_hint:'Add other servers and manage them all from this panel, then pick the server when you create each account.',
nd_add:'Add server',nd_main:'This server (main)',nd_main_t:'Main server',nd_online:'Online',nd_offline:'Offline',nd_wait:'Waiting to join',nd_never:'Never connected',
nd_s_ago:'{0}s ago',nd_m_ago:'{0}m ago',nd_h_ago:'{0}h ago',nd_d_ago:'{0}d ago',
nd_ip:'Address',nd_ver:'Version',nd_accounts:'Accounts',nd_cpu:'CPU',nd_mem:'Memory',nd_disk:'Disk',nd_up:'Uptime',nd_month:'Month usage',nd_seen:'Last seen',
nd_manage:'Manage',nd_edit:'Edit',nd_delete:'Delete',nd_rejoin:'Join again',nd_empty:'No extra servers yet. Press "Add server" to link the first one.',
nd_name:'Server name',nd_name_ph:'e.g. France 1',nd_tag:'Tag (location)',nd_tag_ph:'e.g. France',nd_flag:'Flag',nd_note:'Note',nd_enabled:'Available for new accounts',
nd_domain:'Server domain (optional)',nd_domain_h:'A domain pointing at the new server, to get TLS. Leave empty to use the address without TLS.',
nd_url:'Address of this panel as the new server sees it',nd_url_h:'The new server connects to this address by itself, so it needs no open port. It must be reachable from the internet.',
nd_fp:'Certificate fingerprint (self-signed certificates only)',nd_fp_h:'SHA-256 of the certificate in hex. Leave empty if the panel has a normal certificate.',
nd_cmd_t:'Install command',nd_cmd_h:'Run this command as root on a fresh Ubuntu server. It installs everything, links it to this panel and verifies the connection by itself. The token works once and for 24 hours.',
nd_cmd_http:'Warning: the panel address has no HTTPS, so the join secret travels unencrypted. Prefer an HTTPS address.',nd_cmd_wait:'Waiting for the new server to connect…',nd_joined:'The server is linked',
nd_created:'Server created',nd_saved:'Saved',nd_queued:'Command sent, it runs within seconds',nd_copy:'Copy command',
nd_restart:'Restart the node',nd_restart_c:'Restart the panel and services on this server? Connections drop for a few seconds.',nd_update:'Update the node',nd_update_c:'Update this server from the chosen channel? Connections drop for a few seconds.',
nd_stable:'Stable',nd_latest:'Public',nd_combos:'Combinations on this server',nd_combos_h:'Switching a combination applies to this server only.',nd_cmds:'Recent commands',nd_errors:'Latest sync errors',
nd_delete_c:'Delete the server "{0}" from the panel? What you installed on it stays (you can remove it yourself) and it stops talking to this panel.',nd_delete_f:'This server has {0} accounts. Deleting removes them all from the panel and from the server. Continue?',
nd_rejoin_c:'Create a new join command? The server stops working with this panel until you run the new command on it.',
nd_na:'Not available yet',nd_save:'Save',nd_cmd_state_new:'Queued',nd_cmd_state_sent:'Sent',nd_cmd_state_done:'Done',nd_cmd_state_err:'Failed',
f_server:'Server',f_server_hint:'The server the account is created on. The available combinations follow the chosen server.',
e_bad_node:'This server cannot take accounts (not linked yet or disabled)',e_node_offline:'The node is not connected to this panel right now',e_node_pending:'The node has not prepared this account yet, try again in a moment',
e_bad_url:'Invalid panel address (example: https://panel.example.com)',e_bad_domain:'Invalid domain',e_node_has_accounts:'The server has accounts'
});
let NODES=[],NMAIN=null;
async function loadNodes(){try{const r=await api('GET','/api/nodes');NODES=r.nodes||[];NMAIN=r.main||null}catch(e){NODES=[];NMAIN=null}}
const nodeLabel=id=>{if(!id){const m=NMAIN||{};return(m.flag?m.flag+' ':'')+(m.tag||m.name||t('nd_main_t'))}const n=NODES.find(x=>x.id===id);return n?(n.flag?n.flag+' ':'')+(n.tag||n.name):id};
const NFLAGS=['🇲🇦','🇫🇷','🇺🇸','🇩🇪','🇳🇱','🇬🇧','🇹🇷','🇸🇦','🇦🇪','🇪🇸','🇮🇹','🇨🇦','🇸🇬','🇯🇵','🇵🇱','🇷🇺'];
const NCL={sshws:'SSH WebSocket',sshssl:'SSH SSL',sshdirect:'SSH Direct',sshudp:'SSH UDP Custom',vless:'VLESS',vmess:'VMess',trojan:'Trojan',sshdns:'SSH VayDNS',vlessdns:'VLESS VayDNS',vmessdns:'VMess VayDNS',trojandns:'Trojan VayDNS',sshslowdns:'SSH SlowDNS'};
const ndAgo=ts=>{if(!ts)return t('nd_never');const s=Math.max(0,Math.floor(Date.now()/1000-ts));return s<60?t('nd_s_ago',s):s<3600?t('nd_m_ago',Math.floor(s/60)):s<86400?t('nd_h_ago',Math.floor(s/3600)):t('nd_d_ago',Math.floor(s/86400))};
const ndUp=s=>{const d=Math.floor(s/86400),h=Math.floor(s%86400/3600);return(d?d+'d ':'')+h+'h'};
const ndPct=(a,b)=>b?Math.round(100*a/b):0;
function ndStats(st,acc){
if(!st)return el('div',{class:'muted sm'},t('nd_na'));
const row=(l,txt,p)=>el('div',{class:'f'},el('div',{class:'kv'},el('span',{},l),el('b',{class:'ltr'},txt)),p===undefined?null:meter(p,p>90?'bad':''));
return el('div',{class:'stack'},row(t('nd_cpu'),st.cpu+'% · '+st.cores,st.cpu),row(t('nd_mem'),bytes(st.mem_used)+' / '+bytes(st.mem_total),ndPct(st.mem_used,st.mem_total)),row(t('nd_disk'),bytes(st.disk_used)+' / '+bytes(st.disk_total),ndPct(st.disk_used,st.disk_total)),row(t('nd_up'),ndUp(st.uptime)),row(t('nd_month'),bytes(st.month_used)),acc===undefined?null:row(t('nd_accounts'),String(acc)))}
function ndFlagField(inp){
return el('div',{class:'stack'},el('div',{class:'tg-add'},inp),el('div',{class:'nd-flags'},...NFLAGS.map(f=>el('button',{type:'button',class:'icon-btn',onclick:()=>{inp.value=f}},f))))}
function ndMetaForm(o,node){
const name=el('input',{maxlength:40,placeholder:t('nd_name_ph'),value:o.name||''});
const tag=el('input',{maxlength:40,placeholder:t('nd_tag_ph'),value:o.tag||''});
const flag=el('input',{maxlength:12,value:o.flag||'',style:'max-width:120px'});
const note=el('input',{maxlength:200,value:o.note||''});
let en=o.enabled!==false;
const enSw=sw(en,v=>{en=v});
const els=[field(t('nd_name'),name),field(t('nd_tag'),tag),el('div',{class:'f'},el('span',{},t('nd_flag')),ndFlagField(flag))];
if(node){els.push(field(t('nd_note'),note));els.push(el('div',{class:'f'},el('div',{class:'kv'},el('span',{},t('nd_enabled')),enSw)))}
return{els,get:()=>({name:name.value.trim(),tag:tag.value.trim(),flag:flag.value.trim(),note:note.value.trim(),enabled:en})}}
function ndCmdDlg(id,r){
const box=el('div',{class:'nd-cmd'},r.command);
const st=el('div',{class:'hint'},ic('spinner','fa-spin'),t('nd_cmd_wait'));
const body=el('div',{class:'stack'},el('div',{class:'muted sm'},t('nd_cmd_h')),box,el('div',{class:'row'},btn(t('nd_copy'),'copy',()=>copy(r.command),'pri')),r.http?el('div',{class:'hint'},ic('triangle-exclamation'),t('nd_cmd_http')):null,st);
const d=modal(t('nd_cmd_t'),body,[],'wide');
const tm=setInterval(async()=>{
if(!box.isConnected){clearInterval(tm);return}
await loadNodes();const n=NODES.find(x=>x.id===id);
if(n&&n.registered&&n.online){clearInterval(tm);toast(t('nd_joined'));d.close();if(PAGE==='nodes')viewNodes()}},3000)}
async function ndAdd(){
const o=ndMetaForm({},true);
const dom=el('input',{dir:'ltr',placeholder:'fr.example.com',autocomplete:'off'});
const url=el('input',{dir:'ltr',value:location.origin,autocomplete:'off'});
const fp=el('input',{dir:'ltr',autocomplete:'off',spellcheck:'false'});
const d=modal(t('nd_add'),el('div',{class:'form'},...o.els.slice(0,4),field(t('nd_domain'),dom,t('nd_domain_h')),field(t('nd_url'),url,t('nd_url_h')),field(t('nd_fp'),fp,t('nd_fp_h'))),[btn(t('create'),'plus',async()=>{
const m=o.get();
try{const r=await api('POST','/api/nodes',{name:m.name,tag:m.tag,flag:m.flag,note:m.note,domain:dom.value.trim(),url:url.value.trim(),fp:fp.value.trim()});d.close();toast(t('nd_created'));ndCmdDlg(r.node.id,r);if(PAGE==='nodes')viewNodes()}catch(e){terr(e)}},'pri')])}
async function ndRejoin(n){
ask(t('nd_rejoin_c'),t('nd_rejoin'),async()=>{
try{const r=await api('POST','/api/nodes/'+n.id+'/token',{url:location.origin,domain:n.domain||''});ndCmdDlg(n.id,r);if(PAGE==='nodes')viewNodes()}catch(e){terr(e);return false}})}
function ndEdit(n){
const isMain=!n;
const o=ndMetaForm(isMain?(NMAIN||{}):n,!isMain);
const d=modal(t('nd_edit'),el('div',{class:'form'},...o.els),[btn(t('nd_save'),'floppy-disk',async()=>{
const m=o.get();
try{await api('PATCH',isMain?'/api/nodes/main':'/api/nodes/'+n.id,isMain?{name:m.name,tag:m.tag,flag:m.flag}:m);d.close();toast(t('nd_saved'));await loadNodes();if(PAGE==='nodes')viewNodes()}catch(e){terr(e)}},'pri')])}
function ndDelete(n){
const go=async force=>{
try{await api('DELETE','/api/nodes/'+n.id,force?{force:true}:undefined);toast(t('deleted'));await loadNodes();if(PAGE==='nodes')viewNodes()}
catch(e){if(e.message==='node_has_accounts'&&!force){ask(t('nd_delete_f',e.detail||n.accounts),t('nd_delete'),()=>go(true),{danger:true});return}terr(e);return false}};
ask(t('nd_delete_c',n.name),t('nd_delete'),()=>go(false),{danger:true})}
async function ndCmd(id,op,body,msg){
try{await api('POST','/api/nodes/'+id+'/cmd',{op,body});toast(msg||t('nd_queued'))}catch(e){terr(e);return false}}
function ndManage(id){
const n=NODES.find(x=>x.id===id);if(!n)return;
const combos=(n.combos||[]);
const list=el('div',{class:'stack'},...combos.map(c=>el('div',{class:'kv'},el('span',{},(NCL[c.p]||c.p)+' · '+(c.m==='tls'?'TLS':c.m==='udp'?'UDP':t('tls_plain'))),c.why==='not_installed'?pill('off',t('nd_na')):sw(!!c.enabled,v=>ndCmd(id,'combo_set',{key:c.k,enabled:v})))));
let ch='stable';
const chSeg=seg([{v:'stable',l:t('nd_stable'),i:'shield-halved'},{v:'latest',l:t('nd_latest'),i:'flask'}],ch,v=>{ch=v});
const cmds=(n.cmds||[]).length?el('div',{class:'stack'},...n.cmds.map(c=>el('div',{class:'kv'},el('span',{class:'ltr'},c.op),pill(c.state==='done'?'ok':c.state==='err'?'bad':'warn',t('nd_cmd_state_'+c.state)+(c.result?' · '+c.result:''))))):null;
const info=el('div',{class:'stack'},
el('div',{class:'kv'},el('span',{},t('nd_ip')),el('b',{class:'ltr'},n.host||n.ip||'—')),
el('div',{class:'kv'},el('span',{},t('nd_ver')),el('b',{class:'ltr'},n.ver||'—')),
el('div',{class:'kv'},el('span',{},t('nd_seen')),el('b',{},ndAgo(n.last))),
ndStats(n.stats,n.accounts));
const body=el('div',{class:'stack'},info,
el('div',{class:'ap-sep'}),
el('div',{class:'f'},el('span',{},t('nd_combos')),el('small',{class:'muted'},t('nd_combos_h')),list),
n.errors&&n.errors.length?el('div',{class:'hint'},ic('triangle-exclamation'),t('nd_errors')+': '+n.errors.join(' | ')):null,
el('div',{class:'ap-sep'}),
el('div',{class:'f'},el('span',{},t('nd_update')),chSeg),
el('div',{class:'row'},btn(t('nd_update'),'arrow-up',()=>ask(t('nd_update_c'),t('nd_update'),()=>ndCmd(id,'update',{channel:ch})),'pri'),btn(t('nd_restart'),'rotate',()=>ask(t('nd_restart_c'),t('nd_restart'),()=>ndCmd(id,'restart',{})))),
cmds?el('div',{class:'f'},el('span',{},t('nd_cmds')),cmds):null);
modal(nodeLabel(id)+' · '+n.name,body,[],'wide')}
function ndCard(n){
const st=!n.registered?pill('warn',t('nd_wait')):n.online?pill('ok',t('nd_online')):pill('bad',t('nd_offline')+' · '+ndAgo(n.last));
const acts=el('div',{class:'row'},
n.registered?btn(t('nd_manage'),'sliders',()=>ndManage(n.id),'pri'):btn(t('nd_cmd_t'),'terminal',()=>ndRejoin(n),'pri'),
btn(t('nd_edit'),'pen-to-square',()=>ndEdit(n)),
n.registered?btn(t('nd_rejoin'),'link',()=>ndRejoin(n)):null,
btn(t('nd_delete'),'trash',()=>ndDelete(n),'dgr'));
return sec('server',nodeLabel(n.id)+(n.tag?' · '+n.name:''),
el('div',{class:'kv'},el('span',{},t('nd_ip')),el('b',{class:'ltr'},n.host||n.ip||'—')),
el('div',{class:'kv'},el('span',{},t('nd_ver')+' · '+t('nd_seen')),el('span',{class:'ltr'},(n.ver||'—')+' · '+ndAgo(n.last))),
el('div',{class:'kv'},el('span',{},t('nd_enabled')),n.enabled?pill('ok','✓'):pill('off','—')),
el('div',{class:'kv'},el('span',{},t('nd_accounts')),el('b',{},String(n.accounts))),
n.registered&&n.stats?ndStats(n.stats):null,
el('div',{class:'kv'},el('span',{},t('c_live')||'—'),st),acts)}
let NDTM=null;
async function viewNodes(){
const v=$('#view');
if(!v)return;
await loadNodes();
let ms=null;try{ms=await api('GET','/api/stats')}catch(e){}
const m=NMAIN||{};
const main=sec('house',nodeLabel('')+' · '+t('nd_main'),
el('div',{class:'kv'},el('span',{},t('nd_ip')),el('b',{class:'ltr'},m.host||'—')),
el('div',{class:'kv'},el('span',{},t('nd_ver')),el('b',{class:'ltr'},m.ver||'—')),
ms?ndStats(ms):null,
el('div',{class:'row'},btn(t('nd_edit'),'pen-to-square',()=>ndEdit(null))));
const tb=el('div',{class:'nd-head'},el('div',{class:'nd-hd'},el('h2',{class:'nd-t'},ic('server'),t('nd_title')),el('div',{class:'nd-h2'},t('nd_hint'))),btn(t('nd_add'),'plus',ndAdd,'pri'));
const cards=NODES.map(ndCard);
v.replaceChildren(tb,el('div',{class:'ndgrid'},main,...cards),NODES.length?null:el('div',{class:'empty'},t('nd_empty')));
clearInterval(NDTM);
NDTM=setInterval(()=>{if(PAGE!=='nodes'||document.hidden||document.querySelector('dialog[open], .modal')){return}viewNodes()},8000)}
