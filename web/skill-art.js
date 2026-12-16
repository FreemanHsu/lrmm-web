/* Owner and pet effects have large sparse frame tables. Only the fixed local files
 * below can be requested. Incoming skill data never supplies a URL. */
(function(root){
 'use strict';
 const families=[
  {kind:'stun',skill:11,property:'areaStunPresentation',create:p=>new root.AreaStunPresentation(p)},
  {kind:'heal',skill:12,property:'areaHealPresentation',create:p=>new root.AreaHealPresentation(p)},
  {kind:'damage',skill:13,property:'areaDamagePresentation',create:p=>new root.AreaDamagePresentation(root.LRMM_LOW_FIREBALL_ASSETS,p)}
 ];
 const pending=new Map();
 const pet={kind:'pet',property:'petFamilyPresentation'};
 let version=0,petVersion=0;
 function request(kind){
  if(pending.has(kind))return pending.get(kind);
  const task=new Promise(resolve=>{
   const script=root.document.createElement('script'),key=kind==='pet'?'PET_FAMILY_ASSETS':'LRMM_AREA_'+kind.toUpperCase()+'_ASSETS';
   script.async=true;
   script.src=kind==='pet'?'pet-family/pet-family-assets.js':'area-'+kind+'/area-'+kind+'-assets.js';
   const finish=ok=>{
    script.onload=script.onerror=null;
    script.remove();
    const pack=ok?root[key]:null;
    delete root[key];
    resolve(pack);
   };
   script.onload=()=>finish(true);
   script.onerror=()=>finish(false);
   root.document.head.append(script);
  }).finally(()=>pending.delete(kind));
  pending.set(kind,task);
  return task;
 }
 function release(family){
  root[family.property]?.destroy();
  root[family.property]=null;
 }
 // A visible pet can need graphics even when this character has no pet skills.
 // Share the fixed download, never set or clear the owner's capability here.
 let remote=null,loading=null;
 function remotePet(){
  if(root[pet.property]?.pack)return root[pet.property];
  if(!loading){
   const task=request('pet').then(pack=>{
    if(loading!==task||!pack)return;
    const renderer=new root.PetFamilyPresentation(pack);
    if(renderer.pack)remote=renderer;
   }).catch(()=>{});
   loading=task;
  }
  return remote;
 }
 function clear(){
  version++;petVersion++;families.forEach(release);release(pet);
  loading=null;remote?.destroy();remote=null;
 }
 // Pet and owner capability deltas can arrive in either order. Only the
 // corresponding family invalidates its own outstanding load.
 async function syncPet(capabilities,current,context=null){
  if(!current())return [];
  const token=++petVersion;
  const valid=()=>token===petVersion&&current();
  const demand=capabilities?.casters?.some(row=>[15,21].includes(row.profile.skill));
  if(!demand){
   if(!context)release(pet);
   return [];
  }
  if(root[pet.property])return [];
  try{
   // Spectators create detached timelines. The idle loader has no receipts
   // and can become the owner renderer without re-parsing the same pack.
   const pack=remote?.pack||await request(pet.kind);
   if(!valid())return [];
   const presentation=remote||(pack&&new root.PetFamilyPresentation(pack));
   if(!presentation?.pack){
    presentation?.destroy();
    return ['pet'];
   }
   presentation.reset(context);
   root[pet.property]=presentation;
   // If the owner won a shared request, invalidate its later observer callback.
   loading=null;remote=null;
   return [];
  }catch(_){return valid()?['pet']:[]}
 }
 async function sync(state,current,context=null){
  if(!current())return [];
  const token=++version,missing=[];
  const valid=()=>token===version&&current();
  await Promise.all(families.map(async family=>{
   const {kind,skill,property,create}=family;
   const cap=state['area_'+kind+'_capability'];
   if(!valid())return;
   // Retain an existing controller across skill deltas. Its seen set and
   // active instances belong to the entry and must survive partial updates.
   if(cap?.skill!==skill){
    if(!context)release(family);
    return;
   }
   if(root[property])return;
   try{
    const pack=await request(kind);
    if(!valid())return;
    const presentation=pack&&create(pack);
    if(!presentation?.pack||kind==='damage'&&!presentation.areaPack){
     presentation?.destroy();
     missing.push(skill);
     return;
    }
    presentation.reset(context);
    root[property]=presentation;
   }catch(_){if(valid())missing.push(skill)}
  }));
  return valid()?missing:[];
 }
 root.SkillArt={sync,syncPet,remotePet,clear};
})(window);
