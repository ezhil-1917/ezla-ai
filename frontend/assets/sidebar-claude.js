/* EZLA V5.3.1 — account menu for the Claude-style sidebar. */
(()=>{
 const $=id=>document.getElementById(id);
 const menu=()=>$('acctMenu'), btn=()=>$('acctBtn');
 function syncThemeRow(){
  try{
   const dark=isDark(document.body.dataset.t);
   const l=$('amThemeLabel'); if(l)l.textContent=dark?'Light mode':'Dark mode';
  }catch(e){}
 }
 function closeMenu(){
  const m=menu(),b=btn(); if(!m||m.hidden)return;
  m.hidden=true; if(b)b.setAttribute('aria-expanded','false');
 }
 window.toggleAcctMenu=function(e){
  if(e)e.stopPropagation();
  const m=menu(),b=btn(); if(!m)return;
  const open=m.hidden; m.hidden=!open;
  if(b)b.setAttribute('aria-expanded',String(open));
  if(open){syncThemeRow();}
 };
 window.closeAcctMenu=closeMenu;
 document.addEventListener('click',e=>{
  const m=menu(); if(!m||m.hidden)return;
  if(e.target.closest('#acctMenu button')){setTimeout(()=>{closeMenu();syncThemeRow()},0);return}
  if(!e.target.closest('#acctMenu,#acctBtn'))closeMenu();
 });
 document.addEventListener('keydown',e=>{
  const m=menu(); if(!m||m.hidden)return;
  if(e.key==='Escape'){closeMenu();const b=btn();if(b)b.focus();return}
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){
   const items=[...m.querySelectorAll('.am-item')].filter(x=>!x.hidden);
   if(!items.length)return; e.preventDefault();
   const i=items.indexOf(document.activeElement);
   const n=e.key==='ArrowDown'?(i+1)%items.length:(i<=0?items.length-1:i-1);
   items[n].focus();
  }
 });
 // Close the menu whenever the sidebar slides away.
 const side=$('side');
 if(side)new MutationObserver(()=>{if(side.classList.contains('h'))closeMenu()}).observe(side,{attributes:true,attributeFilter:['class']});
 // Keep the theme label right when the theme changes elsewhere.
 new MutationObserver(syncThemeRow).observe(document.body,{attributes:true,attributeFilter:['data-t']});
 syncThemeRow();
})();
