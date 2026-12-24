'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {RemakeConnection}=require('../../web/src/core/connection.js');

async function rejected(action,code){
 const calls=[],notes=[];
 const c=new RemakeConnection({gameChanged(){notes.push(c.gameOp.note)}});
 const body={action,target:'original',request_id:'request-1'};
 c.connected=true;
 c.gameOp={id:body.request_id,key:'test-key',body};
 c.request=async(path,payload)=>{
  calls.push([path,{...payload}]);
  throw Object.assign(new Error('原有提示'),{status:409,code});
 };
 await c.checkGame(true);
 assert.deepEqual(calls,[['game',{action,target:'original',request_id:'request-1'}]]);
 assert.equal(c.gameOp.waiting,false);
 assert.equal(c.gameOp.id,null);
 assert.equal(c.gameOp.body,null);
 assert.equal(notes.length,2);
 assert.equal(notes[0],'正在等待确认…');
 return notes[1];
}

test('an invalid basic attack advises approaching within reach or choosing another target',async()=>{
 assert.equal(await rejected('attack','INVALID_TARGET'),
  '目标太远、有遮挡或已失效。点「靠近」至 5 格内再试，或重选目标。');
});

test('only basic attack with INVALID_TARGET changes its feedback',async()=>{
 for(const action of ['pet_attack','cast','quest_start','equip']){
  assert.equal(await rejected(action,'INVALID_TARGET'),'目标已失效，请重选。');
 }
 assert.equal(await rejected('attack','STALE_ASSETS'),'原有提示');
 assert.equal(await rejected('attack','FULL'),'背包已满。');
 assert.equal(await rejected('pet_grant','TOO_FAR'),'请靠近至 NPC 3 格内。');
});
