// T159 independent, offline lifecycle checks. No fetch, socket, or browser.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
const deferred=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve}};
const cases=[];
const check=(name,run)=>cases.push({name,run});

check('confirmed logout projects offline even without an SSE event',async()=>{
 const events=[],c=new window.LiveConnection(()=>{},()=>{},()=>{},e=>events.push(e));
 c.mode='standalone';c.epoch=7;c.post=async()=>({offline:true});
 await c.disconnect();
 assert(events.some(e=>e.type==='phase'&&e.phase==='offline'),'confirmed logout must clear selection UI and unlock login controls');
});

check('late logout reply cannot close a replacement stream',async()=>{
 const c=new window.LiveConnection(()=>{},()=>{},()=>{}),gate=deferred();
 c.mode='standalone';c.post=()=>gate.promise;
 const pending=c.disconnect();
 c.close(); // replacement attach/connect establishes a newer generation
 const source={closed:false,close(){this.closed=true}};
 c.source=source;const generation=c.generation;
 gate.resolve({offline:true});await pending;
 assert.equal(c.generation,generation,'old logout must not increment new generation');
 assert.equal(c.source,source);assert.equal(source.closed,false);
});

check('logout revokes local readiness before awaiting HTTP',async()=>{
 const c=new window.LiveConnection(()=>{},()=>{},()=>{}),gate=deferred();
 c.mode='standalone';c.ready=true;c.post=()=>gate.promise;
 const pending=c.disconnect();
 const readyDuringLogout=c.ready;
 gate.resolve({offline:true});await pending;
 assert.equal(readyDuringLogout,false,'world input must stop while logout is in flight');
});

check('pending snapshot hydration cannot revive readiness during logout',async()=>{
 const gate=deferred(),hydrating=deferred(),c=new window.LiveConnection(()=>hydrating.promise,()=>{},()=>{});
 c.mode='standalone';c.post=()=>gate.promise;
 const sync=c.sync({mode:'standalone',epoch:7,phase:'online',ready:true,metrics:[],latest:[],world:{clock:{source:'map_entry',server_tick:1,received_ms:1}}},c.generation);
 const pending=c.disconnect();
 hydrating.resolve();await sync;
 const readyDuringLogout=c.ready;
 gate.resolve({offline:true});await pending;
 assert.equal(readyDuringLogout,false,'old online hydration must not reopen input while logout waits');
});

(async()=>{
 let failed=0;
 for(const {name,run} of cases){try{await run();console.log('PASS '+name)}catch(e){failed++;console.error('FAIL '+name+': '+e.message)}}
 console.log(`T159 review: ${cases.length-failed}/${cases.length} passed`);
 process.exitCode=failed?1:0;
})().catch(e=>{console.error(e);process.exitCode=1});
