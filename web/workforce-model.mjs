export const fields=['Baseline','Employee positions','Executive positions','Employee WFA','Executive CT','Employee letters','Executive letters'];
export const columns=group=>group==='executives'?[2,4,6]:[1,3,5];
export function selectRows(data,org,phase,group,sort){
 const rows=data.records.filter(r=>(!org||r.org===org)&&(!phase||r.phase===phase));
 if(sort==='row')return rows;
 const i=columns(group)[['cuts','formal','letters'].indexOf(sort)];
 const value=r=>Number.isInteger(r.values[i])?r.values[i]:-1;
 return rows.sort((a,b)=>value(b)-value(a)||a.row-b.row);
}
function index(rows){
 const map=new Map(),freq=new Map();
 for(const row of rows){
  const key=row.org+' / '+row.phase.split(' (')[0];
  const n=(freq.get(key)||0)+1;freq.set(key,n);
  map.set(key+' / '+n,row);
 }
 return map;
}
export function changes(d,previous){
 const now=index(d.records),before=index(previous.records),out=[];
 for(const [k,r] of now){
  if(!before.has(k))out.push(k+' · added to the table');
  else{
   const old=before.get(k);
   const values=fields.flatMap((name,i)=>old.values[i]!==r.values[i]?[name+' '+old.values[i]+' → '+r.values[i]]:[]);
   if(!values.length&&JSON.stringify(old.notes)!==JSON.stringify(r.notes))values.push('Footnotes changed');
   if(values.length)out.push(k+' · '+values.join(', '));
  }
 }
 for(const k of before.keys())if(!now.has(k))out.push(k+' · no longer shown');
 return out;
}
