// Offline transport intent and stale-stream checks; no fetch or sockets.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
(async()=>{
 const events=[],posts=[],gets=[];const c=new window.LiveConnection(()=>{},()=>{},()=>{},e=>events.push(e));
 c.get=async path=>{gets.push(path);return {mode:'standalone',token:'synthetic'}};
 c.post=async(path,body)=>{posts.push([path,body]);return {}};
 c.openEvents=()=>{};
 await c.attach();assert.deepEqual(posts,[]);assert.deepEqual(gets,['/api/config']);
 await c.connect({selectCharacter:true});assert.deepEqual(posts,[['/api/login',{select_character:true}]]);
 c.epoch=7;c.ready=false;
 await c.event({id:1,epoch:7,type:'character_selection',selection:{epoch:7,selection_id:1,status:'waiting',characters:[]}});
 assert.equal(events.at(-1).type,'character_selection');const n=events.length;
 for(const [id,epoch,selection] of [[2,6,null],[3,8,null],[4,7,{epoch:6}]] )await c.event({id,epoch,type:'character_selection',selection});
 assert.equal(events.length,n);
 await c.disconnect({epoch:7,selection_id:1});assert.deepEqual(posts.at(-1),['/api/characters/cancel',{epoch:7,selection_id:1}]);
 await c.connect();assert.deepEqual(posts.at(-1),['/api/login',{}]);
 await c.disconnect();assert.deepEqual(posts.at(-1),['/api/logout',{}]);
 const count=posts.length;await assert.rejects(()=>c.connect({selectCharacter:'yes'}));assert.equal(posts.length,count);
 let release;const d=new window.LiveConnection(()=>{},()=>{},()=>{});d.mode='standalone';d.post=()=>new Promise(r=>release=r);
 const pending=d.disconnect();await assert.rejects(()=>d.disconnect());release({});await pending;
 console.log('Character selection transport: explicit login, GET-only attach, scoped cancel, old epoch isolation and duplicate logout passed');
})().catch(e=>{console.error(e);process.exitCode=1});
