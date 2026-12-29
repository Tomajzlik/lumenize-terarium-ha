/* LumenIZE Terárium HA card 1.6 — the tablet remains the sole BLE controller. */
(() => {
const specs={
 monitor:['sensor','brightness_monitor','Kontrola průběhu jasu'],forecast:['sensor','forecast','Světelný plán'],mode:['sensor','mode','Poslední ověřený režim'],weather:['sensor','weather','Počasí uloženého programu'],phase:['sensor','phase','Období uloženého programu'],brightness:['sensor','brightness','Poslední odečtený jas'],link:['sensor','link','Bluetooth stav'],transfer:['sensor','transfer','Poslední nahraný den'],sync:['sensor','last_sync','Poslední ověřený přenos'],seen:['sensor','last_seen','Poslední ověření svítidla'],error:['sensor','last_error','Poslední chyba'],ok:['sensor','ok24','Úspěšná ověření za 24 h'],fail:['sensor','fail24','Chyby za 24 h'],
 daily:['binary_sensor','daily','Denní automatika'],outage:['binary_sensor','outage','Výpadek Bluetooth'],missed:['binary_sensor','missed','Zmeškaný denní přenos'],pending:['binary_sensor','pending','Neověřený zápis'],busy:['binary_sensor','busy','Probíhá operace'],
 modeSet:['select','set_mode','Světelný cyklus'],climate:['select','climate','Klima'],season:['select','season','Výběr sezóny'],tropical:['select','tropicalPreset','Typ tropického klimatu'],override:['select','weatherOverride','Počasí dnes (náhled)'],max:['number','max','Celkový maximální jas'],manual:['number','manual','Ruční jas (vypne automatiku)'],read:['button','button_read','Ověřit svítidlo nyní'],update:['button','button_daily','Spustit / aktualizovat dnešní automatiku'],pause:['button','button_pause','Pozastavit denní přenosy'],off:['button','button_off','Zhasnout (ruční režim)']
};
const norm=s=>String(s??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const valid=s=>s && !['unknown','unavailable','none',''].includes(s.state);
const fmt=s=>{if(!s)return '—';const d=new Date(s);return isNaN(d)?String(s):d.toLocaleString('cs-CZ',{dateStyle:'short',timeStyle:'short'});};
const short=s=>{if(!s)return '—';const d=new Date(s+'T12:00:00');return isNaN(d)?s:d.toLocaleDateString('cs-CZ',{weekday:'short',day:'numeric',month:'numeric'});};
function lightWindow(points){
 if(!Array.isArray(points)||!points.length)return null;
 const first=points.findIndex(q=>q.v>0);
 if(first<0)return null;
 let last=points.length-1;while(points[last].v<=0)last--;
 const start=first===0?0:points[first-1].t;
 const end=last===points.length-1?1440:points[last+1].t;
 let minutes=0;const segments=[{t:0,v:points[0].v},...points,{t:1440,v:points.at(-1).v}];
 for(let i=1;i<segments.length;i++)if(segments[i-1].v>0||segments[i].v>0)minutes+=segments[i].t-segments[i-1].t;
 return {start,end,minutes};
}
function brightnessAt(points,minute){
 const t=Math.max(0,Math.min(1440,minute));
 if(t<=points[0].t)return points[0].v;
 for(let i=1;i<points.length;i++){
  const a=points[i-1],b=points[i];
  if(t<=b.t)return a.v+(b.v-a.v)*(t-a.t)/(b.t-a.t||1);
 }
 return points.at(-1).v;
}
const clock=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0');
const lightHours=pts=>{const w=lightWindow(pts);return w?clock(w.start)+'–'+clock(w.end):'Bez osvětlení'};
const duration=m=>Math.floor(m/60)+' h'+(m%60?' '+m%60+' min':'');
const weatherIcons=['☀','🌤','☁','🌧','⛈'];
const pct=x=>x==null?'—':esc(x)+' %';
const css=`
.monitor-dot{fill:#3898f1;stroke:var(--luma-card-bg);stroke-width:1}
.monitor-dot.candidate{fill:#d99229}
.monitor-summary{display:flex;flex-wrap:wrap;gap:4px 12px;color:var(--muted);font-size:11px;line-height:1.35;margin-top:5px}
.monitor-summary .blue{color:#3898f1}.monitor-summary .amber{color:#d99229}

:host{
 display:block;font-family:inherit;
 /* Inherit the active HA theme, including automatic light/dark changes. */
 --luma-fg:var(--primary-text-color,#e5eee7);
 --muted:var(--secondary-text-color,#a0b7a9);
 --luma-bg:var(--card-background-color,var(--primary-background-color,#101f19));
 --luma-card-bg:var(--ha-card-background,var(--luma-bg));
 --line:var(--divider-color,color-mix(in srgb,var(--luma-fg) 20%,var(--luma-bg)));
 --pane:var(--lumenize-panel-background,color-mix(in srgb,var(--luma-bg) 96%,var(--luma-fg)));
 --luma-surface:var(--secondary-background-color,color-mix(in srgb,var(--luma-bg) 92%,var(--luma-fg)));
 --luma-time-bg:var(--lumenize-time-background,var(--secondary-background-color,var(--luma-surface)));
 --green:var(--lumenize-rise-color,color-mix(in srgb,var(--success-color,#65a26b) 70%,var(--luma-fg)));
 --luma-off:var(--lumenize-off-color,color-mix(in srgb,#8d83d0 68%,var(--luma-fg)));
 --luma-accent:color-mix(in srgb,var(--lumenize-accent-color,#e4b22c) 55%,var(--luma-fg));
 --luma-now:var(--luma-accent);
 --luma-error:color-mix(in srgb,var(--error-color,#d9534f) 62%,var(--luma-fg));
 --luma-warn:color-mix(in srgb,var(--warning-color,#d59b28) 60%,var(--luma-fg));
 --luma-good-bg:color-mix(in srgb,var(--green) 14%,var(--luma-bg));
 --luma-chosen-bg:color-mix(in srgb,var(--luma-accent) 15%,var(--luma-bg));
 --luma-error-bg:color-mix(in srgb,var(--luma-error) 12%,var(--luma-bg));
 --luma-warn-bg:color-mix(in srgb,var(--luma-warn) 15%,var(--luma-bg));
 --luma-grid:color-mix(in srgb,var(--luma-fg) 17%,var(--luma-bg));
 color:var(--luma-fg);
}
ha-card{display:block;background:var(--luma-card-bg);color:inherit;border:1px solid var(--ha-card-border-color,var(--line));border-radius:var(--ha-card-border-radius,22px);overflow:hidden;padding:0}
*{box-sizing:border-box} .wrap{padding:14px;width:100%;margin:auto;container-type:inline-size} h2,h3,p{margin:0}h2{font-size:25px;font-weight:650}h3{font-size:16px;font-weight:650} p,.small{color:var(--muted);font-size:13px;line-height:1.55}.head,.row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}.head{margin-bottom:10px}.tag{border-radius:24px;padding:7px 12px;background:var(--luma-good-bg);color:var(--green);font-size:12px;font-weight:650}.tag.bad,.alert{color:var(--luma-error);background:var(--luma-error-bg)}.tag.wait{color:var(--luma-warn);background:var(--luma-warn-bg)}.tabs{display:flex;gap:5px;border-bottom:1px solid var(--line);margin-bottom:12px;overflow:auto}.tabs button{border:0;background:transparent;color:var(--muted);padding:11px 13px;border-radius:9px 9px 0 0;white-space:nowrap}.tabs button.active{background:var(--luma-chosen-bg);color:var(--luma-accent);border-bottom:2px solid var(--luma-accent)}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.panel{background:var(--pane);border:1px solid var(--line);border-radius:var(--lumenize-inner-radius,15px);padding:13px;min-width:0;margin-bottom:12px}.grid .panel{margin:0}.big{font-size:23px;font-weight:650;margin-top:8px;line-height:1.2;overflow-wrap:anywhere}.sub{color:var(--muted);font-size:12px;margin-top:5px}.metric{font-size:12px;color:var(--muted)}.spaced{margin-top:14px}.days{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:7px;margin-top:12px}.days button{display:flex;flex-direction:column;align-items:center;gap:6px;border:1px solid var(--line);background:var(--luma-surface);border-radius:12px;padding:10px 4px;color:var(--luma-fg);min-width:0}.days button.chosen{border-color:var(--luma-accent);background:var(--luma-chosen-bg)}.days .icon{font-size:24px}.days .small{font-size:11px;text-align:center;overflow-wrap:anywhere}.graph{width:100%;height:auto;display:block;margin-top:10px;overflow:visible}.graph-panel{container-type:inline-size}.chart-times{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:8px 0 12px}.chart-times .timeitem{border:1px solid var(--line);background:var(--luma-time-bg);color:var(--luma-fg);border-radius:9px;padding:9px;min-width:0}.chart-times .timeitem small{display:block;color:var(--muted);font-size:11px;line-height:1.25}.chart-times .timeitem strong{display:block;font-size:18px;margin-top:4px;white-space:nowrap;font-variant-numeric:tabular-nums}.chart-times .on-time strong{color:var(--green)}.chart-times .off-time strong{color:var(--luma-off)}.day-times{font-size:10px;color:var(--muted);white-space:nowrap}.marker-label{font-size:12px;font-weight:650}.tickminor{display:block}@container(max-width:480px){.tickminor{display:none}.chart-times .timeitem{padding:7px 5px}.chart-times .timeitem strong{font-size:14px}.chart-times .timeitem small{font-size:10px}}.chart-label{fill:var(--muted);font-size:11px}.line{stroke:var(--green);stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round;fill:none}.base{stroke:var(--muted);stroke-dasharray:6 5;stroke-width:1.5;fill:none}.fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:13px}label{font-size:13px;color:var(--muted);display:block} select{width:100%;padding:11px;margin-top:6px;background:var(--luma-bg);color:var(--luma-fg);border:1px solid var(--line);border-radius:8px;font:inherit}button{font:inherit;font-weight:600;cursor:pointer}button:disabled,select:disabled,input:disabled{opacity:.42;cursor:not-allowed}.btn{border:1px solid var(--line);border-radius:9px;background:var(--luma-chosen-bg);color:var(--luma-fg);padding:10px 15px}.btn.primary{background:var(--luma-chosen-bg);color:var(--luma-accent);border-color:var(--luma-accent)}.btn.danger{background:var(--luma-error-bg);color:var(--luma-error);border-color:var(--luma-error)}.actions{display:flex;gap:9px;flex-wrap:wrap;margin-top:16px}input[type=range]{accent-color:var(--luma-accent);width:100%;margin:12px 0}.notice{padding:12px 15px;border-radius:10px;background:var(--luma-chosen-bg);color:var(--luma-fg);margin-bottom:12px;font-size:13px;line-height:1.5}.alert{padding:12px 15px;border-radius:10px;margin-bottom:12px;font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere}.details{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);column-gap:12px;row-gap:0;font-size:13px;margin-top:12px}.details>div{border-bottom:1px solid var(--line);padding:9px 0;overflow-wrap:anywhere}.details>div:nth-child(odd){color:var(--muted)} a{color:var(--luma-accent)}.foot{font-size:11px;color:var(--muted);margin-top:12px}.statusdot{display:inline-block;width:8px;height:8px;border-radius:100%;background:var(--green);margin-right:6px}.bad .statusdot{background:var(--luma-error)}.weather-title{font-size:19px;font-weight:650}.muted{color:var(--muted)}
@media(max-width:650px){.wrap{padding:13px}h2{font-size:21px}.grid{grid-template-columns:1fr 1fr}.grid .panel:last-child{grid-column:span 2}.big{font-size:22px}.panel{padding:12px}.days{grid-template-columns:repeat(4,minmax(0,1fr))}.fields{grid-template-columns:1fr}.tabs button{padding:10px}.graph{min-height:145px}.details{grid-template-columns:1fr 1fr}}
@container(max-width:480px){.chart-label{font-size:20px}.marker-label{font-size:23px}}
/* Dashboard-width responsive layout, not tied to browser viewport. */
.overview-layout{display:grid;grid-template-columns:1fr;gap:12px;margin-top:12px;align-items:start}
.overview-layout>.panel{margin:0;min-width:0}
.now-marker-line{stroke:var(--luma-now);stroke-width:1.6;stroke-dasharray:4 4}
.now-marker-dot{fill:var(--luma-now);stroke:var(--luma-bg);stroke-width:1.7}
.now-marker-label{fill:var(--luma-now);font-size:13px;font-weight:650;paint-order:stroke;stroke:var(--luma-bg);stroke-width:4;stroke-linejoin:round}
.now-legend{color:var(--luma-now);font-size:12px;font-weight:650}
@container(min-width:860px){
 .overview-layout{grid-template-columns:minmax(0,1.12fr) minmax(0,1fr);gap:10px}
 .overview-layout .days{grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;margin-top:8px}
 .overview-layout .days button{gap:3px;padding:6px 3px}
 .overview-layout .days .icon{font-size:19px}
 .overview-layout .days .small{font-size:10px}
 .overview-layout .day-times{font-size:10px}
 .overview-layout .graph{margin:4px 0 0}
 .overview-layout .chart-times{gap:5px;margin:5px 0 7px}
 .overview-layout .chart-times .timeitem{padding:5px 6px}
 .overview-layout .chart-times .timeitem strong{font-size:16px}
 .overview-layout .chart-times .timeitem small{font-size:10px}
 .overview-layout .spaced{margin-top:7px}
 .overview-layout .weather-title{font-size:16px}
 .overview-layout .forecast>p{font-size:11px}
}
@container(min-width:1120px){
 .overview-layout .days{grid-template-columns:repeat(7,minmax(0,1fr));gap:4px}
 .overview-layout .days button{padding:5px 2px;gap:3px}
 .overview-layout .day-times{font-size:9px}
}
@media(min-width:900px) and (max-height:850px){
 .wrap{padding:10px}
 .head{margin-bottom:6px}
 .head h2{font-size:22px}
 .tabs{margin-bottom:9px}
 .tabs button{padding:8px 11px}
 .grid .panel{padding:8px 10px}
 .grid .big{font-size:21px;margin-top:3px}
 .grid .sub{margin-top:3px}
 .overview-layout{margin-top:9px}
 .overview-layout>.panel{padding:10px}
 .overview-layout .forecast .graph{max-height:145px}
 .overview-layout .forecast .days button{padding:5px 2px}
 .overview-layout .forecast .days .icon{font-size:17px}
}
@container(max-width:480px){.now-marker-label{font-size:23px}}
`;
class LumenizeCard extends HTMLElement {
 constructor(){super();this.attachShadow({mode:'open'});this.tab='overview';this.day=0;this.ids={};this.manualDraft=null;this.loading=false;this.message='';}
 connectedCallback(){if(!this._clockTimer)this._clockTimer=setInterval(()=>this.updateNowMarker(),10000);}
 disconnectedCallback(){clearInterval(this._clockTimer);this._clockTimer=null;}
 setConfig(config){this.config=config||{};const first=['overview','weather','seasons','manual','diagnostics'].includes(this.config.initial_tab)?this.config.initial_tab:null;if(first)this.tab=first;this.ids={};this.registry=null;this.registryRequested=false;this.signature='';if(this._hass){this.discover();this.render();}}
 getCardSize(){return 10;}
 openTab(tab){if(['overview','weather','seasons','manual','diagnostics'].includes(tab)){this.tab=tab;this.render();}}
 static getStubConfig(){return {title:'Terárium'};}
 set hass(h){this._hass=h;if(!this.config)this.config={};this.discover();const sig=JSON.stringify(Object.keys(specs).map(k=>this.state(k)));if(sig!==this.signature){this.signature=sig;this.render();}}
 discover(){if(!this._hass)return;const h=this._hass;
  if(!this.registryRequested && h.callWS){this.registryRequested=true;h.callWS({type:'config/entity_registry/list'}).then(r=>{this.registry=r;this.discover();this.render();}).catch(()=>{});}
  for(const [k,[domain,suffix,label]] of Object.entries(specs)){
   if(this.config.entities?.[k]){this.ids[k]=this.config.entities[k];continue;}
   const m=this.registry?.find(e=>e.platform==='lumenize_terarium' && e.entity_id.startsWith(domain+'.') && e.unique_id?.endsWith('_'+suffix) && !e.disabled_by);
   if(m){this.ids[k]=m.entity_id;continue;}
   const match=Object.values(h.states??{}).find(s=>s.entity_id.startsWith(domain+'.')&&norm(s.attributes?.friendly_name).endsWith(norm(label))&&norm(s.attributes?.friendly_name).includes('lumenize'));
   if(match)this.ids[k]=match.entity_id;
  }
 }
 state(k){return this._hass?.states?.[this.ids[k]];}
 value(k){const s=this.state(k);return valid(s)?s.state:null;}
 on(k){return this.value(k)==='on';}
 attrs(){return this.state('forecast')?.attributes??{};}
 available(k){const s=this.state(k);return !!s&&s.state!=='unavailable';}
 online(){return this.available('forecast');}
 controlReady(k){return this.online()&&this.available(k)&&!this.loading&&!this.on('busy')&&!this.attrs().busy;}
 lightReady(k){const a=this.attrs();return this.controlReady(k)&&!a.paused&&!a.pin_blocked&&!a.retry_seconds&&!a.pending_write;}
 status(){let a=this.attrs();if(!this.online())return ['Tablet nedostupný','bad'];if(this.on('outage')||this.on('missed')||this.on('pending')||a.pin_blocked)return ['Vyžaduje pozornost','bad'];if(a.paused)return ['Bluetooth pozastaveno','wait'];if(a.busy)return ['Probíhá operace','wait'];if(a.link_state==='idle')return ['',''];return [this.value('link')||'Tablet dostupný',''];}
 metric(label,value,sub=''){return '<div class="panel"><div class="metric">'+esc(label)+'</div><div class="big">'+esc(value??'—')+'</div><div class="sub">'+esc(sub)+'</div></div>';}
 button(label,key,value=null,{primary=false,danger=false,physical=false}={}){return '<button class="btn '+(primary?'primary ':'')+(danger?'danger':'')+'" data-key="'+key+'"'+(value!==null?' data-value="'+esc(value)+'"':'')+(!(physical?this.lightReady(key):this.controlReady(key))?' disabled':'')+'>'+esc(label)+'</button>';}
 select(k,label){const s=this.state(k);const opts=s?.attributes?.options??[];const v=this.value(k);return '<label>'+esc(label)+'<select data-select="'+k+'" '+(!this.controlReady(k)?'disabled':'')+'>'+(v? '':'<option value="" selected disabled>Vyberte</option>')+opts.map(o=>'<option '+(o===v?'selected ':'')+'value="'+esc(o)+'">'+esc(o)+'</option>').join('')+'</select></label>';}
 chart(p,actual=false){const points=p?.points;if(!Array.isArray(points)||!points.length)return '<p class="spaced">Křivka zatím není k dispozici.</p>';
  const W=720,H=232,L=40,R=15,T=30,B=28,x=t=>L+(W-L-R)*t/1440,y=v=>T+(H-T-B)*(1-v/100),path=pp=>{const a=[{t:0,v:pp[0].v},...pp,{t:1440,v:pp.at(-1).v}];return a.map((q,i)=>(i?'L':'M')+x(q.t).toFixed(2)+' '+y(q.v).toFixed(2)).join(' ');};
  let g=[0,25,50,75,100].map(v=>'<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y(v)+'" y2="'+y(v)+'" stroke="var(--luma-grid)"/><text class="chart-label" x="30" y="'+(y(v)+4)+'" text-anchor="end">'+v+'%</text>').join('');
  g+=Array.from({length:13},(_,i)=>i*120).map(v=>'<g class="'+(v%360?'tickminor':'')+'"><line x1="'+x(v)+'" x2="'+x(v)+'" y1="'+T+'" y2="'+y(0)+'" stroke="var(--luma-grid)"/><text class="chart-label" x="'+x(v)+'" y="'+(H-6)+'" text-anchor="'+(v===1440?'end':v===0?'start':'middle')+'">'+clock(v)+'</text></g>').join('');
  const d=path(points),area=d+' L '+x(1440)+' '+y(0)+' L '+x(0)+' '+y(0)+' Z',w=lightWindow(points);
  const markers=w?[[w.start,'var(--green)'],[w.end,'var(--luma-off)']].map(([t,c])=>'<line x1="'+x(t)+'" x2="'+x(t)+'" y1="'+T+'" y2="'+y(0)+'" stroke="'+c+'" stroke-width="1.6" stroke-dasharray="4 4"/>'+(x(w.end)-x(w.start)>=68?'<text class="marker-label" x="'+Math.max(25,Math.min(W-25,x(t)))+'" y="17" text-anchor="middle" fill="'+c+'">'+clock(t)+'</text>':'')).join(''):'';
  const times=w?'<div class="chart-times" aria-label="Časy světelného programu"><div class="timeitem on-time"><small>Rozsvícení · začátek náběhu</small><strong>'+clock(w.start)+'</strong></div><div class="timeitem off-time"><small>Zhasnutí · konec stmívání</small><strong>'+clock(w.end)+'</strong></div><div class="timeitem"><small>Doba svícení</small><strong>'+duration(w.minutes)+'</strong></div></div>':'<p class="spaced">Bez osvětlení · nulový jas celý den</p>';
  const samples=actual?this.monitorSamples():[];
  const dots=samples.filter(q=>Number.isFinite(q.reportedPct)&&q.reportedPct>=0&&q.reportedPct<=100).map(q=>'<circle class="monitor-dot '+(q.candidate?'candidate':'')+'" cx="'+x(q.minute)+'" cy="'+y(q.reportedPct)+'" r="4.3"><title>'+esc(clock(q.minute)+' · hlášeno '+q.reportedPct+' % · plán '+q.planPct+' % · rozdíl raw '+q.deltaRaw)+'</title></circle>').join('');
  if(actual)this._markerPoints=points;
  const nowMarker=actual?'<g data-current-marker><line class="now-marker-line" data-now-line y1="'+T+'" y2="'+y(0)+'"/><circle class="now-marker-dot" data-now-dot r="4.3"/><text class="now-marker-label" data-now-text text-anchor="middle"></text></g>':'';
  return '<div class="graph-panel"><svg class="graph" role="img" aria-label="'+(actual?'Ověřený program svítidla':'Náhled denního programu')+'" viewBox="0 0 '+W+' '+H+'">'+g+'<path d="'+area+'" fill="var(--green)" opacity=".15"/>'+(p.base?.length?'<path class="base" d="'+path(p.base)+'"/>':'')+'<path class="line" d="'+d+'"/>'+markers+dots+nowMarker+'</svg>'+times+'</div>';
 }
 monitorSamples(){
  const m=this.state('monitor')?.attributes??{},a=this.attrs();
  if(!this.online()||this.value('monitor')==null||m.status!=='collecting'||!a.last_sync)return [];
  return (m.samples_today||[]).filter(q=>q.date===this.value('forecast')&&q.planSync===a.last_sync&&Number.isFinite(q.minute)&&q.minute>=0&&q.minute<1440);
 }
 monitorSummary(history=false){
  const m=this.state('monitor')?.attributes??{},last=m.latest;
  if(!this.online())return '<p>Kontrola jasu: tablet nedostupný.</p>';
  if(m.status!=='collecting')return '<p>Kontrola jasu vyžaduje aplikaci 1.11.</p>';
  if(!history)return '<div class="monitor-summary"><span class="blue">● Odečtený jas</span><span class="amber">● Orientační odchylka</span><span>'+this.monitorSamples().length+' dnešních odečtů tohoto programu · neověřeno</span></div>';
  const pairs=[['Stav','Sběr dat – neověřeno'],['Dnešní odečty tohoto programu',this.monitorSamples().length],['Poslední odečet',fmt(last?.time)],['Hlášený jas',last?.reportedPct==null?'—':last.reportedPct+' %'],['Očekávaný / hlášený raw',last?last.expectedRaw+' / '+last.raw:'—'],['Orientační rozdíl raw',last?.deltaRaw??'—'],...(m.days||[]).map(d=>[d.date,d.count+' odečtů · '+d.candidates+' odchylek'])];
  return '<div class="panel spaced"><h3>Kontrola průběhu jasu</h3><div class="details">'+pairs.map(([k,v])=>'<div>'+esc(k)+'</div><div>'+esc(v)+'</div>').join('')+'</div><p class="spaced">Hodnoty hlásí svítidlo při běžné kontrole. Nejde o měření UVB. Rozdíl nad 5 raw je orientační; nevyvolá poruchu ani zásah. Úplná historie je v exportu tabletu.</p></div>';
 }
 updateNowMarker(){
  const g=this.shadowRoot?.querySelector('[data-current-marker]'),pts=this._markerPoints;
  if(!g||!pts?.length)return;
  const now=new Date();let hour=now.getHours(),min=now.getMinutes();
  const tz=this._hass?.config?.time_zone;
  if(tz){try{const p=new Intl.DateTimeFormat('en-GB',{timeZone:tz,hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(now);hour=Number(p.find(x=>x.type==='hour').value);min=Number(p.find(x=>x.type==='minute').value);}catch{}}
  const t=hour*60+min,v=Math.min(100,Math.max(0,brightnessAt(pts,t))),x=40+665*t/1440,y=30+174*(1-v/100),label=clock(t)+' · '+Math.round(v)+' %';
  const l=g.querySelector('[data-now-line]'),c=g.querySelector('[data-now-dot]'),text=g.querySelector('[data-now-text]');
  l.setAttribute('x1',x);l.setAttribute('x2',x);
  c.setAttribute('cx',x);c.setAttribute('cy',y);
  text.setAttribute('x',Math.max(76,Math.min(644,x)));
  text.setAttribute('y',Math.max(47,Math.min(188,y-10)));text.textContent=label;
  const legend=this.shadowRoot.querySelector('[data-now-legend]');if(legend)legend.textContent='Plánovaný jas nyní: '+label;
 }
 forecast(){const days=this.attrs().forecast??[];const p=days[this.day]||days[0];return '<div class="panel forecast"><div class="row"><h3>Výhled na sedm dní</h3><span class="small">Náhled podle nastavení</span></div><div class="days">'+days.map((d,i)=>'<button data-day="'+i+'" class="'+(i===this.day?'chosen':'')+'"><span class="small">'+esc(short(d.date))+'</span><span class="icon">'+(d.kind==='season'?'🌿':weatherIcons[d.weather]||'☀')+'</span><span class="small">'+esc(d.title)+'</span><strong>'+esc(d.peak)+' %</strong><span class="day-times">'+lightHours(d.points)+'</span></button>').join('')+'</div>'+(p?'<div class="row spaced"><span class="weather-title">'+esc(p.title)+'</span><span class="small">'+esc(p.phase??'')+'</span></div>'+this.chart(p)+'<p>Plánovaný maximální jas: '+pct(p.peak)+'. Náhled není potvrzení přenosu do svítidla.</p>':'<p class="spaced">Výhled se zobrazí po načtení nastavení tabletu.</p>')+'</div>';}
 overview(){
  const a=this.attrs(),p=a.last_plan??{};
  return '<div class="grid">'+this.metric('Ověřený režim',this.value('mode'),!this.online()?'Stav automatiky neznámý':this.on('daily')?'Denní automatika aktivní':'Denní automatika vypnutá')+this.metric('Naposledy odečtený jas',this.value('brightness')==null?'—':this.value('brightness')+' %',fmt(this.value('seen')))+this.metric('Celkový limit',this.value('max')==null?'—':this.value('max')+' %','Nastavený maximální jas')+'</div><div class="overview-layout"><div class="panel verified-program"><div class="row"><h3>Naposledy ověřený program</h3><span class="small">'+esc(this.value('transfer')||'—')+'</span></div>'+this.chart(p,true)+this.monitorSummary()+(p.points?.length?'<div class="now-legend" data-now-legend></div>':'')+'<p>'+esc(this.value('weather')||this.value('phase')||'')+' · Poslední přenos '+esc(fmt(this.value('sync')))+'</p></div>'+this.forecast()+'</div>';
 }
 maxPanel(){return '<div class="panel max-panel"><h3>Nastavení limitu jasu</h3><div class="row spaced"><span>Celkový maximální jas</span><strong id="max-value">'+esc(this.value('max')??'—')+' %</strong></div><input type="range" id="max-slider" min="0" max="100" value="'+esc(this.value('max')??0)+'" aria-label="Celkový maximální jas" '+(!this.controlReady('max')?'disabled':'')+'><p>Změna limitu se uloží do nastavení a projeví v dalších generovaných programech; nynější uložený program ručně nepřepisuje.</p></div>';}
 weather(){const a=this.attrs();return this.forecast()+this.maxPanel()+'<div class="panel"><h3>Počasí a klima</h3><p class="spaced">Nastavení se ukládá do tabletu. Tlačítko spustí dnešní program a zapne denní automatiku.</p><div class="fields">'+this.select('climate','Typ klimatu')+(a.climate==='tropical'?this.select('tropical','Tropický prales'):this.select('season','Roční období'))+this.select('override','Počasí dnes')+'</div><div class="actions">'+this.button('Spustit režim podle počasí','modeSet','Podle počasí',{primary:true,physical:true})+'</div></div>';}
 seasons(){return '<div class="panel"><h3>Čtyři roční období</h3><p class="spaced">Automatický výběr podle kalendáře, nebo konkrétní sezóna. Uložený program se změní po spuštění.</p><div class="fields">'+this.select('season','Roční období')+'</div><div class="actions">'+this.button('Spustit sezónní automatiku','modeSet','Roční období',{primary:true,physical:true})+'</div></div>'+this.forecast();}
 manual(){const m=Number(this.value('max')??0),v=Math.min(m,Math.max(0,this.manualDraft??Number(this.value('manual')??0)));return '<div class="panel"><h3>Ruční jas</h3><p class="spaced">Použitím ručního jasu nebo ručního cyklu se denní automatika vypne. Pro návrat ji znovu spusť v záložce Počasí nebo Roční období.</p><div class="row spaced"><span>Požadovaný jas</span><strong id="manual-value">'+v+' %</strong></div><input id="manual-slider" aria-label="Ruční jas" type="range" min="0" max="'+m+'" value="'+v+'" '+(!this.lightReady('manual')?'disabled':'')+'><div class="actions">'+this.button('Použít ruční jas','manual',null,{primary:true,physical:true})+this.button('Zhasnout','off',null,{danger:true,physical:true})+'</div></div><div class="panel"><h3>Ruční sezónní cyklus</h3><div class="actions">'+['Jaro','Léto','Podzim','Zima'].map(s=>this.button(s,'modeSet',s+' – ruční cyklus',{physical:true})).join('')+'</div></div>';}
 diagnostics(){const a=this.attrs(),o=a.outage??{},f=this.value('error'),alert=(!this.online()||this.on('outage')||this.on('pending')||this.on('missed')||a.pin_blocked);
 const pairs=[['Tablet',this.online()?'Dostupný':'Nedostupný'],['Bluetooth',this.value('link')],['Denní přenos',!this.online()?'Neznámý':this.on('missed')?'Zmeškaný':'Bez hlášeného zmeškání'],['Neověřený zápis',!this.online()?'Neznámý':this.on('pending')?'Ano':'Ne'],['PIN',!this.online()?'Neznámý':a.pin_blocked?'Odmítnut':'Bez hlášené chyby'],['Poslední chyba',f],['Poslední ověření svítidla',fmt(this.value('seen'))],['Poslední ověřený přenos',fmt(this.value('sync'))],['Úspěšná ověření / 24 h',this.value('ok')],['Chyby / 24 h',this.value('fail')],['První důvod výpadku',o.firstReason],['Poslední důvod výpadku',o.lastReason],['Začátek výpadku',fmt(o.since||o.start||o.startedAt)],['Pokusy při výpadku',o.failures],['Poslední BLE sken',o.lastScan?.result?[o.lastScan.result,typeof o.lastScan.rssi==='number'?o.lastScan.rssi+' dBm':null,typeof o.lastScan.connectable==='boolean'?(o.lastScan.connectable?'lze připojit':'nenabízí připojení'):null].filter(Boolean).join(' · '):null],['Poslední incident',fmt(o.lastIncident)],['Čekání na další pokus',a.retry_seconds?a.retry_seconds+' s':'—']];
 return '<div class="panel"><div class="row"><h3>Diagnostika a chyby</h3><span class="tag '+(alert?'bad':'')+'">'+(!this.online()?'Tablet nedostupný':alert?'Porucha':'Bez aktivní poruchy')+'</span></div><div class="details">'+pairs.map(([k,v])=>'<div>'+esc(k)+'</div><div>'+esc(v??'—')+'</div>').join('')+'</div><div class="actions">'+this.button('Ověřit svítidlo nyní','read')+this.button('Pozastavit denní přenosy','pause')+'</div><p class="spaced">Ověření načte stav svítidla, nemění denní program. HA při pravidelném načítání pouze čte uložený stav tabletu.</p></div>'+this.monitorSummary(true);}
 async action(k,value){if(this.loading)return;const ent=this.ids[k],domain=specs[k]?.[0];if(!ent||!domain)return;const physical=['modeSet','manual','off','update'].includes(k);if(!(physical?this.lightReady(k):this.controlReady(k)))return;
  const manualValue=this.manualDraft??Number(this.value('manual')??0);this.loading=true;this.message='';this.render();
  try{const data={entity_id:ent};let service='press';if(domain==='select'){service='select_option';data.option=value;}if(domain==='number'){service='set_value';data.value=k==='manual'?manualValue:Number(value);}
   await this._hass.callService(domain,service,data);if(k==='manual')this.manualDraft=null;
  }catch(e){this.message='Operace se nezdařila: '+(e?.message||String(e));}finally{this.loading=false;this.render();}
 }
 render(){const [status,cls]=this.status(),a=this.attrs(),issues=[];
  if(!this.online())issues.push('Nelze načíst stav tabletu. Zkontroluj integraci nebo jeho síťové připojení.');
  else{if(this.on('outage'))issues.push('Výpadek Bluetooth');if(this.on('missed'))issues.push('Zmeškaný denní přenos');if(this.on('pending'))issues.push('Neověřený zápis');if(a.pin_blocked)issues.push('Svítidlo odmítlo PIN');}
  const tabs=[['overview','Přehled'],['weather','Počasí'],['seasons','Roční období'],['manual','Ruční režim'],['diagnostics','Diagnostika']];
  this.shadowRoot.innerHTML='<style>'+css+'</style><ha-card><div class="wrap"><div class="head"><div><h2>'+esc(this.config?.title||'Terárium')+'</h2><p>LumenIZE · ProT5 39 W</p></div>'+(status?'<span class="tag '+cls+'"><span class="statusdot"></span>'+esc(status)+'</span>':'')+'</div><div class="tabs">'+tabs.map(([id,n])=>'<button data-tab="'+id+'" class="'+(this.tab===id?'active':'')+'">'+esc(n)+(id==='diagnostics'&&issues.length?' •':'')+'</button>').join('')+'</div>'+(issues.length?'<div class="alert">'+esc(issues.join(' · '))+'</div>':'')+(this.message?'<div class="alert">'+esc(this.message)+'</div>':'')+(this.loading?'<div class="notice">Probíhá požadavek…</div>':'')+this[this.tab]()+(/^https?:\/\//i.test(this.config?.tablet_url||'')?'<div class="foot"><a target="_blank" rel="noopener" href="'+esc(this.config.tablet_url)+'">Pokročilé nastavení na tabletu</a></div>':'')+'</div></ha-card>';
  this.shadowRoot.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{this.tab=b.dataset.tab;this.render();});
  this.shadowRoot.querySelectorAll('[data-day]').forEach(b=>b.onclick=()=>{this.day=Number(b.dataset.day);this.render();});
  this.shadowRoot.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>this.action(b.dataset.key,b.dataset.value));
  this.shadowRoot.querySelectorAll('[data-select]').forEach(b=>b.onchange=()=>this.action(b.dataset.select,b.value));
  const m=this.shadowRoot.querySelector('#manual-slider');if(m)m.oninput=()=>{this.manualDraft=Number(m.value);this.shadowRoot.querySelector('#manual-value').textContent=m.value+' %';};
  const r=this.shadowRoot.querySelector('#max-slider');if(r){r.oninput=()=>this.shadowRoot.querySelector('#max-value').textContent=r.value+' %';r.onchange=()=>this.action('max',r.value);}
  this.updateNowMarker();
 }
}
if(!customElements.get('lumenize-terarium-card'))customElements.define('lumenize-terarium-card',LumenizeCard);
window.customCards=window.customCards||[];window.customCards.push({type:'lumenize-terarium-card',name:'LumenIZE Terárium',description:'Přehled, světelný plán, režimy a chyby svítidla'});
})();
