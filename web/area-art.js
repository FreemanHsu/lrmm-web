/* Area effects have large sparse frame tables. Only the fixed local files
 * below can be requested. Incoming skill data never supplies a URL. */
(function(root){
 'use strict';
 const families=[
  {kind:'stun',skill:11,property:'areaStunPresentation',create:p=>new root.AreaStunPresentation(p)},
  {kind:'heal',skill:12,property:'areaHealPresentation',create:p=>new root.AreaHealPresentation(p)},
  {kind:'damage',skill:13,property:'areaDamagePresentation',create:p=>new root.AreaDamagePresentation(root.LRMM_LOW_FIREBALL_ASSETS,p)}
 ];
 const pending=new Map();
 let version=0;
 function request(kind){
  if(pending.has(kind))return pending.get(kind);
  const task=new Promise(resolve=>{
   const script=root.document.createElement('script'),key='LRMM_AREA_'+kind.toUpperCase()+'_ASSETS';
   script.async=true;
   script.src='area-'+kind+'/area-'+kind+'-assets.js';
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
 function clear(){version++;families.forEach(release)}
 async function sync(state,current,context=null){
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
 root.AreaArt={sync,clear};
})(window);
