'use strict';
const $=(s,r=document)=>r.querySelector(s);
const NAME=$('meta[name=acc]').content;
const PM={sshws:{i:'terminal',n:'SSH WS'},sshssl:{i:'lock',n:'SSH SSL'},sshdirect:{i:'plug',n:'SSH Direct'},sshudp:{i:'tower-broadcast',n:'UDP Custom'},sshdns:{i:'satellite-dish',n:'SSH VayDNS'},sshslowdns:{i:'satellite',n:'SSH SlowDNS'},vless:{i:'bolt',n:'VLESS'},vmess:{i:'diagram-project',n:'VMess'},trojan:{i:'shield-halved',n:'Trojan'}};
const pk=a=>a.proto==='ssh'?(a.transport==='ssl'?'sshssl':a.transport==='direct'?'sshdirect':a.transport==='udp'?'sshudp':a.transport==='dns'?'sshdns':a.transport==='slowdns'?'sshslowdns':'sshws'):a.proto;
const SC={active:'ok',disabled:'off',expired:'bad',limit:'warn'};
const EVERY=5;
const el=(t,a={},...k)=>{const e=document.createElement(t);for(const[x,v]of Object.entries(a)){if(x==='class')e.className=v;else if(x.startsWith('on'))e.addEventListener(x.slice(2),v);else if(v!==false&&v!=null)e.setAttribute(x,v===true?'':v)}for(const c of k.flat()){if(c==null||c===false)continue;e.append(c instanceof Node?c:document.createTextNode(String(c)))}return e};
const sv=(t,a={},...k)=>{const e=document.createElementNS('http://www.w3.org/2000/svg',t);for(const[x,v]of Object.entries(a))e.setAttribute(x,v);for(const c of k)if(c)e.append(c);return e};
const ic=(n,c='')=>el('i',{class:'fa-solid fa-'+n+(c?' '+c:'')});
const bytes=n=>{if(!n||n<0)return'0 B';const u=['B','KB','MB','GB','TB','PB'];const i=Math.min(Math.floor(Math.log(n)/Math.log(1024)),5);return(n/1024**i).toFixed(i?2:0)+' '+u[i]};
const meter=(p,c='')=>{const i=el('i');i.style.width=Math.max(0,Math.min(100,p))+'%';return el('div',{class:'meter '+c},i)};
const p2d=n=>String(n).padStart(2,'0');
const clock=s=>{s=Math.max(0,Math.floor(s));const d=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60),x=s%60;return[d?t('d_short',d):'',t('h_short',p2d(h)),t('m_short',p2d(m)),t('pg_s',p2d(x))].filter(Boolean).join(' ')};
const hms=s=>{s=Math.max(0,Math.floor(s));return p2d(Math.floor(s%86400/3600))+':'+p2d(Math.floor(s%3600/60))+':'+p2d(s%60)};
const span=s=>{s=Math.max(0,Math.floor(s));if(s<60)return t('pg_s',s);if(s<3600)return t('m_short',Math.floor(s/60));if(s<86400)return t('h_short',Math.floor(s/3600));return t('d_short',Math.floor(s/86400))};
const locInfo=cc=>{if(!/^[A-Z]{2}$/.test(cc||''))return null;let n=cc;try{n=new Intl.DisplayNames([LANG],{type:'region'}).of(cc)||cc}catch(e){}return String.fromCodePoint(...[...cc].map(c=>127397+c.charCodeAt(0)))+' '+n};
const tag=(c,x)=>el('span',{class:'pg-tag '+c},c==='info'?el('i',{class:'pdot'}):null,x);

let D=null,F=new Set(),NF=false,OFF=false,OKAT=0,ENDAT=null;
const HIST={d:[],u:[]};
const has=k=>F.has(k);
// seconds left now (null = no expiry), counted from the moment the page data arrived
const leftNow=()=>ENDAT==null?null:Math.max(0,(ENDAT-Date.now())/1000);
const vpct=()=>{const l=leftNow();return D&&D.span?Math.max(0,Math.min(100,l/D.span*100)):null};
const usedOf=a=>a.used!=null?a.used:(a.up||0)+(a.down||0);

function tools(){
const th=document.documentElement.dataset.theme;
const b=$('#tools');if(!b)return;
b.replaceChildren(
el('button',{class:'icon-btn',title:t('s_language'),onclick:()=>{const v=LANG==='ar'?'en':'ar';try{localStorage.setItem('lang',v)}catch(e){}LANG=v;const d=document.documentElement;d.lang=v;d.dir=v==='ar'?'rtl':'ltr';draw()}},ic('language')),
el('button',{class:'icon-btn',title:t('s_theme'),onclick:()=>{const v=document.documentElement.dataset.theme==='light'?'dark':'light';try{localStorage.setItem('theme',v);localStorage.setItem('inv','0')}catch(e){}delete document.documentElement.dataset.inv;document.documentElement.dataset.theme=v;tools()}},ic(th==='light'?'moon':'sun')))
}

/* ---------- style 1: classic ---------- */
function drawClassic(a){
const K=a.protocol?pk(a.protocol):null,pm=K&&PM[K];
const kv=(i,l,v,c='ltr')=>el('div',{class:'kv'},el('span',{},ic(i),l),el('b',{class:c},v));
const used=usedOf(a),vp=vpct();
const loc=has('location')&&locInfo(a.cc);
const head=el('div',{class:'pub-h'},
el('span',{class:'logo big'},ic(pm?pm.i:'shield-halved')),
has('name')?el('h2',{},a.name):null,
(a.protocol||a.status)?el('div',{class:'row'},a.protocol?el('span',{class:'pb p-'+K},ic(pm?pm.i:'shield-halved'),pm?pm.n:a.protocol.proto):null,a.protocol?el('span',{class:'muted sm'},tagOf(a.protocol)):null,a.status?el('span',{class:'pill '+SC[a.status]},t('st_'+a.status)):null):null,
loc?el('div',{class:'kv'},el('span',{},ic('location-dot'),t('p_location')),el('b',{},loc)):null,
has('conn')?el('div',{class:'kv'},el('span',{},ic('wifi'),t('c_live')),el('span',{class:'live-row'},el('span',{class:'dot'+(a.active?' live':'')}),t(a.active?(a.flow===false?'live_idle':'live_on'):'live_off'))):null,
a.counted&&(has('dev_limit')||has('dev_active'))?kv('plug',t('c_conn'),(has('dev_active')?a.conn:'')+(has('dev_active')&&has('dev_limit')?' / ':'')+(has('dev_limit')?(a.conn_limit||'∞'):'')):null,
has('speed')?kv('gauge-high',t('p_speed'),'↓ '+speed(a.sp_down)+'  ↑ '+speed(a.sp_up)):null);
const data=(has('used')||has('limit')||has('remaining')||has('percent')||has('updown'))?el('div',{class:'pub-sec'},
(has('used')||has('limit'))?kv('chart-line',t('c_usage'),(has('used')?bytes(used):'')+(has('used')&&has('limit')?' / ':'')+(has('limit')?(a.quota?bytes(a.quota):'∞'):'')):null,
has('percent')&&a.pct>=0?meter(a.pct,a.pct>90?'bad':''):null,
(has('remaining')||has('percent'))?el('div',{class:'muted sm'},[has('remaining')?(a.rem>=0?t('p_left_tr')+': '+bytes(a.rem):t('unlimited')):'',has('percent')&&a.pct>=0?a.pct.toFixed(1)+'%':''].filter(Boolean).join(' · ')):null,
has('updown')?el('div',{class:'muted sm ltr'},'↓ '+bytes(a.down)+'  ↑ '+bytes(a.up)):null):null;
const time=(has('created')||has('expires')||has('left'))?el('div',{class:'pub-sec'},
has('created')?kv('calendar-plus',t('c_created'),dt(a.created),'dtv'):null,
has('expires')?kv('clock',t('c_expiry'),dt(a.expires),'dtv'):null,
has('left')&&vp!==null?meter(vp,vp<10?'bad':''):null,
has('left')?kv('hourglass-half',t('c_left'),a.left==null?t('unlimited'):left(Date.now()/1000+leftNow()),''):null):null;
const seen=(has('via')||has('seen'))?el('div',{class:'pub-sec'},
has('via')?kv('route',t('pg_via'),a.via?(PM[pk(a.via)]||{n:a.via.proto}).n:'—',''):null,
has('seen')?kv('eye',t('pg_seen'),seenText(a,D.now+(Date.now()-OKAT)/1000),''):null):null;
const server=has('server')&&a.server?el('div',{class:'pub-sec'},kv('server',t('pg_server'),a.server)):null;
return el('div',{class:'pubwrap'},el('div',{class:'pub-tools',id:'tools'}),el('div',{class:'pub'},head,data,time,seen,server,el('div',{class:'muted sm ctr',id:'pgfoot'})))}

/* ---------- style 2: sections ---------- */
function drawSections(a){
const row=(l,v,c='ltr')=>el('div',{class:'pg-row'},el('span',{},l),el('b',{class:c},v));
const box=(label,...k)=>el('div',{class:'pg-box'},el('div',{class:'pg-lbl'},label),k);
const used=usedOf(a),vp=vpct(),K=a.protocol?pk(a.protocol):null;
const nowS=D.now+(Date.now()-OKAT)/1000;
const kids=[];
kids.push(el('div',{class:'pg-top'},el('div',{class:'pg-h'},el('h1',{},'VPN'),el('div',{class:'pg-sub'},t('pg_stats'))),el('div',{class:'pg-tools',id:'tools'})));
if(has('name')||has('status')||has('conn')){const b=el('div',{class:'pg-box'});
if(has('name')||has('status'))b.append(el('div',{class:'pg-row'},el('span',{class:'pg-name'},has('name')?a.name:''),has('status')?tag(SC[a.status]||'off',t('st_'+a.status)):null));
if(has('conn'))b.append(el('div',{class:'pg-row'},el('span',{},t('pg_conn')),a.active?tag(a.flow===false?'warn':'info',t(a.flow===false?'pg_idle':'pg_online')):tag('off',t('pg_offline'))));
kids.push(b)}
if(has('left')||has('expires')||has('created'))kids.push(box(t('pg_time'),
has('left')?el('div',{class:'pg-big clk',id:'pgclock'},a.left==null?t('pg_noexp'):clock(leftNow())):null,
has('left')?el('div',{class:'pg-cap'},t('c_left')):null,
has('left')&&vp!==null?meter(vp,vp<10?'bad':''):null,
has('expires')?row(t('c_expiry'),dt(a.expires),'dtv'):null,
has('created')?row(t('c_created'),dt(a.created),'dtv'):null));
if(['used','limit','remaining','percent','updown','speed'].some(has))kids.push(box(t('pg_data'),
has('used')?el('div',{class:'pg-big'},el('bdi',{},bytes(used))):null,
has('used')?el('div',{class:'pg-cap'},t('pg_used')):null,
has('percent')&&a.pct>=0?meter(a.pct,a.pct>90?'bad':''):null,
has('limit')?row(t('pg_limit'),a.quota?bytes(a.quota):t('unlimited')):null,
has('used')?row(t('pg_used'),bytes(used)):null,
has('remaining')?row(t('pg_rem'),a.rem>=0?bytes(a.rem):t('unlimited')):null,
has('percent')?row(t('pg_pct'),a.pct>=0?a.pct.toFixed(1)+'%':'—'):null,
has('updown')?row(t('p_down'),'↓ '+bytes(a.down)):null,
has('updown')?row(t('p_up'),'↑ '+bytes(a.up)):null,
has('speed')?row(t('p_speed'),'↓ '+speed(a.sp_down)+'  ↑ '+speed(a.sp_up)):null));
if(['dev_limit','dev_active','via','seen'].some(has))kids.push(box(t('pg_devices'),
has('dev_limit')?row(t('pg_devlimit'),a.counted?(a.conn_limit||t('unlimited')):'—'):null,
has('dev_active')?row(t('pg_activec'),a.counted?String(a.conn):'—'):null,
has('via')?row(t('pg_via'),a.via?(PM[pk(a.via)]||{n:a.via.proto}).n:'—'):null,
has('seen')?row(t('pg_seen'),seenText(a,nowS),''):null));
if(['protocol','server','location'].some(has))kids.push(box(t('pg_account'),
has('protocol')?row(t('pg_proto'),(PM[K]||{n:a.protocol.proto}).n+' · '+tagOf(a.protocol)):null,
has('server')&&a.server?row(t('pg_server'),a.server):null,
has('location')&&locInfo(a.cc)?row(t('p_location'),locInfo(a.cc),''):null));
kids.push(el('div',{class:'pg-foot',id:'pgfoot'}));
return el('main',{class:'pg'},kids)}
function seenText(a,nowS){return a.active&&has('conn')?t('pg_now'):(a.seen&&nowS-a.seen<5)?t('pg_now'):a.seen?t('pg_ago',span(nowS-a.seen)):'—'}

/* ---------- style 3: visual ---------- */
function ring(p,cls,main,sub){
const R=52,C=2*Math.PI*R,v=Math.max(0,Math.min(100,p));
const arc=sv('circle',{class:'ar '+cls,cx:60,cy:60,r:R,'stroke-dasharray':C.toFixed(2),'stroke-dashoffset':(C*(1-v/100)).toFixed(2)});
return el('div',{class:'vz-ring'},sv('svg',{viewBox:'0 0 120 120'},sv('circle',{class:'tr',cx:60,cy:60,r:R}),arc),el('div',{class:'vz-mid'},el('b',{style:String(main).length>6?'font-size:17px':null},main),sub?el('small',{},sub):null))}
function spark(){
const W=200,H=64,top=8,bot=6;
const mx=Math.max(1,...HIST.d,...HIST.u);
const P=arr=>{const a=arr.length>1?arr:[0,0];return a.map((v,i)=>[i/(a.length-1)*W,H-bot-v/mx*(H-top-bot)])};
const path=pts=>{let d='M'+pts[0][0].toFixed(1)+','+pts[0][1].toFixed(1);for(let i=0;i<pts.length-1;i++){const p0=pts[i-1]||pts[i],p1=pts[i],p2=pts[i+1],p3=pts[i+2]||p2;const c=y=>Math.max(top-2,Math.min(H-bot,y));d+=' C'+(p1[0]+(p2[0]-p0[0])/6).toFixed(1)+','+c(p1[1]+(p2[1]-p0[1])/6).toFixed(1)+' '+(p2[0]-(p3[0]-p1[0])/6).toFixed(1)+','+c(p2[1]-(p3[1]-p1[1])/6).toFixed(1)+' '+p2[0].toFixed(1)+','+p2[1].toFixed(1)}return d};
const grad=(id,col)=>sv('linearGradient',{id,x1:0,y1:0,x2:0,y2:1},sv('stop',{offset:0,'stop-color':col,'stop-opacity':.35}),sv('stop',{offset:1,'stop-color':col,'stop-opacity':0}));
const pd=P(HIST.d),pu=P(HIST.u),ld=path(pd),lu=path(pu);
const ne={'vector-effect':'non-scaling-stroke'};
return sv('svg',{class:'vz-spark',viewBox:'0 0 '+W+' '+H,preserveAspectRatio:'none'},
sv('defs',{},grad('vzgd','#22c55e'),grad('vzgu','#f59e0b')),
sv('line',{class:'gl',x1:0,x2:W,y1:top,y2:top,...ne}),sv('line',{class:'gl',x1:0,x2:W,y1:(top+H-bot)/2,y2:(top+H-bot)/2,...ne}),sv('line',{class:'gl',x1:0,x2:W,y1:H-bot,y2:H-bot,...ne}),
sv('path',{d:ld+' L'+W+','+(H-bot)+' L0,'+(H-bot)+' Z',fill:'url(#vzgd)'}),
sv('path',{d:lu+' L'+W+','+(H-bot)+' L0,'+(H-bot)+' Z',fill:'url(#vzgu)'}),
sv('path',{class:'d',d:ld,...ne}),sv('path',{class:'u',d:lu,...ne}))}
function drawVisual(a){
const K=a.protocol?pk(a.protocol):null,pm=K&&(PM[K]||{i:'shield-halved',n:a.protocol.proto});
const used=usedOf(a),vp=vpct(),nowS=D.now+(Date.now()-OKAT)/1000;
const kids=[el('div',{class:'pg-top'},el('div'),el('div',{class:'pg-tools',id:'tools'}))];
// hero
const loc=has('location')&&locInfo(a.cc);
const chips=[a.protocol?el('span',{class:'vz-chip'},ic(pm.i),pm.n+' · '+tagOf(a.protocol)):null,has('server')&&a.server?el('span',{class:'vz-chip'},ic('server'),a.server):null,loc?el('span',{class:'vz-chip'},ic('location-dot'),loc):null,has('via')&&a.via?el('span',{class:'vz-chip'},ic('route'),(PM[pk(a.via)]||{n:a.via.proto}).n):null,has('seen')?el('span',{class:'vz-chip'},ic('eye'),seenText(a,nowS)):null].filter(Boolean);
kids.push(el('div',{class:'vz-card'},el('div',{class:'vz-hero'},el('span',{class:'vz-av'},ic(pm?pm.i:'shield-halved')),el('div',{},has('name')?el('h1',{},a.name):null,el('div',{class:'vz-tags'},has('status')?tag(SC[a.status]||'off',t('st_'+a.status)):null,has('conn')?(a.active?tag(a.flow===false?'warn':'info',t(a.flow===false?'pg_idle':'pg_online')):tag('off',t('pg_offline'))):null))),chips.length?el('div',{class:'vz-chips'},chips):null));
// rings
const grid=[];
if(has('left')){
const unl=a.left==null,cls=unl?'ok':vp<10?'bad':vp<30?'warn':'ok';
const l=leftNow(),d=unl?0:Math.floor(l/86400);
grid.push(el('div',{class:'vz-card'},el('div',{class:'vz-ttl'},ic('hourglass-half'),t('pg_time')),
ring(unl?100:vp,cls,unl?'∞':d>0?String(d):hms(l),unl?t('pg_noexp'):d>0?t('d_short','').trim():t('c_left')),
el('div',{class:'vz-sub',id:'vzhms'},unl?'':d>0?hms(l):'')))}
if(has('used')||has('percent')||has('limit')||has('remaining')){
const lim=has('limit')||has('percent')||has('remaining');
const pc=has('percent')&&a.pct>=0?a.pct:null;
const unl=has('limit')?!a.quota:(pc==null&&has('remaining')?a.rem<0:pc==null);
const cls=pc==null?'ok':pc>90?'bad':pc>70?'warn':'ok';
const mid=pc!=null?pc.toFixed(0)+'%':has('used')?bytes(used):'∞';
const sub=has('used')&&pc!=null?bytes(used):has('remaining')&&a.rem>=0?t('pg_rem')+' '+bytes(a.rem):unl?t('unlimited'):null;
grid.push(el('div',{class:'vz-card'},el('div',{class:'vz-ttl'},ic('chart-pie'),t('pg_data')),
ring(pc!=null?pc:100,cls,mid,sub),
has('limit')?el('div',{class:'vz-sub'},t('pg_limit')+': ',el('bdi',{},a.quota?bytes(a.quota):t('unlimited'))):null,
has('remaining')&&a.rem>=0&&has('used')?el('div',{class:'vz-sub'},t('pg_rem')+': ',el('bdi',{},bytes(a.rem))):null))}
if(grid.length)kids.push(el('div',{class:'vz-grid'},grid));
// speed
if(has('speed'))kids.push(el('div',{class:'vz-card'},el('div',{class:'vz-ttl'},ic('gauge-high'),t('p_speed')),
el('div',{class:'vz-sp'},el('div',{class:'d'},el('small',{},'↓ '+t('p_down')),el('b',{},el('bdi',{},speed(a.sp_down)))),el('div',{class:'u'},el('small',{},'↑ '+t('p_up')),el('b',{},el('bdi',{},speed(a.sp_up))))),spark()));
// traffic split
if(has('updown')){const tot=(a.down||0)+(a.up||0),dp=tot?a.down/tot*100:50;const i1=el('i',{class:'d'}),i2=el('i',{class:'u'});i1.style.width=dp+'%';i2.style.width=(100-dp)+'%';
kids.push(el('div',{class:'vz-card'},el('div',{class:'vz-ttl'},ic('arrows-up-down'),t('pf_updown')),el('div',{class:'vz-split'},tot?[i1,i2]:null),el('div',{class:'vz-legend'},el('span',{class:'d'},el('bdi',{},'↓ '+bytes(a.down))),el('span',{class:'u'},el('bdi',{},'↑ '+bytes(a.up))))))}
// devices
if(has('dev_limit')||has('dev_active')){const lim=a.conn_limit||0,n=a.conn||0;
let slots=null;if(a.counted&&has('dev_limit')&&lim>0&&lim<=24){slots=el('div',{class:'vz-slots'},Array.from({length:lim},(_,i)=>el('i',{class:i<n?'on':''})))}
kids.push(el('div',{class:'vz-card'},el('div',{class:'vz-ttl'},ic('mobile-screen'),t('pg_devices')),
el('div',{class:'vz-big'},el('bdi',{},!a.counted?'—':(has('dev_active')?String(n):'')+(has('dev_active')&&has('dev_limit')?' / ':'')+(has('dev_limit')?(lim||'∞'):''))),
slots,el('div',{class:'vz-sub'},(has('dev_active')?t('pg_activec'):'')+(has('dev_active')&&has('dev_limit')?' · ':'')+(has('dev_limit')?t('pg_devlimit'):''))))}
// timeline
if(has('created')||has('expires')){const tl=[];
if(has('left')&&vp!==null){tl.push(meter(100-vp,vp<10?'bad':''))}
kids.push(el('div',{class:'vz-card'},el('div',{class:'vz-ttl'},ic('calendar-days'),t('p_validity')),tl,el('div',{class:'vz-tl'},has('created')?el('div',{},t('c_created'),el('b',{class:'dtv'},dt(a.created))):el('div'),has('expires')?el('div',{style:'text-align:end'},t('c_expiry'),el('b',{class:'dtv'},dt(a.expires))):null)))}
kids.push(el('div',{class:'pg-foot',id:'pgfoot'}));
return el('main',{class:'pg'},kids)}

function draw(){
document.title=(D&&D.name)||'VPN';
const root=$('#root');
const st=D?D.style:'visual';
document.body.classList.toggle('center',st==='classic'||NF||!D);
if(NF){root.replaceChildren(el('div',{class:'pubwrap'},el('div',{class:'pub pub-nf'},ic('circle-exclamation'),el('div',{},t('p_not_found')))));return}
if(!D){root.replaceChildren(el('div',{class:'pubwrap'},el('div',{class:'pub pub-nf'},ic('spinner','fa-spin'))));return}
root.replaceChildren(st==='classic'?drawClassic(D):st==='visual'?drawVisual(D):drawSections(D));
tools();foot()
}
function foot(){
const f=$('#pgfoot');if(!f)return;
f.textContent=OFF?t('p_offline'):D&&D.style==='classic'?t('p_auto'):(OKAT?t('pg_updated',span((Date.now()-OKAT)/1000))+' · ':'')+t('pg_every',EVERY)
}
function tick(){
if(!D)return;
if(has('left')&&D.left!=null){const c=$('#pgclock');if(c)c.textContent=clock(leftNow());const h=$('#vzhms');if(h&&leftNow()>=86400)h.textContent=hms(leftNow())}
foot()
}
async function load(){
try{
const r=await fetch('/api/public/'+encodeURIComponent(NAME),{credentials:'omit',cache:'no-store'});
if(r.status===404){NF=true;D=null}
else if(r.ok){const prev=D&&D.style;D=await r.json();F=new Set(D.fields||[]);NF=false;OFF=false;OKAT=Date.now();ENDAT=D.left==null?null:Date.now()+D.left*1000;
if(D.sp_down!=null){HIST.d.push(D.sp_down);HIST.u.push(D.sp_up);if(HIST.d.length>30){HIST.d.shift();HIST.u.shift()}}}
else OFF=true
}catch(e){OFF=true}
draw()
}
draw();load();
setInterval(()=>{if(!document.hidden&&!NF)load()},EVERY*1000);
setInterval(()=>{if(!document.hidden)tick()},1000);
