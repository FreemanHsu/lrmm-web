/* Generic server-dialog projection: text and option IDs never execute as code. */
(function(root){
'use strict';
const questChoice=(d,o)=>(d.resource===210&&[6,12].includes(o.id))||
 ([263,220,217].includes(d.resource)&&[12,2].includes(o.id))||
 (d.resource===251&&[101,32].includes(o.id))||(d.resource===250&&[42,52,62,72,92,102,122,132,152].includes(o.id))||
 (d.resource===207&&[32,42,62,72].includes(o.id))||(d.resource===248&&[22,32,52,62].includes(o.id))||
 ([320,205].includes(d.resource)&&o.id===2)||([268,311,206].includes(d.resource)&&o.id===12);
const guidanceChoice=(d,o)=>d.resource===300&&[2,32].includes(o.id);
const learningChoice=(d,o)=>(d.resource===267&&o.id===201)||(d.resource===256&&o.id===202);
// Service hints only. A missing capability says nothing about the server calendar.
const expeditionTickets='仅看等级和入场券说明。不会查票或传送。';
const kambuTickets='仅核对入场券。最低 51 级，暂不开放入场或传送。';
const fieldReaders=new Map([
 [271,['111',154,106,'可向沃普询问信物和碎片。暂不开放接取或交付。',[2,3,12,34]]],
 [215,['057',92,196,'只看等级菜单。首档菜单写 20 级，任务目录写 30 级，资格待核。不会接任务或交宠。']],
 [742,['057',108,119,'只查看原级宠物兑换资格，需达到 150 级。不会交宠、扣款或传送。']],
 [981,['057',118,93,'只查看宠物升降兑换资格，需达到 150 级。不会交宠、扣款或传送。']],
 [323,['057',162,105,'仅看四个目的地。返程尚未核实，不能传送。']],
 [324,['059',91,162,expeditionTickets]],
 [325,['063',129,73,expeditionTickets]],
 [331,['057',154,93,kambuTickets]],
 [332,['059',99,166,kambuTickets]],
 [333,['063',134,106,kambuTickets]],
 [266,['031',96,191,'只询问金梳子的来历，不会接取或交付任务。',[2]]],
 [270,['002',153,156,'只询问黄金鸟的故事，不会接取或交付任务。',[2]]],
 [259,['060',75,58,'台词中的席拉在这里叫隋拉。只询问眼泪结晶的条件，不会交出任务物品。',[3]]],
 [319,['050',138,98,'只询问全家福的线索，不会交出手套。台词中的席拉请在贝赫鲁找隋拉。',[2]]],
 [202,['066',170,171,'只询问入场条件，资格以追问结果为准。入场会收走全部风之靴，传送未开放。',[3]]],
 [224,['015',168,123,'只询问希望的权杖，不会交出精灵的翅膀。',[2]]],
 [286,['052',45,39,'只询问黄金玻璃瓶和魔法的镜子，不会交出材料。',[2,3,12]]],
 [314,['021',191,194,'只查看远古森林的条件。返程尚未核实，传送未开放。',[]]],
 [1149,['035',203,98,'只读 · 可查看试炼场通行条件。不会检查通行证或进入试炼场。']],
 [235,['131',99,152,'只读 · 可查看目的地。此处未开放传送。']],
 [298,['087',120,160,'只读 · 可查看下一层的通行条件。不会消耗物品或进入下一层。']]
]);
const cityFares=new Map([[229,['057',162,96]],[230,['059',91,153]],
 [231,['060',75,74]],[232,['063',130,64]],[233,['067',93,169]]]);
const fareChoice=(d,o)=>d.resource===281?o.id===5:cityFares.has(d.resource)&&[2,3,4,5].includes(o.id);
const trialLocations=new Map([[290,['057',71,90]],[291,['059',126,123]],
 [292,['060',93,145]],[293,['063',66,147]],[294,['067',212,142]]]);
// These scripts have no matched birth rows. An old menu or a stale capability
// cannot establish event availability, an eligible speaker or a safe return.
const seasonalRisks=new Map([
 [343,'可能消耗宠物'],[1049,'涉及限时传送，返程未核实'],
 [1057,'可能领取随机物品'],[1058,'可能领取宠物'],[1059,'可能消耗材料'],
 [1060,'可能领取随机物品'],[1061,'可能扣除金币'],[1062,'可能消耗材料'],
 [1595,'可能改变限时任务进度']
]);
function returnHint(resource){
 if(resource>=726&&resource<=730)return '足球场返程菜单包含PK场。实际落点未核实，暂不能传送。';
 if(resource===274)return 'PK场返程只列指定城镇，抵达位置未核实。网页暂不提供传送。';
 if(resource===275||resource===276)return 'PK大厅返程要读取角色复活点，实际目的地未核实。网页暂不提供传送。';
 return '';
}
function fieldHint(resource){
 if(resource===225)return 'GP场的入口和等级资格未核实，暂不能传送。';
 if(resource===741||resource>=721&&resource<=725)
  return '足球场资格未核实。兑换可能扣除 5000 面国旗，体验会记录领取次数。暂不能办理。';
 return '';
}
function restrictedHint(resource){
 if(resource===1154||resource===1155)return '天空之城的哨兵只提供问候，未核实兑换服务。请勿交宠。';
 const back=returnHint(resource)||fieldHint(resource);
 if(back)return back;
 const risk=seasonalRisks.get(resource)??(resource>=344&&resource<=349?'涉及跨区传送，返程未核实':'');
 return risk?'节日活动的时间与资格尚未确认。'+risk+'，暂不能办理。':'';
}
function restrictedStatus(resource){
 if(resource===1154||resource===1155)return '未核实兑换服务，暂不能办理。';
 if(returnHint(resource))return '返程尚未核实，暂不能传送。';
 if(fieldHint(resource))return '入场资格尚未核实，暂不能办理。';
 return restrictedHint(resource)?'节日活动暂不能办理。':'';
}
function specialHint(resource){
 if(fieldReaders.has(resource))return fieldReaders.get(resource)[3];
 if(trialLocations.has(resource)&&resource!==290)return '只读 · 可查看三类体验道具。此处不提供领取，不会扣除领取次数。';
 if(cityFares.has(resource))return '选择城镇预览费用，确认后才扣费。PK场资格与返程未核实，暂不能前往。野外目的地不可选。';
 if(resource===290)return '分类列表只读。仅出现单独预览时可确认领取，领取会改变背包和领取记录。';
 return '';
}
function specialSpeaker(world,n){
 if(restrictedHint(n?.resource))return false;
 if(!specialHint(n?.resource))return true;
 const [map,x,y]=fieldReaders.get(n.resource)??trialLocations.get(n.resource)??cityFares.get(n.resource);
 return world?.map===map&&Number.isSafeInteger(n.entry_generation)&&n.entry_generation>0&&
  n.cell?.[0]===x&&n.cell?.[1]===y;
}
function receivedHint(world,d,capabilities){
 if(!fieldReaders.get(d?.resource)?.[4])return '已收到对话，请查看当前内容。';
 if(!d.options?.length)return '对方没有提供选项，读完可关闭。';
 const available=d.options.some(o=>capabilities?.[d.resource]?.choices?.includes(o.id)&&specialChoice(world,d,o));
 return available?'可继续询问，不会接取或交付任务。':'后续操作未开放，读完可关闭。';
}
const regionMaps=new Map([[355,'057'],[356,'183'],[357,'184'],[218,'059'],[254,'115']]);
function regionCurrent(world,d){
 const menu=d.region_menu,speaker=world?.entities?.['5:'+d.npc];
 return menu?.map===regionMaps.get(d.resource)&&world?.map===menu.map&&
  Number.isSafeInteger(menu.level)&&menu.level>0&&world.player?.level===menu.level&&
  Number.isSafeInteger(menu.generation)&&menu.generation>0&&speaker?.kind===5&&
  speaker.resource===d.resource&&speaker.entry_generation===menu.generation&&
  Array.isArray(menu.choices)&&menu.choices.length>0;
}
function regionHint(world,d){
 if(!d.options?.length)return '';
 if(d.resource===355&&Number.isSafeInteger(world.player?.level)&&world.player.level>100)
  return '当前 '+world.player.level+' 级。网页只核对了 1–50 和 51–100 级牧场的传送菜单。';
 if(!regionCurrent(world,d))return '传送条件未核实或已变化，请关闭后重新对话。';
 if(d.resource===355){
  const level=d.region_menu.level;
  return '当前 '+level+' 级，适用 '+(level<=50?'1–50':'51–100')+' 级牧场。选择后直接请求传送。';
 }
 return '';
}
function specialChoice(world,d,o){
 if(restrictedHint(d.resource))return false;
 if(regionMaps.has(d.resource))return regionCurrent(world,d)&&d.region_menu.choices.includes(o.id)&&
   d.text_encoding_valid===true&&o.text_encoding_valid===true&&d.options.includes(o);
 if(!specialHint(d.resource))return true;
 const speaker=world?.entities['5:'+d.npc];
 if(cityFares.has(d.resource))return fareChoice(d,o)&&speaker?.resource===d.resource&&
  specialSpeaker(world,speaker)&&d.options.includes(o)&&window.fareUI?.canPreview(d,o.id);
 const inquiry=fieldReaders.get(d.resource)?.[4];
 if(inquiry)return speaker?.resource===d.resource&&specialSpeaker(world,speaker)&&
  d.speaker_generation===speaker.entry_generation&&d.text_encoding_valid===true&&
  Array.isArray(d.inquiry_choices)&&d.inquiry_choices.includes(o.id)&&inquiry.includes(o.id)&&
  d.options.includes(o)&&o.text_encoding_valid===true&&d.options.filter(r=>r.id===o.id).length===1;
 return trialLocations.has(d.resource)&&speaker?.resource===d.resource&&specialSpeaker(world,speaker)&&
  d.speaker_generation===speaker.entry_generation&&
  d.text_encoding_valid===true&&d.text==='我带来了好消息。我给你们带来了免费的装备'&&
  d.options.length===3&&d.options.includes(o)&&d.options.every((r,i)=>
   r.id===2+i&&r.text_encoding_valid===true&&r.text==='体验道具'+'一二三'[i]);
}
const mentors=new Map([[269,[0,'迪特']],[265,[1,'简']],[322,[2,'芬莉']],[207,[3,'波伊']]]);
function waitForArrival(resource){
 return mentors.has(resource)||[215,323,324,325,331,332,333,742,981].includes(resource);
}
function otherClass(w,resource){
 const role=mentors.get(resource);
 return role&&w?.player?.type!==role[0]?role[1]:null;
}
function dittReview(w,resource){
 const q=w?.quests;
 return resource===269&&w?.map==='057'&&w.player?.type===0&&w.quests_snapshot_complete===true&&
  q?.[115]===1&&![114,116,117,118,119].some(k=>Object.hasOwn(q,k));
}
function dittHint(dialog){
 if(root.professionUI?.canPreview?.(dialog))return dialog.options[0].id===12?
  '实际要求 26 级。请选择下方选项核对口袋，确认后永久交宠。':'交宠和领奖分开办理。请核对奖励后再确认。';
 const option=dialog.options?.length===1&&dialog.options[0];
 if(option?.id===12&&option.text_encoding_valid===true&&option.text==='给你1级红蝙蝠龙')
  return '只读 · 实需 26 级。交付可能移除全部同种口袋宠，领奖需另行对话。';
 return '只读提示 · 红蝙蝠龙须在口袋内达到 26 级。按 Q 核对，不会交宠。';
}
function treeRestriction(world,resource){
 if(resource!==251)return '';
 const q=world?.quests;
 if(world?.map!=='017'||!q||world.quests_snapshot_complete!==true)return '请等待当前地图和任务日志同步。';
 if(Object.keys(q).some(id=>Number(id)>=3&&Number(id)<=12))return '已有后续任务。按 Q 查看任务页，勿重复询问。';
 if(q[2]===2)return root.questHandoffUI?.repeated?.()?
  '已有后续询问记录。按 Q 查看原回复，勿重复提交。':'按 Q 核对后续询问。确认询问可能写入任务进度。';
 if(q[1]!==2)return '请先核对任务「传说的序章」的完成记录。';
 return Object.hasOwn(q,'2')&&q[2]!==1?'神树任务状态待核对。请按 Q 查看日志。':'';
}
function unavailable(resource){
 const risk=restrictedHint(resource);
 if(risk)return risk;
 if(fieldReaders.has(resource))return '当前无法查看，请确认地图和人物位置后重新选择。';
 if(resource>=70&&resource<=74||[93,128].includes(resource))
  return '公会事务暂不可办。可在「社交 → 公会」查看自己的公会记录。';
 if(resource>=36&&resource<=41||resource===64||resource===65)
  return '当前无法办理城战、领地或税率事务。';
 if(resource>=43&&resource<=47||resource>=360&&resource<=363||[1200,1201].includes(resource))
  return '商城包裹暂不可查。查询可能触发发货，未提交订单请求。';
 if(resource===1582)return '暂不能在这里更改复活点。';
 if(resource>=229&&resource<=233||resource===1128)
  return '对战区域的入场条件与返程尚未确认，暂不可前往。';
 if(trialLocations.has(resource)||resource>=351&&resource<=354||resource>=543&&resource<=556||
    resource>=1621&&resource<=1623||[531,1147,1197,1583,1800].includes(resource))
  return '活动时间和资格尚未确认，暂不能参加或领取奖励。';
 return '此NPC服务尚未接入。';
}
// Project only proven GB18030 text; keep the server's strings and IDs intact.
function paintText(node,text,encodingValid){
 node.dataset.textMode=encodingValid===true?'a7-at-lines-v1':'literal-fallback';
 const value=encodingValid===true?text.replace(/\r\n?|\n|@/g,'\n'):text;
 if(node.textContent!==value)node.textContent=value;
}
// Keep the received text intact. A named landmark is an optional direction,
// never a new dialog option or evidence of quest progress.
const clueDestinations=new Map([
 [266,['odin']],[270,['shira']],[259,['heri','manpis','elder','odin']],
 [319,['gordon','shira']],[224,['shira']],[286,['preda']],[314,['elder']]
]);
function walkingClue(world,d,select){
 const key=d?.inquiry_route,route=root.DailyRoute;
 if(!key||!route||!clueDestinations.get(d.resource)?.includes(key)||
    d.text_encoding_valid!==true||!d.text||d.options?.length!==0)return null;
 const speaker=world?.entities?.['5:'+d.npc];
 if(speaker?.resource!==d.resource||!specialSpeaker(world,speaker)||
    d.speaker_generation!==speaker.entry_generation)return null;
 const options=Array.from(select.options).filter(o=>o.value===key&&!o.disabled);
 if(options.length!==1)return null;
 const target=route.itinerary(world.map,key).at(-1);
 const label=route.landmarkLabel(target,key),point=route.edge(target,key)?.anchor;
 if(!label||!point||!options[0].text.endsWith(label))return null;
 const place=options[0].text.replace('（只询问）','');
 return {key,text:place+'（'+point.x+'，'+point.y+'）'};
}
function travelHint(map,d){
 const risk=restrictedHint(d?.resource);
 if(risk)return risk;
 if(d?.resource===281||cityFares.has(d?.resource)){
  const pricing=window.fareUI?.hint?.(d);
  if(pricing)return pricing;
 }
 if(d?.resource===259&&map==='060'&&d.text_encoding_valid===true&&d.text==='*** 继续任务之前, 你需要到黑尔斯波入口去找奥丁(X：195，Y：76)')
  return '奥丁在黑尔斯波入口（153，156）。关闭对话后可在日常路线中选择奥丁。';
 if(specialHint(d?.resource))return specialHint(d.resource);
 if(d?.text_encoding_valid!==true||typeof d.text!=='string')return '';
 // D050.0.1 PC 110–115 uses Korean bytes in this one reply.
 if(map==='031'&&d.resource===339&&d.text==='酒流档 笼霸付空苞 弊狼 凉俺甸篮 唱狼 欺榴狼 沥盔俊辑 劝俺甫 摹绊 乐促匙. 弊措 唱甫 档客林摆绰啊?'&&
    d.options?.length===2&&d.options.every(o=>o.text_encoding_valid===true)&&
    d.options[0].id===2&&d.options[0].text==='档客霖促.'&&
    d.options[1].id===4&&d.options[1].text==='包缴绝促.')
  return '网页释义 · 守门者请你帮忙对付花园里的魔王和手下。此处只能查看对话，未接取任务。';
 const next=map==='017'&&d.resource===263?['014','ling','伊斯拉布湿地']:
  map==='014'&&d.resource===220?['002','lovid','黑尔斯波入口']:null;
 if(!next||!root.DailyRoute)return '';
 const [target,key,region]=next;
 const label=root.DailyRoute.landmarkLabel(target,key),anchor=root.DailyRoute.edge(target,key)?.anchor;
 if(!label||!anchor||!d.text.includes(label))return '';
 return '本服位置 · '+label+'在'+region+'（'+anchor.x+'，'+anchor.y+'）。关闭对话后，可在日常路线中选择「'+region+' · '+label+'」。';
}
const idleTalk='靠近NPC后选择对话。',selectedTalk='已选择NPC，靠近后点击“对话”。';
class NpcUI {
 treeRouteHint(world){
  if(!this.v.live.ready||world!==this.world)return '请等待当前地图和任务日志同步。';
  return treeRestriction(world,251);
 }
 constructor(view){
  this.v=view;this.world=null;this.flow={};this.capabilities={};this.selected=null;this.busy=false;this.generation=0;this.stateVersion=0;this.receipts=new Map();
  this.$=id=>document.getElementById(id);
  this.$('npc-list').onchange=e=>{this.selected=e.target.value||null;this.paint()};
  this.$('npc-open').onclick=()=>this.run(()=>this.open());
  this.$('npc-close').onclick=()=>this.run(()=>this.close());this.paint();
 }
 clear(){this.generation++;this.receipts.clear();this.world=null;this.flow={};this.selected=null;this.busy=false;this.status('连接变化，对话已失效。');this.paint()}
 sync(state){this.generation++;this.receipts.clear();this.world=state.world;this.flow=state.npc_session||{};this.capabilities=state.npc_capabilities||{};this.selected=null;this.busy=false;this.status(idleTalk);this.paint()}
 status(text){this.$('npc-status').textContent=text}
 paintStatus(){
  const speaker=this.flow.dialog||this.world?.entities?.[this.selected];
  const text=this.v.live.ready&&!this.flow.pending&&!this.flow.uncertain&&restrictedStatus(speaker?.resource);
  // Merchants and pet services also own this footer. Clear only our warning.
  const note=this.$('npc-status');
  // The coverage row already explains the quest requirement. Remove only
  // the generic talk prompt, never a receipt or another service's message.
  if(!this.flow.dialog&&!this.flow.pending&&!this.flow.uncertain&&
     (note.textContent===idleTalk||note.textContent===selectedTalk)&&
     treeRestriction(this.world,speaker?.resource))note.textContent='';
  if(text){
   if(!note.textContent.endsWith(text))note.textContent=text;
  }else if(this.restrictedStatus&&note.textContent===this.restrictedStatus)note.textContent='';
  this.restrictedStatus=text?note.textContent:null;
 }
 async run(fn){
  if(this.busy)return;const generation=this.generation,epoch=this.v.live.epoch,stateVersion=this.stateVersion;
  const valid=()=>generation===this.generation&&epoch===this.v.live.epoch;
  let after;
  this.busy=true;this.paint();try{after=await fn()}catch(e){if(valid()&&stateVersion===this.stateVersion)this.status(e.message)}finally{if(valid()){this.busy=false;this.paint()}}
  if(valid()&&typeof after==='function')after();
 }
 async post(path,body){
  if(!this.v.live.ready)throw Error('请等待重新入图');
  if(path!=='/api/npc/close'&&(window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||window.petHealUI?.busy||window.fireballUI?.busy||(window.monsterStunUI?.busy||window.petStatItemUI?.busy))||window.skillLearningUI?.busy||window.questActionUI?.busy))throw Error('请先结束当前角色或技能操作');
  if(path!=='/api/npc/close'&&(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy))throw Error('请等待装备结果同步');
  if(path!=='/api/npc/close'&&window.shopSaleUI?.busy)throw Error('请等待出售结果同步');
  if(path!=='/api/npc/close'&&window.storageUI?.busy||window.starterRewardUI?.busy)throw Error('请先取消奖励预览或等待奖励状态同步');
   if(path!=='/api/npc/close'&&(window.petUI?.busy||window.petReviveUI?.busy||window.petSynthesisUI?.busy))throw Error('请等待宠物操作同步');
  try{return await this.v.live.post(path,{...body,epoch:this.v.live.epoch})}catch(error){
   // A late HTTP transport error cannot supersede the same request's A7 receipt.
   if(path!=='/api/npc/close'&&this.receipts.has(body.request_id))return {status:this.receipts.get(body.request_id)};
   throw error;
  }
 }
 setWalking(active){
  if(this.walking===active)return;
  this.walking=active;
  if(waitForArrival(this.world?.entities[this.selected]?.resource))this.paint();
 }
 async open(){
  const npc=this.world?.entities[this.selected];if(!npc||npc.kind!==5)throw Error('请选择当前可见NPC');
  if(this.walking&&waitForArrival(npc.resource))throw Error('请等导航结束并停稳后再对话。');
  const reason=treeRestriction(this.world,npc.resource);
  if(reason)throw Error(reason);
  if(this.capabilities[npc.resource]?.open!==true||!specialSpeaker(this.world,npc))throw Error(unavailable(npc.resource));
  if(this.v.live.motion?.get(0)?.position_requires_resync){await this.post('/api/resync',{});this.status('正在同步战斗后的位置；恢复后请重新选择NPC。');return}
  const other=otherClass(this.world,npc.resource);
  if(other&&![0,1,2,3].includes(this.world.player.type))throw Error('请先核对角色类型。');
  if(other||dittReview(this.world,npc.resource)){
   if(this.flow.dialog||this.flow.pending||this.flow.uncertain||window.professionUI?.busy||
      !Number.isSafeInteger(npc.entry_generation)||npc.entry_generation<1)
    throw Error('请先结束当前对话并重新选择导师。');
  }else if([265,322,269].includes(npc.resource)){
   const service=window.professionUI,world=this.world,epoch=this.v.live.epoch,generation=this.generation;
   if(!service||service.busy||this.flow.dialog)throw Error('请先结束当前对话或确认。');
   const motion=this.v.live.motion?.get(0);
   if(motion?.cell&&motion?.target&&motion.cell.some((v,i)=>motion.target[i]!==v)){
    this.status('对话可能直接发奖。请停稳后重新入图核对位置，再选择职业导师。');return;
   }
   const candidate=await this.post('/api/quests/profession-preview',{npc_key:npc.key,npc_generation:npc.entry_generation});
   if(generation!==this.generation||epoch!==this.v.live.epoch||world!==this.world||
     world.entities[this.selected]!==npc||service.busy||this.flow.dialog)return;
   // The shared gate checks npc.busy. Only present a preview once run() releases it.
   return ()=>{
    if(this.flow.dialog||this.flow.pending||service.busy||world.entities[this.selected]!==npc)return;
    service.apply({profession_candidate:candidate});
    this.status(service.preview(npc.key)?'请核对本次对话的结果，再决定是否确认。':'职业任务条件已变化，请核对当前日志和位置。');
   };
  }
  await this.post('/api/npc/open',{npc_key:npc.key,expected_resource:npc.resource,npc_generation:npc.entry_generation,request_id:crypto.randomUUID()});
 }
 previewQuest(dialog){
  if(!window.questActionUI?.preview(dialog)){this.status('任务条件已变化，请重新打开当前菜单。');return}
  // One free harvest per explicit dialog choice. Never repeat to chase a random result.
  if(dialog.resource===320&&window.questActionUI.draft?.candidate?.action==='gather'){
   void window.questActionUI.confirm();return;
  }
  if(document.getElementById('quest-panel').hidden)document.querySelector('[data-panel-target="quest-panel"]').click();
 }
 previewGuidance(dialog){
  if(!window.npc300GuidanceUI?.preview(dialog)){this.status('询问条件已变化，请重新打开当前菜单。');return}
  if(document.getElementById('quest-panel').hidden)document.querySelector('[data-panel-target="quest-panel"]').click();
 }
 previewLearning(dialog){
  if(!window.skillLearningUI?.preview(dialog)){this.status('学习条件已变化，请重新打开当前菜单。');return}
  if(document.getElementById('skill-learning-panel').hidden)document.querySelector('[data-panel-target="skill-learning-panel"]').click();
 }
 async select(option){
  const d=this.flow.dialog;if(!d)throw Error('对话已失效');
  if(otherClass(this.world,d.resource))throw Error('职业不符，只能查看问候。');
  if(d.resource===201&&option.id>=92)throw Error('强化制作暂未开放，请按 Q 核对材料。');
  if(d.resource===201&&[52,62,82].includes(option.id))throw Error('请使用单独的任务预览。');
  if(!specialChoice(this.world,d,option))throw Error('此处只能查看已核对的菜单。');
  if(fareChoice(d,option))return window.fareUI?.preview(d,option.id);
  if([265,269,322].includes(d.resource))return window.professionUI?.preview(d);
  if(questChoice(d,option)){this.previewQuest(d);return}
  if(guidanceChoice(d,option)){this.previewGuidance(d);return}
  if(learningChoice(d,option)){this.previewLearning(d);return}
  if(d.resource===383&&option.id===2){
   if(!window.starterRewardUI?.preview(d))throw Error('首次奖励条件已变化，请同步后重新打开菜单');
   return;
  }
  await this.post('/api/npc/select',{npc_key:`5:${d.npc}`,expected_resource:d.resource,npc_generation:this.world.entities['5:'+d.npc]?.entry_generation,request_id:crypto.randomUUID(),revision:d.revision,choice:option.id});
 }
 async close(){
  const active=this.flow.pending||this.flow.dialog;if(!active)return;
  try{await this.post('/api/npc/close',{request_id:active.request_id})}catch(error){
   const current=this.flow.pending||this.flow.dialog;
   if(!current||current.request_id!==active.request_id||this.flow.pending?.closed)return;
   throw error;
  }
 }
 paintKelly(){
  const $=this.$,box=$('npc-kelly');
  if(!box)return;
  const v=this.flow.kelly,d=this.flow.dialog,c=v?.candidate,live=this.v.live,npc=this.world?.entities?.['5:'+d?.npc];
  const detail={
   52:['接取第一阶段','将接取凯利的测试第一阶段，不扣药水。'],
   62:['出示药水','只出示解除诅咒药水，完成第一阶段，不扣药。确认后请保持对话，继续查看下一步。'],
   82:['交药并接取第二阶段','将永久交出一瓶解除诅咒药水并接取第二阶段。暂不开放强化制作。']
  }[c?.choice];
  const valid=()=>c&&detail&&v.status==='available'&&live.epoch===c.epoch&&live.entryGeneration===c.entry&&
   this.world?.map==='057'&&d?.resource===201&&d.npc===c.npc&&d.request_id===c.menu&&d.revision===c.revision&&
   npc?.resource===201&&npc.cell?.[0]===130&&npc.cell[1]===95&&d.options.some(o=>o.id===c.choice)&&
   (c.choice===52||Number.isInteger(c.slot)&&this.world.inventory?.pocket?.[c.slot]?.item===8019);
  const ready=valid(),preview=this.kellyReview,sent=c&&this.kellySent===c;
  if(!ready)this.kellyReview=null;
  const review=ready&&!sent&&preview?.candidate===c;
  const confirmed={52:'已接取。可在特殊道具商人处购买一瓶解除诅咒药水。',62:'已出示药水。请继续当前对话，交药须另行确认。',82:'交药及接取第二阶段已核实，制作暂未开放。按 Q 核对材料。'};
  const note=v?.status==='unknown'?'任务结果待核，请保留记录，勿重复提交。':v?.status==='pending'?'正在核对任务与背包。':
   ready?sent?'已提交，请等待核对，不要重复操作。':review?detail[1]:'请选择下方的任务预览。':
   v?.status==='interrupted'?'出示后原对话已中断，请保留药水和任务记录，勿重复出示。':
   d?.resource===201&&v?.status==='confirmed'?confirmed[v.choice]:'';
  box.hidden=!note;
  $('npc-kelly-note').textContent=note;
  const button=(id,show,label,fn)=>{
   const b=$('npc-kelly-'+id);
   b.hidden=!show;b.disabled=!show||!live.ready||this.busy;
   if(label)b.textContent=label;
   b.onclick=()=>{if(!b.disabled&&live.ready&&!this.busy&&d===this.flow.dialog&&v===this.flow.kelly&&valid())return fn()};
  };
  button('preview',ready&&!sent&&!review,detail&&'预览'+detail[0],()=>{this.kellyReview={candidate:c};this.paint()});
  button('cancel',review,null,()=>{this.kellyReview=null;this.paint()});
  button('confirm',review,detail&&'确认'+detail[0],()=>{
   if(this.kellyReview!==preview||this.kellySent===c)return;
   this.kellySent=c;this.kellyReview=null;
   return this.run(()=>this.post('/api/quests/kelly',{request_id:crypto.randomUUID(),expected:c}));
  });
 }
 paintTrial(){
  const $=this.$,box=$('npc-trial');
  if(!box)return;
  const v=this.flow.trial,c=v?.candidate,d=this.flow.dialog;
  const ready=v?.status==='available'&&c?.epoch===this.v.live.epoch&&c.entry===this.v.live.entryGeneration&&
   c.menu===d?.request_id&&c.revision===d?.revision&&d?.resource===290&&c.npc===d.npc&&
   c.item===897&&c.count===1&&Number.isInteger(c.free)&&c.free>=1&&c.free<=80&&
   this.world?.entities['5:'+d.npc]?.resource===290&&specialSpeaker(this.world,this.world.entities['5:'+d.npc]);
  const preview=this.trialReview;
  const submitted=c&&this.trialSent===c,review=ready&&!submitted&&preview?.candidate===c;
  if(!ready)this.trialReview=null;
  const result=(d?.resource===290||['pending','unknown'].includes(v?.status))&&({pending:'已提交，正在核对原服回复和背包。',unknown:'领取结果未核实，请保留记录，勿重发。',
   delivered:'领取记录已确认，Q版技能术 × 1。可在背包核对。',refused:'原服未发放道具，请核对回复。'})[v?.status];
  const message=result||(!ready?'':submitted?'已提交或结果未明，请核对，不能重发。':review?
   '免费领取限时道具 Q版技能术 × 1，背包剩余 '+c.free+' 格。领取会消耗本角色的一次机会，无法撤销。':
   '仅可预览 Q版技能术，其他物品暂不开放。');
  box.hidden=!message;
  $('npc-trial-note').textContent=message;
  const buttons=(id,show,fn)=>{
   const n=$('npc-trial-'+id);
   n.hidden=!show;n.disabled=!show||this.busy||!this.v.live.ready;
   n.onclick=()=>{if(!n.disabled&&this.flow.trial===v&&this.flow.dialog===d&&this.v.live.ready&&!this.busy)fn()};
  };
  buttons('preview',ready&&!submitted&&!review,()=>{this.trialReview={candidate:c};this.paint()});
  buttons('cancel',review,()=>{this.trialReview=null;this.paint()});
  buttons('confirm',review,()=>{
   if(this.trialReview!==preview||this.trialSent===c||this.v.live.epoch!==c.epoch||this.v.live.entryGeneration!==c.entry)return;
   this.trialSent=c;this.trialReview=null;
   return this.run(()=>this.post('/api/npc/trial-gift',{request_id:crypto.randomUUID(),expected:c}));
  });
 }
 event(e){
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(e.type==='npc_session'){
   this.stateVersion++;this.flow=e.state;
   const status=e.result?.status;
   if(['received','closed'].includes(status)){if(this.receipts.size>=256)this.receipts.delete(this.receipts.keys().next().value);this.receipts.set(e.result.request_id,status)}
   this.status(status==='effects_observed'?'任务日志已更新，请核对进度。':status==='pending'?'正在等待NPC对话。':status==='received'?receivedHint(this.world,e.state.dialog,this.capabilities):status==='unconfirmed'?'未收到完整对话，正在重新同步；不会自动重发。':e.state.pending?.closed?'已关闭窗口，等待旧回复结束。':!e.state.dialog?'对话已关闭；未发送游戏取消包。':'');
  }
  this.paint();
 }
 hitAt(x,y,unique=false){
  if(!this.world||!this.v.live.ready)return null;
  let hit=null;
  for(const n of Object.values(this.world.entities)){
   if(n.kind!==5)continue;
   const p=WorldNavigation.gridToWorld(...n.cell);
   if(Math.abs(p.x-x)>=30||y<=p.y-70||y>=p.y+15)continue;
   if(!unique)return n;
   if(hit)return null;
   hit=n;
  }
  return hit;
 }
 pickAt(x,y){
  const hit=this.hitAt(x,y);
  if(!hit)return false;
  this.selected=hit.key;
  const warning=restrictedStatus(hit.resource);
  this.status(warning?'已选择NPC，'+warning:this.capabilities[hit.resource]?.open===true&&specialSpeaker(this.world,hit)?
   selectedTalk:unavailable(hit.resource));
  this.paint();return true;
 }
 // Only the existing open action is eligible. Never choose a menu line,
 // interrupt an open dialogue or start a position resync on a scene click.
 directTalk(npc){
  const {live,sim,nav}=this.v,m=live.motion?.get(0),owner=sim?.player;
  if(!npc||this.world?.entities[this.selected]!==npc||this.world!==this.v.liveWorld||
     !live.ready||live.movementUncertain||live.movingPost||live.pending?.size||
     this.busy||this.flow.dialog||this.flow.pending||this.flow.uncertain||this.$('npc-open').disabled||
     !(this.world.player.hp>0)||this.world.combat?.target||this.world.inventory_operation?.status==='pending'||
     root.gameplay?.attackFlight||root.gameplay?.attackUncertain||root.gameplay?.fighting?.size||
     root.fireballUI?.preview||!owner||owner.segment||owner.route?.length||sim.updates?.length||
     m?.position_requires_resync||m?.position_valid!==true||
     !root.DailyRoute?.withinNpcRange(m,owner.cell,nav,npc.cell))return false;
  this.$('npc-open').click();return true;
 }
 // Use the speaker in the received dialog. Changing the nearby list
 // does not relabel an earlier reply or authorize a service.
 paintSpeaker(dialog){
  const id=dialog?.resource;
  if(this.speaker===id)return;
  this.speaker=id;
  const pack=root.NPC_ASSETS?.['npc:'+id],box=this.$('npc-speaker');
  const step=pack?.clips?.['0:0']?.steps?.[0],f=pack?.textures?.[step?.texture];
  const atlasId=pack?.atlasResource??id;
  const valid=Number.isSafeInteger(id)&&id>0&&pack?.resource===id&&Number.isSafeInteger(atlasId)&&atlasId>0&&pack.atlas==='npc/'+atlasId+'.png'&&
   f&&[f.sx,f.sy,f.w,f.h].every(v=>Number.isSafeInteger(v)&&v>=0)&&f.w>0&&f.h>0;
  box.hidden=!valid;
  const portrait=this.$('npc-figure');
  this.$('npc-name').textContent=valid?pack.name:'';
  if(!valid){portrait.style.backgroundImage='';return}
  portrait.style.width=f.w+'px';portrait.style.height=f.h+'px';
  portrait.style.backgroundImage='url("'+pack.atlas+'")';
  portrait.style.backgroundPosition=(-f.sx)+'px '+(-f.sy)+'px';
  portrait.style.zoom=String(Math.min(1,98/f.w,112/f.h));
 }
 paintClue(hint,d,fallback){
  const select=this.$('daily-destination'),live=this.v.live;
  const clue=live.ready&&walkingClue(this.world,d,select);
  if(!clue){
   this.clue=null;
   if(hint.textContent!==fallback)hint.textContent=fallback;
   hint.hidden=!fallback;
   return;
  }
  const stamp=()=>JSON.stringify([this.generation,live.epoch,live.entryGeneration,live.generation,
   d.request_id,d.revision,d.npc,d.resource,d.speaker_generation,d.text,d.inquiry_route]);
  const key=stamp();
  const busy=()=>this.busy||this.flow.pending||this.flow.uncertain||select.disabled;
  if(this.clue?.dialog!==d||this.clue.stamp!==key){
   const button=document.createElement('button');
   button.type='button';button.textContent='查看路线';
   button.title='在日常路线中预览，不会自动步行';
   button.onclick=event=>{
    if(event.detail>1||this.clue?.button!==button||this.flow.dialog!==d||!live.ready||
       this.v.live!==live||stamp()!==key||busy()||button.disabled||
       walkingClue(this.world,d,select)?.text!==clue.text)return;
    this.$('npc-routes').open=true;
    this.$('npc-panel').scrollTop=0;
    select.value=clue.key;select.dispatchEvent(new Event('change'));
    const preview=this.$('daily-route-preview');
    if(select.value===clue.key&&!select.disabled&&!preview.disabled)preview.click();
    select.focus({preventScroll:true});
   };
   hint.replaceChildren('本服位置 · '+clue.text,button);
   hint.hidden=false;
   this.clue={dialog:d,stamp:key,button};
  }
  this.clue.button.disabled=!!busy();
 }
 paint(){
  const $=this.$,ready=!!this.world&&this.v.live.ready,d=this.flow.dialog,pending=this.flow.pending;
  this.paintTrial();this.paintKelly();
  const npcs=Object.values(this.world?.entities||{}).filter(e=>e.kind===5).sort((a,b)=>a.id-b.id);
  const labels=npcs.map(n=>{
   const name=window.NPC_ASSETS?.[`npc:${n.resource}`]?.name||({281:'莫纳斯',265:'阿弗莱德',269:'合成能手',322:'赫斯'})[n.resource];
   return `${typeof name==='string'&&name?name:`NPC #${n.id}`} · (${n.cell})`;
  });
  const signature=JSON.stringify(npcs.map((n,i)=>[n.key,n.resource,n.cell,labels[i]]));
  if(this.listSignature!==signature){this.listSignature=signature;$('npc-list').replaceChildren(new Option('请选择…',''),...npcs.map((n,i)=>new Option(labels[i],n.key)))}
  if(!npcs.some(n=>n.key===this.selected))this.selected=null;$('npc-list').value=this.selected||'';
  this.paintStatus();
  const npc=this.world?.entities[this.selected],treeStage=treeRestriction(this.world,npc?.resource),canOpen=this.capabilities[npc?.resource]?.open===true&&specialSpeaker(this.world,npc)&&!treeStage&&(npc?.resource!==300||this.world?.map==='113');
  const approaching=this.walking&&waitForArrival(npc?.resource);
  $('npc-open').disabled=!!approaching||!ready||this.busy||!!pending||!!this.flow.uncertain||((window.petUI?.busy||(window.petReviveUI?.busy||window.petSynthesisUI?.busy||(window.storageUI?.busy||window.starterRewardUI?.busy||window.shopSaleUI?.busy||(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)||(window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||window.petHealUI?.busy||window.fireballUI?.busy||(window.monsterStunUI?.busy||window.petStatItemUI?.busy))||window.skillLearningUI?.busy||window.questActionUI?.busy))))||this.world?.skill_operation?.status==='pending')||!canOpen;
  $('npc-list').disabled=!ready||this.busy||!!pending;
  const other=otherClass(this.world,npc?.resource);
  $('npc-coverage').textContent=approaching?'正在导航。请等导航结束并停稳后再对话。':treeStage?treeStage:npc&&!canOpen?unavailable(npc.resource):other?'该英雄任务仅限'+other+'。当前角色只能查看问候。':specialHint(npc?.resource)?specialHint(npc.resource):dittReview(this.world,npc?.resource)?'只查看合成能手的提示，不会交宠或再次接取。':'当前开放已确认的对话；未完成核验的选项暂不可选。';
  $('npc-dialog').hidden=!d&&!pending;
  this.paintSpeaker(d);
  const hint=$('npc-route-hint');
  if(hint){
   const text=!ready?'':otherClass(this.world,d?.resource)?'当前角色只能查看问候，未接取任务。':d?.resource===290&&this.flow.trial?.status==='available'?
    '列表仅供查看。下方可单独预览领取 Q版技能术。':dittReview(this.world,d?.resource)?
    dittHint(d):regionMaps.has(d?.resource)?regionHint(this.world,d):
    [265,269,322].includes(d?.resource)?window.professionUI?.hint?.(d)||'':travelHint(this.world.map,d);
   this.paintClue(hint,d,text);
  }
  paintText($('npc-text'),d?d.text:(pending?.closed?'对话窗口已关闭，等待旧回复结束。':pending?'正在等待服务器…':''),d?.text_encoding_valid);
  $('npc-close').disabled=!ready||this.busy||!(d||pending)||!!pending?.closed;
  const list=$('npc-options'),live=this.v.live;
  // A new reply replaces the controls. Unrelated world events keep the
  // existing nodes so keyboard focus and both scroll positions survive.
  const menuKey=()=>JSON.stringify([this.generation,live.epoch,live.generation,live.entryGeneration,
    d?.request_id,d?.revision,d?.npc,d?.resource,d?.speaker_generation,d?.text,d?.text_encoding_valid,
    d?.options?.map(o=>[o.id,o.text,o.text_encoding_valid])]);
  const key=menuKey(),changed=this.menuKey!==key||this.menuDialog!==d||
   d?.options?.some((option,i)=>this.menuOptions?.[i]!==option);
  const options=(d?.options||[]).map((option,index)=>{
   const b=changed?document.createElement('button'):list.children[index];
   if(changed){
    b.type='button';b.style.whiteSpace='pre-wrap';b.dataset.choice=option.id;
    paintText(b,option.text,option.text_encoding_valid);
    b.onclick=event=>{
     if(event?.detail>1||this.flow.dialog!==d||key!==menuKey()||this.menuKey!==key||
        list.children[index]!==b||d.options[index]!==option||b.disabled||!live.ready||this.busy||
        this.flow.pending||this.flow.uncertain)return;
     this.paint();
     if(b.disabled||list.children[index]!==b)return;
     if(fareChoice(d,option))return window.fareUI?.preview(d,option.id);
     if([265,269,322].includes(d.resource))return window.professionUI?.preview(d);
     if(guidanceChoice(d,option))return this.previewGuidance(d);
     if(questChoice(d,option))return this.previewQuest(d);
     if(learningChoice(d,option))return this.previewLearning(d);
     return this.run(()=>this.select(option));
    };
   }
   const level=this.world?.player?.level;
   const kellyLocked=d.resource===201&&(option.id>=92||[52,62,82].includes(option.id)||option.id===72&&
     !(this.flow.kelly?.status==='confirmed'&&this.flow.kelly.choice===62));
   const wrongLevel=d.resource===355&&[2,3].includes(option.id)&&
     !(Number.isInteger(level)&&level>=1+50*(option.id-2)&&level<=50*(option.id-1));
   const allowed=otherClass(this.world,d.resource)?false:dittReview(this.world,d.resource)?[12,22].includes(option.id)&&window.professionUI?.canPreview(d):!kellyLocked&&!wrongLevel&&specialChoice(this.world,d,option)&&(fareChoice(d,option)&&window.fareUI?.canPreview(d,option.id)||[265,269,322].includes(d.resource)&&window.professionUI?.canPreview(d)||(this.capabilities[d.resource]?.choices||[]).includes(option.id)||guidanceChoice(d,option)&&window.npc300GuidanceUI?.canPreview(d)||d.resource===383&&option.id===2&&window.starterRewardUI?.canPreview(d)||learningChoice(d,option)&&window.skillLearningUI?.canPreview(d)||questChoice(d,option)&&window.questActionUI?.canPreview(d))&&option.id>0&&d.options.filter(o=>o.id===option.id).length===1;
   b.disabled=!ready||this.busy||!!pending||!!this.flow.uncertain||((window.petUI?.busy||(window.petReviveUI?.busy||window.petSynthesisUI?.busy||(window.storageUI?.busy||window.starterRewardUI?.busy||window.shopSaleUI?.busy||(window.equipmentUI?.busy||window.petEquipmentUI?.busy||window.petUnequipUI?.busy)||(window.growthUI?.busy||window.skillAllocationUI?.busy||(window.selfEvasionUI?.busy||window.petHealUI?.busy||window.fireballUI?.busy||(window.monsterStunUI?.busy||window.petStatItemUI?.busy))||window.skillLearningUI?.busy||window.questActionUI?.busy))))||this.world?.skill_operation?.status==='pending')||!allowed;
   b.title=kellyLocked?(option.id>=92?'制作暂未开放，请按 Q 核对材料':option.id===72?'请先核对出示药水的结果':'请使用单独的任务预览'):
    wrongLevel?'请选择当前等级对应的牧场':allowed?'':'此选项的结果尚未完成核验';
   return b;
  });
  if(changed){
   list.replaceChildren(...options);
   list.scrollTop=$('npc-text').scrollTop=0;
   this.menuKey=key;this.menuDialog=d;this.menuOptions=d?.options?.slice();
  }
 }
}
root.NpcUI=NpcUI;
})(window);
