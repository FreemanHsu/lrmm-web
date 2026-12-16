'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}replaceChildren(...nodes){this.children=nodes}set innerHTML(_){throw Error('unsafe HTML')}}
const stats=(hp=40,mp=60)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,120,200];
const caster=slot=>({slot,generation:slot+7,resource:278,level:35});
const profile=c=>({profile_id:'own-pet18-level3-self-v1',skill:18,level:3,resource:278,pet_level:35,pet_generation:c.generation,mp_cost:16,max_distance:8,cooldown_ms:5000,effect:5,target:'owner'});
const caps=()=>({casters:[0,1,2].map(slot=>({caster:caster(slot),profile:profile(caster(slot)),cooldown_until:0})),self_casters:[0,1,2].map(slot=>({caster:caster(slot),profile:{...profile(caster(slot)),profile_id:'own-pet18-level3-self-pet-v1',target:'self_pet'},cooldown_until:0}))});
const target=()=>({kind:3,id:22,entry_generation:7});
const legacyState=()=>({epoch:3,entry_generation:7,ready:true,last_event_id:5,pet_positive_capabilities:caps(),pet_positive_operation:null,world:{map:'057',player:{entity_id:22,hp:40,max_hp:120,status:0,stats:stats(40,0)},pets_snapshot_complete:true,skills_snapshot_complete:true,skill_cooldown_until:99999999,pets:Object.fromEntries([0,1,2].map(slot=>['0:'+slot,{...caster(slot),storage:0,variant:0,stats_current:true,name:'宠物 <img>',hp:40,max_hp:120,status:0,stats:stats()}])),skill_effects:{epoch:3,kind:3,entity:22,complete:true,effects:[],known_absent:[]}}});
const receipt=(body,status='pending',patch={})=>({kind:'pet_positive',request_id:body.request_id,epoch:body.epoch,skill:18,level:3,caster:copy(body.caster),target:copy(body.target),expected:{mp:60,cost:16,effect:5},status,mp_observed:['confirmed','resisted'].includes(status),result_observed:!['pending','unconfirmed'].includes(status),effect_observed:status==='confirmed',raw_result:({confirmed:1,resisted:14,failed:0,rejected:4}[status]??null),started_ms:100.25,write_started_ms:100.5,cooldown_until:5100.5,...patch});
function setup(s=state(),withOther=true){
 const nodes=new Map(['target',...(withOther?['other-target','other-target-label']:[]),'caster','select','confirm','cancel','preview','status'].map(k=>['pet-positive-'+k,new Element])),calls=[];let counter=0,id=5,refreshes=0,shared='',now=100.5;
 nodes.get('pet-positive-target').replaceChildren(...['owner','self_pet','other_pet'].map(value=>Object.assign(new Element,{value})));
 const doc={createElement:()=>new Element,getElementById:key=>{assert.ok(nodes.has(key),key);return nodes.get(key)}};
 const context=vm.createContext({window:{},crypto:{randomUUID:()=>'pet-positive-'+(++counter)}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-positive-ui.js','utf8'),context);
 const live={ready:true,epoch:3,generation:1,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+6:0,position_valid:true,cell:[100+slot,100],target:[100+slot,100],motion_revision:0}])),bridgeNow:()=>now};
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,petPositiveGate:()=>shared},ui=new context.window.PetPositiveUI(view,doc);ui.hydrate(s);
 return {ui,live,view,calls,node:key=>nodes.get('pet-positive-'+key),event:(op,extra={},stream=live.generation)=>ui.onEvent({type:'pet_positive_operation',epoch:live.epoch,id:++id,operation:op,...extra},stream),stateEvent:(cap,op=null)=>ui.onEvent({type:'pet_positive_state',epoch:live.epoch,id:++id,capabilities:cap,operation:op}),get refreshes(){return refreshes},set shared(x){shared=x},set now(x){now=x},set uuid(x){context.crypto.randomUUID=()=>x}};
}


const otherTarget=(kind=1,p={generation:kind+7,resource:208,level:kind===1?20:16})=>({kind,id:22,entry_generation:7,generation:p.generation,resource:p.resource,level:p.level});
const otherRow=(slot=0,targets=[otherTarget(1),otherTarget(2)])=>({caster:caster(slot),profile:{...profile(caster(slot)),profile_id:'own-pet18-level3-other-pet-v1',target:'other_pet'},cooldown_until:0,targets});
function state(){const s=legacyState();for(const slot of [1,2])Object.assign(s.world.pets['0:'+slot],{resource:208,level:slot===1?20:16,name:'目标 <img> '+slot});s.pet_positive_capabilities.other_pet_casters=[otherRow()];return s}
const op=(body,status='pending',patch={})=>receipt(body,status,{kind:'pet_positive_other',mp_observed:['result_observed','resisted'].includes(status),result_observed:!['pending','unconfirmed'].includes(status),effect_observed:false,raw_result:({result_observed:1,resisted:14,failed:0,rejected:4}[status]??null),...patch});
const choose=x=>{x.node('target').value='other_pet';x.node('target').onchange();return x};
const choosePet=(x,slot)=>{x.node('other-target').value=String(slot);x.node('other-target').onchange()};
const tests=[],test=(name,fn)=>tests.push([name,fn]);
test('a different target in the old slot stays unselected even after switching modes',async()=>{
 const x=choose(setup());choosePet(x,1);x.ui.select();x.ui.selectTarget('owner');
 const next=state(),pet=next.world.pets['0:1'];pet.generation++;
 next.pet_positive_capabilities.other_pet_casters[0].targets[0].generation=pet.generation;
 x.live.motion.get(2).generation=pet.generation;
 x.ui.sync(next);choose(x);x.ui.paint();
 assert.equal(x.ui.select(),false);assert.equal(x.node('other-target').value,'');
 assert.match(x.node('other-target').children[0].textContent,/重新选择/);
 await x.ui.confirm();assert.equal(x.calls.length,0);
 choosePet(x,1);assert.equal(x.ui.select(),true);assert.equal(x.ui.preview.target.generation,pet.generation);
});
test('normal controls offer two explicit targets with safe names; switching or cancelling posts nothing',async()=>{
 const x=setup(),before=copy(x.ui.world);assert.equal(x.node('other-target').hidden,true);assert.equal(x.node('other-target-label').hidden,true);
 x.node('select').onclick();choose(x);assert.equal(x.ui.preview,null);assert.equal(x.node('other-target-label').hidden,false);assert.equal(x.node('other-target').children.length,2);assert.match(x.node('other-target').children[0].textContent,/出战槽 2.*目标 <img>.*20 级/);
 for(const slot of [1,2]){choosePet(x,slot);x.node('select').onclick();assert.deepEqual(copy(x.ui.preview.target),otherTarget(slot));assert.match(x.node('preview').textContent,/目标 <img>.*两宠距离不超过 8 格/);x.node('cancel').onclick();await x.ui.confirm()}
 x.ui.select();choosePet(x,1);assert.equal(x.ui.preview,null);x.ui.select();x.ui.selectTarget('self_pet');assert.equal(x.ui.preview,null);assert.equal(x.node('other-target').hidden,true);x.ui.selectTarget('owner');assert.equal(x.calls.length,0);assert.deepEqual(copy(x.ui.world),before);
 for(const bad of [true,false,null,'01','other',3,-1,1.5]){choose(x);assert.equal(x.ui.selectOtherTarget(bad),false);assert.equal(x.ui.select(),false)}
});
test('HTML exposes labelled other target only in mode, with bounded flexible select structure',()=>{
 const html=fs.readFileSync(__dirname+'/../../web/index.html','utf8');
 assert.match(html,/<option value="other_pet">另一只自己的出战宠<\/option>/);assert.match(html,/<label id="pet-positive-other-target-label" hidden>目标宠物 <select id="pet-positive-other-target" disabled>/);
 assert.match(html,/#pet-positive-panel>label:not\(\[hidden\]\)/);assert.match(html,/#pet-positive-panel select\{[^}]*width:100%[^}]*min-width:0[^}]*max-width:100%/);
});
test('missing third capability or missing new control cannot grant another-pet permission',()=>{
 for(const transform of [s=>delete s.pet_positive_capabilities.other_pet_casters,s=>s.pet_positive_capabilities.other_pet_casters=[],s=>s.pet_positive_capabilities.other_pet_casters[0].targets=[]]){
  const s=state();transform(s);const x=choose(setup(s));assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0);x.ui.selectTarget('owner');assert.equal(x.ui.select(),true);
 }
 const x=setup(state(),false);assert.equal(x.ui.selectTarget('other_pet'),false);assert.equal(x.ui.select(),true);assert.equal(x.ui.preview.target.kind,3);
});
test('malformed, duplicate, same-caster and out-of-order capabilities fail closed',()=>{
 const edits=[s=>s.pet_positive_capabilities.other_pet_casters=null,s=>s.pet_positive_capabilities.other_pet_casters.push(otherRow()),s=>s.pet_positive_capabilities.other_pet_casters[0].extra=1,s=>s.pet_positive_capabilities.other_pet_casters[0].targets=null,s=>s.pet_positive_capabilities.other_pet_casters[0].targets.reverse(),s=>s.pet_positive_capabilities.other_pet_casters[0].targets=[otherTarget(1),otherTarget(1)],s=>s.pet_positive_capabilities.other_pet_casters[0].targets=[otherTarget(0)],s=>s.pet_positive_capabilities.other_pet_casters[0].profile=profile(caster(0))];
 for(const key of Object.keys(otherRow().profile))edits.push(s=>s.pet_positive_capabilities.other_pet_casters[0].profile[key]=true);
 for(const key of Object.keys(otherTarget())){edits.push(s=>s.pet_positive_capabilities.other_pet_casters[0].targets[0][key]=true);edits.push(s=>delete s.pet_positive_capabilities.other_pet_casters[0].targets[0][key])}
 for(const edit of edits){const s=state();edit(s);const x=choose(setup(s));assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0)}
});
test('target must match current active identity and full live stats, without needing a caster profile',()=>{
 const edits=[p=>p.storage=1,p=>p.slot=2,p=>p.generation++,p=>p.resource++,p=>p.level++,p=>p.variant=1,p=>p.stats_current=false,p=>p.stats_current=1,p=>p.hp=0,p=>p.max_hp++,p=>p.status=1,p=>p.stats[11]=-1,p=>p.stats[11]=201,p=>p.stats.pop(),p=>p.stats[0]=true];
 for(const edit of edits){const s=state();edit(s.world.pets['0:1']);const x=choose(setup(s));choosePet(x,1);assert.equal(x.ui.select(),false)}
 const s=state();s.world.pets['0:1'].stats[11]=0;const x=choose(setup(s));assert.equal(x.ui.select(),true);assert.equal(x.ui.preview.target.resource,208);assert.equal(x.ui.preview.target.level,20);assert.equal(x.ui.available().length,1);
});
test('target resource bounds match the authoritative six-field uint16 contract',()=>{
 for(const resource of [0,65535]){const s=state();s.world.pets['0:1'].resource=resource;s.pet_positive_capabilities.other_pet_casters[0].targets[0].resource=resource;const x=choose(setup(s));choosePet(x,1);assert.equal(x.ui.select(),true);assert.equal(x.ui.preview.target.resource,resource);assert.equal(x.calls.length,0)}
 for(const resource of [-1,65536,true]){const s=state();s.world.pets['0:1'].resource=resource;s.pet_positive_capabilities.other_pet_casters[0].targets[0].resource=resource;const x=choose(setup(s));assert.equal(x.ui.select(),false);assert.equal(x.calls.length,0)}
});
test('missing positions identify both pets and never resubmit on recovery',()=>{
 const x=choose(setup());
 assert.ok(x.ui.select());
 const a=x.live.motion.get(1),b=x.live.motion.get(2);
 a.position_valid=false;b.position_requires_resync=true;x.ui.paint();
 assert.equal(x.ui.preview,null);assert.match(x.ui.gate(),/施法宠、目标宠的位置尚未同步.*未决操作.*重新登录/);
 a.position_valid=true;assert.match(x.ui.gate(),/^目标宠的位置/);
 b.position_requires_resync=false;b.opcode=0x7b;assert.match(x.ui.gate(),/停稳后再预览/);
 b.opcode=0;x.ui.paint();assert.equal(x.ui.gate(),'');assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);
});
test('range is caster to target at 8/9 cells; three stationary actors required',()=>{
 const x=choose(setup());Object.assign(x.live.motion.get(0),{cell:[10,10],target:[10,10]});Object.assign(x.live.motion.get(1),{cell:[100,100],target:[100,100]});Object.assign(x.live.motion.get(2),{cell:[108,108],target:[108,108]});assert.equal(x.ui.select(),true);
 Object.assign(x.live.motion.get(2),{cell:[109,100],target:[109,100]});Object.assign(x.live.motion.get(0),{cell:[109,100],target:[109,100]});assert.equal(x.ui.select(),false);assert.match(x.ui.gate(),/目标宠距离/);
 for(const slot of [0,1,2])for(const change of [m=>m.generation++,m=>m.position_valid=false,m=>m.position_requires_resync=true,m=>m.target=[80,90],m=>m.opcode=0x7b,m=>m.opcode=0x7c]){const x=choose(setup());change(x.live.motion.get(slot));assert.equal(x.ui.select(),false)}
});
test('both pet identities, target position, caster MP and capability withdrawal revoke frozen preview',async()=>{
 const edits=[x=>x.ui.world.pets['0:0'].generation++,x=>x.ui.world.pets['0:1'].generation++,x=>x.ui.world.pets['0:1'].resource++,x=>x.ui.world.pets['0:1'].level++,x=>delete x.ui.world.pets['0:1'],x=>x.ui.world.pets['0:1'].hp=0,x=>x.ui.world.player.entity_id++,x=>x.ui.entry++,x=>x.ui.world.pets['0:0'].stats[11]++,x=>Object.assign(x.live.motion.get(2),{cell:[103,101],target:[103,101]}),x=>x.ui.capabilities.other_pet_casters[0].targets=[],x=>x.shared='another operation',x=>x.live.generation++,x=>x.live.epoch++,x=>x.live.ready=false];
 for(const edit of edits){const x=choose(setup());x.ui.select();const frozen=copy(x.ui.preview.target);edit(x);await x.ui.confirm();assert.equal(x.ui.preview,null);assert.equal(x.calls.length,0);assert.deepEqual(frozen,otherTarget(1))}
 const x=choose(setup());x.ui.select();x.ui.world.pets['0:1'].stats[11]++;x.ui.world.player.stats[11]++;assert.equal(x.ui.previewValid(),true);assert.equal(x.calls.length,0);
});
test('same numeric generation on distinct slots is valid; all six directed slot pairs send exact request once',async()=>{
 for(const source of [0,1,2])for(const dest of [0,1,2].filter(v=>v!==source)){
  const s=legacyState();s.pet_positive_capabilities.other_pet_casters=[otherRow(source,[otherTarget(dest,caster(dest))])];s.world.pets['0:'+dest].generation=source+7;s.pet_positive_capabilities.other_pet_casters[0].targets[0].generation=source+7;
  const x=choose(setup(s));x.live.motion.get(dest+1).generation=source+7;x.ui.selectCaster(source);choosePet(x,dest);assert.equal(x.ui.select(),true);const p=x.ui.confirm(),r=x.calls[0];await x.ui.confirm();
  assert.deepEqual(r.body,{epoch:3,request_id:'pet-positive-1',caster:caster(source),target:otherTarget(dest,{...caster(dest),generation:source+7}),expected:{skill:18,level:3,mp_cost:16}});assert.equal(r.path,'/api/skill/pet-positive');assert.equal(x.calls.length,1);
  assert.equal(x.node('target').disabled,true);assert.equal(x.node('other-target').disabled,true);assert.equal(x.ui.selectOtherTarget(source),false);assert.equal(x.ui.selectTarget('owner'),false);assert.equal(x.ui.selectCaster(dest),false);
  x.event(op(r.body,'result_observed'));r.resolve({});await p;assert.equal(x.ui.busy,false);
 }
});
test('both evidence orders complete only result_observed; target MP and owner45 never supplement facts',async()=>{
 for(const first of ['mp_observed','result_observed']){
  const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0],o=op(r.body);o[first]=true;if(first==='result_observed')o.raw_result=1;x.event(copy(o));assert.equal(x.ui.operation.status,'pending');
  x.ui.world.pets['0:1'].stats[11]-=16;x.ui.world.skill_effects.effects=[{skill:18,effect:5}];x.ui.paint();assert.equal(x.ui.operation.status,'pending');assert.equal(x.ui.operation.effect_observed,false);
  x.event({...o,status:'result_observed',mp_observed:true,result_observed:true,raw_result:1});r.resolve({});await p;assert.equal(x.ui.operation.status,'result_observed');assert.equal(x.ui.world.pets['0:0'].stats[11],60);assert.match(x.node('status').textContent,/出战槽 2.*成功结果.*效果状态未知/);assert.doesNotMatch(x.node('status').textContent,/本人效果开始|6 秒|6000/);
 }
});
test('strict six-field receipt cannot cross target or caster identities or borrow owner/self success',async()=>{
 const edits=[o=>o.kind='pet_positive',o=>o.kind='pet_positive_self',o=>o.status='confirmed',o=>o.effect_observed=true,o=>o.mp_observed=false,o=>o.result_observed=false,o=>o.raw_result=14,o=>o.target.kind=0,o=>o.target.kind=2,o=>o.target.generation++,o=>o.target.resource++,o=>o.target.level++,o=>o.target.id++,o=>o.target.entry_generation++,o=>o.target.extra=1,o=>o.caster.generation++,o=>o.epoch++,o=>o.request_id='wrong',o=>o.expected.cost=15,o=>o.write_started_ms=null,o=>o.cooldown_until++];
 for(const key of Object.keys(otherTarget())){edits.push(o=>delete o.target[key]);edits.push(o=>o.target[key]=true)}
 const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];for(const edit of edits){const o=op(r.body,'result_observed');edit(o);x.event(o);assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true)}x.event(op(r.body,'result_observed'));r.resolve({});await p;
});
test('target or caster replacement rejects late success yet matching unconfirmed retires attribution',async()=>{
 for(const which of [0,1]){const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(op(r.body));x.ui.world.pets['0:'+which].generation++;x.event(op(r.body,'result_observed'));assert.equal(x.ui.operation.status,'pending');x.event(op(r.body,'unconfirmed'));assert.equal(x.ui.operation.status,'unconfirmed');assert.equal(x.refreshes,1);r.resolve({});await p;assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true)}
});
test('failed, resisted, rejected and unknown results freeze and do not reopen after late HTTP',async()=>{
 for(const status of ['result_observed','failed','resisted','rejected','unconfirmed'])for(const reject of [false,true]){
  const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.event(op(r.body,status));x.event(op(r.body));x.event(op(r.body,'result_observed'));if(reject)r.reject(Error('private'));else r.resolve(op(r.body,'result_observed'));await p;
  assert.equal(x.ui.operation.status,status);assert.equal(x.ui.busy,status==='unconfirmed');assert.equal(x.refreshes,status==='unconfirmed'?1:0);assert.equal(x.calls.length,1);
 }
});
test('unknown HTTP refreshes once; no HTTP receipt confirms; target modes share caster CD and IDs',async()=>{
 const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];r.resolve(op(r.body,'result_observed'));await p;assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);assert.equal(x.refreshes,1);await x.ui.confirm();assert.equal(x.calls.length,1);
 x.event(op(r.body,'result_observed'));x.ui.selectTarget('self_pet');assert.equal(x.ui.select(),false);x.ui.selectTarget('owner');assert.equal(x.ui.select(),false);x.ui.selectTarget('other_pet');choosePet(x,2);assert.equal(x.ui.select(),false);x.now=5100.5;assert.equal(x.ui.select(),true);x.uuid=r.body.request_id;await x.ui.confirm();assert.equal(x.calls.length,1);
 x.ui.select();x.uuid='next-target';const q=x.ui.confirm(),b=x.calls[1];x.event(op(r.body,'result_observed'));assert.equal(x.ui.operation,null);x.event(op(b.body,'failed'));b.resolve({});await q;assert.equal(x.ui.operation.target.kind,2);
});
test('old stream/epoch, late HTTP and prior history cannot resend or complete a new connection',async()=>{
 const x=choose(setup());x.ui.select();const p=x.ui.confirm(),r=x.calls[0];x.live.generation++;x.live.ready=false;x.ui.event({type:'phase',phase:'connecting'});assert.equal(x.ui.busy,true);x.live.ready=true;const s=state();s.last_event_id=20;x.ui.sync(s);x.event(op(r.body,'result_observed'),{id:21},1);r.reject(Error('old'));await p;assert.equal(x.ui.operation,null);assert.equal(x.refreshes,0);
 x.live.epoch=4;s.epoch=4;s.last_event_id=22;s.world.skill_effects.epoch=4;s.pet_positive_operation={...op(r.body,'unconfirmed'),prior_session:true};x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.previous.kind,'pet_positive_other');assert.equal(x.ui.busy,false);assert.match(x.node('status').textContent,/新登录不会补记/);assert.equal(x.calls.length,1);
});
test('refresh begins in owner mode and displays current receipt as history facts without replay',()=>{
 const s=state(),b={epoch:3,request_id:'snapshot',caster:caster(0),target:otherTarget(1)};s.pet_positive_operation=op(b,'result_observed');const x=setup(s);assert.equal(x.ui.targetMode,'owner');assert.equal(x.ui.operation.kind,'pet_positive_other');assert.equal(x.calls.length,0);assert.equal(x.node('other-target').hidden,true);assert.match(x.node('status').textContent,/出战槽 2.*效果状态未知/);
});
test('withdrawn target is not silently replaced by remaining eligible pet',()=>{
 const x=choose(setup());choosePet(x,1);x.ui.select();const c=caps();c.other_pet_casters=[otherRow(0,[otherTarget(2)])];x.stateEvent(c);assert.equal(x.ui.preview,null);assert.equal(x.ui.otherSlot,1);assert.equal(x.ui.select(),false);choosePet(x,2);assert.equal(x.ui.select(),true);x.ui.selectCaster(1);assert.equal(x.ui.preview,null);assert.equal(x.ui.select(),false);
});
(async()=>{for(const [name,fn]of tests){await fn();console.log('ok - '+name)}console.log(`${tests.length} T1088 pet-positive other UI synthetic tests passed`)})().catch(error=>{console.error(error);process.exitCode=1});
