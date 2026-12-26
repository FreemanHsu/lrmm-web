'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {RemakeConnection}=require('../../web/src/core/connection.js');

test('installation ID is scoped to the accepted config and resets for older servers',async t=>{
 const saved=global.EventSource;
 global.EventSource=class{close(){}};
 const connection=new RemakeConnection({lock(){}});
 t.after(()=>{connection.stop();global.EventSource=saved});
 const valid='a1'.repeat(16);
 for(const id of [valid,undefined,valid.toUpperCase(),['a'.repeat(32)],'g'.repeat(32),valid+'0']){
  connection.request=async()=>({mode:'remake',csrf:'synthetic',installation_id:id});
  await connection.sync();
  assert.equal(connection.installationId,id===valid?valid:'');
 }
 let release;
 connection.request=()=>new Promise(resolve=>{release=resolve});
 const old=connection.sync();
 connection.stop();
 release({mode:'remake',csrf:'synthetic',installation_id:valid});
 await old;
 assert.equal(connection.installationId,'');
});

function tab(t){
 const records=new Map(),old=global.sessionStorage,calls=[];
 global.sessionStorage={getItem:k=>records.get(k)??null,setItem:(k,v)=>records.set(k,v),removeItem:k=>records.delete(k)};
 t.after(()=>{global.sessionStorage=old});
 function connect(installation,content='a',lookup=404,schema=15){
  const c=new RemakeConnection({show(){},lock(){}});
  t.after(()=>c.stop());
  c.schema=schema;c.connected=true;c.installationId=installation.repeat(32);c.contentID=content.repeat(64);
  c.request=async(path,body)=>{
   if(path==='npc')return {target:body.target,branch:body.branch,revision:body.contact_revision+1,expires:120000,near:true};
   calls.push({path,body});
   if(body)throw Error('lost');
   if(lookup===200)return {request_id:path.slice('operations/'.length),result:'原操作已提交',version:8};
   throw {status:lookup};
  };
  c.publish({ready:true,epoch:5,entry_generation:2,version:12,features:['game'],
   world:{player:{id:'9'},game:{version:7}}});
  return c;
 }
 return {connect,records,calls};
}

test('reusing an origin and actor number on a separate installation never carries a pending action',async t=>{
 const {connect,records,calls}=tab(t);
 const first=connect('1');
 await first.npc('open','pet');
 await first.npc('choose','pet','pet');
 await first.game('pet_mix',{target:'A',other:'B',confirm:true});
 const original=first.gameOp.key;
 first.stop();
 const other=connect('2');
 await other.retryGame();
 assert.equal(calls.length,2);
 assert.notEqual(other.gameOp.key,original);
 assert.equal(other.gameOp.id,null);
 assert.ok(records.has(original));
 other.stop();
 const restored=connect('1');
 await Promise.resolve();
 await restored.retryGame();
 assert.equal(calls.length,5);
 assert.deepEqual(calls[0],calls[3]);
});

test('a pending receipt from the previous build or an unscoped v1 tab can only be looked up',async t=>{
 for(const prior of ['1','']){
  const {connect,records,calls}=tab(t);
  const old=connect(prior);
  await old.npc('open','pet');
  await old.npc('choose','pet','pet');
  await old.game('pet_mix',{target:'A',other:'B',confirm:true});
  const {id,key}=old.gameOp;
  old.stop();
  const migrated=connect('1','b');
  await Promise.resolve();
  await migrated.checkGame(true);
  await migrated.retryGame();
  assert.deepEqual(calls.map(c=>c.path),['game','operations/'+id,'operations/'+id]);
  assert.match(migrated.gameOp.note,/旧请求不会重提/);
  assert.ok(records.has(key));
  migrated.stop();
  const found=connect('1','b',200);
  await Promise.resolve();
  assert.match(found.gameOp.note,/原操作已提交/);
  assert.equal(records.size,0);
  found.stop();
  const fresh=connect('1','b');
  await fresh.game('auto');
  assert.equal(calls.at(-2).path,'game');
  assert.equal(records.size,1);
  assert.ok(records.has(fresh.gameOp.key));
  assert.match(fresh.gameOp.key,/^lrmm\.remake\.game\.v2\./);
 }
});

test('an updated save schema retires retry eligibility even with the same catalog and cluster',async t=>{
 const {connect,calls}=tab(t);
 const old=connect('1');
 await old.game('auto');
 const id=old.gameOp.id;
 old.stop();
 const next=connect('1','a',404,16);
 await Promise.resolve();
 await next.retryGame();
 assert.deepEqual(calls.map(c=>c.path),['game','operations/'+id,'operations/'+id]);
 assert.match(next.gameOp.note,/旧请求不会重提/);
});
