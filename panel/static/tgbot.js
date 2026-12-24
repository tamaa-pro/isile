'use strict';
/* isile 1.10.8: "Telegram bot" page of the panel (the option above API). Loaded after i18n.js and before app.js;
   it only uses the helpers of app.js when a function runs. Backend: tgbot.py (/api/tgbot...) */
Object.assign(I18N.ar,{
tg_lim_t:'القيود',tg_lim_days:'أعلى مدة للحساب (بالأيام)',tg_lim_gb:'أعلى حصة للحساب (GB)',tg_lim_h:'0 = بلا حد. عند وضع حد لا يُسمح للمشرف بإنشاء حساب بلا انتهاء أو بلا حصة.',tg_lim_cap:'عدد الحسابات التي يمكنه إنشاؤها',tg_lim_cap_h:'0 = بلا حد. الأسبوعي = آخر 7 أيام والشهري = آخر 30 يوماً، والحسابات المحذوفة تُحتسب.',tg_per_week:'أسبوعياً',tg_per_month:'شهرياً',tg_per_total:'دائماً',tg_lim_own:'يتحكم بحساباته فقط',tg_lim_own_h:'لا يرى المشرف ولا يعدّل ولا يحذف إلا الحسابات التي أنشأها بنفسه.',tg_lim_used:'أنشأ حتى الآن: أسبوعياً {0} · شهرياً {1} · دائماً {2}',tg_limited:'عليه قيود',tg_role:'الدور',tg_role_owner:'مالك',tg_role_sub:'مشرف فرعي',tg_perms:'الصلاحيات',tg_perm_t:'صلاحيات {0}',tg_role_owner_hint:'المالك يملك كل الصلاحيات ولا تُحدَّد له.',tg_perm_all:'تفعيل الكل',tg_perm_none:'إيقاف الكل',tg_perm_def:'الافتراضي',tg_perm_hint:'الأقسام الحساسة (البروتوكولات وAPI والإعدادات والنظام والسجلات) مُطفأة افتراضياً للمشرف الفرعي. التغيير يسري على البوت فوراً. هذه الصلاحيات خاصة بالبوت، أما الدخول إلى هذه اللوحة فللمالك وحده.',tg_perm_count:'{0} من {1}',tg_add_role:'الدور عند الإضافة',pm_stats_view:'عرض إحصائيات الخادم',pm_acc_view:'عرض الحسابات ومراقبتها (القوائم والبحث والمتصلون)',pm_acc_create:'إنشاء حسابات',pm_acc_toggle:'تفعيل الحسابات وتعطيلها',pm_acc_renew:'تجديد الحسابات وتمديدها',pm_acc_quota:'تعديل الحصة وحد المتصلين',pm_acc_reset:'تصفير الاستهلاك',pm_acc_monthly:'التصفير الشهري التلقائي',pm_acc_regen:'توليد كلمة مرور أو UUID جديد',pm_acc_info:'عرض بيانات الاتصال',pm_acc_note:'تعديل الملاحظات',pm_acc_delete:'حذف الحسابات',pm_node_view:'عرض الخوادم واختيار الخادم عند إنشاء الحساب',pg_node:'الخوادم',pm_proto_view:'عرض البروتوكولات والتركيبات',pm_proto_toggle:'تفعيل التركيبات وتعطيلها',pm_api_view:'عرض روابط API والاشتراك',pm_api_switch:'تشغيل API والاشتراك وإيقافهما',pm_api_create:'إضافة روابط API',pm_api_edit:'تعديل الرابط (الاسم والحالة والبنية)',pm_api_security:'تشفير الرابط وكلمة مروره وتجديده',pm_api_delete:'حذف روابط API',pm_set_view:'عرض إعدادات اللوحة',pm_set_cap:'السقف الشهري وأساسه',pm_set_conn:'طريقة عدّ المتصلين',pm_set_public:'الصفحة العامة للحساب',pm_set_banner:'رسالة ترحيب SSH',pm_sys_view:'عرض قسم النظام والإصدارات',pm_sys_restart:'إعادة تشغيل اللوحة',pm_sys_update:'تحديث اللوحة',pm_logs_view:'عرض السجلات',pg_stats:'الإحصائيات',pg_acc:'الحسابات',pg_proto:'البروتوكولات',pg_api:'API والاشتراك',pg_set:'إعدادات اللوحة',pg_sys:'النظام',pg_logs:'السجلات',
nav_bot:'بوت تيليجرام',
tg_title:'بوت إدارة تيليجرام',
tg_desc:'يتيح لك مراقبة الخادم وإدارة الحسابات وبعض إعدادات اللوحة من تيليجرام. لا يستجيب البوت إلا للحسابات التي تضيفها هنا ويتجاهل أي شخص آخر.',
tg_on:'تفعيل البوت',tg_on_hint:'عند التفعيل للمرة الأولى تُطلب منك بيانات الربط من BotFather.',
tg_steps:'1) افتح @BotFather في تيليجرام.  2) أرسل /newbot واختر اسماً ومعرّفاً للبوت.  3) انسخ التوكين الذي يعطيك إياه والصقه أدناه.',
tg_token:'توكين البوت',tg_token_hint:'سرّي: من يملكه يتحكم بالبوت. يُحفظ على الخادم ولا يُعرض بعد الربط.',
tg_link:'ربط البوت',tg_linked:'تم ربط البوت وتفعيله',tg_show:'إظهار / إخفاء',
tg_status:'الحالة',tg_st_ok:'يعمل',tg_st_wait:'جارٍ الاتصال…',tg_st_net:'تعذّر وصول الخادم إلى تيليجرام',tg_st_token:'التوكين مرفوض، أعد الربط',tg_st_other:'خطأ في الاتصال',
tg_bot:'البوت',tg_open:'فتح البوت',tg_unlink:'فصل البوت',tg_unlink_confirm:'فصل البوت وحذف التوكين من الخادم؟ يتوقف البوت فوراً وتحتاج إلى توكين لربطه من جديد.',
tg_off_info:'البوت مربوط ومتوقف حالياً. فعّله ليعمل بإعداداتك المحفوظة.',
tg_admins:'حسابات المشرفين',tg_admins_hint:'أدخل معرّفات @ لحسابات تيليجرام المسموح لها بفتح واجهة الإدارة؛ كل من عداها يُتجاهل تماماً ولا يردّ عليه البوت. المالك يملك كل الصلاحيات، أما المشرف الفرعي فتحدد له صلاحياته من زر الصلاحيات. على المشرف أن يبدأ المحادثة مع البوت بنفسه أولاً.',
tg_add:'إضافة',tg_remove:'إزالة',tg_no_admin:'لا يوجد مشرفون بعد، فلن يستجيب البوت لأحد حتى تضيف حساباً.',
tg_pw:'كلمة مرور أولية',tg_pw_hint:'تُطلب من المشرف عند فتح البوت حتى لو كان حسابه مدرجاً، وبعد إدخالها يبقى داخلاً للمدة المحددة. من غير المشرفين لا يُقبل شيء أصلاً.',
tg_pw_ph:'4 إلى 64 رمزاً (حروف إنجليزية وأرقام ورموز بلا مسافات)',tg_pw_ph_set:'اكتب كلمة مرور جديدة لتغيير الحالية',tg_pw_save:'حفظ كلمة المرور',tg_pw_saved:'تم حفظ كلمة المرور',
tg_ttl:'مدة بقاء الدخول',tg_t1:'ساعة',tg_t12:'12 ساعة',tg_t24:'يوم',tg_t7:'7 أيام',
tg_caps:'يتيح البوت: إحصائيات الخادم، وإنشاء الحسابات وتعديلها ومراقبتها، وإعدادات API والاشتراك، وتفعيل التركيبات وتعطيلها، والسقف الشهري، وتحديث اللوحة وإعادة تشغيلها. أما إعادة الضبط والحذف والأمان وإعدادات المظهر فمن اللوحة فقط.',
e_bot_token:'توكين غير صالح، انسخه كاملاً من BotFather',e_bot_unreachable:'تعذّر وصول الخادم إلى تيليجرام. تحقق من اتصال الخادم بالإنترنت ومن أن تيليجرام غير محجوب',
e_bot_admin:'معرّف غير صالح: 5 إلى 32 حرفاً إنجليزياً وأرقاماً و _ ويبدأ بحرف',e_bot_pw:'كلمة المرور: 4 إلى 64 رمزاً بلا مسافات',e_bot_pw_needed:'اكتب كلمة المرور أولاً',e_bot_not_linked:'اربط البوت أولاً'
});
Object.assign(I18N.en,{
tg_lim_t:'Limits',tg_lim_days:'Longest validity of an account (days)',tg_lim_gb:'Biggest quota of an account (GB)',tg_lim_h:'0 = no limit. With a limit set the admin cannot create an account without expiry or without quota.',tg_lim_cap:'Accounts he may create',tg_lim_cap_h:'0 = no limit. Weekly = the last 7 days, monthly = the last 30 days; deleted accounts still count.',tg_per_week:'Weekly',tg_per_month:'Monthly',tg_per_total:'In total',tg_lim_own:'Controls his own accounts only',tg_lim_own_h:'The admin sees, edits and deletes only the accounts he created himself.',tg_lim_used:'Created so far: weekly {0} · monthly {1} · total {2}',tg_limited:'Limited',tg_role:'Role',tg_role_owner:'Owner',tg_role_sub:'Sub-admin',tg_perms:'Permissions',tg_perm_t:'Permissions of {0}',tg_role_owner_hint:'The owner has every permission; none to choose.',tg_perm_all:'Enable all',tg_perm_none:'Disable all',tg_perm_def:'Default',tg_perm_hint:'The sensitive sections (protocols, API, settings, system, logs) are off by default for a sub-admin. A change applies to the bot at once. These permissions are for the bot only; signing in to this panel is for the owner alone.',tg_perm_count:'{0} of {1}',tg_add_role:'Role when adding',pm_stats_view:'View server statistics',pm_acc_view:'View and monitor accounts (lists, search, online)',pm_acc_create:'Create accounts',pm_acc_toggle:'Enable and disable accounts',pm_acc_renew:'Renew and extend accounts',pm_acc_quota:'Edit quota and connection limit',pm_acc_reset:'Reset usage',pm_acc_monthly:'Automatic monthly reset',pm_acc_regen:'Generate a new password or UUID',pm_acc_info:'View connection details',pm_acc_note:'Edit notes',pm_acc_delete:'Delete accounts',pm_node_view:'View servers and pick the server when creating an account',pg_node:'Servers',pm_proto_view:'View protocols and combinations',pm_proto_toggle:'Enable and disable combinations',pm_api_view:'View API links and subscription',pm_api_switch:'Turn API and subscription on or off',pm_api_create:'Add API links',pm_api_edit:'Edit a link (name, state, structure)',pm_api_security:'Link encryption, password and regeneration',pm_api_delete:'Delete API links',pm_set_view:'View panel settings',pm_set_cap:'Monthly cap and its basis',pm_set_conn:'Connection counting method',pm_set_public:'Public account page',pm_set_banner:'SSH welcome message',pm_sys_view:'View the system section and versions',pm_sys_restart:'Restart the panel',pm_sys_update:'Update the panel',pm_logs_view:'View logs',pg_stats:'Statistics',pg_acc:'Accounts',pg_proto:'Protocols',pg_api:'API & subscription',pg_set:'Panel settings',pg_sys:'System',pg_logs:'Logs',
nav_bot:'Telegram bot',
tg_title:'Telegram management bot',
tg_desc:'Monitor the server, manage accounts and some panel settings from Telegram. The bot answers only the accounts you add here and ignores everybody else.',
tg_on:'Enable the bot',tg_on_hint:'The first time you enable it you are asked for the BotFather details.',
tg_steps:'1) Open @BotFather in Telegram.  2) Send /newbot and pick a name and a username for the bot.  3) Copy the token it gives you and paste it below.',
tg_token:'Bot token',tg_token_hint:'Secret: whoever has it controls the bot. It is stored on the server and not shown again after linking.',
tg_link:'Link the bot',tg_linked:'Bot linked and enabled',tg_show:'Show / hide',
tg_status:'Status',tg_st_ok:'Running',tg_st_wait:'Connecting…',tg_st_net:'The server cannot reach Telegram',tg_st_token:'The token was rejected, link again',tg_st_other:'Connection error',
tg_bot:'Bot',tg_open:'Open the bot',tg_unlink:'Unlink the bot',tg_unlink_confirm:'Unlink the bot and delete its token from the server? The bot stops at once and you need a token to link it again.',
tg_off_info:'The bot is linked but stopped. Enable it to run with your saved settings.',
tg_admins:'Admin accounts',tg_admins_hint:'Enter the @usernames of the Telegram accounts allowed to open the management interface; everybody else is ignored completely and gets no reply. The owner has every permission; for a sub-admin pick the permissions with the permissions button. An admin must start the chat with the bot first.',
tg_add:'Add',tg_remove:'Remove',tg_no_admin:'No admins yet, so the bot answers nobody until you add an account.',
tg_pw:'Initial password',tg_pw_hint:'Asked from an admin when opening the bot even though the account is listed; after typing it the admin stays signed in for the chosen time. Non-admins are never served anyway.',
tg_pw_ph:'4 to 64 characters (English letters, digits and symbols, no spaces)',tg_pw_ph_set:'Type a new password to change the current one',tg_pw_save:'Save password',tg_pw_saved:'Password saved',
tg_ttl:'Stay signed in for',tg_t1:'1 hour',tg_t12:'12 hours',tg_t24:'1 day',tg_t7:'7 days',
tg_caps:'The bot offers: server statistics, creating, editing and monitoring accounts, API and subscription settings, turning combinations on and off, the monthly cap, and updating or restarting the panel. Reset, uninstall, security and appearance settings stay in the panel only.',
e_bot_token:'Invalid token, copy it completely from BotFather',e_bot_unreachable:'The server could not reach Telegram. Check the server internet connection and that Telegram is not blocked',
e_bot_admin:'Invalid username: 5 to 32 English letters, digits or _, starting with a letter',e_bot_pw:'Password: 4 to 64 characters, no spaces',e_bot_pw_needed:'Type the password first',e_bot_not_linked:'Link the bot first'
});
const TGS={s:null,setup:false,pwWant:false,addRole:'sub',roleTouched:false};
/* the permissions window of one admin: role + the long list, grouped by section */
function permDlg(s,u){
const cur=(s.acl&&s.acl[u])||{role:'owner',perms:[]};
let role=cur.role;
const P=new Set(cur.perms);
const LM={max_days:0,max_gb:0,cap_n:0,cap_per:'month',own:false,...(cur.limits||{})};
const used=cur.used||{week:0,month:0,total:0};
const ALL=s.perms.flatMap(g=>g.items.map(i=>i.k));
const par=s.deps||{};
const kids=k=>Object.keys(par).filter(x=>par[x]===k);
const set=(k,on)=>{if(on){P.add(k);if(par[k])P.add(par[k])}else{P.delete(k);kids(k).forEach(x=>P.delete(x))}};
const list=el('div',{class:'tg-perms'});
const limBox=el('div',{class:'stack'});
const num=(k,step)=>{const i=el('input',{type:'number',min:0,step:step||1,inputmode:'decimal',dir:'ltr',value:LM[k]||0});i.addEventListener('input',()=>{LM[k]=Number(i.value)||0});return i};
const cnt=el('small',{class:'muted'});
const quick=(label,f)=>btn(label,'',()=>{f();render()});
const render=()=>{
if(role==='owner'){list.replaceChildren(el('div',{class:'hint'},ic('crown'),t('tg_role_owner_hint')));limBox.replaceChildren();cnt.textContent='';return}
limBox.replaceChildren(el('h4',{class:'tg-lh'},ic('lock'),t('tg_lim_t')),field(t('tg_lim_days'),num('max_days'),t('tg_lim_h')),field(t('tg_lim_gb'),num('max_gb',0.1)),el('div',{class:'f'},el('span',{},t('tg_lim_cap')),el('div',{class:'tg-add'},num('cap_n'),seg([{v:'week',l:t('tg_per_week')},{v:'month',l:t('tg_per_month')},{v:'total',l:t('tg_per_total')}],LM.cap_per,v=>{LM.cap_per=v})),el('small',{class:'muted'},t('tg_lim_cap_h')+' '+t('tg_lim_used',used.week,used.month,used.total))),el('div',{class:'f'},el('div',{class:'kv'},el('span',{},t('tg_lim_own')),sw(!!LM.own,v=>{LM.own=v})),el('small',{class:'muted'},t('tg_lim_own_h'))));
list.replaceChildren(el('div',{class:'row'},quick(t('tg_perm_all'),()=>{ALL.forEach(k=>P.add(k))}),quick(t('tg_perm_none'),()=>P.clear()),quick(t('tg_perm_def'),()=>{P.clear();(s.defaults||[]).forEach(k=>P.add(k))})),
...s.perms.map(g=>el('div',{class:'tg-pg'},el('h4',{},t('pg_'+g.g)),...g.items.map(i=>el('div',{class:'kv'},el('span',{},t('pm_'+i.k.replace('.','_'))),sw(P.has(i.k),v=>{set(i.k,v);render()}))))));
cnt.textContent=t('tg_perm_count',[...P].filter(k=>ALL.includes(k)).length,ALL.length)};
const roleSeg=seg([{v:'sub',l:t('tg_role_sub'),i:'user-shield'},{v:'owner',l:t('tg_role_owner'),i:'crown'}],role,v=>{role=v;render()});
const d=modal(t('tg_perm_t','@'+u),el('div',{class:'stack'},el('div',{class:'f'},el('span',{},t('tg_role')),roleSeg),limBox,list,cnt,el('small',{class:'muted'},t('tg_perm_hint'))),[btn(t('save'),'floppy-disk',async()=>{try{TGS.s=await api('POST','/api/tgbot/settings',{acl:{[u]:{role,perms:[...P],limits:LM}}});toast(t('done'));d.close();document.dispatchEvent(new Event('tg-redraw'))}catch(e){terr(e)}},'pri')],'wide');
render()}
function botCard(){
const body=el('div',{class:'form'});
const box=sec('robot',t('tg_title'),body);
const post=async(u,b)=>{TGS.s=await api('POST',u,b);return TGS.s};
const reload=async()=>{try{TGS.s=await api('GET','/api/tgbot');if(box.isConnected)draw()}catch(e){}};
const later=()=>setTimeout(()=>{if(box.isConnected)reload()},2500);
const run=async(f,ok)=>{try{await f();if(ok)toast(ok)}catch(e){terr(e)}draw()};
const draw=()=>{
const s=TGS.s;
if(!s){body.replaceChildren(el('div',{class:'empty'},ic('spinner','fa-spin')));return}
const on=s.linked&&s.on;
const swOn=sw(on||(!s.linked&&TGS.setup),async v=>{
if(v&&!s.linked){TGS.setup=true;draw();return}
if(!v)TGS.setup=false;
if(s.linked)await run(()=>post('/api/tgbot/settings',{on:v}),t('done'));else draw();
later()});
const parts=[el('div',{class:'muted sm'},t('tg_desc')),el('div',{class:'f'},el('div',{class:'kv'},el('span',{},t('tg_on')),swOn),el('small',{class:'muted'},t('tg_on_hint')))];
if(!s.linked){if(TGS.setup)parts.push(setupForm())}
else if(!s.on)parts.push(el('div',{class:'hint'},ic('circle-info'),t('tg_off_info')),el('div',{class:'row'},btn(t('tg_unlink'),'link-slash',unlink,'dgr')));
else parts.push(...settings(s));
body.replaceChildren(...parts)};
const setupForm=()=>{
const tok=el('input',{type:'password',dir:'ltr',autocomplete:'off',spellcheck:'false',placeholder:'123456789:AAH…'});
const eye=el('button',{type:'button',class:'icon-btn',title:t('tg_show'),onclick:()=>{tok.type=tok.type==='password'?'text':'password'}},ic('eye'));
const link=()=>run(async()=>{await post('/api/tgbot/link',{token:tok.value.trim()});TGS.setup=false;later()},t('tg_linked'));
tok.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();link()}});
return el('div',{class:'stack'},el('div',{class:'hint'},ic('circle-info'),t('tg_steps')),field(t('tg_token'),el('div',{class:'tg-add'},tok,eye),t('tg_token_hint')),el('div',{class:'row'},btn(t('tg_link'),'link',link,'pri')))};
const unlink=()=>ask(t('tg_unlink_confirm'),t('tg_unlink'),()=>run(async()=>{await post('/api/tgbot/unlink');TGS.setup=false;TGS.pwWant=false}),{danger:true});
const settings=s=>{
const st=s.running?pill('ok',t('tg_st_ok')):s.error==='net'?pill('bad',t('tg_st_net')):s.error==='token'?pill('bad',t('tg_st_token')):s.error?pill('bad',t('tg_st_other')):pill('off',t('tg_st_wait'));
const bn=s.bot&&s.bot.username?'@'+s.bot.username:'—';
const adm=el('input',{dir:'ltr',placeholder:'@username',autocomplete:'off',spellcheck:'false',maxlength:33});
const saveAdm=(l,acl)=>run(()=>post('/api/tgbot/settings',acl?{admins:l,acl}:{admins:l}),t('done'));
const roleOf=u=>(s.acl&&s.acl[u])||{role:'owner',perms:[]};
const nPerm=(s.perms||[]).reduce((n,g)=>n+g.items.length,0);
if(!TGS.roleTouched)TGS.addRole=s.admins.some(u=>roleOf(u).role==='owner')?'sub':'owner';
const roleSeg=seg([{v:'sub',l:t('tg_role_sub'),i:'user-shield'},{v:'owner',l:t('tg_role_owner'),i:'crown'}],TGS.addRole,v=>{TGS.addRole=v;TGS.roleTouched=true});
const add=()=>{const v=adm.value.trim().replace(/^@/,'').toLowerCase();if(!/^[a-z][a-z0-9_]{4,31}$/.test(v)){toast(t('e_bot_admin'));return}if(s.admins.includes(v)){adm.value='';return}const role=TGS.addRole;TGS.roleTouched=false;saveAdm([...s.admins,v],{[v]:{role}})};
adm.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();add()}});
const list=s.admins.length?el('div',{class:'stack'},...s.admins.map(u=>{const r=roleOf(u);return el('div',{class:'tg-adm'},ic(r.role==='owner'?'crown':'user-shield'),el('b',{},'@'+u),pill(r.role==='owner'?'ok':'warn',r.role==='owner'?t('tg_role_owner'):t('tg_role_sub')+' '+t('tg_perm_count',r.perms.length,nPerm)),r.role!=='owner'&&r.limits&&(r.limits.max_days||r.limits.max_gb||r.limits.cap_n||r.limits.own)?el('span',{class:'muted',title:t('tg_limited')},ic('lock')):null,el('button',{type:'button',class:'icon-btn',title:t('tg_perms'),onclick:()=>permDlg(s,u)},ic('sliders')),el('button',{type:'button',class:'icon-btn',title:t('tg_remove'),onclick:()=>saveAdm(s.admins.filter(x=>x!==u))},ic('xmark')))})):el('div',{class:'hint'},ic('triangle-exclamation'),t('tg_no_admin'));
const showPw=s.pw_on||TGS.pwWant;
const pwSw=sw(showPw,async v=>{
if(v&&!s.pw_set){TGS.pwWant=true;draw();return}
TGS.pwWant=false;
await run(()=>post('/api/tgbot/settings',{pw_on:v}),t('done'))});
const pwIn=el('input',{type:'password',dir:'ltr',autocomplete:'new-password',maxlength:64,placeholder:s.pw_set?t('tg_pw_ph_set'):t('tg_pw_ph')});
const savePw=()=>{if(!pwIn.value){toast(t('e_bot_pw_needed'));return}run(async()=>{await post('/api/tgbot/settings',{pw_on:true,password:pwIn.value});TGS.pwWant=false},t('tg_pw_saved'))};
const ttl=seg([[3600,'tg_t1'],[43200,'tg_t12'],[86400,'tg_t24'],[604800,'tg_t7']].map(([v,k])=>({v,l:t(k)})),s.pw_ttl,v=>run(()=>post('/api/tgbot/settings',{pw_ttl:v}),t('done')));
return[
el('div',{class:'kv'},el('span',{},t('tg_status')),st),
el('div',{class:'kv'},el('span',{},t('tg_bot')),el('b',{class:'ltr'},bn)),
el('div',{class:'row'},s.bot&&s.bot.username?btn(t('tg_open'),'paper-plane',()=>window.open('https://t.me/'+s.bot.username,'_blank','noopener'),'pri'):null,btn(t('tg_unlink'),'link-slash',unlink,'dgr')),
el('div',{class:'ap-sep'}),
el('div',{class:'f'},el('span',{},t('tg_admins')),el('div',{class:'tg-add'},adm,btn(t('tg_add'),'plus',add,'pri')),el('div',{class:'f'},el('span',{},t('tg_add_role')),roleSeg),list,el('small',{class:'muted'},t('tg_admins_hint'))),
el('div',{class:'ap-sep'}),
el('div',{class:'f'},el('div',{class:'kv'},el('span',{},t('tg_pw')),pwSw),el('small',{class:'muted'},t('tg_pw_hint'))),
showPw?el('div',{class:'stack'},field(t('tg_pw'),pwIn),el('div',{class:'row'},btn(t('tg_pw_save'),'floppy-disk',savePw,'pri')),el('div',{class:'f'},el('span',{},t('tg_ttl')),ttl)):null,
el('div',{class:'ap-sep'}),
el('div',{class:'hint'},ic('circle-info'),t('tg_caps'))].filter(Boolean)};
document.addEventListener('tg-redraw',()=>{if(box.isConnected)draw()});
draw();reload();
return box}
