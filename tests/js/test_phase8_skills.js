'use strict';
// Production owner and pet panels, synthetic world and deterministic bridge clock.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element {
 constructor(){this.dataset={};this.children=[];this.textContent='';this.value=''}
 replaceChildren(...children){this.children=children}
 append(...children){this.children.push(...children)}
 setAttribute(k,v){this[k]=v}
}
function fixture(){
 const nodes=new Map(),timers=new Map();
 const $=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)};
 const document={getElementById:$,createElement:()=>new Element(),addEventListener(){}};
 let now=100.5,next=1,writes=0;
 const window={setTimeout(fn,delay){const id=next++;timers.set(id,{fn,at:now+delay});return id},clearTimeout:id=>timers.delete(id)};
 const context=vm.createContext({document,window,crypto:{randomUUID:()=>String(next++)}});
 for(const script of ['skill','fireball','area-stun','area-damage','area-heal','pet-target',
                       'self-evasion','monster-stun','owner-cleanse','owner-pet-positive','owner-snatcher','pet-heal'])
  vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+script+'-ui.js','utf8'),context,{filename:script+'.js'});
 const vitals={hp:50,max_hp:150,status:0,stats:[...Array(10).fill(1),50,140,150,150]};
 const caster={slot:0,generation:5,resource:208,level:16};
 const monster={kind:4,id:17,key:'4:17',resource:208,entry_generation:7,hp:40,max_hp:120,status:0,cell:[101,100],target:[101,100],motion_revision:6};
 const world={map:'057',entry_generation:7,player:{...vitals,entity_id:22,entry_generation:7},combat:{target:null},entities:{'4:17':monster},
  skills_snapshot_complete:true,skills:[6,8,11,12,13].map(skill=>({skill,level:skill===6?5:1})),
  pets_snapshot_complete:true,pets:{'0:0':{...caster,...vitals,storage:0,stats_current:true,variant:0}}};
 const motion=new Map([0,1].map(slot=>[slot,{slot,generation:slot?5:0,motion_revision:1,cell:[100+slot,100],target:[100+slot,100],position_valid:true}]));
 const live={epoch:3,generation:1,ready:true,motion,pending:new Set(),bridgeNow:()=>now,post(){writes++;throw Error('Unexpected send')}};
 const state={ready:true,epoch:3,last_event_id:5,world,skill_cooldown_until:0,
  fireball_capability:{skill:8,level:1,mp_cost:15,max_distance:8,cooldown_ms:5500,target:'monster'},
  area_stun_capability:{skill:11,level:1,mp_cost:110,max_distance:4,target_range:4,cooldown_ms:6000,duration_ms:4500,target:'monster'},
  area_damage_capability:{skill:13,level:1,mp_cost:70,max_distance:8,target_range:4,cooldown_ms:6000,duration_ms:0,target:'monster'},
  area_heal_capability:{skill:12,level:1,mp_cost:70,max_distance:8,target_range:4,cooldown_ms:6000,duration_ms:0,target:'own_area_center'},
  pet_target_capabilities:{casters:[{caster,cooldown_until:0,profile:{profile_id:'own-pet20-level2-v1',skill:20,level:2,resource:208,pet_generation:5,pet_level:16,mp_cost:10,max_distance:8,cooldown_ms:5000,target:'monster'}}]}};
 const pass=()=>'',view={live,getTarget:()=>monster,fireballGate:pass,areaStunGate:pass,areaDamageGate:pass,areaHealGate:pass};
 const panel=new window.SkillPanel({onCast(){writes++}});window.gameplay={skillPanel:panel};
 const owners=[window.fireballUI=new window.FireballUI(view),window.areaStunUI=new window.AreaStunUI(view),
  window.areaDamageUI=new window.AreaDamageUI(view),window.areaHealUI=new window.AreaHealUI(view)];
 const pet=new window.PetTargetUI({live,$,getTarget:()=>({kind:4,id:17,generation:7,resource:208}),petTargetGate:pass});
 const target=(skill,duration_ms)=>({skill,level:1,target:'monster',mp_cost:40,max_distance:8,cooldown_ms:6000,duration_ms});
 Object.assign(state,{phase:'online',entry_generation:7,
  self_effect_capabilities:{profiles:[{skill:1,level:2,target:'self',mp_cost:12,effect:1,cooldown_ms:4500,duration_ms:3000}]},
  monster_stun_capability:target(4,4000),owner_weaken_capability:target(9,5500),owner_bind_capability:target(10,5500),
  owner_snatcher_capability:{skill:5,level:7,target:'monster',mp_cost:80,max_distance:8,duration_ms:0,cooldown_ms:4000},
  owner_cleanse_capability:{skill:25,level:1,target:'self_or_owned_pet',mp_cost:40,max_distance:8,duration_ms:0,cooldown_ms:3000},
  pet_heal_capability:{skill:6,level:5,target:'own_active_pet',mp_cost:70,max_distance:8,cooldown_ms:4000},
  owner_pet_positive_capability:{profile_id:'owner2-level7-own-pet-v1',skill:2,level:7,target:'own_active_pet',mp_cost:60,max_distance:8,cooldown_ms:4500,duration_ms:4500,effect:2}});
 Object.assign(world.player,{name:'Fixture',type:0});
 world.pets['0:0'].name='Pet';
 world.skill_effects={epoch:3,kind:3,entity:22,complete:true,effects:[],known_absent:[]};
 for(const [skill,level] of [[1,2],[2,7],[4,1],[5,7],[9,1],[10,1],[25,1]])world.skills.push({skill,level});
 for(const role of ['SelfEvasion','MonsterStun','OwnerWeaken','OwnerBind','OwnerSnatcher','OwnerCleanse','PetHeal','OwnerPetPositive']){
  const id=role[0].toLowerCase()+role.slice(1);
  view[id+'Gate']=pass;
  const ui=window[id+'UI']=new window[role+'UI'](view);
  owners.push(ui);
 }
 const cd=window.ownerSkillCooldown;
 const sync=()=>{cd.sync(state,live);panel.paint(world,true);for(const ui of [...owners,pet])ui.sync(state)};
 sync();
 const event=patch=>{
  const e={type:'skill_operation',id:6,epoch:3,skill_cooldown_until:5600.5,operation:{kind:'fireball',epoch:3},...patch};
  cd.event(e,live);panel.paint(world,true);for(const ui of owners)ui.event(e);
 };
 function advance(ms){
  now+=ms;
  for(const [id,t] of [...timers])if(t.at<=now){timers.delete(id);t.fn()}
 }
 return {owners,pet,panel,cd,world,live,state,monster,$,advance,sync,event,timers,get writes(){return writes}};
}
(async()=>{
 const f=fixture();
 assert.ok(f.panel.selectSelf());
 f.event({});
 assert.equal(f.panel.selected,false);
 assert.match(f.$('skills-mp').textContent,/冷却剩余 6 秒/);
 assert.equal(f.$('skill-self-select').disabled,true);
 for(const ui of f.owners){assert.match(ui.gate(),/冷却/,ui.constructor.name);assert.equal(ui.select(),false)}
 assert.equal(f.pet.gate(),'','owner cooldown never blocks pet spells');
 f.event({id:4,skill_cooldown_until:0});
 f.event({id:7,epoch:2,skill_cooldown_until:99999});
 f.event({id:8,stream:0,skill_cooldown_until:99999});
 f.event({id:9,operation:{prior_session:true},skill_cooldown_until:99999});
 f.cd.sync(f.state,f.live);
 f.advance(5499);
 assert.equal(f.cd.remaining(),1);assert.equal(f.panel.selectSelf(),false);
 for(const ui of f.owners)assert.match(ui.gate(),/剩余 1 秒/);
 f.advance(1);
 assert.equal(f.$('skill-self-select').disabled,false);
 for(const ui of f.owners)assert.equal(ui.gate(),'',ui.constructor.name);
 assert.equal(f.timers.size,0);assert.equal(f.writes,0);
 for(let i=4;i<f.owners.length;i++){
  const g=fixture(),ui=g.owners[i];
  assert.equal(ui.select(),true,ui.constructor.name);
  assert.ok(ui.preview);
  g.event({});
  assert.equal(ui.preview,null,ui.constructor.name);
  g.advance(5500);
  assert.equal(ui.gate(),'');
  assert.equal(ui.preview,null);
  assert.equal(g.writes,0);
 }
 const fresh=fixture();
 fresh.state.skill_cooldown_until=4100.5;
 fresh.live.generation++;
 fresh.sync();
 for(const ui of fresh.owners)assert.match(ui.gate(),/剩余 4 秒/);
 assert.equal(fresh.pet.gate(),'');
 fresh.advance(4000);
 for(const ui of fresh.owners)assert.equal(ui.gate(),'');
 assert.equal(fresh.writes,0);
 f.event({id:10,operation:{kind:'self_heal'},skill_cooldown_until:9600.5});
 assert.match(f.owners[0].gate(),/冷却剩余 4 秒/);
 f.live.generation++;
 f.advance(4000);
 assert.equal(f.timers.size,0);assert.equal(f.writes,0);
 for(const index of [1,2,3]){
  for(const role of ['center','caster','revision','pending']){
   const g=fixture(),ui=g.owners[index],center=index===3?g.live.motion.get(1):g.monster;
   assert.equal(index===3?ui.selectTarget(0):ui.select(),true);
   if(role==='revision')center.motion_revision++;
   else if(role==='pending')g.live.pending.add('moving');
   else{
    const m=role==='center'?center:g.live.motion.get(0);
    m.cell=[102,100];m.target=[102,100];
   }
   ui.paint();assert.equal(ui.preview,null);
   g.live.pending.clear();await ui.confirm();
   assert.equal(g.writes,0);
  }
 }
 const g=fixture();
 g.state.pet_target_capabilities.casters[0].cooldown_until=5100.5;
 g.sync();g.advance(4999);
 assert.match(g.$('pet-target-status').textContent,/剩余 0\.1 秒/);
 assert.equal(g.$('pet-target-select').disabled,true);assert.equal(g.panel.selectSelf(),true);
 g.advance(1);
 assert.equal(g.$('pet-target-select').disabled,false);assert.equal(g.writes,0);assert.equal(g.timers.size,0);
 console.log('Phase 8: 12 owner panels, independent pets, refresh, expiry, 8 stale previews and 12 area cases passed');
})().catch(error=>{console.error(error);process.exitCode=1});
