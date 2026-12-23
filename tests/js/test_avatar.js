const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window={};const images=[];
global.Image=class{constructor(){images.push(this)}set src(value){this.path=value}};
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/src/world/avatar.js','utf8'));
const pack={render_profile:'hair-layer4-v2',supported:true,atlas:'actual.png',tile_width:164,tile_height:160,atlas_columns:10,anchor:[82,120],clips:[{action:0,direction:0,duration_ms:50,steps:[{tile:11,ms:50}]}]};
const world={epoch:7,player:{type:0,color:8569},inventory:{equipment:{1:{item:9315},3:{item:9001}}}};
const key='0:9315:9001:8569',nextKey='0:9315:9002:8569';
const nextWorld={...world,inventory:{equipment:{1:{item:9315},3:{item:9002}}}};
const nextPack={...pack,atlas:'other-armor.png'};
const make=()=>new window.AvatarRenderer({[key]:pack,[nextKey]:nextPack});
const state=avatar=>({current:avatar.current,image:avatar.image,reason:avatar.reason});
function start(avatar,w=world,valid=()=>true){
 const count=images.length,pending=avatar.select(w,valid);
 assert.equal(images.length,count+1,'a cache miss starts a controlled image load');
 return {pending,image:images.at(-1)};
}
async function complete(load,success=true){load.image[success?'onload':'onerror']();await load.pending}
let passed=0;
async function test(name,run){await run();passed++;console.log('Avatar: '+name)}
(async()=>{
 await test('exact equipment, color, type, variable tile bounds and anchor',async()=>{
  const avatar=make(),load=start(avatar);assert.equal(load.image.path,pack.atlas);await complete(load);
  assert.equal(avatar.current,pack);assert.equal(avatar.image,load.image);
  const draws=[],ctx={drawImage:(...args)=>draws.push(args)};
  avatar.draw(ctx,{pos:{x:100,y:200},direction:0,elapsed:0},{x:10,y:20},0);
  assert.deepEqual(draws[0].slice(1),[164,160,164,160,8,60,164,160]);
  for(const unsupported of [
   {...world,player:{type:0,color:123}},
   {...world,player:{type:1,color:8569}},
   {...world,inventory:{equipment:{1:{item:9316},3:{item:9001}}}},
   {...world,inventory:{equipment:{1:{item:9315},3:{item:9003}}}},
  ]){
   await avatar.select(unsupported);assert.equal(avatar.current,null);assert.equal(avatar.image,null);assert.match(avatar.reason,/尚未导出/);
  }
  const count=images.length;await avatar.select(world);assert.equal(images.length,count);assert.equal(avatar.current,pack);
 });
 await test('empty equipment requires authoritative complete snapshot and never masks malformed items',async()=>{
  const nakedPack={...pack,atlas:'naked.png'},avatar=new window.AvatarRenderer({'0:0:0:8569':nakedPack});
  const naked={...world,pets_snapshot_complete:true,inventory:{pocket:{},equipment:{}}};
  for(const invalid of [
   {...naked,pets_snapshot_complete:false},{...naked,pets_snapshot_complete:undefined},
   {...naked,player:{type:'0',color:8569}},{...naked,player:{type:0,color:'8569'}},
   {...naked,inventory:undefined},{...naked,inventory:{equipment:{}}},
   {...naked,inventory:{pocket:{},equipment:[]}},
   ...[0,null,false,'0',-1,1.5].map(item=>({...naked,inventory:{pocket:{},equipment:{1:{item}}}})),
  ]){const count=images.length;await avatar.select(invalid);assert.equal(images.length,count);assert.equal(avatar.current,null)}
  const load=start(avatar,naked);await complete(load);assert.equal(avatar.current,nakedPack);
  await avatar.select({...naked,pets_snapshot_complete:false});assert.equal(avatar.current,null);assert.equal(avatar.image,null);
 });
 await test('5905 keeps the equipped identity on the exact unarmed hb000 atlas',async()=>{
  const baseKey='type0-hb000-unarmed-a0-w0-c8569-hair-layer4-v2',id='0:0:5905:8569';
  const base={...pack,key:baseKey,atlas:`appearance/${baseKey}/atlas.png`,character_type:0,color:8569,
   color_rendering:{layer:4,mode:'hair_tint'},equipment:{weapon:{item:0},armor:{item:0}}};
  const loadCatalog=(body,other={})=>{
   const w={LRMM_AVATARS:{'0:0:0:8569':body,...other}};
   vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/src/world/avatar.js','utf8'),{window:w,Image:global.Image});
   return w;
  };
  for(const change of [{color:23017},{render_profile:'body-layer1'},{atlas:'unrelated.png'},
   {equipment:{weapon:{item:9315},armor:{item:0}}},{color_rendering:{layer:1,mode:'body_tint'}},{supported:false}]){
   assert.equal(loadCatalog({...base,...change}).LRMM_AVATARS[id],undefined);
  }
  for(const color of [22176,23017]){
   const key=baseKey.replace('8569',color),atlas=`appearance/${key}/atlas.png`;
   const catalog=loadCatalog(base,{[`0:0:0:${color}`]:{...base,color,key,atlas}}).LRMM_AVATARS;
   assert.equal(catalog[`0:0:5905:${color}`].atlas,atlas);
   assert.equal(catalog[id].atlas,base.atlas);
  }
  assert.equal(loadCatalog(base,{[id]:nextPack}).LRMM_AVATARS[id],nextPack,'preserve dedicated art');
  const w=loadCatalog(base),avatar=new w.AvatarRenderer(w.LRMM_AVATARS);
  const equipped={...world,pets_snapshot_complete:true,inventory:{pocket:{},equipment:{3:{item:5905}}}};
  await avatar.select({...equipped,pets_snapshot_complete:false});assert.equal(avatar.current,null);
  const load=start(avatar,equipped);assert.equal(load.image.path,base.atlas);await complete(load);
  assert.equal(avatar.selectionKey,id);assert.equal(avatar.current,w.LRMM_AVATARS[id]);
  assert.equal(avatar.current.key,'type0-hb000-unarmed-a5905-w0-c8569-hair-layer4-v2');
  assert.equal(avatar.current.equipment.armor.item,5905);assert.equal(base.equipment.armor.item,0);
  await avatar.select({...equipped,player:{type:0,color:23017}});assert.equal(avatar.current,null);
  await complete(start(avatar,{...equipped,inventory:{pocket:{},equipment:{}}}));
  assert.equal(avatar.current,base);assert.equal(avatar.selectionKey,'0:0:0:8569');
 });
 await test('four hero banks share verified art only, preserving separate armor and weapon identities',async()=>{
  const catalog={},expected=new Map();
  for(const [kind,color,low,second,warrior] of [[0,8569,189,192,8346],[1,10719,199,202,8347],[2,5624,219,222,8349],[3,605,209,212,8348]]){
   for(const [weapon,bank] of [[0,0],[5911+kind,1],[second,2],[6108+kind,3]]){
    const file=bank?`hw${kind}0${bank-1}`:'unarmed',name=`type${kind}-hb${kind}00-${file}-a0-w${weapon}-c${color}-hair-layer4-v2`;
    const src={...pack,character_type:kind,key:name,color,atlas:`appearance/${name}/atlas.png`,
     color_rendering:{layer:4,mode:'hair_tint'},equipment:{armor:{item:0},weapon:{item:weapon,image_number:bank,item_type:bank===3?0:bank-1}}};
    catalog[`${kind}:${weapon}:0:${color}`]=src;
    for(const w of bank===1?[5911+kind,5922+kind,5933+kind,5944+kind,low,low+1,low+2,warrior,warrior+11]:[weapon]){
     for(const a of [0,5905,5916,5927,5938,6102,8353,8364])expected.set(`${kind}:${w}:${a}:${color}`,src.atlas);
    }
   }
  }
  const w={LRMM_AVATARS:catalog};
  vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/src/world/avatar.js','utf8'),{window:w,Image:global.Image});
  assert.equal(Object.keys(w.LRMM_AVATARS).length,expected.size);
  for(const [id,atlas] of expected){
   const actual=w.LRMM_AVATARS[id];
   assert.equal(actual.atlas,atlas);
   assert.equal([actual.character_type,actual.equipment.weapon.item,actual.equipment.armor.item,actual.color].join(':'),id);
  }
  const avatar=new w.AvatarRenderer(w.LRMM_AVATARS);
  const silver={player:{type:3,color:605},inventory:{equipment:{1:{item:5925},3:{item:5927}}}};
  const load=start(avatar,silver);await complete(load);
  assert.equal(avatar.current.key,'type3-hb300-hw300-a5927-w5925-c605-hair-layer4-v2');
  await avatar.select({...silver,player:{type:0,color:8569}});assert.equal(avatar.current,null);
  await avatar.select({...silver,player:{type:3,color:8569}});assert.equal(avatar.current,null);
  const tiger={player:{type:3,color:605},inventory:{equipment:{1:{item:6111},3:{item:6102}}}};
  await complete(start(avatar,tiger));
  assert.equal(avatar.current.key,'type3-hb300-hw302-a6102-w6111-c605-hair-layer4-v2');
  assert.equal(avatar.current.equipment.weapon.item_type,0);
  assert.equal(avatar.current.equipment.weapon.image_number,3);
  assert.equal(avatar.current.atlas,catalog['3:6111:0:605'].atlas);
  assert.notEqual(avatar.current.atlas,catalog['3:5914:0:605'].atlas);
  await avatar.select({...tiger,player:{type:0,color:8569}});assert.equal(avatar.current,null);
  for(const change of [null,{item_type:2},{image_number:1}]){
   const old={...catalog},bank=old['3:6111:0:605'];
   if(!change)delete old['3:6111:0:605'];
   else old['3:6111:0:605']={...bank,equipment:{...bank.equipment,weapon:{...bank.equipment.weapon,...change}}};
   const oldWindow={LRMM_AVATARS:old};
   vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/src/world/avatar.js','utf8'),{window:oldWindow,Image:global.Image});
   assert.equal(oldWindow.LRMM_AVATARS['3:6111:6102:605'],undefined);
   assert.equal(oldWindow.LRMM_AVATARS['3:5925:6102:605'].atlas,catalog['3:5914:0:605'].atlas);
  }
 });
 await test('old wrong-layer cache cannot display even with matching equipment identity',async()=>{
  for(const profile of [undefined,'body-layer1','hair-layer4-v1']){
   const old={...pack,render_profile:profile},avatar=new window.AvatarRenderer({[key]:old}),count=images.length;
   await avatar.select(world);assert.equal(images.length,count);assert.equal(avatar.current,null);
  }
 });
 await test('same epoch slow A cannot overwrite fast B even when both remain valid',async()=>{
  const avatar=make(),a=start(avatar,world,()=>true),b=start(avatar,nextWorld,()=>true);
  await complete(b);const expected=state(avatar);await complete(a);
  assert.deepEqual(state(avatar),expected);assert.equal(avatar.current,nextPack);assert.equal(avatar.image,b.image);
 });
 await test('clear cancels a pending success without caller invalidation',async()=>{
  const avatar=make(),a=start(avatar);avatar.clear();const expected=state(avatar);await complete(a);
  assert.deepEqual(state(avatar),expected);assert.equal(avatar.current,null);assert.equal(avatar.image,null);assert.match(avatar.reason,/尚未同步/);
 });
 await test('clear cancels a pending error without caller invalidation',async()=>{
  const avatar=make(),a=start(avatar);avatar.clear();const expected=state(avatar);await complete(a,false);assert.deepEqual(state(avatar),expected);
 });
 await test('late failure cannot replace a newer success reason',async()=>{
  const avatar=make(),a=start(avatar),b=start(avatar,nextWorld);await complete(b);const expected=state(avatar);
  await complete(a,false);assert.deepEqual(state(avatar),expected);assert.match(avatar.reason,/已加载实际/);
 });
 await test('unknown combination and null world cancel earlier loads',async()=>{
  for(const replacement of [{...world,player:{type:0,color:123}},null]){
   const avatar=make(),a=start(avatar);await avatar.select(replacement);const expected=state(avatar);
   await complete(a);assert.deepEqual(state(avatar),expected);assert.equal(avatar.current,null);
  }
 });
 await test('latest failure stays visible after an older success arrives',async()=>{
  const avatar=make(),a=start(avatar),b=start(avatar,nextWorld);await complete(b,false);const expected=state(avatar);
  await complete(a);assert.deepEqual(state(avatar),expected);assert.equal(avatar.image,null);assert.match(avatar.reason,/资源加载失败/);
 });
 await test('same key selections still have independent revisions',async()=>{
  const avatar=make(),a=start(avatar),b=start(avatar);await complete(b);const expected=state(avatar);
  await complete(a);assert.deepEqual(state(avatar),expected);assert.equal(avatar.image,b.image);
 });
 await test('caller generation invalidates loads while static cache remains reusable',async()=>{
  const avatar=make();let generation=1;const a=start(avatar,world,()=>generation===1);generation=2;
  const expected=state(avatar);await complete(a);assert.deepEqual(state(avatar),expected);
  const count=images.length;await avatar.select(world,()=>generation===2);
  assert.equal(images.length,count);assert.equal(avatar.current,pack);assert.equal(avatar.image,a.image);
 });
 await test('cached images and unsupported reasons still require caller validity',async()=>{
  const avatar=make();await complete(start(avatar));const count=images.length;
  await avatar.select(world,()=>false);assert.equal(images.length,count);assert.equal(avatar.current,null);assert.equal(avatar.image,null);assert.match(avatar.reason,/尚未同步/);
  await avatar.select({...world,player:{type:0,color:123}},()=>false);assert.match(avatar.reason,/尚未同步/);
 });
 await test('cached newer selection cancels an older pending selection',async()=>{
  const avatar=make();await complete(start(avatar,nextWorld));const a=start(avatar);const count=images.length;
  await avatar.select(nextWorld);assert.equal(images.length,count);const expected=state(avatar);
  await complete(a);assert.deepEqual(state(avatar),expected);assert.equal(avatar.current,nextPack);
 });
 await test('same key new caller generation does not revive an invalid selection',async()=>{
  const avatar=make();let generation=1;const a=start(avatar,world,()=>generation===1);generation=2;
  const b=start(avatar,world,()=>generation===2);await complete(b);const expected=state(avatar);
  await complete(a);assert.deepEqual(state(avatar),expected);assert.equal(avatar.image,b.image);
 });
 await test('late duplicate cache insertion does not evict another resident key',async()=>{
  const avatar=make(),a=start(avatar),b=start(avatar);await complete(b);
  for(let color=1;color<=3;color++){
   avatar.catalog[`0:9315:9001:${color}`]={...pack,atlas:`color-${color}.png`};
   await complete(start(avatar,{...world,player:{type:0,color}}));
  }
  const keys=[...avatar.cache.keys()],expected=state(avatar);await complete(a);
  assert.deepEqual([...avatar.cache.keys()],keys);assert.equal(avatar.cache.size,4);assert.deepEqual(state(avatar),expected);
 });
 await test('cache stays within four images, reuses hits and reloads evicted keys',async()=>{
  const avatar=make(),loads=[];
  for(let color=1;color<=6;color++){
   avatar.catalog[`0:9315:9001:${color}`]={...pack,atlas:`color-${color}.png`};
   loads.push(start(avatar,{...world,player:{type:0,color}}));
  }
  await complete(loads[5]);const expected=state(avatar);
  for(let i=4;i>=0;i--){await complete(loads[i]);assert.ok(avatar.cache.size<=4);assert.deepEqual(state(avatar),expected)}
  assert.equal(avatar.cache.size,4);assert.equal(avatar.cache.has('0:9315:9001:6'),false);
  const count=images.length;await avatar.select({...world,player:{type:0,color:1}});assert.equal(images.length,count);
  await complete(start(avatar,{...world,player:{type:0,color:6}}));assert.equal(avatar.cache.size,4);assert.equal(avatar.image.path,'color-6.png');
 });
 await test('explicit native cast step uses current outfit and direction without changing actor clock',async()=>{
  const avatar=make(),load=start(avatar);await complete(load);
  const cast={action:3,direction:0,duration_ms:2000,steps:Array.from({length:20},(_,i)=>({tile:100+i,ms:100}))};
  avatar.current={...pack,clips:[...pack.clips,cast]};const draws=[],ctx={drawImage:(...args)=>draws.push(args)};
  const actor={pos:{x:100,y:200},direction:7,elapsed:123456},before=structuredClone(actor);
  for(const step of [0,1,3,4,9,19]){
   avatar.draw(ctx,actor,{x:10,y:20},3,{action:3,direction:0,step});
   const tile=100+step;assert.deepEqual(draws.at(-1).slice(1,5),[tile%10*164,Math.floor(tile/10)*160,164,160]);
  }
  assert.deepEqual(actor,before);assert.equal(draws[0][0],load.image);
 });
 await test('remote clip reuses exact frames and falls back on loss, allocation failure or excess extent',async()=>{
  const entity={kind:3,resource:0,type:0,color:8569,
   equipment_observed:{1:{slot:1,item:9315},3:{slot:3,item:9001}}};
  const actor={pos:{x:100,y:200},direction:0,elapsed:0};
  const frames=(tiles,action=0)=>({action,direction:0,duration_ms:tiles.length*50,
   steps:tiles.map(tile=>({tile,ms:50}))});
  const clips=[frames([11,11,22]),frames([0,1,2,3,4,5,6,7,8],1),frames([90],2)];
  const avatar=new window.AvatarRenderer({[key]:{...pack,clips}});
  const pending=avatar.selectVisible(entity),image=images.at(-1);
  Object.assign(image,{naturalWidth:1640,naturalHeight:640});
  await complete({image,pending});
  const copies=[],draws=[],ctx={drawImage:(...args)=>draws.push(args)};
  const render=action=>avatar.draw(ctx,actor,{x:10,y:20},action);
  let lost,allocations=0;
  const surface={addEventListener:(name,fn)=>{lost=fn},getContext:()=>({drawImage:(...a)=>copies.push(a)})};
  window.document={createElement:()=>{allocations++;return surface}};
  try{
   render(0);actor.elapsed=101;render(0);
   assert.equal(allocations,1);assert.equal(copies.length,2);
   assert.deepEqual(copies[0],[image,164,160,164,160,0,0,164,160]);
   assert.deepEqual(copies[1],[image,328,320,164,160,164,0,164,160]);
   assert.deepEqual(draws.at(-1),[surface,164,0,164,160,8,60,164,160]);
   lost();render(0);
   assert.deepEqual(draws.at(-1),[image,328,320,164,160,8,60,164,160]);
   for(const action of [1,2]){render(action);assert.equal(draws.at(-1)[0],image)}
   assert.equal(allocations,1);
   window.document.createElement=()=>{allocations++;throw Error('allocation')};
   render(0);render(0);assert.equal(allocations,2);assert.equal(draws.at(-1)[0],image);
   await avatar.select(world);render(0);
   assert.equal(avatar.clipCache,null);assert.equal(allocations,2);assert.equal(draws.at(-1)[0],image);
   await avatar.selectVisible({...entity,type:1});
   assert.equal(avatar.current,null);assert.equal(avatar.clipCache,null);
  }finally{delete window.document}
 });
 console.log(`Avatar: ${passed} cases passed`);
})().catch(e=>{console.error(e);process.exitCode=1});
