'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {RemakeConnection}=require('../../web/src/core/connection.js');

async function rejected(action,code,members){
 const calls=[],notes=[];
 const c=new RemakeConnection({gameChanged(){notes.push(c.gameOp.note)}});
 const body={action,target:'original',request_id:'request-1'};
 if(members)body.members=members;
 c.connected=true;
 c.gameOp={id:body.request_id,key:'test-key',body};
 c.request=async(path,payload)=>{
  calls.push([path,{...payload}]);
  throw Object.assign(new Error('原有提示'),{status:409,code});
 };
 await c.checkGame(true);
 assert.deepEqual(calls,[['game',{action,target:'original',request_id:'request-1',...(members?{members}:{})}]]);
 assert.equal(c.gameOp.waiting,false);
 assert.equal(c.gameOp.id,null);
 assert.equal(c.gameOp.body,null);
 assert.equal(notes.length,2);
 assert.equal(notes[0],'正在等待确认…');
 return notes[1];
}

test('an invalid basic attack advises approaching within reach or choosing another target',async()=>{
 const hero='目标太远、有遮挡或已失效。点「靠近」至 5 格内再试，或重选目标。';
 const pet='目标太远、有遮挡或已失效。按 T 核对首位宠物的射程，靠近后再试或重选目标。';
 for(const [action,members,message] of [
  ['attack',undefined,hero],['hero_attack',undefined,hero],['pet_attack',undefined,pet],
  ['group_attack',undefined,pet],['group_attack',['hero','p1'],hero],
  ['group_attack',['p1','hero'],pet],['group_attack',['p2','p1'],pet],
 ])assert.equal(await rejected(action,'INVALID_TARGET',members),message);
});

test('only basic attack with INVALID_TARGET changes its feedback',async()=>{
 for(const action of ['cast','quest_start','equip']){
  assert.equal(await rejected(action,'INVALID_TARGET'),'目标已失效，请重选。');
 }
 assert.equal(await rejected('attack','STALE_ASSETS'),'原有提示');
 assert.equal(await rejected('attack','FULL'),'背包已满。');
 assert.equal(await rejected('pet_grant','TOO_FAR'),'请靠近至 NPC 3 格内。');
});

test('only a current acknowledged move can trigger a queued field action',async()=>{
 const c=new RemakeConnection({movementError(){}});
 c.connected=true;
 c.state={ready:true,features:['move'],epoch:'one',version:9,entry_generation:1,world:{motion:{input_seq:7}}};
 const move=()=>c.move('hero_move',{x:27,y:182});
 c.request=async(path,body)=>{
  assert.equal(path,'move');
  assert.equal(body.action,'hero_move');
  return {input_seq:body.input_seq};
 };
 assert.equal(await move(),true);
 const first=move(),second=move();
 assert.equal(await first,undefined);
 assert.equal(await second,true);
 const beforeExit=move();
 c.state.entry_generation++;
 assert.equal(await beforeExit,undefined);
 c.request=async()=>{throw Object.assign(new Error('blocked'),{status:422})};
 assert.equal(await move(),undefined);
 c.connected=false;
 assert.equal(await move(),undefined);
});
