/* Read-only log. Only server rows populate the list. The client catalog is a
   label lookup, never evidence of eligibility, rewards, or a state change. */
(function(root){
 'use strict';
 const kinds={1:'进行中',2:'已完成'};
 // The 146 handoff can end 145. Preserve each server row and its raw state.
 const fruitConflict=(id,log)=>id==='146'||id==='145'&&Object.hasOwn(log||{},146);
 const fruitKinds={1:'进行中 · 待核',2:'日志完成 · 待核'};
 const priority=state=>state===1?0:state===2?1:2;
 function entries(log,catalog){
  return Object.entries(log).map(([id,state])=>{
   const entry=catalog?.[id];
   const labels=fruitConflict(id,log)?fruitKinds:kinds;
   return {id,state,status:labels[state]||'状态待核对',
    category:['世界','一般'][entry?.group]||'其他',
    title:entry?.name||'未收录任务',sheet:entry?.sheet===true};
  }).sort((a,b)=>priority(a.state)-priority(b.state)||Number(a.id)-Number(b.id));
 }
 const profession=id=>['115','116','120','121','126','127'].includes(id);
 const mentor='马吉利塔（057）阿弗莱德（88，131）';
 // D008.0.1 counts occupied pocket slots, not deployed pets or the species' base level.
 function petRoster(w){
  if(w?.pets_snapshot_complete!==true||!w.pets||typeof w.pets!=='object'||Array.isArray(w.pets))return null;
  const seen=new Set();
  for(const [key,p] of Object.entries(w.pets)){
   if(!p||!Number.isInteger(p.slot)||p.slot<0||key!==p.storage+':'+p.slot||
      !(p.storage===0&&p.slot<3||p.storage===1&&p.slot<20)||
      !Number.isSafeInteger(p.generation)||p.generation<1||seen.has(p.generation)||
      !Number.isInteger(p.resource)||p.resource<1||p.resource>65535||
      !Number.isInteger(p.level)||p.level<1||p.level>65535)return null;
   seen.add(p.generation);
  }
  return Object.values(w.pets);
 }
 function dittProgress(w,resource=488,level=26){
  const rows=petRoster(w);
  if(!rows)return '宠物名单待同步。';
  const pocket=rows.filter(p=>p.resource===resource&&p.storage===1);
  const deployed=rows.filter(p=>p.resource===resource&&p.storage===0);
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
 // S0-C: mobitem -> mob -> monster and zone. A visible stack has no
 // guaranteed owner. Never add its quantity (or a kill) to the bag.
 const sources=new Map([
  [354,['003','马吉利塔北部',[[149,'天使蜜蜂']]]],
  [355,['003','马吉利塔北部',[[201,'刺球']]]],
  [356,['003','马吉利塔北部',[[252,'尖甲虫']]]],
  [357,['023','米格瑞塔南部草原',[[197,'大头鹰']]]],
  [178,['017','米格瑞塔东海岸',[[53,'奶嘴鹰'],[93,'飞天猪']]]],
  [179,['014','伊斯拉布湿地',[[203,'绿蔬']]]],
  [180,['002','黑尔斯波入口',[[214,'红眼蓝鲸'],[29,'飞天龙']]]],
  [4410,['161','米格瑞塔中部草原',[[254,'钳子怪']]]],
  [4411,['050','罗林克斯平原',[[327,'斯芬克思']]]],
  [4418,['025','彼斯克罗',[[101,'拳击兔']]]],
  [4436,['015','欧文草原',[[497,'变种大嘴怪']]]],
  [4432,['050','罗林克斯平原',[[41,'人龙']]]],
  [4444,['052','芝士堡遗址',[[341,'变异大眼']]]],
  [358,['006','马吉利塔西海岸',[[249,'小丑怪'],[258,'望远镜晃晃']]]],
  [359,['006','马吉利塔西海岸',[[249,'小丑怪'],[258,'望远镜晃晃']]]],
  [360,['006','马吉利塔西海岸',[[249,'小丑怪'],[258,'望远镜晃晃']]]],
  [362,['006','马吉利塔西海岸',[[194,'憨豆龙']]]],
  [363,['002','黑尔斯波入口',[[272,'莫诺阿伊']]]],
  [365,['052','芝士堡遗址',[[259,'牛牛龟']]]],
  [367,['050','罗林克斯平原',[[77,'恶灵']]]],
  [368,['066','贝赫鲁南部',[[37,'肥肥']]]],
  [369,['021','古德草原',[[242,'木牌怪']],['247','狂风地牢']]],
  [372,['015','欧文草原',[[239,'椰蛋树']]]],
  [376,['052','芝士堡遗址',[[273,'达特凯彬']]]],
  [377,['052','芝士堡遗址',[[273,'达特凯彬']]]],
  [378,['246','远古森林',[[105,'白虎']]]],
  [4433,['245','劳吉塔地下9层',[[298,'双斧铠魔']]]],
  [4434,['003','马吉利塔北部',[[494,'五尾狐']]]],
  [4445,['033','巴尔干入口',[[211,'变异大红鹰']]]],
  [4447,['035','白色荒野',[[287,'毒骨龙']]]],
  [4448,['112','象牙海岸',[[372,'蓝龙']],['181','希南的秘密通道']]],
  [4412,['038','命运的沙漠岔道',[[260,'卡梅拉克']]]],
  [4414,['036','双子峡谷',[[268,'苏夫来克']]]],
  [4415,['036','双子峡谷',[[268,'苏夫来克']]]],
  [105,['035','白色荒野',[[281,'伊夫来克']]]],
  [106,['035','白色荒野',[[281,'伊夫来克']]]],
  [107,['112','象牙海岸',[[374,'超级呀呀鸟']]]]
 ]);
 function dropHints(w,items,totals){
  if(!totals||w?.quests_snapshot_complete!==true)return [];
  const lines=[];
  let previousArea;
  for(const [item,label,need] of items){
   const source=sources.get(item);
   if(!source||(totals.get(item)||0)>=need)continue;
   const [primary,place,species,alternate]=source;
   // For the ring and crown, both areas have the same species. Only count
   // the current area, even when it is the second one in the source table.
   const swap=alternate&&w.map===alternate[0];
   const zone=swap?alternate[0]:primary,here=w.map===zone;
   const other=swap?[primary,place]:alternate;
   const monsters=species.map(([resource,name])=>{
    if(!here||!w.entities||Array.isArray(w.entities)||typeof w.entities!=='object')return name;
    let count=0;
    for(const key of Object.keys(w.entities)){
     const m=w.entities[key];
     // Moving entries can use 13 bits even though a skill target has only 10.
     // Both entry formats include current and maximum HP.
     if(m?.resource===resource&&m.kind===4&&m.key===key&&key==='4:'+m.id&&
        Number.isInteger(m.id)&&m.id>=0&&m.id<=8191&&Number.isSafeInteger(m.entry_generation)&&
        m.entry_generation>0&&m.status===0&&Number.isInteger(m.hp)&&m.hp>0&&
        Number.isInteger(m.max_hp)&&m.hp<=m.max_hp&&m.max_hp<=65535)count++;
    }
    return name+'可见 '+count+' 只';
   });
   let stacks=0;
   if(here&&w.drops&&!Array.isArray(w.drops)&&typeof w.drops==='object'){
    for(const key of Object.keys(w.drops)){
     const d=w.drops[key];
     if(d?.kind===0&&d.item===item&&String(d.id)===key&&Number.isInteger(d.id)&&d.id>=0&&d.id<=65535&&
        Number.isSafeInteger(d.generation)&&d.generation>0&&Number.isInteger(d.count)&&d.count>0&&d.count<=65535)stacks++;
    }
   }
   const area='掉落线索 · '+(swap?alternate[1]:place)+'（'+zone+'）'+
    (other?'，另见'+other[1]+'（'+other[0]+'）':'');
   if(items.length>1&&previousArea!==area)lines.push(area);
   previousArea=area;
   lines.push(label+(items.length>1?' · ':area+'· ')+monsters.join('、')+'。'+
    (stacks?'地面可见 '+stacks+' 堆，归属未定，未计入背包。':''));
  }
  return lines;
 }
 function professionText(id,state,world){
  const finn=id==='126'||id==='127',ditt=id==='115'||id==='116',role=ditt?'迪特':finn?'芬莉':'简';
  const lines=[role+'专属 · 网页指引'];
  if(state!==1&&state!==2)return lines.concat('任务状态待核对，请先同步任务日志。').join('\n');
  lines.push(state===1?'已接取':'已完成');
  if(!Number.isInteger(world?.player?.type))return lines.concat('角色类型待同步。').join('\n');
  if(world.player.type!==(ditt?0:finn?2:1))return lines.concat('请切换到接取任务的'+role+'，再核对进度。').join('\n');
  const level=world.player.level,log=world.quests,totals=pocketTotals(world);
  const at=needed=>levelText(world,needed);
  const count=item=>totals?(totals.get(item)||0):'待同步';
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
    ...dropHints(world,[[4444,'变异大眼的皮',5]],totals),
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
    ...dropHints(world,[[4432,'人龙的角',10]],totals),
    '请将 10 个普通角整理成一堆，收回出战宠物，背包和宠物口袋各留一格。',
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
 function pocketTotals(world,ordinaryOnly=false){
  const pocket=world?.inventory?.pocket;
  if(!pocket||typeof pocket!=='object'||Array.isArray(pocket))return null;
  const totals=new Map();
  for(const [key,row] of Object.entries(pocket)){
   if(!Number.isInteger(row?.slot)||row.slot<0||row.slot>=80||String(row.slot)!==key||
      !Number.isInteger(row.item)||row.item<1||row.item>65535||
      !Number.isInteger(row.count)||row.count<1||row.count>65535)return null;
   if(ordinaryOnly&&['option','option_level','duration','synergy','synergy_level'].some(k=>row[k]!==0))continue;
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
  const held='背包持有 · '+ids.map(i=>materials.get(i)+' ×'+(totals.get(i)||0)).join('、');
  return [risk,held,...dropHints(world,ids.map(i=>[i,materials.get(i),1]),totals)].join('\n');
 }
 // Later profession stages are read-only. Counts are possession, never proof of
 // hidden script switches, application of a cost, or an award.
 const roles=['迪特','简','芬莉','波伊'];
 const advanced=new Map([
  ['114',[0,0,[],'原图有第一阶段。本服从任务 115 开始，未核实本页的接取和发奖。']],
  ['117',[0,70,[],'需口袋中对应阶段的红蝙蝠龙达到 66 级。',[[490,'红蝙蝠龙',66]]]],
  ['118',[0,90,[],'需口袋中对应阶段的红蝙蝠龙达到 86 级。',[[491,'红蝙蝠龙',86]]]],
  ['119',[0,110,[],'需口袋中对应阶段的红蝙蝠龙达到 106 级。',[[492,'红蝙蝠龙',106]]]],
  ['122',[1,50,[[4428,'继承者的戒指（4428）',1]],'三处仙人掌中，仅白色荒野（167，65）的后续选项会写入调查记录。当前只能查看首轮对话。']],
  ['123',[1,70,[[4429,'继承者的戒指（4429）',1],[4433,'双斧铠魔的手臂部件',1]],'脚本还会移除这一阶段的五尾狐。',[[537,'五尾狐',1]]]],
  ['124',[1,90,[[4430,'继承者的戒指（4430）',1]],'原图写二选一。伊夫来克或风特思须达 80 级，脚本却尝试移除这两种宠物和五尾狐共三种宠物。',[[538,'五尾狐',1],[281,'伊夫来克',80],[282,'风特思',80]]]],
  ['125',[1,110,[[4431,'继承者的戒指（4431）',1],[4434,'贝赫鲁家族令牌',1]],'脚本查验令牌，尝试扣除戒指。图示宠物奖励待核。']],
  ['128',[2,50,[[4439,'做的好印章(2)',1],[4445,'变异大红鹰的羽毛',20]],'还会扣除上阶段的印章。']],
  ['129',[2,70,[[4440,'做的好印章(3)',1],[4446,'毒针王蜂的针',10]],'还会扣除印章并移除博士鹰王。',[[539,'博士鹰王',1]]]],
  ['130',[2,90,[[4441,'做的好印章(4)',1],[4447,'毒骨龙的燃烧的碟子',1]],'脚本仅请求发放一枚做的好印章(5)，请保留。']],
  ['131',[2,110,[[4448,'蓝龙的王冠',1],[4442,'做的好印章(5)',5]],'脚本尝试扣 5 枚印章并移除博士鹰王。上阶段只发 1 枚，实际结算待核。',[[540,'博士鹰王',1]]]],
  ['134',[3,50,[[4412,'控制杠杆',1]],'脚本先尝试发放机械鸵鸟，再扣杠杆。']],
  ['135',[3,70,[[4414,'苏夫来克的部品',1],[4415,'苏夫来克之手',2],[4416,'呀呀鸟之翼',1]],'原图写翅膀 2 个，本服脚本只扣 1 个，还会移除机械鸵鸟。',[[541,'机械鸵鸟',1]]]],
  ['136',[3,90,[[105,'铁',10],[106,'钢铁',10]],'钢铁只检查 5 份，脚本却尝试扣 10 份。下方按请求扣除量显示。']],
  ['137',[3,110,[[107,'西斯塔娜之魂',1]],'还会移除上阶段的机械鸵鸟。',[[542,'机械鸵鸟',1]]]]
 ]);
 function inventoryLine(w,materials,totals=pocketTotals(w),label='背包持有'){
  return totals?label+' · '+materials.map(([id,name,need])=>name+' '+(totals.get(id)||0)+' / '+need).join('、'):'背包数量待同步。';
 }
 function levelText(w,needed){
  const n=w?.player?.level;
  return Number.isInteger(n)&&n>0&&n<=255?'当前 '+n+' 级，'+(n>=needed?'已满足 '+needed+' 级要求。':'还需升到 '+needed+' 级。'):'需要 '+needed+' 级，当前等级待同步。';
 }
 function advancedText(id,state,w){
  const [type,level,items,note,pets]=advanced.get(id);
  const title=roles[type]+'专属';
  if(w?.player?.type!==type)return title+'。请核对角色类型。';
  if(state===2)return title+' · 日志已完成。消耗、奖励以实际记录为准。';
  if(state!==1)return title+' · 状态待核对。';
  const lines=[title+' · 本页只读，未开放交付。'];
  if(level)lines.push(levelText(w,level));
  lines.push(note);
  if(items.length){
   const totals=pocketTotals(w);
   lines.push(inventoryLine(w,items,totals),...dropHints(w,items,totals));
  }
  if(pets){
   const rows=petRoster(w);
   if(!rows)lines.push('宠物名单待同步。');
   else lines.push('口袋符合等级 · '+pets.map(([species,name,min])=>name+' ×'+
    rows.filter(p=>p.storage===1&&p.resource===species&&p.level>=min).length).join('、')+'。');
   lines.push('同名宠物分阶段统计。请保留口袋中的同种宠物。');
  }
  return lines.join('\n');
 }
 // These captions describe the current row only. Finished tasks must not
 // prompt another delivery, even if the same items are still in the bag.
 const legacy=new Map([
  ['1',[[[354,'声音的起源',1],[355,'声音的传播',1],[356,'声音的消失',1]],'马吉利塔的德比仅查验三珠。接取繁殖之树时才各扣一颗。']],
  ['2',[[[357,'恢复之叶',1]],'接取时消耗三珠。提交时神树还会扣一枚恢复之叶。']],
  ['104',[[[178,'祝福项链',1]],'埃克特只查验项链。']],
  ['105',[[[179,'女神的腰带',1]],'凌柏林只查验腰带。']],
  ['106',[[[180,'精灵的戒指',1]],'洛维德只查验戒指。']],
  ['132',[[[4410,'控制装置固定板',6]],'马吉利塔的狄默亚（128，86）收取六块固定板。请核对 600 经验。']],
  ['133',[[[4411,'输入装置',2]],'马吉利塔的狄默亚（128，86）收取两个输入装置。请核对 20000 经验。',30]],
  ['138',[[],'马吉利塔的贝乐检查等级，提交时不用交材料。',10]],
  ['139',[[[4418,'莱皮恩的皮',10]],'对白提到拳击兔的皮。实际消耗 10 张普通莱皮恩的皮。交付前收回出战宠物，留一个口袋空位。',15]],
  ['140',[[[4421,'熟的香柚',10]],'在欧文草原的香气之树采摘。未熟和熟透的香柚都不计入。',20]],
  ['141',[[],'在劳吉塔地下 4 层读完石碑后回贝乐处核对。看到石碑不能证明已完成。',25]],
  ['142',[[[4422,'被封印的箱子',1]],'接取时领取箱子，送到米格瑞塔的媞特处。无需再回贝乐。',25]],
  ['143',[[],'原服可能永久移除口袋中全部达Q拉。请先核对唯一一只、未出战且没有装备的达Q拉。']],
  ['144',[[[4436,'变种大嘴怪的样品',1]],'交付一份样品。请为飞天龙留出一个宠物口袋空位。',20]],
  ['145',[[[4423,'水果箱子',1]],'从米格瑞塔农场主处领箱，交给黑尔斯波的水果商贩。']]
 ]);
 function legacyText(id,state,w){
  if(fruitConflict(id,w?.quests)){
   const bag=pocketTotals(w);
   const counts=bag?'当前背包 · 水果箱子 ×'+(bag.get(4423)||0)+'、10年的克拉卡斯果实 ×'+(bag.get(4426)||0):'背包数量待同步。';
   return '任务记录冲突，请保留物品，暂停交付。\n'+
    '任务 146 标题写「叶子」，鲁啵要的是「10年的克拉卡斯果实」。交果时会请求结束任务 145。\n'+
    '两项都请求 8000 经验，不能仅凭经验或完成标记判断送达。\n'+counts;
  }
  const goddess=['104','105','106'].includes(id);
  const boi=id==='132'||id==='133';
  if(boi&&w?.player?.type!==3)return '波伊专属。请核对角色类型。';
  const warning=id==='1'||id==='2'?'图示 3000 GP 在本服未启用。':goddess?'图示 1000 GP 在本服未启用。请保留三类圣物的全部物品。':'';
  if(state===2){
   // The previous quest and a dialogue reply do not establish acceptance.
   if(id==='2'&&w?.quests_snapshot_complete===true&&w.quests?.[2]===2){
    const done='日志已完成。'+warning;
    if(w.quests[3]===1)return done+'\n可在任务簿查看进行中的「树之诅咒」。';
    if(!Object.keys(w.quests).some(q=>Number(q)>=3&&Number(q)<=12))
     return done+'\n后续「树之诅咒」未列入任务簿。神树的答复不能确认接取。'+
      (root.QuestHandoffUI?.locationHint?.()||'本服尚未核实占卜师的位置。');
   }
   if(id==='106')return '日志已完成。'+warning+'后续分支可能扣除全部三类圣物，包括重复件，未开放交付。脚本中的 15 点奖励未启用。\n'+relics(w,'背包保留');
   if(boi&&id==='132'&&!Object.hasOwn(w.quests||{},133))
    return '波伊专属 · 日志已完成。'+levelText(w,30)+'达到 30 级可再找狄默亚。';
   return '日志已完成。'+(warning||'物品变化和奖励请核对实际记录。');
  }
  if(state!==1)return '任务状态待核对。';
  if(id==='133'&&w?.quests?.[132]!==2)return '波伊专属。请先核对第一阶段完成记录。';
  if(id==='139'&&w?.quests&&(w.quests[138]!==2||[140,141,142].some(q=>Object.hasOwn(w.quests,q))))
   return '勇士工会任务记录冲突。请核对第一阶段和后续记录，暂停交付。';
  if(id==='139'&&w?.inventory){
   const held=pocketTotals(w),normal=pocketTotals(w,true);
   if(!held||held.get(4418)!==normal?.get(4418)||held.get(4418)>10)
    return '交付要求背包中恰好有 10 张普通莱皮恩的皮，请先核对。\n'+inventoryLine(w,legacy.get(id)[0],held);
  }
  const [items,info,lv]=legacy.get(id),lines=[];
  if(boi)lines.push('波伊专属 · 按背包统计，不计击杀次数。');
  if(lv)lines.push(levelText(w,lv));
  if((boi||id==='140'||id==='142')&&w?.inventory){
   const [[item,name,n]]=items,held=pocketTotals(w),ordinary=pocketTotals(w,true);
   const total=held?.get(item)||0;
   if(!held||total>n||total!==(ordinary?.get(item)||0)||id==='142'&&!total){
    lines.push('请先核对背包，交付需要恰好 '+n+' 份普通材料（'+name+'）。',inventoryLine(w,items,held));
    return lines.join('\n');
   }
   if(id==='140'&&total===n)return [...lines,'熟的香柚已集齐，请核对奖励空间后返回贝乐处。',inventoryLine(w,items,held)].join('\n');
  }
  lines.push(info+warning);
  if(id==='1')lines.push('图中「静默无语」对应背包里的「声音的消失」。');
  if(items.length){
   const totals=pocketTotals(w,id==='1');
   lines.push(inventoryLine(w,items,totals,id==='1'?'背包普通物品':'背包持有'),...dropHints(w,items,totals));
  }
  if(id==='145'){
   const held=pocketTotals(w),ordinary=pocketTotals(w,true);
   if(held?.get(4423)!==1||ordinary?.get(4423)!==1)
    return '请核对背包，只能交付一个普通水果箱子。\n'+inventoryLine(w,items,held);
  }
  if(id==='143'){
   const pets=petRoster(w)?.filter(p=>p.resource===61);
   lines.push(!pets?'宠物名单待同步。':'达Q拉 · 口袋 '+pets.filter(p=>p.storage===1).length+' 只，出战 '+pets.filter(p=>p.storage===0).length+' 只。');
  }
  return lines.join('\n');
 }
 function relics(w,label){
  const totals=pocketTotals(w);
  if(!totals)return '背包数量待同步。';
  const kinds=[[178,'祝福项链','项链'],[179,'女神的腰带','腰带'],[180,'精灵的戒指','戒指']];
  const summary=label+' · '+kinds.map(([id,name])=>name+' ×'+(totals.get(id)||0)).join('、');
  // NPC 296 reads all copies by item ID. These three items cannot stack.
  const rows=Object.values(w.inventory.pocket),locations=[];
  let count=0;
  for(const [id,,name] of kinds){
   const items=rows.filter(row=>row.item===id);
   if(items.some(row=>row.count!==1))return summary+'\n圣物单格数量异常，请核对背包。';
   if(!items.length)continue;
   count+=items.length;
   locations.push(name+' '+items.map(row=>row.slot).join('、'));
  }
  return summary+(count?'\n背包槽 · '+locations.join('，'):'')+
   (locations.length===kinds.length?'\n若进入交付分支，脚本将请求扣除 '+count+' 件。':'');
 }
 function goddessFinal(state,w){
  const warning='本服未核实任务 107 的起止记录。脚本中的 15 点奖励未启用。';
  if(state!==1)return warning+'请保留三类圣物的全部物品。';
  return warning+'该分支尝试扣除背包中的全部三类圣物，包括重复件。未开放交付。\n'+
   relics(w,'背包持有');
 }
 // D003 menu order. The last two families disagree with the item table.
 const kellyFamilies=[
  ['龙','龙之炎','龙鳞','龙的宝玉'],
  ['恶魔','暗之魔法书','蝙蝠翅膀','恶魔的契约书'],
  ['兽','独角兽之角','尖利的牙齿','猛兽的雕像'],
  ['鸟','天使之翼','风之羽','风的结晶'],
  ['昆虫','昆虫化石','甘露','彩虹虫壳子'],
  ['植物','生命之花','生命的树枝','生命的树叶'],
  ['神秘','鬼魂的宝藏','魔法棒','混沌的结晶'],
  ['机械','钢铁之心','红金属','机械生命的钥匙']
 ];
 const kellyActive=w=>w?.quests_snapshot_complete===true&&w.quests?.[169]===2&&w.quests[170]===1;
 function kellyText(state,w,index){
  if(state===2)return '第二阶段已完成。请保留材料，无需再次交药。';
  if(state!==1||!kellyActive(w))return '请核对两阶段任务记录。强化制作暂未开放。';
  const totals=pocketTotals(w),[family,item,small,large]=kellyFamilies[index];
  const count=id=>totals?' ×'+(totals.get(id)||0):' 待同步';
  const conflict=index>=6?kellyFamilies[index===6?7:6]:null;
  return family+'系 · 仅核对背包，强化制作暂未开放。\n'+
   '第一格候选 '+item+count(4286+index)+'，第二格待核实。\n'+
   '第三格候选 · 持有量与菜单名称\n'+
   '小玻璃瓶'+count(8017)+' · '+small+'\n大玻璃瓶'+count(8018)+' · '+large+
   (conflict?'\n名称冲突！按编号分别为'+conflict[2]+'、'+conflict[3]+'。请保留材料。':'');
 }
 // D110 can remove a core before the draw. A printed sheet is not a receipt.
 const priest=new Map([
  ['109','菜单与图页写 20 级，标题写 30 级。飞天龙交付资格未核实。'],
  ['110','图页要求 55 级运动猫。脚本还按 1 级检查同种宠物，有多只时无法确认会扣哪只。'],
  ['111','脚本检查 75 级斯凯波，并扣九种强化道具各 1 件。'],
  ['112','脚本检查 90 级翁克来斯，并扣九种强化道具各 5 件。'],
  ['113','图页正文与清单的宠物名称不一致。脚本检查 100 级风特思，扣九种强化道具各 10 件。']
 ]);
 // The starter exit asks to end three existing rows together. The script
 // does not read kill counts, and its tooth debit is separate from the log.
 const starter=id=>['161','162','163'].includes(id);
 function starterText(id,state,w){
  if(w?.quests_snapshot_complete!==true||w.quests?.[id]!==state||![1,2].includes(state))
   return '任务状态待核实。';
  if(state===2)return '日志已结束。日志不显示个人击杀数。奖励和物品扣除请另行核对。';
  let note;
  if(id==='161')note='原图要求购买新手皮甲。本服未核实购买条件和图示奖励。';
  if(id==='162')note='目录写狩猎，原图要求带回合成宠物。请勿据此消耗宠物。';
  if(id==='163'){
   const totals=pocketTotals(w);
   note='原图要求一枚变异猪的獠牙。'+(totals?'背包现有 '+(totals.get(8423)||0)+' 枚。':'背包数量待同步。');
  }
  return note+'\n日志不显示个人击杀数。新手村首次奖励传送可能扣除最多 999 枚变异猪的獠牙。';
 }
 const friendship=id=>['165','166','167'].includes(id);
 function friendshipText(id,state,w){
  if(w?.quests_snapshot_complete!==true||w.quests?.[id]!==state||![1,2].includes(state))
   return '任务状态待核实。';
  if(state===2)return '日志已结束。请另行核对背包和通行资格。';
  if(id==='165')return '在「NPC 与旅行」选择布迈的沃普，询问友谊的信物。\n日志不代表已持有信物或取得入场资格。';
  const totals=pocketTotals(w);
  if(!totals)return '背包数量待同步。请勿交付。';
  if(id==='167')return '背包中的友谊的标记 '+(totals.get(4363)||0)+' 个。对白称有效期 24 小时，剩余时间未知。\n伊斯凯森林的卡勒尼可核对通行条件。前往希南遗迹尚未开放。';
  const first=totals.get(4361)||0,second=totals.get(4362)||0;
  const risk=(first>=10)!==(second>=20);
  return '背包 · 迷之碎片 '+first+'/10，神秘碎片 '+second+'/20。\n'+
   '原图写两种各 10 个，沃普要求分别为 10 和 20 个。'+
   (risk?'仅一类达标也可能触发两项扣除。':'')+'暂不开放交付。';
 }
 function caption(id,state,world,family=0){
  if(friendship(id))return friendshipText(id,state,world);
  if(starter(id))return starterText(id,state,world);
  if(priest.has(id)){
   if(world?.quests_snapshot_complete!==true||world.quests?.[id]!==state||![1,2].includes(state))
    return '任务状态待核实。';
   if(state===2)return '已完成。随机奖励需另核宠物记录，请勿重复交付。';
   return '马吉利塔 · 蓝祭祀（92，196）。只看等级，暂不开放交付。\n'+priest.get(id)+
    '\n交付会消耗宠物，奖励随机。';
  }
  if(advanced.has(id))return advancedText(id,state,world);
  if(id==='107')return goddessFinal(state,world);
  if(legacy.has(id)||id==='146')return legacyText(id,state,world);
  if(stones.has(id))return stoneText(id,state,world);
  if(tree.has(id))return treeText(id,state,world);
  if(id==='169'){
   if(state===2&&world?.quests?.[170]===2)return '两个阶段均已完成，无需再次交药。';
   if(state===2)return world?.quests?.[170]===1?'已完成。第二阶段已接取。':'已出示药水。交药须继续与凯利克的原对话并另行确认。';
   if(state!==1)return '任务状态待核实。';
   const totals=pocketTotals(world);
   const n=totals?(totals.get(8019)||0):'待同步';
   return '马吉利塔 · 凯利克（130，95）。解除诅咒药水 '+n+' / 1。特殊道具商人（97，104）有售。出示与交药分开确认。';
  }
  if(id==='170')return kellyText(state,world,family);
  if(profession(id))return professionText(id,state,world);
  return '原版任务说明 · 奖励以服务器实际发放为准';
 }
 function mount(panel){
  const list=panel.querySelector('.journal-list'),sheet=panel.querySelector('figure');
  let selected=null,session=null,signature=null,shownReceipt=null,guide=null,picker=null,family=0;
  function refreshGuide(){
   if(!guide)return;
   const text=caption(selected,session.quests[selected],session,family);
   if(guide.textContent!==text)guide.textContent=text;
  }
  function choose(row){
   if(row.id!=='170'||!kellyActive(session))family=0;
   selected=row.id;picker=null;
   for(const node of list.children)node.setAttribute('aria-pressed',String(node.dataset.quest===selected));
   const note=document.createElement('figcaption');
   guide=null;
   if(row.sheet||priest.has(row.id)||tree.has(row.id)||stones.has(row.id)||profession(row.id)||advanced.has(row.id)||
      legacy.has(row.id)||starter(row.id)||friendship(row.id)||['107','146','169','170'].includes(row.id)){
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

   if(row.id==='170'&&kellyActive(session)){
    const select=document.createElement('select');
    select.setAttribute('aria-label','核对凯利合成材料');
    for(const [name] of kellyFamilies){
     const option=document.createElement('option');
     option.textContent=name+'系 · 核对材料';select.append(option);
    }
    select.selectedIndex=family;
    select.onchange=()=>{
     if(select!==picker||select.parentNode!==sheet||panel.hidden||!kellyActive(session))return;
     if(!kellyFamilies[select.selectedIndex])return;
     family=select.selectedIndex;refreshGuide();
    };
    picker=select;sheet.replaceChildren(image,select,note);
   }else sheet.replaceChildren(image,note);
  }
  return (world,busy,operation)=>{
   const log=world?.quests;
   const next=log?JSON.stringify([log,kellyActive(world)]):null;
   const hidden=!!busy||!log||!Object.keys(log).length;
   if(panel.hidden!==hidden)panel.hidden=hidden;
   if(session!==world||!kellyActive(world))family=0;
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
   session=world;signature=next;guide=null;picker=null;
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
