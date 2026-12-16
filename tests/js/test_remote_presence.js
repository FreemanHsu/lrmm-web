'use strict';
// Production dispatcher, simulation, gameplay and avatar drawing. No HTTP or real account.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=name=>fs.readFileSync(__dirname+'/../../web/'+name+'.js','utf8');
const N=require('../../web/navigation.js'),noop=()=>{};
class Node {
 constructor(tag){this.tag=tag;this.style={};this.children=[];this.listeners={};this.offsetWidth=210;this.offsetHeight=290}
 addEventListener(k,f){this.listeners[k]=f}
 dispatchEvent(e){this.listeners[e.type]?.(e)}
 append(el){this.children.push(el)}
 contains(el){return this.children.includes(el)}
 replaceChildren(){this.children=[]}
 querySelector(){return this.children.find(n=>n.tag==='button'&&!n.disabled)}
 setAttribute(k,v){this[k]=v}
 hasAttribute(k){return Object.hasOwn(this,k)}
 focus(){}
 click(){if(!this.disabled)this.onclick?.()}
 set innerHTML(_){throw Error('No HTML interpolation')}
}
const nodes=new Map(),panels=[],images=[],draws=[],labels=[],drafts=[];
const doc={body:new Node('body'),createElement:tag=>new Node(tag),hidden:false,addEventListener:noop,
 getElementById(id){if(!nodes.has(id))nodes.set(id,new Node('div'));return nodes.get(id)},
 querySelector(q){return q==='dialog[open]'?null:{click:()=>panels.push(q)}}};
const canvas=Object.assign(new Node('canvas'),{width:1280,height:720,ownerDocument:doc});
const ctx={canvas,measureText:s=>({width:s.length*11}),beginPath:noop,arc:noop,fill:noop,save:noop,restore:noop,strokeText:noop,
 fillText:(...args)=>labels.push(args),drawImage:(...args)=>draws.push(args)};
const liveWorld={map:'057',player:{entity_id:7,name:'Local',hp:30},pets:{},entities:{},entity_generation:10,
 combat:{target:null},inventory:{equipment:{1:{item:33}}}};
const nav=new N.Navigation(32,32,new Uint8Array(32*32)),remoteActors=new Map(),sim=new N.Simulation(nav,{x:2,y:2},{x:2,y:2},{petCount:0});
const live={ready:true,epoch:1,generation:9,entryGeneration:10,bridgeNow:()=>1000};
const view={live,liveWorld,remoteActors,data:{map:'057'},camera:{x:0,y:-130},sim};
const window={innerWidth:1280,innerHeight:720,addEventListener:noop,chatUI:{draftTo:n=>drafts.push(n),event:noop},
 npcUI:{world:liveWorld,event:noop},NPC_ASSETS:{'npc:14':{name:'旅店'}},LRMM_AVATARS:{}};
const globals={window,document:doc,Event,performance:{now:()=>1000},N,nav,sim,remoteActors,live,liveWorld,healContext:null,
 fireballTarget:null,petHealTarget:null,Image:class{constructor(){images.push(this)}},GAME_CATALOG:{items:{13:{name:'奇卡'}},monsters:{}},
 GAMEPLAY_ASSETS:{99:{clips:{'0:0':{duration:25,steps:[{texture:0,ms:25}]}},textures:[{sx:0,sy:0,w:20,h:20,dx:-10,dy:-20}]}}};
const run=s=>vm.runInNewContext(s,globals);
for(const f of ['avatar','effects','gameplay-ui','remote-presence'])run(source(f));
const player=source('world-player');
run(player.slice(player.indexOf('function upsertRemote(e){'),player.indexOf('\nlive=new window.LiveConnection')));
const game=window.gameplay=Object.assign(Object.create(window.GameplayUI.prototype),{
 v:view,world:liveWorld,ctx,attacks:new Map(),hits:[],images:{99:{complete:true,naturalWidth:20}},paint:noop,fighting:new Set(),log:[],petDetail:noop
});
const scene=window.remotePresence=new window.RemotePresence(view,canvas);
const hero={kind:3,id:23,key:'3:23',entry_generation:11,name:'Iris',resource:0,type:0,color:8,cell:[5,5],direction:4,
 budget:5,status:0,received_ms:1000,appearance:0,equipment_observed:{1:{slot:1,item:13}}};
const pet={kind:1,id:23,key:'1:23',entry_generation:12,owner_entry_generation:11,name:'团团',resource:99,cell:[7,7],direction:0,budget:5,status:0};
const npc={kind:5,id:4,key:'5:4',entry_generation:13,resource:14,cell:[5,5],direction:0};
const emit=(type,data)=>globals.liveEvent({type,epoch:live.epoch,stream:live.generation,...data});
const enter=e=>emit('entity',{entity:structuredClone(e)});
const current=()=>liveWorld.entities[hero.key],actor=()=>remoteActors.get(hero.key).player;
const pack=atlas=>({atlas,supported:true,render_profile:'hair-layer4-v2',tile_width:30,tile_height:40,atlas_columns:10,anchor:[15,35],
 clips:[0,1,2,5].flatMap(action=>Array.from({length:8},(_,direction)=>({action,direction,
 duration_ms:25,steps:[{tile:action*10+direction,ms:25}]})))});
window.LRMM_AVATARS={'0:13:0:8':pack('sword'),'0:0:0:8':pack('empty')};
const draw=e=>{scene.drawEntity(ctx,e);scene.foreground(ctx)};
const input=(key=hero.key)=>{
 const p=game.pos(key);
 return {button:2,buttons:2,pointerId:13,x:p.x-view.camera.x,y:p.y-view.camera.y-10};
};
const release=p=>scene.finish({...p,buttons:0},{clientX:1260,clientY:690});
const tap=key=>{const p=input(key);assert.ok(scene.begin(p));release(p);assert.equal(scene.menu.hidden,false)};
const find=text=>scene.menu.children.find(n=>n.textContent===text);
const load=async image=>{image.onload();await Promise.resolve()};
(async()=>{
 enter(hero);enter(pet);
 assert.equal(game.actorName(hero.key),'Iris');
 assert.equal(game.actorName(pet.key),'团团');
 const broadcast={id:1,entry_generation:10,source:'3:23',source_kind:3,source_id:23,source_entry_generation:11,
  target:'1:23',target_kind:1,target_id:23,target_entry_generation:12,skill:6,level:5};
 window.SkillCatalog={entries:{6:{name:'治愈术'}}};
 game.lastCombatEvent=0;
 emit('skill_broadcast',broadcast);
 assert.equal(scene.casts.size,1);
 const startCount=game.log.length;
 globals.performance.now=()=>1600;
 emit('skill_broadcast',broadcast);
 draw(current());
 assert.equal(labels.at(-1)[0],'治愈术');
 assert.equal(scene.casts.get(hero.key).start,1000);
 assert.equal(game.log.length,startCount);
 globals.performance.now=()=>2300;
 draw(current());assert.equal(scene.casts.size,0);
 assert.match(labels.at(-1)[0],/^Iris(?: · 外观待同步)?$/);
 globals.performance.now=()=>1000;
 emit('skill_broadcast',{...broadcast,id:2});
 liveWorld.entities[pet.key].entry_generation++;
 draw(current());assert.equal(scene.casts.size,0);
 liveWorld.entities[pet.key].entry_generation--;
 // A pet can outlast the owner row. Neither side of a 9A can use that pet.
 const oldLog=game.log.length;
 const fromPet={...broadcast,source:pet.key,source_kind:1,source_entry_generation:12,
  target:hero.key,target_kind:3,target_entry_generation:11};
 liveWorld.entities[pet.key].owner_entry_generation=10;
 emit('skill_broadcast',{...broadcast,id:3});
 emit('skill_broadcast',{...fromPet,id:4});
 assert.equal(game.log.length,oldLog,'unbound pet was named in spectator log');
 assert.equal(scene.casts.size,0);
 liveWorld.entities[pet.key].owner_entry_generation=11;
 emit('skill_broadcast',{...broadcast,id:5});
 assert.equal(scene.casts.size,1);
 liveWorld.entities[pet.key].owner_entry_generation=10;
 draw(current());assert.equal(scene.casts.size,0,'stale pet target label');
 liveWorld.entities[pet.key].owner_entry_generation=11;
 game.log=[];game.lastCombatEvent=0;
 assert.equal(game.actorName('3:999'),'其他玩家');
 assert.equal(game.actorName('0:999'),'其他玩家的宠物');
 assert.equal(game.actorName('3:7'),'角色');
 assert.equal(remoteActors.size,2);
 draw(current());assert.equal(images.length,1);assert.equal(images[0].src,'sword');
 await load(images[0]);draw(current());
 assert.equal(draws.at(-1)[0],images[0]);assert.deepEqual(draws.at(-1).slice(1,3),[120,0]);
 assert.equal(labels.at(-1)[0],'Iris');
 // The owner animation must not be observed, played or advanced by a 9A.
 const frames=[],poses=[];
 window.selfHealPresentation={
  drawAt:(tick,context,at)=>{assert.equal(context,ctx);assert.equal(at,actor().pos);frames.push(tick)},
  poseAt:tick=>{poses.push(tick);return {action:3,direction:0,step:0}}
 };
 const self={...broadcast,target:hero.key,target_kind:3,target_entry_generation:11,raw_result:1};
 let next=10;
 for(const patch of [{skill:7},{level:4},{raw_result:2},broadcast]){
  emit('skill_broadcast',{...self,...patch,id:++next});draw(current());
 }
 assert.deepEqual(frames,[]);
 const context=JSON.stringify(liveWorld.player),before=game.log.length;
 const heal={...self,id:++next};
 emit('skill_broadcast',heal);draw(current());
 globals.performance.now=()=>1100;emit('skill_broadcast',heal);draw(current());
 assert.deepEqual(frames,[0,4]);assert.equal(game.log.length,before+1);
 game.attacks.set(hero.key,1100);draw(current());game.attacks.clear();draw(current());
 assert.deepEqual(poses,[0,4],'attacking interrupts the observer pose permanently');
 globals.performance.now=()=>3050;draw(current());assert.equal(frames.at(-1),82);
 assert.match(labels.at(-1)[0],/^Iris$/);
 globals.performance.now=()=>3075;draw(current());assert.equal(scene.casts.size,0);
 assert.equal(JSON.stringify(liveWorld.player),context);
 emit('skill_broadcast',{...self,id:++next});live.generation++;draw(current());live.generation--;
 assert.equal(scene.casts.size,0);
 globals.performance.now=()=>1000;
 emit('skill_broadcast',{...self,id:++next});
 assert.equal(scene.castFrame({...current(),type:2},0),null);
 assert.equal(scene.casts.size,0,'stale healing cannot attach to another character type');
 delete window.selfHealPresentation;
 const shield={...self,skill:7,level:1},shieldFrames=[],shieldPoses=[];
 globals.currentShieldBinding=()=>null;
 window.ownerShieldPresentation={
  drawAt:(tick,context,at)=>{assert.equal(context,ctx);assert.equal(at,actor().pos);shieldFrames.push(tick)},
  poseAt:tick=>{shieldPoses.push(tick);return {action:3,direction:0,step:0}}
 };
 const sendShield=patch=>{emit('skill_broadcast',{...shield,...patch,id:++next});draw(current())};
 for(const patch of [{level:2},{raw_result:0},{raw_result:14},{source_entry_generation:8},
  {target:pet.key,target_kind:1,target_entry_generation:12}])sendShield(patch);
 current().type=1;sendShield({});current().type=0;
 assert.deepEqual(shieldFrames,[]);
 sendShield({});globals.performance.now=()=>1050;
 emit('skill_broadcast',{...shield,id:next});draw(current());
 assert.deepEqual(shieldFrames,[0,2]);assert.deepEqual(shieldPoses,[0,2]);
 game.attacks.set(hero.key,1050);draw(current());game.attacks.clear();draw(current());
 assert.deepEqual(shieldPoses,[0,2]);
 globals.performance.now=()=>2450;draw(current());assert.equal(shieldFrames.at(-1),58);
 globals.performance.now=()=>2475;draw(current());assert.equal(scene.casts.size,0);
 sendShield({});current().status=1;draw(current());current().status=0;
 assert.equal(scene.casts.size,0);
 sendShield({});assert.equal(scene.castFrame({...current(),entry_generation:12},0),null);
 assert.equal(scene.casts.size,0);assert.equal(JSON.stringify(liveWorld.player),context);
 delete window.ownerShieldPresentation;delete globals.currentShieldBinding;
 const evasion={...self,skill:1,level:2},ticks=[],dodgePoses=[];
 window.selfEvasionPresentation={drawAt:tick=>ticks.push(tick),poseAt:tick=>{dodgePoses.push(tick);return null}};
 const dodge=patch=>{emit('skill_broadcast',{...evasion,...patch,id:++next});draw(current())};
 for(const patch of [{level:0},{level:4},{raw_result:0},{target_entry_generation:8},
  {target:pet.key,target_kind:1,target_entry_generation:12}])dodge(patch);
 current().type=4;dodge({});current().type=0;
 assert.deepEqual(ticks,[]);
 for(const role of [1,2,3])for(const level of [1,2,3]){
  current().type=role;
  emit('skill_broadcast',{...evasion,level,id:++next});
  assert.equal(scene.castFrame(current(),0).cast.evasion,true);
  assert.equal(scene.castFrame({...current(),type:0},0),null);
 }
 current().type=0;
 for(const level of [1,2,3]){
  globals.performance.now=()=>2500;dodge({level});
  globals.performance.now=()=>2550;emit('skill_broadcast',{...evasion,level,id:next});draw(current());
  assert.deepEqual(ticks,[0,2]);assert.deepEqual(dodgePoses,[0,2]);
  game.attacks.set(hero.key,2550);draw(current());game.attacks.clear();
  globals.performance.now=()=>3500;draw(current());assert.equal(ticks.at(-1),40);
  assert.deepEqual(dodgePoses,[0,2]);
  globals.performance.now=()=>3525;draw(current());assert.equal(scene.casts.size,0);
  ticks.length=dodgePoses.length=0;
 }
 dodge({});assert.equal(scene.castFrame({...current(),type:3},0),null);
 assert.equal(scene.casts.size,0);assert.equal(JSON.stringify(liveWorld.player),context);
 delete window.selfEvasionPresentation;
 const counterTicks=[];
 window.counterPresentation={
  durationMs:(level,type)=>[0,775,775,875,875,1675][level],
  poseAt:()=>null,
  drawAt:(tick,c,at,cam,level)=>{assert.equal(at,actor().pos);counterTicks.push([tick,level])}
 };
 const counter=patch=>{emit('skill_broadcast',{...self,skill:3,level:1,...patch,id:++next});draw(current())};
 for(const bad of [{level:0},{level:6},{level:'1'},{raw_result:14},{target_entry_generation:2}])counter(bad);
 assert.deepEqual(counterTicks,[]);
 for(const level of [1,2,3,4,5]){
  const end=[0,775,775,875,875,1675][level];
  globals.performance.now=()=>4000;counter({level});
  globals.performance.now=()=>4000+end-25;draw(current());
  globals.performance.now=()=>4000+end;draw(current());
  assert.deepEqual(counterTicks,[[0,level],[end/25-1,level]]);
  assert.equal(scene.casts.size,0);counterTicks.length=0;
 }
 counter({});assert.equal(scene.castFrame({...current(),type:1},0),null);
 delete window.counterPresentation;
 globals.performance.now=()=>1000;
 const monster={kind:4,id:56,key:'4:56',entry_generation:14,status:0,hp:60,resource:99,cell:[4,6],direction:0};
 enter(monster);
 const enemy=liveWorld.entities[monster.key],calls=[];
 const fire={...self,skill:8,level:1,target:enemy.key,target_kind:4,target_id:56,target_entry_generation:14};
 window.LowFireballPresentation=require('../../web/low-fireball-presentation.js');
 for(const [skill,level] of [[11,1],[13,1],[13,2],[12,1],[12,2]]){
  const area={...(skill===12?self:fire),skill,level,id:++next};
  emit('skill_area_broadcast',area);
  const frame=scene.castFrame(current(),0);
  assert.equal(frame.cast.area,true);
  assert.equal(frame.cast.areaDirection,0); // self or one cell southwest
  globals.performance.now=()=>1200;
  emit('skill_area_broadcast',area);
  assert.equal(scene.castFrame(current(),1).tick,8);
  assert.equal(scene.castFrame(current(),0).cast.poseStopped,true);
  assert.equal(scene.castFrame({...current(),type:1},0),null);
  globals.performance.now=()=>1000;
 }
 emit('skill_area_broadcast',{...fire,skill:11,id:++next});
 enemy.entry_generation++;assert.equal(scene.castFrame(current(),0),null);enemy.entry_generation--;
 assert.equal(enemy.hp,60);assert.equal(liveWorld.player.hp,30);
 delete window.LowFireballPresentation;
 window.lowFireballPresentation={spectator(level,c,b){
  assert.equal(c.world,liveWorld);assert.equal(b.actor,remoteActors.get(enemy.key).player);
  assert.equal(b.caster,actor());calls.push(level);
  return {current:{},retainActors:()=>true,casterPose:noop,cancelPose:noop,
   step25ms:()=>calls.push('step'),drawTargetAfterBody:()=>calls.push('target'),
   drawCasterAfterBody:()=>calls.push('caster')};
 }};
 for(const patch of [{skill:9},{level:2},{raw_result:0},{target_entry_generation:12}]){
  emit('skill_broadcast',{...fire,...patch,id:++next});draw(current());
 }
 assert.deepEqual(calls,[]);
 for(const level of [1,3]){
  const shot={...fire,level,id:++next};
  emit('skill_broadcast',shot);emit('skill_broadcast',shot);scene.stepCasts();
  draw(current());scene.drawTarget(ctx,enemy);
  assert.deepEqual(calls.splice(0),[level,'step','caster','target']);
  if(level===1)enemy.entry_generation++;
  else enemy.hp=0;
  scene.drawTarget(ctx,enemy);draw(current());scene.stepCasts();
  assert.equal(scene.casts.size,0);assert.deepEqual(calls,[]);
  Object.assign(enemy,monster);
 }
 assert.equal(JSON.stringify(liveWorld.player),context);
 delete window.lowFireballPresentation;
 remoteActors.delete(enemy.key);delete liveWorld.entities[enemy.key];
 draw(liveWorld.entities[pet.key]);assert.equal(draws.at(-1)[0],game.images[99]);
 assert.equal(labels.at(-1)[0],'团团 · Iris');
 // Owner-blocked but pet-walkable cell. The local pet is never used for remote movement.
 const petActor=remoteActors.get(pet.key).player;
 nav.flags[nav.id({x:8,y:8})]=1;
 enter({...pet,target:[8,8]});remoteActors.get(pet.key).tick(25);
 assert.equal(petActor.action,1);assert.equal(petActor.direction,2);
 assert.equal(petActor,remoteActors.get(pet.key).player);
 enter({...pet,target:[7,7]});assert.equal(petActor.action,0);
 assert.equal(scene.accept({type:'entity_state',key:hero.key,entry_generation:10}),false);
 assert.equal(scene.accept({type:'entity_state',key:hero.key,entry_generation:11}),true);
 assert.equal(scene.accept({type:'entity_state',key:'3:7'}),true);
 const same=actor();enter({...hero,target:[6,6]});remoteActors.get(hero.key).tick(25);
 assert.equal(actor(),same);assert.equal(actor().direction,2);assert.equal(actor().action,1);
 draw(current());assert.deepEqual(draws.at(-1).slice(1,3),[60,40]);
 const moving=remoteActors.get(hero.key);
 enter({...current(),appearance:17});assert.equal(remoteActors.get(hero.key),moving,'effect update cannot reset motion');
 const delta={scope:'remote',actor:23,key:hero.key,entry_generation:11,slot:1,item:null,appearance:0};
 emit('equipment_delta',{...delta,entry_generation:10});assert.equal(current().equipment_observed[1].item,13);
 emit('equipment_delta',{...delta,item:{slot:3,item:22}});assert.equal(current().equipment_observed[1].item,13);
 emit('equipment_delta',delta);assert.equal(current().equipment_observed[1],undefined);
 assert.equal(liveWorld.inventory.equipment[1].item,33);assert.equal(actor(),same);
 draw(current());assert.equal(images.length,2);assert.equal(images[1].src,'empty');
 emit('equipment_delta',{...delta,item:{slot:1,item:13}});draw(current());await load(images[1]);draw(current());
 assert.equal(draws.at(-1)[0],images[0],'late unequip art cannot replace re-equipped art');
 enter({...current(),cell:[5,5],target:[5,5]});assert.equal(actor().direction,2);assert.equal(actor().action,0);
 game.attacks.set(hero.key,999);draw(current());assert.deepEqual(draws.at(-1).slice(1,3),[60,80]);
 enter({...current(),status:1});draw(current());assert.deepEqual(draws.at(-1).slice(1,3),[60,200]);
 enter({...current(),status:0});
 tap();assert.ok(find('其他玩家 · Iris'));assert.ok(find('可见装备 · 奇卡'));
 assert.ok(find('交换').disabled&&find('添加好友').disabled&&find('邀请组队').disabled&&find('邀请加入公会').disabled);
 assert.equal(scene.menu.style.left,'1066px');assert.equal(scene.menu.style.top,'426px');
 find('私聊').click();assert.deepEqual(drafts,['Iris']);assert.ok(scene.menu.hidden);
 tap();const old=find('私聊');liveWorld.party={members:[{entity_id:23,name:'Iris'}]};old.click();
 assert.deepEqual(drafts,['Iris']);tap();assert.ok(find('队友 · Iris'));assert.ok(find('已组队').disabled);
 liveWorld.party.members[0].name='Replacement';scene.foreground(ctx);assert.ok(scene.menu.hidden);
 liveWorld.party.revision=4;
 const sent=[];
 window.socialUI={canInvite:k=>k==='party',invite:k=>sent.push(k),partyFull:()=>liveWorld.party.revision===5};
 tap();const invite=find('邀请组队');assert.ok(!invite.disabled);
 liveWorld.party.revision=5;invite.click();assert.ok(scene.menu.hidden);assert.deepEqual(sent,[]);
 tap();assert.ok(find('队伍已满').disabled);
 liveWorld.party.revision=6;scene.foreground(ctx);assert.ok(scene.menu.hidden);
 tap();find('邀请组队').click();assert.deepEqual(sent,['party']);
 // Entering a movement target replaces the entity object even if it keeps
 // the same appearance. Invitation checks must see the current projection.
 const clicked=[];
 const allowed=e=>e===current()&&e.status===0;
 window.socialUI={canInvite:(_,e)=>allowed(e),canGuildInvite:allowed,
  invite:(k,e)=>{if(allowed(e))clicked.push(k)},guildInvite:e=>{if(allowed(e))clicked.push('guild')},
  event:noop,show:noop};
 window.chatUI.contacts={canInvite:allowed,canBlock:allowed,
  invite:e=>{if(allowed(e))clicked.push('friend')},block:e=>{if(allowed(e))clicked.push('block')}};
 for(const [title,kind] of [['邀请组队','party'],['添加好友','friend'],['屏蔽私聊','block'],['邀请加入公会','guild']]){
  tap();const action=find(title),trade=find('交换'),before=current();
  assert(!action.disabled&&!trade.disabled);
  enter({...before,target:[6,6]});
  assert.notEqual(current(),before);assert.equal(actor(),same);
  action.click();action.click();
  assert.equal(clicked.at(-1),kind,title+' lost on movement');
  assert.equal(trade.disabled,true,'the original trade target is no longer stationary');
  enter({...current(),target:[5,5]});
 }
 assert.deepEqual(clicked,['party','friend','block','guild']);
 tap();const staleTrade=find('交换');
 enter({...current(),target:[6,6]});staleTrade.click();
 assert.ok(!scene.menu.hidden);assert.equal(clicked.length,4);
 enter({...current(),target:[5,5]});assert.equal(staleTrade.disabled,true);
 tap();const invalid=find('邀请组队');enter({...current(),status:1});invalid.click();
 assert.equal(clicked.length,4);
 enter({...current(),status:0});tap();find('交换').click();
 assert.deepEqual(clicked,['party','friend','block','guild','trade']);
 delete window.chatUI.contacts;
 delete window.socialUI;
 tap('1:23');assert.ok(find('宠物 2 · 团团（Iris）'));assert.ok(!find('私聊'));
 tap('3:7');find('查看角色').click();assert.match(panels.at(-1),/role-panel/);
 const local={generation:32,resource:99,name:'小小'};liveWorld.pets['0:0']=local;
 sim.pets.push({serverSlot:1,generation:32,pos:N.gridToWorld(3,3)});
 tap('0:7');find('查看宠物').click();assert.equal(game.selectedPet,'0:0');assert.match(panels.at(-1),/pets-panel/);
 tap('0:7');game.selectedPet=null;local.generation++;find('查看宠物').click();assert.equal(game.selectedPet,null);
 const p=input();scene.begin(p);scene.move({...p,x:p.x+6});release(p);assert.ok(scene.menu.hidden);
 assert.equal(scene.begin({...p,shiftKey:true}),false);
 scene.begin(p);enter(npc);release(p);assert.ok(scene.menu.hidden,'new overlap cancels');
 tap();assert.ok(find('选择目标'));assert.equal(find('私聊'),undefined);
 find('NPC · 旅店').click();find('选择 NPC').click();assert.equal(doc.getElementById('npc-list').value,npc.key);
 assert.match(panels.at(-1),/npc-panel/);tap();find('其他玩家 · Iris').click();
 const retired=find('私聊');game.hits=[{source:hero.key,target:'4:4'}];
 game.attacks.set('4:4',{time:1000,target:hero.key});
 emit('entity_removed',{key:hero.key,entry_generation:11});retired.click();
 assert.equal(current(),undefined);assert.ok(scene.menu.hidden);assert.equal(game.attacks.size,0);assert.equal(game.hits.length,0);
 enter(hero);assert.equal(current(),undefined,'late movement cannot resurrect retired generation');
 enter({...hero,entry_generation:14,name:'Next'});assert.notEqual(actor(),same);
 emit('entity_removed',{key:hero.key,entry_generation:11});emit('equipment_delta',delta);
 assert.equal(current().name,'Next');assert.equal(current().equipment_observed[1].item,13);
 draw(liveWorld.entities[pet.key]);assert.equal(labels.at(-1)[0],'团团');
 tap();find('其他玩家 · Next').click();live.generation++;find('私聊').click();assert.ok(scene.menu.hidden);
 tap();live.entryGeneration++;scene.foreground(ctx);assert.ok(scene.menu.hidden);
 tap();liveWorld.map='003';scene.foreground(ctx);assert.ok(scene.menu.hidden);liveWorld.map='057';
 tap();scene.accept({type:'phase',phase:'transitioning'});assert.ok(scene.menu.hidden);assert.equal(scene.heroes.size,0);
 assert.deepEqual(drafts,['Iris']);
 // Same-cell names leave space for each other and the pink owner label.
 const oldPos=sim.player.pos;sim.player.pos=actor().pos;
 for(const [i,name] of ['One','Two','Three'].entries()){
  const guest={...hero,id:41+i,key:'3:'+(41+i),entry_generation:21+i,name};
  enter(guest);scene.drawEntity(ctx,guest);
 }
 scene.foreground(ctx);sim.player.pos=oldPos;
 const y=labels.slice(-3).map(r=>r[2]);
 assert.deepEqual(y,[54,39,24]);
 const unloaded=scene.heroes.get('3:43').avatar;
 emit('entity_removed',{key:'3:43',entry_generation:23});
 await load(images.at(-1));assert.equal(unloaded.current,null);
 assert.equal(scene.heroes.has('3:43'),false);
 const a=new window.AvatarRenderer(window.LRMM_AVATARS);
 for(const bad of [{color:undefined},{resource:1},{equipment_observed:null},{equipment_observed:{1:{slot:3,item:13}}}]){
  await a.selectVisible({...hero,...bad});assert.equal(a.selectionKey,null);
 }
 console.log('Remote scene passed: movement, equipment, companions, stale identities, menu roles, overlap and drag');
})().catch(e=>{console.error(e);process.exitCode=1});
