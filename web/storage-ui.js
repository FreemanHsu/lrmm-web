/* Warehouse summaries and full details remain separate server observations. */
(function(root){
'use strict';
function frozen(value){
 if(value&&typeof value==='object'){Object.values(value).forEach(frozen);Object.freeze(value)}
 return value;
}
// A bag split capability does not grant storage rights. 5917 and 5904
// are single pieces. Never infer a stack limit from the source quantity.
function supportedItem(cap,id){
 if(!Array.isArray(cap?.item_ids)||!cap.item_ids.includes(id))return false;
 const limit=cap.stack_limits?.[id];
 return id===8115?limit===999:(id===5904||id===5917)&&limit===undefined;
}
class StorageUI {
 constructor(view){
  this.v=view;this.$=id=>document.getElementById(id);this.version=0;this.clear();
  this.$('storage-list').onchange=e=>{this.selected=e.target.value;this.paint()};
  this.$('storage-open').onclick=()=>this.read('open');
  this.$('storage-quote').onclick=()=>this.read('quote');
  this.$('storage-close').onclick=()=>this.close();
  this.$('storage-buy').onclick=()=>this.preview('purchase');
  this.$('storage-confirm').onclick=()=>this.confirm();
  this.$('storage-cancel').onclick=()=>{if(!this.operationFlight){this.choice=null;this.paint()}};
  const label=document.createElement('label'),input=document.createElement('input'),error=document.createElement('p');
  label.textContent='数量 ';input.id='storage-quantity';input.type='number';input.min='1';input.step='1';
  error.id='storage-quantity-error';error.setAttribute('role','status');input.setAttribute('aria-describedby',error.id);
  label.append(input);const confirmation=this.$('storage-confirmation');confirmation.insertBefore(label,this.$('storage-confirm'));confirmation.insertBefore(error,this.$('storage-confirm'));
  this.quantityLabel=label;this.quantityInput=input;this.quantityError=error;
  input.oninput=()=>this.editQuantity(input.value);
  const goldPanel=document.createElement('div'),balance=document.createElement('p');
  goldPanel.id='storage-gold';balance.id='storage-gold-balance';goldPanel.append(balance);
  this.goldButtons={};
  for(const direction of ['deposit','withdraw']){
   const button=document.createElement('button');button.type='button';button.id=`storage-gold-${direction}`;button.textContent=direction==='deposit'?'存入金币':'取回金币';button.onclick=()=>this.previewGold(direction);goldPanel.append(button);this.goldButtons[direction]=button;
  }
  this.$('storage-content').append(goldPanel);this.goldPanel=goldPanel;this.goldBalance=balance;
  const goldLabel=document.createElement('label'),amount=document.createElement('input'),max=document.createElement('button'),goldError=document.createElement('p');
  goldLabel.textContent='金币金额 ';amount.id='storage-gold-amount';amount.type='text';amount.inputMode='numeric';amount.maxLength=10;amount.autocomplete='off';
  goldError.id='storage-gold-error';goldError.setAttribute('role','status');amount.setAttribute('aria-describedby',goldError.id);goldLabel.append(amount);
  max.id='storage-gold-max';max.type='button';max.textContent='最大';max.onclick=()=>this.maxGold();amount.oninput=()=>this.editGold(amount.value);
  for(const node of [goldLabel,max,goldError])confirmation.insertBefore(node,this.$('storage-confirm'));
  this.goldLabel=goldLabel;this.goldInput=amount;this.goldMax=max;this.goldError=goldError;
  const tabs=document.createElement('div'),pets=document.createElement('div');tabs.setAttribute('role','tablist');pets.id='storage-pets';this.tabs={};
  for(const [key,label] of [['items','物品'],['pets','宠物']]){
   const button=document.createElement('button');button.type='button';button.id=`storage-tab-${key}`;button.textContent=label;button.setAttribute('role','tab');button.onclick=()=>{this.tab=key;this.paint()};tabs.append(button);this.tabs[key]=button;
  }
  this.$('storage-content').insertBefore(tabs,this.$('storage-items'));this.$('storage-content').append(pets);this.petPanel=pets;this.paint();
 }
 itemName(item){return root.GAME_CATALOG?.items?.[item]?.name||('物品 '+item)}
 get busy(){return !!((this.operation&&!this.operation.prior_session&&['pending','unconfirmed','conflict'].includes(this.operation.status))||this.choice||this.operationFlight||this.flight||this.uncertain||this.flow?.pending||this.flow?.uncertain)}
 clear(){this.version++;this.world=null;this.flow={};this.capabilities={};this.selected=null;this.tab='items';this.petRefresh=null;this.flight=null;this.uncertain=false;this.choice=null;this.operationFlight=null;this.operation=null;this.note='靠近仓库管理员后打开仓库。';this.paint()}
 sync(state){
  const old=this.operationFlight;this.version++;this.world=state.world;this.flow=state.storage_session||{};this.capabilities=state.storage_capabilities||{};this.flight=null;this.uncertain=false;this.choice=null;
  this.note='';
  const bound=this.world?.entities?.[this.flow.npc_key];
  if(!this.supported(this.world?.entities?.[this.selected])&&!this.flow.closed&&this.supported(bound)&&bound.resource===this.flow.resource)this.selected=bound.key;
  if(old&&old.epoch!==this.v.live.epoch)this.operationFlight=null;
  const rows=[...(state.storage_operations||[]),...(state.storage_purchase_operations||[]),...(state.storage_gold_operations||[]),...(state.storage_pet_operations||[])];
  const own=old&&rows.find(r=>r.request_id===old.id&&r.epoch===old.epoch&&!r.prior_session);
  if(own){
   this.receipt(own,true);
   // This tab's completed history can coexist with another tab's current intent.
   const current=[state.storage_pet_operation,state.storage_gold_operation,state.storage_purchase_operation,state.storage_operation].find(op=>op&&!op.prior_session&&op.epoch===this.v.live.epoch&&op.status==='pending');
   if(!this.operationFlight&&current)this.receipt(current);
  }else if(!this.operationFlight){
   const latest=[state.storage_pet_operation,state.storage_gold_operation,state.storage_purchase_operation,state.storage_operation].filter(Boolean);
   const next=latest.find(op=>!op.prior_session&&op.epoch===this.v.live.epoch&&op.status==='pending')||latest.find(op=>!op.prior_session&&op.epoch===this.v.live.epoch&&['unconfirmed','conflict'].includes(op.status))||latest[0]||null;
   const terminal=['storage_gold','storage_pet'].includes(next?.kind)&&this.operation?.request_id===next.request_id&&this.operation.status!=='pending'&&!next.prior_session&&this.operation.epoch===next.epoch;
   if(!terminal){
    if(next?.kind==='storage_pet'&&!next.prior_session)this.receipt(next,true);
    else if(this.operation&&!this.operation.prior_session&&this.operation.epoch===this.v.live.epoch&&['pending','unconfirmed','conflict'].includes(this.operation.status)){
     // A snapshot without this result cannot turn a single observation into success.
     if(next)this.receipt(next);
    }else this.operation=next;
   }
  }
  this.paint();
 }
 supported(n){return !!n&&n.kind===5&&Number.isInteger(n.id)&&n.id>=0&&n.id<64&&n.key===`5:${n.id}`&&this.capabilities[n.resource]?.open===true&&this.capabilities[n.resource].map===this.world?.map}
 select(n){if(this.supported(n)){this.selected=n.key;this.paint()}}
 event(e){
  if(e.type==='phase'&&e.phase!=='online'){this.clear();return}
  if(e.epoch!==this.v.live.epoch)return;
  if(['storage_operation','storage_purchase_operation','storage_gold_operation','storage_pet_operation'].includes(e.type))this.receipt(e.operation);
  if(e.type==='storage_session'){
   const next=e.state||{};
   if(Number.isInteger(next.generation)&&Number.isInteger(this.flow.generation)&&(next.generation<this.flow.generation||next.generation===this.flow.generation&&next.session_id===this.flow.session_id&&next.state?.revision<this.flow.state?.revision))return;
   this.version++;this.flow=next;this.flight=null;this.uncertain=false;this.note=e.result?.status==='unconfirmed'?'请求结果未明，等待重新同步；不会自动重发。':'';
  }
  this.paint();
 }
 gate(){return this.v.storageGate?.()||''}
 receipt(op,fromSnapshot=false){
  if(!op||!['storage_item','storage_purchase','storage_gold','storage_pet'].includes(op.kind)||!['pending','confirmed','rejected','unconfirmed','conflict'].includes(op.status)||op.epoch!==this.v.live.epoch||op.prior_session)return;
  const flight=this.operationFlight;
  if(flight&&(op.request_id!==flight.id||op.kind!==flight.kind))return;
  if(['storage_gold','storage_pet'].includes(op.kind)){
   const body=flight?.body;
   if(flight&&(op.session_id!==body?.session_id||op.generation!==body?.generation))return;
   const outsideWindow=op.session_id!==this.flow.session_id||op.generation!==this.flow.generation||op.status==='confirmed'&&this.flow.closed;
   // Only full snapshot history can settle this exact old flight after another
   // tab reopens the warehouse. Live events keep their current-window guard.
   const refusal=op.status==='rejected'&&(op.kind==='storage_pet'?[2,3,4,5,6].includes(op.raw_result)&&op.source_observed===false&&op.destination_observed===false:[2,3,4,9].includes(op.raw_result)&&op.gold_observed===false&&op.stored_gold_observed===false);
   const history=outsideWindow&&fromSnapshot&&flight&&flight.epoch===op.epoch&&(op.status==='confirmed'||refusal);
   // A fresh tab can show the authoritative completed receipt from an earlier
   // warehouse opening. It must never displace an unresolved local operation.
   const restored=op.kind==='storage_pet'&&outsideWindow&&fromSnapshot&&!flight&&!this.operation&&
    (op.status==='confirmed'||refusal)&&Number.isInteger(op.generation)&&op.generation<this.flow.generation&&
    op.npc_key===this.flow.npc_key&&op.npc_resource===this.flow.resource;
   if(outsideWindow&&!history&&!restored)return;
   if(history&&(op.revision!==body.revision||op.npc_key!==flight.npc_key||op.npc_resource!==flight.npc_resource))return;
   if(op.kind==='storage_gold'&&body&&(op.direction!==body.direction||op.amount!==body.amount||op.gold_before!==body.expected_gold||op.stored_gold_before!==body.expected_stored_gold))return;
   if(op.kind==='storage_pet'){
    if(op.npc_key!==(history?flight.npc_key:this.flow.npc_key)||op.npc_resource!==(history?flight.npc_resource:this.flow.resource)||!Number.isInteger(op.revision)||!['deposit','withdraw'].includes(op.direction))return;
    if(body&&(op.revision!==body.revision||op.direction!==body.direction||op.source_slot!==body.source_slot||op.expected_source_record_hex!==body.expected_source.record_hex))return;
    if(op.status==='confirmed'&&(op.source_observed!==true||op.destination_observed!==true))return;
   }
   if(op.kind==='storage_gold'&&op.status==='confirmed'&&(op.gold_observed!==true||op.stored_gold_observed!==true||op.transfer_possible!==true))return;
  }
  if(!flight&&this.operation&&op.request_id!==this.operation.request_id){
   if(op.status!=='pending')return;
   if(!this.operation.prior_session&&['pending','unconfirmed','conflict'].includes(this.operation.status)){
    this.choice=null;
    if(!this.uncertain){this.uncertain=true;this.note='操作记录不一致，正在重新同步；不会重发。';Promise.resolve().then(()=>this.v.live.refresh()).catch(()=>{})}
    return;
   }
  }
  if(this.operation?.request_id===op.request_id&&this.operation.status!=='pending')return;
  this.operation=structuredClone(op);
  if(op.kind==='storage_pet'&&op.status==='confirmed')this.petRefresh={session_id:op.session_id,generation:op.generation,revision:op.revision};
  if(op.status!=='pending')this.note='';
  if(flight){flight.observed=true;if(op.status!=='pending')this.operationFlight=null}
  this.choice=null;
 }
 invalidateChoice(){if(this.choice){this.choice=null;this.note='仓库或资产已变化，请重新选择。'}}
 context(kind=this.choice?.kind){
  const f=this.flow,w=this.world,base={epoch:this.v.live.epoch,connection_generation:this.v.live.generation,map:w?.map,npc:w?.entities?.[f.npc_key],session_id:f.session_id,generation:f.generation,closed:f.closed,uncertain:f.uncertain,pending:f.pending,state:f.state,pocket:w?.inventory?.pocket,capabilities:this.capabilities};
  if(!['gold','pet'].includes(kind))return base;
  // Active-pet HP/MP and other natural stat notifications are not asset ownership changes.
  const pets=Object.fromEntries(Object.entries(w?.pets||{}).map(([key,p])=>[key,p.storage===0?Object.fromEntries(['storage','slot','generation','variant','resource','name','level','equipment_slots'].map(k=>[k,p[k]])):p]));
  return {...base,player:{entity_id:w?.player?.entity_id,gold:w?.player?.gold,level:w?.player?.level},inventory:w?.inventory,pets,pets_complete:w?.pets_snapshot_complete,skills:w?.skills,skills_complete:w?.skills_snapshot_complete,skill_points:w?.skill_points,quests:w?.quests,quests_complete:w?.quests_snapshot_complete};
 }
 petName(row){return row?.name||('宠物 '+row?.resource)}
 petRecord(row,storage,slot){
  const hex=row?.record_hex;
  if(typeof hex!=='string'||!/^[0-9a-f]{240}$/.test(hex)||row.storage!==storage||row.slot!==slot)return false;
  const bytes=hex.match(/../g).map(n=>parseInt(n,16));
  return bytes[0]===storage&&bytes[1]===slot&&bytes[2]+256*bytes[3]===row.resource&&bytes[101]===0&&bytes.slice(102).every(n=>n===0)&&row.equipment_slots===0&&['equipment_items','equipment_durations'].every(k=>Array.isArray(row[k])&&row[k].length===3&&row[k].every(n=>n===0));
 }
 petVitals(row){
  const stats=row.stats;
  if(!Array.isArray(stats)||stats.length<14||!stats.slice(10,14).every(x=>Number.isInteger(x)&&x>=0))return '数值待同步';
  const state=row.variant===1?'核心 · ':'';
  return state+'HP '+stats[10]+'/'+stats[12]+' · MP '+stats[11]+'/'+stats[13];
 }
 petCandidate(direction,slot){
  const f=this.flow,s=f.state,c=s?.catalog,w=this.world,n=w?.entities?.[f.npc_key],cap=this.capabilities[n?.resource];
  if(!['deposit','withdraw'].includes(direction)||!Number.isInteger(slot)||slot<0||slot>=(direction==='deposit'?20:60)||!this.v.live.ready||!w||f.closed||f.pending||f.uncertain||!s?.complete||s.epoch!==this.v.live.epoch||!this.supported(n)||n.resource!==f.resource||cap?.pet_transfer!==true||!Array.isArray(cap.pet_ids)||c?.unowned!==0||!Number.isInteger(c.pet_capacity)||c.pet_capacity<1||c.pet_capacity>60||!c.pets)return null;
  if(!w.inventory?.pocket||!w.inventory?.equipment||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true||w.quests_snapshot_complete!==true||!Number.isSafeInteger(w.skill_points)||w.skill_points<0||!w.pets||!w.skills||!w.quests||!Number.isInteger(w.player?.gold))return null;
  if(this.petRefresh?.session_id===f.session_id&&this.petRefresh.generation===f.generation&&s.revision<=this.petRefresh.revision)return null;
  const row=direction==='deposit'?w.pets[`1:${slot}`]:s.pet_details?.[slot];
  if(!row||!cap.pet_ids.includes(row.resource)||!this.petRecord(row,direction==='deposit'?1:2,slot))return null;
  let expected_source;
  if(direction==='deposit'){
   if(!Number.isSafeInteger(row.generation)||row.generation<1||!Number.isSafeInteger(row.projection_revision)||row.projection_revision<0||row.origin?.storage!==1||row.origin.slot!==slot||row.origin.record_hex!==row.record_hex||Object.keys(c.pets).length>=c.pet_capacity)return null;
   expected_source={record_hex:row.record_hex,generation:row.generation,projection_revision:row.projection_revision};
  }else{
   const summary=c.pets[slot];
   if(!summary||!['slot','resource','name_hex','level','sex','variant'].every(k=>row[k]===summary[k])||row.record91!==summary.raw52||typeof row.raw_hash!=='string'||!/^[0-9a-f]{64}$/.test(row.raw_hash)||Object.values(w.pets).filter(p=>p.storage===1).length>=20)return null;
   expected_source={record_hex:row.record_hex,raw_hash:row.raw_hash};
  }
  return frozen(structuredClone({epoch:this.v.live.epoch,session_id:f.session_id,generation:f.generation,revision:s.revision,direction,source_slot:slot,expected_source}));
 }
 previewPet(direction,slot){
  if(this.busy||this.gate())return;
  const body=this.petCandidate(direction,slot);if(!body)return;
  const row=direction==='deposit'?this.world.pets[`1:${slot}`]:this.flow.state.pet_details[slot];
  this.choice={kind:'pet',slot,body,label:this.petName(row)+'（'+(direction==='deposit'?'口袋':'仓库')+'槽 '+slot+' · Lv.'+row.level+' · '+this.petVitals(row)+'）',context:frozen(structuredClone(this.context('pet'))),error:''};this.paint();
 }
 async petDetail(slot){
  const f=this.flow,s=f.state,row=s?.catalog?.pets?.[slot];
  if(!this.v.live.ready||this.busy||this.gate()||f.closed||f.uncertain||!s?.complete||s.epoch!==this.v.live.epoch||!row||!this.supported(this.world?.entities?.[f.npc_key]))return;
  await this.request('pet_detail',{request_id:crypto.randomUUID(),session_id:f.session_id,generation:f.generation,revision:s.revision,slot:row.slot,expected:structuredClone(row)});
 }
 paintPets(visible,blocked){
  if(!this.petPanel)return;
  const pets=this.tab==='pets',s=this.flow.state,c=s?.catalog;
  for(const [key,button] of Object.entries(this.tabs))button.setAttribute('aria-selected',String(this.tab===key));
  this.$('storage-items').hidden=this.$('storage-deposit').hidden=pets;this.petPanel.hidden=!visible||!pets;
  const deposit=document.createElement('div'),stored=document.createElement('div');deposit.id='storage-pet-deposit';stored.id='storage-pet-stored';
  let container=deposit;const heading=text=>{const p=document.createElement('p');p.textContent=text;container.append(p)};
  heading('口袋宠物（20 格）');
  const pocket=Object.values(this.world?.pets||{}).filter(p=>p.storage===1).sort((a,b)=>a.slot-b.slot);
  const line=(row,direction)=>{
   const div=document.createElement('div'),label=document.createElement('span'),button=document.createElement('button'),body=this.petCandidate(direction,row.slot);
   label.textContent=`${direction==='deposit'?'口袋':'仓库'}槽 ${row.slot} · ${this.petName(row)} · 等级 ${row.level} `;div.append(label);
   if(direction==='withdraw'){
    const detail=document.createElement('button');detail.type='button';detail.textContent=s.pet_details?.[row.slot]?'刷新详情':'查看详情';detail.disabled=blocked;detail.setAttribute('data-slot',String(row.slot));detail.setAttribute('data-action','pet-detail');detail.onclick=()=>this.petDetail(row.slot);div.append(detail);
   }
   button.type='button';button.textContent=direction==='deposit'?'存入一只':'取回一只';button.disabled=blocked||!body;button.setAttribute('data-slot',String(row.slot));button.setAttribute('data-action',`pet-${direction}`);button.onclick=()=>this.previewPet(direction,row.slot);div.append(button);
   if(!body){const reason=document.createElement('span'),cap=this.capabilities[this.flow.resource];reason.textContent=cap?.pet_transfer!==true?' 宠物存取尚未开放。':!cap.pet_ids?.includes(row.resource)?' 该宠物暂不支持存取。':direction==='withdraw'&&!s?.pet_details?.[row.slot]?' 请先读取详情。':' 当前记录、装备或容量条件不支持存取，请读取当前状态。';div.append(reason)}
   if(direction==='deposit'||s.pet_details?.[row.slot]){const detail=direction==='deposit'?row:s.pet_details[row.slot],text=document.createElement('span');text.textContent=` 详情已同步 · 装备槽 ${detail.equipment_slots} · ${this.petVitals(detail)} · 协同 ${detail.synergy}`;div.append(text)}
   container.append(div);
  };
  for(const row of pocket)line(row,'deposit');if(!pocket.length)heading('口袋中没有宠物。');
  container=stored;heading(s?.complete?`仓库宠物（已用 ${Object.keys(c?.pets||{}).length} / ${c?.pet_capacity}）`:'请重新打开仓库读取当前宠物目录。');
  if(s?.complete)for(const row of Object.values(c?.pets||{}).sort((a,b)=>a.slot-b.slot))line(row,'withdraw');
  this.petPanel.replaceChildren(deposit,stored);
 }
 goldCandidate(direction,amount=1){
  const f=this.flow,s=f.state,c=s?.catalog,w=this.world,n=w?.entities?.[f.npc_key],cap=this.capabilities[n?.resource],max=4200000000;
  if(!['deposit','withdraw'].includes(direction)||!this.v.live.ready||f.closed||f.uncertain||f.pending||!s?.complete||!this.supported(n)||n.resource!==f.resource||cap?.gold!==true||cap.max_gold!==max||c.unowned!==0||!Number.isInteger(c.item_capacity)||c.item_capacity<1||c.item_capacity>60)return null;
  if(!w.inventory?.pocket||!w.inventory?.equipment||w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true)return null;
  if(!Number.isInteger(amount)||amount<1||amount>max||![w.player?.gold,c.stored_gold].every(value=>Number.isInteger(value)&&value>=0&&value<=max))return null;
  return frozen({epoch:this.v.live.epoch,session_id:f.session_id,generation:f.generation,revision:s.revision,direction,amount,expected_gold:w.player.gold,expected_stored_gold:c.stored_gold});
 }
 previewGold(direction){
  if(this.busy||this.gate())return;
  const body=this.goldCandidate(direction);if(!body)return;
  this.choice={kind:'gold',body,context:frozen(structuredClone(this.context('gold'))),amountText:'',error:'请输入 1 至 4200000000 的整数金额。'};this.paint();
 }
 editGold(value){
  const choice=this.choice;if(choice?.kind!=='gold'||this.operationFlight)return;
  if(JSON.stringify(choice.context)!==JSON.stringify(this.context())){this.invalidateChoice();this.paint();return}
  choice.amountText=value;
  const amount=/^[0-9]{1,10}$/.test(value)?Number(value):NaN,body=this.goldCandidate(choice.body.direction,amount);
  choice.error=body?'':'请输入 1 至 4200000000 的整数金额。';if(body)choice.body=body;this.paint();
 }
 maxGold(){const c=this.choice;if(c?.kind==='gold')this.editGold(String(c.body.direction==='deposit'?c.body.expected_gold:c.body.expected_stored_gold))}
 candidate(kind,slot,quantity=1){
  const f=this.flow,s=f.state,c=s?.catalog,w=this.world;
  if(!this.v.live.ready||f.closed||f.uncertain||f.pending||!s?.complete||!w)return null;
  const n=w.entities?.[f.npc_key];if(!this.supported(n)||n.resource!==f.resource)return null;
  const common={epoch:this.v.live.epoch,session_id:f.session_id,generation:f.generation,revision:s.revision};
  if(kind==='purchase'){
   const q=f.quote,prices=[1000,20000,100000,500000,2500000],caps=[0,20,30,40,50];
   if(!q||!Number.isInteger(q.current_state)||q.current_state<0||q.current_state>4||q.price!==prices[q.current_state]||c.item_capacity!==caps[q.current_state]||c.pet_capacity!==caps[q.current_state]||c.unowned!==(q.current_state===0?1:0)||!Number.isInteger(w.player?.gold)||w.player.gold<q.price)return null;
   return frozen(structuredClone({...common,expected_quote:q,expected_gold:w.player.gold}));
  }
  if(!['deposit','withdraw'].includes(kind)||c.unowned||!Number.isInteger(c.item_capacity)||c.item_capacity<1||c.item_capacity>60)return null;
  if(Object.keys(c.items).some(k=>{const r=s.item_details?.[k],a=c.items[k];return !r||r.slot!==a.slot||r.item!==a.item||r.count!==a.count}))return null;
  const pocket=w.inventory?.pocket||{},stored=s.item_details||{},source=(kind==='deposit'?pocket:stored)[slot],dest=kind==='deposit'?stored:pocket,limit=kind==='deposit'?c.item_capacity:80;
  if(Object.keys(stored).length!==Object.keys(c.items).length)return null;
  const cap=this.capabilities[n.resource],stackLimit=cap?.stack_limits?.[source?.item];
  const ordinary=r=>Number.isInteger(r.count)&&r.count>=1&&r.count<=65535&&['option','option_level','duration','synergy','synergy_level'].every(k=>r[k]===0);
  if(!Number.isInteger(slot)||slot<0||slot>=(kind==='deposit'?80:c.item_capacity)||!source||source.slot!==slot||!supportedItem(cap,source.item)||!ordinary(source)||!Number.isInteger(quantity)||quantity<1||quantity>source.count)return null;
  const slots=Array.from({length:limit},(_,i)=>i),empty=slots.find(i=>!dest[i]),same=Object.values(dest).filter(r=>r.item===source.item);
  let targetSlot=empty;
  if(stackLimit===undefined){
   if(source.count!==1||quantity!==1||same.length)return null;
  }else{
   if(!Number.isInteger(stackLimit)||stackLimit<1||stackLimit>65535||source.count>stackLimit||same.some(r=>!ordinary(r)||r.count>stackLimit))return null;
   if(kind==='withdraw'&&empty===undefined)return null;
   targetSlot=slots.find(i=>dest[i]?.item===source.item&&dest[i].count+quantity<=stackLimit)??empty;
  }
  if(targetSlot===undefined)return null;
  return frozen(structuredClone({...common,direction:kind,source_slot:source.slot,quantity,expected_source:source}));
 }
 preview(kind,slot){
  if(this.busy||this.gate())return;
  const body=this.candidate(kind,slot);if(!body)return;
  this.choice={kind,slot,body,context:frozen(structuredClone(this.context())),quantityText:'1',error:''};this.paint();
 }
 editQuantity(value){
  const choice=this.choice;if(!choice||['purchase','gold','pet'].includes(choice.kind)||this.operationFlight)return;
  if(JSON.stringify(choice.context)!==JSON.stringify(this.context())){this.invalidateChoice();this.paint();return}
  choice.quantityText=value;
  const quantity=/^[0-9]+$/.test(value)?Number(value):NaN,max=choice.body.expected_source.count;
  choice.error=!Number.isInteger(quantity)||quantity<1||quantity>max?`请输入 1 至 ${max} 的整数数量。`:'';
  if(!choice.error){
   const candidate=this.candidate(choice.kind,choice.slot,quantity);
   if(candidate)choice.body=candidate;
   else choice.error='目的地无法容纳本次数量，请减少数量或取消。';
  }
  this.paint();
 }
 async confirm(){
  const choice=this.choice;if(!choice||choice.error||this.operationFlight||this.gate())return;
  const current=choice.kind==='pet'?this.petCandidate(choice.body.direction,choice.slot):choice.kind==='gold'?this.goldCandidate(choice.body.direction,choice.body.amount):this.candidate(choice.kind,choice.slot,choice.body.quantity);
  if(!current||JSON.stringify(current)!==JSON.stringify(choice.body)||JSON.stringify(this.context())!==JSON.stringify(choice.context)){this.invalidateChoice();this.paint();return}
  const id=crypto.randomUUID(),kind=choice.kind==='pet'?'storage_pet':choice.kind==='gold'?'storage_gold':choice.kind==='purchase'?'storage_purchase':'storage_item',flight={id,kind,epoch:this.v.live.epoch,connection_generation:this.v.live.generation,observed:false,body:current,npc_key:this.flow.npc_key,npc_resource:this.flow.resource};
  this.operationFlight=flight;this.choice=null;this.note='正在等待服务器操作结果。';this.paint();
  try{await this.v.live.post('/api/storage/'+(choice.kind==='pet'?'pet':choice.kind==='gold'?'gold':choice.kind==='purchase'?'purchase':'item'),{...current,request_id:id})}
  catch(error){
   if(this.operationFlight!==flight||this.v.live.epoch!==flight.epoch||this.v.live.generation!==flight.connection_generation)return;
   if(this.flow.session_id!==flight.body.session_id||this.flow.generation!==flight.body.generation)return;
   if(error.serverRejected&&!flight.observed){this.operationFlight=null;this.note=error.message}
   else{this.note='操作结果未明，正在读取权威状态；不会重发。';try{await this.v.live.refresh()}catch(_){}}
  }finally{this.paint()}
 }
 async request(action,body){
  const epoch=this.v.live.epoch,version=this.version,token={};this.flight=token;this.note='正在等待服务器。';this.paint();
  let release=false;
  try{const result=await this.v.live.post('/api/storage/'+action,{epoch,...body});release=result?.closed===true||result?.status&&result.status!=='pending'}
  catch(error){
   if(epoch!==this.v.live.epoch||version!==this.version||this.flight!==token)return;
   release=!!error.serverRejected;this.note=error.message;
   if(!error.serverRejected){this.uncertain=true;this.note='请求结果未明，正在读取当前状态；不会自动重发。';try{await this.v.live.refresh()}catch(_){}}
  }finally{if(this.flight===token){if(release)this.flight=null;this.paint()}}
 }
 async read(action){
  if(!this.v.live.ready||this.busy)return;
  const gate=this.gate();if(gate){this.note=gate;this.paint();return}
  const n=this.world?.entities?.[this.selected];if(!this.supported(n))return;
  await this.request(action,{request_id:crypto.randomUUID(),npc_key:n.key,expected_resource:n.resource});
 }
 async detail(slot){
  const f=this.flow,s=f.state,row=s?.catalog?.items?.[slot];
  if(!this.v.live.ready||this.busy||f.closed||!s?.complete||!row)return;
  const gate=this.gate();if(gate){this.note=gate;this.paint();return}
  await this.request('detail',{request_id:crypto.randomUUID(),session_id:f.session_id,generation:f.generation,revision:s.revision,slot:row.slot,expected:{item:row.item,count:row.count}});
 }
 async close(){
  if(!this.v.live.ready||!this.flow.session_id||this.flow.closed)return;
  await this.request('close',{session_id:this.flow.session_id});
 }
 paint(){
  const $=this.$;if(!$||!$('storage-list'))return;
  if(this.choice&&JSON.stringify(this.choice.context)!==JSON.stringify(this.context()))this.invalidateChoice();
  const npcs=Object.values(this.world?.entities||{}).filter(n=>this.supported(n)).sort((a,b)=>a.id-b.id);
  const labels=npcs.map(n=>`${root.NPC_ASSETS?.[`npc:${n.resource}`]?.name||'仓库管理员'}（${n.cell.join(',')}）`);
  const signature=JSON.stringify(npcs.map((n,i)=>[n.key,n.resource,n.cell,labels[i]]));
  if(signature!==this.listSignature){this.listSignature=signature;$('storage-list').replaceChildren(new Option('请选择仓库管理员…',''),...npcs.map((n,i)=>new Option(labels[i],n.key)))}
  if(!npcs.some(n=>n.key===this.selected))this.selected=null;$('storage-list').value=this.selected||'';
  const ready=!!this.world&&this.v.live.ready,blocked=!ready||this.busy||!!this.gate();
  $('storage-list').disabled=this.busy;
  $('storage-open').disabled=blocked||!this.selected;$('storage-quote').disabled=blocked||!this.selected;
  const f=this.flow,s=f.state,c=s?.catalog,visible=ready&&!f.closed;
  $('storage-close').disabled=!visible||!f.session_id;
  $('storage-content').hidden=!visible;
  $('storage-content').setAttribute('data-synced',String(visible&&s?.complete===true&&!blocked));
  $('storage-status').textContent=f.uncertain||this.uncertain?'仓库状态未明，等待重新同步；不会自动重发。':f.pending?'正在等待服务器仓库回复。':this.note||(!f.closed&&s?.complete?'仓库目录已同步。':'仓库窗口已关闭。');
  $('storage-summary').textContent=!visible?'':s?.complete?(c.unowned?'尚未开通仓库。':`物品容量 ${c.item_capacity}，已用 ${Object.keys(c.items).length}；宠物容量 ${c.pet_capacity}。`):'尚未读取完整目录。';
  if(this.goldPanel){
   this.goldPanel.hidden=!visible;
   this.goldBalance.textContent=`携带金币：${Number.isInteger(this.world?.player?.gold)?this.world.player.gold:'未同步'} GP；仓库金币：${s?.complete&&Number.isInteger(c.stored_gold)?c.stored_gold:'未同步'} GP`;
   for(const direction of ['deposit','withdraw'])this.goldButtons[direction].disabled=blocked||!this.goldCandidate(direction);
  }
  this.paintPets(visible,blocked);
  const quoted=visible&&f.quote,gold=this.world?.player?.gold;
  const shortfall=quoted&&Number.isInteger(gold)&&gold<f.quote.price?`；当前金币不足，尚缺 ${f.quote.price-gold} GP`:'';
  $('storage-price').textContent=quoted?`服务器报价：${f.quote.price} GP${shortfall}`:'';
  const rows=visible&&s?.complete?Object.values(c.items).sort((a,b)=>a.slot-b.slot):[];
  const nodes=rows.map(row=>{
   const line=document.createElement('div'),button=document.createElement('button'),detail=s.item_details?.[row.slot];
   button.type='button';button.textContent=`槽 ${row.slot} · ${this.itemName(row.item)} × ${row.count}${detail?' · 详情已同步':' · 查看详情'}`;button.disabled=blocked;button.onclick=()=>this.detail(row.slot);line.append(button);
   if(detail){const text=document.createElement('span');text.textContent=` 附加 ${detail.option}/${detail.option_level}，协同 ${detail.synergy}/${detail.synergy_level}，时效 ${detail.duration}`;line.append(text)}
   return line;
  });$('storage-items').replaceChildren(...nodes);
  for(let i=0;i<nodes.length;i++){
   const row=rows[i],button=document.createElement('button');button.type='button';button.textContent='取回';button.disabled=blocked||!this.candidate('withdraw',row.slot);button.onclick=()=>this.preview('withdraw',row.slot);nodes[i].append(button);
  }
  const deposit=Object.values(this.world?.inventory?.pocket||{}).filter(r=>this.candidate('deposit',r.slot)).map(row=>{
   const button=document.createElement('button');button.type='button';button.textContent=`存入 ${this.itemName(row.item)}（背包槽 ${row.slot}）`;button.disabled=blocked;button.onclick=()=>this.preview('deposit',row.slot);return button;
  });
  if(visible&&s?.complete&&!c.unowned&&!deposit.length&&!blocked){
   const hint=document.createElement('p');
   const unread=rows.some(row=>!s.item_details?.[row.slot]);
   const cap=this.capabilities[f.resource],ids=cap?.item_ids;
   const names=Array.isArray(ids)?ids.filter(id=>supportedItem(cap,id)).map(id=>this.itemName(id)).join('、'):'';
   hint.textContent=unread?'请先查看仓库中每件物品的详情，再选择存取。':
    (rows.length?'':'物品仓库为空。')+'当前没有可存入的物品。'+(names?'可存的普通物品包括'+names+'，还需满足数量与容量条件。':'');
   deposit.push(hint);
  }
  $('storage-deposit').replaceChildren(...deposit);
  $('storage-buy').disabled=blocked||!this.candidate('purchase');
  $('storage-confirmation').hidden=!this.choice;
  $('storage-confirm-text').textContent=this.choice?(this.choice.kind==='pet'?`确认${this.choice.body.direction==='deposit'?'存入':'取回'}一只 ${this.choice.label}？`:this.choice.kind==='gold'?(this.choice.error?'请填写金币存取金额。':`确认${this.choice.body.direction==='deposit'?'存入':'取回'} ${this.choice.body.amount} GP？`):this.choice.kind==='purchase'?`确认支付 ${this.choice.body.expected_quote.price} GP 开通／扩容仓库？`:(this.choice.error?'请填写可用的存取数量。':`确认${this.choice.kind==='deposit'?'存入':'取回'} ${this.choice.body.quantity} 件${this.itemName(this.choice.body.expected_source.item)}？`)):'';
  if(this.quantityInput){
   const itemChoice=this.choice&&!['purchase','gold','pet'].includes(this.choice.kind);
   this.quantityLabel.hidden=!itemChoice;this.quantityError.hidden=!itemChoice;
   this.quantityInput.disabled=!itemChoice||!!this.operationFlight;
   this.quantityInput.value=itemChoice?this.choice.quantityText:'';this.quantityInput.max=itemChoice?String(this.choice.body.expected_source.count):'';
   this.quantityInput.setAttribute('aria-invalid',String(!!this.choice?.error));this.quantityError.textContent=this.choice?.error||'';
  }
  if(this.goldInput){
   const choice=this.choice?.kind==='gold'?this.choice:null,b=choice?.body;
   this.goldLabel.hidden=this.goldMax.hidden=this.goldError.hidden=!choice;this.goldInput.disabled=this.goldMax.disabled=!choice||!!this.operationFlight;
   this.goldInput.value=choice?.amountText||'';this.goldInput.setAttribute('aria-invalid',String(!!choice?.error));
   const source=b&&(b.direction==='deposit'?b.expected_gold:b.expected_stored_gold),dest=b&&(b.direction==='deposit'?b.expected_stored_gold:b.expected_gold);
   this.goldError.textContent=choice?.error||(choice&&b.amount>4200000000-dest?`${b.direction==='deposit'?'仓库':'携带'}金币将超过 4200000000 GP 上限。`:choice&&b.amount>source?`${b.direction==='deposit'?'携带':'仓库'}金币不足。`:'');
  }
  $('storage-confirm').disabled=!this.choice||!!this.choice.error||!!this.operationFlight||!!this.gate();$('storage-cancel').disabled=!!this.operationFlight;
  const op=this.operation;
  const capacityRead=op?.kind==='storage_purchase'&&!op.prior_session&&op.epoch===this.v.live.epoch&&s?.epoch===op.epoch&&s.complete&&f.npc_key===op.npc_key&&f.resource===op.npc_resource&&c.item_capacity>op.catalog_before?.item_capacity&&c.pet_capacity>op.catalog_before?.pet_capacity;
  const petDirectoryRead=op?.kind==='storage_pet'&&!op.prior_session&&op.epoch===this.v.live.epoch&&s?.epoch===op.epoch&&s.complete&&!f.closed&&f.npc_key===op.npc_key&&f.resource===op.npc_resource&&(f.generation>op.generation||f.session_id===op.session_id&&f.generation===op.generation&&s.revision>op.revision);
  const petRefusal=op?.kind==='storage_pet'?({2:'仓库尚未开通。',3:'仓库宠物容量已满。',4:'口袋宠物已满。',5:'该宠物不能存入仓库。',6:'当前状态或仓库内部条件不允许本次操作。'}[op.raw_result]):null;
  const goldRefusal=op?.kind==='storage_gold'?({2:'服务器拒绝本次操作：仓库尚未开通。',3:'仓库已经满了，不能再存放更多的物品（仓库金币将超过上限）。',4:'物品栏已满，不能再携带更多物品（携带金币将超过上限）。',9:`游戏币不足，请携带足够的游戏币（${op.direction==='withdraw'?'仓库':'携带'}金币不足）。`}[op.raw_result]||'服务器拒绝本次金币操作。'):null;
  $('storage-operation-status').textContent=(op?.prior_session?'上次操作记录：':'')+(this.operationFlight?'等待服务器结果；不会重复发送。':op?({pending:'等待服务器结果。',confirmed:op.kind==='storage_pet'?(petDirectoryRead?'宠物存取已确认；当前仓库目录已同步。':'宠物存取已确认，请重新打开仓库读取当前状态。'):op.kind==='storage_gold'?'金币存取已确认。':op.kind==='storage_purchase'?(capacityRead?'开通／扩容扣款已确认；当前容量已同步。':'开通／扩容扣款已确认，请重新打开仓库读取新容量。'):'仓库与背包变更已确认。',rejected:(petRefusal?`服务器拒绝（${op.raw_result}）：${petRefusal}`:null)||goldRefusal||'服务器拒绝本次操作。',unconfirmed:'操作结果未明，请重新进入后核对资产；不会重发。',conflict:'资产结果不一致，正在重新同步；不会重发。'}[op.status]||''):'');
 }
}
root.StorageUI=StorageUI;
})(window);
