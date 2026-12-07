/* Fixed source records through the production renderer, including rejection before drawing. */
const assert307=require('node:assert/strict'),fs307=require('node:fs'),vm307=require('node:vm');
const code307=fs307.readFileSync(__dirname+'/../../web/map-object-renderer.js','utf8');
const sandbox307={window:{}};vm307.runInNewContext(code307,sandbox307);
const render307=sandbox307.window.MapObjectRenderer;
const pins307=JSON.parse(code307.match(/const INITIAL_PINS=(.*);\n/)[1]);
const clone307=x=>JSON.parse(JSON.stringify(x));
let objects307=0,rejections307=0,noWrite307=0;
function reject307(world){assert307.throws(()=>render307.validateWorld(world));rejections307++;}
for(const [map,pin] of Object.entries(pins307)){
 const textures=[],byResource={};
 for(const [name,t] of Object.entries(pin.textures)){
  byResource[name]=textures.length;
  textures.push(t.render_kind?clone307(t):{...clone307(t),sx:0,sy:0});
 }
 // Non-target rows are merely test scaffolding; no complete-world claim.
 const world={map,initial_reference_projection:clone307(pin.projection),textures,
  objects:Array.from({length:pin.object_count},(_,id)=>({id,texture:0}))};
 for(const [id,o] of Object.entries(pin.objects))world.objects[Number(id)]={...clone307(o),texture:byResource[o.resource]};
 // A no-write texture can never be shared with scaffolding or any other object.
 const ordinary=textures.findIndex(t=>t.render_kind===undefined);
 for(const o of world.objects)if(!o.reference_profile)o.texture=ordinary;
 render307.validateWorld(world);
 const before=JSON.stringify(world);
 for(const id of Object.keys(pin.objects)){
  const o=world.objects[Number(id)],t=textures[o.texture];objects307++;
  if(t.render_kind){
   noWrite307++;
   const ctx=new Proxy({}, {get(){throw Error('no-write canvas read')},set(){throw Error('no-write canvas write')}});
   for(const camera of [{x:0,y:0},{x:o.x,y:o.y},{x:1e9,y:-1e9}])
    for(const opacity of [0,128/255,1])render307.draw(ctx,null,o,t,camera,opacity);
  }else{
   for(const camera of [{x:0,y:0},{x:o.x+0.5,y:o.y-0.5},{x:1e9,y:1e9}]){
    let calls=[];const ctx={drawImage:(...args)=>calls.push(args)};
    render307.draw(ctx,'atlas',o,t,camera,0.5);
    assert307.deepEqual(calls,[['atlas',t.sx,t.sy,t.w,t.h,Math.round(o.x+t.dx-camera.x),Math.round(o.y+t.dy-camera.y),t.w,t.h]]);
    assert307.equal(ctx.globalAlpha,1);
   }
  }
  for(let i=0;i<34;i++){
   const changed=clone307(world);changed.objects[Number(id)].raw[i]^=1;reject307(changed);
  }
  for(const [key,value] of Object.entries({action:0,source_action:0,effective_action:0,step:1,direction:1,speed:99,category:3,x:0,y:0,visible:false,native_visible:false,animation_enabled:true,reference_profile:'unknown'})){
   const changed=clone307(world);changed.objects[Number(id)][key]=value;reject307(changed);
  }
  const changed=clone307(world);changed.objects[Number(id)].dynamic=true;reject307(changed);
 }
 assert307.equal(JSON.stringify(world),before);
 for(const field of ['profile','map_sha256','manifest_sha256','source_sha256','object_ids','raw_status']){
  const changed=clone307(world);changed.initial_reference_projection[field]='unknown';reject307(changed);
 }
 for(const [i,t] of textures.entries()){
  for(const [key,value] of Object.entries({mirror:true,frame:0,dx:1,w:1,source:'unknown.an',render_kind:'unknown',sparse_frame:{},image:{}})){
   const changed=clone307(world);changed.textures[i][key]=value;reject307(changed);
  }
  if(t.render_kind)for(const key of ['sx','sy','dimension_query_frame']){
   const changed=clone307(world);changed.textures[i][key]=0;reject307(changed);
  }
 }
 const noProjection=clone307(world);delete noProjection.initial_reference_projection;reject307(noProjection);
 const stripped=clone307(world);delete stripped.initial_reference_projection;
 for(const o of stripped.objects)for(const k of ['reference_profile','source_action','effective_action','native_visible','animation_enabled'])delete o[k];reject307(stripped);
 const mixed=clone307(world);mixed.ina_projections={ob016:{profile:'ob138-enabled-tail-v1'}};reject307(mixed);
 const unknown=clone307(world);unknown.map='999';reject307(unknown);
 const removed=clone307(world);removed.objects.pop();reject307(removed);
 const duplicate=clone307(world);duplicate.objects[0]=duplicate.objects[1];reject307(duplicate);
}
assert307.equal(objects307,70);assert307.equal(noWrite307,2);
console.log(JSON.stringify({t307:'production renderer verified',objects:objects307,ordinary:68,no_write:2,rejections:rejections307}));
