export const statusLabels={not_started:'شروع نشده',in_progress:'در حال انجام',done:'انجام دادم',blocked:'گیر کردم',verified:'تأیید coach',pending_review:'منتظر review'};
export const priorityLabels={1:'ضروری',2:'مهم',3:'تکمیل سرفصل'};
const completedStatuses=new Set(['done','verified']);
function matchesStatus(row,status){
 if(!status)return true;
 if(status==='done')return completedStatuses.has(row.status);
 if(status==='unfinished')return !completedStatuses.has(row.status);
 if(status==='pending_review')return row.pending_review;
 return row.status===status;
}
export function normalize(text){return String(text??'').toLowerCase().replace(/[۰-۹]/g,c=>String('۰۱۲۳۴۵۶۷۸۹'.indexOf(c))).replace(/[٠-٩]/g,c=>String('٠١٢٣٤٥٦٧٨٩'.indexOf(c))).replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/[\u200c\u200f]/g,' ').replace(/\s+/g,' ').trim()}
export function filterCatalog(rows,{q='',level='',status='',priority='',topic='',sort='day'}={}){
 const words=normalize(q).split(' ').filter(Boolean);
 const result=rows.filter(row=>{
  const text=normalize([row.title,row.topic,row.day,'LPIC-'+row.level,...row.objectives].join(' '));
  return words.every(w=>text.includes(w))&&(!level||String(row.level)===String(level))&&(!priority||String(row.priority)===String(priority))&&(!topic||row.topic===topic)&&matchesStatus(row,status);
 });
 return result.sort((a,b)=>sort==='priority'?a.priority-b.priority||a.day-b.day:sort==='status'?a.status.localeCompare(b.status)||a.day-b.day:a.day-b.day);
}
