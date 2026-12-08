'use strict';
// Offline UI only. Shared remaining-time authority is injected, never decoded here.
const assert=require('node:assert/strict');
const {setup,state,item,copy}=require('./test_pet_stat_item_ui');
const PROFILE='ordinary-own-active-pet-stat-delayed-v1';
const rows={"164":[10,30,252],"165":[10,100,357],"166":[10,150,399],"167":[11,50,357],"168":[11,100,441],"169":[11,150,504],"186":[10,300,441],"187":[11,50,336],"299":[10,5,105],"301":[10,10,210],"302":[10,20,252],"303":[10,50,315],"304":[10,100,378],"305":[10,250,441],"306":[11,5,105],"307":[11,20,231],"308":[11,40,315],"1191":[10,600,504],"1192":[11,100,420],"1196":[10,200,399],"4272":[10,30,231],"4273":[10,30,231],"4336":[10,320,483],"4337":[11,80,399],"4338":[10,500,504],"4339":[11,110,462],"4366":[10,15,210],"4367":[10,30,252],"4368":[10,60,315],"4370":[10,240,441],"4372":[10,480,525],"4373":[10,600,546],"4374":[11,5,105],"4375":[11,10,168],"4376":[11,20,231],"4377":[11,40,315],"4378":[11,60,357],"4379":[11,80,399],"4380":[11,100,441],"4381":[11,120,483],"5900":[10,420,504],"5901":[11,90,399],"5902":[10,720,546],"5903":[11,150,483],"8227":[10,300,441],"8228":[11,50,336],"8254":[10,3000,441],"8255":[10,9000,441],"8585":[10,1000,315],"8617":[10,500,651],"8618":[10,1000,756],"8619":[10,2500,861],"8620":[10,5000,966],"8659":[10,1080,756],"8660":[10,1320,861],"8661":[10,1560,966]};
function profile(id){const [stat_index,amount,client_delay_ms]=rows[id],stat=stat_index===10?'hp':'mp';return {profile_id:PROFILE,item:Number(id),name:'药品 '+id,target:'own_active_pet',quantity:1,stat_index,stat,maximum_stat:'max_'+stat,amount,client_delay_ms}}
function fixture(){
 const s=state(),timers=new Map(),listeners=new Map(),reads=[];let now=0,next=0,expiry=0,remainingOverride;
 s.world.inventory.pocket={0:item(299,0),1:item(299,1),2:item(4376,2)};
 s.world.pet_consumable_capabilities.profiles=Object.keys(rows).map(profile);
 const x=setup(s,{runtime:{setTimeout:(fn,ms)=>{const id=++next;timers.set(id,{fn,ms,due:now+ms});return id},clearTimeout:id=>timers.delete(id)},window:{addEventListener:(name,fn)=>listeners.set(name,fn)},view:{consumableDelayRemaining:pr=>{reads.push(pr.item);return remainingOverride!==undefined?remainingOverride:Math.max(0,expiry-now)}}});
 Object.assign(x,{timers,listeners,reads,tick(ms){now+=ms;for(const [id,t] of [...timers])if(t.due<=now){timers.delete(id);t.fn()}},wait(ms){expiry=now+ms},override(v){remainingOverride=v}});return x;
}
function receipt(body,status='pending'){
 const pr=profile(body.expected.item),before=body.expected_pet[pr.stat],maximum=body.expected_pet[pr.maximum_stat];
 return {kind:'use_pet_stat',request_id:body.request_id,source_slot:body.source_slot,item:copy(body.expected),target:copy(body.target),pet_before:copy(body.expected_pet),profile_id:PROFILE,stat:pr.stat,stat_index:pr.stat_index,status,state_before:{before,maximum,expected_after:Math.min(maximum,65535,before+pr.amount)},observed:{source:status==='confirmed',stat:status==='confirmed',value:status==='confirmed'?maximum:null}};
}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('fixed 56 profiles (35 HP/21 MP), exact stat/amount/delay; malformed capabilities stay closed',()=>{
 assert.equal(Object.keys(rows).length,56);assert.equal(Object.values(rows).filter(r=>r[0]===10).length,35);
 const x=fixture();for(const id of Object.keys(rows)){const n=Number(id);x.ui.world.inventory.pocket[0]=item(n);assert.equal(x.ui.selectSource(0),true);assert.equal(x.ui.selectTarget(0),true);assert.equal(x.ui.select(),true);x.ui.cancel();
  for(const field of ['stat_index','amount','client_delay_ms']){const pr=x.ui.profile(n),saved=pr[field];pr[field]++;assert.equal(x.ui.selectSource(0),false,`${id}/${field}`);pr[field]=saved}
 }
 for(const bad of [undefined,null,true,105.5,'105',0,106]){const y=fixture();y.ui.world.pet_consumable_capabilities.profiles.find(p=>p.item===299).client_delay_ms=bad;assert.equal(y.ui.selectSource(0),false)}
 for(const mutate of [p=>p.profile_id='ordinary-own-active-pet-stat-zero-delay-v1',p=>p.target=3,p=>p.quantity=2,p=>p.stat='mp',p=>p.maximum_stat='max_mp',p=>p.item='299']){const y=fixture();mutate(y.ui.world.pet_consumable_capabilities.profiles.find(p=>p.item===299));assert.equal(y.ui.selectSource(0),false)}
 x.ui.world.inventory.pocket[0]=item(300);assert.equal(x.ui.selectSource(0),false);assert.equal(x.calls.length,0);
});
test('new HP/MP target slots send one exact POST and accept only corresponding profile receipts',async()=>{
 for(const slot of [0,2])for(let target=0;target<3;target++){
  const x=fixture(),before=copy(x.ui.world);assert.equal(x.select(slot,target),true);const done=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(r.path,'/api/inventory/use-pet-stat');assert.deepEqual(Object.keys(r.body).sort(),['epoch','expected','expected_pet','request_id','source_slot','target']);
  const bad=receipt(r.body,'confirmed');bad.profile_id='ordinary-own-active-pet-stat-zero-delay-v1';x.event(bad);assert.equal(x.ui.operation,null);
  x.event(receipt(r.body));x.event(receipt(r.body,'confirmed'));r.resolve({status:'pending'});await done;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.busy,false);assert.deepEqual(x.ui.world,before);
 }
});
test('missing/invalid/throwing shared remaining callback closes new confirmation; old10 needs none',async()=>{
 for(const invalid of [null,false,true,-1,0.5,'0',NaN,Infinity,Number.MAX_SAFE_INTEGER+1,undefined]){
  const x=fixture();x.view.consumableDelayRemaining=()=>invalid;x.select();assert.equal(x.node('confirm').disabled,true);assert.match(x.node('status').textContent,/等待用药间隔同步/);assert.equal(await x.ui.confirm(),false);assert.equal(x.calls.length,0);assert.equal(x.timers.size,0);
 }
 for(const kind of ['missing','throws']){const x=fixture();if(kind==='missing')delete x.view.consumableDelayRemaining;else x.view.consumableDelayRemaining=()=>{throw Error('unavailable')};x.select();assert.equal(await x.ui.confirm(),false);assert.equal(x.calls.length,0)}
 const old=setup();assert.equal(old.select(),true);assert.equal(old.node('confirm').disabled,false);old.ui.cancel();assert.equal(old.calls.length,0);
});
test('shared owner/pet callback across source and target; one expiry repaint, zero POST/assets',async()=>{
 const x=fixture(),before=copy(x.ui.world);x.wait(106);x.select();assert.match(x.node('status').textContent,/105.*主人与出战宠、跨背包槽共享.*106/);const timer=x.ui.delayTimer;
 for(let i=0;i<20;i++)x.ui.paint();assert.equal(x.timers.size,1);assert.equal(x.ui.delayTimer,timer);
 assert.equal(await x.ui.confirm(),false);x.select(1,2);assert.equal(x.node('confirm').disabled,true);assert.ok(x.reads.every(id=>id===299));assert.equal(x.timers.size,1);
 x.tick(105);assert.equal(x.node('confirm').disabled,true);x.tick(1);assert.equal(x.node('confirm').disabled,false);assert.equal(x.timers.size,0);assert.equal(x.calls.length,0);assert.deepEqual(x.ui.world,before);
 // Another actor's use can change shared remaining after preview; confirm rechecks.
 x.wait(40);assert.equal(await x.ui.confirm(),false);assert.equal(x.calls.length,0);x.tick(40);assert.equal(x.node('confirm').disabled,false);
 let reads=0;x.view.consumableDelayRemaining=()=>++reads===1?0:5;assert.equal(await x.ui.confirm(),false,'confirm checks again after paint');assert.equal(x.calls.length,0);x.ui.cancel();
});
test('cancel/clear/pagehide clear only local timer; stale callbacks cannot disarm fresh selection',async()=>{
 for(const action of ['cancel','clear','pagehide']){const x=fixture();x.wait(200);x.select();const stale=x.timers.values().next().value.fn;if(action==='pagehide')x.listeners.get('pagehide')();else x.ui[action]();assert.equal(x.timers.size,0);assert.equal(x.ui.preview,null);stale();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=fixture();x.wait(200);x.select();const stale=x.timers.values().next().value.fn;x.ui.cancel();x.select(1,1);const current=x.ui.delayTimer;stale();assert.equal(x.ui.delayTimer,current);assert.equal(x.timers.size,1);x.tick(200);assert.equal(x.node('confirm').disabled,false);assert.equal(x.calls.length,0);
});
test('expiry rechecks callback rather than opening early; pending/unknown remain owned',async()=>{
 const x=fixture();x.wait(40);x.select();x.wait(80);x.tick(40);assert.equal(x.node('confirm').disabled,true);assert.equal(x.timers.size,1);x.tick(40);assert.equal(x.node('confirm').disabled,false);
 const done=x.ui.confirm(),r=x.calls[0];x.wait(106);x.event(receipt(r.body));x.ui.cancel();x.tick(106);assert.equal(x.ui.busy,true);assert.equal(x.node('confirm').disabled,true);assert.equal(x.ui.operation.status,'pending');r.reject(Error('transport'));await done;assert.equal(x.ui.busy,true);assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
});
test('epoch/stream changes block stale timer/HTTP; delayed history is read-only with no new capability',async()=>{
 for(const field of ['epoch','generation']){const x=fixture();x.wait(106);x.select();x.live[field]++;x.tick(106);assert.equal(await x.ui.confirm(),false);assert.equal(x.calls.length,0);assert.equal(x.timers.size,0)}
 const x=fixture();x.select(2);const done=x.ui.confirm(),r=x.calls[0];x.ui.clear();x.live.epoch=4;x.live.generation=2;const s=state();s.epoch=4;s.world.inventory_previous={original_epoch:3,prior_session:true,operation:receipt(r.body,'unconfirmed')};delete s.world.pet_consumable_capabilities;x.ui.sync(s,2);assert.match(x.node('status').textContent,/不补记旧请求成功/);assert.equal(x.ui.previous.operation.profile_id,PROFILE);assert.equal(x.ui.busy,false);r.reject({serverRejected:true});await done;x.event(receipt(r.body,'confirmed'),{id:20});assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);assert.equal(x.calls.length,1);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('ok - '+name)}console.log(tests.length+' delayed pet stat UI tests passed')})().catch(error=>{console.error(error);process.exitCode=1});
