'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {checkState,RemakeConnection}=require('../../web/src/core/connection.js');

const post={target:'143',npc:'story:143:248',confirm:true,key:'bat',slot:0};
const site={id:143,person:248,key:post.npc,cell:[145,192],stand:[143,190],map:'057',mode:'finish',
 name:'合成员',label:'测试',near:true,pages:[{text:'收取核心',answer:'确定'}]};
function snapshot(story=[site]){
 return {phase:'online',ready:true,epoch:1,version:3,selection_id:1,last_event_id:2,entry_generation:1,
  characters:[{id:'paper'}],features:['game'],world:{map:'057',
   player:{id:'paper',map:'057',cell:[91,110],stats:{hp:1,mp:1},gold:'0',experience:'0'},
   game:{version:7,points:0,max_hp:1,max_mp:1,story,quests:{rows:[]}}}};
}
test('only safe station arrays with distinct people and readable replies reach NPC projection',()=>{
 const old=snapshot();delete old.world.game.story;
 assert.equal(checkState(old),old);
 const look={...site,id:0,mode:'look',key:'story:0:248'};
 for(const valid of [[],[site],[look],[{...site,mode:'step',step:'read'}]]){
  const s=snapshot(valid);
  assert.equal(checkState(s),s);
 }
 for(const value of [{},null,'',true,[null],[site,site],[{...site,map:'002'}],[{...site,stand:[-1,0]}],
  [{...site,id:144}],[{...site,pages:[]}],[{...site,pages:[{}]}],[{...site,pages:[{text:'问',answer:' '}]}],
  [{...site,mode:'step'}],[{...look,mode:'start'}]]){
  assert.throws(()=>checkState(snapshot(value)),/entry/);
 }
});

function tab(t){
 const records=new Map(),old=global.sessionStorage;
 global.sessionStorage={getItem:k=>records.get(k),setItem:(k,v)=>records.set(k,v),removeItem:k=>records.delete(k)};
 const c=new RemakeConnection({show(){},lock(){}});
 c.connected=true;c.installationId='test';c.contentID='active';c.schema='015';
 t.after(()=>{c.stop();global.sessionStorage=old});
 const enter=()=>{
  c.publish(snapshot());
  c.contact={target:post.npc,branch:'finish',near:true,revision:4,expires:120100};
 };
 return {c,records,enter};
}
test('bad story replies require a successful lookup against the original order, even if the stream advanced',async t=>{
 const {c,records,enter}=tab(t);
 for(const bad of [{version:0},{version:9},{result:''},{result:' \n '},{version:0,result:''}]){
  enter();
  const calls=[];
  let sent;
  c.request=async(path,body)=>{
   calls.push(path);
   if(body){
    sent=body;
    assert.equal(body.asset_version,7);
    c.state.world.game.version=16;
    return {request_id:body.request_id,version:8,result:'确认',...bad};
   }
   assert.equal(records.size,1);
   return {request_id:sent.request_id,version:8,result:'已核对',replayed:true};
  };
  const ack=await c.game('quest_finish',post);
  assert.equal(ack.version,8);assert.equal(ack.result,'已核对');
  assert.deepEqual(calls,['game','operations/'+sent.request_id]);
  assert.equal(records.size,0);assert.equal(c.gameOp.id,null);
 }
});
test('bad recovery data keeps the request and blocks another hand-in without issuing a second POST',async t=>{
 const {c,records,enter}=tab(t);enter();
 const paths=[];
 let valid=false;
 c.request=async path=>{
  paths.push(path);
  return {request_id:c.gameOp.id,version:valid?8:0,result:valid?'核对成功':''};
 };
 assert.equal(await c.game('quest_finish',post),undefined);
 const id=c.gameOp.id;
 assert.ok(id);assert.equal(records.size,1);
 assert.equal(c.gameOp.body.asset_version,7);
 await c.retryGame();await c.game('quest_finish',post);
 assert.deepEqual(paths,['game','operations/'+id]);
 valid=true;c.state.world.game.version=19;
 assert.equal((await c.checkGame()).version,8);
 assert.equal(records.size,0);assert.equal(c.gameOp.id,null);
});
test('a historical story claim retains its version check but never regains a reusable body',async t=>{
 const {c,records}=tab(t),key='lrmm.remake.game.v2.test.paper';
 records.set(key,JSON.stringify({schema:'015',content:'earlier',body:{
  ...post,epoch:1,request_id:'old-story',action:'quest_finish',asset_version:3}}));
 const paths=[];
 let version=8;
 c.request=async path=>{
  paths.push(path);
  return {request_id:'old-story',version,result:'已核对'};
 };
 c.publish(snapshot());await Promise.resolve();
 assert.equal(c.gameOp.id,'old-story');assert.equal(c.gameOp.readOnly,true);
 assert.equal(c.gameOp.body,null);assert.equal(records.size,1);
 await c.retryGame();
 version=4;
 assert.equal((await c.checkGame()).version,4);
 assert.deepEqual(paths,['operations/old-story','operations/old-story']);
 assert.equal(records.size,0);assert.equal(c.gameOp.id,null);
});
