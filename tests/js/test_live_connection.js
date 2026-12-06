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
 console.log('Browser session: unchanged-pet ACK exclusion, disconnect freeze, epoch isolation, entry clock passed');
})().catch(e=>{console.error(e);process.exitCode=1});
