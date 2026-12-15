// Offline regressions for the browser's independent session adapter.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
(async()=>{
 // A delayed HTTP fallback must belong to the same stream and map entry.
 {
  let reads=0,timer=0,active=new Map();
  const local={window:{},setTimeout:(fn,ms)=>{assert.equal(ms,3500);active.set(++timer,fn);return timer},
   clearTimeout:id=>active.delete(id)};
  vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'),local);
  const live=new local.window.LiveConnection(()=>{},()=>{},()=>{});
  Object.assign(live,{generation:2,epoch:4,entryGeneration:9,ready:true});
  const install=()=>live.waitForAreaReceipt(()=>reads++);
  install();install();assert.equal(active.size,1);active.get(timer)();assert.equal(reads,1);
  for(const field of ['generation','epoch','entryGeneration']){
   install();live[field]++;active.get(timer)();assert.equal(reads,1);
  }
  install();const late=active.get(timer);live.close();late();
  assert.equal(active.size,0);assert.equal(reads,1);
 }
 let applied=[],hydrated=[],events=[];
 const c=new window.LiveConnection(s=>hydrated.push(s.epoch),e=>applied.push(e),()=>{},e=>events.push(e));
 const state={mode:'standalone',ready:true,phase:'online',epoch:1,metrics:[],world:{clock:{source:'map_entry',server_tick:500,received_ms:100}},latest:[0,1,2,3].map(slot=>({slot,target:[10,10]}))};
 await c.sync(state,c.generation);c.post=async()=>({request_id:1});
 await c.move([[14,14],[13,13],[10,10],[11,11]]);
 assert.deepEqual([...c.pending],[0,1,3]);
 for(const [id,slot,target]of [[1,0,[14,14]],[2,1,[13,13]],[3,3,[11,11]]])await c.event({id,epoch:1,type:'update',slot,target});
 assert.equal(c.pending.size,0);
 await c.event({id:4,epoch:1,type:'phase',phase:'reconnecting'});
 await assert.rejects(()=>c.move([[10,10],[10,10],[10,10],[10,10]]));
 await c.event({id:5,epoch:2,type:'snapshot',state:{...state,epoch:2}});
 await c.event({id:6,epoch:1,type:'update',slot:0,target:[99,99]});
 assert.equal(applied.length,3);assert.deepEqual(hydrated,[1,2]);assert.equal(c.pending.size,0);
 const count=events.length;
 for(const type of ['combat','inventory_delta','drop','pickup','entity_state','storage_pet_operation','hero_revival'])await c.event({id:++c.lastId+1,epoch:1,type});
 assert.equal(events.length,count,'old gameplay events must be discarded');
 await c.event({id:c.lastId+1,epoch:2,type:'storage_pet_operation',operation:{status:'pending'}});
 assert.equal(events.length,count+1);assert.equal(events.at(-1).type,'storage_pet_operation');
 c.bridgeNow=()=>125;assert.equal(c.serverNow(),525);
 // A page can lose SSE while textures or its initial snapshot are still loading.
 const sources=[];
 global.EventSource=class {constructor(){sources.push(this)} close(){this.closed=true}};
 let release,entered;
 const enteredPromise=new Promise(r=>entered=r),hold=new Promise(r=>release=r);
 let slow=true,logins=0;
 const d=new window.LiveConnection(async(s,valid)=>{if(slow){entered();await hold}if(valid())hydrated.push('current')},()=>{},()=>{});
 d.get=async path=>path==='/api/config'?{mode:'standalone',token:'test'}:{...state,last_event_id:100};
 d.post=async()=>{logins++;return {}};
 await d.connect();const source=sources.at(-1),opening=source.onopen();await enteredPromise;
 source.onerror();release();await opening;
 assert.equal(d.ready,false,'a disconnected stream must not be revived by late hydration');
 slow=false;await source.onopen();assert.equal(d.ready,true);
 const last=d.lastId;source.onerror();await d.event({type:'update',id:last+1,epoch:1,slot:0,target:[99,99]},d.generation,()=>false);
 assert.equal(d.lastId,last,'invalidated stream events must not advance the cursor');
 d.close();
 // One failed state GET must not leave an open stream buffering forever.
 const retry=new window.LiveConnection(()=>{},()=>{},()=>{});let fail=true;
 retry.get=async path=>{if(path==='/api/config')return {mode:'standalone',token:'test'};if(fail){fail=false;throw Error('temporary state error')}return {...state,last_event_id:101}};
 retry.post=async()=>{logins++;return {}};
 await retry.connect();const failedSource=sources.at(-1);await failedSource.onopen();
 assert.equal(failedSource.closed,true);assert.equal(retry.ready,false);
 await new Promise(r=>setTimeout(r,300));const recoveredSource=sources.at(-1);
 assert.notEqual(recoveredSource,failedSource);await recoveredSource.onopen();assert.equal(retry.ready,true);
 assert.equal(logins,2,'snapshot retries must not send another game login');
 const priorGeneration=retry.generation;retry.refresh();assert.equal(recoveredSource.closed,true);assert.equal(retry.ready,false);assert(retry.generation>priorGeneration);
 await sources.at(-1).onopen();assert.equal(retry.ready,true);assert.equal(logins,2,'explicit snapshot refresh must not send login or replay economic intents');retry.close();
 const transport=new window.LiveConnection(()=>{},()=>{},()=>{});
 global.fetch=async()=>({ok:false,json:async()=>({error:'local validation rejected'})});
 await assert.rejects(transport.post('/api/core/pickup',{}),e=>e.serverRejected===true&&e.message==='local validation rejected');
 global.fetch=async()=>{throw Error('network interrupted')};
 await assert.rejects(transport.post('/api/core/pickup',{}),e=>e.serverRejected===undefined);
 const combat=new window.LiveConnection(()=>{},()=>{},()=>{});combat.mode='standalone';
 const command={epoch:68,target:'4:26',actor:1,generation:5,expected_target:{resource:14,entry_generation:31}};
 const rejection={error:'target changed',sent:false,reason:'attack_target_changed',epoch:68,target:'4:26',actor:1,generation:5,...command.expected_target};
 const refuses=async(path,status,value,expected)=>{
  global.fetch=async()=>({ok:false,status,json:async()=>value});
  await assert.rejects(combat.post(path,command),e=>e.serverRejected===expected&&e.attackTargetChanged===expected);
 };
 await refuses('/api/attack',409,rejection,true);
 for(const key of Object.keys(rejection).filter(k=>k!=='error')){
  await refuses('/api/attack',409,{...rejection,[key]:undefined},undefined);
  await refuses('/api/attack',409,{...rejection,[key]:true},undefined);
 }
 await refuses('/api/stop',409,rejection,undefined);
 await refuses('/api/attack',500,rejection,undefined);
 await refuses('/api/attack',409,{error:'target changed'},undefined);
 combat.mode='proxy';await refuses('/api/attack',409,rejection,undefined);
 // T136: full owner rosters and sparse actor identity are one atomic projection.
 const row=(storage,slot,generation)=>({storage,slot,generation,variant:0,stats:[1,2],origin:{slot},hp:42});
 const actor=(slot,generation,motion_revision=0)=>({slot,generation,motion_revision,cell:[10,10],target:[10,10],budget:5});
 const ownerState=()=>({...state,epoch:10,world:{...state.world,pet_roster_revision:1,pets:{'0:2':row(0,2,7),'1:4':row(1,4,8)}},latest:[{slot:0,generation:0,target:[10,10]},actor(3,7)]});
 // One connection can change entries. Even an identical pet slot, resource
 // and generation are insufficient to move, retire or heal a new occupant.
 {
  let updates=0,changes=0;
  const live=new window.LiveConnection(()=>{},()=>updates++,()=>{},e=>{if(e.type==='owner_pets')changes++});
  const state=ownerState();
  state.entry_generation=12;
  state.world.pet_roster_entry_generation=12;
  await live.sync(state,live.generation);
  live.pending.add(3);
  const move={id:2,type:'update',epoch:10,...actor(3,7,1),target:[12,11]};
  const ack={...move,id:1,type:'wire_update',slot:0,generation:0,rtt_ms:12,request_id:9};
  const pets={...live.ownerPets};delete pets['0:2'];
  const remove={id:3,type:'owner_pets',epoch:10,revision:2,pets,actors_added:[],
   actors_removed:[{slot:3,generation:7}],pending_cancelled_slots:[3]};
  const before=JSON.stringify([live.motion.get(3),live.ownerPets,live.metrics]);
  for(const tag of [11,13,true,'12',null,undefined]){
   for(const event of [ack,move,remove]){
    const delayed={...event};
    if(tag!==undefined)delayed.entry_generation=tag;
    await live.event(delayed);
   }
   assert.equal(JSON.stringify([live.motion.get(3),live.ownerPets,live.metrics]),before,'old entry '+tag);
   assert.equal(live.lastId,0);assert.ok(live.pending.has(3));
   assert.equal(updates+changes,0);
  }
  for(const tag of [11,true,null,0]){
   const invalid=structuredClone(state);
   invalid.world.pet_roster_entry_generation=tag;
   await assert.rejects(live.sync(invalid,live.generation),/Invalid owner pet state/);
   assert.equal(live.entryGeneration,12);assert.ok(live.ready&&live.pending.has(3));
  }
  for(const extra of [{map_collision:{entry_generation:11}},{map:'057'}]){
   const invalid=structuredClone(state);
   invalid.map='003';
   Object.assign(invalid.world,{map:'003'},extra);
   await assert.rejects(live.sync(invalid,live.generation),/Invalid owner pet state/);
   assert.equal(live.entryGeneration,12);assert.ok(live.ready&&live.pending.has(3));
  }
  await live.event({...ack,entry_generation:12});
  assert.equal(live.metrics.at(-1).rtt_ms,12);
  await live.event({...move,entry_generation:12});
  assert.equal(updates,1);assert.ok(!live.pending.has(3));
  await live.event({...remove,entry_generation:12});
  assert.equal(changes,1);assert.equal(live.ownerRevision,2);
  assert.deepEqual(live.slots,[0]);
  const leaving=structuredClone(state);
  Object.assign(leaving,{ready:false,phase:'transitioning',entry_generation:13});
  await live.sync(leaving,live.generation);
  assert.equal(live.ready,false);
  await live.event({...move,id:4,entry_generation:13});
  assert.equal(updates,1);
 }
 for(const change of ['hp','mp','loss','cap','origin','other','gap','packet','double']){
  const live=new window.LiveConnection(()=>{},()=>{},()=>{},()=>{}),s=ownerState();
  Object.assign(s.world.pets['0:2'],{projection_revision:3,stats_current:true,provenance:'packet',
   stats:[1,2,3,4,5,6,7,8,9,10,42,10,48,12]});
  await live.sync(s,live.generation);
  const pets=structuredClone(live.ownerPets),r=pets['0:2'];
  r.projection_revision++;r.provenance='stat_delta';
  if(change==='mp'||change==='double')r.stats[11]++;
  if(change!=='mp')r.hp=r.stats[10]+=change==='loss'?-1:1;
  if(change==='cap')r.stats[12]++;
  if(change==='other')pets['1:4'].hp++;
  if(change==='origin')r.origin.slot++;
  const event={type:'owner_pets',opcode:change==='packet'?0xbc:0xbd,id:live.lastId+1,epoch:10,
   revision:change==='gap'?3:2,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]};
  await live.event(event);
  assert.equal(live.ownerRevision,event.revision);
  assert.equal(live.recoverySince,['hp','mp'].includes(change)?1:event.revision,change);
 }
 let ownerUpdates=[],ownerEvents=[],callbackState;
 const owner=new window.LiveConnection(()=>{},e=>ownerUpdates.push(e),()=>{},e=>{
  ownerEvents.push(e);
  if(e.type==='owner_pets')callbackState={revision:owner.ownerRevision,slots:[...owner.slots],pending:[...owner.pending],pets:copy(owner.ownerPets)};
 });
 const copy=value=>JSON.parse(JSON.stringify(value));
 const observed=()=>copy({revision:owner.ownerRevision,pets:owner.ownerPets,motion:[...owner.motion],targets:[...owner.targets],slots:owner.slots,pending:[...owner.pending],received:owner.received,lastId:owner.lastId,ready:owner.ready,epoch:owner.epoch,updates:ownerUpdates,events:ownerEvents});
 const initial=ownerState();await owner.sync(initial,owner.generation);
 assert.equal(owner.ownerRevision,1);assert.deepEqual(owner.slots,[0,3]);
 initial.world.pets['0:2'].stats[0]=999;initial.latest[1].cell[0]=99;
 assert.equal(owner.ownerPets['0:2'].stats[0],1);assert.equal(owner.motion.get(3).cell[0],10,'snapshot input cannot mutate transport copies');
 const ownerEvent=(changes={})=>({type:'owner_pets',id:owner.lastId+1,epoch:10,revision:owner.ownerRevision+1,pets:copy(owner.ownerPets),actors_added:[],actors_removed:[],pending_cancelled_slots:[],...changes});
 const beforeStats=owner.motion.get(3);owner.pending=new Set([0,3]);
 const stats=ownerEvent();stats.pets['0:2'].hp=30;await owner.event(stats);
 assert.equal(owner.motion.get(3),beforeStats,'same-generation stats preserve motion object and route');
 assert.deepEqual([...owner.pending],[0,3]);assert.equal(owner.ownerPets['0:2'].hp,30);
 stats.pets['0:2'].stats[0]=999;assert.equal(owner.ownerPets['0:2'].stats[0],1);
 const malformed=[
  e=>e.revision=true,e=>e.revision=Number.MAX_SAFE_INTEGER+1,e=>e.revision=2.5,
  e=>e.pets=null,e=>e.pets=[],e=>e.pets['0:2'].slot=1,e=>e.pets['0:2'].generation=8,
  e=>e.pets['1:4'].storage=2,e=>e.pets['1:4'].slot=20,e=>e.pets['1:4'].generation=0,
  e=>e.actors_added=null,e=>e.actors_removed={},e=>e.pending_cancelled_slots=null,
  e=>e.actors_removed=[{slot:3,generation:6}],e=>e.actors_removed=[{slot:0,generation:0}],
  e=>e.actors_removed=[{slot:3,generation:7},{slot:3,generation:7}],
  e=>e.actors_removed=[{slot:3,generation:7}], // active row left dangling
  e=>e.actors_added=[actor(3,9)],e=>e.actors_added=[actor(2,9)],
  e=>{delete e.pets['0:2']}, // motion left dangling
  e=>e.pending_cancelled_slots=[3],e=>e.pending_cancelled_slots=[0],
  e=>{e.actors_removed=[{slot:3,generation:7}];delete e.pets['0:2'];e.pending_cancelled_slots=[3,3]},
  e=>{e.actors_removed=[{slot:3,generation:7}];e.actors_added=[actor(3,7)]},
  e=>{e.pets['0:1']=row(0,1,9);e.actors_added=[actor(2,9),actor(2,9)]},
  e=>{e.pets['0:1']=row(0,1,9);e.actors_added=[{...actor(2,9),motion_revision:-1}]},
  e=>{e.pets['0:1']=row(0,1,9);e.actors_added=[{...actor(2,9),cell:[true,2]}]},
 ];
 for(const mutate of malformed){const event=ownerEvent(),before=observed();mutate(event);await assert.rejects(owner.event(event),{message:'Invalid owner pet state'});assert.deepEqual(observed(),before,'malformed owner delta must be atomic')}
 for(const change of [{epoch:9},{epoch:11},{epoch:undefined},{revision:owner.ownerRevision},{revision:0}]){
  const before=observed();await owner.event(ownerEvent({...change,pets:null}));assert.deepEqual(observed(),before,'stale owner event changes nothing');
 }
 for(const [generation,valid] of [[owner.generation-1,()=>true],[owner.generation,()=>false]]){
  const before=observed();await owner.event(ownerEvent(),generation,valid);assert.deepEqual(observed(),before);
 }
 owner.ready=false;let before=observed();await owner.event(ownerEvent({pets:null}));assert.deepEqual(observed(),before);owner.ready=true;
 const removal=ownerEvent({pets:{'1:4':row(1,4,8)},actors_removed:[{slot:3,generation:7}],pending_cancelled_slots:[3]});
 await owner.event(removal);
 assert.deepEqual(owner.slots,[0]);assert.equal(owner.motion.has(3),false);assert.equal(owner.targets.has(3),false);
 assert.deepEqual([...owner.pending],[0]);assert.equal(owner.received.length,0);assert.equal(ownerUpdates.length,0,'removal is cancellation, never ACK');
 assert.deepEqual(callbackState.slots,[0]);assert.deepEqual(callbackState.pending,[0]);assert.equal(callbackState.revision,owner.ownerRevision,'callbacks see committed state');
 const reuse=ownerEvent({pets:{...owner.ownerPets,'0:2':row(0,2,9)},actors_added:[actor(3,9)]});await owner.event(reuse);
 assert.deepEqual(owner.slots,[0,3]);reuse.actors_added[0].cell[0]=99;assert.equal(owner.motion.get(3).cell[0],10);
 owner.pending.add(3);
 const motionState=()=>copy({motion:[...owner.motion],targets:[...owner.targets],received:owner.received,pending:[...owner.pending],updates:ownerUpdates});
 for(const changes of [{generation:7},{generation:undefined},{motion_revision:0},{motion_revision:-1},{motion_revision:true},{motion_revision:Number.MAX_SAFE_INTEGER+1},{epoch:9},{epoch:11},{epoch:undefined},{slot:2}]){
  const prior=motionState();await owner.event({type:'update',id:owner.lastId+1,epoch:10,...actor(3,9,1),target:[15,15],...changes});assert.deepEqual(motionState(),prior,'obsolete motion cannot ACK or recreate a slot');
 }
 await owner.event({type:'update',id:owner.lastId+1,epoch:10,...actor(3,9,1),target:[15,15]});
 assert.equal(ownerUpdates.length,1);assert.equal(owner.received.length,1);assert.deepEqual([...owner.pending],[0]);
 before=motionState();await owner.event({type:'update',id:owner.lastId+1,epoch:10,...actor(3,9,1)});assert.deepEqual(motionState(),before);
 await owner.event({type:'update',id:owner.lastId+1,epoch:10,slot:0,generation:0,motion_revision:1,target:[12,12]});
 assert.equal(ownerUpdates.length,2);assert.equal(owner.pending.size,0,'initial owner generation zero accepts first revision');
 const replacement=ownerEvent({pets:{'0:2':row(0,2,10)},actors_removed:[{slot:3,generation:9}],actors_added:[actor(3,10)]});
 await owner.event(replacement);assert.equal(owner.motion.get(3).motion_revision,0);assert.equal(owner.motion.get(3).generation,10);
 for(const mutate of [s=>s.world.pet_roster_revision=-1,s=>s.world.pets=null,s=>s.latest.push(actor(3,7)),s=>s.latest.pop(),s=>s.world.pets['0:2'].generation=99]){
  const invalid=ownerState();mutate(invalid);const prior=observed();await assert.rejects(owner.sync(invalid,owner.generation),{message:'Invalid owner pet state'});assert.deepEqual(observed(),prior,'invalid snapshot leaves previous projection intact');
 }
 owner.close();assert.equal(owner.ownerRevision,null);assert.deepEqual(owner.ownerPets,{});assert.equal(owner.motion.size,0);assert.equal(owner.pending.size,0);
 await owner.sync(state,owner.generation);assert.equal(owner.ownerRevision,null);assert.deepEqual(owner.ownerPets,{});
 const updatesBefore=ownerUpdates.length;
 await owner.event({type:'update',id:owner.lastId+1,epoch:1,slot:2,target:[20,20]});assert.equal(ownerUpdates.length,updatesBefore+1,'legacy existing motion remains compatible');
 await owner.event({type:'update',id:owner.lastId+1,epoch:1,slot:9,target:[20,20]});assert.equal(owner.motion.has(9),false,'legacy unknown motion also stays absent');
 await owner.event(ownerEvent({epoch:1}));assert.equal(owner.ownerRevision,null,'legacy snapshots do not opt into owner deltas');owner.close();
 // Local pending exists before POST/server pending; the diagnostic server
 // cancellation list can therefore be empty when an actor is removed.
 let finishMove,localUpdates=0;
 const localOnly=new window.LiveConnection(()=>{},()=>localUpdates++,()=>{}),localState=ownerState();
 localState.world.pets['0:0']=row(0,0,11);localState.latest.push(actor(1,11));
 await localOnly.sync(localState,localOnly.generation);
 localOnly.post=()=>new Promise(resolve=>finishMove=resolve);
 const moving=localOnly.move([[11,11],[12,12],[13,13]]);
 assert.deepEqual([...localOnly.pending],[0,1,3],'move records local waits before the POST resolves');
 const localPets=copy(localOnly.ownerPets);delete localPets['0:2'];
 await localOnly.event({type:'owner_pets',id:1,epoch:10,revision:2,pets:localPets,actors_added:[],actors_removed:[{slot:3,generation:7}],pending_cancelled_slots:[]});
 assert.deepEqual([...localOnly.pending],[0,1],'removal cancels the local wait even when the server cancellation list is empty');
 await localOnly.event({type:'owner_pets',id:2,epoch:10,revision:3,pets:{...localPets,'0:2':row(0,2,12)},actors_added:[actor(3,12)],actors_removed:[],pending_cancelled_slots:[]});
 assert.deepEqual(localOnly.slots,[0,1,3]);assert.deepEqual([...localOnly.pending],[0,1],'sparse slot reuse cannot inherit the old generation wait');
 assert.equal(localOnly.received.length,0);assert.equal(localUpdates,0,'local cancellation and reuse do not manufacture ACKs');
 finishMove({request_id:1});await moving;assert.deepEqual([...localOnly.pending],[0,1]);localOnly.close();
 console.log('Owner pet transport: sparse snapshot, stats, removal/reuse, atomic malformed rejection, epoch/generation/revision isolation, legacy and close passed');
 console.log('Browser session: unchanged-pet ACK exclusion, disconnect freeze, epoch isolation, entry clock, SSE hydration races and snapshot retry passed');
})().catch(e=>{console.error(e);process.exitCode=1});
