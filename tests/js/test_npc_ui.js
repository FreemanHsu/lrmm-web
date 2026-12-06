const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/npc-ui.js','utf8'));
(async()=>{
 const u=Object.create(window.NpcUI.prototype),notes=[];let reject;
 Object.assign(u,{v:{live:{ready:true,epoch:1,post:()=>new Promise((_,r)=>reject=r)}},generation:1,stateVersion:0,busy:false,receipts:new Map(),paint(){},status(t){notes.push(t)}});
 const old=u.run(()=>u.post('/api/npc/open',{request_id:'first'}));
 u.event({type:'npc_session',state:{dialog:{request_id:'first'}},result:{request_id:'first',status:'received'}});
 const confirmed=notes.at(-1);reject(Error('late HTTP failure'));await old;
 assert.equal(notes.at(-1),confirmed,'same-epoch A7 receipt wins over late HTTP error');
 const unreceived=u.run(()=>u.post('/api/npc/open',{request_id:'new'}));reject(Error('actual validation failure'));await unreceived;
 assert.equal(notes.at(-1),'actual validation failure','an unrelated old receipt cannot hide a real error');
 u.flow={dialog:{request_id:'closing'}};notes.length=0;const closing=u.run(()=>u.close());u.flow={};reject(Error('late close HTTP error'));await closing;assert.equal(notes.length,0,'observed closed state wins over late close error');
 const superseded=u.run(()=>u.post('/api/npc/open',{request_id:'old-unreceived'}));u.event({type:'npc_session',state:{dialog:{request_id:'other-tab-newer'}},result:{request_id:'other-tab-newer',status:'received'}});const newer=notes.at(-1);reject(Error('old unreceived HTTP error'));await superseded;assert.equal(notes.at(-1),newer,'newer authoritative menu supersedes errors from an older unreceived request');
 const pending=u.run(()=>u.post('/api/npc/open',{request_id:'old-epoch'}));u.generation++;u.v.live.epoch++;u.busy=true;notes.length=0;reject(Error('old epoch'));await pending;
 assert.equal(notes.length,0);assert.equal(u.busy,true,'old finally cannot unlock a new request');
 console.log('NPC UI: request-specific receipt precedence, real-error feedback and epoch isolation passed');
})().catch(e=>{console.error(e);process.exitCode=1});
