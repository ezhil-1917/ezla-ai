/* EZLA V5.3.4 Role-Based Workspace UI + Owner/Admin Console. Server-side RBAC remains authoritative. */
(()=>{
'use strict';
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(url,opt={})=>{
  const headers=new Headers(opt.headers||{});
  if(opt.body && !(opt.body instanceof FormData) && !headers.has('Content-Type')) headers.set('Content-Type','application/json');
  const r=await fetch(url,{...opt,headers,credentials:'same-origin'});
  let d; try{d=await r.json()}catch{d={error:r.statusText}}
  if(!r.ok)throw Error(d.error||`Request failed (${r.status})`);
  return d;
};
let me=null, panel=null;
const roleName=r=>({Owner:'Owner Console',Admin:'Admin Console',User:'My Workspace',Guest:'Guest Workspace'}[r]||'Workspace');
function applyRoleUI(){
 const role=me?.role||'Unknown';
 window.EZLA_ROLE=role; window.EZLA_RBAC=me;
 const side=$('side'),nav=side?.querySelector('nav');
 const slot=document.querySelector('#acctMenu .am-slot');
 if((slot||nav)&&!$('rbacOpen')){
  const b=document.createElement('button');b.id='rbacOpen';b.type='button';
  if(slot){b.className='am-item';b.setAttribute('role','menuitem');b.innerHTML='<svg class="ic"><use href="#i-shield"/></svg><span>'+esc(roleName(role))+'</span><span class="am-sub">Access</span>';}
  else b.innerHTML='<span class="rbac-dot"></span><span>'+esc(roleName(role))+'</span>';
  b.addEventListener('click',openPanel);(slot||nav).prepend(b);
 }
 const acctEmail=$('acctEmail'); if(acctEmail&&me?.email)acctEmail.textContent=me.email;
 const uname=$('uname'); if(uname)uname.textContent=me?.email?.split('@')[0]||'EZLA user';
 const sfsmall=document.querySelector('.sf-name small');if(sfsmall)sfsmall.textContent=role+' · Workspace';
 if($('vchip'))$('vchip').textContent='V5.3.5';
 const navButtons=[...(nav?.querySelectorAll('button')||[])];
 navButtons.forEach(b=>{
  const t=b.textContent.toLowerCase();
  if(role==='Guest' && /(mail|alarms|reminders|projects|code|voice|settings)/.test(t)) b.hidden=true;
  if(role!=='Owner' && t.includes('code')) b.hidden=true;
 });
 if(role==='Guest'){
  ['list','allChatsBtn','q'].forEach(id=>{if($(id))$(id).hidden=true});
  const lbl=[...document.querySelectorAll('.lbl')].find(x=>/recent/i.test(x.textContent));if(lbl)lbl.hidden=true;
  document.querySelectorAll('#bar button').forEach(b=>{if(b.id!=='go')b.hidden=true});
  if($('modelbtn'))$('modelbtn').hidden=true;
  if($('model'))$('model').hidden=true;
  if($('in'))$('in').placeholder='Temporary chat · not saved';
  if($('ezla-float'))$('ezla-float').hidden=true;
  if($('tk'))$('tk').hidden=true;
  document.querySelectorAll('main>header button').forEach(b=>{
   const a=b.getAttribute('onclick')||'';
   if(/exportChat|toggleSpk|themeMenu/.test(a))b.hidden=true;
  });
  document.querySelectorAll('#acctMenu [data-guest-hide]').forEach(b=>b.hidden=true);
 }else if(role!=='Owner'){
  if($('ezla-float')){
   const screen=[...$('ezla-float').querySelectorAll('button')].find(b=>/screen/i.test(b.textContent));
   if(screen)screen.hidden=true;
   const terminal=[...$('ezla-float').querySelectorAll('button')].find(b=>/terminal/i.test(b.textContent));
   if(terminal)terminal.hidden=true;
  }
 }
 if(role==='Unknown'){
  document.querySelectorAll('#side nav button').forEach(b=>b.hidden=true);
  if($('bar'))$('bar').hidden=true;
 }
}

/* ---------- console state & helpers ---------- */
const ICON={refresh:'<svg class="ic" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6"/></svg>',
 tab:n=>`<svg class="ic" viewBox="0 0 24 24"><use href="#i-${n}"/></svg>`};
let S={tab:'overview',data:{},errors:{},loading:false,q:'',roleF:'all',statusF:'all',ticketF:'all',auditQ:'',policyDirty:false};
const fmt=t=>t?new Date(t*1000).toLocaleString([], {dateStyle:'medium',timeStyle:'short'}):'—';
const ago=t=>{if(!t)return 'never';const s=Math.max(0,Date.now()/1000-t);if(s<90)return 'just now';if(s<3600)return Math.round(s/60)+' min ago';if(s<86400)return Math.round(s/3600)+' h ago';return Math.round(s/86400)+' d ago'};
const card=(title,desc,body,cls='')=>`<section class="rbac-card ${cls}"><h3>${title}</h3>${desc?`<p>${desc}</p>`:''}${body||''}</section>`;
const roleChip=r=>`<span class="rbac-chip ${r==='Owner'?'owner':r==='Admin'?'admin':''}">${esc(r)}</span>`;
const statusChip=s=>`<span class="rbac-chip ${s==='active'?'ok':'warn'}">${esc(s)}</span>`;

function toast(msg,err){
 const host=panel?.querySelector('.rbac-shell');if(!host)return;
 host.querySelectorAll('.rbac-toast').forEach(x=>x.remove());
 const t=document.createElement('div');t.className='rbac-toast'+(err?' err':'');t.setAttribute('role','status');t.textContent=msg;host.append(t);
 setTimeout(()=>t.remove(),err?5000:2800);
}
/* In-panel replacement for alert/confirm/prompt (those are blocked or jarring inside a modal dialog). */
function ask({title,message,confirmLabel='Confirm',danger=false,typed=null,typedLabel=''}){
 return new Promise(res=>{
  const host=panel.querySelector('.rbac-shell');
  const scrim=document.createElement('div');scrim.className='rbac-scrim';
  scrim.innerHTML=`<div class="rbac-sheet" role="alertdialog" aria-modal="true" aria-labelledby="rbacAskT"><h3 id="rbacAskT">${esc(title)}</h3><p>${esc(message)}</p>${typed!==null?`<label class="rbac-field">${esc(typedLabel||'Type to confirm')}: <b>${esc(typed)}</b><input id="rbacAskIn" autocomplete="off" spellcheck="false"></label>`:''}<div class="rbac-actions"><button class="rbac-btn" id="rbacAskNo">Cancel</button><button class="rbac-btn ${danger?'solid-danger':'primary'}" id="rbacAskYes">${esc(confirmLabel)}</button></div></div>`;
  host.append(scrim);
  const yes=scrim.querySelector('#rbacAskYes'),no=scrim.querySelector('#rbacAskNo'),inp=scrim.querySelector('#rbacAskIn');
  const done=v=>{scrim.remove();panel.removeEventListener('cancel',onCancel,true);res(v)};
  const onCancel=e=>{e.preventDefault();done(false)};
  panel.addEventListener('cancel',onCancel,true);
  if(inp){yes.disabled=true;inp.oninput=()=>{yes.disabled=inp.value!==typed};inp.onkeydown=e=>{if(e.key==='Enter'&&!yes.disabled)done(true)};inp.focus()}else yes.focus();
  yes.onclick=()=>done(true);no.onclick=()=>done(false);
  scrim.addEventListener('mousedown',e=>{if(e.target===scrim)done(false)});
 });
}
async function act(btn,fn,okMsg){
 if(btn)btn.disabled=true;
 try{const r=await fn();if(okMsg)toast(okMsg);return r}
 catch(e){toast(e.message||'Something went wrong',true)}
 finally{if(btn)btn.disabled=false}
}

/* ---------- panel shell ---------- */
function ensurePanel(){
 if(panel)return panel;
 panel=document.createElement('dialog');panel.id='rbacPanel';
 panel.setAttribute('aria-labelledby','rbacTitle');
 panel.innerHTML=`<div class="rbac-shell"><header class="rbac-head"><div><h2 id="rbacTitle">Workspace</h2><small id="rbacSubtitle">Role-based access and account controls</small></div><span id="rbacRole" class="rbac-chip"></span><button id="rbacRefresh" type="button" aria-label="Refresh" title="Refresh">${ICON.refresh}</button><button id="rbacClose" type="button" aria-label="Close">✕</button></header><nav id="rbacTabs" class="rbac-tabs" role="tablist" aria-label="Console sections" hidden></nav><div id="rbacBody" class="rbac-body"></div></div>`;
 document.body.append(panel);
 $('rbacClose').onclick=()=>panel.close();
 $('rbacRefresh').onclick=()=>loadAll(true);
 panel.addEventListener('click',e=>{if(e.target===panel)panel.close()});
 return panel;
}
function openPanel(){ensurePanel();panel.showModal();S.tab='overview';S.q='';S.roleF='all';S.statusF='all';S.ticketF='all';S.auditQ='';loadAll(false)}
const isStaff=()=>['Owner','Admin'].includes(me?.role);
function tabsFor(role){
 const open=(S.data.tickets||[]).filter(t=>t.status==='open').length;
 const t=[['overview','Overview','gauge'],['accounts','Accounts','contacts'],['support','Support','chat',open||null],['policy','Policy','sliders'],['services','Services','database']];
 if(role==='Owner'){t.push(['audit','Audit log','history']);t.push(['ownership','Ownership','key'])}
 return t;
}
function renderTabs(){
 const nav=$('rbacTabs');
 if(!isStaff()){nav.hidden=true;return}
 nav.hidden=false;
 const tabs=tabsFor(me.role);
 if(!tabs.find(t=>t[0]===S.tab))S.tab='overview';
 nav.innerHTML=tabs.map(([id,label,icon,badge])=>`<button type="button" class="rbac-tab" role="tab" id="rbacT-${id}" data-tab="${id}" aria-selected="${S.tab===id}" aria-controls="rbacBody">${ICON.tab(icon)}<span>${label}</span>${badge?`<span class="rbac-badge">${badge}</span>`:''}</button>`).join('');
 nav.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{S.tab=b.dataset.tab;renderTabs();renderView();$('rbacBody').scrollTop=0});
 nav.onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight'].includes(e.key))return;
  const ids=tabs.map(t=>t[0]),i=ids.indexOf(S.tab),n=ids[(i+(e.key==='ArrowRight'?1:ids.length-1))%ids.length];
  S.tab=n;renderTabs();renderView();$('rbacT-'+n)?.focus();
 };
 $('rbacT-'+S.tab)?.scrollIntoView({inline:'nearest',block:'nearest'});
}

/* ---------- data ---------- */
async function loadAll(manual){
 const role=me?.role||'Unknown';
 $('rbacTitle').textContent=roleName(role);
 $('rbacSubtitle').textContent=me?.email||'Role-based account workspace';
 const rc=$('rbacRole');rc.textContent=role;rc.className='rbac-chip '+(role==='Owner'?'owner':role==='Admin'?'admin':'');
 renderTabs();
 if(!isStaff()){renderView();return}
 const btn=$('rbacRefresh');btn.classList.add('spin');
 if(!manual||!Object.keys(S.data).length)$('rbacBody').innerHTML='<div class="rbac-skel"></div><div class="rbac-skel"></div><div class="rbac-skel"></div>';
 const jobs={accounts:api('/api/rbac/admin/accounts'),services:api('/api/rbac/admin/services'),tickets:api('/api/rbac/admin/support'),policy:api('/api/rbac/admin/settings')};
 if(role==='Owner')jobs.audit=api('/api/rbac/owner/audit');
 const keys=Object.keys(jobs),res=await Promise.allSettled(keys.map(k=>jobs[k]));
 S.errors={};
 res.forEach((r,i)=>{const k=keys[i];if(r.status==='fulfilled'){S.data[k]=k==='accounts'?r.value.accounts||[]:k==='tickets'?r.value.tickets||[]:k==='policy'?r.value.settings||{}:k==='audit'?r.value.events||[]:r.value}else S.errors[k]=r.reason?.message||'Failed to load'});
 btn.classList.remove('spin');
 S.policyDirty=false;
 renderTabs();renderView();
 if(manual)toast(Object.keys(S.errors).length?'Some sections could not refresh':'Console refreshed',!!Object.keys(S.errors).length);
}

/* ---------- views ---------- */
function accountCard(){
 return card('Account',`Signed in as ${esc(me.email)}`,`<div class="rbac-actions"><span class="rbac-stat">${esc(me.role)}</span>${statusChip(me.status)}</div><p class="rbac-muted" style="margin-top:6px">New accounts default to User.</p>`);
}
function noticeCard(){return me.maintenance_notice?card('Workspace notice','An administrator posted this notice.',`<div class="rbac-note">${esc(me.maintenance_notice)}</div>`):''}
function errBlock(k){return S.errors[k]?card('Could not load this section',esc(S.errors[k]),`<div class="rbac-actions"><button class="rbac-btn" data-retry>Try again</button></div>`):''}
function renderView(){
 const body=$('rbacBody'),role=me?.role||'Unknown';
 if(role==='Guest'){
  body.innerHTML=accountCard()+noticeCard()+card('Guest access','Temporary AI chat, calculator and public knowledge only. Chats are held in memory and are not written to the account database.','<div class="rbac-note">Uploads, saved chats, personal memory, mail, projects, account management and system controls are disabled.</div>')+guestTools();
  wireGuest();return;
 }
 if(role==='User'){
  body.innerHTML=accountCard()+noticeCard()+card('Personal workspace','Private chats, persistent memory, files, projects and permitted tools remain scoped to this account.','<div class="rbac-note">No access to other accounts or administration.</div>')+(me.support_enabled?supportForm():card('Support unavailable','New support requests are temporarily disabled by an administrator.',''));
  wireSupport();return;
 }
 if(!isStaff()){body.innerHTML=card('Workspace unavailable','Your role could not be determined. Reload the page and sign in again.','');return}
 const v={overview:viewOverview,accounts:viewAccounts,support:viewSupport,policy:viewPolicy,services:viewServices,audit:viewAudit,ownership:viewOwnership}[S.tab]||viewOverview;
 body.innerHTML=v();
 body.querySelectorAll('[data-retry]').forEach(b=>b.onclick=()=>loadAll(true));
 wireView();
}
function svcHealth(s){
 if(!s)return [];
 return [
  {n:'EZLA application',st:'ok',d:'Running'+(s.application?.version?' · v'+s.application.version:'')},
  {n:'Ollama (local models)',st:s.ollama?.available?'ok':'bad',d:s.ollama?.available?s.ollama.models+' model(s) available':'Not reachable — chat will not work'},
  {n:'Bubblewrap sandbox',st:s.sandbox?.bubblewrap_installed?'ok':'warn',d:s.sandbox?.bubblewrap_installed?'Installed':'Not installed — code execution stays disabled'},
  {n:'OTP email sender',st:s.email_sender?.configured?'ok':'bad',d:s.email_sender?.configured?'SMTP configured':'Not configured — sign-in codes cannot be sent'},
  {n:'Signed update key',st:s.updates?.signing_key_configured?'ok':'warn',d:s.updates?.signing_key_configured?'Configured · automatic install off':'Not configured — updates cannot be verified'},
  {n:'Tenant isolation',st:'ok',d:s.security?.tenant_database_isolation||'unknown'},
  {n:'Request protection',st:s.security?.exact_origin_check?'ok':'warn',d:(s.security?.exact_origin_check?'Exact origin check on':'Origin check off')+(s.security?.localhost_only?' · localhost only':'')}
 ];
}
function viewOverview(){
 const acc=S.data.accounts||[],tk=S.data.tickets||[],svc=svcHealth(S.data.services);
 const count=f=>acc.filter(f).length,open=tk.filter(t=>t.status==='open').length,prog=tk.filter(t=>t.status==='in_progress').length;
 const bad=svc.filter(x=>x.st==='bad').length,warn=svc.filter(x=>x.st==='warn').length;
 const tile=(k,v,s,tab)=>`<button type="button" class="rbac-tile" data-goto="${tab}"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></button>`;
 const attn=[];
 svc.filter(x=>x.st==='bad').forEach(x=>attn.push(['bad',`<b>${esc(x.n)}</b> — ${esc(x.d)}`,'services']));
 svc.filter(x=>x.st==='warn').forEach(x=>attn.push(['warn',`<b>${esc(x.n)}</b> — ${esc(x.d)}`,'services']));
 if(open)attn.push(['warn',`<b>${open} open support ticket${open>1?'s':''}</b> waiting for a response`,'support']);
 const sus=count(a=>a.status!=='active');if(sus)attn.push(['warn',`<b>${sus} suspended account${sus>1?'s':''}</b>`,'accounts']);
 if(S.data.policy&&String(S.data.policy.guest_access_enabled??'1')==='1')attn.push(['ok','Guest workspaces are <b>enabled</b>','policy']);
 const recent=me.role==='Owner'?(S.data.audit||[]).slice(0,5):[];
 return (Object.keys(S.errors).length?card('Some data could not be loaded',esc(Object.entries(S.errors).map(([k,v])=>k+': '+v).join(' · ')),`<div class="rbac-actions"><button class="rbac-btn" data-retry>Try again</button></div>`,'danger'):'')+
  `<div class="rbac-grid">${tile('Accounts',acc.length,count(a=>a.status==='active')+' active','accounts')}${tile('Admins',count(a=>a.role==='Admin'),count(a=>a.role==='User')+' users · '+count(a=>a.role==='Guest')+' guests','accounts')}${tile('Open tickets',open,prog+' in progress','support')}${tile('Service health',bad?bad+' down':warn?warn+' to review':'All good',svc.length+' checks','services')}</div>`+
  card('Needs attention','',attn.length?`<div style="display:grid;gap:8px">${attn.map(([st,msg,tab])=>`<div class="rbac-attn"><span class="rbac-led ${st}" style="margin-top:4px"></span><div>${msg}</div><button class="rbac-btn" data-goto="${tab}">View</button></div>`).join('')}</div>`:'<div class="rbac-note">Nothing needs attention right now.</div>')+
  noticeCard()+
  (recent.length?card('Recent activity','Latest role and account events.',`<div style="display:grid;gap:6px">${recent.map(e=>`<div class="rbac-muted"><b style="color:var(--t)">${esc(e.action.replace(/_/g,' '))}</b> · ${esc(e.actor)} → ${esc(e.target)} · ${ago(e.created)}</div>`).join('')}</div><div class="rbac-actions" style="margin-top:10px"><button class="rbac-btn" data-goto="audit">Open audit log</button></div>`):'')+accountCard();
}
function viewAccounts(){
 if(S.errors.accounts)return errBlock('accounts');
 const all=S.data.accounts||[],role=me.role,q=S.q.trim().toLowerCase();
 const list=all.filter(a=>(S.roleF==='all'||a.role===S.roleF)&&(S.statusF==='all'||a.status===S.statusF)&&(!q||a.email.toLowerCase().includes(q)));
 const pill=(k,val,label)=>`<button type="button" class="rbac-pill" data-f="${k}" data-v="${val}" aria-pressed="${S[k]===val}">${label}</button>`;
 const rows=list.map(a=>{
  const canManage=role==='Owner'?a.role!=='Owner':['User','Guest'].includes(a.role);
  const roleCtl=role==='Owner'&&a.role!=='Owner'?`<select data-role="${esc(a.email)}" aria-label="Role for ${esc(a.email)}">${['User','Admin','Guest'].map(r=>`<option ${a.role===r?'selected':''}>${r}</option>`).join('')}</select>`:roleChip(a.role);
  const acts=[canManage?`<button class="rbac-btn" data-status="${esc(a.email)}" data-next="${a.status==='active'?'suspended':'active'}">${a.status==='active'?'Suspend':'Reactivate'}</button>`:'',role==='Owner'&&a.role!=='Owner'?`<button class="rbac-btn danger" data-delete="${esc(a.email)}">Delete</button>`:''].join('');
  return `<div class="rbac-acct"><div class="rbac-av" aria-hidden="true">${esc(a.email.charAt(0))}</div><div class="who"><b title="${esc(a.email)}">${esc(a.email)}${a.email===me.email?' <span class="rbac-muted">(you)</span>':''}</b><small>Last active ${ago(a.last_seen)} · joined ${fmt(a.created).split(',')[0]}</small></div><div>${roleCtl} ${statusChip(a.status)}</div><div class="acts">${acts}</div></div>`;
 }).join('');
 return `<div class="rbac-toolbar"><input class="rbac-search" id="rbacAcctQ" type="search" placeholder="Search accounts by email…" value="${esc(S.q)}" aria-label="Search accounts"></div>`+
  `<div class="rbac-filters">${pill('roleF','all','All roles')}${['Owner','Admin','User','Guest'].map(r=>pill('roleF',r,r+'s')).join('')}<span style="flex:1"></span>${pill('statusF','all','Any status')}${pill('statusF','active','Active')}${pill('statusF','suspended','Suspended')}</div>`+
  `<div class="rbac-muted">${list.length} of ${all.length} account${all.length===1?'':'s'}${role==='Owner'?' · role changes and deletions are Owner-only':' · Admins can suspend or reactivate Users and Guests'}</div>`+
  `<div class="rbac-list">${rows||'<div class="rbac-empty">No accounts match your filters.</div>'}</div>`;
}
function viewSupport(){
 if(S.errors.tickets)return errBlock('tickets');
 const all=S.data.tickets||[],f=S.ticketF,list=all.filter(t=>f==='all'||t.status===f);
 const n=s=>all.filter(t=>t.status===s).length;
 const pill=(v,l)=>`<button type="button" class="rbac-pill" data-f="ticketF" data-v="${v}" aria-pressed="${f===v}">${l}</button>`;
 const tk=list.map(t=>`<div class="rbac-ticket"><div class="hd"><b>#${t.id} · ${esc(t.subject)}</b><small>${esc(t.email)} · ${fmt(t.created)}</small></div><p>${esc(t.message)}</p><div class="rbac-actions"><select data-ticket="${t.id}" aria-label="Status for ticket ${t.id}">${[['open','Open'],['in_progress','In progress'],['resolved','Resolved']].map(([v,l])=>`<option value="${v}" ${t.status===v?'selected':''}>${l}</option>`).join('')}</select><button class="rbac-btn primary" data-ticket-save="${t.id}">Update</button></div></div>`).join('');
 return `<div class="rbac-filters">${pill('all','All ('+all.length+')')}${pill('open','Open ('+n('open')+')')}${pill('in_progress','In progress ('+n('in_progress')+')')}${pill('resolved','Resolved ('+n('resolved')+')')}</div>`+
  card('Support queue','Review requests and update progress.',tk||'<div class="rbac-empty">No tickets in this view.</div>')+(me.support_enabled?supportForm():'');
}
function viewPolicy(){
 if(S.errors.policy)return errBlock('policy');
 const s=S.data.policy||{},on=k=>String(s[k]??'1')==='1'?'checked':'';
 const sw=(id,t,d,k)=>`<label class="rbac-switch"><div class="tx"><b>${t}</b><span>${d}</span></div><input id="${id}" type="checkbox" data-policy ${on(k)}><span class="sw" aria-hidden="true"></span></label>`;
 const note=s.maintenance_notice||'';
 return card('Workspace policy','Operational switches only. These do not expose or modify owner secrets, SMTP credentials, signing keys or system privileges.',
  sw('rbacGuestAccess','Guest workspaces','Allow temporary, unsaved chat sessions without an account.','guest_access_enabled')+
  sw('rbacGuestSearch','Guest public knowledge search','Let Guests run public web searches (no private data is sent).','guest_search_enabled')+
  sw('rbacSupportEnabled','Accept support requests','Let signed-in accounts open new support tickets.','support_enabled'))+
  card('Workspace notice','Shown to every signed-in account. Leave empty to clear it.',
  `<label class="rbac-field"><textarea id="rbacMaintenanceNotice" rows="3" maxlength="300" placeholder="Optional service notice…" data-policy>${esc(note)}</textarea></label><div class="rbac-muted" id="rbacNoticeCount">${note.length}/300</div>`)+
  `<div class="rbac-actions"><button class="rbac-btn primary" id="rbacSavePolicy" disabled>Save changes</button><button class="rbac-btn" id="rbacResetPolicy" disabled>Discard</button><span id="rbacPolicyStatus" class="rbac-muted">No unsaved changes</span></div>`;
}
function viewServices(){
 if(S.errors.services)return errBlock('services');
 const svc=svcHealth(S.data.services);
 const bad=svc.filter(x=>x.st==='bad').length,warn=svc.filter(x=>x.st==='warn').length;
 return `<div class="rbac-note">${bad?bad+' service(s) down':warn?warn+' item(s) worth reviewing':'Everything looks healthy'} · Operational status only. No SMTP passwords, signing keys or owner secrets are exposed.</div>`+
  `<div class="rbac-grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">${svc.map(x=>`<div class="rbac-svc"><span class="rbac-led ${x.st}"></span><div><b>${esc(x.n)}</b><span>${esc(x.d)}</span></div></div>`).join('')}</div>`;
}
function viewAudit(){
 if(S.errors.audit)return errBlock('audit');
 const q=S.auditQ.trim().toLowerCase();
 const ev=(S.data.audit||[]).filter(e=>!q||[e.action,e.actor,e.target,e.old_value,e.new_value].join(' ').toLowerCase().includes(q));
 return `<div class="rbac-toolbar"><input class="rbac-search" id="rbacAuditQ" type="search" placeholder="Filter by action, actor or target…" value="${esc(S.auditQ)}" aria-label="Filter audit log"></div>`+
  `<div class="rbac-muted">${ev.length} event${ev.length===1?'':'s'} · latest 200 role, account-status, ownership and support events</div>`+
  `<div class="rbac-table-wrap"><table class="rbac-table"><thead><tr><th>When</th><th>Action</th><th>Actor</th><th>Target</th><th>Change</th></tr></thead><tbody>${ev.map(e=>`<tr><td>${fmt(e.created)}</td><td><span class="rbac-chip">${esc(String(e.action).replace(/_/g,' '))}</span></td><td>${esc(e.actor)}</td><td>${esc(e.target)}</td><td>${esc(e.old_value||'—')} → ${esc(e.new_value||'—')}</td></tr>`).join('')||'<tr><td colspan="5" class="rbac-empty">No audit events found.</td></tr>'}</tbody></table></div>`;
}
function viewOwnership(){
 return card('Transfer ownership','Transfer the Owner role to an active Admin or User account. You become an Admin immediately.',
  `<label class="rbac-field">New Owner email<input id="rbacTransferEmail" type="email" placeholder="registered-account@example.com" autocomplete="off"></label><div class="rbac-actions"><button class="rbac-btn danger" id="rbacTransfer">Transfer ownership…</button></div><p class="rbac-muted" style="margin-top:8px">Guest accounts cannot receive ownership. The target account must have signed in at least once.</p>`,'danger')+
  card('Permanent account deletion','Delete accounts from the Accounts tab. This revokes sessions and removes the tenant database and private files.',`<div class="rbac-note">Deletion cannot guarantee forensic erasure on SSDs, snapshots or backups. You will be asked to type the exact email before anything is removed.</div><div class="rbac-actions" style="margin-top:10px"><button class="rbac-btn" data-goto="accounts">Go to Accounts</button></div>`);
}
function supportForm(){
 return card('Contact EZLA support','Create a private support ticket. Admins and the Owner can review and update ticket status.',
  `<label class="rbac-field">Subject<input id="rbacSupportSubject" maxlength="120" placeholder="What do you need help with?"></label><label class="rbac-field">Message<textarea id="rbacSupportMessage" rows="3" maxlength="4000" placeholder="Describe the issue…"></textarea></label><div class="rbac-actions"><button class="rbac-btn primary" id="rbacSupportSend">Submit support request</button></div><div id="rbacSupportStatus" class="rbac-muted" role="status"></div>`);
}
function guestTools(){
 return card('Calculator','Safe arithmetic and common math functions. No code execution.',
  `<label class="rbac-field">Expression<input id="rbacCalcExpr" placeholder="e.g. sqrt(81) + 2*pi"></label><div class="rbac-actions"><button class="rbac-btn primary" id="rbacCalcRun">Calculate</button></div><div id="rbacCalcResult" class="rbac-output"></div>`)
 +card('Public knowledge','Search public web results. No private account data is sent.',
  `<label class="rbac-field">Search<input id="rbacKnowledgeQuery" placeholder="e.g. What is quantum entanglement?"></label><div class="rbac-actions"><button class="rbac-btn primary" id="rbacKnowledgeRun">Search</button></div><div id="rbacKnowledgeResult"></div>`);
}

/* ---------- wiring ---------- */
function wireGuest(){
 $('rbacCalcRun').onclick=async()=>{
  const out=$('rbacCalcResult');try{const d=await api('/api/rbac/guest/calculate',{method:'POST',body:JSON.stringify({expression:$('rbacCalcExpr').value})});out.textContent=d.expression+' = '+d.formatted}catch(e){out.textContent=e.message}
 };
 $('rbacCalcExpr').onkeydown=e=>{if(e.key==='Enter')$('rbacCalcRun').click()};
 $('rbacKnowledgeRun').onclick=async()=>{
  const out=$('rbacKnowledgeResult');out.textContent='Searching public sources…';
  try{const d=await api('/api/rbac/public/knowledge?q='+encodeURIComponent($('rbacKnowledgeQuery').value));out.innerHTML=(d.results||[]).map(x=>`<div class="rbac-ticket"><b>${esc(x.title)}</b><p>${esc(x.snippet)}</p><a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">Open source ↗</a></div>`).join('')||esc(d.error||'No results found.')}
  catch(e){out.textContent=e.message}
 };
 $('rbacKnowledgeQuery').onkeydown=e=>{if(e.key==='Enter')$('rbacKnowledgeRun').click()};
}
function wireSupport(){
 const b=$('rbacSupportSend');if(!b)return;
 b.onclick=async()=>{
  const status=$('rbacSupportStatus'),sub=$('rbacSupportSubject'),msg=$('rbacSupportMessage');
  if(!sub.value.trim()||!msg.value.trim()){status.textContent='Please add a subject and a message.';return}
  b.disabled=true;status.textContent='Submitting…';
  try{const d=await api('/api/rbac/support',{method:'POST',body:JSON.stringify({subject:sub.value,message:msg.value})});status.textContent='Support request #'+d.ticket.id+' submitted.';sub.value='';msg.value='';
   if(isStaff()){const t=await api('/api/rbac/admin/support');S.data.tickets=t.tickets||[];renderTabs()}}
  catch(e){status.textContent=e.message}
  finally{b.disabled=false}
 };
}
function wireView(){
 wireSupport();
 const body=$('rbacBody');
 body.querySelectorAll('[data-goto]').forEach(b=>b.onclick=()=>{S.tab=b.dataset.goto;renderTabs();renderView();body.scrollTop=0});
 body.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{S[b.dataset.f]=b.dataset.v;renderView()});
 const aq=$('rbacAcctQ');if(aq)aq.oninput=()=>{S.q=aq.value;const pos=aq.selectionStart;renderView();const n=$('rbacAcctQ');n.focus();n.setSelectionRange(pos,pos)};
 const uq=$('rbacAuditQ');if(uq)uq.oninput=()=>{S.auditQ=uq.value;const pos=uq.selectionStart;renderView();const n=$('rbacAuditQ');n.focus();n.setSelectionRange(pos,pos)};
 /* policy */
 const save=$('rbacSavePolicy');
 if(save){
  const base=S.data.policy||{},get=()=>({guest_access_enabled:$('rbacGuestAccess').checked?'1':'0',guest_search_enabled:$('rbacGuestSearch').checked?'1':'0',support_enabled:$('rbacSupportEnabled').checked?'1':'0',maintenance_notice:$('rbacMaintenanceNotice').value});
  const same=()=>{const g=get();return Object.keys(g).every(k=>String(g[k])===String(k==='maintenance_notice'?(base[k]||''):(base[k]??'1')))};
  const sync=()=>{const d=!same();save.disabled=!d;$('rbacResetPolicy').disabled=!d;$('rbacPolicyStatus').textContent=d?'Unsaved changes':'No unsaved changes';$('rbacNoticeCount').textContent=$('rbacMaintenanceNotice').value.length+'/300'};
  body.querySelectorAll('[data-policy]').forEach(el=>el.addEventListener('input',sync));
  $('rbacResetPolicy').onclick=()=>renderView();
  save.onclick=()=>act(save,async()=>{const settings=get();await api('/api/rbac/admin/settings',{method:'POST',body:JSON.stringify({settings})});S.data.policy={...base,...settings};if(me.role){me.maintenance_notice=settings.maintenance_notice;me.support_enabled=settings.support_enabled==='1'}renderView()},'Workspace policy saved');
 }
 /* accounts */
 body.querySelectorAll('[data-role]').forEach(sel=>sel.onchange=async()=>{
  const email=sel.dataset.role,prev=(S.data.accounts.find(a=>a.email===email)||{}).role;
  const ok=await ask({title:'Change role?',message:`Change the role for ${email} from ${prev} to ${sel.value}?`,confirmLabel:'Change role'});
  if(!ok){sel.value=prev;return}
  await act(sel,async()=>{await api('/api/rbac/owner/accounts/'+encodeURIComponent(email)+'/role',{method:'POST',body:JSON.stringify({role:sel.value})});await loadAll(true)},'Role updated');
  renderView();
 });
 body.querySelectorAll('[data-status]').forEach(b=>b.onclick=async()=>{
  const email=b.dataset.status,next=b.dataset.next,sus=next==='suspended';
  const ok=await ask({title:sus?'Suspend account?':'Reactivate account?',message:sus?`${email} will be signed out and blocked until reactivated.`:`${email} will be able to sign in again.`,confirmLabel:sus?'Suspend':'Reactivate',danger:sus});
  if(!ok)return;
  await act(b,async()=>{await api('/api/rbac/admin/accounts/'+encodeURIComponent(email)+'/status',{method:'POST',body:JSON.stringify({status:next})});await loadAll(true)},sus?'Account suspended':'Account reactivated');
 });
 body.querySelectorAll('[data-delete]').forEach(b=>b.onclick=async()=>{
  const email=b.dataset.delete;
  const ok=await ask({title:'Permanently delete account?',message:`This removes ${email}, revokes its sessions and deletes its database and private files. It cannot be undone.`,confirmLabel:'Delete permanently',danger:true,typed:email,typedLabel:'Type the exact email'});
  if(!ok)return;
  await act(b,async()=>{await api('/api/rbac/owner/accounts/'+encodeURIComponent(email),{method:'DELETE',body:JSON.stringify({confirmation:email})});await loadAll(true)},'Account deleted');
 });
 /* tickets */
 body.querySelectorAll('[data-ticket-save]').forEach(b=>b.onclick=()=>{
  const id=b.dataset.ticketSave,status=body.querySelector(`[data-ticket="${id}"]`).value;
  act(b,async()=>{await api('/api/rbac/admin/support/'+id,{method:'PATCH',body:JSON.stringify({status})});const t=await api('/api/rbac/admin/support');S.data.tickets=t.tickets||[];renderTabs();renderView()},'Ticket updated');
 });
 /* ownership */
 const transfer=$('rbacTransfer');
 if(transfer)transfer.onclick=async()=>{
  const email=$('rbacTransferEmail').value.trim();
  if(!email){toast('Enter the new Owner’s email first.',true);return}
  const ok=await ask({title:'Transfer ownership?',message:`${email} becomes the Owner immediately and you become an Admin. This cannot be undone by you.`,confirmLabel:'Transfer ownership',danger:true,typed:'TRANSFER OWNERSHIP',typedLabel:'Type the phrase'});
  if(!ok)return;
  await act(transfer,async()=>{const d=await api('/api/rbac/owner/transfer',{method:'POST',body:JSON.stringify({email,confirmation:'TRANSFER OWNERSHIP'})});toast(d.message||'Ownership transferred');setTimeout(()=>location.reload(),1200)});
 };
}
async function init(){
 try{
  me=window.EZLA_RBAC||await api('/api/rbac/me');
  applyRoleUI();
 }catch(e){
  window.EZLA_ROLE='Unknown';
  applyRoleUI();
  console.error('EZLA role workspace could not be initialized:',e);
 }
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
window.openEZLARoleWorkspace=openPanel;
})();