'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}replaceChildren(...nodes){this.children=nodes}set innerHTML(_){throw Error('unsafe HTML')}}
const stats=(hp=40,mp=60)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,120,200];
const caster=slot=>({slot,generation:slot+7,resource:slot===0?269:208,level:16});
const profile=c=>({profile_id:'own-pet20-level2-v1',skill:20,level:2,resource:c.resource,pet_generation:c.generation,pet_level:16,mp_cost:10,max_distance:8,cooldown_ms:5000,target:'monster'});
const caps=()=>({casters:[0,1,2].map(slot=>({caster:caster(slot),profile:profile(caster(slot)),cooldown_until:0}))});
const state=()=>({epoch:3,ready:true,last_event_id:5,pet_target_capabilities:caps(),pet_target_operation:null,world:{map:'057',entry_generation:7,player:{entity_id:22,entry_generation:7,hp:40,max_hp:120,status:0,stats:stats(40,0)},pets_snapshot_complete:true,skills_snapshot_complete:true,skill_cooldown_until:99999999,pets:Object.fromEntries([0,1,2].map(slot=>['0:'+slot,{...caster(slot),storage:0,variant:0,stats_current:true,name:'宠物 <img>',hp:40,max_hp:120,status:0,stats:stats()}])),entities:{'4:9':{key:'4:9',kind:4,id:9,entry_generation:4,resource:33,hp:100,max_hp:100,status:0,cell:[108,100],name:'怪物 <img>'}}}});
const target=()=>({kind:4,id:9,generation:4,resource:33});
const receipt=(body,status='pending',raw)=>({kind:'pet_target',request_id:body.request_id,epoch:body.epoch,skill:20,level:2,caster:copy(body.caster),target:copy(body.target),expected:{mp:60,cost:10},status,mp_observed:['confirmed','resisted'].includes(status),result_observed:!['pending','unconfirmed'].includes(status)||raw!==undefined,raw_result:raw??({confirmed:1,resisted:14,failed:0,rejected:4}[status]??null),started_ms:100.25,cooldown_until:5100.25});
function setup(s=state()){
 const nodes=new Map(['caster','select','confirm','cancel','preview','status'].map(k=>['pet-target-'+k,new Element])),calls=[];let counter=0,id=5,refreshes=0,shared='',chosen=target(),now=100.5;
 const context=vm.createContext({window:{},document:{createElement:()=>new Element,getElementById:key=>nodes.get(key)},crypto:{randomUUID:()=>'pet-target-'+(++counter)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-target-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,position_valid:true,cell:[100+slot,100],target:[100+slot,100]}])),bridgeNow:()=>now};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,$:key=>{assert.ok(nodes.has(key),key);return nodes.get(key)},getTarget:()=>chosen,petTargetGate:()=>shared},ui=new context.window.PetTargetUI(view);ui.sync(s);
 return {ui,live,view,calls,node:key=>nodes.get('pet-target-'+key),event:(op,extra={},stream=live.generation)=>ui.event({type:'pet_target_operation',epoch:live.epoch,id:++id,operation:op,...extra},stream),stateEvent:(cap,op=null)=>ui.event({type:'pet_target_state',epoch:live.epoch,id:++id,capabilities:cap,operation:op}),get refreshes(){return refreshes},set shared(x){shared=x},set chosen(x){chosen=x},set now(x){now=x},set uuid(x){context.crypto.randomUUID=()=>x}};
}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('module, slots, literal names, preview and cancel make zero writes',async()=>{
 assert.equal(typeof require('../../web/pet-target-ui.js'),'function');const x=setup(),before=copy(x.ui.world);
 assert.equal(x.node('caster').children.length,3);
 for(let slot=0;slot<3;slot++){assert.equal(x.ui.selectCaster(slot),true);assert.equal(x.ui.select(),true);assert.match(x.node('preview').textContent,/宠物 <img>.*怪物 <img>.*10 MP/);assert.equal(x.ui.preview.caster.slot,slot);x.node('cancel').onclick();await x.ui.confirm()}
 x.ui.select();x.ui.selectCaster('1');assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
 for(const bad of [true,false,null,'01',3,-1,1.5])assert.equal(x.ui.selectCaster(bad),false);
});
test('after changing roles a retired caster cannot silently become the only visible option',async()=>{
 const x=setup();x.ui.selectCaster(1);assert.equal(x.ui.select(),true);
 const next=state();next.epoch=4;next.last_event_id=20;x.live.epoch=4;
 next.pet_target_capabilities.casters=next.pet_target_capabilities.casters.slice(0,1);
 delete next.world.pets['0:1'];delete next.world.pets['0:2'];x.ui.sync(next);
 const node=x.node('caster');assert.equal(node.children.length,2);
 assert.equal(node.value,'');assert.match(node.children[0].textContent,/重新选择/);
 assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
 assert.equal(x.ui.selectCaster(0),true);assert.equal(node.value,'0');assert.equal(node.children.length,1);
});
test('confirm posts one exact bounded body; duplicate confirm and cancel never resend',async()=>{
 for(let slot=0;slot<3;slot++){
  const x=setup(),before=copy(x.ui.world);x.ui.selectCaster(slot);x.ui.select();const p=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();x.ui.cancel();assert.equal(x.ui.select(),false);
  assert.equal(r.path,'/api/skill/pet-target');assert.deepEqual(r.body,{epoch:3,request_id:'pet-target-1',caster:caster(slot),target:target(),expected:{skill:20,level:2,mp_cost:10}});
  x.event(receipt(r.body));r.resolve({});await p;assert.equal(x.ui.busy,true);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.busy,false);assert.equal(x.calls.length,1);assert.deepEqual(copy(x.ui.world),before);
  const success=x.node('status').textContent;x.ui.cancel();assert.equal(x.node('status').textContent,success);
 }
});
test('strict trusted capability and pet identity/stats fail closed, including booleans',()=>{
 const edits=[s=>delete s.pet_target_capabilities,s=>s.pet_target_capabilities.extra=1,s=>s.pet_target_capabilities.casters.push(s.pet_target_capabilities.casters[0]),s=>s.pet_target_capabilities.casters[0].cooldown_until=true,s=>s.pet_target_capabilities.casters[0].cooldown_until=Infinity,s=>s.pet_target_capabilities.casters[0].cooldown_until=-1];
 for(const k of Object.keys(profile(caster(0))))edits.push(s=>s.pet_target_capabilities.casters[0].profile[k]=true);
 for(const k of ['slot','generation','resource','level'])edits.push(s=>s.pet_target_capabilities.casters[0].caster[k]=true);
 for(const edit of edits){const s=state();edit(s);const x=setup(s);assert.equal(x.ui.select(),false)}
 for(const edit of [p=>p.storage=1,p=>p.variant=1,p=>p.variant=false,p=>p.slot=1,p=>p.generation++,p=>p.resource=99,p=>p.level=15,p=>p.stats_current=false,p=>p.stats_current=1,p=>p.hp=0,p=>p.status=1,p=>p.max_hp=119,p=>p.stats[11]=9,p=>p.stats[11]=true,p=>p.stats[11]=201,p=>p.stats.pop()]){
  const s=state();edit(s.world.pets['0:0']);const x=setup(s);x.ui.selectCaster(0);assert.equal(x.ui.select(),false);
 }
});
test('complete/ready, current epoch and shared gate are required, owner CD/MP are not pet CD/MP',()=>{
 const edits=[s=>s.ready=false,s=>s.ready=1,s=>s.world.pets_snapshot_complete=false,s=>s.world.skills_snapshot_complete=false,s=>s.world.player.hp=0,s=>s.world.player.entity_id=true,s=>s.world.player.stats[0]=true,s=>s.world.map=''];
 for(const edit of edits){const s=state();edit(s);assert.equal(setup(s).ui.select(),false)}
 const x=setup();assert.equal(x.ui.select(),true);x.ui.cancel();delete x.view.petTargetGate;assert.equal(x.ui.select(),false);
 for(const value of [null,false,undefined,'其它操作未决']){x.view.petTargetGate=()=>value;assert.equal(x.ui.select(),false)}
 x.view.petTargetGate=()=>'';x.live.ready=false;assert.equal(x.ui.select(),false);x.live.ready=true;x.live.epoch++;assert.equal(x.ui.select(),false);
});
test('owner is a 13-bit source only, and changing its high bits invalidates the cast',async()=>{
 for(const id of [0,1023,1024,8191]){
  const s=state();s.world.player.entity_id=id;
  const x=setup(s);
  assert.equal(x.ui.select(),true,'owner '+id);
  const call=x.ui.confirm();
  assert.equal(x.calls.length,1);
  const request=x.calls[0];
  assert.deepEqual(request.body.target,target());
  assert.deepEqual(Object.keys(request.body).sort(),['caster','epoch','expected','request_id','target']);
  x.event(receipt(request.body,'resisted'));
  request.resolve({});await call;
  assert.equal(x.ui.operation.status,'resisted');
  assert.equal(x.ui.busy,false);
 }
 for(const id of [8192,-1,true,'1024',1024.5]){
  const s=state();s.world.player.entity_id=id;
  const x=setup(s);assert.equal(x.ui.select(),false);await x.ui.confirm();assert.equal(x.calls.length,0);
 }
 const s=state();s.world.player.entity_id=1024;
 const x=setup(s);assert.ok(x.ui.select());
 s.world.player.entity_id=2048;await x.ui.confirm();assert.equal(x.calls.length,0);
 const m=s.world.entities['4:9'];
 s.world.entities={'4:1024':{...m,key:'4:1024',id:1024}};
 x.chosen={...target(),id:1024};x.ui.sync(s);
 assert.equal(x.ui.select(),false);assert.equal(x.ui.candidate(),null);
});
test('explicit pet selection uses stationary, in-range targets only, with a stable pointer identity',async()=>{
 const x=setup(),w=x.ui.world,m=w.entities['4:9'];
 const picked=[];
 x.view.pickMonster=(world,target)=>{assert.equal(world,w);picked.push(target.key);return true};
 const add=(id,fields)=>w.entities['4:'+id]={...m,id,key:'4:'+id,cell:[101,100],...fields};
 add(10,{target:[102,100]});add(11,{hp:0});add(12,{status:1});add(13,{entry_generation:0});
 add(14,{kind:3});add(15,{deadline:5});add(16,{cell:[110,100]});
 const first=x.ui.candidate();assert.equal(first.monster,m);
 assert.equal(first.distance,7);
 assert.ok(x.ui.pick(first));assert.equal(x.ui.preview,null);
 m.entry_generation++;assert.equal(x.ui.pick(first),false);
 const next=x.ui.candidate();m.cell=[109,100];assert.equal(x.ui.pick(next),false);
 assert.equal(x.ui.candidate().distance,8);
 const down=x.ui.candidate();add(17,{});assert.equal(x.ui.pick(down),false);
 assert.equal(x.ui.pick(null),false);
 x.live.motion.get(1).position_requires_resync=true;
 assert.equal(x.ui.pick(),false);assert.match(x.ui.note,/施法宠位置/);
 x.live.motion.delete(0);assert.equal(x.ui.pick(),false);assert.match(x.ui.note,/主人位置/);
 assert.deepEqual(picked,['4:9']);assert.equal(x.calls.length,0);
});
test('report the nearest stationary range without reselecting a moving target',()=>{
 const x=setup(),w=x.ui.world,m=w.entities['4:9'];
 x.view.pickMonster=()=>assert.fail('out of range');
 m.cell=[110,100];
 assert.equal(x.ui.pick(),false);
 assert.match(x.ui.note,/静止怪物.*9 格/);
 assert.match(x.ui.gate(),/9 格.*超过 8 格/);
 m.target=[109,100];x.ui.pick();
 assert.match(x.ui.note,/没有.*静止位置/);
 assert.doesNotMatch(x.ui.note,/9 格/);
 m.target=m.cell;w.combat={target:'4:9'};x.ui.pick();
 assert.match(x.ui.note,/先停止普通攻击/);
 w.combat={};x.live.pending.add('1');x.ui.pick();
 assert.match(x.ui.note,/移动尚未确认/);
 assert.equal(x.calls.length,0);
});
test('a missed pick follows visible range changes but never selects or sends',()=>{
 const x=setup(),m=x.ui.world.entities['4:9'],status=()=>x.node('status').textContent;
 x.chosen=null;x.view.pickMonster=()=>assert.fail('implicit choice');
 m.cell=[110,100];assert.equal(x.ui.pick(),false);
 assert.match(status(),/9 格/);
 m.target=[109,100];x.event(null,{type:'entity'});
 assert.doesNotMatch(status(),/9 格/);assert.match(status(),/没有.*静止位置/);
 m.cell=m.target;x.event(null,{type:'entity'});
 assert.match(status(),/八格内有静止怪物/);assert.equal(x.ui.monster(),null);
 assert.ok(x.node('select').disabled&&x.node('confirm').disabled);
 x.live.pending.add('1');x.ui.paint();assert.doesNotMatch(status(),/八格内有/);
 assert.match(status(),/移动尚未确认/);
 x.live.pending.clear();x.ui.paint();assert.match(status(),/八格内有/);
 x.chosen=target();x.ui.paint();assert.doesNotMatch(status(),/八格内有/);
 assert.ok(!x.node('select').disabled&&x.node('confirm').disabled);
 assert.equal(x.calls.length,0);
});
test('miss feedback never migrates to another caster, snapshot or session',()=>{
 for(const invalidate of [x=>x.ui.selectCaster(1),x=>x.live.generation++,x=>x.ui.world.entry_generation++,x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.sync(state())]){
  const x=setup(),m=x.ui.world.entities['4:9'];x.chosen=null;
  m.cell=[110,100];assert.equal(x.ui.pick(),false);m.cell=[109,100];
  invalidate(x);x.ui.paint();
  assert.doesNotMatch(x.node('status').textContent,/9 格|八格内有/);
  assert.equal(x.calls.length,0);
 }
});
test('a position warning clears on recovery without overriding other messages',()=>{
 const x=setup(),motion=x.live.motion.get(0);
 x.chosen=null;motion.position_requires_resync=true;
 assert.equal(x.ui.pick(),false);assert.match(x.ui.note,/主人位置未确认/);
 motion.position_requires_resync=false;x.shared='请先结束其他操作';x.ui.paint();
 assert.equal(x.ui.note,'请先结束其他操作');
 x.shared='';x.ui.paint();assert.match(x.ui.note,/八格内有静止怪物/);
 x.ui.note='独立提示';x.ui.paint();assert.equal(x.ui.note,'独立提示');
 assert.equal(x.ui.miss,null);assert.equal(x.calls.length,0);
});
test('range advice uses the visible stationary monster and caster, never an endpoint or prior sighting',()=>{
 const x=setup(),w=x.ui.world,m=w.entities['4:9'],status=()=>x.node('status').textContent;
 x.chosen=null;
 x.view.pickMonster=()=>assert.fail('implicit selection');
 x.view.monsterName=id=>id===33?'泡泡龙':'尖嘴鸡';
 m.cell=[116,100];assert.equal(x.ui.pick(),false);
 assert.match(status(),/泡泡龙（116，100）.*15 格/);
 const other=w.entities['4:7']={...m,id:7,key:'4:7',resource:113,cell:[101,115]};
 x.ui.paint();
 assert.match(status(),/尖嘴鸡（101，115）.*15 格/);
 assert.doesNotMatch(status(),/116，100/);
 other.target=[103,100];x.ui.paint();
 assert.doesNotMatch(status(),/尖嘴鸡|103，100/);
 assert.match(status(),/泡泡龙（116，100）/);
 m.hp=0;x.ui.paint();assert.doesNotMatch(status(),/116，100/);
 m.hp=10;m.cell=[109,100];x.ui.paint();
 assert.match(status(),/八格内有静止怪物.*泡泡龙（109，100）/);
 m.entry_generation++;m.cell=[113,103];x.ui.paint();
 assert.match(status(),/泡泡龙（113，103）.*12 格/);
 delete w.entities['4:9'];x.ui.paint();assert.doesNotMatch(status(),/泡泡龙|113，103/);
 assert.equal(x.calls.length,0);assert.equal(x.ui.monster(),null);
});
test('motion reports at the same cell retire a held pick and a preview without sending',async()=>{
 for(const [source,reason] of [
  [x=>x.live.motion.get(0),/主人位置/],
  [x=>x.live.motion.get(1),/施法宠位置/],
  [x=>x.ui.monster(),/目标位置/]
 ]){
  const x=setup();x.view.pickMonster=()=>assert.fail('stale press changed the target');
  const m=source(x);
  m.motion_revision=0;
  const down=x.ui.candidate();assert.ok(down);
  m.motion_revision++;
  assert.equal(x.ui.pick(down),false);
  assert.ok(x.ui.select());
  m.motion_revision++;
  await x.ui.confirm();
  assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);
  assert.match(x.ui.note,reason);assert.ok(x.node('confirm').disabled);
  assert.ok(x.ui.select());x.ui.cancel();
  delete m.motion_revision;
  assert.ok(x.ui.select());
  m.motion_revision=0;x.ui.paint();assert.equal(x.ui.preview,null);
  for(const bad of [-1,false,null,1.5,Number.MAX_SAFE_INTEGER+1]){
   m.motion_revision=bad;assert.equal(x.ui.select(),false);assert.equal(x.ui.candidate(),null);
  }
 }
 const x=setup();assert.ok(x.ui.select());
 x.live.motion.get(2).motion_revision=1;x.ui.paint();assert.ok(x.ui.preview);
 x.ui.world.pets['0:0'].stats[11]++;x.ui.paint();
 assert.match(x.ui.note,/施法宠 MP/);assert.equal(x.calls.length,0);
});
test('8bt movement after a preview clears confirmation even if the monster returns',async()=>{
 const x=setup(),m=x.ui.monster();
 Object.assign(x.live.motion.get(1),{cell:[35,100],target:[35,100],motion_revision:0});
 Object.assign(m,{cell:[35,93],motion_revision:0});
 assert.ok(x.ui.select());assert.equal(x.node('confirm').disabled,false);
 x.now+=117;Object.assign(m,{target:[39,96],motion_revision:1});x.ui.paint();
 assert.match(x.ui.note,/目标已开始移动/);
 m.target=[35,93];m.motion_revision=2;
 await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.ui.preview,null);
});
test('pet movement and target movement report separate reasons, never pick while previewing',()=>{
 const x=setup();x.view.pickMonster=()=>assert.fail('selection changed');
 assert.ok(x.ui.select());assert.equal(x.ui.pick(),false);assert.ok(x.ui.preview);
 x.ui.world.entities['4:9'].target=[108,101];x.ui.paint();
 assert.equal(x.ui.preview,null);assert.match(x.ui.gate(),/目标尚无静止位置/);
 assert.equal(x.ui.candidate(),null);assert.equal(x.calls.length,0);
});
test('range is measured from the caster; full static owner/pet/monster positions required',()=>{
 const x=setup();Object.assign(x.live.motion.get(0),{cell:[1,1],target:[1,1]});assert.equal(x.ui.select(),true);
 Object.assign(x.live.motion.get(1),{cell:[100,100],target:[100,100]});assert.equal(x.ui.select(),true);x.ui.world.entities['4:9'].cell=[109,100];assert.equal(x.ui.select(),false);
 const edits=[x=>x.live.motion.delete(0),x=>x.live.motion.delete(1),x=>x.live.motion.get(1).generation++,x=>x.live.motion.get(0).position_valid=false,x=>x.live.motion.get(1).position_valid=1,x=>x.live.motion.get(1).position_requires_resync=true,x=>x.live.motion.get(0).target=[101,100],x=>x.live.motion.get(1).opcode=0x7b,x=>x.ui.world.entities['4:9'].deadline=0,x=>x.ui.world.entities['4:9'].target=[109,100],x=>x.live.pending.add(1),x=>x.ui.world.combat={target:'4:9'}];
 for(const edit of edits){const y=setup();edit(y);assert.equal(y.ui.select(),false)}
});
test('map target is strict four fields and must match live monster generation and life',()=>{
 const edits=[x=>x.chosen={...target(),id:true},x=>x.chosen={...target(),generation:5},x=>x.chosen={...target(),extra:1},x=>x.chosen=null,x=>delete x.ui.world.entities['4:9'],x=>x.ui.world.entities['4:9'].entry_generation++,x=>x.ui.world.entities['4:9'].resource++,x=>x.ui.world.entities['4:9'].kind=3,x=>x.ui.world.entities['4:9'].hp=0,x=>x.ui.world.entities['4:9'].status=1];
 for(const edit of edits){const x=setup();edit(x);assert.equal(x.ui.select(),false)}
});
test('preview freezes identities/profile/pet MP and all positions, ignoring natural HP and other MP',async()=>{
 const edits=[x=>x.ui.world.pets['0:0'].stats[11]++,x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:0'].level++,x=>x.ui.world.entities['4:9'].entry_generation++,x=>x.ui.world.entities['4:9'].cell=[107,100],x=>Object.assign(x.live.motion.get(1),{cell:[102,100],target:[102,100]}),x=>Object.assign(x.live.motion.get(0),{cell:[99,100],target:[99,100]}),x=>x.live.motion.get(1).target=[102,100],x=>x.live.generation++,x=>x.live.ready=false,x=>x.ui.world.entry_generation++,x=>x.ui.capabilities.casters[0].profile.mp_cost++,x=>x.shared='其它预览'];
 for(const edit of edits){const x=setup();x.ui.select();edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0)}
 const x=setup();x.ui.select();x.ui.world.pets['0:0'].hp++;x.ui.world.pets['0:0'].stats[10]++;x.ui.world.pets['0:1'].stats[11]--;x.ui.world.player.stats[11]++;assert.equal(x.ui.previewValid(),true);
});
test('float bridge clock and independent per-caster cooldown, not Date.now or owner cooldown',()=>{
 const s=state();s.pet_target_capabilities.casters[0].cooldown_until=5100.75;const x=setup(s);assert.equal(x.ui.select(),false);assert.match(x.node('status').textContent,/此宠.*等待/);
 assert.equal(x.ui.selectCaster(1),true);assert.equal(x.ui.select(),true);x.ui.cancel();x.ui.selectCaster(0);x.now=5100.74;assert.equal(x.ui.select(),false);x.now=5100.75;assert.equal(x.ui.select(),true);
 for(const bad of [true,NaN,Infinity,-1]){x.now=bad;assert.equal(x.ui.select(),false)}
 x.now=6000;delete x.live.bridgeNow;assert.equal(x.ui.select(),false);
});
test('capability events are cloned and clear preview when caster is withdrawn',()=>{
 const x=setup(),c=caps();x.stateEvent(c);c.casters[0].profile.skill=99;assert.equal(x.ui.select(),true);const before=copy(x.ui.capabilities);x.stateEvent(caps(),null);assert.deepEqual(copy(x.ui.capabilities),before);
 x.stateEvent({casters:[]});assert.equal(x.ui.preview,null);assert.equal(x.ui.select(),false);
});
test('all server terminal classes render raw result and release; no value/damage/duration',async()=>{
 for(const status of ['confirmed','failed','resisted','rejected']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));r.resolve({});await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/服务器结果编号/);assert.doesNotMatch(x.node('status').textContent,/伤害|持续时间/);assert.equal(x.ui.select(),false,'receipt CD precedes state CD');x.ui.selectCaster(1);assert.equal(x.ui.select(),true);
 }
});
test('strict receipt rejects bad booleans, times, evidence and mismatched frozen identities',async()=>{
 const edits=[o=>o.epoch++,o=>o.request_id='foreign',o=>o.caster.slot=1,o=>o.caster.generation++,o=>o.target.generation++,o=>o.target.resource++,o=>o.target.kind=3,o=>o.expected.cost=11,o=>o.expected.mp=true,o=>o.mp_observed=1,o=>o.result_observed=false,o=>o.raw_result=14,o=>o.started_ms=true,o=>o.cooldown_until=Infinity,o=>o.prior_session=true,o=>o.value=123,o=>o.extra=1];
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const op=receipt(r.body,'confirmed');edit(op);x.event(op);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
 for(const [status,raw] of [['failed',1],['resisted',1],['rejected',0],['rejected',14]]){const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.event(receipt(a.body,status,raw));assert.equal(y.ui.operation,null);a.resolve({});await q}
});
test('world pet/owner/other-pet MP changes never supply evidence; write-lock MP rebase is accepted',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body));
 x.ui.world.pets['0:1'].stats[11]-=10;x.ui.world.player.stats[11]=30;x.ui.world.pets['0:0'].stats[11]-=10;x.ui.event({type:'player_stats',epoch:3,id:20});assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.operation.mp_observed,false);
 const op=receipt(r.body,'confirmed');op.expected.mp=63;x.event(op,{id:21});op.expected.mp=999;assert.equal(x.ui.operation.expected.mp,63);r.resolve({});await p;assert.equal(x.ui.busy,false);
});
test('terminal receipt latches against pending, later success, old HTTP and old snapshot',async()=>{
 for(const status of ['confirmed','failed','resisted','rejected','unconfirmed'])for(const outcome of ['ok','error','rejected']){
  const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,status));x.event(receipt(r.body));x.event(receipt(r.body,'confirmed'));
  if(outcome==='ok')r.resolve(receipt(r.body));else r.reject(Object.assign(Error('private'),{serverRejected:outcome==='rejected'}));await p;
  const s=state();s.pet_target_operation=receipt(r.body);x.ui.sync(s);assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status==='unconfirmed');assert.equal(x.refreshes,status==='unconfirmed'?1:0);
 }
});
test('HTTP responses do not ACK; unknown loss reads once and never retries',async()=>{
 for(const success of [true,false]){const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];if(success)r.resolve(receipt(r.body,'confirmed'));else r.reject(Error('private'));await p;
  assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.refreshOnce({epoch:3,request_id:r.body.request_id});await x.ui.confirm();assert.equal(x.refreshes,1);assert.equal(x.calls.length,1);assert.doesNotMatch(x.node('status').textContent,/private/);
 }
});
test('safe gateway rejection releases only before a receipt and retires late ACK',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.reject(Object.assign(Error('private'),{serverRejected:true}));await p;assert.equal(x.ui.busy,false);x.event(receipt(r.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);
 const y=setup();y.ui.select();const q=y.ui.confirm(),a=y.calls[0];y.event(receipt(a.body));a.reject(Object.assign(Error('late'),{serverRejected:true}));await q;assert.equal(y.ui.busy,true);
});
test('real local phase without id/state clears preview and holds pending; old HTTP/SSE cannot ACK',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.live.ready=false;x.ui.event({type:'phase',phase:'connecting'});assert.equal(x.ui.busy,true);assert.equal(x.ui.world,null);assert.equal(x.node('caster').disabled,true);
 const s=state();s.last_event_id=20;x.live.ready=true;x.ui.event({type:'phase',state:s});assert.equal(x.ui.busy,true);
 x.event(receipt(r.body,'confirmed'),{id:21},1);r.reject(Error('old'));await p;assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);
 s.last_event_id=22;s.pet_target_operation=receipt(r.body,'confirmed');x.ui.sync(s);assert.equal(x.ui.busy,false);
});
test('normal snapshot, local ready, server online sequence retains enabled state',()=>{
 const x=setup(),s=state();s.last_event_id=20;x.live.ready=false;x.ui.event({type:'phase',phase:'online',state:s});assert.equal(x.node('select').disabled,true);x.live.ready=true;x.ui.event({type:'ready'});assert.equal(x.node('select').disabled,false);x.ui.event({type:'phase',phase:'online',epoch:3,id:21});assert.equal(x.ui.select(),true);
});
test('new epoch full history releases unknown and never fills prior ACK; incomplete snapshot stays locked',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(receipt(r.body,'unconfirmed'));x.live.epoch=4;x.ui.event({type:'phase',phase:'connecting',epoch:4,id:100});
 x.ui.sync({epoch:4,last_event_id:101,ready:false,world:null});assert.equal(x.ui.busy,true);
 const s=state();s.epoch=4;s.last_event_id=102;s.pet_target_operation={...receipt(r.body,'unconfirmed'),prior_session:true};x.ui.sync(s);assert.equal(x.ui.busy,false);assert.equal(x.ui.operation,null);assert.equal(x.ui.previous.status,'unconfirmed');assert.match(x.node('status').textContent,/新登录不会补记/);
 x.event(receipt(r.body,'confirmed'),{epoch:3,id:103});r.resolve(receipt(r.body,'confirmed'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.previous.status,'unconfirmed');assert.equal(x.calls.length,1);
});
test('stream/epoch/watermark filtering covers state/capability/receipt envelopes',()=>{
 const x=setup(),c={casters:[]};for(const patch of [{epoch:2},{stream:0},{id:5},{id:true},{epoch:undefined},{id:undefined}])x.ui.event({type:'pet_target_state',epoch:3,id:6,capabilities:c,operation:null,...patch});assert.equal(x.ui.available().length,3);
 x.ui.event({type:'pet_target_state',epoch:3,id:6,capabilities:c,operation:null},0);assert.equal(x.ui.available().length,3);x.stateEvent(c);assert.equal(x.ui.available().length,0);
});
test('target replacement preserves correctly bound old receipt without rebinding or local HP changes',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.ui.world.entities['4:9'].entry_generation++;x.ui.world.entities['4:9'].hp=90;
 x.event(receipt(r.body,'confirmed'));r.resolve({});await p;assert.equal(x.ui.operation.target.generation,4);assert.equal(x.ui.world.entities['4:9'].hp,90);assert.equal(x.ui.busy,false);assert.equal(x.ui.select(),false);
});
test('request UUID cannot be reused and older operation cannot overwrite new pet flight',async()=>{
 const x=setup();x.ui.select();const p=x.ui.confirm(),a=x.calls[0];x.event(receipt(a.body,'confirmed'));a.resolve({});await p;x.ui.selectCaster(1);x.ui.select();x.uuid='pet-target-1';await x.ui.confirm();assert.equal(x.calls.length,1);
 x.ui.select();x.uuid='pet-target-2';const q=x.ui.confirm(),b=x.calls[1];x.event(receipt(a.body,'confirmed'));assert.equal(x.ui.operation,null);assert.equal(x.ui.flight.request_id,'pet-target-2');x.live.refresh=()=>Promise.reject(Error('secret'));b.reject(Error('lost'));await q;assert.equal(x.ui.busy,true);assert.match(x.node('status').textContent,/同步未完成/);assert.doesNotMatch(x.node('status').textContent,/secret/);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} pet-target UI tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
