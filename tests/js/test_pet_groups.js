'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {RemakePets}=require('../../web/src/gameplay/pets.js');
function fixture(){
 const group=Object.create(RemakePets.prototype),calls=[];
 group.game={net:{installationId:'a'.repeat(32),state:{features:['pet_group_move']},connected:true},
  w:{player:{id:'42'}},world:{move:(...v)=>calls.push(v),canvas:{dataset:{}}}};
 group.data={list:['a','b','c','dead'].map((id,slot)=>({id,slot,place:'team',hp:slot===3?0:6}))};
 group.members=new Set();group.groups={};group.list={};group.groupNote={};
 group.ui={el:()=>({})};group.paint=()=>{};
 return {group,calls};
}
test('append selection ignores duplicates, dead and foreign instances, then issues one atomic move',()=>{
 const {group,calls}=fixture();
 group.selectMembers(['a','foreign']);
 group.selectMembers(['a','c','dead'],true);
 assert.deepEqual([...group.members],['a','c']);
 group.groupWalk();
 const action=group.walk;
 group.point(action,{x:2,y:5});
 group.point(action,{x:2,y:5});
 assert.deepEqual(calls,[['pet_group_move',{members:['a','c'],x:2,y:5}]]);
});
test('disconnected, old server and replacement before release cannot send partial movement',()=>{
 const {group,calls}=fixture();
 group.selectMembers(['a','c']);
 group.game.net.state.features=[];
 group.groupWalk();
 assert.ok(!group.walk);
 group.game.net.state.features=['pet_group_move'];
 group.groupWalk();
 group.game.net.connected=false;
 group.point(group.walk,{x:2,y:5});
 group.game.net.connected=true;
 group.groupWalk();
 group.data.list[2].id='replacement';
 group.point(group.walk,{x:2,y:5});
 assert.deepEqual(calls,[]);
});
test('saved member sets bind to the installation, hero, same instance and same slot',t=>{
 const old=global.localStorage,data=new Map();
 global.localStorage={getItem:key=>data.get(key),setItem:(k,v)=>data.set(k,v)};
 t.after(()=>{global.localStorage=old});
 const {group,calls}=fixture();
 group.selectMembers(['a','b']);
 group.selectGroup(1,true);
 group.groups={};group.selectMembers([]);
 group.selectGroup(1);
 assert.deepEqual([...group.members],['a','b']);
 group.game.net.installationId='b'.repeat(32);group.selectGroup(1);
 assert.equal(group.members.size,0);
 group.game.net.installationId='a'.repeat(32);
 group.game.w.player.id='43';group.selectGroup(1);
 assert.equal(group.members.size,0);
 group.game.w.player.id='42';
 group.data.list[1].slot=2;group.selectGroup(1);
 assert.equal(group.members.size,0);
 assert.deepEqual(calls,[]);
});
