/* Explicit actual exported-world renderer check. No browser/page-dispatch claim. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
if(process.argv.length!==3)throw Error('provide explicit T307 preview directory');
const root=path.resolve(process.argv[2]),repo=path.resolve(__dirname,'../..');
if(!root.startsWith(path.join(repo,'var','t307')+path.sep))throw Error('expected task-local T307 output');
global.window={};vm.runInThisContext(fs.readFileSync(path.join(repo,'web/map-object-renderer.js'),'utf8'));
const renderer=window.MapObjectRenderer;
const manifest=JSON.parse(fs.readFileSync(path.join(repo,'tools/map_initial_reference_manifest.json'),'utf8'));
const report={scope:'actual exported worlds through production renderer API; no browser or world-player dispatch',worlds:{},objects:[]};
for(const map of manifest.maps){
 const file=path.join(root,'maps',map.map_id,'world.json'),raw=fs.readFileSync(file),world=JSON.parse(raw);
 renderer.validateWorld(world);const before=JSON.stringify(world);
 report.worlds[map.map_id]={sha256:crypto.createHash('sha256').update(raw).digest('hex'),objects:world.objects.length};
 for(const row of manifest.outcomes.filter(r=>r.map_id===map.map_id)){
  const obj=world.objects[row.object_id],texture=world.textures[obj.texture];
  const source=manifest.objects.find(o=>o.map_id===map.map_id&&o.id===obj.id);
  for(const [k,v] of Object.entries(source))if(k!=='map_id')assert.deepEqual(obj[k],v);
  const scenarios=[];
  for(const [label,camera] of Object.entries({origin:{x:0,y:0},fractional:{x:obj.x+0.5,y:obj.y-0.5},offscreen:{x:1e9,y:1e9}})){
   for(const opacity of [1,128/255]){
    let calls=[],writes=[];
    const ctx=row.frame_in_bounds?new Proxy({drawImage:(...args)=>calls.push(args)}, {set(target,k,v){writes.push([k,v]);target[k]=v;return true;}}):
      new Proxy({}, {get(){throw Error('no-write read canvas')},set(){throw Error('no-write write canvas')}});
    renderer.draw(ctx,'actual-atlas-contract',obj,texture,camera,opacity);
    if(row.frame_in_bounds){
     assert.equal(texture.render_kind,undefined);
     assert.deepEqual(calls,[['actual-atlas-contract',texture.sx,texture.sy,texture.w,texture.h,Math.round(obj.x+texture.dx-camera.x),Math.round(obj.y+texture.dy-camera.y),texture.w,texture.h]]);
     assert.deepEqual(writes,[['globalAlpha',opacity],['globalAlpha',1]]);
    }else assert.deepEqual(calls,[]);
    scenarios.push({label,opacity,canvas_calls:calls.length,canvas_writes:writes.length});
   }
  }
  report.objects.push({map:map.map_id,id:obj.id,source_action:obj.action,effective_action:obj.effective_action,frame:texture.frame,no_write:!row.frame_in_bounds,scenarios});
 }
 assert.equal(JSON.stringify(world),before);
}
assert.equal(report.objects.length,70);assert.equal(report.objects.filter(o=>o.no_write).length,2);
console.log(JSON.stringify(report,null,2));
