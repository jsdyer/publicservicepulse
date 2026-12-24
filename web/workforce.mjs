import {el,txt,dom,fmt,fill,pretty,init,save,shortcut} from './workforce-common.mjs';
import {fields,columns,selectRows,changes} from './workforce-model.mjs';
const selectors=['department','phase','sort','group'];
const display=v=>Number.isInteger(v)?fmt(v):v;
init((d,p,q,link,previous)=>{
 const orgs=[...new Set(d.records.map(r=>r.org))].sort();
 const phases=[...new Set(d.records.map(r=>r.phase))];
 fill('department',[['','All departments'],...orgs.map(x=>[x,x])],q.get('department'));
 fill('phase',[['','All phases'],...phases.map(x=>[x,x])],q.get('phase'));
 for(const id of ['sort','group'])if(Array.from(el(id).options).some(o=>o.value===q.get(id)))el(id).value=q.get(id);
 const headings=['Positions targeted','Filled positions in process','Estimated letters'];
 el('totals').replaceChildren(...headings.map((title,i)=>{
  const emp=d.totals[1+2*i],exec=d.totals[2+2*i];
  const n=dom('article');n.append(dom('h3',title),dom('strong',fmt(emp+exec)),dom('span',fmt(emp)+' employees + '+fmt(exec)+' executives'));return n;
 }));
 txt('totalNote','Published totals across all phases. The formal process covers a subset of positions. Letters can reach more people than the number of positions being eliminated. None of these counts measures completed layoffs.');
 txt('outcomeDate','Process data as of '+pretty(d.process_date)+' · employees across the core public administration, independent of your filters.');
 const outcomeLabels=[
  ['Voluntary departure','Eligible','Volunteered','Accepted'],
  ['Selection for retention or layoff','Participated','Retained','Not retained','Still in process'],
  ['Options selected','A · Surplus priority','B · Transition support','C(i) · Support and education','C(ii) · Also extended unpaid leave']
 ];
 el('outcomes').replaceChildren(...d.outcomes.map((t,i)=>{
  const n=dom('article');n.append(dom('h3',outcomeLabels[i][0]));
  for(const [j,v] of t.values.entries()){
   const row=dom('p',outcomeLabels[i][j+1]);row.append(dom('strong',fmt(v)));n.append(row);
  }
  const notes=new Set(t.notes.flat());
  if(notes.size){
   const detail=dom('details');detail.append(dom('summary','Source notes'));
   notes.forEach(key=>detail.append(dom('p',d.notes[key])));n.append(detail);
  }
  return n;
 }));
 txt('options',d.option_choices!=null&&d.alternation!=null?
  'The workforce update reports '+fmt(d.option_choices)+' employees choosing an option, including '+fmt(d.alternation)+' who chose to leave through alternation.':'');
 el('edits').replaceChildren();
 if(p){
  const diffs=changes(d,p);
  txt('updates','Since the capture on '+pretty(previous.checked_at.slice(0,10))+', '+diffs.length+' department rows changed. Matches use department, phase and occurrence. Changes can reflect corrections or new coverage.');
  for(const note of diffs)el('edits').append(dom('p',note));
 }else txt('updates','First saved edition. Future editions show changed department rows here. Coverage can expand as departments notify staff.');
 function render(){
  const state=Object.fromEntries(selectors.map(id=>[id,el(id).value]));
  const {department,phase,group,sort}=state;
  shortcut(d.shortcuts,department,org=>{el('department').value=org;el('phase').value='';render()});
  const rows=selectRows(d,department,phase,group,sort),indices=columns(group);
  const names=['Targeted',group==='employees'?'Formal WFA':'Formal CT','Letters'];
  const max=Math.max(1,...rows.flatMap(r=>indices.map(i=>r.values[i]).filter(Number.isInteger)));
  txt('match',rows.length?
   rows.length+' of '+d.records.length+' rows · '+orgs.length+' organizations overall · '+group+' · bars run from 0 to '+fmt(max)+' for this selection.':
   'No matching rows. Choose all phases or another organization.');
  el('records').replaceChildren(...rows.map(r=>{
   const article=dom('article'),head=dom('div'),fig=dom('div',null,'figures');
   head.append(dom('h3',r.org),dom('p',r.phase),dom('p',d.baseline+' population · '+display(r.values[0])));
   for(const [j,i] of indices.entries()){
    const v=r.values[i],cell=dom('p',names[j]);
    cell.append(dom('strong',display(v),typeof v==='string'?'missing':''));
    if(Number.isInteger(v)){const bar=dom('i');bar.style.width=100*v/max+'%';cell.append(bar)}
    fig.append(cell);
   }
   article.append(head,fig);
   const notes=indices.flatMap(i=>r.notes[i].map(key=>fields[i]+' · '+d.notes[key]));
   if(notes.length){
    const details=dom('details');details.append(dom('summary','Source notes for this row'));
    notes.forEach(n=>details.append(dom('p',n)));article.append(details);
   }
   return article;
  }));
  el('csv').disabled=!rows.length;
  el('csv').onclick=()=>save('workforce-'+d.asof,[
   ['Report date','Row','Department','Phase','Baseline month',...fields,'Source notes'],
   ...rows.map(r=>[d.asof,r.row,r.org,r.phase,d.baseline,...r.values,r.notes.flatMap((list,i)=>list.map(k=>fields[i]+' '+d.notes[k])).join(' / ')])
  ]);
  link(state);
 }
 selectors.forEach(id=>el(id).onchange=render);
 render();
});
