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
 const profession=id=>['115','116','120','121','126','127'].includes(id);
 const mentor='马吉利塔（057）阿弗莱德（88，131）';
 // D008.0.1 counts occupied pocket slots, not deployed pets or the species' base level.
 function dittProgress(w,resource=488,level=26){
  const unknown='宠物名单待同步。';
  if(w.pets_snapshot_complete!==true||!w.pets||typeof w.pets!=='object'||Array.isArray(w.pets))return unknown;
  const pocket=[],seen=new Set();
  const deployed=[];
  for(const [key,p] of Object.entries(w.pets)){
   if(!p||!Number.isInteger(p.slot)||p.slot<0||key!==p.storage+':'+p.slot||
      !(p.storage===0&&p.slot<3||p.storage===1&&p.slot<20)||
      !Number.isSafeInteger(p.generation)||p.generation<1||seen.has(p.generation)||
      !Number.isInteger(p.resource)||p.resource<1||p.resource>65535||
      !Number.isInteger(p.level)||p.level<1||p.level>65535)return unknown;
   seen.add(p.generation);
   if(p.resource!==resource)continue;
   if(p.storage===1)pocket.push(p);
   else deployed.push(p);
  }
  const count=pocket.filter(p=>p.level>=level).length;
  let line='口袋达标 '+count+' 只。';
  if(pocket.length===1)line+='当前 '+pocket[0].level+' 级'+(pocket[0].variant===1?'，待复活':'')+'。';
  if(pocket.length>1)line+='交付可能移除口袋里全部同种宠物，包括低等级的。';
  if(deployed.length)line+='出战 '+deployed.length+' 只不计入。';
  if(deployed.length===1&&pocket.length===0){
   const pet=deployed[0];
   line+='出战槽 '+(pet.slot+1)+'，当前 '+pet.level+' 级。';
   if(pet.level>=level)line+=Object.keys(w.pets).filter(k=>k.startsWith('1:')).length===20?
    '口袋已满，请先留出一个空位。':'请先收回，再核对口袋。';
  }
  return line;
 }
 function professionText(id,state,world){
  const finn=id==='126'||id==='127',ditt=id==='115'||id==='116',role=ditt?'迪特':finn?'芬莉':'简';
  const lines=[role+'专属 · 网页指引'];
  if(state!==1&&state!==2)return lines.concat('任务状态待核对，请先同步任务日志。').join('\n');
  lines.push(state===1?'已接取':'已完成');
  if(!Number.isInteger(world?.player?.type))return lines.concat('角色类型待同步。').join('\n');
  if(world.player.type!==(ditt?0:finn?2:1))return lines.concat('请切换到接取任务的'+role+'，再核对进度。').join('\n');
  const level=world.player.level,log=world.quests;
  const at=needed=>Number.isInteger(level)&&level>0?'当前 '+level+' 级，'+(level>=needed?'已满足 '+needed+' 级要求。':'还需升到 '+needed+' 级。'):'需要 '+needed+' 级，当前等级待同步。';
  const bag=world.inventory?.pocket;
  const rows=bag&&typeof bag==='object'&&!Array.isArray(bag)?Object.values(bag):null;
  const count=item=>{
   if(!rows)return '待同步';
   const stacks=rows.filter(r=>r?.item===item);
   return stacks.every(r=>Number.isSafeInteger(r.count)&&r.count>0)?stacks.reduce((n,r)=>n+r.count,0):'待同步';
  };
  if(id==='116'){
   if(log?.[115]!==2)return lines.concat('请先核对任务 115 的完成记录。').join('\n');
   lines.push('合成能手（152，47）。115 领奖时请核对 20000 经验及进阶红蝙蝠龙，两种宠物同名。');
   if(state===1)lines.push(at(50),'脚本要求进阶红蝙蝠龙在口袋中达到 46 级，原文写「30级」。',
    dittProgress(world,489,46),'本阶段交付尚未开放。请保留进阶宠物。');
  }else if(ditt){
   if(state===2)return lines.concat('请核对进阶红蝙蝠龙和 20000 经验。后续进度见任务 116。').join('\n');
   lines.push('马吉利塔（057）合成能手（152，47）。请核对接取时的 600 经验和红蝙蝠龙。若口袋显示待复活，请先复活再召唤。');
   if(state===1)lines.push(at(30),'原对白写「1级」，实际要求口袋里有 26 级及以上的红蝙蝠龙。',
    dittProgress(world),'交付会永久移除口袋中的红蝙蝠龙。先核对唯一一只，确认交付后重新登录找合成能手领奖。');
  }else if(finn){
   lines.push('马吉利塔的赫斯（70，126）');
   if(id==='126'&&state===1)lines.push('背包中泡泡龙的角 '+count(4437)+' / 10。本服掉落来源待核。',
    '十个普通角放成一堆，留一个空位。再次对话并确认后会直接交出十个角，预计获得做的好印章(1) 和 600 经验。');
   else if(id==='126'){
    if(log?.[127]===2)lines.push('第二阶段也已完成。请核对第二枚印章和宠物口袋中的博士鹰王核心。');
    else if(log&&Object.hasOwn(log,127))lines.push('请查看第二阶段日志。');
    else{
     lines.push(at(30),'做的好印章(1) '+count(4438)+' / 1。');
     if(Number.isInteger(level)&&level>=30&&count(4438)===1)
      lines.push('带上印章，找赫斯接第二阶段。');
     else lines.push('请保留第一枚印章，接取前核对等级和背包。');
    }
   }
   else if(state===1)lines.push('做的好印章(1) '+count(4438)+' / 1，变异大眼的皮 '+count(4444)+' / 5。',
    '日常路线可到芝士堡遗址的变异大眼活动区（南、东、中、北），实际位置以现场为准。集齐后整理为一堆，收回宠物，背包和口袋各留一格。交出第一枚印章和五张皮，预计获得第二枚印章、博士鹰王和 20000 经验。');
   else lines.push('请核对做的好印章(2)、博士鹰王核心和经验变动。若口袋标记为待复活，请先复活再召唤。');
  }else if(id==='120'&&state===1){
   lines.push(at(10),'背包留一格，找'+mentor+'。再次对话并确认后会直接交付。',
    '预计获得继承者的戒指（4427）和 600 经验。保留戒指，30 级后找他接第二阶段。');
  }else if(id==='120'){
   if(log?.[121]===1)lines.push('第二阶段已接取，请查看任务 121 的收集进度。');
   else if(log?.[121]===2)lines.push('第二阶段也已完成，请保留新戒指。');
   else if(log&&Object.hasOwn(log,121))lines.push('请核对任务 121 的状态。');
   else lines.push(at(30),'背包中继承者的戒指（4427）'+count(4427)+' / 1。','达到 30 级后带上戒指，找'+mentor+'接第二阶段。');
  }else if(state===1){
   lines.push(at(30),'背包中继承者的戒指（4427）'+count(4427)+' / 1，人龙的角（4432）'+count(4432)+' / 10。',
    '罗林克斯平原（050）的人龙会掉落角。将 10 个普通角整理成一堆，收回出战宠物，背包和宠物口袋各留一格。',
    '回到'+mentor+'交出戒指和 10 个角。预计获得新戒指（4428）、30 级五尾狐和 20000 经验。',
    '「我不想要这个宠物蛋」只继续对话。下一页选择「谢谢。」并确认提交才会交出材料。');
  }else{
   lines.push('请核对新戒指（4428）、五尾狐和经验变动，保留新戒指。后续任务以服务器日志为准。');
  }
  return lines.join('\n');
 }
 // D116/118/119/115/125/108/113/120/123. Possession never proves a quest transition.
 const tree=new Map([
  ['3',[[358,359,360],'交付会各扣 1 份水果。本服尚未核实占卜师的位置。']],
  ['4',[[362],'交付会扣 1 把口琴，换取金梳子。']],
  ['5',[[363],'奥丁会查验雕像。请保留它，后续任务还会用到。']],
  ['6',[[361,363,365],'交付可能扣除背包里全部三种材料。请先核对数量。']],
  ['7',[[367],'交付可能扣除全部精灵的手套。请保留换得的卡奥斯宝盒。']],
  ['8',[[368],'结算时会查验风之靴。另选进入地牢可能扣除全部风之靴。']],
  ['9',[[369,366,338],'图中只列雨之戒指。交付还可能扣除全部卡奥斯宝盒和绞纱（338），以及全部雨之戒指。']],
  ['10',[[372],'每次交付扣 1 个翅膀。奖励随机，只有获得希望的权杖才会完成任务。']],
  ['11',[[376,377],'交付可能扣除全部碎玻璃片和棱镜。']],
  ['12',[[378],'结算时会查验黄金玻璃瓶子。']]
 ]);
 const materials=new Map([[338,'绞纱'],[358,'苹果'],[359,'梨'],[360,'葡萄'],[361,'金梳子'],
  [362,'口琴'],[363,'黄金鸟雕像'],[365,'席拉的戒指'],[366,'卡奥斯宝盒'],[367,'精灵的手套'],
  [368,'风之靴'],[369,'雨之戒指'],[372,'精灵的翅膀'],[376,'碎玻璃片'],[377,'棱镜'],[378,'黄金玻璃瓶子']]);
 const inactiveRewards=new Map([['3','5 个自由点'],['4','3000 GP'],['5','5 个自由点'],
  ['6','5000 GP'],['11','10000 GP'],['12','5 个自由点']]);
 // D088.0.1 uses a dynamic quest lookup. The four later titles 212–215
 // have sheets, but no verified mapping to these materials.
 const stones=new Map([
  ['189',[8622,10]],['190',[8625,10]],['191',[8628,10]],['192',[8631,10]],
  ['193',[8623,1,95]],['194',[8623,10,105]],['195',[8624,1,115]],
  ['196',[8624,10,125]],['197',[8624,20,135]],['198',[8624,40,145]],
  ['212',null],['213',null],['214',null],['215',null]
 ]);
 const colors=['红','灰','蓝','土黄'];
 function stoneText(id,state,world){
  if(state===2)return '日志已完成。奖励和楼层通行资格请分别核对。';
  if(state!==1)return '任务状态待核对。';
  const rule=stones.get(id);
  if(!rule)return '本服交付条件待核对。图中数量仅供参考，尚无独立击杀计数。';
  const [first,n,level]=rule,totals=pocketTotals(world);
  const held=item=>totals.get(item)||0;
  const unknown='背包数量待同步。';
  if(!level){
   const material=colors[(first-8622)/3]+'色光悬浮石碎片';
   return '本服脚本按'+material+'核对，交付扣 '+n+' 个。原图写 5 个。\n'+
    (totals?'背包持有 '+held(first)+' / '+n+'。':unknown)+'未核实独立击杀计数。';
  }
  const type=first===8623?'原矿':'结晶体',lv=world?.player?.level;
  const current=Number.isInteger(lv)&&lv>=1&&lv<=255?'当前 '+lv+' 级':'等级待同步';
  const detail=totals?'背包持有 · '+colors.map((color,i)=>color+' '+held(first+i*3)).join('、')+'。':unknown;
  return '本服 '+level+' 级（'+current+'）。脚本尝试扣除四色悬浮石'+type+'各 '+n+' 个。请留一格。\n'+detail+'结算待核。';
 }
 function pocketTotals(world){
  const pocket=world?.inventory?.pocket;
  if(!pocket||typeof pocket!=='object'||Array.isArray(pocket))return null;
  const totals=new Map();
  for(const [key,row] of Object.entries(pocket)){
   if(!Number.isInteger(row?.slot)||row.slot<0||row.slot>=80||String(row.slot)!==key||
      !Number.isInteger(row.item)||row.item<1||row.item>65535||
      !Number.isInteger(row.count)||row.count<1||row.count>65535)return null;
   totals.set(row.item,(totals.get(row.item)||0)+row.count);
  }
  return totals;
 }
 function treeText(id,state,world){
  const reward=inactiveRewards.get(id);
  const notice=reward?'原服脚本未启用图示的 '+reward+' 奖励。':'';
  if(state===2)return '日志已完成。'+(notice||'物品消耗与奖励请核对实际记录。');
  if(state!==1)return '任务状态待核对。';
  const [ids,details]=tree.get(id),risk=details+notice,totals=pocketTotals(world);
  if(!totals)return risk+'\n背包数量待同步。';
  return risk+'\n背包持有 · '+ids.map(i=>materials.get(i)+' ×'+(totals.get(i)||0)).join('、');
 }
 function caption(id,state,world){
  if(stones.has(id))return stoneText(id,state,world);
  if(tree.has(id))return treeText(id,state,world);
  if(id==='169'){
   if(state===2)return world?.quests?.[170]===1?'已完成。第二阶段已接取。':'已出示药水。交药须继续与凯利克的原对话并另行确认。';
   if(state!==1)return '任务状态待核实。';
   const p=world?.inventory?.pocket;
   const n=p?Object.values(p).filter(v=>v.item===8019).reduce((a,v)=>a+v.count,0):'待同步';
   return '马吉利塔 · 凯利克（130，95）。解除诅咒药水 '+n+' / 1。特殊道具商人（97，104）有售。出示与交药分开确认。';
  }
  if(id==='170')return '凯利的测试第二阶段。强化制作暂未开放。';
  if(profession(id))return professionText(id,state,world);
  if(id==='141'&&state===2)return '勇士工会第4阶段已完成，石碑无需再读。';
  if(['104','105','106'].includes(id))return '图示 1000 GP 在本服未启用。请保留取得的圣物。';
  if(id==='139')return '按背包里的莱皮恩的皮计数。交付会消耗 10 张。';
  if(id==='132')return '波伊专属。收集 6 个控制装置固定板，交给马吉利塔的狄默亚。';
  if(id==='133')return '波伊专属。达到 30 级后收集两个输入装置。';
  if(id==='143')return '原服可能移除口袋中全部达Q拉。请先收回出战宠物，只留一只无装备的达Q拉，确认愿意永久交出。';
  if(id==='144')return '交付一份样品，先给奖励飞天龙留出一个宠物口袋空位。';
  if(id==='140')return '仅熟的香柚可以交付。熟透的香柚不能入药。';
  if(id==='141')return '读完石碑后回贝乐处核对，石碑不直接确认进度。';
  if(id==='142')return '将被封印的箱子交给米格瑞塔的媞特，无需再回贝乐处。';
  if(id==='145')return '从米格瑞塔的农场主领取水果箱子，交给黑尔斯波的水果商贩。';
  return '原版任务说明 · 奖励以服务器实际发放为准';
 }
 function mount(panel){
  const list=panel.querySelector('.journal-list'),sheet=panel.querySelector('figure');
  let selected=null,session=null,signature=null,shownReceipt=null,guide=null;
  function refreshGuide(){
   if(!guide)return;
   const text=caption(selected,session.quests[selected],session);
   if(guide.textContent!==text)guide.textContent=text;
  }
  function choose(row){
   selected=row.id;
   for(const node of list.children)node.setAttribute('aria-pressed',String(node.dataset.quest===selected));
   const note=document.createElement('figcaption');
   guide=null;
   if(tree.has(row.id)||stones.has(row.id)||profession(row.id)||['169','170'].includes(row.id)){
    guide=note;note.style.whiteSpace='pre-line';refreshGuide();
   }
   if(!row.sheet){
    if(!guide)note.textContent=row.title+' · 暂无对应的原版任务页。';
    sheet.replaceChildren(note);return;
   }
   const image=document.createElement('img');
   image.alt=row.title+' · 原版任务页';
   image.width=305;image.height=252;image.loading='lazy';
   image.onerror=()=>{if(image.parentNode===sheet)image.replaceWith('原版任务页未载入。')};
   image.src='quest-journal/'+row.id+'.png';
   if(!guide)note.textContent=caption(row.id,row.state,session);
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
   }else if(session===world&&signature===next){
    // Levels and bag counts can change without a new quest packet.
    if(!hidden)refreshGuide();
    return;
   }
   session=world;signature=next;guide=null;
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
