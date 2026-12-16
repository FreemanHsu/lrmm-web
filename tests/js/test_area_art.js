'use strict';
const assert=require('node:assert/strict');
const pending=[],created=[];
class Presentation {
 constructor(pack,areaPack){this.pack=pack?.valid?pack:null;this.areaPack=areaPack;created.push(this)}
 reset(context){this.context=context}
 destroy(){this.destroyed=true}
}
const w=global.window={document:{
 createElement(tag){assert.equal(tag,'script');return {remove(){this.removed=true}}},
 head:{append(s){pending.push(s)}}
},PetFamilyPresentation:Presentation,AreaHealPresentation:Presentation,AreaStunPresentation:Presentation,AreaDamagePresentation:Presentation,
 LRMM_LOW_FIREBALL_ASSETS:{valid:true}};
require('../../web/skill-art.js');
const art=w.SkillArt;
const cap={area_heal_capability:{skill:12}},valid=()=>true;
async function run(){
 await art.sync({},valid);assert.equal(pending.length,0);
 await art.sync({area_stun_capability:{skill:'11'}},valid);assert.equal(pending.length,0);
 const a=art.sync(cap,valid),b=art.sync(cap,valid);
 assert.equal(pending.length,1);
 const s=pending.shift();assert.equal(s.src,'area-heal/area-heal-assets.js');
 w.LRMM_AREA_HEAL_ASSETS={valid:true};s.onload();
 await Promise.all([a,b]);
 assert.equal(created.length,1);assert.ok(s.removed);
 assert.equal(w.LRMM_AREA_HEAL_ASSETS,undefined);
 const heal=w.areaHealPresentation;
 await art.sync(cap,valid);assert.equal(w.areaHealPresentation,heal);
 await art.sync({},valid,{});assert.equal(w.areaHealPresentation,heal);
 await art.sync({},valid);assert.ok(heal.destroyed);assert.equal(w.areaHealPresentation,null);
 const c=art.sync(cap,valid);art.clear();
 w.LRMM_AREA_HEAL_ASSETS={valid:true};pending.shift().onload();await c;
 assert.equal(w.areaHealPresentation,null);assert.equal(created.length,1);
 let live=true;
 const d=art.sync(cap,()=>live);
 live=false;w.LRMM_AREA_HEAL_ASSETS={valid:true};pending.shift().onload();await d;
 assert.equal(w.areaHealPresentation,null);assert.equal(created.length,1);
 const e=art.sync(cap,valid);pending.shift().onerror();
 assert.deepEqual(await e,[12]);assert.equal(w.areaHealPresentation,null);
 const f=art.sync(cap,valid);
 w.LRMM_AREA_HEAL_ASSETS={valid:false};pending.shift().onload();
 assert.deepEqual(await f,[12]);assert.ok(created.at(-1).destroyed);
 const ctx={},g=art.sync({area_damage_capability:{skill:13}},valid,ctx);
 w.LRMM_AREA_DAMAGE_ASSETS={valid:true};pending.shift().onload();
 assert.deepEqual(await g,[]);assert.equal(w.areaDamagePresentation.context,ctx);
 art.clear();assert.ok(created.at(-1).destroyed);
 const demand={casters:[{profile:{skill:21}}]};
 await art.syncPet({casters:[{profile:{skill:19}}]},valid);
 assert.equal(pending.length,0);
 const first=art.syncPet(demand,valid);
 const second=art.syncPet(demand,valid,ctx);
 assert.equal(pending.length,1);
 assert.equal(pending[0].src,'pet-family/pet-family-assets.js');
 await art.sync({},valid,ctx);
 w.PET_FAMILY_ASSETS={valid:true};pending.shift().onload();
 await Promise.all([first,second]);
 const pet=w.petFamilyPresentation;
 assert.equal(pet.context,ctx);assert.equal(w.PET_FAMILY_ASSETS,undefined);
 await art.syncPet(null,valid,ctx);assert.equal(w.petFamilyPresentation,pet);
 await art.syncPet(null,valid);assert.equal(w.petFamilyPresentation,null);
 assert.ok(pet.destroyed);
 const stale=art.syncPet(demand,valid,ctx);
 await art.syncPet({casters:[]},valid,ctx);
 w.PET_FAMILY_ASSETS={valid:true};pending.shift().onload();await stale;
 assert.equal(w.petFamilyPresentation,null);
 const late=art.syncPet(demand,valid);
 art.clear();
 w.PET_FAMILY_ASSETS={valid:true};pending.shift().onload();await late;
 assert.equal(w.petFamilyPresentation,null);
 assert.equal(art.remotePet(),null);
 assert.equal(art.remotePet(),null);
 assert.equal(pending.length,1);
 const remoteTask=pending.shift();
 art.clear();
 w.PET_FAMILY_ASSETS={valid:true};remoteTask.onload();
 await new Promise(resolve=>setImmediate(resolve));
 assert.equal(art.remotePet(),null);
 assert.equal(pending.length,1);
 w.PET_FAMILY_ASSETS={valid:true};pending.shift().onload();
 await new Promise(resolve=>setImmediate(resolve));
 const observer=art.remotePet();
 assert.ok(observer?.pack);assert.equal(w.petFamilyPresentation,null);
 assert.equal(art.remotePet(),observer);
 await art.syncPet(null,valid);
 assert.equal(art.remotePet(),observer);
 const warmed=created.length;
 await art.syncPet(demand,valid,ctx);
 assert.equal(w.petFamilyPresentation,observer);assert.equal(observer.context,ctx);
 assert.equal(pending.length,0);assert.equal(created.length,warmed);
 art.clear();assert.ok(observer.destroyed);
 for(const ownerFirst of [true,false]){
  const before=created.length;
  if(!ownerFirst)assert.equal(art.remotePet(),null);
  const own=art.syncPet(demand,valid,ctx);
  if(ownerFirst)assert.equal(art.remotePet(),null);
  assert.equal(pending.length,1);
  w.PET_FAMILY_ASSETS={valid:true};pending.shift().onload();
  await own;await new Promise(resolve=>setImmediate(resolve));
  assert.equal(created.length,before+1);
  assert.equal(w.petFamilyPresentation,art.remotePet());
  assert.equal(w.petFamilyPresentation.context,ctx);
  art.clear();assert.ok(created.at(-1).destroyed);
 }
 // An obsolete owner request cannot claim a newly validated observer renderer.
 const oldOwner=art.syncPet(demand,valid,ctx);
 assert.equal(art.remotePet(),null);
 await art.syncPet(null,valid);
 w.PET_FAMILY_ASSETS={valid:true};pending.shift().onload();
 await oldOwner;await new Promise(resolve=>setImmediate(resolve));
 assert.equal(w.petFamilyPresentation,null);assert.ok(art.remotePet()?.pack);
 art.clear();
 console.log('Area art demand, deduplication, stale events, errors, active skill deltas and teardown verified');
}
run().catch(e=>{console.error(e);process.exitCode=1});
