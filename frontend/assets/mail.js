/* EZLA Mail workspace (V3.1): Gmail inbox, reader, compose and local-AI writing help. All message text is rendered escaped. */
(()=>{
const $=id=>document.getElementById(id);
const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const J=(u,b)=>fetch(u,{method:b===undefined?'GET':'POST',headers:{'Content-Type':'application/json'},body:b===undefined?undefined:JSON.stringify(b)}).then(async r=>{const d=await r.json().catch(()=>({}));if(!r.ok&&!d.error)d.error='Request failed ('+r.status+')';return d}).catch(e=>({error:'Network error: '+e.message}));
const P={inbox:'<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',mail:'<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',star:'<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',send:'<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',file:'<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/>',alert:'<circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/>',trash:'<path d="M3 6h18M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M10 11v6M14 11v6M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>',archive:'<rect x="2" y="3" width="20" height="5" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8M10 12h4"/>',reply:'<polyline points="9 17 4 12 9 7"/><path d="M20 18v-2a4 4 0 0 0-4-4H4"/>',refresh:'<path d="M3 12a9 9 0 0 1 15-6.7L21 8M21 3v5h-5M21 12a9 9 0 0 1-15 6.7L3 16M3 21v-5h5"/>',pen:'<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/>',x:'<path d="M18 6 6 18M6 6l12 12"/>',sparkles:'<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 15l.7 1.8 1.8.7-1.8.7L19 20l-.7-1.8-1.8-.7 1.8-.7z"/>',back:'<path d="M19 12H5M12 19l-7-7 7-7"/>',layers:'<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',clip:'<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',dot:'<circle cx="12" cy="12" r="4"/>'};
const ico=n=>`<svg class="mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${P[n]}</svg>`;
const BOXES=[['inbox','Inbox','inbox'],['unread','Unread','mail'],['starred','Starred','star'],['sent','Sent','send'],['drafts','Drafts','file'],['spam','Spam','alert'],['trash','Trash','trash'],['all','All mail','layers']];
let S={box:'inbox',q:'',next:'',items:[],cur:null,msg:null,st:null,loading:false},C={reply:null,quote:''},aiAbort=null,sumAbort=null;

const hue=s=>{let h=0;for(const c of String(s||'?'))h=(h*31+c.charCodeAt(0))%360;return h};
const av=(name,email)=>`<span class="m-av" style="background:hsl(${hue(email||name)} 52% 46%)">${E((name||email||'?').trim()[0]?.toUpperCase()||'?')}</span>`;
function shortDate(ts){if(!ts)return'';const d=new Date(ts),n=new Date();if(d.toDateString()===n.toDateString())return d.toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'});if(d.getFullYear()===n.getFullYear())return d.toLocaleDateString([], {day:'numeric',month:'short'});return d.toLocaleDateString([], {day:'2-digit',month:'2-digit',year:'2-digit'})}
function toast(t){const e=document.createElement('div');e.className='m-toast';e.textContent=t;document.body.appendChild(e);setTimeout(()=>e.remove(),2600)}
const link=l=>E(l).replace(/(https?:\/\/[^\s<]+[^\s<.,;:!?)\]])/g,'<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');
const bodyHtml=t=>String(t||'').split('\n').map(l=>`<div${/^\s*>/.test(l)?' class="q"':''}>${link(l)||'&nbsp;'}</div>`).join('');

function build(){
  if($('mailapp'))return;
  const el=document.createElement('div');el.id='mailapp';el.className='mail';el.hidden=true;
  el.innerHTML=`<aside class="m-rail"><button class="m-back-app" id="mExit">${ico('back')} Back to chat</button>
    <div class="m-title"><span class="logo-tile"><img src="/assets/ezla-logo.png" alt=""></span>Mail</div>
    <button class="pri m-compose" id="mNew">${ico('pen')} Compose</button>
    <nav class="m-boxes" id="mBoxes">${BOXES.map(([k,n,i])=>`<button data-b="${k}" class="${k==='inbox'?'on':''}">${ico(i)}<span>${n}</span><span class="cnt" id="mc-${k}"></span></button>`).join('')}</nav>
    <div class="m-acct" id="mAcct"></div></aside>
  <section class="m-list"><div class="m-search"><input id="mQ" placeholder="Search mail  (try from:name or is:unread)" autocomplete="off" aria-label="Search mail"><button id="mRefresh" title="Refresh" aria-label="Refresh">${ico('refresh')}</button></div>
    <div id="mBanner"></div><div class="m-items" id="mItems"></div></section>
  <section class="m-read" id="mRead"></section>`;
  document.body.appendChild(el);
  const dlg=document.createElement('dialog');dlg.id='mComp';dlg.className='m-comp';
  dlg.innerHTML=`<div class="m-ch"><h3 id="mCT">New message</h3><button id="mCX" title="Close" aria-label="Close">${ico('x')}</button></div>
  <div class="m-cb">
   <div class="m-field"><label for="mTo">To</label><input id="mTo" autocomplete="off" placeholder="name@example.com, another@example.com"><button class="lnk" id="mCcBtn" type="button">Cc / Bcc</button></div>
   <div class="m-field" id="mCcRow" hidden><label for="mCc">Cc</label><input id="mCc" autocomplete="off"></div>
   <div class="m-field" id="mBccRow" hidden><label for="mBcc">Bcc</label><input id="mBcc" autocomplete="off"></div>
   <div class="m-field"><label for="mSubj">Subject</label><input id="mSubj" autocomplete="off"></div>
   <div class="m-ai"><span style="display:flex;gap:6px;align-items:center;font-size:12px;font-weight:700;color:var(--a)">${ico('sparkles')} EZLA</span>
     <select id="mTone" aria-label="Tone"><option value="friendly">Friendly</option><option value="professional">Professional</option><option value="formal">Formal</option><option value="brief and direct">Brief</option></select>
     <button class="go" id="mAiDraft" type="button">Draft</button><button id="mAiImp" type="button">Improve</button><button id="mAiShort" type="button">Shorten</button><button id="mAiSubj" type="button">Subject</button><button id="mAiStop" type="button" hidden>Stop</button></div>
   <div class="m-instr" id="mInstr"><textarea id="mInstrT" placeholder="Tell EZLA what to write — e.g. “Ask Ravi to move Friday’s meeting to Monday”"></textarea></div>
   <textarea id="mBody" placeholder="Write your message…" aria-label="Message"></textarea>
   <details class="m-sig"><summary>Signature</summary><textarea id="mSig" placeholder="Added under every email you send from here"></textarea></details>
  </div>
  <div class="m-cf"><span class="st" id="mCSt">Nothing is sent until you press Send.</span><button id="mCCancel" type="button">Discard</button><button class="pri" id="mSend" type="button">${ico('send')} Send</button></div>`;
  document.body.appendChild(dlg);
  wire();
}

function wire(){
  $('mExit').onclick=closeMail;$('mNew').onclick=()=>compose();
  $('mBoxes').onclick=e=>{const b=e.target.closest('button[data-b]');if(!b)return;S.box=b.dataset.b;[...$('mBoxes').children].forEach(x=>x.classList.toggle('on',x===b));$('mailapp').classList.remove('reading');S.cur=null;showEmpty();loadList(true)};
  $('mRefresh').onclick=()=>{loadStatus();loadList(true)};
  let t;$('mQ').oninput=()=>{clearTimeout(t);t=setTimeout(()=>{S.q=$('mQ').value.trim();loadList(true)},380)};
  $('mItems').onclick=e=>{const s=e.target.closest('.m-star');if(s){e.stopPropagation();const it=S.items.find(x=>x.id===s.dataset.id);if(it)act(it.starred?'unstar':'star',it.id);return}
    if(e.target.closest('.m-more')){loadList(false);return}const r=e.target.closest('.m-item');if(r)openMsg(r.dataset.id)};
  $('mCX').onclick=e=>{e.preventDefault();closeComp()};
  $('mCCancel').onclick=e=>{e.preventDefault();closeComp()};
  $('mComp').addEventListener('click',e=>{if(e.target===$('mComp'))closeComp()});
  // closeComp() owns cleanup; avoid an asynchronous close-event callback racing a fast reopen.
  $('mComp').addEventListener('cancel',e=>{e.preventDefault();closeComp()});
  $('mCcBtn').onclick=()=>{$('mCcRow').hidden=$('mBccRow').hidden=false;$('mCcBtn').hidden=true};
  $('mSend').onclick=send;
  $('mAiDraft').onclick=()=>aiDraft();$('mAiImp').onclick=()=>aiEdit('improve');$('mAiShort').onclick=()=>aiEdit('shorten');$('mAiSubj').onclick=aiSubject;$('mAiStop').onclick=stopAi;
  $('mSig').onchange=()=>J('/api/mail/prefs',{signature:$('mSig').value});
  document.addEventListener('keydown',e=>{const app=$('mailapp');if(!app||app.hidden)return;const typing=/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName);
    if($('mComp').open)return;if(e.key==='Escape'){if(app.classList.contains('reading')&&window.innerWidth<=1100)app.classList.remove('reading');else closeMail()}
    else if(!typing&&e.key==='c'&&!e.ctrlKey&&!e.metaKey){e.preventDefault();compose()}else if(!typing&&e.key==='/'){e.preventDefault();$('mQ').focus()}});
}

async function loadStatus(){
  S.st=await J('/api/mail/status');const s=S.st;
  $('mAcct').innerHTML=s.connected?`<b>${E(s.name||s.email)}</b><span>${E(s.email)}</span>`:'<b>Not connected</b>';
  $('mc-inbox').textContent=s.unread>0?s.unread:'';$('mSig').value=s.signature||'';
  const nb=document.querySelector('#side .nav-badge');if(nb){nb.textContent=s.unread>0?(s.unread>99?'99+':s.unread):'';nb.hidden=!(s.unread>0)}
  $('mBanner').innerHTML=(s.connected&&!s.can_manage)?`<div class="m-banner"><span>Turn on mail management to mark as read, star, archive and delete from EZLA.</span><button id="mEnable">Enable</button></div>`:'';
  const en=$('mEnable');if(en)en.onclick=enableManage;
}
async function enableManage(){toast('Configure SMTP/IMAP in Settings → Account & mail.');}

async function loadList(reset){
  if(S.loading)return;S.loading=true;if(reset){S.next='';S.items=[];$('mItems').innerHTML='<div class="m-skel"></div>'.repeat(7)}
  const qs=new URLSearchParams({box:S.box,q:S.q,page:S.next,limit:25});const r=await J('/api/mail/list?'+qs);S.loading=false;
  if(r.error){$('mItems').innerHTML=`<div class="m-msg"><b>Couldn’t load mail</b>${E(r.error)}<br><br><button class="m-more" id="mRetry">Try again</button></div>`;$('mRetry').onclick=()=>loadList(true);return}
  S.items=S.items.concat(r.messages||[]);S.next=r.next||'';renderList();
}
function renderList(){
  const box=$('mItems');
  if(!S.items.length){box.innerHTML=`<div class="m-msg"><b>${S.q?'No results':'Nothing here'}</b>${S.q?'Try a different search.':'This folder is empty.'}</div>`;return}
  box.innerHTML=S.items.map(m=>`<div class="m-item${m.unread?' unread':''}${m.id===S.cur?' on':''}" data-id="${E(m.id)}">${av(m.from_name,m.from_email)}<span class="m-from">${E(m.from_name||m.from_email||'(unknown)')}</span><span class="m-date">${shortDate(m.ts)}</span><span class="m-subj">${E(m.subject)}</span><span class="m-snip">${E(m.snippet)}</span><button class="m-star${m.starred?' on':''}" data-id="${E(m.id)}" title="Star" aria-label="Star">${ico('star')}</button></div>`).join('')+(S.next?'<button class="m-more">Load more</button>':'');
}
function showEmpty(){$('mRead').innerHTML=`<div class="m-empty"><span class="logo-tile"><img src="/assets/ezla-logo.png" alt=""></span><b style="color:var(--t);font-size:16px">Select a message</b><span>Or press <kbd>C</kbd> to write a new one.</span></div>`}

async function openMsg(id){
  S.cur=id;$('mailapp').classList.add('reading');renderList();
  $('mRead').innerHTML='<div class="m-msg">Opening…</div>';
  const m=await J('/api/mail/message/'+encodeURIComponent(id));
  if(m.error){$('mRead').innerHTML=`<div class="m-tool"><button class="m-backbtn" id="mBk" aria-label="Back">${ico('back')}</button></div><div class="m-msg"><b>Couldn’t open this message</b>${E(m.error)}</div>`;$('mBk').onclick=()=>$('mailapp').classList.remove('reading');return}
  S.msg=m;const it=S.items.find(x=>x.id===id);if(it&&m.marked_read){it.unread=false;renderList();if(S.st&&S.st.unread>0){S.st.unread--;$('mc-inbox').textContent=S.st.unread||''}}
  const d=new Date(m.date);
  $('mRead').innerHTML=`<div class="m-tool"><button class="m-backbtn" id="mBk" aria-label="Back">${ico('back')}</button>
    <button class="ai" id="aReply">${ico('reply')} Reply</button><button class="ai" id="aAi">${ico('sparkles')} Reply with EZLA</button><button class="ai" id="aSum">${ico('sparkles')} Summarize</button><span class="sp"></span>
    <button id="aStar" title="${m.starred?'Unstar':'Star'}" aria-label="Star" style="${m.starred?'color:#f0a020':''}">${ico('star')}</button><button id="aUnread" title="Mark unread" aria-label="Mark unread">${ico('mail')}</button><button id="aArc" title="Archive" aria-label="Archive">${ico('archive')}</button><button id="aDel" title="Move to trash" aria-label="Trash">${ico('trash')}</button></div>
    <div class="m-head"><h2>${E(m.subject)}</h2><div class="m-who">${av(m.from_name,m.from_email)}<div><b>${E(m.from_name||m.from_email)}</b><small>${E(m.from_email)} · to ${E(m.to||'me')}${m.cc?' · cc '+E(m.cc):''}</small><small>${isNaN(d)?E(m.date):d.toLocaleString([], {dateStyle:'medium',timeStyle:'short'})}</small></div></div></div>
    <div id="mSum"></div>${m.attachments?.length?`<div class="m-atts">${m.attachments.map(a=>`<span>${ico('clip')}${E(a.name)}</span>`).join('')}<span style="border:0;background:none;color:var(--m)">Attachments are not yet displayed in this IMAP reader</span></div>`:''}
    <div class="m-body">${bodyHtml(m.body||'(This message has no readable text.)')}</div>
    <div class="m-quick"><button id="qReply">${ico('reply')} Reply</button></div>`;
  $('mBk').onclick=()=>$('mailapp').classList.remove('reading');
  $('aReply').onclick=$('qReply').onclick=()=>compose({reply:m});$('aAi').onclick=()=>compose({reply:m,ai:true});$('aSum').onclick=summarize;
  $('aStar').onclick=()=>act(m.starred?'unstar':'star',m.id);$('aUnread').onclick=()=>act('unread',m.id);$('aArc').onclick=()=>act('archive',m.id);$('aDel').onclick=()=>act('trash',m.id);
}

async function act(action,id){
  if(!S.st?.can_manage){toast('Enable mail management first (button above the list).');return}
  const r=await J('/api/mail/action',{id,action});
  if(r.error){toast(r.error);return}
  const it=S.items.find(x=>x.id===id);
  if(action==='star'||action==='unstar'){if(it)it.starred=action==='star';if(S.msg&&S.msg.id===id)S.msg.starred=action==='star';renderList();if(S.cur===id&&S.msg)$('aStar').style.color=S.msg.starred?'#f0a020':'';toast(action==='star'?'Starred':'Star removed')}
  else if(action==='unread'){if(it){it.unread=true;renderList()}toast('Marked as unread');loadStatus()}
  else{S.items=S.items.filter(x=>x.id!==id);if(S.cur===id){S.cur=null;$('mailapp').classList.remove('reading');showEmpty()}renderList();toast(action==='trash'?'Moved to trash':'Archived');loadStatus()}
}

/* ---------- AI helpers (local model; the email is sent only to your own Ollama) ---------- */
async function stream(body,onChunk,ctl){
  const r=await fetch('/api/mail/ai',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:ctl.signal});
  if(!r.ok){const d=await r.json().catch(()=>({}));throw new Error(d.error||'The writing assistant is unavailable.')}
  const rd=r.body.getReader(),dc=new TextDecoder();let t='';for(;;){const{done,value}=await rd.read();if(done)break;t+=dc.decode(value,{stream:true});onChunk(t)}
  if(/^\[(Cannot reach|Ollama)/.test(t.trim()))throw new Error(t.trim().slice(1,-1));return t.trim()}
async function summarize(){
  const m=S.msg;if(!m)return;const box=$('mSum');box.innerHTML='<div class="m-sum"><h4>'+ico('sparkles')+' Summary</h4><span id="mSumT">Reading…</span></div>';
  if(sumAbort)sumAbort.abort();sumAbort=new AbortController();
  try{await stream({task:'summarize',email:`From: ${m.from}\nSubject: ${m.subject}\n\n${m.body}`},t=>{$('mSumT').textContent=t},sumAbort)}catch(e){if(e.name!=='AbortError')$('mSumT').textContent=e.message}
}
const draftText=()=>{const b=$('mBody').value;return C.quote&&b.endsWith(C.quote)?b.slice(0,-C.quote.length).trim():b.trim()};
const setDraft=t=>{$('mBody').value=t+(C.quote||'')};
function aiBusy(on){['mAiDraft','mAiImp','mAiShort','mAiSubj'].forEach(i=>{const el=$(i);if(el)el.disabled=on});const stop=$('mAiStop');if(stop)stop.hidden=!on;const status=$('mCSt');if(status)status.textContent=on?'EZLA is writing…':'Nothing is sent until you press Send.'}
function stopAi(){if(aiAbort){aiAbort.abort();aiAbort=null}aiBusy(false)}
async function runAi(body,onText){stopAi();aiAbort=new AbortController();aiBusy(true);try{await stream(body,onText,aiAbort)}catch(e){if(e.name!=='AbortError')$('mCSt').textContent=e.message;aiAbort=null;if(e.name!=='AbortError')return}aiBusy(false);aiAbort=null}
async function aiDraft(){
  const ins=$('mInstrT').value.trim(),rep=C.reply;
  if(!rep&&!ins){$('mInstr').classList.add('on');$('mInstrT').focus();$('mCSt').textContent='Describe what to write, then press Draft.';return}
  if(!rep)$('mInstr').classList.add('on');
  await runAi({task:rep?'reply':'compose',tone:$('mTone').value,instruction:ins,email:rep?`From: ${rep.from}\nSubject: ${rep.subject}\n\n${rep.body}`:''},t=>setDraft(t));
}
async function aiEdit(task){const d=draftText();if(!d){$('mCSt').textContent='Write or draft something first.';return}await runAi({task,tone:$('mTone').value,draft:d},t=>setDraft(t))}
async function aiSubject(){const d=draftText();if(!d){$('mCSt').textContent='Write the message first.';return}await runAi({task:'subject',draft:d},t=>{$('mSubj').value=t.replace(/^["'“]|["'”]$/g,'').slice(0,150)})}

/* ---------- compose / send ---------- */
function closeComp(){
  stopAi();
  const d=$('mComp');
  if(!d)return;
  // Close the native dialog AND detach it from the document. Detaching removes
  // any stale top-layer/backdrop state in embedded WebViews that mishandle close().
  try{if(d.open)d.close()}catch(e){}
  try{d.removeAttribute('open');d.remove()}catch(e){}
  C={reply:null,quote:''};
  J('/api/mail/draft/state',{open:false});
  // Restore focus to the mail workspace, never leave focus trapped in a detached dialog.
  const back=$('mRead');if(back&&back.isConnected)back.focus?.();
}

function compose(o={}){
  const m=o.reply;C={reply:m||null,quote:''};
  $('mCT').textContent=m?'Reply':'New message';
  $('mTo').value=m?(m.reply_to&&m.reply_to.includes('@')?m.reply_to:m.from_email||m.from):'';
  $('mCc').value=$('mBcc').value='';$('mCcRow').hidden=$('mBccRow').hidden=true;$('mCcBtn').hidden=false;
  $('mSubj').value=m?(/^re:/i.test(m.subject)?m.subject:'Re: '+m.subject):'';
  $('mInstrT').value='';$('mInstr').classList.toggle('on',!m);
  if(m){const d=new Date(m.date),when=isNaN(d)?m.date:d.toLocaleString([], {dateStyle:'medium',timeStyle:'short'});C.quote='\n\nOn '+when+', '+(m.from_name||m.from_email)+' wrote:\n'+(m.body||'').split('\n').slice(0,40).map(l=>'> '+l).join('\n')}
  $('mBody').value=(o.text?o.text.trim():'')+C.quote;aiBusy(false);
  const dlg=$('mComp');
  // closeComp() detaches the native dialog to clear WebView top-layer state.
  // Reattach the same node so its event handlers remain intact.
  if(!dlg.isConnected)document.body.appendChild(dlg);
  if(!dlg.open)dlg.showModal();
  dlg.hidden=false;
  setTimeout(()=>{if(!dlg.isConnected||!dlg.open)return;if(o.text){$('mCSt').textContent='Draft ready — review it, then press Send.';$('mBody').focus();$('mBody').setSelectionRange(0,0)}else if(o.ai){aiDraft()}else{(m?$('mBody'):$('mTo')).focus();if(m)$('mBody').setSelectionRange(0,0)}},60);
}
async function send(){
  const to=$('mTo').value.trim();if(!to){$('mCSt').textContent='Add a recipient.';$('mTo').focus();return}
  let body=$('mBody').value.trim();if(!body){$('mCSt').textContent='The message is empty.';return}
  const sig=$('mSig').value.trim();if(sig&&!body.includes(sig))body+='\n\n-- \n'+sig;
  if(!$('mSubj').value.trim()&&!confirm('Send without a subject?'))return;
  $('mSend').disabled=true;$('mCSt').textContent='Sending…';const m=C.reply;
  if(!confirm('Send this email now?\n\nTo: '+to+'\nSubject: '+($('mSubj').value||'(no subject)')+'\n\nPlease review the full message before confirming.'))return;
  const r=await J('/api/mail/send',{to,cc:$('mCc').value,bcc:$('mBcc').value,subject:$('mSubj').value,body,confirmed:true,in_reply_to:m?.message_id||'',references:m?.references||'',thread_id:m?.threadId||''});
  $('mSend').disabled=false;
  if(r.error){$('mCSt').textContent=r.error;return}
  closeComp();toast('Message sent');if(S.box==='sent')loadList(true);
}

/* ---------- open / close ---------- */
async function openMail(){
  build();const app=$('mailapp');app.hidden=false;document.body.dataset.mail='1';document.body.classList.add('mail-open');
  if(window.side)window.side.classList.add('h');if(typeof window.closeAll==='function')window.closeAll();
  showEmpty();await loadStatus();
  if(!S.st.connected){$('mItems').innerHTML=`<div class="m-msg"><b>Connect your mailbox to use Mail</b>Add your mailbox address, SMTP/IMAP servers and app password in Settings → Account &amp; mail.<br><br><button class="pri m-more" id="mConn">Open settings</button></div>`;$('mConn').onclick=()=>{closeMail();window.sheetAccount&&window.sheetAccount()};return}
  loadList(true);
}
function closeMail(){
  // The compose dialog is a separate top-layer element, so hiding #mailapp alone cannot dismiss it.
  closeComp();
  const a=$('mailapp');if(a){a.classList.remove('reading');a.hidden=true;}
  delete document.body.dataset.mail;
  document.body.classList.remove('mail-open');
  if(document.activeElement&&document.activeElement.blur)document.activeElement.blur();
}
/* ---------- talk to your mail: EZLA prepares a draft from voice/text; sending still needs your go-ahead ---------- */
async function openDraft(d){
  build();const m=await J('/api/mail/message/'+encodeURIComponent(d.id)+'?mark_read=0');
  if(m.error){toast(m.error);return}
  compose({reply:m,text:d.body});
}
async function pendingPoll(){
  if(document.visibilityState==='hidden')return;
  const r=await J('/api/mail/pending');if(r.error)return;
  if(r.draft)await openDraft(r.draft);
  if(r.action==='send'&&$('mComp')?.open)send();
  if(r.action==='discard'&&$('mComp')?.open){closeComp();toast('Draft discarded')}
}
setInterval(pendingPoll,1500);
window.openMail=openMail;window.closeMail=closeMail;
/* unread badge in the sidebar, refreshed quietly */
async function badge(){try{const s=await J('/api/mail/status');const nb=document.querySelector('#side .nav-badge');if(nb&&!s.error){nb.textContent=s.unread>0?(s.unread>99?'99+':s.unread):'';nb.hidden=!(s.unread>0)}}catch(e){}}
setTimeout(badge,4000);setInterval(()=>{if(document.visibilityState==='visible')badge()},180000);
})();
