'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const {appearance,heroPose}=require('../../web/src/world/view.js');
const assets=__dirname+'/../../web/assets/';
const row={type:0,head:8569,weapon:192,armor:5905};
const pack={atlas:'appearance/gear-0-2.png',color:8569,character_type:0,render_profile:'hair-layer4-v2',
 color_rendering:{mode:'hair_tint',layer:4},equipment:{weapon:{image_number:2},armor:{item:0}},
 anchor:[81,120],tile_width:162,tile_height:160,atlas_columns:12,supported:true,
 clips:[{direction:0,action:0,duration_ms:20,steps:[{tile:13,ms:20}]},{direction:0,action:7,steps:[]}]};
function setup(actual=false){
 const loads=[];
 const w={GEAR_MOTION:{weapons:{192:[0,2]},armor:[5905],packs:{'0-2':pack}},
  LRMM_AVATARS:{'0:5911:5905:8569':{...pack,atlas:'base.png'}}};
 const context=vm.createContext({window:w,Image:class{
  set src(url){this.url=url;loads.push(this);if(actual)this.onload()}
 }});
 if(actual)for(const file of ['avatar-assets.js','gear-motion.js'])vm.runInContext(fs.readFileSync(assets+file,'utf8'),context);
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/src/world/avatar.js','utf8'),context);
 const avatar=new w.AvatarRenderer(w.LRMM_AVATARS);
 return {loads,avatar,w,choose:(r=row,remote=false,valid)=>avatar.selectActor(r,appearance(r),remote,valid)};
}
test('bank checks type, hair, body, atlas and weapon signature; missing clips use a same-facing idle',async()=>{
 const {avatar,loads,choose}=setup(),pending=choose(row,true);
 assert.equal(loads[0].url,pack.atlas);loads[0].onload();await pending;assert.ok(avatar.remote);
 const draw=[];
 avatar.draw({drawImage:(...a)=>draw.push(a)},{pos:{x:100,y:200},direction:0,elapsed:40},{x:10,y:20},7);
 assert.deepEqual(draw[0].slice(1),[162,160,162,160,9,60,162,160]);
 for(const override of [{character_type:1},{color:0},{atlas:'bad.png'},{equipment:{}},{color_rendering:{layer:1}}]){
  const s=setup();s.w.GEAR_MOTION.packs['0-2']={...pack,...override};
  const p=s.choose();assert.equal(s.loads[0].url,'base.png');s.loads[0].onload();await p;
 }
});
test('failed bank falls back only for the current actor, stale callbacks never change selection',async()=>{
 const a=setup(),p=a.choose(row,true);
 a.loads[0].onerror();await new Promise(resolve=>setImmediate(resolve));
 a.loads[1].onload();await p;assert.equal(a.avatar.image.url,'base.png');assert.ok(a.avatar.remote);
 for(const result of ['onload','onerror']){
  const b=setup(),old=b.choose(),fresh=b.choose({...row,weapon:5911},true);
  b.loads[1].onload();await fresh;b.loads[0][result]();await old;
  assert.ok(b.avatar.remote);assert.equal(b.avatar.image.url,'base.png');assert.equal(b.loads.length,2);
  const c=setup(),gone=c.choose(row,false,()=>false);
  c.loads[0][result]();await gone;assert.equal(c.avatar.current,null);assert.equal(c.loads.length,1);
 }
});
test('hero actions prioritize authoritative death and movement, consume a bounded recoil, and restart on transitions',()=>{
 const actor={row:{weapon:192,hp:20,target_id:'monster'}};
 heroPose(actor,null,20);assert.equal(actor.pose,7);assert.equal(actor.poseElapsed,0);
 heroPose(actor,null,50);assert.equal(actor.poseElapsed,30);
 actor.row.weapon=0;heroPose(actor,null,60);assert.equal(actor.pose,2);
 actor.recoilUntil=240;heroPose(actor,null,80);assert.equal(actor.pose,4);
 heroPose(actor,{skills:{casting:'fireball'}},240);assert.equal(actor.pose,3);
 heroPose(actor,{rest:true},280);assert.equal(actor.pose,8);
 actor.row.moving=true;heroPose(actor,null,300);assert.equal(actor.pose,1);
 actor.row.hp=0;heroPose(actor,null,310);assert.equal(actor.pose,5);
});
test('all four actual templates resolve every eligible equipment ID and all 72 clips within each atlas',
 {skip:!fs.existsSync(assets+'gear-motion.js')},async()=>{
 const {choose,w,avatar}=setup(true);
 const items=require('../../server/content/v010.json').catalog.market.items;
 const arms=Object.entries(items).filter(([,item])=>item.part==='weapon');
 const armor=Object.entries(items).filter(([,item])=>item.part==='armor').map(([key])=>Number(key)).sort((a,b)=>a-b);
 const {weapons,packs}=w.GEAR_MOTION;
 assert.deepEqual([...w.GEAR_MOTION.armor],armor);
 assert.equal(arms.length,137);assert.equal(armor.length,36);
 const tested=new Set();let index=0;
 for(const [key,item] of arms){
  const type=Number(item.template),head=[8569,10719,5624,605][type];
  assert.equal(weapons[key][0],type);
  const bank=weapons[key][1];
  for(const remote of [false,true]){
   await choose({type,head,weapon:Number(key),armor:armor[index++%armor.length]},remote);
   assert.equal(avatar.current.equipment.weapon.image_number,bank);
   assert.equal(avatar.current.color,head);assert.equal(avatar.remote,remote);
   if(bank!==1)assert.equal(avatar.current,packs[type+'-'+bank]);
   tested.add(avatar.current.atlas);
  }
 }
 for(const type of [0,1,2,3]){
  await choose({type,head:[8569,10719,5624,605][type],weapon:0,armor:0});
  tested.add(avatar.current.atlas);
 }
 assert.equal(tested.size,24);
 for(const p of [...Object.values(packs),...Object.values(w.LRMM_AVATARS)].filter((p,i,all)=>all.findIndex(x=>x.atlas===p.atlas)===i)){
  const png=fs.readFileSync(assets+p.atlas),width=png.readUInt32BE(16),height=png.readUInt32BE(20);
  assert.equal(p.clips.length,72);
  for(let action=0;action<9;action++)for(let direction=0;direction<8;direction++){
   const c=p.clips.find(c=>c.action===action&&c.direction===direction);
   assert.ok(c?.steps.length&&c.duration_ms>0);
   assert.equal(c.duration_ms,c.steps.reduce((s,v)=>s+v.ms,0));
   for(const {tile} of c.steps){
    assert.ok(tile>=0&&(tile%p.atlas_columns+1)*p.tile_width<=width&&
     (Math.floor(tile/p.atlas_columns)+1)*p.tile_height<=height);
   }
  }
 }
});

test('dye colors select 90 exact motion banks and 15 portraits, with no eager image loads',
 {skip:!fs.existsSync(assets+'gear-motion.js')},async()=>{
 const {choose,avatar,loads,w}=setup(true);
 const urls=new Set(),defaults=[8569,10719,5624,605];
 assert.equal(loads.length,0);
 let portraits=0;
 for(const [type,preset] of defaults.entries()){
  const weapons=Object.entries(w.GEAR_MOTION.weapons).filter(([,v])=>v[0]===type);
  for(const head of new Set([preset,8569,23017,22176])){
   assert.ok(fs.existsSync(assets+'character-creation/type'+type+'-head'+head+'-rgb565.png'));
   portraits++;
   for(const [weapon,[,bank]] of [['0',[type,0]],...weapons]){
    for(const remote of [true,false]){
     await choose({type,head,weapon:Number(weapon),armor:remote?5905:0},remote);
     const pack=avatar.current;
     assert.equal(pack.color,head);
     assert.equal(pack.character_type,type);
     assert.equal(pack.clips.length,72);
     assert.equal(pack.equipment.weapon.image_number||0,bank);
     assert.equal(avatar.remote,remote);
     assert.equal(avatar.image.url,pack.atlas);
     if(head!==preset)assert.equal(pack.atlas,`appearance/dye-${type}-${bank}-${head}.png`);
     assert.ok(fs.existsSync(assets+pack.atlas));urls.add(pack.atlas);
    }
   }
  }
  const initial=loads.length;
  await choose({type,head:65534,weapon:0,armor:0});
  assert.equal(avatar.current,null);
  assert.equal(loads.length,initial);
 }
 assert.equal(portraits,15);
 assert.equal(urls.size,90);
});
