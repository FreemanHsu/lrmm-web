'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Node{
 constructor(){this.children=[];this.dataset={};this.value=''}
 setAttribute(k,v){this[k]=v}
 addEventListener(k,fn){this['on'+k]=fn}
 append(node){this.children.push(node)}
 replaceChildren(){this.children=[]}
 querySelectorAll(selector){
  assert.equal(selector,'[data-trade-action]');
  return this.children.filter(n=>n.dataset.tradeAction);
 }
 contains(node){return node===this||this.children.some(n=>n.contains(node))}
 hasAttribute(){return true}
 get valueAsNumber(){return Number(this.value)}
 find(action){return Object.values(this.dataset).includes(action)?this:this.children.map(n=>n.find(action)).find(Boolean)}
}
function fixture(){
 const nodes={},el=id=>nodes[id]??=new Node();
 const document={getElementById:el,querySelectorAll:()=>[],createElement:()=>new Node()};
 const target={key:'3:9',id:9,name:'Other',entry_generation:4,kind:3};
 const window={crypto:require('node:crypto').webcrypto,chatUI:{chat:{contacts:{peers:[{...target,generation:4}]}}},
  Date,performance,setTimeout,clearTimeout};
 vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/guild-view.js','utf8'),{window});
 vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/chat-ui.js','utf8'),{window});
 vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/social-ui.js','utf8'),{window});
 const c={epoch:3,phase:'online',generation:11,world:{entities:{'3:9':target},player:{gold:20,name:'Self',entity_id:2},inventory:{pocket:{}}},ready:true};
 const base={epoch:3,entry_generation:8,revision:1};
 const trade={...base,allowed:['invite'],mine:{gold:0,items:[]},theirs:{gold:0,items:[]},status:'idle'};
 const party={...base,active:true,members:[],capabilities:{invite:true}};
 const calls=[],post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}));
 const ui=new window.SocialUI({document,getContext:()=>c,post});
 ui.sync({...c,...base,party,player_trade:trade},c.generation);
 const event=(revision,patch={})=>ui.event({type:'player_trade',epoch:3,player_trade:{...trade,peer:target,locked:true,status:'both_ready',allowed:['confirm','cancel'],revision,...patch}});
 const find=action=>el('social-trade').find(action);
 return {ui,c,el,target,calls,event,find,party,chatUI:window.chatUI,window};
}
function grouped(){
 const f=fixture(),{ui,c,party,el}=f;
 const player=c.world.player;
 c.world.map='023';
 Object.assign(player,{name:'Self',entity_id:2,level:31,hp:280,max_hp:345});
 const mine=Object.freeze({name:'Self',entity_id:2,map:'023',leader:true,level:30,hp:150,max_hp:300});
 const peer=Object.freeze({name:'Other',entity_id:9,map:'023',leader:false,level:36,hp:500,max_hp:539});
 const roster=(revision,members=[mine,peer])=>{
  const value=Object.freeze({...party,revision,members:Object.freeze(members),capabilities:{transfer:true,leave:true}});
  ui.event({type:'party_state',epoch:3,party:value});return value;
 };
 const initial=roster(2),panel=el('social-party');
 const text=(index=0)=>panel.children[index].children.slice(0,2).map(n=>n.textContent);
 const delta=(type,props={})=>ui.event({type,epoch:3,actor_kind:3,...props});
 return {...f,player,mine,peer,roster,initial,panel,text,delta};
}
(async()=>{
 {
  const {ui,calls,target,event,find,el,party,window}=fixture();
  let reason='';
  ui.movementReason=()=>reason;
  window.performance={now:()=>100};ui.bridgeNow=()=>100;
  window.setTimeout=()=>1;window.clearTimeout=()=>{};
  const panel=el('social-party');
  ui.event({type:'party_state',epoch:3,party:{...party,revision:2,capabilities:{accept:true,decline:true},
   invitation:{id:2,name:target.name,entity_id:target.id,peer_entry_generation:4,local_answer_until_ms:30100}}});
  const stale=panel.find('decline');
  assert(!stale.disabled);
  // The local gate can change between painting and the click, before any HTTP request.
  reason='移动发送中';stale.onclick();
  assert(panel.find('accept').disabled&&panel.find('decline').disabled);
  assert.equal(ui.flight,null);assert.equal(ui.uncertain,null);assert.equal(calls.length,0);
  reason='移动待核对';ui.syncMovement();
  assert(!ui.canInvite('trade',target));
  assert(panel.children.some(n=>n.textContent===reason));
  reason='';ui.syncMovement();stale.onclick();
  assert(!panel.find('decline').disabled);assert.equal(calls.length,0);
  event(2);
  const cancel=find('cancel');
  reason='移动发送中';ui.syncMovement();assert(cancel.disabled);
  reason='';ui.syncMovement();assert(!cancel.disabled);
  cancel.onclick();assert.equal(calls.length,1);
  calls[0].reject(Error('no reply'));await new Promise(resolve=>setImmediate(resolve));
  assert.equal(ui.uncertain.kind,'trade');
  reason='移动待核对';ui.syncMovement();
  reason='';ui.syncMovement();
  assert(find('cancel').disabled);assert.equal(ui.uncertain.kind,'trade');
  assert.equal(calls.length,1);ui.clear();
 }
 {
  const {ui,el,event,calls,target}=fixture();
  const panel=el('social-trade'),text=()=>panel.children.map(n=>n.textContent).join('|');
  let revision=20;
  const publish=(late_evidence,patch)=>event(++revision,{status:'unconfirmed',allowed:[],
   request_id:'sealed',late_evidence,...patch});
  for(const [key,phrase] of Object.entries({partial:'部分资产',assets_only:'尚缺成交通知',
   settled_notice:'后来收到成交通知',rejected_notice:'拒绝结算通知',cancelled_notice:'撤销通知',conflict:'不符'})){
   publish(key);
   assert(text().includes(phrase));assert.match(text(),/仍锁定.*重登.*勿重发/);
   assert.doesNotMatch(text(),/已成交|交易已取消|sealed/);
   assert(!ui.allowed('trade','confirm'));assert(!panel.find('commit'));
  }
  for(const value of ['__proto__','toString',null,['settled_notice'],'unseen']){
   publish(value);assert.doesNotMatch(text(),/仍锁定/);
  }
  for(const patch of [{locked:false},{request_id:null},{peer:null},{status:'confirming'},
   {allowed:['cancel']},{peer:{...target,entry_generation:5}}]){
   publish('settled_notice',patch);assert.doesNotMatch(text(),/后来收到/);
  }
  assert.equal(calls.length,0);
 }
 {
  const {el,event,calls,target}=fixture();
  const text=()=>el('social-trade').children.map(n=>n.textContent).join('|');
  const base={status:'unconfirmed',peer:null,allowed:[],locked:true,request_id:'sealed',matches_preimage:false};
  const delta={gold_delta:9,pocket_changes:1,equipment_changes:0};
  let revision=20;
  const publish=(changes,patch)=>event(revision++,{...base,asset_changes:changes,...patch});
  publish(delta);
  assert.match(text(),/金币 \+9，背包变化 1 格，装备变化 0 格/);
  assert.match(text(),/仍未确认/);
  assert.doesNotMatch(text(),/sealed|Other|已成交/);
  publish({gold_delta:-4,pocket_changes:0,equipment_changes:2});
  assert.match(text(),/金币 -4，背包变化 0 格，装备变化 2 格/);
  for(const patch of [{gold_delta:'9'},{gold_delta:0.5},{gold_delta:-4200000001},
    {pocket_changes:81},{pocket_changes:-1},{equipment_changes:16},{equipment_changes:null}]){
   publish({...delta,...patch});
   assert.doesNotMatch(text(),/背包变化/);assert.match(text(),/勿重发/);
  }
  for(const patch of [{matches_preimage:true},{locked:false},{request_id:null},{peer:target},{status:'idle'}]){
   publish(delta,patch);
   assert.doesNotMatch(text(),/背包变化/);
  }
  publish(undefined);assert.match(text(),/本端资产已变化/);
  assert.equal(calls.length,0);
 }
 {
  const {ui,el,party,calls,window}=fixture(),panel=el('social-party');
  const text=()=>panel.children.map(n=>n.textContent).join('');
  const timers=new Map();
  let next=0,now=1000,offset=500;
  window.setTimeout=(cb,ms)=>{assert(ms>=1&&ms<=1000);timers.set(++next,cb);return next};
  window.clearTimeout=id=>timers.delete(id);
  window.performance={now:()=>now};ui.bridgeNow=()=>now+offset;
  const publish=(id,until,revision=id)=>ui.event({type:'party_state',epoch:3,party:{...party,revision,
   invitation:{id,name:'Other',entity_id:9,peer_entry_generation:4,local_answer_until_ms:until},capabilities:{accept:true,decline:true}}});
  const tick=()=>{const cb=timers.get(next);timers.delete(next);cb()};
  publish(2,31500);assert.match(text(),/本地答复还剩 30 秒/);
  const original=panel.find('accept');
  ui.event({type:'party_state',epoch:3,party:ui.party}); // same projection delivered twice
  now+=12340;tick();assert.match(text(),/还剩 18 秒/);
  assert.equal(panel.find('accept'),original);
  const old=timers.get(next);
  offset-=1000;publish(2,65500);assert.match(text(),/还剩 18 秒/);
  old();assert.equal(timers.size,1);
  const decline=panel.find('decline');
  now=31000;decline.onclick();assert.equal(calls.length,0);
  tick();assert.match(text(),/答复窗口已关闭/);assert(!panel.find('decline'));
  assert(el('social-notice').hidden);assert.equal(timers.size,0);
  publish(2,90000);assert(!panel.find('accept'));
  publish(3,32000);assert.match(text(),/还剩 2 秒/);
  const other=timers.get(next);
  publish(4,null);assert(!panel.find('accept'));assert.equal(timers.size,0);
  publish(5,34000);assert.equal(timers.size,1);
  other();assert.equal(timers.size,1);
  ui.clear();assert.equal(timers.size,0);
  original.onclick();assert.equal(calls.length,0);
 }
 for(const action of ['accept','decline']){
  const {ui,c,target,el,party,calls,window}=fixture(),panel=el('social-party');
  window.performance={now:()=>300};ui.bridgeNow=()=>300;
  window.setTimeout=()=>1;window.clearTimeout=()=>{};
  const ticket={id:2,name:'Other',entity_id:9,peer_entry_generation:4,local_answer_until_ms:10300};
  const publish=(patch={},revision=2)=>ui.event({type:'party_state',epoch:3,party:{...party,revision,
   invitation:{...ticket,...patch},capabilities:{accept:true,decline:true}}});
  publish();
  const old=panel.find(action);assert(old&&!old.disabled);
  c.world.entities[target.key]={...target,entry_generation:5};
  old.onclick();assert.equal(calls.length,0);
  ui.event({type:'entity',entity:c.world.entities[target.key],epoch:3});
  assert(el('social-notice').hidden);assert(!panel.find('accept'));assert(!panel.find('decline'));
  publish();assert(!panel.find(action));
  c.world.entities[target.key]=target;
  publish();assert(!panel.find(action));
  let id=2;
  for(const bad of [{entity_id:8},{entity_id:'9'},{name:'New'},{peer_entry_generation:undefined},
   {peer_entry_generation:true},{local_answer_until_ms:undefined},{id:null}]){
   publish({id:++id,...bad},id);assert(!panel.find(action));assert(el('social-notice').hidden);
  }
  publish({id:++id},id);assert(panel.find(action));
  old.onclick();assert.equal(calls.length,0);
  delete c.world.entities[target.key];
  ui.event({type:'entity_removed',key:target.key,epoch:3});
  assert(!panel.find(action));assert(el('social-notice').hidden);
  ui.clear();
 }
 {
  const {ui,el,event,chatUI,calls}=fixture();
  const node=el('social-notice');
  let pending=false;
  chatUI.contacts={hasInvitation:()=>!pending};
  event(2);ui.show('trade');
  assert.equal(node.textContent,'收到好友申请');
  pending=true;node.onclick();assert.equal(ui.tab,'trade');
  pending=false;node.onclick();assert.equal(ui.tab,'chat');
  assert.equal(node.textContent,'查看交易');
  node.onclick();assert.equal(ui.tab,'trade');
  pending=true;ui.alert();assert.equal(node.hidden,true);
  assert.equal(calls.length,0);
 }
 for(const problem of ['otherGuild','withoutScope','viewAhead','olderView','revoked','promoted','unknown','role','owner','moved','changedId','metadataLost']){
  const {ui,c,el,calls}=fixture(),panel=el('social-guild');
  const player=c.world.player;
  Object.assign(player,{name:'West',guild:{id:1,name:'Pines',rank:10}});
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines'};
  const event=(r,meta={},patch={})=>ui.event({type:'guild_state',...scope,
   ...(meta===null?{}:{guild_members:{...scope,revision:r,status:'available',...meta}}),
   guild_view:patch===null?null:{...scope,revision:r,mode:'member',sequence:1,channel:true,
    members:[{name:'East',leader:true,online:true},{name:'West',leader:false,online:true}],
    messages:[{sender:'East',text:'频道内容'}],...patch}});
  event(1);
  const field=panel.children.find(n=>n.id==='guild-text'),send=panel.children.find(n=>n.id==='guild-send');
  field.value='未发草稿';field.oninput();assert(!send.disabled);
  if(problem==='otherGuild')event(2,{},{name:'Other'});
  if(problem==='withoutScope')event(2,null);
  if(problem==='viewAhead')event(2,{},{revision:3});
  if(problem==='olderView')event(2,{},{revision:1});
  if(problem==='revoked'){event(2,{status:'changed'},null);event(2)}
  if(problem==='promoted')event(2,{},{members:[{name:'East',leader:false,online:true},{name:'West',leader:true,online:true}]});
  if(problem==='unknown')event(2,{status:'unknown'});
  if(problem==='role'){player.guild.rank=4;event(2)}
  if(problem==='owner')event(2,{owner:'Other'});
  if(problem==='changedId'){player.guild.id=2;event(2)}
  if(problem==='metadataLost'){
   ui.clear();ui.sync({...c,entry_generation:8,guild_members:null,guild_view:null},c.generation);
   ui.show('guild');event(2,null);
  }
  if(problem==='moved'){
   player.guild.id=2;field.oninput();assert(send.disabled);ui.paintGuild();
  }
  assert.equal(ui.guild.view,null,problem);
  if(problem==='moved'||problem==='changedId')assert(!panel.find('read'),problem);
  assert(!panel.contains(field)&&!panel.children.some(n=>n.id==='guild-text'||n.id==='guild-messages'),problem);
  await send.onclick();assert.equal(calls.length,0);
 }
 for(const leader of [false,true])for(const loss of ['removed','key','name','generation','kind'])for(const late of [false,true]){
  const {ui,c,el,calls,target}=fixture();
  Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:leader?12:4}});
  c.world.map='057';ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const base={epoch:3,entry_generation:8,owner:'West',name:'Pines',revision:2};
  const view={...base,status:leader?'invite':'decline',leader:leader?'West':'Other',target:leader?'Other':'West',
   key:target.key,generation:4,map:'057'};
  const state={type:'guild_state',epoch:3,entry_generation:8,guild_invite:view};
  if(leader){
   state.guild_members={...base,status:'available',duties:[]};
   state.guild_view={...base,mode:'member',channel:true,sequence:0,messages:[],
    members:[{name:'West',leader:true,online:true},{name:'Third',leader:false,online:false}]};
  }
  ui.event(state);
  const panel=el('social-guild'),label=leader?'确认发出入会邀请':'确认拒绝入会邀请';
  if(leader)ui.guildInvite(target);else panel.find('核对拒绝入会邀请').onclick();
  assert.equal(calls.length,1);
  const preview=async()=>{calls[0].resolve({token:'e'.repeat(32)});await new Promise(setImmediate)};
  if(!late)await preview();
  const button=panel.find(label);if(!late)assert(button);
  ui.event({type:'entity_removed',epoch:3,key:'3:99'});
  assert.equal(panel.find(label),button);
  const key=target.key;
  if(loss==='removed')delete c.world.entities[key];
  else c.world.entities[key]={...target,...{key:{key:'3:99'},name:{name:'New'},generation:{entry_generation:5},kind:{kind:1}}[loss]};
  ui.event(loss==='removed'?{type:'entity_removed',epoch:3,key}:{type:'entity',epoch:3,entity:{key}});
  if(late){
   // Even if a delayed world snapshot shows the old appearance again, the
   // pending preview was withdrawn at disappearance. Do not reuse its token.
   c.world.entities[key]=target;
   await preview();
   assert(!panel.find(label));assert(!ui.admissionDraft);
   delete c.world.entities[key];
   ui.event({type:'entity_removed',epoch:3,key});
  }
  assert(!panel.find(label),[leader,loss,late].join('/'));
  assert(!ui.admissionDraft);assert(!el('social-notice').textContent);
  if(leader)assert(ui.guild.view);
  button?.onclick();assert.equal(calls.length,1);
 }
 for(const outcome of ['response','missing','interleaved']){
  const {ui,c,el,calls}=fixture();
  Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:4}});
  c.world.map='057';ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const view={epoch:3,entry_generation:8,owner:'West',name:'Pines',leader:'Other',target:'West',
   key:'3:9',generation:4,map:'057',revision:2,status:'decline'};
  const send=v=>ui.event({type:'guild_state',epoch:3,entry_generation:8,guild_invite:v});
  send(view);
  const panel=el('social-guild');
  panel.find('核对拒绝入会邀请').onclick();
  calls[0].resolve({token:'e'.repeat(32)});await new Promise(setImmediate);
  const confirm=panel.find('确认拒绝入会邀请');
  confirm.onclick();assert.equal(calls.length,2);
  if(outcome==='interleaved'){
   send(null);send({...view});
   calls[1].reject(Error('lost'));await new Promise(setImmediate);
   send({...view});
   assert(!panel.find('核对拒绝入会邀请'));assert(!el('social-notice').textContent);
   confirm.onclick();assert.equal(calls.length,2);
   send({...view,status:'declined'});assert.equal(ui.admission.status,'declined');
   continue;
  }
  delete c.world.entities[view.key];
  ui.event({type:'entity_removed',epoch:3,key:view.key});
  assert(ui.admissionFlight);assert(!panel.contains(confirm));
  if(outcome==='missing')calls[1].reject(Error('lost'));else calls[1].resolve({status:'sent_unconfirmed'});
  await new Promise(setImmediate);
  assert.equal(ui.admission.status,'invite_uncertain');
  send(view);assert.equal(ui.admission.status,'invite_uncertain');
  send(null);send(view);assert(!panel.find('核对拒绝入会邀请'));
  confirm.onclick();assert.equal(calls.length,2);
  send({...view,status:'declined'});assert.equal(ui.admission.status,'declined');
 }
 for(const loss of ['generation','owner','guild','map','rank','missing']){
  const {ui,c,el,calls}=fixture();
  const p=c.world.player;
  Object.assign(p,{name:'West',guild:{id:1,name:'Pines',rank:4}});
  c.world.map='057';ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines',leader:'Other',target:'West',
   key:'3:9',generation:4,map:'057',revision:2,status:'decline'};
  ui.event({type:'guild_state',epoch:3,entry_generation:8,guild_invite:scope});
  const panel=el('social-guild');
  panel.find('核对拒绝入会邀请').onclick();
  calls[0].resolve({token:'e'.repeat(32)});await new Promise(setImmediate);
  const confirm=panel.find('确认拒绝入会邀请');
  assert.ok(confirm);
  if(loss==='generation')c.world.entities['3:9'].entry_generation++;
  if(loss==='owner')p.name='Other';
  if(loss==='guild')p.guild.name='Other';
  if(loss==='map')c.world.map='003';
  if(loss==='rank')p.guild.rank=10;
  if(loss==='missing')delete c.world.entities['3:9'];
  confirm.onclick();assert.equal(calls.length,1,loss);
  assert.equal(el('social-notice').hidden,true);assert(!panel.contains(confirm));assert(!ui.admissionDraft);
 }
 for(const action of ['vault','members','duty','transfer','remove','approve']){
  for(const loss of ['rank','guild','owner','map']){
   if(action==='members'&&loss==='map')continue;
   const {ui,c,el,calls}=fixture(),panel=el('social-guild');
   c.world.map='057';
   const p=c.world.player;
   Object.assign(p,{name:'East',guild:{id:1,name:'Pines',rank:12}});
   ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
   const scope={epoch:3,entry_generation:8,owner:'East',name:'Pines',revision:1};
   const view={...scope,mode:'member',sequence:0,channel:true,messages:[],
    members:[{name:'West',leader:false,online:true},{name:'East',leader:true,online:true}]};
   const query={...scope,status:'available',duties:[],vault:{status:'available'}};
   const state={type:'guild_state',epoch:3,entry_generation:8,guild_view:view,guild_members:query};
   if(action==='duty')query.duties=[{target:'West',grade:10}];
   if(action==='transfer')query.transfer={status:'propose',leader:'East',successor:'West'};
   if(action==='remove')state.guild_departure={...scope,status:'remove',leader:'East',target:'West'};
   if(action==='approve')state.guild_admission={...scope,status:'approve',leader:'East',candidate:'Lake'};
   ui.event(state);
   const button=(type,value)=>panel.children.find(n=>n.dataset[type]===value);
   const preview={duty:'核对晋升 · West',transfer:'核对转让会长',remove:'核对移除会员',approve:'核对批准入会'}[action];
   const confirm={duty:'确认变更职务',transfer:'确认发出转让邀请',remove:'确认移除会员',approve:'确认批准入会'}[action];
   if(preview){
    panel.find(preview).onclick();assert.equal(calls.length,1);
    calls[0].resolve({token:'a'.repeat(32)});await new Promise(setImmediate);
   }
   const control=confirm?panel.find(confirm):button(action,'read');
   assert.ok(control,action);
   if(loss==='rank')p.guild.rank=10;
   if(loss==='guild')p.guild.id=2;
   if(loss==='owner')p.name='West';
   if(loss==='map')c.world.map='003';
   control.onclick();control.onclick();
   assert.equal(calls.length,preview?1:0,action+' after '+loss+' change');
   assert.ok(!panel.contains(control));
  }
 }
 for(const [before,after] of [[11,10],[10,11]]){
  for(const stage of ['available','reading','closed']){
   const {ui,c,el,calls}=fixture(),panel=el('social-guild');
   c.world.map='057';
   const p=c.world.player;
   Object.assign(p,{name:'West',guild:{id:1,name:'Pines',rank:before}});
   ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
   const image=(revision,status,sequence=0)=>{
    const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines',revision};
    return {type:'guild_state',...scope,guild_members:{...scope,status:'available',
     vault:status==='closed'?{status,counts:[0,1]}:{status}},
     guild_view:{...scope,mode:'member',sequence,channel:true,
      messages:sequence?[{sender:'East',text:'仅会员'}]:[],
      members:[{name:'West',leader:false,online:true},{name:'East',leader:true,online:true}]}};
   };
   const button=()=>panel.children.find(n=>n.dataset.vault==='read');
   const text=n=>[n.textContent,...n.children.map(text)].join('|');
   ui.event(image(7,'available'));
   const old=button();
   assert(old);
   let done;
   const reply={...image(7,'closed'),guild_store_contents:{pets:[],items:[{slot:1,item:357,count:4}]}};
   if(stage!=='available'){
    done=old.onclick();
    if(stage==='closed'){
     calls[0].resolve(reply);await done;
     assert.match(text(panel),/物品 357/);
    }
   }
   // Both grades are non-leaders. A late same-version message cannot authenticate a new grade.
   p.guild.rank=after;
   ui.event(image(7,stage,1));
   if(stage==='reading'){calls[0].resolve(reply);await done}
   assert.doesNotMatch(text(panel),/仅会员|East|占用|物品 357|查看公会仓库/);
   assert(!ui.vaultRead);assert(!ui.guild.view);assert(!button());
   p.guild.rank=before;
   ui.event(image(7,'available',1));old.onclick();
   assert(!button());assert.equal(calls.length,stage==='available'?0:1);
   ui.event(image(8,'available'));
   assert(button());assert(!ui.vaultRead);
  }
 }
 for(const scenario of ['cancel','deposit','withdraw','stale','change','loss','lost-preview','wrong-count','switch','twice']){
  const {ui,c,el,calls}=fixture(),panel=el('social-guild'),action=scenario==='withdraw'?'withdraw':'deposit';
  c.world.map='057';
  Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:12}});
  const stack=c.world.inventory.pocket['21']={item:4370,slot:21,count:10};
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines',revision:7};
  const guild_view={...scope,mode:'member',sequence:0,channel:true,messages:[],
   members:[{name:'West',leader:true,online:true},{name:'East',leader:false,online:true}]};
  const image={type:'guild_state',...scope,guild_view,guild_members:{...scope,status:'available',duties:[],
   vault:{status:'available'},vault_item:action}};
  const text=n=>[n.textContent,...n.children.map(text)].join('|');
  ui.event(image);
  const word=action==='deposit'?'存入':'取回';
  const before=panel.find('核对'+word+' 1 瓶超级药水');
  assert(before,scenario);
  const preview=before.onclick();before.onclick();
  assert.equal(calls.length,1);assert.equal(calls[0].body.token,null);
  if(scenario==='lost-preview')ui.show('party');
  calls[0].resolve({guild_store_preview:{slot:21,count:scenario==='wrong-count'?1:10,action,token:'b'.repeat(32)}});
  await preview;
  if(scenario==='lost-preview'||scenario==='wrong-count'){
   ui.show('guild');assert(!panel.find('确认'+word));continue;
  }
  const confirm=panel.find('确认'+word);
  assert.ok(confirm);
  assert.match(text(panel),action==='deposit'?/10 → 9/:/10 → 11/);
  if(scenario==='cancel')panel.find('取消').onclick();
  if(scenario==='switch'){ui.show('party');ui.show('guild')}
  if(scenario==='stale')c.world.player.guild.rank=10;
  if(scenario==='change')stack.count--;
  const result=confirm.onclick();confirm.onclick();
  if(['cancel','switch','stale','change'].includes(scenario)){
   assert.equal(calls.length,1);assert(!panel.find('确认'+word));continue;
  }
  assert.equal(calls.length,2);
  assert.equal(calls[1].path,'/api/guild/store');
  assert.deepEqual(JSON.parse(JSON.stringify(calls[1].body)),
   {epoch:3,entry_generation:8,revision:7,action,token:'b'.repeat(32)});
  if(scenario==='loss')calls[1].reject(Error('disconnected'));
  else calls[1].resolve({guild_store_result:'relogin'});
  await result;ui.event(image);ui.show('party');ui.show('guild');
  assert.match(text(panel),scenario==='loss'?/存取结果待核/:/请重登后查看/);
  assert.doesNotMatch(text(panel),/确认存入|确认取回|核对存入|核对取回|重登核对一致/);
  assert.equal(calls.length,2);
 }
 for(const scenario of ['reserve','give','take','peer','bad-grade','online','old','late-role','loss','cancel',
                        'slow-preview','suspended','backwards','timeout','renew']){
  const {ui,c,el,calls,window}=fixture(),panel=el('social-guild');
  let now=1000,wall=1000,serial=0;
  const timers=new Map();
  window.performance={now:()=>now};window.Date={now:()=>wall};
  window.setTimeout=cb=>{timers.set(++serial,cb);return serial};
  window.clearTimeout=id=>timers.delete(id);
  const action=['reserve','give'].includes(scenario)?scenario:'take',leader=action==='give';
  c.world.map='057';
  Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:leader?12:scenario==='bad-grade'?11:10}});
  c.world.inventory.pocket['6']={item:4370,slot:6,count:12};
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines',revision:7};
  const guild_view={...scope,mode:'member',sequence:0,channel:false,messages:[],
   members:[{name:'West',leader,online:true},{name:'East',leader:!leader,online:false},
    {name:'South',leader:false,online:scenario==='online'}]};
  const image={type:'guild_state',...scope,guild_view,guild_members:{...scope,status:'available',duties:[],
   vault:{status:'available'},vault_item:action,vault_peer:'East'}};
  const text=n=>[n.textContent,...n.children.map(text)].join('|');
  ui.event(image);
  const word=({reserve:'接收准备',give:'交存',take:'领取'})[action];
  const open=panel.find('核对'+word+' 1 瓶超级药水');
  if(['bad-grade','online'].includes(scenario)){assert(!open);continue}
  assert(open,scenario);
  const preview=open.onclick();
  wall=now=scenario==='slow-preview'?31000:3500;
  calls[0].resolve({guild_store_preview:{action,peer:scenario==='peer'?'South':'East',slot:6,count:12,token:'e'.repeat(32)}});
  await preview;
  const yes=panel.find('确认'+word);
  if(scenario==='peer'){assert(!yes);continue}
  if(scenario==='slow-preview'){
   assert(!yes);assert(!ui.vaultDraft);assert.equal(timers.size,0);assert.equal(calls.length,1);continue;
  }
  assert(yes);assert(text(panel).includes('East'));
  assert.match(text(panel),/本地确认还剩 28 秒/);
  if(['suspended','backwards','timeout','renew'].includes(scenario)){
   const old=[...timers.values()][0];
   if(scenario==='renew'){
    panel.find('取消').onclick();assert.equal(timers.size,0);
    const res=panel.find('核对领取 1 瓶超级药水').onclick();
    calls[1].resolve({guild_store_preview:{action,peer:'East',slot:6,count:12,token:'f'.repeat(32)}});
    await res;old();yes.onclick();assert(panel.find('确认领取'));assert.equal(calls.length,2);
    ui.clear();assert.equal(timers.size,0);continue;
   }
   now=scenario==='suspended'?3500:31000;wall=scenario==='backwards'?200:31000;
   if(scenario==='timeout'){timers.clear();old()}
   yes.onclick();assert.equal(calls.length,1);assert(!panel.find('确认领取'));
   assert(!ui.vaultDraft);assert.equal(timers.size,0);assert(panel.find('核对领取 1 瓶超级药水'));
   assert.match(el('social-status').textContent,/确认已过期/);continue;
  }
  assert(text(panel).includes(action==='reserve'?'12 → 12':leader?'12 → 11':'12 → 13'));
  if(scenario==='old')ui.event({...image,guild_members:{...image.guild_members,vault_peer:'South'}});
  if(scenario==='late-role')c.world.player.guild.rank=12;
  if(scenario==='cancel')panel.find('取消').onclick();
  const pending=yes.onclick();yes.onclick();
  if(['old','late-role','cancel'].includes(scenario)){assert.equal(calls.length,1);continue}
  assert.equal(calls.length,2);
  assert.deepEqual(Object.keys(calls[1].body).sort(),['action','entry_generation','epoch','revision','token']);
  if(scenario==='loss')calls[1].reject(Error('lost'));
  else calls[1].resolve({guild_store_result:action==='reserve'?'reserved':'relogin'});
  await pending;ui.event(image);
  assert.match(text(panel),scenario==='loss'?/勿重发/:action==='reserve'?/未移动物品/:/重登后查看/);
  assert(!panel.find('确认'+word));assert(!panel.find('核对'+word+' 1 瓶超级药水'));
 }
 for(const scenario of ['member','wrong-item','wrong-count','not-empty','unknown','revoked','event-only']){
  const {ui,c,el,calls}=fixture(),panel=el('social-guild'),leader=scenario!=='member';
  c.world.map='057';
  Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:leader?12:10}});
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines',revision:7};
  const guild_view={...scope,mode:'member',sequence:0,channel:true,messages:[],
   members:[{name:'West',leader,online:true},{name:'East',leader:!leader,online:true}]};
  const state=vault=>({type:'guild_state',...scope,guild_view,
   guild_members:{...scope,status:'available',duties:[],vault}});
  ui.event(state({status:'available'}));
  const done=panel.children.find(n=>n.dataset.vault==='read').onclick();
  const response={...state({status:'closed',counts:[0,1]}),
   guild_store_check:scenario==='not-empty'?'returned':scenario==='unknown'?'pending':'stored',
   guild_store_contents:{pets:[],items:[{slot:0,item:scenario==='wrong-item'?311:4370,
    count:scenario==='wrong-count'?2:1}]}};
  if(scenario==='revoked')ui.event({...state(null),guild_view:null,
   guild_members:{...scope,revision:8,status:'changed'}});
  if(scenario==='event-only'){
   ui.event(response);
   delete response.guild_store_check;
  }
  calls[0].resolve(response);await done;
  const text=n=>[n.textContent,...n.children.map(text)].join('|');
  assert.doesNotMatch(text(panel),/重登核对一致/,scenario);
  assert.equal(calls.length,1);
 }
 for(const result of ['closed','busy','unknown','revoked','during','late','other','missing',
   'stock','early','drift','double','extra','malformed','revoke-stock']){
  const {ui,c,el,calls}=fixture(),panel=el('social-guild');
  c.world.map='057';
  Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:10}});
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines',revision:7};
  const roster={...scope,mode:'member',sequence:0,channel:true,messages:[],
   members:[{name:'West',leader:false,online:true},{name:'East',leader:true,online:true}]};
  const snapshot=(status,view=roster)=>({guild_view:view,guild_members:{...scope,status:'available',
   vault:status==='closed'?{status,counts:[0,1]}:{status}}});
  const send=data=>ui.event({type:'guild_state',...scope,...data});
  const button=()=>panel.children.find(n=>n.dataset.vault==='read');
  const info=()=>panel.children.map(n=>n.textContent).join('|');
  send(snapshot('available'));
  const first=button(),done=first.onclick();
  first.onclick();assert.equal(calls.length,1);
  assert.equal(calls[0].path,'/api/guild/store');
  // A chat event can carry an intermediate read on the same roster.
  const message={...roster,sequence:1,messages:[{sender:'East',text:'在城里'}]};
  send(snapshot('reading',message));
  if(['stock','early','drift','double','extra','malformed','revoke-stock'].includes(result)){
   const stock={pets:[{slot:12,resource:278,level:35}],items:[{slot:0,item:5917,count:350}]};
   const response=snapshot('closed');
   response.guild_store_contents=stock;
   response.guild_members.vault.counts=[1,1];
   if(result==='double'){
    stock.items.push({...stock.items[0]});response.guild_members.vault.counts[1]++;
   }
   if(result==='malformed')stock.items[0].count=false;
   if(result==='extra')stock.pets[0].nickname='private';
   if(result==='early'||result==='drift'){
    const image=snapshot('closed',message);
    image.guild_members.vault.counts=result==='early'?[1,1]:[0,1];
    send({...image,guild_store_contents:stock});assert(!ui.vaultRead);
   }
   if(result==='revoke-stock')send({guild_members:{...scope,revision:8,status:'changed'},guild_view:null});
   calls[0].resolve(response);await done;
   const all=n=>[n.textContent,...n.children.map(all)].join('|');
   if(result==='early'||result==='stock'){
    assert.match(all(panel),/宠物 278\|35/);assert.match(all(panel),/物品 5917\|350/);
    stock.items[0].count=1;send(snapshot('reading',message));
    assert.match(all(panel),/物品 5917\|350/);
    ui.show('party');assert.doesNotMatch(all(panel),/5917/);
    ui.show('guild');assert.match(all(panel),/5917/);
    send({guild_members:{...scope,revision:8,status:'changed'},guild_view:null});
    assert(!ui.vaultRead);
   }
   assert.doesNotMatch(all(panel),/5917|278|private/);assert.equal(calls.length,1);
   continue;
  }
  if(['revoked','during'].includes(result)){
   const revoked={guild_members:{...scope,revision:8,status:'changed'},guild_view:null};
   if(result==='during')send(revoked);
   calls[0].resolve(result==='during'?snapshot('closed'):revoked);
   await done;send(snapshot('available',message));
   assert(!ui.guild.view);assert(!button());assert.equal(ui.memberQuery.status,'changed');
   assert(!panel.children.some(n=>n.id==='guild-text'));continue;
  }
  if(result==='late'){
   send(snapshot('busy',message));
   calls[0].reject(Error('transport'));await done;
   assert.equal(ui.memberQuery.vault.status,'busy');assert(!button());continue;
  }
  if(['other','missing'].includes(result)){
   const response=snapshot('closed');
   if(result==='other')response.guild_members.owner='Other';
   else delete response.guild_members.vault;
   calls[0].resolve(response);await done;
   assert.equal(ui.memberQuery.vault.status,'unknown');assert(!button());continue;
  }
  if(result==='unknown')calls[0].reject(Error('transport'));
  else calls[0].resolve(snapshot(result));
  await done;
  assert.equal(ui.memberQuery.vault.status,result,'lost response while reading');
  for(const old of ['available','reading']){
   send(snapshot(old,message));
   assert.equal(ui.memberQuery.vault.status,result,'stale roster restored store action');
   assert(!button());
  }
  assert.equal(ui.guild.view.sequence,1);
  if(result==='unknown')send(snapshot('closed',message));
  assert.match(info(),result==='busy'?/未取得使用权/:/物品占用 1 格/);
  ui.show('chat');ui.show('guild');first.onclick();assert(!button());assert.equal(calls.length,1);
  send({guild_members:{...scope,revision:8,status:'changed'},guild_view:null});
  send(snapshot('available',message));send(snapshot('closed',message));
  assert(!button());assert(!ui.guild.view);assert.doesNotMatch(info(),/物品占用|未取得使用权/);
 }
 {
  const {ui,c,el,calls}=fixture();
  Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:4}});
  c.world.map='057';
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines',leader:'Other',target:'West',
   key:'3:9',generation:4,map:'057',revision:2};
  const emit=status=>ui.event({type:'guild_state',epoch:3,entry_generation:8,guild_invite:{...scope,status}});
  const panel=el('social-guild'),info=()=>panel.children.map(n=>n.textContent).join('|');
  emit('decline');
  const preview=panel.find('核对拒绝入会邀请');
  assert(preview);
  emit('invite_sending');
  assert.match(info(),/正在发送/);
  emit('invite_uncertain');emit('invite_sending');emit('decline');
  assert.match(info(),/发送结果不明/);assert.doesNotMatch(info(),/已提交/);
  assert(!panel.find('核对拒绝入会邀请'));preview.onclick();
  assert.equal(calls.length,0);
  emit('declined');emit('invite_uncertain');
  assert.match(info(),/已提交拒绝答复/);
 }
 {
  const {ui,el,target,calls,party}=fixture();
  const publish=(revision,capacity,members,invite)=>ui.event({type:'party_state',epoch:3,
   party:{...party,revision,capacity,members,capabilities:{invite,leave:true}}});
  const title=()=>el('social-party').children[0].textContent;
  const team=['Self','East','West','North'].map(name=>({name,level:31,map:'057',hp:90,max_hp:150}));
  publish(2,4,team,true);
  assert.equal(title(),'队伍 4 / 4 · 已满员');
  assert.equal(ui.canInvite('party',target),false);
  await ui.invite('party',target);assert.equal(calls.length,0);
  assert.equal(ui.allowed('party','leave'),true);
  publish(3,5,team,false);
  assert.equal(title(),'队伍 4 / 5');
  assert.equal(ui.canInvite('party',target),false);
  publish(4,5,team,true);
  assert.ok(ui.canInvite('party',target));
  publish(5,5,[...team.slice(0,3),{...team[3],name:target.name}],true);
  assert.equal(ui.canInvite('party',target),false);
  assert.ok(ui.canInvite('trade',target));
  publish(6,undefined,team,true);
  assert.equal(ui.partyFull(),false);
  assert.ok(ui.canInvite('party',target));
 }
 {
  const {ui,c,el,calls}=fixture();
  Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:10}});
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);
  const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines'};
  const publish=(revision,status,view,hint)=>ui.event({type:'guild_state',epoch:3,entry_generation:8,
   guild_members:{...scope,revision,status,refresh_needed:hint},guild_view:view});
  const panel=el('social-guild');
  ui.show('guild');assert(!panel.find('read'));
  publish(1,'available',null);
  const n=panel.find('read'),done=n.onclick();n.onclick();
  assert.equal(calls.length,1);
  assert.equal(calls[0].path,'/api/guild/members');
  assert.deepEqual(Object.keys(calls[0].body).sort(),['entry_generation','epoch','revision']);
  publish(2,'pending',null);
  const roster={...scope,revision:3,mode:'member',sequence:0,channel:false,messages:[],
   members:[{name:'West',leader:false,online:true},{name:'East',leader:true,online:false}]};
  publish(3,'available',roster,true);
  assert.equal(ui.refreshRevision,null);
  calls[0].resolve({guild_members:{...scope,revision:2,status:'pending'}});await done;
  assert.equal(panel.find('read').textContent,'刷新会员名单');
  assert.equal(ui.guild.view.members.length,2);
  publish(4,'unknown',null);
  assert(!panel.find('read'));assert.equal(ui.guild.view,null);
  publish(3,'available',roster);assert(!ui.guild.view);
  const snapshot={...roster,revision:5,channel:true};
  publish(5,'available',snapshot,'true');
  assert.equal(ui.refreshRevision,null);
  publish(5,'available',snapshot,true);
  assert.equal(ui.refreshRevision,5);
  publish(5,'available',snapshot);
  assert.equal(ui.refreshRevision,5);
  const field=panel.children.find(n=>n.id==='guild-text'),send=panel.children.find(n=>n.id==='guild-send');
  field.value='会内集合';field.oncompositionstart();field.oninput();
  await send.onclick();assert.equal(calls.length,1);
  field.oncompositionend();
  let reason='';ui.movementReason=()=>reason;
  reason='移动中';await send.onclick();await panel.find('read').onclick();
  assert.equal(calls.length,1);assert.equal(field.value,'会内集合');
  reason='';ui.syncMovement();assert(!send.disabled);
  reason='移动待核对';ui.syncMovement();
  assert(panel.find('read').disabled&&send.disabled);
  reason='';ui.syncMovement();assert(!send.disabled&&!panel.find('read').disabled);
  for(const input of ['pointer','key']){
   if(input==='pointer')send.onpointerdown();else send.onkeydown({key:' '});
   field.value='另一条草稿';field.oninput();
   field.value='会内集合';field.oninput();
   await send.onclick();assert.equal(calls.length,1);
   assert.equal(field.value,'会内集合');
  }
  let prevented=0;
  field.onkeydown({key:'Enter',keyCode:229,stopPropagation(){},preventDefault(){prevented++}});
  assert.equal(prevented,0);
  send.onpointerdown();
  const attempt=send.onclick();await send.onclick();await panel.find('read').onclick();
  assert.equal(calls.length,2);assert.equal(calls[1].path,'/api/guild/chat');
  assert.equal(calls[1].body.text,field.value);assert.equal(calls[1].body.revision,5);
  publish(6,'unknown',null);
  assert.equal(ui.refreshRevision,null);
  publish(5,'available',snapshot,true);
  assert.equal(ui.refreshRevision,null);
  calls[1].resolve({status:'sent_unconfirmed'});await attempt;
  await send.onclick();assert.equal(calls.length,2);assert(!panel.contains(send));
  publish(7,'available',{...snapshot,revision:7},true);
  assert.equal(ui.refreshRevision,7);
  c.world={player:{name:'Other',guild:{id:0,name:'',rank:0}}};
  ui.sync({...c,entry_generation:9},c.generation);ui.show('guild');
  publish(7,'available',{...snapshot,revision:7},true);
  assert.equal(ui.refreshRevision,null);assert(!ui.guild.view);assert(!panel.find('read'));
  assert(!panel.children.some(n=>n.id==='guild-refresh-hint'));assert.equal(calls.length,2);
 }
 {
  const {ui,c,el,calls}=fixture(),panel=el('social-guild');
  c.world.map='057';
  Object.assign(c.world.player,{name:'East',guild:{id:1,name:'Pines',rank:12}});
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const scope={epoch:3,entry_generation:8,owner:'East',name:'Pines',revision:1};
  const roster={...scope,mode:'member',sequence:0,channel:false,messages:[],
   members:[{name:'West',leader:false,online:true},{name:'East',leader:true,online:true}]};
  const publish=()=>ui.event({type:'guild_state',...scope,guild_view:roster,
   guild_members:{...scope,status:'available',duties:[{target:'West',grade:10}]}});
  publish();
  const first=panel.find('核对晋升 · West'),preview=first.onclick();
  first.onclick();assert.equal(calls.length,1);assert.equal(calls[0].body.token,null);
  calls[0].resolve({token:'a'.repeat(32)});await preview;
  const confirm=panel.find('确认变更职务'),done=confirm.onclick();confirm.onclick();
  assert.equal(calls.length,2);assert.equal(calls[1].path,'/api/guild/duty');
  assert.equal(calls[1].body.token,'a'.repeat(32));
  ui.event({type:'guild_state',...scope,guild_members:{...scope,revision:2,status:'changed'}});
  calls[1].resolve({status:'pending'});await done;publish();
  assert(!panel.find('核对晋升 · West'));assert(!panel.find('read'));
 }
 for(const leader of [true,false]){
  const {ui,c,el,calls}=fixture(),owner=leader?'Self':'Other';
  c.world.map='057';
  Object.assign(c.world.player,{name:owner,level:33,gold:1000000,guild:{id:0,rank:0,name:''}});
  const charter={epoch:3,entry_generation:8,revision:1,owner,name:'Pines',founders:['Self','Other','East','West'],
   status:leader?'available':'invited',gold:1000000,fee:1000000};
  const event=patch=>ui.event({epoch:3,entry_generation:8,type:'guild_charter',charter:{...charter,...patch}});
  ui.show('guild');
  const panel=el('social-guild'),preview=leader?'核对建会提案':'核对拒绝邀请',commit=leader?'确认发起':'确认拒绝';
  event({founders:['Self','Other','East','east']});assert(!panel.find(preview));
  event({fee:1});assert(!panel.find(preview));
  event({owner:'Stranger'});assert(!panel.find(preview));
  event({});assert(!panel.find(commit));
  const check=async()=>{
   const ready=panel.find(preview).onclick();assert.equal(calls.length,1);
   const f=calls.shift();assert.equal(f.body.token,null);
   f.resolve({token:'a'.repeat(32)});await ready;
  };
  await check();
  const old=panel.find(commit);panel.find('取消').onclick();old.onclick();assert.equal(calls.length,0);
  await check();ui.show('chat');ui.show('guild');assert(!panel.find(commit));
  await check();
  const submit=panel.find(commit);submit.onclick();submit.onclick();
  assert.equal(calls.length,1);
  const f=calls.shift();assert.equal(f.body.action,leader?'propose':'decline');
  assert.equal(f.body.token,'a'.repeat(32));
  event({revision:2,status:'declined'});f.reject(Error('late'));await Promise.resolve();
  event({revision:1});assert(!panel.find(preview));
  assert.match(panel.children.at(-1).textContent,/收到拒绝/);
  ui.clear();assert(!ui.charter);
 }
 {
  const {ui,el,calls,event,find}=fixture();
  const status=el('social-status'),panel=el('social-trade');
  event(2,{status:'open',allowed:['gold'],max_gold:1000});
  const field=panel.children.flatMap(n=>n.children).find(n=>n.id==='trade-gold');
  field.value='0';find('gold').onclick();
  assert.match(status.textContent,/请填写/);
  event(1);assert.match(status.textContent,/请填写/);
  event(3,{peer:null,locked:true,status:'unconfirmed',allowed:[],reason:'交易状态待核，请勿重发'});
  assert.equal(status.textContent,'');
  assert.equal(calls.length,0);
  ui.note('请核对会籍');
  event(4);assert.equal(status.textContent,'请核对会籍');
  find('confirm').onclick();
  find('commit').onclick();
  calls[0].reject(Error('offline'));await new Promise(setImmediate);
  assert.match(status.textContent,/未能核实发送结果/);
  ui.paintTrade();assert.match(status.textContent,/未能核实发送结果/);
  assert.equal(calls.length,1);
 }
 {
  const {ui,c,el,calls,event,find}=fixture();
  ui.itemName=r=>'物品'+r.item;
  const row=(slot,item,count)=>({slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
  const open={allowed:['item','gold','cancel'],max_gold:1000,item_limits:{311:999},status:'open'};
  const panel=el('social-trade'),field=id=>panel.children.flatMap(n=>n.children).find(n=>n.id===id);
  const pocket=c.world.inventory.pocket={0:row(0,311,3),79:row(79,311,5)};
  event(2,open);
  const select=field('trade-item'),count=field('trade-count'),gold=field('trade-gold');
  select.value='0';select.onchange();gold.value='3';
  for(const [name,input,newValue] of [['item',select,'79'],['item',count,'2'],['gold',gold,'4']]){
   const submit=find(name),initial=input.value;
   for(const mode of ['pointer','space']){
    if(mode==='pointer')submit.onpointerdown?.({});
    else submit.onkeydown?.({key:' '});
    input.value=newValue;input.oninput?.();input.value=initial;input.oninput?.();
    submit.onclick();assert.equal(calls.length,0,name+' changed before release');
    assert.equal(input.value,initial);assert.match(el('social-status').textContent,/报价已变化/);
   }
  }
  c.world.player.gold=19;find('gold').onclick();assert.equal(calls.length,0);
  assert.match(el('social-status').textContent,/余额/);
  c.world.player.gold=20;
  const original=pocket[0];
  for(const alter of [()=>pocket[0]={...original},()=>delete pocket[0],()=>original.count++,()=>original.duration=1]){
   alter();find('item').onclick();assert.equal(calls.length,0);
   assert.match(el('social-status').textContent,/背包/);
   pocket[0]=original;original.count=3;original.duration=0;
  }
  const submit=find('item');
  submit.onpointerdown({});gold.value='5';gold.oninput();submit.onclick();
  assert.equal(calls.length,1);assert.equal(calls[0].body.count,1);assert.equal(calls[0].body.slot,0);
 }
 {
  const {ui,c,el,calls,event,find}=fixture();
  ui.itemName=r=>'物品'+r.item;
  const row=(slot,item,count)=>({slot,item,count,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
  const pocket=c.world.inventory.pocket={
   0:row(0,311,3),6:row(6,4370,14),12:row(12,4375,9),17:row(16,4370,9),
   20:row(20,4370,0),23:{...row(23,5917,1),duration:1},79:row(79,4370,2)
  };
  const open={allowed:['item','gold','cancel'],max_gold:1000,item_limits:{311:999,4370:999,5917:1},status:'open'};
  const panel=el('social-trade'),field=id=>panel.children.flatMap(n=>n.children).find(n=>n.id===id);
  event(2,open);
  const select=field('trade-item'),count=field('trade-count'),old=find('item');
  assert.deepEqual(select.children.map(n=>[n.value,n.textContent]),[
   ['0','物品311 × 3 · 背包槽 0'],['6','物品4370 × 14 · 背包槽 6'],['79','物品4370 × 2 · 背包槽 79']]);
  select.value='6';select.onchange();assert.equal(count.max,'14');
  event(3,{...open,theirs:{gold:0,items:[{item:4370,count:1}]}});
  assert.deepEqual(field('trade-item').children.map(n=>n.value),['0']);
  old.onclick();assert.equal(calls.length,0);
  event(4,open);
  const next=field('trade-item');next.value='79';next.onchange();
  field('trade-count').value='3';find('item').onclick();assert.equal(calls.length,0);
  field('trade-count').value='1';find('item').onclick();
  assert.equal(calls.length,1);assert.equal(calls[0].body.slot,79);
  assert.equal(calls[0].body.expected_item,pocket[79]);assert.equal(calls[0].body.count,1);
 }
 {
  const {ui,c,el,calls}=fixture();
  const name=c.world.player.name='Self';
  const scope={epoch:3,entry_generation:9},state={...c,...scope};
  ui.sync(state,c.generation);ui.show('guild');
  const text=n=>[n.textContent,...n.children.map(text)].join('');
  const info=()=>text(el('social-guild'));
  const base={...scope,owner:name,revision:1,mode:'member',name:'北风',channel:true,sequence:1,
   members:[{name,online:true,leader:true},{name:'East',leader:false,online:true}],
   messages:[{sender:'East',text:'仅会员'}]};
  const event=(patch,outer={})=>ui.event({type:'guild_state',...scope,...outer,guild_view:{...base,...patch}});
  event({});assert.match(info(),/会长 · Self（我）.*仅会员/);
  event({sequence:2,messages:[{sender:'Self',text:'新消息'}]});
  event({});assert.match(info(),/新消息/);assert.doesNotMatch(info(),/仅会员/);
  event({revision:2,owner:'Other'},{generation:5});assert.match(info(),/新消息/);
  event({revision:2,entry_generation:8});assert.match(info(),/新消息/);
  event({revision:2,channel:false,sequence:0,messages:[]});
  assert.match(info(),/北风/);assert.doesNotMatch(info(),/新消息|公会频道/);
  event({revision:2});event({revision:1});assert.doesNotMatch(info(),/北风|新消息/);
  event({revision:3});assert.match(info(),/仅会员/);
  const image=(mode,revision,more={})=>ui.event({type:'guild_state',...scope,
   guild_view:{...scope,mode,revision,owner:name,...more}});
  image('outside',4);event({revision:3});assert.doesNotMatch(info(),/北风|East|仅会员/);
  image('invited',5,{inviter:'East',name:'新会'});assert.match(info(),/East.*新会/);
  image('outside',6);assert.doesNotMatch(info(),/East|新会/);
  for(const invalid of [{owner:'Other'},{members:base.members.slice(1)},{members:base.members.concat(base.members)},
    {members:base.members.map(m=>({...m,leader:true}))},{channel:false},{messages:[{sender:'West',text:'外来'}]},
    {members:[{name:'Other',online:true,leader:true}]},{private_id:9}]){
   event({revision:ui.guild.revision+1,...invalid});assert.doesNotMatch(info(),/北风|East|仅会员|外来/);
  }
  event({revision:18});ui.show('party');assert.equal(info(),'');
  ui.show('guild');assert.match(info(),/北风/);
  ui.sync(state,c.generation);assert.doesNotMatch(info(),/北风/);
  event({revision:18});assert.doesNotMatch(info(),/北风/);
  event({revision:19});assert.match(info(),/北风/);
  ui.event({type:'guild_state',...scope});assert.doesNotMatch(info(),/北风/);
  event({revision:19});assert.doesNotMatch(info(),/北风/);
  event({revision:20});assert.match(info(),/北风/);
  c.ready=false;ui.paint();assert.doesNotMatch(info(),/北风/);
  ui.clear();event({revision:20});assert.equal(info(),'');assert.equal(calls.length,0);
 }
 {
  const {ui,c,el,calls}=fixture(),p=c.world.player;
  const info=()=>el('social-guild').children.map(n=>n.textContent).join('');
  ui.show('guild');
  assert.match(info(),/未能确认/);
  p.guild={id:0,name:'',rank:0};ui.paint();
  assert.match(info(),/未加入公会/);
  assert.equal(ui.allowed('guild','invite'),false);
  ui.event({type:'gold',epoch:3,gold:500});
  p.gold=431;
  await Promise.resolve();
  assert.match(el('social-guild').children[2].children[2].textContent,/431 GP/);
  ui.event({type:'player_growth',actor_kind:3,epoch:3,level:88});
  p.level=30;
  await Promise.resolve();
  assert.match(el('social-guild').children[2].children[2].textContent,/30 级/);
  p.guild={id:0,name:'旧会',rank:12};ui.paint();
  assert.doesNotMatch(info(),/未加入|旧会/);
  p.guild={id:38,name:'新会',rank:12};ui.paint();
  assert.match(info(),/新会/);
  assert.doesNotMatch(info(),/会长/);
  c.ready=false;ui.paint();
  assert.doesNotMatch(info(),/新会/);
  ui.clear();assert.equal(info(),'');
  assert.equal(calls.length,0);
 }
 {
  const results=[];
  for(const mode of ['completed','missing','wrongEntry','streamFirst','intermediate','sameVersion']){
   const {ui,calls,roster,initial,mine,peer}=grouped();
   const task=ui.send('party','leave',initial);
   assert.equal(calls.length,1);
   const stream=roster(mode==='streamFirst'?5:mode==='intermediate'?3:mode==='sameVersion'?4:2,
    [mine,{...peer,hp:42}]);
   const left={...initial,revision:4,members:[],capabilities:{invite:true}};
   if(mode==='wrongEntry')left.entry_generation++;
   calls[0].resolve(mode==='missing'?{}:{party:left});
   await task;
   const pending=['missing','wrongEntry'].includes(mode);
   if(pending){
    const retry=ui.send('party','leave',ui.party);
    calls[1]?.resolve({});
    await retry;
   }
   results.push([mode,ui.party.revision,ui.party.members[1]?.hp,!!ui.uncertain,calls.length]);
   if(pending){
    roster(2);
    assert.equal(ui.allowed('party','leave'),false);
    roster(3);
    assert.equal(ui.uncertain,null);
   }
   if(['sameVersion','streamFirst'].includes(mode))assert.equal(ui.party,stream);
  }
  assert.deepEqual(results,[
   ['completed',4,undefined,false,1],['missing',2,42,true,1],['wrongEntry',2,42,true,1],
   ['streamFirst',5,42,false,1],['intermediate',4,undefined,false,1],['sameVersion',4,42,false,1]
  ]);
 }
 {
  const {roster,mine,peer,text,panel,calls}=grouped();
  const revived={...peer,map:'057',hp:0,max_hp:595,hp_pending:true};
  roster(3,[{...mine,hp_pending:true},revived]);
  assert.equal(text(1)[1],'地图 057  生命待同步');
  assert.equal(text(0)[1],'地图 023  生命 280/345');
  assert.equal(panel.find('transfer'),undefined);
  roster(4,[mine,{...revived,hp_pending:false,hp:595}]);
  assert.equal(text(1)[1],'地图 057  生命 595/595');
  assert.equal(calls.length,0);
 }
 {
  const {c,delta,panel,target,calls}=grouped(),first=panel.find('transfer');
  for(const key of ['3:98','0:9','5:9','3:2','3:9'])delta('entity',{entity:{key}});
  assert.equal(panel.find('transfer'),first);
  delete c.world.entities[target.key];
  delta('entity_removed',{key:target.key});
  assert.equal(panel.find('transfer'),undefined);
  first.onclick();assert.equal(calls.length,0);
  const arrive=entity=>{c.world.entities[entity.key]=entity;delta('entity',{entity})};
  arrive({...target,name:'Unrelated'});assert.equal(panel.find('transfer'),undefined);
  arrive({...target,entry_generation:5});const next=panel.find('transfer');
  assert.ok(next&&next!==first);
  arrive({...target,entry_generation:6});assert.notEqual(panel.find('transfer'),next);
  next.onclick();assert.equal(calls.length,0);
 }
 {
  const {ui,c,mine,peer,player,roster,initial,panel,text,delta}=grouped();
  assert.deepEqual(text(),['队长 · Self  Lv.31','地图 023  生命 280/345']);
  assert.deepEqual(text(1),['Other  Lv.36','地图 023  生命 500/539']);
  assert.equal(c.world.party,initial);assert.equal(ui.party.members[0],mine);
  // SocialUI receives the event first, then GameplayUI validates and updates the world.
  const transfer=panel.find('transfer'),row=panel.children[0];
  delta('player_growth',{level:99});Object.assign(player,{level:32,hp:356,max_hp:356});
  await Promise.resolve();
  assert.deepEqual(text(),['队长 · Self  Lv.32','地图 023  生命 356/356']);
  assert.equal(panel.children[0],row);assert.equal(panel.find('transfer'),transfer);
  assert.equal(mine.hp,150);assert.equal(mine.level,30);
  // The next roster updates only the remote player and still carries our old values.
  roster(3,[mine,{...peer,level:37,hp:502}]);
  assert.deepEqual(text(),['队长 · Self  Lv.32','地图 023  生命 356/356']);
  assert.deepEqual(text(1),['Other  Lv.37','地图 023  生命 502/539']);
  const next=panel.find('transfer');
  delta('player_stats');Object.assign(player,{hp:295,max_hp:365});
  await Promise.resolve();assert.equal(text()[1],'地图 023  生命 295/365');
  delta('vitals',{entity_id:null,index:10});player.hp=298;
  delta('vitals',{index:12});player.max_hp=370;
  await Promise.resolve();assert.equal(text()[1],'地图 023  生命 298/370');
  delta('entity_state',{actor_kind:undefined,key:'3:2',status:1});player.hp=0;
  await Promise.resolve();assert.equal(text()[1],'地图 023  生命 0/370');
  assert.equal(panel.find('transfer'),next);assert.equal(next.disabled,false);
 }
 {
  const {ui,c,player,mine,roster,text,delta}=grouped();
  Object.assign(player,{level:0,hp:22,max_hp:50});
  roster(3);assert.deepEqual(text(),['队长 · Self  Lv.30','地图 023  生命 22/50']);
  for(const [hp,max_hp] of [[1,undefined],[null,50],[-1,50],[60,50],[0,0],[1,65536]]){
   Object.assign(player,{level:32,hp,max_hp});delta('player_stats');await Promise.resolve();
   assert.deepEqual(text(),['队长 · Self  Lv.32','地图 023  生命 150/300']);
  }
  player.hp=10;player.max_hp=40;
  for(const patch of [{entity_id:3},{name:'self'},{map:'006'}]){
   roster(ui.party.revision+1,[{...mine,...patch}]);
   assert.equal(text()[0].endsWith(' Lv.30'),true);assert.equal(text()[1].endsWith('150/300'),true);
  }
  c.ready=false;roster(7);assert.equal(text()[0],'队长 · Self  Lv.30');
  c.ready=true;ui.event({type:'ready'});assert.equal(text()[0],'队长 · Self  Lv.32');
 }
 {
  const {ui,c,player,delta,text,panel,roster}=grouped();
  let renders=0;
  const paint=ui.paintMember.bind(ui);ui.paintMember=row=>{renders++;paint(row)};
  player.hp=200;
  for(let n=0;n<100;n++){delta('update');delta('owner_motion_eligibility')}
  for(const patch of [{epoch:2},{generation:10},{entry_generation:7},{entity_id:9},{actor_kind:0},{index:11}])
   delta('vitals',{index:10,...patch});
  delta('entity_state',{key:'3:9'});
  await Promise.resolve();assert.equal(renders,0);assert.equal(text()[1],'地图 023  生命 280/345');
  delta('vitals',{index:10});delta('vitals',{index:12});
  await Promise.resolve();assert.equal(renders,1);assert.equal(text()[1],'地图 023  生命 200/345');
  delta('vitals',{index:10});c.generation++;
  await Promise.resolve();assert.equal(renders,1);
  c.generation--;delta('player_growth');roster(3,[]);
  await Promise.resolve();assert.equal(panel.find('leave'),undefined);assert.equal(renders,1);
  roster(4);delta('player_growth');ui.clear();
  await Promise.resolve();assert.equal(ui.party,null);assert.equal(panel.find('leave'),undefined);
 }
 {
  const {ui,c,target,calls}=fixture();
  c.world.entities[target.key]={...target,entry_generation:5};
  await ui.invite('party',target);await ui.invite('trade',target);assert.equal(calls.length,0);
  c.world.entities[target.key]=target;
  const sent=ui.invite('party',target);ui.invite('party',target);
  assert.equal(calls.length,1);assert.equal(calls[0].body.target.entry_generation,4);
  ui.clear();calls[0].resolve({party:{revision:4}});await sent;
  assert.equal(ui.party,null);assert.equal(c.world.party,undefined);
 }
 for(const [id,trade,party] of [[0,true,true],[1023,true,true],[1024,false,true],[8191,false,true],
   [8192,false,false],[-1,false,false],['9',false,false],[9.5,false,false],[true,false,false]]){
  const {ui,c,target,chatUI,event,find,calls}=fixture();
  const e={...target,id,key:'3:'+id};c.world.entities[e.key]=e;
  chatUI.chat.contacts.peers=[{...e,generation:e.entry_generation}];
  assert.equal(ui.canInvite('trade',e),trade,'trade '+id);
  assert.equal(ui.canInvite('party',e),party,'party '+id);
  event(2,{peer:{key:e.key,name:e.name,entry_generation:4}});
  assert.equal(!!find('confirm'),trade);
  assert.equal(calls.length,0);
 }
 for(const id of [1024,8191,8192,undefined,null,true,'2']){
  const {ui,c,target,event,find}=fixture();
  c.world.player.entity_id=id;
  assert.equal(ui.canInvite('trade',target),false);
  assert.equal(ui.canInvite('party',target),id===1024||id===8191);
  event(2);assert(!find('confirm'));assert.equal(ui.trade.locked,true);
 }
 for(const bad of [{key:'3:09'},{id:10},{name:13},{name:''},{entry_generation:true},{entry_generation:0},
   {entry_generation:Number.MAX_SAFE_INTEGER+1},{self:true},{ownName:true}]){
  const {ui,c,target,chatUI,event,find,calls}=fixture();
  if(bad.self)c.world.player.entity_id=target.id;
  if(bad.ownName)c.world.player.name=target.name;
  const e={...target,...bad};c.world.entities[e.key]=e;
  chatUI.chat.contacts.peers=[{...e,generation:e.entry_generation}];
  ui.invite('party',e);ui.invite('trade',e);
  assert.equal(calls.length,0);
  event(2,{peer:{key:e.key,name:e.name,entry_generation:e.entry_generation}});
  assert(!find('confirm'));assert.equal(ui.trade.locked,true);
 }
 for(const lost of ['gone','same-name','name','kind','key','id','string-id','self']){
  for(const action of ['accept','reject','cancel','ready','confirm','commit']){
   const {ui,event,c,target,find,calls,el}=fixture();
   const settings=['accept','reject'].includes(action)?{status:'incoming',allowed:['accept','reject']}:
    action==='ready'?{status:'open',allowed:['ready'],mine:{gold:1,items:[]}}:{};
   event(2,settings);
   if(action==='commit')find('confirm').onclick();
   const old=find(action);
   assert.ok(old&&!old.disabled,action);
   const replacement={...target};
   if(lost==='same-name')replacement.entry_generation++;
   if(lost==='name')replacement.name='New';
   if(lost==='kind')replacement.kind=1;
   if(lost==='key')replacement.key='3:10';
   if(lost==='id')replacement.id=10;
   if(lost==='string-id')replacement.id='9';
   if(lost==='self')c.world.player.entity_id=target.id;
   if(lost==='gone')delete c.world.entities[target.key];
   else c.world.entities[target.key]=replacement;
   old.onclick();
   assert.equal(calls.length,0,action+' on '+lost);
   assert(!ui.review);assert(!find(action));
   assert.equal(ui.trade.locked,true);
   assert.match(el('social-trade').children.map(n=>n.textContent).join(''),/交易对象已变化/);
   assert.notEqual(ui.alertTarget()[1],'收到交易邀请');
  }
 }
 {
  const {ui,c,event,target,find,calls}=fixture();
  event(2);find('confirm').onclick();
  const old=find('commit');
  ui.event({type:'entity_removed',epoch:3,key:'3:10'});
  assert.equal(find('commit'),old);
  c.world.entities[target.key]={...target,entry_generation:5};
  ui.event({type:'entity',epoch:3,entity:c.world.entities[target.key]});
  assert(!find('commit'));assert(!ui.review);
  old.onclick();assert.equal(calls.length,0);
  event(3,{peer:c.world.entities[target.key]});
  assert(find('confirm'));assert(!find('commit'));
  delete c.world.entities[target.key];
  ui.event({type:'entity_removed',epoch:3,key:target.key});
  assert(!find('confirm'));assert(!find('cancel'));
  event(4,{status:'confirmed',allowed:['invite'],locked:false});
  assert.equal(ui.trade.status,'confirmed');
 }
 {
  const {ui,event,find,calls}=fixture();
  event(3);find('confirm').onclick();const commit=find('commit');
  event(4,{theirs:{gold:5,items:[]}});commit.onclick();
  assert.equal(find('commit'),undefined);assert.equal(calls.length,0);
  event(3);event(5,{entry_generation:7});assert.equal(ui.trade.revision,4);
  find('confirm').onclick();const current=find('commit');current.onclick();current.onclick();
  assert.equal(calls.length,1);assert.equal(calls[0].body.action,'confirm');
  assert.equal(calls[0].body.expected.theirs.gold,5);
  event(6,{status:'confirmed',allowed:['invite'],locked:false});
  calls[0].reject(Error('late'));await new Promise(setImmediate);
  assert.equal(ui.trade.status,'confirmed');assert.equal(ui.uncertain,null);
 }
 {
  const {ui,event,find,calls}=fixture();
  // The trade response can also follow a repeated snapshot or the intermediate confirming state.
  for(const revision of [2,3]){
   const f=fixture();
   f.event(2);
   f.find('confirm').onclick();f.find('commit').onclick();
   f.event(revision,revision===2?{}:{status:'confirming',allowed:[]});
   f.calls[0].resolve({player_trade:{...f.ui.trade,revision:4,status:'confirmed',allowed:[],locked:false}});
   await new Promise(setImmediate);
   assert.equal(f.ui.trade.status,'confirmed');
   assert.equal(f.find('commit'),undefined);
   assert.equal(f.calls.length,1);
  }
  event(2);find('confirm').onclick();const submit=find('commit');submit.onclick();
  calls[0].reject(Error('confirmation reply lost'));await new Promise(setImmediate);
  assert.equal(ui.uncertain.kind,'trade');submit.onclick();assert.equal(calls.length,1);
  event(2);assert.ok(ui.uncertain);
  event(3,{status:'confirming',allowed:[]});
  assert.equal(ui.uncertain,null);assert.equal(find('commit'),undefined);
  event(4,{status:'confirmed',allowed:['invite'],locked:false});
  event(3);submit.onclick();assert.equal(calls.length,1);assert.equal(ui.trade.status,'confirmed');
 }
 {
  const {ui,event,find,calls}=fixture();
  event(2,{status:'open',allowed:['gold','cancel'],max_gold:10});
  find('gold').onclick();assert.equal(calls[0].body.expected_gold,20);
  calls[0].reject(Error('lost'));await new Promise(setImmediate);
  assert.ok(find('gold').disabled);find('gold').onclick();assert.equal(calls.length,1);
  event(3,{status:'unconfirmed',allowed:[]});assert.equal(find('gold'),undefined);
 }
 {
  const {ui,el,calls,party}=fixture();
  const panel=el('social-party'),text=()=>panel.children.map(n=>n.textContent).join('');
  for(const status of ['sending','sent_unconfirmed','unconfirmed']){
   ui.event({type:'party_state',epoch:3,party:{...party,revision:2,capabilities:{invite:false},operation:{action:'invite',status}}});
   assert.doesNotMatch(text(),/右击附近玩家/);
   if(status!=='sending')assert.match(text(),/请勿重发/);
   if(status==='unconfirmed'){
    assert.match(text(),/邀请.*发送结果不明/);assert.doesNotMatch(text(),/已提交/);
   }
   if(status==='sent_unconfirmed')assert.match(text(),/已提交组队邀请.*未确认对方收到/);
  }
  ui.bridgeNow=()=>100;
  const incoming={...party,revision:3,invitation:{name:'Other',id:9,entity_id:9,peer_entry_generation:4,local_answer_until_ms:1100},capabilities:{accept:true,decline:true}};
  ui.event({type:'party_state',epoch:3,party:incoming});
  assert.equal(el('social-notice').hidden,false);
  const accept=el('social-party').find('accept');
  ui.event({type:'party_state',epoch:3,party:{...party,revision:4,notice:'本地组队邀请已过期'}});
  assert.match(text(),/本地组队邀请已过期/);assert.equal(el('social-notice').hidden,true);
  accept.onclick();assert.equal(calls.length,0);
 }
 {
  const {ui,target,calls,el,party}=fixture();
  const notice='入队结果待核，请等候名单或重新登录核对，勿重发。';
  const view=(revision,status)=>ui.event({type:'party_state',epoch:3,
   party:{...party,revision,notice,operation:{action:'accept',status,request_id:'local'}}});
  for(const [revision,status] of [[2,'sending'],[3,'sent_unconfirmed']]){
   view(revision,status);
   assert(!ui.canInvite('party',target));
   ui.invite('party',target);assert.equal(calls.length,0);
   const text=el('social-party').children.map(n=>n.textContent).join('');
   assert.match(text,/入队结果待核.*勿重发/);
   assert.doesNotMatch(text,/尚未组队|local/);
  }
 }
 for(const action of ['invite','transfer','leave','accept','decline']){
  const {ui,calls,initial,panel,roster}=grouped();
  const leave=panel.find('leave'),transfer=panel.find('transfer');
  const info=()=>panel.children.map(n=>n.textContent).join('');
  for(const [revision,status] of [[3,'sending'],[4,'sent_unconfirmed'],[5,'unconfirmed']]){
   const operation={action,status,request_id:'sample'};
   // A stale roster capability must never unlock a pending operation.
   ui.event({type:'party_state',epoch:3,party:{...initial,revision,operation}});
   if(!(action==='decline'&&status==='sent_unconfirmed')){
    assert.ok(!ui.allowed('party','leave'));assert.ok(!ui.allowed('party','transfer'));
    assert.ok(panel.find('leave').disabled);
   }
   if(status==='unconfirmed'){
    assert.match(info(),/发送结果不明/);assert.match(info(),/请勿重发/);assert.doesNotMatch(info(),/已提交/);
   }
   if(action==='invite'&&status==='sent_unconfirmed')assert.match(info(),/请勿重发/);
   transfer.onclick();leave.onclick();assert.equal(calls.length,0);
  }
  roster(6);assert.ok(ui.allowed('party','leave'));assert.doesNotMatch(info(),/请勿重发/);
 }
 for(const cleared of [false,true])for(const status of ['expired','invite_sending','invite_uncertain','declined','sent','refused','unavailable']){
  const {ui,c,el,calls}=fixture(),leader=['sent','refused','unavailable'].includes(status);
  Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:leader?12:4}});
  c.world.map='057';ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const scope={epoch:3,entry_generation:8,owner:'West',name:'Pines',leader:leader?'West':'Other',
   target:leader?'Other':'West',key:'3:9',generation:4,map:'057',revision:2};
  const emit=(value,patch={})=>ui.event({type:'guild_state',epoch:3,entry_generation:8,
   guild_invite:value?{...scope,status:value,...patch}:null});
  const panel=el('social-guild'),info=()=>panel.children.map(n=>n.textContent).join('|');
  emit(status);
  const before=info();
  if(cleared)emit(null);
  emit(leader?'invite':'decline');
  assert(!panel.find('核对拒绝入会邀请'),status+' stale action after clear='+cleared);
  assert(!el('social-notice').textContent);
  assert(!ui.admission||ui.admission.status===status,status+' stale preview');
  if(!cleared){
   if(!leader)emit('expired');
   if(status==='refused')emit('unavailable');
   if(status==='unavailable')emit('refused');
   assert.equal(info(),before,status+' lost evidence');
  }
  assert.equal(calls.length,0);
  ui.clear();ui.sync({...c,entry_generation:9},c.generation);ui.show('guild');
  ui.event({type:'guild_state',epoch:3,entry_generation:9,
   guild_invite:{...scope,entry_generation:9,status:leader?'invite':'decline'}});
  assert.equal(ui.admission.status,leader?'invite':'decline');
 }
 for(const scenario of ['elapsed','waiting','late','changed','after','pending','past','backwards','missing',
    'cancel','preview-delay','leader','tab','leader-valid','answer-valid']){
  const {ui,c,el,window,calls}=fixture(),timers=new Map(),panel=el('social-guild');
  const leader=['cancel','preview-delay','leader','tab','leader-valid'].includes(scenario);
  let now=1000,offset=0,serial=0;
  window.performance={now:()=>now};window.Date={now:()=>now+10000};ui.bridgeNow=()=>now+offset;
  window.setTimeout=cb=>{timers.set(++serial,cb);return serial};
  window.clearTimeout=id=>timers.delete(id);
  c.world.map='057';Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:leader?12:11}});
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const base={epoch:3,entry_generation:8,owner:'West',name:'Pines',revision:2};
  const v={...base,mode:'member',sequence:0,channel:true,messages:[],
   members:[{name:'West',leader,online:true},{name:'East',leader:!leader,online:true}]};
  const t=leader?{status:'propose',leader:'West',successor:'East'}:
    {status:'accept',leader:'East',successor:'West',local_answer_until_ms:4000};
  const send=transfer=>ui.event({type:'guild_state',epoch:3,entry_generation:8,guild_view:v,
   guild_members:{...base,status:'available',duties:[],transfer}});
  const text=()=>panel.children.map(n=>n.textContent).join('');
  const preview=leader?'核对转让会长':'核对接任会长',confirm=leader?'确认发出转让邀请':'确认接任会长';
  if(scenario==='missing'){
   for(const bad of [undefined,true,0,1.1,'4000',Number.MAX_SAFE_INTEGER+1]){
    send({...t,local_answer_until_ms:bad});assert(!panel.find(preview));
   }
   ui.clear();continue;
  }
  send(t);
  if(!leader)assert.match(text(),/本地接任答复还剩 3 秒/);
  if(scenario==='elapsed'){
   const review=panel.find(preview);
   now=4000;review.onclick();assert(!panel.find(preview));assert(!calls.length);ui.clear();continue;
  }
  panel.find(preview).onclick();assert.equal(calls.length,1);
  if(scenario==='late')now=4000;
  if(scenario==='preview-delay')now=31000;
  if(scenario==='tab'){ui.show('chat');ui.show('guild')}
  calls[0].resolve({token:'a'.repeat(32)});await new Promise(setImmediate);
  const submit=panel.find(confirm);
  if(['late','preview-delay','tab'].includes(scenario)){
   assert(!submit);assert(!ui.transferDraft);assert.equal(calls.length,1);ui.clear();continue;
  }
  assert(submit,scenario);
  if(leader)assert.match(text(),/本地转让确认还剩 30 秒/);
  if(scenario==='cancel')panel.find('取消').onclick();
  if(scenario==='backwards'){offset=-3000;send(t)}
  if(scenario==='waiting'){send({...t,status:'expired'});send(t)}
  if(scenario==='changed'){send({...t,status:'expired'});send({...t,local_answer_until_ms:9000})}
  if(scenario==='pending'){send({status:'pending'});send(t)}
  if(['leader-valid','answer-valid','after'].includes(scenario)){
   now=leader?30999:3999;submit.onclick();submit.onclick();assert.equal(calls.length,2);
   assert.equal(calls[1].body.token,'a'.repeat(32));
   now+=100;
   for(const tick of [...timers.values()])tick();
   if(scenario==='after'){send({...t,status:'expired'});calls[1].reject(Error('lost'))}
   else calls[1].resolve({status:'sent_unconfirmed'});
   await new Promise(setImmediate);send(t);
   assert(!panel.find(confirm)&&!panel.find(preview));assert.match(text(),/勿重发/);
   ui.clear();continue;
  }
  if(['leader','past','backwards'].includes(scenario))now=leader?31000:4000;
  (panel.find(confirm)??submit).onclick();assert.equal(calls.length,1,scenario);
  assert(!ui.transferDraft,scenario);assert(!panel.find(confirm));
  if(!leader)assert(!panel.find(preview),scenario);
  if(scenario==='pending')assert.match(text(),/勿重发/);
  ui.clear();assert.equal(timers.size,0);
 }
 for(const mode of ['preview','draft','cleared','both']){
  const {ui,c,el,window,calls,party}=fixture(),timers=new Map();
  let now=1000,serial=0;
  window.performance={now:()=>now};ui.bridgeNow=()=>now;
  window.setTimeout=cb=>{timers.set(++serial,cb);return serial};
  window.clearTimeout=id=>timers.delete(id);
  c.world.map='057';Object.assign(c.world.player,{name:'West',guild:{id:1,name:'Pines',rank:4}});
  ui.clear();ui.sync({...c,entry_generation:8},c.generation);ui.show('guild');
  const view={epoch:3,entry_generation:8,owner:'West',name:'Pines',leader:'Other',target:'West',
   key:'3:9',generation:4,map:'057',revision:2,status:'decline',local_answer_until_ms:4000};
  const send=inv=>ui.event({type:'guild_state',epoch:3,entry_generation:8,guild_invite:inv});
  if(mode==='both')ui.event({type:'party_state',epoch:3,party:{...party,revision:2,
   invitation:{id:2,name:'Other',entity_id:9,peer_entry_generation:4,local_answer_until_ms:6100},capabilities:{accept:true,decline:true}}});
  send(view);
  const panel=el('social-guild'),text=()=>panel.children.map(n=>n.textContent).join('');
  assert.match(text(),/本地答复还剩 3 秒/);
  const old=panel.find('核对拒绝入会邀请'),tick=timers.get(serial);
  old.onclick();assert.equal(calls.length,1);
  const complete=async()=>{calls[0].resolve({token:'d'.repeat(32)});await Promise.resolve();await Promise.resolve()};
  if(mode!=='preview')await complete();
  const submit=panel.find('确认拒绝入会邀请');
  if(mode!=='preview')assert(submit);
  if(mode==='cleared'){
   ui.clear();tick();assert.equal(timers.size,0);
   assert(!ui.admissionDraft);assert(!el('social-notice').textContent);
  }else{
   now=4000;
   if(mode==='draft')submit.onclick(); // expiry before the timer callback
   tick();
   if(mode==='preview')await complete();
   assert.match(text(),/本地答复窗口已关闭/);
   assert(!ui.admissionDraft);assert(!panel.find('核对拒绝入会邀请'));
   assert.equal(el('social-notice').textContent,mode==='both'?'收到组队邀请':'');
   if(mode==='both')assert(!el('social-party').find('accept').disabled);
   send({...view,local_answer_until_ms:9000});assert(!panel.find('核对拒绝入会邀请'));
   send({...view,status:'expired'});send(view);
   assert.match(text(),/邀请已失效/);
  }
  old.onclick();submit?.onclick();assert.equal(calls.length,1);
 }
 console.log('Party and exchange views passed: fresh appearances, revisions, confirmation, unknown, privacy and stale actions');
})().catch(e=>{console.error(e);process.exitCode=1});
