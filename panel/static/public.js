'use strict';
const $=(s,r=document)=>r.querySelector(s);
const NAME=$('meta[name=acc]').content;
const PM={sshws:{i:'terminal',n:'SSH WS'},sshssl:{i:'lock',n:'SSH SSL'},sshdirect:{i:'plug',n:'SSH Direct'},sshudp:{i:'tower-broadcast',n:'UDP Custom'},sshdns:{i:'satellite-dish',n:'SSH VayDNS'},sshslowdns:{i:'satellite',n:'SSH SlowDNS'},vless:{i:'bolt',n:'VLESS'},vmess:{i:'diagram-project',n:'VMess'},trojan:{i:'shield-halved',n:'Trojan'}};
const pk=a=>a.proto==='ssh'?(a.transport==='ssl'?'sshssl':a.transport==='direct'?'sshdirect':a.transport==='udp'?'sshudp':a.transport==='dns'?'sshdns':a.transport==='slowdns'?'sshslowdns':'sshws'):a.proto;
const SC={active:'ok',disabled:'off',expired:'bad',limit:'warn'};
const EVERY=5;
const el=(t,a={},...k)=>{const e=document.createElement(t);for(const[x,v]of Object.entries(a)){if(x==='class')e.className=v;else if(x.startsWith('on'))e.addEventListener(x.slice(2),v);else if(v!==false&&v!=null)e.setAttribute(x,v===true?'':v)}for(const c of k.flat()){if(c==null||c===false)continue;e.append(c instanceof Node?c:document.createTextNode(String(c)))}return e};
const ic=(n,c='')=>el('i',{class:'fa-solid fa-'+n+(c?' '+c:'')});
const bytes=n=>{if(!n||n<0)return'0 B';const u=['B','KB','MB','GB','TB','PB'];const i=Math.min(Math.floor(Math.log(n)/Math.log(1024)),5);return(n/1024**i).toFixed(i?2:0)+' '+u[i]};
const meter=(p,c='')=>{const i=el('i');i.style.width=Math.max(0,Math.min(100,p))+'%';return el('div',{class:'meter '+c},i)};
const row=(l,v,c='ltr')=>el('div',{class:'pg-row'},el('span',{},l),el('b',{class:c},v));
const box=(label,...k)=>el('div',{class:'pg-box'},el('div',{class:'pg-lbl'},label),k);
const tag=(c,x)=>el('span',{class:'pg-tag '+c},x);
const loc=cc=>{if(!/^[A-Z]{2}$/.test(cc||''))return null;let n=cc;try{n=new Intl.DisplayNames([LANG],{type:'region'}).of(cc)||cc}catch(e){}const f=String.fromCodePoint(...[...cc].map(c=>127397+c.charCodeAt(0)));return row(t('p_location'),f+' '+n,'')};
const p2d=n=>String(n).padStart(2,'0');
// remaining time as 29d 06h 47m 58s
const clock=s=>{s=Math.max(0,Math.floor(s));const d=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60),x=s%60;return[d?t('d_short',d):'',t('h_short',p2d(h)),t('m_short',p2d(m)),t('pg_s',p2d(x))].filter(Boolean).join(' ')};
const span=s=>{s=Math.max(0,Math.floor(s));if(s<60)return t('pg_s',s);if(s<3600)return t('m_short',Math.floor(s/60));if(s<86400)return t('h_short',Math.floor(s/3600));return t('d_short',Math.floor(s/86400))};
let D=null,NF=false,OFF=false,SKEW=0,OKAT=0;
const srvNow=()=>(Date.now()+SKEW)/1000;
function tools(){
const th=document.documentElement.dataset.theme;
const b=$('#pgtools');if(!b)return;
b.replaceChildren(
el('button',{class:'icon-btn',title:t('s_language'),onclick:()=>{const v=LANG==='ar'?'en':'ar';try{localStorage.setItem('lang',v)}catch(e){}LANG=v;const d=document.documentElement;d.lang=v;d.dir=v==='ar'?'rtl':'ltr';draw()}},ic('language')),
el('button',{class:'icon-btn',title:t('s_theme'),onclick:()=>{const v=document.documentElement.dataset.theme==='light'?'dark':'light';try{localStorage.setItem('theme',v);localStorage.setItem('inv','0')}catch(e){}delete document.documentElement.dataset.inv;document.documentElement.dataset.theme=v;tools()}},ic(th==='light'?'moon':'sun')))
}
function draw(){
document.title=(D&&D.name)||'VPN';
const root=$('#pg');
if(NF){root.replaceChildren(el('div',{class:'pg-nf'},ic('circle-exclamation'),el('div',{},t('p_not_found'))));return}
if(!D){root.replaceChildren(el('div',{class:'pg-nf'},ic('spinner','fa-spin')));return}
const a=D,K=pk(a),pm=PM[K]||{i:'shield-halved',n:a.proto};
const used=a.up+a.down;
const counted=a.proto==='ssh'||a.conn_mode==='hwid';
const live=a.active,flow=a.flow!==false;
const pc=a.quota?used/a.quota*100:0;
let vp=null;
if(a.expires&&a.created&&a.expires>a.created)vp=Math.max(0,Math.min(100,(a.expires-srvNow())/(a.expires-a.created)*100));
root.replaceChildren(
el('div',{class:'pg-top'},
el('div',{class:'pg-h'},el('h1',{},'VPN'),el('div',{class:'pg-sub'},t('pg_stats'))),
el('div',{class:'pg-tools',id:'pgtools'})),
// status
el('div',{class:'pg-box'},
el('div',{class:'pg-row'},el('span',{class:'pg-name'},a.name),tag(SC[a.status]||'off',t('st_'+a.status))),
el('div',{class:'pg-row'},el('span',{},t('pg_conn')),live?tag(flow?'info':'warn',t(flow?'pg_online':'pg_idle')):tag('off',t('pg_offline')))),
// time
box(t('pg_time'),
el('div',{class:'pg-big clk',id:'pgclock'},a.expires?clock(a.expires-srvNow()):t('pg_noexp')),
el('div',{class:'pg-cap'},t('c_left')),
vp!==null?meter(vp,vp<10?'bad':''):null,
row(t('c_expiry'),dt(a.expires),'dtv'),
row(t('c_created'),dt(a.created),'dtv')),
// data
box(t('pg_data'),
el('div',{class:'pg-big'},bytes(used)),
el('div',{class:'pg-cap'},t('pg_used')),
a.quota?meter(pc,pc>90?'bad':''):null,
row(t('pg_limit'),a.quota?bytes(a.quota):t('unlimited')),
row(t('pg_used'),bytes(used)),
row(t('pg_rem'),a.quota?bytes(Math.max(0,a.quota-used)):t('unlimited')),
row(t('pg_pct'),a.quota?pc.toFixed(1)+'%':'—'),
row(t('p_down'),'↓ '+bytes(a.down)),
row(t('p_up'),'↑ '+bytes(a.up)),
row(t('p_speed'),'↓ '+speed(a.sp_down)+'  ↑ '+speed(a.sp_up))),
// devices
box(t('pg_devices'),
row(t('pg_devlimit'),counted?(a.conn_limit||t('unlimited')):'—'),
row(t('pg_activec'),counted?String(a.conn):'—'),
row(t('pg_via'),live?pm.n:'—'),
row(t('pg_seen'),live?t('pg_now'):a.seen?t('pg_ago',span(srvNow()-a.seen)):'—','')),
// account
box(t('pg_account'),
row(t('pg_proto'),pm.n+' · '+tagOf(a)),
a.server?row(t('pg_server'),a.server):null,
loc(a.cc)),
el('div',{class:'pg-foot',id:'pgfoot'}));
tools();foot();
}
function foot(){
const f=$('#pgfoot');if(!f)return;
f.textContent=OFF?t('p_offline'):(OKAT?t('pg_updated',span((Date.now()-OKAT)/1000))+' · ':'')+t('pg_every',EVERY)
}
function tick(){
if(D&&D.expires){const c=$('#pgclock');if(c)c.textContent=clock(D.expires-srvNow())}
foot()
}
async function load(){
try{
const r=await fetch('/api/public/'+encodeURIComponent(NAME),{credentials:'omit',cache:'no-store'});
if(r.status===404){NF=true;D=null}
else if(r.ok){D=await r.json();NF=false;OFF=false;OKAT=Date.now();if(D.now)SKEW=D.now*1000-Date.now()}
else OFF=true
}catch(e){OFF=true}
draw()
}
draw();load();
setInterval(()=>{if(!document.hidden&&!NF)load()},EVERY*1000);
setInterval(()=>{if(!document.hidden)tick()},1000);
