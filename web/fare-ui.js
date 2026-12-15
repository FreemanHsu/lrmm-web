/* Monas, city travel only. Only the gateway may charge, move or attest arrival. */
(function(root){
'use strict';
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const exact=(x,fields)=>object(x)&&Object.keys(x).length===fields.length&&fields.every(k=>Object.hasOwn(x,k));
const copy=x=>JSON.parse(JSON.stringify(x));
const number=(n,min=0,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(n)&&n>=min&&n<=max;
const gp=n=>number(n,0,0xffffffff);
const id=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
const zero=['option','option_level','duration','synergy','synergy_level'];
const ring=(r,slot)=>exact(r,['slot','item','count',...zero])&&r.slot===slot&&r.item===170&&r.count===1&&zero.every(k=>r[k]===0);
const fields=['epoch','entry_generation','npc_key','resource','revision','choice','gold','ring_slot','ring','price','destination','layer'];
const routes=new Map([
 [281,{from:'111',to:'057',x:133,y:89}],
 [229,{from:'057',to:'067',x:162,y:96,options:['贝赫鲁','黑尔斯波','米格瑞塔','鲁狄斯','PK场','伊斯拉布湿地']}],
 [230,{from:'059',to:'067',x:91,y:153,options:['贝赫鲁','黑尔斯波','马吉利塔','鲁狄斯','PK场','罗林克斯平原']}],
 [231,{from:'060',to:'067',x:75,y:74,options:['马吉利塔','黑尔斯波','米格瑞塔','鲁狄斯','PK场','马吉利塔西海岸']}],
 [232,{from:'063',to:'067',x:130,y:64,options:['贝赫鲁','马吉利塔','米格瑞塔','鲁狄斯','PK场','巴尔干入口']}],
 [233,{from:'067',to:'057',x:93,y:169,options:['贝赫鲁','黑尔斯波','米格瑞塔','马吉利塔','PK场','罗林克斯平原']}]
]);
const towns={'111':'布迈','057':'马吉利塔','059':'米格瑞塔','060':'贝赫鲁','063':'黑尔斯波','067':'鲁狄斯'};
function destination(resource,choice){
 const r=routes.get(resource);
 if(choice===5)return r?.to;
 if(!r?.options||!number(choice,2,4))return;
 return Object.keys(towns).find(z=>towns[z]===r.options[choice-2]);
}
const townFields=[...fields,'speaker_generation','menu_id'];
const candidate=c=>routes.has(c?.resource)&&(c.resource===281?exact(c,fields):
 exact(c,townFields)&&number(c.speaker_generation,1)&&id(c.menu_id))&&number(c.epoch,1)&&number(c.entry_generation,1)&&
 typeof c.npc_key==='string'&&/^5:(?:[0-9]|[1-5][0-9]|6[0-3])$/.test(c.npc_key)&&
 number(c.revision,1)&&number(c.choice,2,5)&&c.price===500&&gp(c.gold)&&c.gold>=500&&
 number(c.ring_slot,0,79)&&ring(c.ring,c.ring_slot)&&typeof c.destination==='string'&&c.destination===destination(c.resource,c.choice)&&c.layer===253;
const same=(a,b)=>candidate(a)&&candidate(b)&&townFields.every(k=>k==='ring'||a[k]===b[k]);
function menu(d){
 const route=routes.get(d?.resource);
 if(!object(d)||!route||!number(d.npc,0,63)||!number(d.revision,1)||!id(d.request_id)||
    d.text_encoding_valid!==true||typeof d.text!=='string'||!Array.isArray(d.options)||d.options.length>254||
    !d.options.every(o=>object(o)&&number(o.id,1,65535)&&o.text_encoding_valid===true&&typeof o.text==='string'&&o.text.trim())||
    new Set(d.options.map(o=>o.id)).size!==d.options.length||
    !d.options.some(o=>o.id===5&&o.text==='传送至 '+towns[route.to])||
    route.options&&(d.options.length!==6||!d.options.every((o,i)=>o.id===i+2&&o.text==='传送至 '+route.options[i]))||
    !Array.isArray(d.items)||d.items.length!==d.options.length+1||d.items[0]?.id!==0||d.items[0].text!==d.text||
    d.items[0].text_encoding_valid!==true||!d.options.every((o,i)=>d.items[i+1]?.id===o.id&&
     d.items[i+1].text===o.text&&d.items[i+1].text_encoding_valid===true))return null;
 return JSON.stringify([d.request_id,d.resource,d.npc,d.revision,d.text,d.options.map(o=>[o.id,o.text])]);
}
const receipts=['request_id','epoch','status','before_gold','after_gold','landed','charged','ring_unchanged'];
const refused=s=>s==='rejected'||s==='cancelled';
const done=s=>s==='confirmed'||refused(s);
function receipt(o){
 const city=routes.get(o?.resource)?.options;
 const schema=city?[...receipts,'resource']:receipts;
 if(city&&Object.hasOwn(o,'choice')){
  if(!number(o.choice,2,4))return false;
  schema.push('choice');
 }
 if(!exact(o,schema)||!id(o.request_id)||!number(o.epoch,1)||!gp(o.before_gold)||o.before_gold<500||
    !(o.after_gold===null||gp(o.after_gold))||!['landed','charged','ring_unchanged'].every(k=>typeof o[k]==='boolean'))return false;
 if(o.status==='confirmed')return o.landed&&o.charged&&o.ring_unchanged&&o.after_gold!==null&&o.before_gold-o.after_gold===500;
 if(refused(o.status))return !o.landed&&!o.charged&&(o.after_gold===null||o.after_gold===o.before_gold);
 return ['pending','transitioning','unconfirmed','conflict'].includes(o.status);
}
const FROZEN='收费旅行已冻结。请核对落地、金币和传送戒指，结果未确认时不会自动重试。';
function unavailable(world){
 const gold=world?.player?.gold,pocket=world?.inventory?.pocket;
 if(gp(gold)&&gold<500)return '当前余额 '+gold+' GP，不足 500 GP。';
 if(object(pocket)){
  const slots=Object.entries(pocket).filter(([,v])=>v?.item===170);
  if(slots.length!==1||!ring(slots[0][1],Number(slots[0][0])))return '请核对背包，需要一件普通传送戒指。';
 }
 return '未取得本次报价，请核对当前位置和对话。';
}
class FareUI {
 constructor(view){
  this.v=view;this.live=view.live;
  const $=view.$||(key=>document.getElementById(key));
  this.nodes=Object.fromEntries(['panel','details','confirm','cancel','status'].map(k=>[k,$('fare-'+k)]));
  this.nodes.confirm.onclick=()=>this.confirm();
  this.nodes.cancel.onclick=()=>this.cancel();
  this.operation=null;this.lock=null;this.invalid=false;this.sent=new Set();
  this.stream=null;this.eventId=0;this.reset();this.paint();
 }
 get busy(){return !!(this.draft||this.lock||this.invalid)}
 reset(){
  this.world=null;this.flow=null;this.draft=null;this.offer=null;this.note='';
 }
 clear(){
  // An interrupted handoff must not silently release a possible payment.
  if(done(this.operation?.status))this.operation=null;
  this.reset();this.changed();
 }
 gate(){
  const l=this.live;
  return this.snapshotReady&&l.ready===true&&typeof this.v.fareGate==='function'&&this.v.fareGate()===''&&
    !l.movementUncertain&&!l.movingPost&&!l.pending?.size&&!this.world?.combat?.target;
 }
 bind(c){
  const w=this.world,l=this.live,n=w?.entities?.[c?.npc_key],p=w?.player;
  const route=routes.get(c?.resource);
  if(!candidate(c)||w?.map!==route.from||c.epoch!==this.epoch||c.entry_generation!==this.entry||
     this.stream!==l.generation||this.epoch!==l.epoch||l.entryGeneration!==this.entry||
     ('liveWorld' in this.v&&this.v.liveWorld!==w)||!p||p.gold!==c.gold||!number(p.hp,1,65535)||!(p.status===undefined||p.status===0)||
     typeof p.name!=='string'||!p.name||!number(p.type,0,255)||!number(p.entity_id,0,8191)||
     w.pets_snapshot_complete!==true||w.skills_snapshot_complete!==true||!object(w.inventory?.pocket)||
     !ring(w.inventory.pocket[c.ring_slot],c.ring_slot)||Object.values(w.inventory.pocket).filter(r=>r?.item===170).length!==1||
     n?.kind!==5||n.resource!==c.resource||
     n.key!==c.npc_key||!number(n.id,0,63)||'5:'+n.id!==n.key||!number(n.entry_generation,1)||
     !Array.isArray(n.cell)||n.cell.length!==2||n.cell[0]!==route.x||n.cell[1]!==route.y||
     route.options&&(c.speaker_generation!==n.entry_generation||c.menu_id!==this.flow?.dialog?.request_id||
       !this.flow.dialog.text?.startsWith?.(p.name+'：')))return null;
  const m=l.motion?.get(0);
  if(m?.position_requires_resync||m?.position_valid!==true)return null;
  return JSON.stringify([p.name,p.type,p.entity_id,n.entry_generation,m?.cell,m?.target,m?.motion_revision]);
 }
 hint(d){
  if(!routes.has(d?.resource)||routes.get(d.resource).from!==this.world?.map||
     !menu(d)||menu(d)!==menu(this.flow?.dialog))return '';
  if(this.lock||this.invalid)return FROZEN;
  if(this.offer||this.draft)return '';
  const old=this.operation;
  if(refused(old?.status))return '本次旅行已被拒绝或取消。不会自动重试。';
  const history=old?.status==='confirmed'?' 上次抵达'+towns[destination(old.resource??281,old.choice??5)]+
   '，当时余额 '+old.after_gold+' GP。':'';
  return unavailable(this.world)+history;
 }
 matches(d){
  const t=this.offer,c=t?.candidate,f=this.flow;
  return !!(t&&f&&!f.pending&&!f.uncertain&&t.menu&&menu(f?.dialog)===t.menu&&
    menu(d)===t.menu&&c.resource===d.resource&&c.revision===d.revision&&c.npc_key==='5:'+d.npc&&
    this.world?.entities?.[c.npc_key]===t.npc&&this.bind(c)===t.binding);
 }
 canPreview(d,choice=5){return !this.busy&&this.matches(d)&&this.offer.quotes.has(choice)&&this.gate()}
 preview(d,choice=5){
  if(!this.canPreview(d,choice))return false;
  this.draft=copy(this.offer.quotes.get(choice));this.note='';this.changed();
  this.nodes.cancel.focus?.();return true;
 }
 cancel(){
  if(!this.draft)return false;
  this.draft=null;this.note='已取消预览，未发送旅行请求。';this.changed();return true;
 }
 invalidate(){
  this.offer=null;
  if(this.draft){this.draft=null;this.note='对话、位置或背包已变化，请重新与莫纳斯对话。未提交旅行请求。'}
 }
 validate(){
  if(this.offer&&(!this.matches(this.flow?.dialog)||this.draft&&(!this.live.ready||!same(this.draft,this.offer.quotes.get(this.draft.choice)))))this.invalidate();
 }
 applyReceipt(o,restore=false){
  if(!receipt(o)){this.invalid=true;this.invalidate();return}
  const old=this.operation,t=this.lock;
  if(t&&(t.id!==o.request_id||t.epoch!==o.epoch||t.gold!==o.before_gold||t.resource!==o.resource||t.choice!==o.choice))return;
  if(old?.request_id===o.request_id){
   if(old.resource!==o.resource||old.choice!==o.choice||old.charged&&!o.charged||old.landed&&!o.landed||old.epoch!==o.epoch||old.before_gold!==o.before_gold||done(old.status)||old.status==='conflict'||
      old.status!=='pending'&&o.status==='pending'||old.status==='unconfirmed'&&o.status==='transitioning')return;
  }else if(this.sent.has(o.request_id)&&!t){
   // A disconnect clears the display, but the gateway still owns the last
   // receipt. Only a fresh owner snapshot can restore it into an empty view.
   if(!restore||old||this.invalid||o.status!=='confirmed')return;
  }
  if(!done(o.status)&&!t)this.lock={id:o.request_id,epoch:o.epoch,gold:o.before_gold,resource:o.resource,choice:o.choice};
  if(done(o.status)){this.lock=null;this.sent.add(o.request_id)}
  this.invalidate();this.operation=copy(o);this.invalid=false;this.note='';
 }
 apply(s,restore=false){
  this.validate();
  if(s.fare_operation!=null)this.applyReceipt(s.fare_operation,restore);
  const c=s.fare_candidate,binding=this.bind(c),key=menu(this.flow?.dialog);
  if(!binding||c.choice!==5||!key||this.lock||this.invalid||this.usedMenu===key){this.invalidate();return}
  const quotes=new Map([[5,copy(c)]]);
  if(s.fare_alternatives!==undefined){
   const extra=s.fare_alternatives;
   if(!Array.isArray(extra)||extra.length!==3){this.invalidate();return}
   for(let i=0;i<3;i++){
    const q=extra[i];
    if(!candidate(q)||q.choice!==i+2||!same(c,{...q,choice:5,destination:c.destination})){
     this.invalidate();return;
    }
    quotes.set(q.choice,copy(q));
   }
  }
  if(this.draft&&!same(this.draft,quotes.get(this.draft.choice)))this.invalidate();
  this.offer={candidate:quotes.get(5),quotes,npc:this.world.entities[c.npc_key],binding,menu:key};
  this.validate();
 }
 sync(s){
  const l=this.live;
  if(!object(s)||s.epoch!==l.epoch||s.entry_generation!==l.entryGeneration||s.stream!==undefined&&s.stream!==l.generation||
     this.stream===l.generation&&s.epoch===this.epoch&&number(s.last_event_id)&&s.last_event_id<this.eventId)return;
  if(done(this.operation?.status)&&!s.fare_operation)this.operation=null;
  this.reset();this.epoch=s.epoch;this.stream=l.generation;this.entry=s.entry_generation;
  this.eventId=number(s.last_event_id)?s.last_event_id:0;
  this.snapshotReady=s.ready===true;this.world=s.world;this.flow=s.npc_session;
  this.apply(s,this.snapshotReady&&!!this.world?.player&&number(s.last_event_id));this.changed();
 }
 event(e){
  const l=this.live;
  if(!object(e)||e.stream!==undefined&&e.stream!==l.generation||e.epoch!==undefined&&e.epoch!==l.epoch)return;
  if(e.type==='phase'){
   if(e.state)this.sync(e.state);
   else if(e.phase!=='online')this.clear();
   return;
  }
  if(this.stream!==l.generation||this.epoch!==l.epoch||e.epoch!==l.epoch||!number(e.id,1)||e.id<=this.eventId)return;
  this.eventId=e.id;
  if(e.type==='npc_session'){this.flow=e.state;this.note=''}
  else if(e.type==='fare_state')this.apply(e);
  else if(!this.offer)return;
  else if(!this.draft&&this.matches(this.flow?.dialog))return;
  this.validate();this.changed();
 }
 async confirm(){
  this.validate();
  if(!this.draft||this.lock||this.invalid||!this.gate()){this.changed();return false}
  let request_id;
  try{request_id=root.crypto?.randomUUID?.()}catch{/* unavailable */}
  if(!id(request_id)||this.sent.has(request_id)){this.note='无法创建新的请求编号，请取消预览。';this.changed();return false}
  const expected=copy(this.draft),epoch=expected.epoch;
  const token=this.lock={id:request_id,epoch,gold:expected.gold,stream:this.live.generation,
   resource:expected.resource===281?undefined:expected.resource,choice:expected.choice===5?undefined:expected.choice};
  this.sent.add(request_id);this.usedMenu=this.offer.menu;this.operation=null;
  this.offer=null;this.draft=null;this.note='';
  try{
   const response=this.live.post('/api/npc/fare',{request_id,epoch,expected});
   this.changed();const result=await response;
   if(this.lock===token&&this.live.generation===token.stream&&this.live.epoch===epoch&&result?.request_id===request_id)this.applyReceipt(result);
  }catch{/* A transport failure is not proof that no GP was paid. */}
  if(this.lock===token||this.operation?.request_id===request_id)this.changed();
  return true;
 }
 changed(){this.paint();this.v.render?.()}
 paint(){
  this.validate();
  const n=this.nodes,c=this.draft,o=this.operation;
  const route=routes.get(this.flow?.dialog?.resource);
  const offer=route&&this.world?.map===route.from;
  let status=this.note;
  if(this.invalid||this.lock){
   const reason=o?.status==='conflict'?'旅行结果不一致。':o?.status==='transitioning'?'正在切换地图。':'';
   status=reason+FROZEN;
  }else if(!c&&!status){
   if(offer&&this.offer?.quotes.size>1)status='城际旅行每程 500 GP。选择城镇查看费用，传送戒指不消耗。';
   else if(offer&&this.offer)status='前往'+towns[route.to]+'需要 500 GP，背包内须有普通传送戒指一件。请选择目的地查看费用。';
   else if(o?.status==='confirmed')status='上次收费旅行记录 · 已确认抵达'+towns[destination(o.resource??281,o.choice??5)]+'，支付 500 GP，当时余额 '+o.after_gold+' GP，传送戒指未消耗。';
   else if(refused(o?.status))status='本次旅行已被拒绝或取消。不会自动重试。';
   if(offer&&!this.offer&&!refused(o?.status)){
    status=unavailable(this.world)+(status?' '+status:'');
   }
  }
  const details=c?'莫纳斯 · '+towns[route.from]+' → '+towns[c.destination]+'（'+c.destination+'）。费用 500 GP，预计余额 '+c.gold+' → '+(c.gold-500)+
    ' GP。背包槽 '+c.ring_slot+' 的普通传送戒指（170）× 1 不消耗。'+
    (route.options?(c.gold<1000?'余款不足返程所需的 500 GP。':'返程需另付 500 GP。'):'')+'落地未核实前将冻结旅行。':'';
  if(c){
   const label='支付 500 GP 并前往'+towns[c.destination];
   if(n.confirm.textContent!==label)n.confirm.textContent=label;
  }
  if(n.details.textContent!==details)n.details.textContent=details;
  if(n.status.textContent!==status)n.status.textContent=status;
  n.panel.hidden=!c&&!status;n.details.hidden=!c;
  n.confirm.hidden=n.cancel.hidden=!c;n.confirm.disabled=!c||!this.gate();n.cancel.disabled=!c;
 }
}
root.FareUI=FareUI;
})(typeof window==='object'?window:globalThis);
