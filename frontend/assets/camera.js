/* EZLA Live Camera (V3.1) — fast path: small frames, streamed answers, scene-change detection, model warm-up. */
(()=>{
const $=id=>document.getElementById(id);
const MODES={fast:{px:320,q:.6,gap:500,refresh:30000},balanced:{px:448,q:.7,gap:1200,refresh:20000},detailed:{px:640,q:.8,gap:2500,refresh:15000}};
let stream=null,running=false,busy=false,abort=null,mode='fast',lastSig=null,lastRun=0,loopId=0,pending=false;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const status=t=>{$('camStatus').textContent=t};
function pill(kind,text){const p=$('camLive');p.className='cam-pill'+(kind?' '+kind:'');p.innerHTML='<i></i>'+text}
function cap(t){$('camCaption').textContent=t}
async function loadHistory(){try{const r=await (await fetch('/api/camera/log')).json();const box=$('camLog');box.innerHTML='';(r.items||[]).slice(0,8).reverse().forEach(i=>addRow(new Date(i.ts*1000),i.answer))}catch(e){}}
function addRow(d,t){const box=$('camLog'),r=document.createElement('div');r.innerHTML='<time></time><span></span>';r.firstChild.textContent=d.toLocaleString([], {day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});r.lastChild.textContent=t;box.prepend(r);while(box.children.length>8)box.lastChild.remove()}
window.clearCameraLog=async function(){if(!confirm('Delete all saved camera replies?'))return;await fetch('/api/camera/log',{method:'DELETE'});$('camLog').innerHTML='';status('Camera history cleared.')};
function log(t){const box=$('camLog');if(!box||!t)return;const d=document.createElement('div');d.innerHTML='<time></time><span></span>';d.firstChild.textContent=new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',second:'2-digit'});d.lastChild.textContent=t;box.prepend(d);while(box.children.length>5)box.lastChild.remove()}

/* Cheap change detector: a 24×18 grayscale thumbnail compared with the last analysed one. */
const sigCanvas=document.createElement('canvas');sigCanvas.width=24;sigCanvas.height=18;
function signature(v){const c=sigCanvas.getContext('2d',{willReadFrequently:true});c.drawImage(v,0,0,24,18);const d=c.getImageData(0,0,24,18).data,s=new Uint8Array(432);for(let i=0,j=0;i<d.length;i+=4,j++)s[j]=(d[i]*3+d[i+1]*6+d[i+2])/10;return s}
function changed(sig){if(!lastSig)return true;let t=0;for(let i=0;i<sig.length;i++)t+=Math.abs(sig[i]-lastSig[i]);return t/sig.length>4}

function grab(px,q){const v=$('camVideo'),c=$('camCanvas'),k=Math.min(1,px/Math.max(v.videoWidth,v.videoHeight));c.width=Math.max(16,Math.round(v.videoWidth*k));c.height=Math.max(16,Math.round(v.videoHeight*k));c.getContext('2d').drawImage(v,0,0,c.width,c.height);return c.toDataURL('image/jpeg',q).split(',')[1]}

async function analyse(){
  const v=$('camVideo');if(busy||!stream||v.readyState<2||!v.videoWidth)return;
  busy=true;abort=new AbortController();const m=MODES[mode],t0=performance.now();let sig=null;
  try{
    sig=signature(v);pill('busy','Analysing');
    const image=grab(m.px,m.q);
    const r=await fetch('/api/vision/live',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({image,prompt:$('camPrompt').value.trim()||'What is in front of the camera?',mode}),signal:abort.signal});
    if(!r.ok){const d=await r.json().catch(()=>({}));throw new Error(d.error||'Request failed ('+r.status+')')}
    const rd=r.body.getReader(),dec=new TextDecoder();let txt='',first=null;
    for(;;){const {done,value}=await rd.read();if(done)break;if(first===null)first=(performance.now()-t0)/1000;txt+=dec.decode(value,{stream:true});cap(txt.trim())}
    txt=txt.trim();lastSig=sig;lastRun=Date.now();
    if(/^\[.*(Ollama|Vision).*\]$/s.test(txt)){status(txt.slice(1,-1))}
    else{log(txt);if($('camSave').checked&&txt)fetch('/api/camera/log',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answer:txt,prompt:$('camPrompt').value,mode})});status(`Answered in ${((performance.now()-t0)/1000).toFixed(1)} s · first words after ${first===null?'–':first.toFixed(1)} s · ${mode} mode`)}
  }catch(e){if(e.name!=='AbortError'){status('Analysis error: '+e.message);cap('')}}
  finally{busy=false;abort=null;pill(running?'live':'',running?'Live':'Paused')}
}

async function loop(id){
  while(running&&id===loopId){
    const v=$('camVideo'),m=MODES[mode];
    if(v.readyState>=2&&v.videoWidth&&!busy){
      let go=pending;pending=false;
      if(!go){const sig=signature(v);go=changed(sig)||Date.now()-lastRun>m.refresh;if(!go&&!busy)status('Scene unchanged — waiting for movement')}
      if(go)await analyse();
    }
    await sleep(m.gap);
  }
}

window.openCamera=async function(){
  const dlg=$('camDlg');if(!dlg.open)dlg.showModal();
  loadHistory();
  if(stream)return;
  status('Requesting camera permission…');
  try{
    stream=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:640},height:{ideal:480},frameRate:{ideal:15,max:30}},audio:false});
    $('camVideo').srcObject=stream;pill('','Ready');status('Camera ready. Warming up the vision model…');
    fetch('/api/vision/warm',{method:'POST'}).then(r=>r.json()).then(d=>{if(stream)status(d.error?d.error:'Camera ready · vision model loaded. Press Start live.')}).catch(()=>{});
  }catch(e){status('Could not open the camera: '+(e.name==='NotAllowedError'?'permission denied':e.message))}
};
window.startLiveCamera=async function(){
  if(!stream){await window.openCamera();if(!stream)return}
  if(running)return;running=true;loopId++;$('camStart').disabled=true;$('camStop').disabled=false;pill('live','Live');status('Live analysis running…');loop(loopId);
};
window.stopLiveCamera=function(){running=false;loopId++;if(abort)abort.abort();$('camStart').disabled=false;$('camStop').disabled=true;pill('','Paused');status('Live analysis paused.')};
window.askCameraOnce=async function(){if(!stream){await window.openCamera();if(!stream)return}if(busy)return;lastSig=null;await analyse()};
window.closeCamera=function(){window.stopLiveCamera();if(stream){stream.getTracks().forEach(t=>t.stop());stream=null}$('camVideo').srcObject=null;cap('');pill('','Off');status('Camera is off.');if($('camDlg').open)$('camDlg').close()};
document.addEventListener('DOMContentLoaded',()=>{});
$('camDlg').addEventListener('cancel',e=>{e.preventDefault();window.closeCamera()});
$('camMode').addEventListener('click',e=>{const b=e.target.closest('button[data-m]');if(!b)return;mode=b.dataset.m;[...$('camMode').children].forEach(x=>x.classList.toggle('on',x===b));pending=true;status('Mode: '+mode)});
$('camPrompt').addEventListener('change',()=>{pending=true;lastSig=null});
window.addEventListener('pagehide',()=>{if(stream)stream.getTracks().forEach(t=>t.stop())});
})();
