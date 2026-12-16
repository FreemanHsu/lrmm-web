// Offline synthetic full-contract snapshots: no gateway or original packets.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const C=require('../../web/map-collision.js'),{Navigation,Simulation}=require('../../web/navigation.js');
const sha='a'.repeat(64),b64=b=>Buffer.from(b).toString('base64');
const flags=new Uint8Array(65536),attrs=new Uint8Array(131072);
// Exercise all byte values, both kinds of padding and independent storage.
for(const size of [65536,131072]){
 const expected=Uint8Array.from({length:size},(_,i)=>i&255),encoded=b64(expected);
 const first=C.bytes(encoded,size),second=C.bytes(encoded,size);
 assert.deepEqual(first,expected);
 assert.equal(first.buffer.byteLength,size);
 first[255]=0;
 assert.deepEqual(second,expected);
 assert.throws(()=>C.bytes(encoded,size-1));
 assert.throws(()=>C.bytes(encoded+'\n',size));
 assert.throws(()=>C.bytes(encoded.replace('/','_'),size));
 const i=encoded.indexOf('=')-1,alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
 const noncanonical=encoded.slice(0,i)+alphabet[alphabet.indexOf(encoded[i])+1]+encoded.slice(i+1);
 assert.equal(atob(noncanonical),atob(encoded));
 assert.throws(()=>C.bytes(noncanonical,size));
}
const data={map:'057',width:256,height:256,region_metadata:{schema:1,map:'057',profile:C.PROFILE,static_label:0,scope:'region_geometry_and_static_label_only',source_sha256:{'map/057.xmp':sha}}};
const projection=(patch={})=>({schema:1,status:'active',map:'057',epoch:10,entry_generation:3,revision:0,profile:C.PROFILE,map_sha256:sha,width:256,height:256,flags_b64:b64(flags),metadata_b64:b64(attrs),initial_list_observed:false,complete:false,scope:C.SCOPE,...patch});
const state=(p=projection())=>({ready:true,mode:'standalone',phase:'online',epoch:10,map:'057',metrics:[],latest:[{slot:0,cell:[10,10],target:[10,10],budget:5}],world:{map:'057',map_collision:p,clock:{source:'map_entry',server_tick:1,received_ms:1}}});
const store=new C.Store({'057':data});store.snapshot(state());assert.equal(store.status,'active');
const invalid=[{schema:true},{status:'unknown'},{epoch:true},{entry_generation:1.5},{revision:-1},{profile:'other'},{map_sha256:'b'.repeat(64)},{width:255},{height:255},{complete:true},{scope:'complete'},{initial_list_observed:1},{flags_b64:b64(flags).slice(1)},{metadata_b64:b64(attrs.subarray(1))},{flags_b64:b64(flags).replace(/AA==$/,'AB==')},{flags_b64:'!'.repeat(b64(flags).length)}];
for(const patch of invalid){const prior=store.current;assert.throws(()=>store.snapshot(state(projection(patch))));assert.equal(store.current,prior)}
const changed=flags.slice();changed[10*256+11]=7;const changedAttrs=attrs.slice();changedAttrs[42]=255;changedAttrs[43]=128;
assert(store.event(projection({revision:1,flags_b64:b64(changed),metadata_b64:b64(changedAttrs)}),10));
assert.equal(store.current.flags[2571],7);assert.equal(new DataView(store.current.metadata.buffer).getUint16(42,true),33023);
for(const patch of [{revision:0},{revision:1},{epoch:9},{epoch:11},{map:'111'},{entry_generation:2},{entry_generation:4}])assert.equal(store.event(projection(patch),10),false);
store.snapshot(state());assert.equal(store.current.projection.revision,1,'older snapshot never rolls back newer SSE');
assert.equal(store.snapshot(state(projection({entry_generation:2}))),false);
store.snapshot(state(projection({entry_generation:4})));assert.equal(store.current.projection.revision,0);
assert.equal(store.event(projection({revision:99}),10),false);
const nav=new Navigation(256,256,flags),sim=new Simulation(nav,{x:10,y:10},{x:10,y:10},{petCount:0});
sim.plan(sim.player,{x:10,y:14});nav.replaceCollision(changed);sim.collisionChanged();assert.equal(nav.walkable({x:10,y:11}),false);assert(!sim.player.route.some(p=>p.x===10&&p.y===11));assert.equal(sim.updates.length,0);
nav.setNpcBlocks([[20,20]]);assert.equal(nav.flags[20*256+20],0,'legacy OR cannot override full projection');
nav.replaceCollision(flags);sim.collisionChanged();assert.equal(nav.flags[2571],0);assert(sim.player.route.length>0);
nav.clearCollision();nav.setNpcBlocks([[20,20]]);assert.equal(nav.flags[20*256+20],7);
const unavailable={schema:1,status:'unavailable',reason:'region_assets_missing',map:'057',epoch:10,entry_generation:3,revision:0,complete:false};
assert.throws(()=>store.snapshot(state(unavailable)));
const legacy=new C.Store({'057':{...data,region_metadata:undefined}});legacy.snapshot(state(unavailable));assert.equal(legacy.status,'unavailable');assert.throws(()=>legacy.snapshot(state()));
for(const region_metadata of [null,{...data.region_metadata,profile:'bad'},{...data.region_metadata,source_sha256:{}}])assert.throws(()=>new C.Store({'057':{...data,region_metadata}}).snapshot(state()));
// Actual transport hydration, current stream filtering and fail-closed handling.
global.window={MapCollision:C,MAP_WORLDS:{'057':data}};vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
(async()=>{
 let release,seen=[],posts=0;
 const live=new window.LiveConnection(async()=>{await new Promise(r=>release=r);seen.push(live.collision.current.projection.revision)},()=>{},()=>{},()=>{});
 live.post=async()=>{posts++;return {}};
 const pending=live.sync(state(),live.generation);await live.event({id:1,epoch:10,type:'map_collision',collision:projection({revision:2})});release();await pending;
 assert.deepEqual(seen,[2]);assert(live.ready);assert.equal(posts,0);
 await live.event({id:2,epoch:9,type:'map_collision',collision:projection({revision:3})});assert.equal(live.collision.current.projection.revision,2);
 await live.event({id:3,epoch:10,type:'map_collision',collision:projection({revision:3})},live.generation,()=>false);assert.equal(live.collision.current.projection.revision,2);
 await assert.rejects(live.event({id:4,epoch:10,type:'map_collision',collision:projection({revision:3,metadata_b64:'broken'})}));
 assert.equal(live.ready,false);assert.equal(live.collision.status,'invalid');assert.equal(live.collision.current.projection.revision,2);
 await assert.rejects(live.move([[11,11]]));assert.equal(posts,0);
 live.onState=()=>{};await live.sync(state(projection({revision:4})),live.generation);assert(live.ready);assert.equal(live.collision.status,'active');
 await live.event({id:5,epoch:11,type:'phase',phase:'transitioning'});assert.equal(live.collision.current,null);assert.equal(live.ready,false);
 live.close();assert.equal(live.collision.context,null);
 // Buffered SSE during hydration, same-stream reconnect, and obsolete source callbacks.
 const sources=[];global.EventSource=class {constructor(){sources.push(this)}close(){this.closed=true}};
 let slow=true,releaseStream,latestProjection=projection({revision:7}),streamEvents=0;
 const transport=new window.LiveConnection(async()=>{if(slow)await new Promise(r=>releaseStream=r)},()=>{},()=>{},e=>{if(e.type==='map_collision')streamEvents++});
 transport.get=async()=>({...state(latestProjection),last_event_id:10});
 transport.post=async()=>{posts++;return {}};
 transport.openEvents(transport.generation);const source=sources.at(-1),opening=source.onopen();
 for(let tries=0;!releaseStream&&tries<20;tries++)await new Promise(r=>setTimeout(r,1));
 assert(releaseStream);source.onmessage({data:JSON.stringify({id:11,epoch:10,type:'map_collision',collision:projection({revision:8})})});
 releaseStream();await opening;assert.equal(transport.collision.current.projection.revision,8);assert.equal(streamEvents,1);
 source.onerror();assert.equal(transport.ready,false);slow=false;latestProjection=projection({revision:9});
 await source.onopen();assert.equal(transport.collision.current.projection.revision,9);assert(transport.ready);assert.equal(posts,0);
 transport.openEvents(transport.generation);const replacement=sources.at(-1);await replacement.onopen();
 source.onmessage({data:JSON.stringify({id:99,epoch:10,type:'map_collision',collision:projection({revision:99})})});source.onerror();
 assert(transport.ready);assert.equal(transport.collision.current.projection.revision,9);transport.close();
 // A bad projection arriving during an await cannot be revived by its old snapshot.
 let finish;const waiting=new window.LiveConnection(async()=>new Promise(r=>finish=r),()=>{},()=>{});
 const hydration=waiting.sync(state(),waiting.generation);
 await assert.rejects(waiting.event({id:1,epoch:10,type:'map_collision',collision:projection({revision:1,flags_b64:'bad'})}));
 finish();await hydration;assert.equal(waiting.ready,false);waiting.close();
 console.log('Map collision: full projection validation, atomic replacement, identity/revision, legacy isolation, path replan, hydration race and fail-closed transport passed (offline synthetic)');
})().catch(e=>{console.error(e);process.exitCode=1});
