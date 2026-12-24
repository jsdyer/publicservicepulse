export const el=id=>document.getElementById(id);
export const fmt=n=>Number.isFinite(n)?n.toLocaleString('en-CA'):'—';
export const signed=n=>(n>0?'+':'')+fmt(n);
export const pretty=d=>new Date(d+'T00:00:00Z').toLocaleDateString('en-CA',{timeZone:'UTC',day:'numeric',month:'short',year:'numeric'});
export const txt=(id,t)=>el(id).textContent=t;
export function dom(tag,text,cls){
 const node=document.createElement(tag);
 if(text!=null)node.textContent=text;
 if(cls)node.className=cls;
 return node;
}
export function fill(id,options,preferred){
 const field=el(id);field.replaceChildren(...options.map(([v,n])=>new Option(n,v)));
 if(options.some(([v])=>v===preferred))field.value=preferred;
}
export function save(filename,rows){
 const encode=v=>{
  const prefix=typeof v==='string'&&/^\s*[=+@-]/.test(v)?"'":'';
  return '"'+prefix+String(v??'').replaceAll('"','""')+'"';
 };
 const link=dom('a');
 link.href=URL.createObjectURL(new Blob(['\ufeff'+rows.map(row=>row.map(encode).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 link.download=filename+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000);
}
export function shortcut(keys,current,click){
 el('shortcuts').replaceChildren(...keys.map(k=>{
  const b=dom('button',k);
  b.setAttribute('aria-pressed',String(k===current));b.onclick=()=>click(k);
  return b;
 }));
}
async function json(name){
 const r=await fetch('./workforce/'+name,{cache:'no-cache'});
 if(!r.ok)throw Error('Missing archive');
 return await r.json();
}
function error(e){
 console.error(e);
 el('app').hidden=true;
 txt('status','This edition could not be opened. Try another saved date or the source below.');
}
export function init(open,comparison){
 for(const a of document.querySelectorAll('header nav a[href^="#"]'))a.onclick=e=>{
  if(e.ctrlKey||e.shiftKey||e.metaKey)return;
  e.preventDefault();el(a.hash.slice(1)).scrollIntoView();
 };
 el('share').onclick=async()=>{
  try{
   await navigator.clipboard.writeText(location.href);
   txt('share','Copied link');setTimeout(()=>txt('share','Copy link'),2000);
  }catch{window.prompt('Copy this link',location.href)}
 };
 json('status.json').then(async index=>{
  const editions=index.editions.slice().reverse(),params=new URLSearchParams(location.hash.slice(1));
  txt('checked',pretty(index.checked_at.slice(0,10)));
  fill('edition',editions.map(e=>[e.sha256,e.checked_at.slice(0,16).replace('T',' ')+' UTC']),params.get('edition'));
  let ticket=0;
  async function show(){
   const id=++ticket;
   const i=editions.findIndex(e=>e.sha256===el('edition').value),entry=editions[i];
   const q=new URLSearchParams(location.hash.slice(1));
   const unknown=q.has('edition')&&!editions.some(e=>e.sha256===q.get('edition'));
   const candidates=editions.slice(i+1);
   const prior=comparison?comparison(entry,candidates):candidates[0];
   const [d,p]=await Promise.all([json(entry.file),prior?json(prior.file):null]);
   if(id!==ticket)return;
   el('raw').href='./workforce/'+entry.file;
   txt('status',(unknown?'Requested edition unavailable. Showing the latest. ':'')+
     'Data as of '+pretty(d.asof)+'   ·   Saved '+pretty(entry.checked_at.slice(0,10))+' UTC'+(i?'   ·   Archived edition':''));
   open(d,p,q,state=>{
    const hash=new URLSearchParams({...state,edition:entry.sha256});
    history.replaceState(null,'','#'+hash);
   },prior);
   el('app').hidden=false;
  }
  el('edition').onchange=()=>show().catch(error);
  await show();
 }).catch(error);
}
