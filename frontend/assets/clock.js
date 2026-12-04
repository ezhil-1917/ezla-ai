/* EZLA Alarms & reminders panel + on-screen ringing banner (V3.1). Sound and pop-ups come from the backend (system/alarm.py). */
(()=>{
const $=id=>document.getElementById(id);
const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const J=(u,b)=>fetch(u,{method:b===undefined?'GET':'POST',headers:{'Content-Type':'application/json'},body:b===undefined?undefined:JSON.stringify(b)}).then(r=>r.json());
const SVG=p=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
const ALARM=SVG('<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2 2"/><path d="M5 3 2 6M22 6l-3-3"/>'),BELL=SVG('<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>'),TRASH=SVG('<path d="M3 6h18M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M10 11v6M14 11v6M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>');
let kind='alarm',data=null;
const REC={'':'Once',daily:'Every day',weekdays:'Weekdays (Mon–Fri)','days:5,6':'Weekends',weekly:'Every week'};
const two=n=>String(n).padStart(2,'0');
function fmt(ts){const d=new Date(ts*1000),n=new Date(),tm=d.toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'}),a=new Date(n.getFullYear(),n.getMonth(),n.getDate()),b=new Date(d.getFullYear(),d.getMonth(),d.getDate()),diff=Math.round((b-a)/864e5);
  return (diff===0?'Today':diff===1?'Tomorrow':d.toLocaleDateString([], {weekday:'short',day:'numeric',month:'short'}))+' · '+tm}

async function load(){try{data=await J('/api/alarms')}catch(e){data={items:[],caps:{},ringing:null}}}
function warn(c){const w=[];if(c&&c.notify===false)w.push('Desktop pop-ups need <code>sudo apt install libnotify-bin</code>');if(c&&c.sound===false)w.push('Alarm sound needs <code>sudo apt install pulseaudio-utils</code> (or PipeWire’s <code>pipewire-bin</code>)');return w.length?`<div class="ck-warn">${w.join('<br>')}</div>`:''}
function view(){
  const d=data,items=d.items||[],now=new Date(),def=new Date(now.getTime()+3600e3);
  const rows=items.length?items.map(t=>`<div class="ck-item"><span class="ck-ic">${t.kind==='alarm'?ALARM:BELL}</span><div class="ck-it"><b>${E(t.name)}</b><small>${fmt(t.due)}${t.recur?' · '+E(REC[t.recur]||'Repeats'):''}</small></div><button data-del="${t.id}" title="Delete" aria-label="Delete">${TRASH}</button></div>`).join(''):'<div class="ck-empty">Nothing scheduled yet.<br>Add an alarm above, or just tell EZLA: “wake me at 6:30am”.</div>';
  return `<div class="ck">${warn(d.caps)}
  <div class="ck-tabs" id="ckTabs"><button data-k="alarm" class="${kind==='alarm'?'on':''}">Alarm</button><button data-k="reminder" class="${kind==='reminder'?'on':''}">Reminder</button></div>
  <div class="ck-form">
    <label>Time<input type="time" id="ckTime" value="${two(def.getHours())}:00"></label>
    <label>Repeat<select id="ckRec"><option value="">Once</option><option value="daily">Every day</option><option value="weekdays">Weekdays (Mon–Fri)</option><option value="days:5,6">Weekends</option><option value="weekly">Every week</option></select></label>
    <label>Date<input type="date" id="ckDate" value="${now.getFullYear()}-${two(now.getMonth()+1)}-${two(now.getDate())}"></label>
    <label>Label<input id="ckLabel" placeholder="${kind==='alarm'?'Wake up':'What should I remind you about?'}" maxlength="120"></label>
    <button class="pri full" id="ckAdd" style="padding:11px">Add ${kind}</button>
  </div>
  <div class="ck-nl"><input id="ckText" placeholder="Or type it: “alarm weekdays 7am gym” · “remind me in 20 minutes”"><button id="ckGo">Set</button></div>
  <p class="hint" id="ckMsg"></p>
  <div class="grp" style="margin:0">${rows}</div>
  <div class="ck-set"><label style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="ckVoice" ${d.voice!=='0'?'checked':''} style="width:auto;margin:0"> Speak reminders aloud</label>
    <label style="display:flex;gap:6px;align-items:center">Ring for <select id="ckRing">${[30,60,120,300].map(s=>`<option value="${s}" ${+d.ring_seconds===s?'selected':''}>${s<120?s+' sec':s/60+' min'}</option>`).join('')}</select></label>
    <button id="ckTest">Test alarm</button></div>
  <p class="hint">Alarms ring on this laptop through a desktop notification and sound while EZLA is running in the background (it starts with your login if you ran <code>install_autostart.sh</code>). Alarms do not wake a suspended laptop.</p></div>`}

async function open(){await load();window.showSheet('Alarms & reminders',view());bind()}
async function refresh(keepMsg){const m=$('ckMsg')?.textContent;await load();const sh=$('sh');if(!sh||!$('ckTabs'))return;const h=sh.querySelector('.sh-h').outerHTML;sh.innerHTML=h+view();bind();if(keepMsg&&m)$('ckMsg').textContent=m}
function bind(){
  $('ckTabs').onclick=e=>{const b=e.target.closest('button[data-k]');if(!b)return;kind=b.dataset.k;refresh()};
  $('ckAdd').onclick=async()=>{
    const [h,m]=($('ckTime').value||'').split(':').map(Number),dt=$('ckDate').value;if(isNaN(h)||!dt){$('ckMsg').textContent='Choose a time and a date.';return}
    const [y,mo,d]=dt.split('-').map(Number),when=new Date(y,mo-1,d,h,m,0),rec=$('ckRec').value;
    const r=await J('/api/alarms',{kind,label:$('ckLabel').value.trim(),due:when.getTime()/1000,recur:rec});
    if(r.error){$('ckMsg').textContent=r.error;return}
    await refresh();$('ckMsg').textContent=`${kind==='alarm'?'Alarm':'Reminder'} set for ${fmt(r.due)}${r.repeat?' · '+r.repeat:''}.`};
  const go=async()=>{const t=$('ckText').value.trim();if(!t)return;const r=await J('/api/alarms',{kind:/remind/i.test(t)?'reminder':kind,text:t});if(r.error){$('ckMsg').textContent=r.error;return}await refresh();$('ckMsg').textContent=`Set for ${fmt(r.due)}${r.repeat?' · '+r.repeat:''}: ${r.label}`};
  $('ckGo').onclick=go;$('ckText').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();go()}};
  $('sh').querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{await fetch('/api/tasks/'+b.dataset.del,{method:'DELETE'});refresh()});
  $('ckVoice').onchange=e=>J('/api/alarm/settings',{voice:e.target.checked?1:0});
  $('ckRing').onchange=e=>J('/api/alarm/settings',{ring_seconds:+e.target.value});
  $('ckTest').onclick=async()=>{$('ckMsg').textContent='Playing a test alarm for a few seconds…';const r=await J('/api/alarm/test',{});const c=r.caps||{};$('ckMsg').textContent=(c.notify?'Pop-up sent. ':'No pop-up tool found. ')+(c.sound?'Sound played via '+c.player+'.':'No audio player found.')};
}
window.openClock=open;

/* ----- ringing banner ----- */
let banner=null,lastKey='';
function ensureBanner(){if(banner)return banner;banner=document.createElement('div');banner.id='ringBanner';banner.hidden=true;banner.setAttribute('role','alertdialog');banner.setAttribute('aria-live','assertive');
  banner.innerHTML=`<span class="rb-ic">${ALARM}</span><div class="rb-t"><b>Alarm</b><span id="rbLabel"></span></div><button id="rbSnooze">Snooze 5 min</button><button class="pri" id="rbStop">Stop</button>`;document.body.appendChild(banner);
  $('rbStop').onclick=async()=>{await J('/api/alarm/stop',{});banner.hidden=true};
  $('rbSnooze').onclick=async()=>{await J('/api/alarm/snooze',{minutes:5});banner.hidden=true};return banner}
async function poll(){if(document.visibilityState==='hidden')return;try{const r=await J('/api/alarm/ringing');const b=ensureBanner();if(r.ringing){$('rbLabel').textContent=r.ringing.label||'';b.hidden=false;lastKey=r.ringing.since}else b.hidden=true}catch(e){}}
setInterval(poll,2500);document.addEventListener('visibilitychange',poll);
})();
