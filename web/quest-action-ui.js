/* Reviewed quest confirmation UI. Server state remains authoritative. */
(function(root){
'use strict';
const copy=x=>JSON.parse(JSON.stringify(x)),object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const int=(x,max=65535)=>Number.isSafeInteger(x)&&x>=0&&x<=max;
const exact=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const equal=(a,b)=>a===b||Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]))||object(a)&&object(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
const positive=x=>int(x,Number.MAX_SAFE_INTEGER)&&x>0;
const npcKey=x=>typeof x==='string'&&/^5:(?:[0-9]|[1-5][0-9]|6[0-3])$/.test(x);
const itemBounds={slot:79,item:65535,count:65535,option:255,option_level:255,duration:4294967295,synergy:255,synergy_level:255};
const inventory=x=>exact(x,['pocket','equipment'])&&['pocket','equipment'].every(name=>object(x[name])&&Object.entries(x[name]).every(([key,row])=>exact(row,Object.keys(itemBounds))&&Object.entries(itemBounds).every(([field,max])=>int(row[field],field==='slot'&&name==='equipment'?14:max))&&key===String(row.slot)));
const occupied=x=>inventory(x)&&[x.pocket,x.equipment].every(rows=>Object.values(rows).every(r=>r.item&&r.count));
const quests=x=>object(x)&&Object.keys(x).length<=1865&&Object.entries(x).every(([key,state])=>/^(0|[1-9][0-9]{0,4})$/.test(key)&&Number(key)<=65535&&int(state,255));
const before=x=>exact(x,['quests','gold','inventory'])&&quests(x.quests)&&int(x.gold,4294967295)&&inventory(x.inventory);
const profiles={
 210:{quest:1,map:'057',name:'德比',title:'传说的序章',accept:6,submit:12},
 263:{quest:104,map:'017',name:'埃克特',title:'女神的祝福第1阶段',accept:12,submit:2,
  item:178,material:'祝福项链',where:'米格瑞塔东海岸（017）埃克特（202，164）',target:'飞天猪或奶嘴鹰',
  replies:{accept:'好，我相信你。祝你好运。',submit:'好东西！不错小伙子！你需要的其他东西可以到伊斯拉布湿地去找凌柏林(X:214, Y:165)，他会想办法帮助你的',missing:'如果你忘记了自己需要做什么任务，你可以点击屏幕右下角的“任务”按钮'}},
 220:{quest:105,map:'014',name:'凌柏林',title:'女神的祝福第2阶段',accept:12,submit:2,
  item:179,material:'女神的腰带',where:'伊斯拉布湿地（014）凌柏林（37，61）',target:'绿蔬',
  replies:{accept:'呵呵，我讨厌懦夫。请快帮我！',submit:'非常感谢你！我要是像你一样勇猛就好了。现在你到黑尔斯波入口找警卫兵洛维德吧(X:227, Y:62)，他需要你的帮助。',missing:'我需要你的帮助找到女神的腰带，抓住刺刺猪和绿蔬就能得到！拜托了！'}},
 217:{quest:106,map:'002',name:'洛维德',title:'女神的祝福第3阶段',accept:12,submit:2,
  item:180,material:'精灵的戒指',where:'黑尔斯波入口（002）洛维德（134，121）',target:'飞天龙或红眼蓝鲸',
  replies:{accept:'快点...我的身体越来越弱了',submit:'哦，谢谢你，我感觉好多了！你终于找到第三件宝贝。现在去找鲁狄斯的杰里西（X：47 Y：158）吧，他会带给你女神的祝福的。',missing:'快点给我精灵的戒指，谢谢。。'}},
 250:{quest:138,map:'057',name:'贝乐 合成员',title:'勇士工会任务第1阶段',accept:42,submit:52},
 251:{quest:2,map:'017',name:'神树',title:'繁殖之树',accept:101,submit:32}
};
const hunt=root.QuestGuildHunt,late=root.QuestGuildLate;
const questProfile=q=>q===139?hunt?.profile:late?.profile(q)||Object.values(profiles).find(p=>p.quest===q);
// All five stages share Belle. Only the frozen preimage selects the stage.
const candidateProfile=c=>late?.candidate(c)||(c?.expected_resource===250&&c.expected?.quests?.['138']===2?
 hunt?.profile:profiles[c?.expected_resource]);
const heroFields=['name','level','experience','next_experience'];
const counter=x=>typeof x==='string'&&/^(0|[1-9][0-9]{0,19})$/.test(x)&&BigInt(x)<(1n<<64n);
function heroBefore(x){
 if(!exact(x,['quests','gold','inventory','hero']))return false;
 const {hero:h,...assets}=x;
 return before(assets)&&exact(h,heroFields)&&typeof h.name==='string'&&!!h.name&&int(h.level)&&h.level>0&&
  counter(h.experience)&&counter(h.next_experience)&&BigInt(h.experience)<BigInt(h.next_experience);
}
function guildBefore(action,x){
 if(!heroBefore(x)||!occupied(x.inventory)||[139,140,141,142].some(q=>Object.hasOwn(x.quests,q)))return false;
 const h=x.hero;
 const items=Object.values(x.inventory.pocket);
 if(items.some(r=>r.item===4417))return false;
 return action==='accept'?!Object.hasOwn(x.quests,'138'):action==='submit'&&x.quests['138']===1&&
  h.level>=10&&items.length<80&&BigInt(h.experience)+600n<BigInt(h.next_experience);
}
const goddessStages=[104,105,106];
const goddess=q=>goddessStages.includes(q);
function actionBefore(action,x,q=1){
 if(late?.profile(q))return late.eligible(q,action,x,heroBefore);
 if(q===138)return guildBefore(action,x);
 if(q===139){
  if(!occupied(x?.inventory))return false;
  if(action!=='submit')return heroBefore(x)&&hunt?.eligible(action,x)===true;
  if(!object(x))return false;
  const {roster,...assets}=x;
  return heroBefore(assets)&&hunt?.eligible(action,x)===true;
 }
 if(goddess(q)){
  if(!heroBefore(x)||x.hero.level<6||goddessStages.some(prev=>prev<q&&x.quests[prev]!==2)||
     [105,106,107].some(later=>later>q&&Object.hasOwn(x.quests,later)))return false;
  return action==='accept'?!Object.hasOwn(x.quests,q):action==='submit'&&x.quests[q]===1;
 }
 return before(x)&&!!questProfile(q)&&(q!==2||x.quests['1']===2)&&(action==='accept'?!Object.hasOwn(x.quests,String(q))&&(q!==2||[354,355,356].every(id=>Object.values(x.inventory.pocket).some(r=>r.item===id&&r.count>0))):action==='submit'&&x.quests[String(q)]===1);
}
const beadCount=(bag,id,all=false)=>Object.values(bag.pocket).filter(r=>r.item===id&&
 (all||['option','option_level','duration','synergy','synergy_level'].every(k=>r[k]===0))).reduce((n,r)=>n+r.count,0);
const materialCount=(bag,p)=>Object.values(bag.pocket).filter(r=>r.item===p.item).reduce((n,r)=>n+r.count,0);
const candidate=x=>exact(x,['epoch','npc_key','expected_resource','revision','action','expected'])&&positive(x.epoch)&&npcKey(x.npc_key)&&int(x.expected_resource)&&positive(x.revision)&&!!candidateProfile(x)&&actionBefore(x.action,x.expected,candidateProfile(x).quest);
const choice=d=>object(d)&&Array.isArray(d.options)&&d.options.every(o=>object(o)&&int(o.id))&&int(d.resource)&&
 (late?.recognizes(d)===true||hunt?.menu(d)===true||Object.hasOwn(profiles,d.resource)&&d.options.filter(o=>[profiles[d.resource].accept,profiles[d.resource].submit].includes(o.id)).length===1);
const labels={sent:'已发送，隐藏进度待核对。',pending:'已提交，等待服务器确认；发送后不能撤销。',confirmed:'服务器已确认任务操作。',rejected:'服务器未接受此次提交，请查看NPC的回复。',conflict:'任务结果存在差异，请同步当前连接；不会自动重发。',unconfirmed:'任务结果未确认，请同步当前连接；不会自动重发。'};
const unsettled=op=>op&&['pending','conflict','unconfirmed'].includes(op.status);
const dialogItem=x=>exact(x,['id','text','text_encoding_valid'])&&int(x.id)&&typeof x.text==='string'&&typeof x.text_encoding_valid==='boolean';
const observedDialog=x=>exact(x,['npc','items','text','text_encoding_valid','options'])&&int(x.npc,63)&&Array.isArray(x.items)&&x.items.length<=255&&x.items.every(dialogItem)&&Array.isArray(x.options)&&equal(x.options,x.items.slice(1))&&x.text===(x.items[0]?.text||'')&&x.text_encoding_valid===(x.items[0]?.text_encoding_valid??true);
function consumption(op){
 const rows=op.observed?.consumed;
 if(op.observed===null)return !['confirmed','rejected'].includes(op.status);
 if(!Array.isArray(rows))return false;
 const wanted=op.action==='accept'?[354,355,356]:[357],bag=copy(op.expected.inventory.pocket),seen=new Set();
 if(rows.length>wanted.length)return false;
 for(let i=0;i<rows.length;i++){
  const r=rows[i];if(!exact(r,['item','quantity','slot','before','after'])||!wanted.includes(r.item)||seen.has(r.item)||r.quantity!==1||!int(r.slot,79))return false;
  seen.add(r.item);
  const source=Object.values(bag).sort((a,b)=>a.slot-b.slot).find(x=>x.item===r.item&&x.count>0);
  if(!source||source.slot!==r.slot||!equal(source,r.before))return false;
  const after=source.count===1?null:{...source,count:source.count-1};
  if(!equal(after,r.after))return false;
  if(after===null)delete bag[String(r.slot)];else bag[String(r.slot)]=after;
 }
 return op.status==='confirmed'?rows.length===wanted.length:op.status==='rejected'?rows.length===0:true;
}
function guildReceipt(op){
 const o=op.observed,accept=op.action==='accept',complete=op.status==='confirmed';
 if(op.status==='rejected')return false;
 if(o===null)return !complete;
 if(o.quest!==null&&!equal(o.quest,{quest:138,state:accept?1:2}))return false;
 if(accept)return o.dialog===null&&o.item===null&&o.experience===null&&(!complete||o.quest!==null);
 const h=op.expected.hero;
 if(o.experience!==null&&o.experience!==String(BigInt(h.experience)+600n))return false;
 let slot=0;while(Object.hasOwn(op.expected.inventory.pocket,slot))slot++;
 if(o.item!==null&&!equal(o.item,{slot,item:4417,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}))return false;
 if(o.dialog!==null&&(o.dialog.npc!==op.npc||!o.dialog.text_encoding_valid||o.dialog.items.length!==1||
    o.dialog.items[0].id!==0||o.dialog.text!==`恭喜你,${h.name} ，你已经是我们工会的一员了。作为一个新人，你还有更多的事情要做，如果你努力了，你将成为一个更强大勇士。好了，15级的时候再来找我吧`))return false;
 return !complete||Object.values(o).every(value=>value!==null);
}
function operation(op){
 const keys=['kind','request_id','action','quest','npc','expected','status','observed','epoch','npc_key','revision','write_started'];
 if(object(op)&&Object.hasOwn(op,'prior_session'))keys.push('prior_session');
 if(!exact(op,keys)||op.kind!=='quest_action'||typeof op.request_id!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id)||!questProfile(op.quest)||!int(op.npc,63)||op.npc_key!==`5:${op.npc}`||!actionBefore(op.action,op.expected,op.quest)||!positive(op.epoch)||!positive(op.revision)||typeof op.status!=='string'||!Object.hasOwn(labels,op.status)||typeof op.write_started!=='boolean'||Object.hasOwn(op,'prior_session')&&typeof op.prior_session!=='boolean')return false;
 const o=op.observed;
 if(op.status==='sent'&&op.action!=='inspect')return false;
 const fields=late?.pets(op.quest,op.action)?['quest','dialog','consumed','item','experience','pet']:
  late?.profile(op.quest)?['quest','dialog','consumed','item','experience']:
  op.quest===139&&op.action==='submit'?['quest','dialog','consumed','pet','experience']:
  op.quest===138?['quest','dialog','item','experience']:op.quest===2?['quest','dialog','consumed']:['quest','dialog'];
 if(late?.profile(op.quest)&&op.expected.growth)fields.push('growth');
 if(o!==null&&(!exact(o,fields)||o.quest!==null&&(!exact(o.quest,['quest','state'])||!int(o.quest.quest)||!int(o.quest.state,255))||o.dialog!==null&&!observedDialog(o.dialog)))return false;
 if(o!==null&&!op.write_started)return false;
 if(late?.profile(op.quest))return late.receipt(op);
 if(op.quest===138)return guildReceipt(op);
 if(op.quest===139)return hunt.receipt(op);
 if(op.quest===2&&!consumption(op))return false;
 const d=o?.dialog,finishedDialog=d?.npc===op.npc&&d.text_encoding_valid===true&&d.items.length===1&&d.items[0].id===0;
 if(goddess(op.quest)){
  const p=questProfile(op.quest);
  if(op.status==='confirmed'&&(d?.text!==p.replies[op.action]||op.action==='submit'&&!materialCount(op.expected.inventory,p)))return false;
  if(op.status==='rejected'&&d?.text!==p.replies.missing)return false;
 }
 if(op.status==='confirmed')return op.write_started&&o?.quest?.quest===op.quest&&o.quest.state===(op.action==='accept'?1:2)&&finishedDialog;
 if(op.status==='rejected')return op.write_started&&op.action==='submit'&&o?.quest===null&&finishedDialog;
 return true;
}
class QuestActionUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById('quest-action-'+id);this.serial=0;this.eventId=0;
  this.request=null;this.flight=null;this.operation=null;this.previousOperation=null;this.unknown=false;this.retired=new Set();this.refreshed=new Set();
  this.clear();this.$('confirm').onclick=()=>this.confirm();this.$('cancel').onclick=()=>this.cancel();
 }
 clear(){this.guidanceState=null;this.guidance?.clear();this.handoffState=null;this.handoff?.clear();this.serial++;this.world=null;this.dialog=null;this.candidate=null;this.draft=null;this.flight=null;this.note='等待任务状态同步。';this.paint()}
 // The root combines independent busy flags; never call the shared gate here.
 get localBusy(){return !!(this.draft||this.flight||this.request||this.unknown||this.invalid||unsettled(this.operation))}
 get busy(){return this.localBusy||!!this.handoff?.busy||!!this.guidance?.busy}
 context(){return {serial:this.serial,epoch:this.v.live.epoch,stream:this.v.live.generation,world:this.world,map:this.world?.map,actor:this.world?.player?.entity_id}}
 current(c){return c.serial===this.serial&&c.epoch===this.v.live.epoch&&c.stream===this.v.live.generation&&c.world===this.world&&c.map===this.world?.map&&c.actor===this.world?.player?.entity_id}
 bound(){return !!this.world&&typeof this.world.map==='string'&&!!this.world.map&&this.boundEpoch===this.v.live.epoch&&this.boundStream===this.v.live.generation&&this.boundMap===this.world.map&&this.boundActor===this.world.player?.entity_id}
 gate(){
  if(this.previousOperation?.write_started&&unsettled(this.previousOperation))
   return '上次任务可能已经提交。请先核对任务、背包和奖励，不要再次提交。';
  if(this.guidance?.busy)return '请先结束卡勒尼询问预览或等待结果同步。';
  if(this.handoff?.busy)return '请先结束神树询问预览或等待结果同步。';
  if(!this.v.live.ready||!this.bound()||!int(this.world.player?.entity_id)||this.invalid)return '等待当前连接与任务同步。';
  if(this.flight||this.request||this.unknown||unsettled(this.operation))return '请等待任务结果；结果未明时不会重发。';
  if(typeof this.v.questActionGate!=='function')return '等待操作状态同步。';
  const shared=this.v.questActionGate();return shared===''?'':typeof shared==='string'?shared:'请等待当前操作完成。';
 }
 matches(d){
  const c=this.candidate,w=this.world,n=w?.entities?.[c?.npc_key],p=candidateProfile(c);
  const assets={quests:w?.quests,gold:w?.player?.gold,inventory:w?.inventory};
  if(p?.quest===138||p?.quest===139||late?.profile(p?.quest)||goddess(p?.quest))assets.hero=Object.fromEntries(heroFields.map(k=>[k,w?.player?.[k]]));
  if(late?.profile(p?.quest))Object.assign(assets,late.extras(w,p.quest,c.action));
  if((p?.quest===138||p?.quest===139)&&this.guildUnsettled())return false;
  if(p?.quest===139&&c.action==='submit')assets.roster=hunt.roster(w);
  return !!(candidate(c)&&c.epoch===this.v.live.epoch&&this.bound()&&w.map===p.map&&choice(d)&&int(d.npc,63)&&d.resource===c.expected_resource&&d.revision===c.revision&&c.npc_key===`5:${d.npc}`&&
   (late?.profile(p.quest)?late.menu(d,p):p.quest===139?hunt.menu(d,c.action):d.options.some(o=>o.id===p[c.action]))&&n?.key===c.npc_key&&n.kind===5&&n.id===d.npc&&n.resource===c.expected_resource&&w.quests_snapshot_complete===true&&
   equal(c.expected,assets));
 }
 sameDialog(d){return choice(d)&&choice(this.dialog)&&['npc','resource','revision'].every(k=>d[k]===this.dialog[k])&&equal(d.options,this.dialog.options)&&(!late?.recognizes(d)||equal(d,this.dialog))}
 canPreview(d){return !this.busy&&!this.gate()&&this.sameDialog(d)&&this.matches(this.dialog)}
 preview(d){
  if(!this.canPreview(d))return false;
  this.draft={...this.context(),candidate:copy(this.candidate),npc:this.world.entities[this.candidate.npc_key],cell:copy(this.world.entities[this.candidate.npc_key].cell||null)};this.note='请核对任务内容后确认。';this.paint();return true;
 }
 draftValid(){return !!this.draft&&this.current(this.draft)&&this.matches(this.dialog)&&equal(this.draft.candidate,this.candidate)&&this.draft.npc===this.world.entities[this.candidate.npc_key]&&equal(this.draft.cell,this.draft.npc.cell||null)}
 cancel(){this.draft=null;this.note=this.busy?'已收起预览；已提交的任务操作仍等待服务器结果。':'已取消预览，未提交任务操作。';this.paint()}
 sameIntent(a,b){const quest=x=>x.quest??candidateProfile(x)?.quest;return quest(a)===quest(b)&&['epoch','request_id','action','npc_key','revision'].every(k=>a[k]===b[k])&&equal(a.expected,b.expected)}
 applyOperation(op){
  if(!operation(op)||op.epoch!==this.v.live.epoch||op.prior_session===true||this.retired.has(op.epoch+':'+op.request_id)||this.request&&!this.sameIntent(this.request,op))return false;
  const old=this.operation;
  if(old?.request_id===op.request_id){if(!this.sameIntent(old,op)||old.status!=='pending')return false}
  else if(unsettled(old))return false;
  if(old&&old.request_id!==op.request_id)this.retired.add(old.epoch+':'+old.request_id);
  this.operation=copy(op);this.draft=null;this.unknown=false;this.note='';
  if(op.status!=='pending'){this.request=null;this.flight=null}
  return true;
 }
 apply(state){
  if(!exact(state,['candidate','operation'])||state.candidate!==null&&!candidate(state.candidate)||state.operation!==null&&!operation(state.operation)){
   this.invalid=true;this.candidate=null;this.draft=null;this.note='任务状态无法确认，请同步当前连接。';return;
  }
  this.invalid=false;this.candidate=copy(state.candidate);
  const op=state.operation;
  if(op?.prior_session===true){
   if(op.epoch<=this.v.live.epoch&&op.status!=='pending'){
    this.previousOperation=copy(op);
    // Re-entry can keep its epoch. Explicitly sealed matching history releases
    // the old request, but never supplies current confirmation evidence.
    if(this.request&&this.sameIntent(this.request,op)||this.operation&&this.sameIntent(this.operation,op)){
     this.retired.add(op.epoch+':'+op.request_id);this.request=null;this.operation=null;this.flight=null;this.unknown=false;
    }
   }
  }else if(op)this.applyOperation(op);
 }
 sync(s,generation=this.v.live.generation){
  if(!object(s)||s.epoch!==this.v.live.epoch||!positive(s.epoch)||generation!==this.v.live.generation)return;
  if(this.boundStream===generation&&int(s.last_event_id,Number.MAX_SAFE_INTEGER)&&s.last_event_id<this.eventId)return;
  const hasContext=typeof s.world?.map==='string'&&!!s.world.map&&int(s.world.player?.entity_id);
  const same=this.boundEpoch===s.epoch&&(!hasContext||this.boundMap===s.world.map&&this.boundActor===s.world.player.entity_id);
  this.serial++;this.boundEpoch=s.epoch;this.boundStream=generation;this.world=s.world;
  if(hasContext){this.boundMap=s.world.map;this.boundActor=s.world.player.entity_id}
  this.dialog=copy(s.npc_session?.dialog||null);this.draft=null;this.flight=null;this.note='';
  this.eventId=int(s.last_event_id,Number.MAX_SAFE_INTEGER)?s.last_event_id:(this.v.live.lastId||0);
  if(!same){for(const op of [this.request,this.operation])if(op)this.retired.add(op.epoch+':'+op.request_id);this.request=null;this.operation=null;this.previousOperation=null;this.unknown=false;this.refreshed.clear()}
  if(Object.hasOwn(s,'quest_action'))this.apply(s.quest_action);
  else {this.candidate=null;this.invalid=false;this.note='当前没有可用的任务操作菜单。'}
  this.handoffState=s;this.handoff?.sync(s,generation);
  this.guidanceState=s.npc300_guidance??null;this.guidance?.sync();
  this.paint();if(unsettled(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);
 }
 async refreshOnce(token){
  const waiting=()=>token.epoch===this.v.live.epoch&&(this.request?.request_id===token.request_id||this.operation?.request_id===token.request_id&&unsettled(this.operation));
  const key=token.epoch+':'+token.request_id;if(this.refreshed.has(key)||!waiting())return;this.refreshed.add(key);
  let context=this.context();try{const read=this.v.live.refresh();context=this.context();await read}catch{
   if(this.current(context)&&waiting()){this.unknown=true;this.note='同步未完成，请使用“同步当前连接”核对任务结果。';this.paint()}
  }
 }
 async confirm(){
  this.paint();if(this.gate()||!this.draftValid())return;
  const d=this.draft,c=copy(d.candidate),id=crypto.randomUUID(),body={...c,request_id:id},token={...d,request_id:id};
  if(this.operation)this.retired.add(this.operation.epoch+':'+this.operation.request_id);
  this.request=copy(body);this.operation=null;this.flight=token;this.draft=null;this.note='正在提交任务操作，等待服务器确认。';this.paint();let refresh=false;
  try{
   const result=await this.v.live.post('/api/quests/action',body);
   if(this.current(token)&&this.request?.request_id===id&&(!this.operation||result?.status==='unconfirmed'&&this.operation.status==='pending'))refresh=true;
  }catch(error){
   if(this.current(token)&&this.request?.request_id===id&&!this.operation){
    if(error?.serverRejected){this.retired.add(c.epoch+':'+id);this.request=null;this.candidate=null;this.note='此次任务操作未提交，请重新打开当前NPC的菜单。'}
    else {this.unknown=true;this.note='任务结果未明，正在同步；不会自动重发。';refresh=true}
   }
  }finally{if(this.flight===token){this.flight=null;this.paint()}}
  if(refresh)await this.refreshOnce(token);
 }
 event(e,generation=this.v.live.generation){
  this.handoff?.event(e,generation);
  if(!object(e)||generation!==this.v.live.generation||e.stream!==undefined&&e.stream!==generation||e.epoch!==undefined&&e.epoch!==this.v.live.epoch)return;
  if(e.id!==undefined&&(!int(e.id,Number.MAX_SAFE_INTEGER)||e.id<=this.eventId))return;
  if(e.type==='phase'&&object(e.state)){this.sync(e.state,generation);return}
  if(e.type==='phase'&&e.phase!=='online'){if(e.id!==undefined)this.eventId=e.id;this.clear();return}
  if(!this.bound()||!this.v.live.ready)return;
  if(e.type==='npc300_guidance'&&e.epoch===this.v.live.epoch&&int(e.id,Number.MAX_SAFE_INTEGER))this.guidanceState=e.state;
  if(e.type==='quest_action'){
   if(e.epoch!==this.v.live.epoch||!int(e.id,Number.MAX_SAFE_INTEGER))return;
   this.eventId=e.id;this.apply(e.state);this.paint();
   if(unsettled(this.operation)&&this.operation.status!=='pending')void this.refreshOnce(this.operation);return;
  }
  if(e.id!==undefined)this.eventId=e.id;
  if(e.type==='npc_session')this.dialog=copy(e.state?.dialog||null);
  this.paint();
 }
 operationText(){
  const describe=op=>{
   if(late?.profile(op.quest))return late.describe(op,labels[op.status]);
   const action=op.action==='accept'?'领取':'提交',p=questProfile(op.quest);
   const result=op.status==='confirmed'?`服务器已确认${action}任务${op.quest}「${p.title}」。`:labels[op.status];
   const partial=op.status!=='confirmed'&&op.observed?.quest?.quest===op.quest?`已收到任务日志状态${op.observed.quest.state===1?'：进行中':op.observed.quest.state===2?'：已完成':'更新'}；本次操作仍以完整服务器结果为准。`:'';
   if(op.quest===138&&op.status==='confirmed')return op.action==='accept'?
    '任务日志已确认接取「勇士工会任务第1阶段」。重新与贝乐对话，达到 10 级即可提交。':
    `任务 138 交付已确认，获得勇士工会认证书 × 1，经验 ${op.expected.hero.experience} → ${op.observed.experience}（+600）。`;
   if(op.quest===139&&op.action==='submit'){
    const o=op.observed;
    if(op.status==='confirmed')return `任务 139 交付已确认。扣除莱皮恩的皮 × 10，18 级拳击兔核心进入宠物口袋 ${o.pet.slot}。经验 ${op.expected.hero.experience} → ${o.experience}（+8000）。`;
    return [result,partial,o?.consumed.length?'已收到扣料记录。':'',o?.pet?'已收到拳击兔记录。':'',o?.experience?'已收到经验更新。':''].filter(Boolean).join(' ');
   }
   const reply=op.observed?.dialog?.text;
   return [result,partial,typeof reply==='string'&&reply?p.name+'的回复：'+reply:''].filter(Boolean).join(' ');
  };
  // A previous stone read does not direct the player back to Belle after
  // she has answered. Keep the receipt, including the lack of a direct reply.
  const previous=this.previousOperation;
  const history=previous?'上次任务操作记录：'+(
   previous.quest===141&&previous.action==='inspect'&&previous.status==='sent'?
    '石碑阅读已发送，石碑没有直接回复。':describe(previous)):'';
  const current=this.operation?describe(this.operation):this.request?'任务操作已提交，等待服务器结果；收起窗口不会撤销操作。':'';
  return [current,history].filter(Boolean).join(' ');
 }
 beadText(all=false){
  const w=this.world;
  if(!this.bound()||!inventory(w?.inventory))return '背包物品数量等待同步。';
  return [[354,'声音的起源'],[355,'声音的传播'],[356,'声音的消失']].map(([id,name])=>{
   const count=beadCount(w.inventory,id,all);
   return `${name} × ${count}`;
  }).join('；')+(all?'。以上为当前背包匹配物品数量，按首个物品槽消耗，待服务器核验。':'。以上为当前背包普通物品数量，待服务器核验。');
 }
 // Only active log entries. Counts are read from the bag, never inferred
 // from kills, ground records or submitted actions.
 objectives(){
  const w=this.world;
  if(!this.v.live.ready||!this.bound()||this.invalid||w.quests_snapshot_complete!==true||
     !quests(w.quests)||!occupied(w.inventory))return [];
  const q=w.quests,rows=[];
  const first=q[1]===1&&!Object.hasOwn(q,2);
  if(first||q[1]===2&&q[2]===1){
   const id=first?1:2,n=first?[354,355,356].filter(item=>beadCount(w.inventory,item)>0).length:
    materialCount(w.inventory,{item:357});
   const ready=n>=(first?3:1),p=questProfile(id);
   const uncertain=this.trackWaiting(id);
   rows.push({title:p.title,progress:first?'普通珠子 '+n+'/3 种':'恢复之叶 '+n+'/1',
    goal:uncertain?'核对任务结果':ready?p.name:first?'马吉利塔北部':'米格瑞塔南部草原',
    destination:uncertain?null:ready?(first?'debi-057':'tree'):(first?'003':'023')});
  }
  for(const [id,area,npc] of [[104,'flying-pig','eckert'],[105,'green-veg','ling'],[106,'flying-dragon','lovid']]){
   const p=questProfile(id);
   if(!p||q[id]!==1)continue;
   const n=materialCount(w.inventory,p),reason=this.goddessBlock(id);
   rows.push({title:p.title,progress:p.material+' '+n+'/1',goal:reason?'核对交付条件':n?p.name:p.target,destination:reason?null:n?npc:area});
  }
  if(q[138]===1&&int(w.player.level)){
   const reason=this.firstStageBlock();
   rows.push({title:profiles[250].title,progress:'等级 '+w.player.level+'/10',
    goal:reason?'核对交付条件':'贝乐',destination:reason?null:'guild'});
  }
  if(q[138]===2&&q[139]===1&&hunt){
   const {count,goal,destination}=hunt.tracking(w,this.guildUnsettled());
   rows.push({title:hunt.profile.title,progress:'莱皮恩的皮 '+count+'/10',goal,destination});
  }
  const current=late?.objective(w,this.guildUnsettled(),this.operation||this.previousOperation);
  if(current)rows.push(current);
  if(late)rows.push(...late.trackObjectives(w,q=>this.trackWaiting(q)));
  const fruit=late?.fruitObjective(w,this.trackWaiting(145));
  if(fruit)rows.push(fruit);
  return rows;
 }
 questText(){
  const w=this.world;
  if(!this.bound()||w.quests_snapshot_complete!==true||!quests(w.quests))return '任务等待完整任务列表同步。';
  const q=Object.hasOwn(w.quests,'2')||w.quests['1']===2?2:1,p=questProfile(q),title=`任务${q}「${p.title}」`,state=w.quests[String(q)];
  const first=q===2&&w.quests['1']===2?'任务1「传说的序章」已完成（以当前任务日志为准）。 ':'';
  if(state===undefined)return first+title+'未领取（以当前任务日志为准）。'+(q===2?'带三颗珠子前往米格瑞塔东海岸，与神树对话。':'');
  if(state===1){
   if(this.trackWaiting(q))return first+title+'请先核对任务结果，勿重复提交。';
   if(q===1)return first+title+'进行中。'+this.beadText();
   const n=inventory(w.inventory)?materialCount(w.inventory,{item:357}):null;
   return first+title+'进行中。'+this.leafText()+(n===null?'':n?' 返回神树核对。':' 前往米格瑞塔南部草原，从大头鹰处寻找恢复之叶，再返回神树。');
  }
  if(state===2&&q===2&&Object.keys(w.quests).some(id=>Number(id)>=3&&Number(id)<=12))
   return first+title+'已完成。日志已有神树后续任务，请在上方选择对应任务核对。';
  if(state===2&&q===2&&this.handoff?.repeated?.())return first+title+'已完成。已有后续询问记录，请查看下方记录，勿重复提交。';
  if(state===2)return first+title+'已完成（以当前任务日志为准）。'+(q===2?'后续神树询问可能写入任务进度，请使用下方独立预览并确认；隐藏进度与保存结果仍须核验。':'');
  return first+title+'状态尚无法识别，请与任务NPC对话核对。';
 }
 leafText(){
  if(!this.bound()||!inventory(this.world?.inventory))return '背包物品数量等待同步。';
  const count=Object.values(this.world.inventory.pocket).filter(r=>r.item===357).reduce((n,r)=>n+r.count,0);
  return `恢复之叶 × ${count}，待服务器核验。`;
 }

 goddessBlock(id){
  const {quests:q,player}=this.world;
  if(this.trackWaiting(id))return '请先核对任务结果，勿重复提交。';
  if(goddessStages.some(n=>n<id&&q[n]!==2||n>id&&Object.hasOwn(q,n))||Object.hasOwn(q,107))
   return '女神的祝福任务顺序待核对。';
  if(!int(player?.level)||player.level<6)return '达到 6 级后再核对交付。';
  return '';
 }
 goddessText(){
  const w=this.world;
  if(!this.bound()||w.quests_snapshot_complete!==true||!quests(w.quests))return '';
  const q=w.quests,active=goddessStages.find(id=>q[id]!==2);
  if(Object.hasOwn(q,'107'))return '女神的祝福第4阶段未开放，请保留三件圣物。';
  if(active===undefined)return '女神的祝福前三个阶段已完成。请保留三件圣物，后续交付会扣除全部圣物，属性点奖励未启用。';
  if(goddessStages.some(id=>id>active&&Object.hasOwn(q,id)))return '女神的祝福任务顺序待核对。';
  if(active===104&&q[active]===undefined&&!['017','014','002'].includes(w.map))return '';
  const p=questProfile(active),stage=q[active];
  if(stage===undefined){
   const done=active===106?'女神的祝福前两个阶段已完成。':active===105?'女神的祝福第1阶段已完成。':'';
   return done+`${p.title}需 6 级，可向${p.where}询问。`;
  }
  if(stage!==1)return '女神的祝福任务状态待核对。';
  const reason=this.goddessBlock(active);
  if(reason)return p.title+'进行中。'+reason;
  if(!inventory(w.inventory))return p.title+'进行中，等待背包同步。';
  const n=materialCount(w.inventory,p);
  return `${p.title}进行中。${p.material} × ${n}。`+
   (n?`返回${p.where}提交，物品保留。`:`在地图 ${p.map} 击败${p.target}，拾取一件后返回${p.name}处。`+
    (active===106?'可在东南侧（179，203）附近寻找 20 级飞天龙。':''));
 }

 trackWaiting(quest){
  if(this.request&&candidateProfile(this.request)?.quest===quest)return true;
  return [this.operation,this.previousOperation].some(o=>o?.quest===quest&&
   (unsettled(o)||o.action==='submit'&&o.status==='confirmed'&&this.world?.quests?.[quest]!==2));
 }
 guildUnsettled(){
  return [138,139,140,141,142].some(q=>this.trackWaiting(q));
 }
 firstStageBlock(){
  const w=this.world,h=w.player;
  if(this.guildUnsettled())return '请先核对工会任务结果。';
  if([139,140,141,142].some(id=>Object.hasOwn(w.quests,id)))return '请核对勇士工会前后阶段记录。';
  if(!this.v.live.ready||!int(h.level)||!counter(h.experience)||!counter(h.next_experience)||!occupied(w.inventory))return '等待角色与背包同步。';
  if(h.level<10)return '达到 10 级后返回。';
  if(Object.values(w.inventory.pocket).some(r=>r.item===4417))return '背包已有认证书，请先核对任务与奖励。';
  if(Object.keys(w.inventory.pocket).length>=80)return '请先留出一格背包空间。';
  if(BigInt(h.experience)+600n>=BigInt(h.next_experience))return '本次奖励可能触发升级，请先练级后再提交。';
  return '';
 }
 guildText(){
  const w=this.world;
  if(!this.bound()||w.quests_snapshot_complete!==true||!quests(w.quests))return '';
  const stage=w.quests['138'],title='勇士工会任务第1阶段',where='马吉利塔（057）贝乐（70，151）';
  if(stage===undefined)return w.map==='057'?`${title}可向${where}询问。接取后达到 10 级即可返回提交。`:'';
  if(stage===2){
   const count=inventory(w.inventory)?Object.values(w.inventory.pocket).filter(r=>r.item===4417).reduce((n,r)=>n+r.count,0):null;
   const uncertain=this.guildUnsettled();
   if(w.quests[139]===2&&late)return late.progress(w,this.v.live.ready===true&&inventory(w.inventory),uncertain,this.operation||this.previousOperation);
   const next=uncertain&&w.quests['139']===undefined?'请先核对工会任务结果。':
    hunt?.progress(w,this.v.live.ready===true&&occupied(w.inventory),uncertain)||'';
   return `${title}已完成。当前背包认证书 ${count===null?'待同步':'× '+count}。${next}`;
  }
  if(stage!==1)return '勇士工会任务状态待核对。';
  const h=w.player;
  const advice=this.firstStageBlock()||`返回${where}。重新对话，选择「是的」预览交付。`;
  return `${title}进行中，当前 ${int(h.level)?h.level:'?'} 级，目标 10 级。${advice}`;
 }

 paint(){
  if(this.draft&&!this.draftValid()){this.draft=null;this.note='菜单、角色状态或连接已变化，请重新选择任务操作。'}
  const c=this.draft?.candidate,gate=this.gate();this.$('preview').hidden=!c;
  const p=candidateProfile(c);
  if(late?.profile(p?.quest)){
   this.$('details').textContent=late.preview(c);
  }else if(p?.quest===139){
   this.$('details').textContent=c.action==='submit'?hunt.deliveryPreview(c.expected):hunt.preview;
  }else if(goddess(p?.quest)){
   const count=materialCount(c.expected.inventory,p),accept=c.action==='accept';
   const next=accept?`在地图 ${p.map} 击败${p.target}，找到一件后返回${p.name}处。`:
    count?'提交后保留物品。':'背包尚无所需物品，可提交查看服务器回复。';
   this.$('details').textContent=`${accept?'接取':'提交'}「${p.title}」。背包中${p.material} × ${count}。${next} 本阶段的 1000 GP 奖励未启用。`;
  }else if(p?.quest===138){
   const h=c.expected.hero;
   this.$('details').textContent=c.action==='accept'?
    `接取「${p.title}」。当前 ${h.level} 级，达到 10 级后再次与贝乐对话。接取只更新任务日志。`:
    `提交「${p.title}」。当前 ${h.level} 级，预计获得勇士工会认证书 × 1 和 600 经验。当前经验 ${h.experience}。确认后只提交一次，以服务器实际发放为准。`;
  }else
  this.$('details').textContent=c?`${c.action==='accept'?'领取':'提交'}任务${p.quest}「${p.title}」。${p.quest===1||c.action==='accept'?this.beadText(p.quest===2):this.leafText()} ${p.quest===2?(c.action==='accept'?'领取会消耗三颗珠子各一颗。寻找恢复之叶后返回神树。':'提交成功会消耗一片恢复之叶；缺少时由服务器决定拒绝。'):(c.action==='accept'?'前往马吉利塔北部，从天使蜜蜂、刺球和尖甲虫处寻找三颗珠子，再返回德比处提交。':'提交后由服务器检查任务条件；缺少物品时仍可提交查看德比的回复。')} 确认后提交一次，实际任务状态与资产以服务器为准。`:'';
  this.$('confirm').disabled=!c||!!gate;this.$('cancel').disabled=!c;
  const fruit=this.bound()&&this.world.quests_snapshot_complete===true&&quests(this.world.quests)&&inventory(this.world.inventory)?[late?.fruitText(this.world,this.trackWaiting(145)),late?.trackText(this.world,q=>this.trackWaiting(q))].filter(Boolean).join(' '):'';
  const status=[this.operationText(),fruit,this.goddessText(),this.guildText(),this.questText(),this.note,gate].filter(Boolean).join(' ');
  if(this.$('status').textContent!==status)this.$('status').textContent=status;
  root.paintQuestRoutes?.(this.objectives(),this.busy);
  const synced=this.v.live.ready&&this.bound()&&!this.invalid&&
   this.world.quests_snapshot_complete===true&&quests(this.world.quests);
  root.paintQuestJournal?.(synced?this.world:null,this.busy,this.operation);
  this.handoff?.paint();this.guidance?.paint();
 }

}
root.QuestActionUI=QuestActionUI;
if(typeof module==='object'&&module.exports)module.exports=QuestActionUI;
})(typeof window==='object'?window:globalThis);
