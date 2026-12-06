// Offline regressions for the browser's independent session adapter.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
(async()=>{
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
 for(const type of ['combat','inventory_delta','drop','pickup','entity_state'])await c.event({id:++c.lastId+1,epoch:1,type});
 assert.equal(events.length,count,'old gameplay events must be discarded');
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
 assert.equal(logins,2,'snapshot retries must not send another game login');retry.close();
 console.log('Browser session: unchanged-pet ACK exclusion, disconnect freeze, epoch isolation, entry clock, SSE hydration races and snapshot retry passed');
})().catch(e=>{console.error(e);process.exitCode=1});
