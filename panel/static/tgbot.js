'use strict';
/* isile 1.10.8: "Telegram bot" page of the panel (the option above API). Loaded after i18n.js and before app.js;
   it only uses the helpers of app.js when a function runs. Backend: tgbot.py (/api/tgbot...) */
Object.assign(I18N.ar,{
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
tg_admins:'حسابات المشرفين',tg_admins_hint:'أدخل معرّفات @ لحسابات تيليجرام المسموح لها بفتح واجهة الإدارة؛ كل من عداها يُتجاهل تماماً ولا يردّ عليه البوت. على المشرف أن يبدأ المحادثة مع البوت بنفسه أولاً.',
tg_add:'إضافة',tg_remove:'إزالة',tg_no_admin:'لا يوجد مشرفون بعد، فلن يستجيب البوت لأحد حتى تضيف حساباً.',
tg_pw:'كلمة مرور أولية',tg_pw_hint:'تُطلب من المشرف عند فتح البوت حتى لو كان حسابه مدرجاً، وبعد إدخالها يبقى داخلاً للمدة المحددة. من غير المشرفين لا يُقبل شيء أصلاً.',
tg_pw_ph:'4 إلى 64 رمزاً (حروف إنجليزية وأرقام ورموز بلا مسافات)',tg_pw_ph_set:'اكتب كلمة مرور جديدة لتغيير الحالية',tg_pw_save:'حفظ كلمة المرور',tg_pw_saved:'تم حفظ كلمة المرور',
tg_ttl:'مدة بقاء الدخول',tg_t1:'ساعة',tg_t12:'12 ساعة',tg_t24:'يوم',tg_t7:'7 أيام',
tg_caps:'يتيح البوت: إحصائيات الخادم، وإنشاء الحسابات وتعديلها ومراقبتها، وإعدادات API والاشتراك، وتفعيل التركيبات وتعطيلها، والسقف الشهري، وتحديث اللوحة وإعادة تشغيلها. أما إعادة الضبط والحذف والأمان وإعدادات المظهر فمن اللوحة فقط.',
e_bot_token:'توكين غير صالح، انسخه كاملاً من BotFather',e_bot_unreachable:'تعذّر وصول الخادم إلى تيليجرام. تحقق من اتصال الخادم بالإنترنت ومن أن تيليجرام غير محجوب',
e_bot_admin:'معرّف غير صالح: 5 إلى 32 حرفاً إنجليزياً وأرقاماً و _ ويبدأ بحرف',e_bot_pw:'كلمة المرور: 4 إلى 64 رمزاً بلا مسافات',e_bot_pw_needed:'اكتب كلمة المرور أولاً',e_bot_not_linked:'اربط البوت أولاً'
});
Object.assign(I18N.en,{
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
tg_admins:'Admin accounts',tg_admins_hint:'Enter the @usernames of the Telegram accounts allowed to open the management interface; everybody else is ignored completely and gets no reply. An admin must start the chat with the bot first.',
tg_add:'Add',tg_remove:'Remove',tg_no_admin:'No admins yet, so the bot answers nobody until you add an account.',
tg_pw:'Initial password',tg_pw_hint:'Asked from an admin when opening the bot even though the account is listed; after typing it the admin stays signed in for the chosen time. Non-admins are never served anyway.',
tg_pw_ph:'4 to 64 characters (English letters, digits and symbols, no spaces)',tg_pw_ph_set:'Type a new password to change the current one',tg_pw_save:'Save password',tg_pw_saved:'Password saved',
tg_ttl:'Stay signed in for',tg_t1:'1 hour',tg_t12:'12 hours',tg_t24:'1 day',tg_t7:'7 days',
tg_caps:'The bot offers: server statistics, creating, editing and monitoring accounts, API and subscription settings, turning combinations on and off, the monthly cap, and updating or restarting the panel. Reset, uninstall, security and appearance settings stay in the panel only.',
e_bot_token:'Invalid token, copy it completely from BotFather',e_bot_unreachable:'The server could not reach Telegram. Check the server internet connection and that Telegram is not blocked',
e_bot_admin:'Invalid username: 5 to 32 English letters, digits or _, starting with a letter',e_bot_pw:'Password: 4 to 64 characters, no spaces',e_bot_pw_needed:'Type the password first',e_bot_not_linked:'Link the bot first'
});
const TGS={s:null,setup:false,pwWant:false};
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
const saveAdm=l=>run(()=>post('/api/tgbot/settings',{admins:l}),t('done'));
const add=()=>{const v=adm.value.trim().replace(/^@/,'').toLowerCase();if(!/^[a-z][a-z0-9_]{4,31}$/.test(v)){toast(t('e_bot_admin'));return}if(s.admins.includes(v)){adm.value='';return}saveAdm([...s.admins,v])};
adm.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();add()}});
const list=s.admins.length?el('div',{class:'stack'},...s.admins.map(u=>el('div',{class:'tg-adm'},ic('user-shield'),el('b',{},'@'+u),el('button',{type:'button',class:'icon-btn',title:t('tg_remove'),onclick:()=>saveAdm(s.admins.filter(x=>x!==u))},ic('xmark'))))):el('div',{class:'hint'},ic('triangle-exclamation'),t('tg_no_admin'));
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
el('div',{class:'f'},el('span',{},t('tg_admins')),el('div',{class:'tg-add'},adm,btn(t('tg_add'),'plus',add,'pri')),list,el('small',{class:'muted'},t('tg_admins_hint'))),
el('div',{class:'ap-sep'}),
el('div',{class:'f'},el('div',{class:'kv'},el('span',{},t('tg_pw')),pwSw),el('small',{class:'muted'},t('tg_pw_hint'))),
showPw?el('div',{class:'stack'},field(t('tg_pw'),pwIn),el('div',{class:'row'},btn(t('tg_pw_save'),'floppy-disk',savePw,'pri')),el('div',{class:'f'},el('span',{},t('tg_ttl')),ttl)):null,
el('div',{class:'ap-sep'}),
el('div',{class:'hint'},ic('circle-info'),t('tg_caps'))].filter(Boolean)};
draw();reload();
return box}
