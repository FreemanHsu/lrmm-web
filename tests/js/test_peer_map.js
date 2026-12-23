'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const Community=require('../../web/src/social/community.js');
const navigation=require('../../web/src/world/navigation.js');
const source=name=>fs.readFileSync(__dirname+'/../../web/'+name+'.js','utf8');
const member=(id,extra={})=>({id,online:true,map:'057',cell:[2,2],...extra});
const party=(extra={})=>({self:'1',id:'group',version:3,leader:'1',members:[member('1'),member('2')],
 incoming:[],outgoing:[],...extra});
const peer=(id='2',cell=[97,108])=>({id,cell});
function surface(){
 const calls=[],nodes={};
 const ctx={
  clearRect(){calls.length=0},drawImage(){},beginPath(){},fillRect(){},stroke(){},fill(){},
  arc(...args){calls.push(args)}
 };
 for(const key of ['panel','canvas','position','map-name','legend','status']){
  nodes['minimap-'+key]={hidden:false,textContent:'',width:560,height:280,getContext:()=>ctx,
   setAttribute(k,v){this[k]=v},getAttribute(k){return this[k]},
   replaceChildren(...items){this.textContent=items.map(x=>x.textContent).join('')}};
 }
 const document={getElementById:id=>nodes[id],createElement:()=>({style:{}})};
 const env={document,WorldNavigation:navigation,MINIMAPS:{width:280,height:140,maps:{'057':{y:0,hints:[]}}},
  Image:class{complete=true;naturalWidth=280;naturalHeight=140}};
 const context=vm.createContext(env);
 vm.runInContext(source('src/ui/minimap'),context);
 vm.runInContext(source('src/world/view'),context);
 const map=new env.MinimapUI(),canvas=nodes['minimap-canvas'];
 const state={epoch:4,entry_generation:2,map:'057',ready:true,source:'remake',routes:{markers:()=>[],edge:()=>null},
   world:{map:'057',player:{id:'1'},entities:{2:peer(),3:peer('3')}}};
 const scene={state,minimap:map,generation:7,transport:{connected:true,generation:7}};
 const frame={data:{width:256,height:256,map:'057',label:'马吉利塔'},ground:{},generation:7,liveMode:true,
  player:{cell:{x:91,y:110},pos:navigation.gridToWorld(91,110)}};
 const draw=(now=200)=>map.paint({...frame,...state,now});
 const update=entities=>{
  state.world={...state.world,entities};
  map.sync(state,7);
 };
 const show=(value,until=300)=>env.RemakeWorld.prototype.syncParty.call(scene,value,until);
 const count=n=>{
  assert.equal(calls.length,n);
  for(const text of [canvas['aria-label'],nodes['minimap-legend'].textContent]){
   if(n)assert.match(text,new RegExp('同屏队友 '+n+' 人'));
   else assert.doesNotMatch(text,/同屏队友/);
  }
 };
 map.sync(state,7);
 return {map,scene,state,draw,show,count,calls,update};
}

test('only visible current-map party members use the public scene cell, never the private roster cell',()=>{
 const {show,draw,calls,count,update,map}=surface();
 draw();count(0);
 show(party());draw();count(1);
 const expected=map.terrain.project(navigation.gridToWorld(97,108));
 assert.deepEqual(calls[0].slice(0,2),[expected.x,expected.y]);
 const prior=calls[0];
 update({2:peer('2',[110,122]),3:peer('3')});draw();count(1);
 assert.notDeepEqual(calls[0].slice(0,2),prior.slice(0,2));
 show(party({members:[member('1'),member('2'),member('3')]}));draw();count(2);
 update({2:peer('2',[91,110])});draw();count(1);
 assert.equal(calls[0][2],9,'shared tile keeps the owner marker visible');
 update({});count(0);
 update({2:peer()});draw();count(0);
 show(party());draw();count(1);
 show(null);count(0);draw();count(0);
});

test('a stale authorization, an offline member, malformed coordinates and wrong identities never mark a peer',()=>{
 const {show,draw,count,update}=surface();
 for(const change of [
  {self:'2'}, {leader:'missing'}, {version:0}, {id:''}, {incoming:null}, {outgoing:null},
  {members:[member('1'),member('2',{online:false})]}, {members:[member('1',{online:false}),member('2')]},
  {members:[member('1'),member('2',{map:'066'})]}, {members:[member('1'),member('2'),member('2')]}
 ]){
  show(party(change));draw();count(0);
 }
 show(party());draw();count(1);
 show(party({version:2}));draw();count(0);
 show(party());draw(300);count(0);
 for(const p of [peer('other'),peer('2',[256,2]),peer('2',[1]),peer('2',[1,NaN])]){
  update({2:p});show(party());draw();count(0);
 }
});

test('clear, reconnect, cross-map entry and legacy snapshots never carry over a teammate',()=>{
 const {show,draw,count,map,state,scene}=surface();
 show(party());draw();count(1);
 scene.transport.connected=false;show(party());draw();count(0);
 scene.transport.connected=true;scene.transport.generation++;
 show(party());draw();count(0);
 scene.transport.generation=7;show(party());draw();count(1);
 state.entry_generation++;map.sync(state,7);draw();count(0);
 show(party());draw();count(1);
 map.clear();count(0);map.sync(state,7);draw();count(0);
 state.source='unknown';map.sync(state,7);show(party());draw();count(0);
});

test('existing personal poll is the sole source, older reads cannot reinstate removed members',async()=>{
 const pending=[],seen=[];
 const view={self:'owner',party:party(),team:true,team_scope:'scope'};
 const state={ready:true,features:['social'],world:{player:{id:'1',name:'owner'}},epoch:1,entry_generation:1};
 const client={connected:true,generation:7,state,request:(path,body)=>{
  if(path==='party')return Promise.resolve({request_id:body.request_id});
  assert.equal(path,'social/view');
  return new Promise((resolve,reject)=>pending.push({resolve,reject}));
 }};
 const panel=new Community({},client,()=>({show(){}}),null,null,null,
  (p,until)=>seen.push(p?{id:p.id,valid:until>performance.now()}:null));
 const flush=()=>new Promise(r=>setImmediate(r));
 try{
  panel.sync(state);panel.sync(state);assert.equal(pending.length,1);
  pending.shift().resolve(view);await flush();
  assert.deepEqual(seen.at(-1),{id:'group',valid:true});
  const old=panel.refresh(panel.session);
  const leaving=panel.command({action:'leave'},'party');
  assert.equal(seen.at(-1),null);
  await flush();
  pending[1].resolve({...view,team:false,team_scope:''});await leaving;
  const n=seen.length;
  pending[0].resolve(view);await old;
  assert.equal(seen.length,n);assert.equal(seen.at(-1),null);
  panel.sync({...state,entry_generation:2});pending.at(-1).resolve(view);await flush();
  assert.equal(seen.at(-1).id,'group');
  const older=panel.refresh(panel.session);
  const miss=panel.refresh(panel.session);
  pending.at(-1).reject(Error('unavailable'));await miss;
  assert.equal(seen.at(-1),null);
  pending.at(-2).resolve(view);await older;assert.equal(seen.at(-1),null);
  const previous=panel.refresh(panel.session);
  panel.sync(null);pending.at(-1).resolve(view);await previous;
  assert.equal(seen.at(-1),null);
 }finally{panel.sync(null)}
});
