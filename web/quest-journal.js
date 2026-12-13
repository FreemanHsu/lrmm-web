/* Read-only log. Only server rows populate the list. The client catalog is a
   label lookup, never evidence of eligibility, rewards, or a state change. */
(function(root){
 'use strict';
 const kinds={1:'进行中',2:'已完成'};
 const priority=state=>state===1?0:state===2?1:2;
 function entries(log,catalog){
  return Object.entries(log).map(([id,state])=>{
   const entry=catalog?.[id];
   return {id,state,status:kinds[state]||'状态待核对',
    category:['世界','一般'][entry?.group]||'其他',
    title:entry?.name||'未收录任务',sheet:entry?.sheet===true};
  }).sort((a,b)=>priority(a.state)-priority(b.state)||Number(a.id)-Number(b.id));
 }
 function caption(id,state){
  if(id==='141'&&state===2)return '勇士工会第4阶段已完成，石碑无需再读。';
  if(['104','105','106'].includes(id))return '图示 1000 GP 在本服未启用。请保留取得的圣物。';
  if(id==='139')return '按背包里的莱皮恩的皮计数。交付会消耗 10 张。';
  if(id==='132')return '波伊专属。收集 6 个控制装置固定板，交给马吉利塔的狄默亚。';
  if(id==='133')return '波伊专属。达到 30 级后收集两个输入装置。';
  if(id==='143')return '入会将永久移除一只口袋中的达Q拉。请先卸下宠物装备。';
  if(id==='144')return '交付一份样品，先给奖励飞天龙留出一个宠物口袋空位。';
  if(id==='140')return '仅熟的香柚可以交付。熟透的香柚不能入药。';
  if(id==='141')return '读完石碑后回贝乐处核对，石碑不直接确认进度。';
  if(id==='142')return '将被封印的箱子交给米格瑞塔的媞特，无需再回贝乐处。';
  if(id==='145')return '从米格瑞塔的农场主领取水果箱子，交给黑尔斯波的水果商贩。';
  return '原版任务说明 · 奖励以服务器实际发放为准';
 }
 function mount(panel){
  const list=panel.querySelector('.journal-list'),sheet=panel.querySelector('figure');
  let selected=null,session=null,signature=null,shownReceipt=null;
  function choose(row){
   selected=row.id;
   for(const node of list.children)node.setAttribute('aria-pressed',String(node.dataset.quest===selected));
   const note=document.createElement('figcaption');
   if(!row.sheet){
    note.textContent=row.title+' · 暂无对应的原版任务页。';
    sheet.replaceChildren(note);return;
   }
   const image=document.createElement('img');
   image.alt=row.title+' · 原版任务页';
   image.width=305;image.height=252;image.loading='lazy';
   image.onerror=()=>{if(image.parentNode===sheet)image.replaceWith('原版任务页未载入。')};
   image.src='quest-journal/'+row.id+'.png';
   note.textContent=caption(row.id,row.state);
   sheet.replaceChildren(image,note);
  }
  return (world,busy,operation)=>{
   const log=world?.quests;
   const next=log?JSON.stringify(log):null;
   const hidden=!!busy||!log||next==='{}';
   if(panel.hidden!==hidden)panel.hidden=hidden;
   if(session!==world){selected=null;shownReceipt=null}
   // The log can arrive before the complete receipt, or vice versa.
   // Follow a new acceptance once, then respect manual browsing.
   if(!busy&&operation?.action==='accept'&&operation.status==='confirmed'&&
      !operation.prior_session&&operation.request_id!==shownReceipt&&log?.[operation.quest]===1){
    selected=String(operation.quest);shownReceipt=operation.request_id;
   }else if(session===world&&signature===next)return;
   session=world;signature=next;
   list.replaceChildren();sheet.replaceChildren();
   const rows=log?entries(log,root.QUEST_CATALOG):[];
   if(!rows.length){selected=null;return}
   for(const row of rows){
    const button=document.createElement('button'),meta=document.createElement('span');
    button.type='button';button.dataset.quest=row.id;
    meta.textContent=row.status+' · '+row.category+' #'+row.id;
    button.append(meta,row.title);
    button.onclick=()=>{if(button.parentNode===list)choose(row)};
    list.append(button);
   }
   const choice=rows.find(row=>row.id===selected)||rows[0];
   choose(choice);
   const current=list.querySelector('[aria-pressed=true]');
   list.scrollTop=Math.max(0,current.offsetTop-list.offsetTop);
  };
 }
 if(typeof module==='object'&&module.exports)module.exports={entries,caption};
 const panel=root.document?.getElementById('quest-journal');
 if(panel)root.paintQuestJournal=mount(panel);
})(typeof window!=='undefined'?window:globalThis);
