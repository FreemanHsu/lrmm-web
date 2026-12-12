'use strict';
// In-memory DOM, transport and media. Real playback is exercised in Chrome.
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const MapBGMUI=require('../../web/map-bgm-ui.js');
const fieldPack=()=>({profile:'original1707-field-audio-v1',sounds:{
 16:{id:16,file:'0016.wav',sha256:'3df4589445a67a672ab9f30a6f0cd38790d0465b0ed19fb7d38d737ed617dcde'},
 31:{id:31,file:'0031.wav',sha256:'63ea9e1813c1e3aa3fd9a48ecafbad2fbef991590719f6769e56768e0128062c'},
 53:{id:53,file:'0053.wav',sha256:'38d89bb298013ab4f52f336fb7e961a3794b999af5c2f3f8ea2330e4602e66c6'}
}});
function setup(){
 const world={map:'057',player:{entity_id:7},entities:{'5:1':{resource:210}}};
 const context={world,epoch:3,entry_generation:4,generation:6,last_event_id:12};
 const doc={'npc-panel':{hidden:false},'npc-dialog':{hidden:false}};
 const w={document:{getElementById:id=>doc[id]},npcUI:{world,flow:{dialog:{npc:1,resource:210}}},FIELD_AUDIO_ASSETS:fieldPack()};
 vm.runInNewContext(fs.readFileSync(require.resolve('../../web/battle-feedback.js'),'utf8'),{window:w,setTimeout,clearTimeout});
 const played=[];
 const feedback=new w.BattleFeedback(null,{soundEnabled:true,now:()=>50,audioFactory:url=>{
  const a={url,paused:true,play(){a.paused=false;a.onplaying()},pause(){a.paused=true}};
  played.push(a);return a;
 }});
 feedback.reset(context);
 let id=12;
 const emit=event=>feedback.event({id:++id,epoch:context.epoch,...event});
 return {w,world,doc,context,feedback,played,emit};
}
const pickup={type:'pickup',actor:'3:7',drop_id:0};
const death={type:'entity_state',key:'3:7',status:1};
const close={type:'npc_session',state:{dialog:null,pending:null,uncertain:false},result:null};
test('the close cue is scoped to a visible, current, unambiguous conversation',()=>{
 const x=setup(),{doc,w,world,emit,played}=x;
 doc['npc-panel'].hidden=true;emit(close);doc['npc-panel'].hidden=false;
 doc['npc-dialog'].hidden=true;emit(close);doc['npc-dialog'].hidden=false;
 w.npcUI.world={};emit(close);w.npcUI.world=world;
 w.npcUI.flow.pending={};emit(close);w.npcUI.flow.pending=null;
 w.npcUI.flow.dialog.resource++;emit(close);w.npcUI.flow.dialog.resource--;
 for(const patch of [{uncertain:true},{pending:{closed:true}},{dialog:{}}])emit({...close,state:{...close.state,...patch}});
 emit({...close,result:{status:'closed'}});
 assert.equal(played.length,0);
 assert.equal(emit(close),true);assert.deepEqual(played.map(a=>a.url),['field-audio/0016.wav']);
 x.feedback.destroy();
});
test('owner key and status select sounds, no asset projection, muted events never reappear',()=>{
 const x=setup(),{world,emit,played,feedback}=x,before=JSON.stringify(world);
 for(const patch of [{actor:'3:8'},{actor:'0:7'},{drop_id:-1},{drop_id:true},{drop_id:65536}])emit({...pickup,...patch});
 emit({...death,key:'4:7'});emit({...death,status:true});assert.equal(played.length,0);
 emit(pickup);emit(death);emit(death);
 assert.deepEqual(played.map(a=>a.url),['field-audio/0031.wav','field-audio/0053.wav']);
 feedback.setSoundEnabled(false);
 assert.ok(played.every(a=>a.paused));
 emit({...death,status:0});emit(death);emit(pickup);
 feedback.setSoundEnabled(true);emit(death);assert.equal(played.length,2);
 emit({...death,status:0});emit(death);assert.equal(played.length,3);
 assert.equal(JSON.stringify(world),before);
 feedback.destroy();
});
test('snapshot watermark, generation, owner and late stream guards survive reset',()=>{
 const {context,world,emit,played,feedback}=setup();
 for(const patch of [{id:12},{epoch:2},{entry_generation:5},{stream:5}])emit({...pickup,...patch});
 assert.equal(played.length,0);emit(pickup);emit({...pickup,id:17});
 assert.equal(played.length,1);feedback.reset(null);
 feedback.reset({...context,generation:7,last_event_id:999});emit(pickup);
 assert.ok(played[0].paused);assert.equal(played.length,1);
 world.player.entity_id=77;emit({...pickup,actor:'3:77',id:1001});assert.equal(played.length,1);
 feedback.destroy();
});
test('pet death waits for the matching current owner projection and never replays a dead snapshot',()=>{
 const {world,emit,played,feedback,context}=setup();
 const e={...death,key:'0:7'};
 emit(e);
 const pet={storage:0,slot:0,generation:11,status:1,variant:1,provenance:'packet'};
 world.pets={'0:0':pet};emit(e);
 pet.provenance='state';emit({...e,key:'0:8'});assert.equal(played.length,0);
 emit(e);emit(e);assert.equal(played.length,1);
 feedback.reset(context);emit(e);assert.equal(played.length,1);
 pet.generation++;emit(e);assert.equal(played.length,2);
 feedback.destroy();
});
test('invalid manifest cannot substitute an audio URL, ID, pack or fingerprint',()=>{
 for(const change of [p=>p.profile='other',p=>p.sounds[31].file='//remote',p=>p.sounds[31].sha256='',p=>p.sounds[31].id=53]){
  const x=setup();change(x.w.FIELD_AUDIO_ASSETS);x.emit(pickup);assert.equal(x.played.length,0);x.feedback.destroy();
 }
});
test('local music loop changes do not start ended, muted or blocked media',()=>{
 const values=new Map([['lrmm.bgm.loop','true']]),storage={getItem:k=>values.get(k),setItem:(k,v)=>values.set(k,v)};
 const events=new Map(),nodes={};
 for(const id of ['bgm-enabled','bgm-volume','bgm-replay','bgm-status','bgm-loop'])nodes[id]={
  addEventListener:(k,f)=>events.set(id+':'+k,f),removeEventListener:k=>events.delete(id+':'+k)
 };
 const assets={profile_id:'original1707-map057-bgm-v1',maps:{'057':101},tracks:{101:{src:'map-bgm/101.mp3',bytes:1281779,sha256:'85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62'}},original:{volume_max:130,loop_count:999}};
 const audios=[],audioFactory=()=>{
  const a={addEventListener(k,f){a[k]=f},removeEventListener(k){delete a[k]},play(){a.paused=false;a.playing()},pause(){a.paused=true},removeAttribute(){},load(){}};
  audios.push(a);return a;
 };
 const ui=new MapBGMUI({document:{getElementById:id=>nodes[id]},assets,storage,audioFactory});
 const set=(k,value)=>{nodes[k].checked=value;events.get(k+':change')()};
 ui.sync({map:'057',ready:true,connected:true,phase:'online',epoch:5,entry_generation:2,
  world:{map:'057',player:{name:'x',type:0,entity_id:1},owner_motion_eligibility:{epoch:5,entry_generation:2}}},2);
 assert.equal(nodes['bgm-loop'].checked,true);assert.equal(audios.length,0);
 set('bgm-enabled',true);const a=audios[0];assert.equal(a.loop,true);
 set('bgm-loop',false);assert.equal(a.loop,false);assert.equal(a.paused,false);
 a.ended();set('bgm-loop',true);assert.equal(ui.mode,'ended');assert.equal(audios.length,1);
 events.get('bgm-replay:click')();assert.equal(audios[1].loop,true);
 set('bgm-enabled',false);set('bgm-loop',false);assert.equal(audios.length,2);
 assert.equal(values.get('lrmm.bgm.loop'),'false');
 ui.destroy();assert.equal(events.size,0);
});
