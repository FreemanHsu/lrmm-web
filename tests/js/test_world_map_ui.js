'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const SOURCE=process.env.WORLD_MAP_UI_SOURCE||path.resolve(__dirname,'../../web/world-map-ui.js');
// Coordinates/names from T1457 original map.sct; image decoding is a controlled DOM fixture.
const pack=()=>({schema_version:1,profile:'original1707-world-map-et009-v1',width:800,height:600,marker_rule:'x_nonzero',
 image_data_url:'data:image/png;base64,aGVsbG8=',maps:{'057':{x:461,y:565,name:'马吉利塔'},'111':{x:90,y:255,name:'布迈'},'130':{x:0,y:0,name:'新手区'}}});
function state(map='057',epoch=876,entry=50){return {phase:'online',ready:true,connected:true,epoch,entry_generation:entry,map,
 world:{map,player:{name:'1707120702',entity_id:22,type:0,cell:[1,2]},owner_motion_eligibility:{epoch,entry_generation:entry,generation:11,kind:'entry',confirmed:false,target:null,motion_revision:null}}};}
function setup(assets=pack(),destination){
 const nodes={};
 for(const id of ['panel','map-name','status','position','image','marker','legend']){
  const listeners=new Map();nodes['world-map-'+id]={hidden:id==='panel',style:{},attrs:{},textContent:'',naturalWidth:0,naturalHeight:0,complete:false,src:'',
   setAttribute(k,v){this.attrs[k]=v},removeAttribute(k){delete this.attrs[k];if(k==='src')this.src=''},
   addEventListener(k,fn){listeners.set(k,fn)},removeEventListener(k){listeners.delete(k)},listeners};
 }
 const forbidden=()=>{throw Error('WorldMap must not open network, register keys, or issue game requests')};
 const document={getElementById:id=>nodes[id],addEventListener:forbidden};
 const window={document,WORLD_MAP_ASSETS:assets,worldPreview:{live:{post:forbidden}},fetch:forbidden};
 if(destination){
  window.DailyRoute=require('../../web/daily-route.js');
  nodes['daily-destination']=destination;
  document.createElement=tag=>{
   assert.equal(tag,'canvas');
   const calls=[],ctx=Object.fromEntries(['clearRect','beginPath','moveTo','lineTo','stroke','setLineDash','arc','fill'].map(k=>[k,(...a)=>calls.push([k,...a])]));
   return {style:{},setAttribute(){},getContext:()=>ctx,calls,remove(){this.removed=true}};
  };
  nodes['world-map-position'].insertBefore=(overlay,marker)=>assert.equal(marker,nodes['world-map-marker']);
 }
 vm.runInNewContext(fs.readFileSync(SOURCE,'utf8'),{window,fetch:forbidden,XMLHttpRequest:forbidden,WebSocket:forbidden,EventSource:forbidden,Image:forbidden});
 const ui=new window.WorldMapUI({document,assets}),image=nodes['world-map-image'];
 const load=()=>{image.naturalWidth=800;image.naturalHeight=600;image.complete=true;image.listeners.get('load')?.()};
 return {ui,nodes,image,load,marker:nodes['world-map-marker'],name:nodes['world-map-map-name'],status:nodes['world-map-status']};
}
test('original region coordinates trace only the selected walking itinerary and clear on local or unreachable destinations',()=>{
 const destination={value:'migrita-shop',addEventListener(k,fn){this[k]=fn},removeEventListener(k,fn){assert.equal(this[k],fn);delete this[k]}};
 const assets=pack();
 Object.assign(assets.maps,{'003':{x:487,y:538,name:'马吉利塔北部'},'017':{x:556,y:493,name:'米格瑞塔东海岸'},'059':{x:524,y:469,name:'米格瑞塔'}});
 const f=setup(assets,destination),overlay=f.ui.overlay;
 f.load();f.ui.sync(state(),9);assert.equal(overlay.hidden,false);
 assert.match(f.status.textContent,/马吉利塔 → 马吉利塔北部 → 米格瑞塔东海岸 → 米格瑞塔/);
 assert.deepEqual(overlay.calls.filter(c=>c[0]==='lineTo'),[['lineTo',487,538],['lineTo',556,493],['lineTo',524,469]]);
 for(const id of ['111','guild']){
  destination.value=id;destination.change();assert(overlay.hidden);assert.match(f.status.textContent,/本图步行出口.*马吉利塔北部/);
 }
 destination.value='tree';destination.change();assert(!overlay.hidden);
 f.ui.clear();destination.change();assert(overlay.hidden);assert(f.marker.hidden);
 f.ui.destroy();assert(overlay.removed);assert.equal(destination.change,undefined);
});
test('authoritative region percentage, original names; no cell/target inference or shell ownership',()=>{
 const f=setup(),s=state();f.ui.sync(s,9);assert(f.marker.hidden);f.load();assert.equal(f.marker.hidden,false);
 assert.equal(f.marker.style.left,`${461/800*100}%`);assert.equal(f.marker.style.top,`${565/600*100}%`);assert.equal(f.name.textContent,'马吉利塔 · 地图 057');
 s.world.player.cell=[250,250];s.world.owner_motion_eligibility.target=[0,0];f.ui.sync(s,9);assert.equal(f.marker.style.left,`${461/800*100}%`);
 assert.match(f.nodes['world-map-legend'].textContent,/网页适配.*不是角色坐标/);assert.equal(f.nodes['world-map-panel'].hidden,true);
 s.world.player.entity_id=8191;delete s.world.owner_motion_eligibility.generation;f.ui.sync(s,9);assert.equal(f.marker.hidden,false,'full owner 13-bit identity; motion revision is not a map position gate');
 f.nodes['world-map-panel'].hidden=false;f.ui.sync(s,9);assert.equal(f.nodes['world-map-panel'].hidden,false);
});
test('new entry/switch wins over late old snapshots; entry counter may reset in newer epoch',()=>{
 const f=setup();f.load();f.ui.sync(state(),9);f.ui.sync(state('111',877,2),10);
 assert.equal(f.name.textContent,'布迈 · 地图 111');assert.equal(f.marker.style.left,'11.25%');
 for(const [s,g]of [[state(),9],[state('057',876,51),10],[state('057',877,1),10],[{...state(),phase:'offline',world:null},9]]){f.ui.sync(s,g);assert.equal(f.name.textContent,'布迈 · 地图 111');assert.equal(f.marker.hidden,false)}
});
test('delayed image completion paints only current context; clear/offline never restores prior marker',()=>{
 const f=setup(),late=f.image.listeners.get('load');f.ui.sync(state(),9);f.ui.sync(state('111',877,51),10);f.image.naturalWidth=800;f.image.naturalHeight=600;late();assert.equal(f.marker.style.left,'11.25%');
 f.ui.sync({...state('111',878,52),phase:'offline',ready:false,connected:false,world:null},11);late();assert(f.marker.hidden);assert.equal(f.marker.style.left,'');assert.equal(f.name.textContent,'当前地图：待同步');
 f.ui.sync(state('057',879,53),12);assert(!f.marker.hidden);f.ui.clear();late();assert(f.marker.hidden);assert.equal(f.marker.attrs['aria-label'],undefined);
 f.ui.destroy();late();f.ui.sync(state('111',880,54),13);assert(f.marker.hidden);assert.equal(f.image.listeners.size,0);
});
test('unknown map and original x0 show explicit text without invented coordinates',()=>{
 const f=setup();f.load();f.ui.sync(state('130'),9);assert(f.marker.hidden);assert.equal(f.name.textContent,'新手区 · 地图 130');assert.match(f.status.textContent,/暂无原区域标点/);
 f.ui.sync(state('999',877,51),10);assert(f.marker.hidden);assert.equal(f.name.textContent,'当前地图：999');assert.match(f.status.textContent,/索引中没有/);assert.equal(f.marker.style.left,'');
});
test('invalid phase, identity, map and entry proof clear without mutating snapshots',()=>{
 for(const edit of [s=>s.phase='entering',s=>s.ready=1,s=>s.connected=false,s=>s.epoch=true,s=>s.entry_generation=0,s=>s.world.map='111',s=>s.world.player.entity_id=-1,s=>s.world.player.entity_id=8192,s=>s.world.player.name='',s=>s.world.player.type=true,s=>s.world.owner_motion_eligibility.epoch++,s=>s.world.owner_motion_eligibility.entry_generation++,s=>delete s.world.owner_motion_eligibility,s=>s.world.entry_generation=4]){
  const f=setup();f.load();f.ui.sync(state(),9);const s=state();edit(s);const frozen=JSON.stringify(s);f.ui.sync(s,9);assert(f.marker.hidden);assert.equal(JSON.stringify(s),frozen);
 }
 const f=setup();f.load();const s=state();f.ui.sync(s,9);s.world.player={...s.world.player};f.image.listeners.get('load')();assert(f.marker.hidden,'late completion cannot use replaced identity object');
});
test('strict original pack/data-image/bounds and actual decoded dimensions; errors never retain a marker',()=>{
 for(const edit of [p=>p.schema_version=2,p=>p.profile='other',p=>p.width=801,p=>p.height=599,p=>p.marker_rule='center',p=>p.image_data_url='https://example.invalid/map.png',p=>p.maps['057'].x=800,p=>p.maps['057'].y=600,p=>p.maps['057'].x=true]){
  const p=pack();edit(p);const f=setup(p);assert.equal(f.image.src,'');f.ui.sync(state(),9);assert(f.marker.hidden);assert.match(f.status.textContent,/原图暂不可用/);
 }
 const f=setup();f.ui.sync(state(),9);f.image.naturalWidth=799;f.image.naturalHeight=600;f.image.listeners.get('load')();assert(f.marker.hidden);f.load();assert(!f.marker.hidden);f.image.listeners.get('error')();assert(f.marker.hidden);
});
test('text remains text; image-only local interaction has no key/network/game listener',()=>{
 const p=pack();p.maps['057'].name='<img src=x>';const f=setup(p);f.load();f.ui.sync(state(),9);assert.equal(f.name.textContent,'<img src=x> · 地图 057');
 let prevented=false;f.image.listeners.get('dragstart')({preventDefault(){prevented=true}});assert(prevented);assert.deepEqual([...f.image.listeners.keys()],['load','error','dragstart']);
 assert.deepEqual([...f.nodes['world-map-panel'].listeners.keys()],[]);
});
if(process.env.WORLD_MAP_ASSETS){
 test('frozen real builder pack accepted without external image requests',()=>{
  const real=require(path.resolve(process.env.WORLD_MAP_ASSETS)),f=setup(real);f.ui.sync(state(),9);f.load();assert.equal(f.name.textContent,'马吉利塔 · 地图 057');assert.equal(f.marker.hidden,false);assert.equal(f.image.src,real.image_data_url);assert.equal(Object.keys(real.maps).length,212);
 });
}
