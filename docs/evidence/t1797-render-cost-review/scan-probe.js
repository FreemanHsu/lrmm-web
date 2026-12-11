// CPU-only equivalent of world-player ground/object visibility+queue preparation.
// No canvas/GPU/DOM/entities, no production edits, no full-render timing claim.
const fs=require('node:fs'),crypto=require('node:crypto'),N=require('../../../web/navigation.js');
const src=fs.readFileSync('web/world-player.js');
const cases=[['023',{x:203,y:149}],['006',{x:187,y:193}],['003',{x:73,y:35}],['057',{x:104,y:106}]];
function run(map,cell){
 const data=JSON.parse(fs.readFileSync(map==='057'?'web/world.json':`web/maps/${map}/world.json`));
 const p=N.gridToWorld(cell.x,cell.y),camera={x:p.x-640,y:p.y-410};
 const visible=(x,y,w,h)=>x+w>=camera.x&&x<=camera.x+1280&&y+h>=camera.y&&y<=camera.y+820;
 function scan(){let tiles=0;for(let x=0;x<data.width/2;x++)for(let y=0;y<data.height/2;y++){
  const wx=(x+y)*64,wy=(y-x)*32-16;if(!visible(wx,wy,128,64))continue;tiles++;
 }
 const layers=[[],[],[]];for(const o of data.objects){if(!o.visible)continue;const t=data.textures[o.texture];if(!visible(o.x+t.dx,o.y+t.dy,t.w,t.h))continue;layers[o.category].push(o)}
 layers[2].sort((a,b)=>a.y-b.y||a.id-b.id);
 const queue=layers[0].map(o=>({y:o.y,id:o.id,draw:()=>o.id}));queue.push({y:p.y,id:'character',draw:()=>0});queue.sort((a,b)=>a.y-b.y);
 const drawOrder=queue.map(o=>({id:o.id,y:o.y}));return {tiles,objects:layers.flat().length,queue:drawOrder.length};}
 for(let i=0;i<100;i++)scan();const samples=[];let counts;
 for(let i=0;i<1000;i++){const t=performance.now();counts=scan();samples.push(performance.now()-t)}samples.sort((a,b)=>a-b);
 return {map,cell,iterations:1000,counts,p50_ms:samples[500],p95_ms:samples[950],max_ms:samples.at(-1)};
}
console.log(JSON.stringify({scope:'subset CPU-only microbenchmark; no canvas, GPU, DOM, network or animation runtime',source_sha256:crypto.createHash('sha256').update(src).digest('hex'),cases:cases.map(v=>run(...v))},null,2));
