'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {RemakeConnection,validEconomy}=require('../../web/src/core/connection.js');
const talk=(revision,target='merchant:90',branch='buy',near=true)=>({revision,target,branch,near,expires:120100});
function tab(t){
 const old=global.sessionStorage,posts=[];
 global.sessionStorage={getItem:()=>null,setItem(){},removeItem(){}};
 t.after(()=>{global.sessionStorage=old});
 const net=new RemakeConnection({show(){},lock(){}});
 net.connected=true;
 const publish=(contact,contact_seq=contact.revision)=>{
  net.publish({epoch:1,version:8,entry_generation:1,phase:'online',ready:true,features:['game'],
   world:{map:'057',clock:{server_tick:100},motion:{moving:false},player:{id:'actor',stats:{hp:10}},
    game:{contact,contact_seq,version:7,economy:{vault:[{id:'pass'}],shop:{near:true},storage:{near:true}},
     pets:{near:true,list:[{id:'rabbit',place:'vault'}]}}}});
 };
 net.request=async(path,body)=>{
  assert.equal(path,'game');posts.push(body);
  return {request_id:body.request_id,version:8,result:'已办'};
 };
 publish(null,0);
 return {net,publish,posts};
}
test('a successful NPC selection waits for the matching stream projection and never submits on approach',async t=>{
 const {net,publish}=tab(t);
 const reply=talk(4,'merchant:90','',false);
 net.request=async()=>reply;
 const pending=net.npc('open','merchant:90');
 await Promise.resolve();
 publish(talk(3,'merchant:90','',true));
 assert.equal(net.contact,null);
 publish({...reply,near:true});
 assert.ok((await pending).near);
 publish(null,5);
 publish(talk(6,'merchant:90','',true));
 assert.equal(net.contact,null);
});
test('a skipped revision, newer branch or lost connection cannot revive an in-flight HTTP choice',async t=>{
 for(const mode of ['retire','change','stop']){
  const {net,publish}=tab(t);
  const reply=talk(3,'merchant:90','');
  net.request=async()=>reply;
  const pending=net.npc('open',reply.target);
  await Promise.resolve();
  if(mode==='stop')net.stop();
  else if(mode==='change')publish(talk(4,'merchant:90','buy'));
  else publish(null,4);
  await assert.rejects(pending,{code:'STALE_NPC'});
  assert.equal(net.contact,null);
 }
});
test('late clerk replies and reused names cannot replace the current menu',async t=>{
 const {net,publish}=tab(t);
 const reply=talk(1,'clerk:85','');
 let release;
 net.request=()=>new Promise(resolve=>{release=resolve});
 const before=net.npc('open',reply.target);
 publish(reply);
 const newer=talk(2,'clerk:86','');
 net.request=async()=>newer;
 publish(newer);
 await net.npc('open',newer.target);
 release(reply);
 await assert.rejects(before,{code:'STALE_NPC'});
 assert.deepEqual(net.contact,newer);
});
test('only the exact counter, journey and branch can use a fresh revision',async t=>{
 const {net,publish,posts}=tab(t);
 let rev=0;
 for(const [key,branch,yes,no] of [
  ['merchant:90','buy',[['buy','merchant:90']],[['buy','merchant:57'],['buy','57'],['sell','merchant:90']]],
  ['merchant:33','sell',[['sell','merchant:33']],[['buy','merchant:33'],['sell','57']]],
  ['maker:48','workshop',[['craft','maker:48']],[['craft','maker:49'],['enhance','maker:48']]],
  ['merchant:80','workshop',[['craft','merchant:80'],['enhance','merchant:80']],[['craft','57']]],
  ['clerk:86','storage',[['pet_vault'],['pet_team',null,'rabbit'],['expire_item',null,'pass'],['deposit','clerk:86'],['bank_out','clerk:86']],
   [['bank_out','84'],['withdraw','clerk:85']]],
  ['mixer:42','pet',[['pet_revive']],[['pet_read'],['pet_mix']]],
  ['mixer:41','pet',[['pet_read'],['pet_mix'],['pet_revive']],[['pet_vault']]],
  ['guide:1149','to:113',[['journey','guide:1149','113']],[['journey','guide:1150','113'],['passage','guide:1149','113'],['journey','guide:1149','035']]],
  ['home:24','home',[['set_home','home:24','057']],[['set_home','home:25','057']]]
 ]){
  net.contact=talk(++rev,key,branch);
  publish(net.contact);
  for(const [action,npc,target]of [...yes,...no])await net.game(action,{npc,target,contact_revision:555});
  assert.deepEqual(posts.map(r=>[r.action,r.contact_revision]),yes.map(([action])=>[action,rev]),key);
  posts.length=0;
 }
});
test('the sparse local shelf requires a matching projected contact and unique priced slots',()=>{
 const base={npc:'57',near:true,cell:[1,1],expires:12,quote:'old',lines:[]};
 const lines=[{slot:32,price:'100',kind:806},{slot:35,price:'100',kind:806}];
 const counter={...base,revision:7,npc:'merchant:90',lines};
 const e={shop:base,storage:base,gear:{},vault:[],effective:{},bank:'0',items:{806:{limit:1,sell:'0'}}};
 const check=(patch={},contact=talk(7))=>validEconomy({contact,economy:{...e,counter:{...counter,...patch}}});
 assert.ok(check());
 for(const patch of [{npc:'merchant:57'},{revision:8},{near:false},{lines:[lines[0],lines[0]]},
  {lines:[{...lines[0],kind:777}]},{lines:[{...lines[0],price:'0'}]},{lines:[{...lines[0],price:100}]}])assert.equal(check(patch),false);
 assert.equal(check({},null),false);
});
