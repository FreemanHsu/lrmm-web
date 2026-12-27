'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
require('../../web/src/ui/battle-hud.js');
global.WorldNavigation={gridToWorld:(x,y)=>({x,y})};
function sample(){
 const world={player:{id:'7',cell:[40,140]},pets:[{id:'p',cell:[100,180],slot:1}],
  monsters:[{id:'a',cell:[140,230]}],game:{version:5}};
 const state={ready:true,epoch:3,entry_generation:4,last_event_id:6,world};
 const rows=[],ctx={save(){},restore(){},measureText:()=>({width:46}),strokeText(){},
  fillText(text,x,y){rows.push([text,x,y])}};
 const data={},canvas={width:700,height:500,dataset:data};
 const view={state,ctx,camera:{x:0,y:0},canvas,transport:{connected:true}};
 const feedback=BattleHUD.createFeedback(view,()=>100);
 const hit={id:'6:0',version:5,kind:'hit',source_kind:'hero',source:'7',target_kind:'monster',target:'a',amount:4};
 return {view,feedback,state,rows,data,hit};
}
test('each publication renders once, distinct pet and hero hits survive the same tick',()=>{
 const {feedback,state,rows,data,hit}=sample();
 feedback.receive([hit,hit,{...hit,id:'6:1',source_kind:'pet',source:'p',critical:true,dead:true}],state);
 feedback.receive([hit],state);
 feedback.draw(110);
 assert.deepEqual(rows.map(r=>r[0]),['宠2 暴击 −4 击败','−4']);
 assert.notEqual(rows[0][2],rows[1][2]);
 assert.equal(data.feedbackCount,'2');
 feedback.draw(2100);
 assert.equal(data.feedbackActive,'0');
 feedback.reset();
 assert.equal(data.feedbackCount,'0');assert.equal(data.feedbackKind,undefined);
});
test('rejects stale state, wrong version, absent identity, lost stream and hidden replay',t=>{
 const {view,feedback,state,data,hit}=sample();
 feedback.receive([hit],{...state});
 view.transport.connected=false;
 feedback.receive([hit],state);
 view.transport.connected=true;
 global.document={hidden:true};t.after(()=>{delete global.document});
 feedback.receive([hit],state);
 global.document.hidden=false;
 feedback.receive([{...hit,id:'5:0'},{...hit,version:3},{...hit,id:'6:2',target:'missing'}],state);
 assert.equal(data.feedbackCount,'0');
 feedback.receive([hit],{...state,last_event_id:5});
 assert.equal(data.feedbackCount,'0');
});
test('interrupt stays on caster, no positive heal at cap and revival only shows actual charge',()=>{
 const {feedback,state,rows,hit}=sample();
 feedback.receive([{...hit,kind:'interrupt',target:'gone'},
  {...hit,kind:'heal',id:'6:1',amount:0,target_kind:'hero',target:'7'},
  {...hit,kind:'revive',id:'6:2',amount:9,target_kind:'hero',target:'7'}],state);
 feedback.draw(110);
 assert.deepEqual(rows.map(r=>r[0]),['回城复活 · 扣除 9 GP','未恢复','施法中断']);
 assert.ok(rows.every(r=>r[1]===40));
});
test('high volume is bounded and retired when a map is replaced',()=>{
 const {feedback,state,data,hit,rows}=sample();
 feedback.receive(Array.from({length:100},(_,i)=>({...hit,id:'6:'+i})),state);
 assert.equal(data.feedbackActive,'14');
 feedback.reset();feedback.draw(101);
 assert.equal(rows.length,0);
});
test('pickup uses only projected names and rare flags; unknown items show the verified quantity',()=>{
 const {feedback,state,rows,hit}=sample();
 state.world.game.economy={items:{5917:{rare:true,name:'手套'}}};
 const pickup={...hit,kind:'pickup',source_kind:'drop',source:'d',target_kind:'hero',target:'7',resource:5917};
 feedback.receive([pickup,{...pickup,id:'6:1',resource:123}],state);
 feedback.draw(150);
 assert.deepEqual(rows.map(r=>r[0]),['拾取 ×4','★ 稀有 · 拾取 手套 ×4']);
});
test('a confirmed core goes to the pet pocket once, without naming undiscovered species',()=>{
 const {feedback,state,rows,hit,data}=sample();
 state.world.game.pets={names:{2:'黑球球',195:'稀有样本'}};
 const core={...hit,kind:'pickup',source_kind:'drop',source:'d',target_kind:'hero',target:'7',resource:100002,amount:1};
 feedback.receive([core,core,{...core,id:'6:1',resource:100195},{...core,id:'6:2',resource:100232}],state);
 feedback.draw(150);
 assert.equal(data.feedbackCount,'3');
 assert.deepEqual(rows.map(r=>r[0]).sort(),
  ['拾取 黑球球核心 ×1 · 已入宠物口袋','★ 稀有 · 拾取 稀有样本核心 ×1 · 已入宠物口袋','拾取 ×1'].sort());
});
test('only a current hero hit triggers recoil, effect retirement drops numbers for a replacement monster',()=>{
 const {view,feedback,state,rows,hit}=sample();
 view.self={};
 feedback.receive([hit,{...hit,id:'6:1',source_kind:'monster',source:'a',target_kind:'hero',target:'7'}],state);
 assert.equal(view.self.recoilUntil,280);
 state.world.monsters=[{id:'new',cell:[140,230]}];
 feedback.draw(120);
 assert.deepEqual(rows.map(r=>r[1]),[40]);
 feedback.reset();assert.equal(view.self.recoilUntil,undefined);
});
test('target hit and confirmed level persist through a burst of other low-priority hits',()=>{
 const {feedback,state,rows,hit}=sample();
 state.world.game.target='a';
 state.world.monsters.push({id:'b',cell:[580,190]});
 feedback.receive([hit,{...hit,id:'6:1',kind:'level',target_kind:'hero',target:'7',points:3},
  ...Array.from({length:20},(_,i)=>({...hit,id:'6:'+(i+2),target:'b'}))],state);
 feedback.draw(110);
 assert.ok(rows.some(r=>r[0]==='升至 Lv.4  属性点 +3'));
 assert.ok(rows.some(r=>r[1]===140));
});
test('all published skill keys map to one of the documented visual families',()=>{
 const fs=require('node:fs');
 const keys=new Set();
 for(const filename of ['skills.go','advanced_data.go']){
  const text=fs.readFileSync(__dirname+'/../../server/internal/combat/'+filename,'utf8');
  for(const m of text.matchAll(/\{"([a-z_]+)", "[^"]+",/g))keys.add(m[1]);
 }
 assert.equal(keys.size,30);
 const counts={};
 for(const key of keys){
  const family=BattleHUD.skillTheme(key);
  counts[family]=(counts[family]||0)+1;
 }
 assert.deepEqual(counts,{strike:6,ranged:8,area:3,heal:5,status:8});
 assert.equal(BattleHUD.skillTheme('__proto__'),undefined);
});
test('a cast can end in interruption without a flight or hit and ignores duplicate publication',()=>{
 const {view,feedback,state,rows,hit}=sample(),sounds=[];
 view.sounds={play:k=>sounds.push(k)};
 feedback.receive([{...hit,kind:'cast',skill:'fireball',amount:0}],state);
 state.last_event_id=7;state.world.monsters=[];
 const interrupt={...hit,id:'7:0',kind:'interrupt',skill:'fireball',amount:0};
 feedback.receive([interrupt],state);feedback.receive([interrupt],state);
 feedback.draw(120);feedback.draw(3000);
 assert.deepEqual(sounds,['cast','interrupt']);
 assert.deepEqual(rows.map(r=>r[0]),['施法中断']);
});
test('confirmed fireball paints a flight then one impact; tab switches cannot replay a delayed sound',t=>{
 global.document={hidden:false};t.after(()=>{delete global.document});
 for(const mode of ['on','off','hidden','late']){
  const {view,feedback,state,rows,hit}=sample(),sounds=[],dots=[];
  view.sounds={play:k=>sounds.push(k)};
  view.effects={checked:mode!=='off'};
  Object.assign(view.ctx,{beginPath(){},stroke(){},moveTo(){},lineTo(){},arc:(x,y)=>dots.push([x,y]),fill(){}});
  feedback.receive([{...hit,skill:'fireball'}],state);
  feedback.draw(120);
  if(mode==='off'){
   assert.equal(rows.length,1);assert.deepEqual(sounds,['battle']);assert.equal(dots.length,0);
   continue;
  }
  assert.equal(rows.length,0);assert.deepEqual(sounds,['flight']);assert.equal(dots.length,1);
  global.document.hidden=mode==='hidden';
  feedback.draw(mode==='late'?450:240);
  global.document.hidden=false;
  feedback.draw(490);
  assert.deepEqual(sounds,mode==='on'?['flight','battle']:['flight']);
  assert.equal(rows.length,mode==='hidden'?0:2);
 }
});
test('SceneSounds stops live tones on background and clears all audio on turn-off',t=>{
 const listeners={},voices=[];
 global.document={hidden:false,addEventListener:(name,f)=>listeners[name]=f};
 global.AudioContext=class{
  constructor(){this.state='running';this.currentTime=1}
  createGain(){return {connect(){},gain:{setValueAtTime(){},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){}}}}
  createOscillator(){
   const tone={connect(){},disconnect(){this.closed=true},frequency:this.createGain().gain,start(){},stop(){}};
   voices.push(tone);return tone;
  }
  async resume(){}async close(){}
 };
 t.after(()=>{delete global.document;delete global.AudioContext});
 const {SceneSounds}=require('../../web/src/world/view.js');
 const enabled={},sounds=new SceneSounds(enabled,{value:'0.4'});
 enabled.checked=true;enabled.onchange();
 for(let i=0;i<15;i++)sounds.play('flight');
 assert.equal(voices.length,6);
 global.document.hidden=true;listeners.visibilitychange();sounds.play('level');
 assert.ok(voices.every(v=>v.closed));assert.equal(voices.length,6);
 global.document.hidden=false;listeners.visibilitychange();
 assert.equal(voices.length,6);sounds.play('level');assert.equal(voices.length,7);
 enabled.checked=false;enabled.onchange();
 assert.equal(sounds.context,null);assert.ok(voices.every(v=>v.closed));
});
test('long pickup text stays in bounds and bursts cannot cover the hero or push out loot',()=>{
 for(const edge of [5,695]){
  const {feedback,state,rows,hit}=sample();
  state.world.player.cell=[edge,180];
  state.world.monsters[0].cell=[edge,280];
  state.world.game.target='a';
  feedback.receive([{...hit,kind:'level',target_kind:'hero',target:'7',points:3},
    ...Array.from({length:40},(_,i)=>({...hit,id:'6:'+(i+1),amount:i+1}))],state);
  feedback.draw(110);
  assert.equal(rows.length,4);
  assert.equal(rows[0][0],'升至 Lv.4  属性点 +3');
  assert.deepEqual(rows.slice(1).map(r=>r[0]),['−40','−39','−38']);
  for(const [,x,y] of rows){
   assert.ok(x>=27&&x<=673);
   assert.ok(y<99||y>217);
  }
 }
});

test('pet bars and actor labels leave an alternate lane for simultaneous loot and defeat',()=>{
 const {RemakeGame}=require('../../web/src/gameplay/panel.js');
 const {view,feedback,state,rows,hit}=sample();
 const game=Object.create(RemakeGame.prototype);
 game.world=view;game.w=state.world;view.ctx.fillRect=()=>{};
 state.world.player.cell=[350,250];
 state.world.monsters[0].cell=[350,250];
 game.tags=[300,350,400].map(x=>({m:{hp:12,max_hp:15},x,top:210,name:'宠物'}));
 const occupied=game.drawTags([{pos:{x:350,y:250},shift:0}],()=>{});
 assert.equal(occupied.length,4);
 feedback.receive([{...hit,dead:true},{...hit,id:'6:1',kind:'stop',target_kind:'hero',target:'7'},
  {...hit,id:'6:2',kind:'pickup',source_kind:'drop',target_kind:'hero',target:'7'}],state);
 feedback.draw(120,occupied);
 assert.equal(rows.length,3);
 for(const [text,x,y] of rows){
  assert.ok(!occupied.some(b=>Math.abs(x-b.x)<27+b.r&&y+6>b.y&&y-21<b.bottom),text);
 }
});
test('confirmed hits recoil only the named monster or pet and a death animates without fabricating loot',()=>{
 for(const on of [true,false]){
  const {view,feedback,state,rows,hit}=sample(),monster={},pet={},arcs=[];
  view.game={enemies:new Map([['a',monster]]),companions:new Map([['p',pet]])};
  view.effects={checked:on};
  Object.assign(view.ctx,{beginPath(){},moveTo(){},lineTo(){},fill(){},stroke(){},ellipse(){},fillRect(){},
   arc:(...args)=>arcs.push(args)});
  feedback.receive([hit],state);
  assert.equal(monster.recoilUntil,on?300:undefined);
  assert.equal(pet.recoilUntil,undefined);
  state.last_event_id++;
  feedback.receive([{...hit,id:'7:0',target_kind:'pet',target:'p',source_kind:'monster',source:'a'},
                    {...hit,id:'7:1',dead:true}],state);
  assert.equal(pet.recoilUntil,on?300:undefined);
  feedback.draw(120);
  assert.equal(arcs.length,on?1:0);
  assert.ok(rows.some(([text])=>text.includes('击败')));
  assert.ok(!rows.some(([text])=>text.includes('拾取')));
  feedback.reset();assert.equal(monster.recoilUntil,undefined);assert.equal(pet.recoilUntil,undefined);
 }
});
