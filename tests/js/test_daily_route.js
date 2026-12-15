// Offline frames over existing generated map bytes; positions/actors are synthetic.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const D=require('../../web/daily-route.js'),N=require('../../web/navigation.js'),C=require('../../web/map-collision.js');
const dataFor=map=>JSON.parse(fs.readFileSync(path.join(__dirname,'../../web',map==='057'?'world.json':`maps/${map}/world.json`),'utf8'));
function frame(map,start,{pet=false,petCount=pet?1:0,open=false}={}){
 const data=dataFor(map),flags=open?new Uint8Array(65536):Uint8Array.from(Buffer.from(data.flags_b64,'base64'));
 const metadata=Uint8Array.from(Buffer.from(data.metadata_b64,'base64'));
 const projection={schema:1,status:'active',map,epoch:10,entry_generation:3,revision:0,profile:C.PROFILE,
  map_sha256:C.resource(data),width:256,height:256,initial_list_observed:false,complete:false,scope:C.SCOPE};
 const collision={projection,flags,metadata},nav=new N.Navigation(256,256,flags);nav.replaceCollision(flags);
 const sim=new N.Simulation(nav,start,start,{petCount}),motion=new Map(),ownerPets={};
 [sim.player,...sim.pets].forEach((a,slot)=>{
  a.serverSlot=slot;a.generation=slot?7:0;a.variant=0;
  motion.set(slot,{generation:a.generation,motion_revision:1,cell:[start.x,start.y],target:[start.x,start.y]});
  if(slot)ownerPets['0:'+(slot-1)]={variant:0,generation:7,resource:208,status:0,hp:100};
 });
 const live={ready:true,epoch:10,generation:2,collision:{status:'active',current:collision},pending:new Map(),movingPost:false,
  slots:[...motion.keys()],motion,ownerPets,ownerRevision:1};
 const world={map,player:{entity_id:22,type:0,name:'offline-fixture',hp:100,status:0},owner_motion_eligibility:{epoch:10,entry_generation:3}};
 return {live,world,data,nav,sim,collision};
}
const actual=(f,p)=>{
 const a=N.planPartyMove(f.nav,f.sim.player,f.sim.pets,p.goal,{route:'native',maxSteps:8,maxNativeSteps:9});
 a.targets=f.live.slots.map(slot=>a.actors.find(a=>a.slot===slot)?.target||[f.sim.pets.find(a=>a.serverSlot===slot).cell.x,f.sim.pets.find(a=>a.serverSlot===slot).cell.y]);
 return a;
};
// Simulate every 253 arrival with local NPC footprints. These masks test
// route refusal and do not determine actual entry permissions or landings.
{
 const raw=fs.readFileSync(path.join(__dirname,'../../research/s0/c/npc.csv'),'utf8');
 const npcs=raw.trim().split(/\r?\n/).slice(1).map(row=>{
  const m=/^npc:\d+,s_npc@\d+,[^,]+,\d+,\d+,(\d+),(\d+),(\d+),/.exec(row);
  assert(m,'unrecognized NPC coordinates');
  return [m[1].padStart(3,'0'),+m[2],+m[3]];
 });
 // Meet on one exact tile. Neither the NPC radius nor just the visible
 // sprite reaching the marker is sufficient to report arrival.
 const meeting=D.edge('057','meet-057');
 assert.equal(meeting.kind,'meeting');
 assert(!D.edge('059','meet-057'));
 for(const [x,y] of [[155,103],[132,82],[100,106],[117,98],[111,99],[121,103],[116,108]]){
  const f=frame('057',{x,y}),owner=f.sim.player,m=f.live.motion.get(0);
  m.position_valid=true;
  for(const [z,u,v] of npcs)if(z==='057')
   for(let i=u-1;i<=u+1;i++)for(let j=v-1;j<=v+1;j++)f.nav.flags[i*256+j]=f.collision.flags[i*256+j]=7;
  assert(!D.arrived(f,meeting));
  for(let n=0;;n++){
   const p=D.plan(f,meeting);
   if(p.status==='at-meeting'){
    assert.deepEqual(owner.cell,{x:117,y:99});
    assert.equal(Math.max(Math.abs(m.cell[0]-117),Math.abs(m.cell[1]-99)),1);
    assert(D.arrived(f,meeting));
    m.target=[117,98];assert(!D.arrived(f,meeting));
    m.target=[117,99];m.position_requires_resync=true;assert(!D.arrived(f,meeting));
    break;
   }
   assert.equal(p.status,'ok',x+','+y+' '+p.reason);
   const from={...owner.cell},a=actual(f,p);
   assert(n<12&&D.valid(f,p,a)&&p.remaining<p.previousRemaining);
   f.sim.plan(owner,p.goal);
   for(let tick=0;tick<1000&&N.partyMoveProgress(a,[owner])==='moving';tick++)f.sim.move(owner);
   assert.equal(N.partyMoveProgress(a,[owner]),'reached');
   m.cell=[from.x,from.y];m.target=[p.goal.x,p.goal.y];owner.motionRevision=++m.motion_revision;
  }
 }
 const closed=frame('057',{x:117,y:98});
 closed.live.motion.get(0).position_valid=true;
 closed.nav.flags[117*256+99]=closed.collision.flags[117*256+99]=7;
 assert.equal(D.plan(closed,meeting).status,'no-route');
 let arrived=0,blocked=0,longest=0;
 for(const [town,total,overlap] of [['057',24,6],['059',36,0],['060',24,0],['063',32,1],['067',64,0]]){
  const limits=dataFor(town).region_metadata.ordered_regions.filter(r=>r.label===253);
  assert.equal(limits.length,1);
  const [{xmin,xmax,ymin,ymax}]=limits,e=D.edge(town,'monas-'+town);
  assert.equal((xmax-xmin+1)*(ymax-ymin+1),total);
  const occupied=new Set();
  for(const [z,u,v] of npcs)if(z===town)
   for(let x=u-1;x<=u+1;x++)for(let y=v-1;y<=v+1;y++)
    if(x>=0&&x<256&&y>=0&&y<256)occupied.add(x*256+y);
  const before=blocked;
  for(let x=xmin;x<=xmax;x++)for(let y=ymin;y<=ymax;y++){
   const f=frame(town,{x,y}),owner=f.sim.player,m=f.live.motion.get(0);
   assert(f.nav.walkable(owner.cell));
   m.position_valid=true;
   for(const id of occupied)f.nav.flags[id]=f.collision.flags[id]=7;
   if(occupied.has(x*256+y)){
    const p=D.plan(f,e);
    assert.equal(p.status,'no-route');assert.equal(p.reason,'blocked-origin');
    assert(!D.arrived(f,e));blocked++;continue;
   }
   const metadata=new DataView(f.collision.metadata.buffer);
   for(let n=0;;n++){
    const p=D.plan(f,e);
    if(p.status==='at-service'){
     assert(D.arrived(f,e)&&p.requiresFreshService);
     longest=Math.max(longest,n);arrived++;break;
    }
    assert.equal(p.status,'ok',town+' '+x+','+y+' '+p.reason);
    const from={...owner.cell},a=actual(f,p);
    assert(n<8&&D.valid(f,p,a)&&p.remaining<p.previousRemaining);
    assert(a.path.every(q=>f.nav.walkable(q)&&metadata.getUint16(2*f.nav.id(q),true)<100));
    f.sim.plan(owner,p.goal);
    for(let tick=0;tick<1000&&N.partyMoveProgress(a,[owner])==='moving';tick++)f.sim.move(owner);
    assert.equal(N.partyMoveProgress(a,[owner]),'reached');
    m.cell=[from.x,from.y];m.target=[p.goal.x,p.goal.y];owner.motionRevision=++m.motion_revision;
   }
  }
  assert.equal(blocked-before,overlap);
 }
 assert.equal(arrived,173);assert.equal(blocked,7);
 console.log('Town layer 253', {arrived,blocked,longest});
}
const measured=[];
for(const [map,destination,start,to] of [
 ['023','057',{x:214,y:120},'006'],['006','057',{x:226,y:186},'003'],
 ['003','057',{x:73,y:35},'057'],['057','023',{x:101,y:85},'003'],
 ['003','023',{x:24,y:182},'006'],['006','023',{x:56,y:217},'023']
]){
 const f=frame(map,start),e=D.edge(map,destination),before=f.nav.flags.slice(),began=performance.now(),p=D.plan(f,e),ms=performance.now()-began;
 measured.push({map,to,start,status:p.status,goal:p.goal,ms:Number(ms.toFixed(2))});
 assert.equal(e.to,to);assert.equal(p.status,'ok',`${map}->${to}: ${p.reason}`);
 assert(D.valid(f,p,actual(f,p)),`${map}->${to} fresh plan`);assert.deepEqual(f.nav.flags,before,'planning must not alter authoritative flags');
 assert(Math.max(Math.abs(start.x-p.goal.x),Math.abs(start.y-p.goal.y))<=8,'bounded next segment');
 assert(p.remaining<p.previousRemaining-1e-6,'actual native target must strictly decrease fresh gate cost');
}
assert.equal(D.edge('999','057'),null);assert.equal(D.edge('023','003').to,'006');assert.equal(D.edge('057','057'),null);
// Keep all 80 historical directions as defaults. Extra crossings must never
// change the first hop of an existing itinerary.
const gates=[
 ['057',101,'003',103],['003',102,'006',103],['006',101,'023',104],
 ['003',101,'017',102],['017',101,'059',102],['059',101,'023',101],['023',102,'014',103],
 ['025',102,'063',101],['063',104,'002',101],['002',103,'006',102],
 ['014',101,'025',103],['111',152,'112',101],['111',151,'113',151],['113',152,'114',101],
 ['057',102,'160',101],['160',102,'161',101],['161',102,'017',103],
 ['025',101,'015',103],['063',102,'015',102],['015',101,'021',103],['021',101,'033',103],
 ['033',101,'031',102],['031',101,'067',101],['033',102,'131',105],['033',104,'035',101],
 ['035',103,'036',103],['036',102,'038',101],['038',103,'060',101],
 ['002',102,'052',103],['063',103,'052',101],['052',102,'050',102],['050',101,'066',102],
 ['066',101,'060',102],['060',103,'081',102],['081',101,'082',102],['082',101,'083',101],
 ['083',102,'084',102],['084',101,'085',101],['085',102,'086',101],['086',102,'087',101]
];
for(const [a,attr,b,layer] of gates)for(const [from,code,to,label] of [[a,attr,b,layer],[b,layer,a,attr]]){
 const edge=D.edge(from,to),map=dataFor(from),metadata=Buffer.from(map.metadata_b64,'base64');
 assert.equal(edge.to,to);assert.equal(edge.attr,code);assert.equal(edge.arrivalLayer,label);
 const cells=[];
 for(let i=0;i<65536;i++)if(metadata.readUInt16LE(i*2)===code)cells.push([i>>8,i%256]);
 const box=points=>[0,1].flatMap(i=>[Math.min(...points.map(p=>p[i])),Math.max(...points.map(p=>p[i]))]);
 assert.deepEqual(edge.bounds,box(cells));
 const regions=dataFor(to).region_metadata.ordered_regions.filter(r=>r.label===label);
 assert.deepEqual(edge.arrival,box(regions.flatMap(r=>[[r.xmin,r.ymin],[r.xmax,r.ymax]])));
 const pins=D.markers(from).filter(m=>m.to===to&&!m.alternate);
 assert.equal(pins.length,1);
 const {x,y}=pins[0],id=x*256+y;
 assert.equal(metadata.readUInt16LE(id*2),code,'marker must lie on the real exit attribute');
 assert.equal(Buffer.from(map.flags_b64,'base64')[id]&1,0,'marker must be walkable');
}
for(const [map,destination,expected] of [
 ['057','lovid',['057','003','006','002']],['002','guild',['002','006','003','057']],
 ['025','flying-dragon',['025','063','002']],['002','boxing-rabbit',['002','063','025']],
 ['057','hells-shop',['057','003','006','002','063']],['063','guild',['063','002','006','003','057']],
 ['057','boxing-rabbit',['057','003','006','023','014','025']],
 ['025','guild',['025','014','023','006','003','057']],
 ['057','tree',['057','003','017']],['057','migrita-shop',['057','003','017','059']],
 ['057','wetland',['057','003','006','023','014']],['014','guild',['014','023','006','003','057']],
 ['059','guild',['059','017','003','057']],['112','114',['112','111','113','114']],
 ['114','bumai-shop',['114','113','111']],['057','111',[]],['114','057',[]],['130','guild',[]],
 ['057','forest-guide',[]],['003','toString',[]],['003',17,[]],
 ['057','161',['057','160','161']],['161','059',['161','017','059']],
 ['063','fragrant-tree',['063','015']],['025','fragrant-tree',['025','015']],
 ['057','tite',['057','003','017','059']],['015','131',['015','021','033','131']],
 ['015','rudis-shop',['015','021','033','031','067']],
 ['033','beheru-warehouse',['033','035','036','038','060']],
 ['057','ancient-stele',['057','003','006','002','052','050','066','060','081','082','083','084']],
 ['087','beheru-shop',['087','086','085','084','083','082','081','060']],
 ['087','244',[]],['111','115',[]],['130','160',[]],['114','ancient-stele',[]]
])assert.deepEqual(D.itinerary(map,destination),expected);
assert.equal(D.edge('057','111'),null);assert.equal(D.edge('111','057'),null);
assert.equal(D.edge('023','014').attr,102);
assert.equal(D.edge('014','023').attr,103);
for(const [a,attr,b,layer] of [['014',102,'023',103],['035',102,'036',104],
                              ['036',101,'038',102],['082',103,'083',103]]){
 for(const [from,code,to,label] of [[a,attr,b,layer],[b,layer,a,attr]]){
  const first=D.edge(from,to),second=D.edge(from,to,true);
  assert.notEqual(first.attr,code,'alternate must be distinct');
  assert.equal(second.attr,code);assert.equal(second.arrivalLayer,label);
  assert.equal(second.alternate,true);
  for(const [selected,other] of [[first,second],[second,first]]){
   const [left,right,top,bottom]=selected.arrival;
   for(const cell of [[left,top],[right,bottom]]){
    assert(D.landingMatches(selected,to,cell));
    assert(!D.landingMatches(other,to,cell));
    assert(!D.landingMatches(selected,from,cell));
    assert(!D.landingMatches({...other,arrival:selected.arrival},to,cell));
   }
   for(const cell of [null,[left,top,0],[left,String(top)],[left-1,top],[right,bottom+1]]){
    assert(!D.landingMatches(selected,to,cell));
   }
  }
  const markers=D.markers(from).filter(m=>m.to===to);
  assert.equal(markers.length,2);
  assert(!markers[0].alternate);assert(markers[1].alternate);
  const {x,y}=markers[1],f=frame(from,{x,y});
  f.live.motion.get(0).position_valid=true;
  assert(D.atExit(f,second));assert(!D.atExit(f,first));
  assert.equal(D.plan(f,second).status,'at-exit');
  assert(!D.atExit(f,{...second,arrivalLayer:first.arrivalLayer}));
  const [l,r,t,bottom]=D.edge(to,from,true).arrival;
  const current=frame(from,{x:l,y:t}),plan=D.plan(current,second);
  assert.equal(plan.status,'ok',from);
  const move=actual(current,plan);
  assert(D.valid(current,plan,move));
  assert(!D.valid(current,{...plan,edge:first},move),'a plan cannot switch gates');
 }
}
assert.equal(D.edge('057','003',true),null);
assert.equal(D.edge('057','supply',true),null);
assert.equal(D.edge('023','014','yes'),null);
assert.equal(D.edge('023','boxing-rabbit',true).attr,103);
// Walk from the other door's landing to the selected door, updating all four
// reported starts independently. Synthetic actors, original map masks.
let crossings=0,segments=0;
for(const [a,b] of [['014','023'],['035','036'],['036','038'],['082','083']]){
 for(const [from,to] of [[a,b],[b,a]])for(const alternate of [true,false]){
  const edge=D.edge(from,to,alternate),other=D.edge(from,to,!alternate);
  const [l,,t]=D.edge(to,from,!alternate).arrival;
  const f=frame(from,{x:l,y:t},{petCount:3}),members=[f.sim.player,...f.sim.pets];
  const metadata=new DataView(f.collision.metadata.buffer);
  for(const m of f.live.motion.values())m.position_valid=true;
  for(let n=0;;n++){
   const plan=D.plan(f,edge);
   if(plan.status==='at-exit'){
    assert(D.atExit(f,edge));assert(!D.atExit(f,other));
    assert.equal(metadata.getUint16(f.nav.id(f.sim.player.cell)*2,true),edge.attr);
    crossings++;segments+=n;
    break;
   }
   assert.equal(plan.status,'ok',from+' '+edge.attr+' '+n+' '+plan.reason);
   const p=actual(f,plan);
   assert(n<64&&D.valid(f,plan,p)&&plan.remaining<plan.previousRemaining);
   assert.equal(p.actors.length,4);
   if(!n){
    for(const pet of f.sim.pets){
     pet.generation++;
     assert(!D.valid(f,plan,p),'pet replacement invalidates the entire planned move');
     pet.generation--;
    }
    assert(D.valid(f,plan,p));
   }
   for(const {slot,target:[x,y]} of p.actors){
    const actor=members[slot],m=f.live.motion.get(slot);
    m.cell=[actor.cell.x,actor.cell.y];m.target=[x,y];actor.motionRevision=++m.motion_revision;
    const route=f.sim.plan(actor,{x,y});assert.equal(route.status,'ok');
    assert(route.path.every(q=>{
     const code=metadata.getUint16(f.nav.id(q)*2,true);
     return code<100||code===edge.attr;
    }));
   }
   for(let i=0;i<1000&&N.partyMoveProgress(p,members)==='moving';i++)for(const actor of members)f.sim.move(actor);
   assert.equal(N.partyMoveProgress(p,members),'reached');
  }
 }
}
assert.equal(crossings,16);
console.log('Paired gates with three pets:',{crossings,segments});
const walkMaps=Object.keys(require('../../tools/map-frontier.json').maps);
const travelMaps=Object.keys(require('../../tools/map-travel.json').maps);
assert.equal(walkMaps.length,22);
assert.deepEqual(travelMaps,['115','183','184']);
assert.deepEqual(Object.keys(globalThis.FRONTIER_MAPS).sort(),[...walkMaps,...travelMaps].sort());
for(const id of walkMaps){
 for(const [from,to] of [['057',id],[id,'057']]){
  const route=D.itinerary(from,to);
  assert.equal(route[0],from);assert.equal(route.at(-1),to);
  assert.equal(new Set(route).size,route.length,'no cycle in a recommended itinerary');
  for(let i=0;i<route.length-1;i++)assert.equal(D.edge(route[i],to).to,route[i+1]);
 }
}
{
 // A saved geometry field must not authorize any movement. Mutate the
 // snapshots in place, even without changing their object or revision.
 const f=frame('060',{x:36,y:98},{petCount:3}),e=D.edge('060','081');
 const p=D.plan(f,e);
 assert.equal(p.status,'ok');assert.equal(p.actors.length,4);
 const a=actual(f,p);assert(D.valid(f,p,a));
 const meta=new DataView(f.collision.metadata.buffer),gates=[];
 for(let i=0;i<65536;i++)if(meta.getUint16(2*i,true)===e.attr)gates.push(i);
 for(const i of gates)meta.setUint16(2*i,101,true);
 assert(!D.valid(f,p,a));assert.equal(D.plan(f,e).status,'no-route');
 for(const i of gates)meta.setUint16(2*i,e.attr,true);
 assert.equal(D.plan(f,e).status,'ok');
 for(const i of gates)f.nav.flags[i]=f.collision.flags[i]=7;
 assert.equal(D.plan(f,e).status,'no-route');
 const other=D.edge('060','038'),reroute=D.plan(f,other);
 assert.equal(reroute.status,'ok');assert(D.valid(f,reroute,actual(f,reroute)));
 f.live.ownerPets['0:2'].generation++;
 assert.equal(D.plan(f,other).status,'unavailable');
}

// Arrival samples near regular gates, independent of layer 254.
const fieldStops=[
 ['057','pet-original-057',91,110,108,119,'宠物兑换C（原级资格）'],
 ['057','pet-level-057',91,110,118,93,'宠物兑换B（升降资格）'],
 ['057','priest-057',91,110,92,196,'蓝祭祀（只看等级）'],
 ['057','kambu-057',91,110,154,93,'坎布 探险队（只查入场券）'],
 ['059','kambu-059',74,229,99,166,'坎布 探险队（只查入场券）'],
 ['063','kambu-063',44,191,134,106,'坎布 探险队（只查入场券）'],
 ['057','expedition-057',91,110,162,105,'流氓兔 探险队（只看目的地）'],
 ['059','expedition-059',74,229,91,162,'流氓兔 探险队（只看入场条件）'],
 ['063','expedition-063',44,191,129,73,'流氓兔 探险队（只看入场条件）'],
 ['057','trial-057',91,110,71,90,'体验道具'],
 ['057','monas-057',91,110,162,96,'莫纳斯'],
 ['059','monas-059',74,229,91,153,'莫纳斯'],
 ['060','monas-060',36,98,75,74,'莫纳斯'],
 ['063','monas-063',44,191,130,64,'莫纳斯'],
 ['067','monas-067',31,175,93,169,'莫纳斯'],
 ['059','trial-059',74,229,126,123,'体验道具'],
 ['060','trial-060',36,98,93,145,'体验道具'],
 ['063','trial-063',44,191,66,147,'体验道具'],
 ['067','trial-067',31,175,212,142,'体验道具'],
 ['031','eva',32,93,96,191,'艾娃（只询问）'],
 ['002','odin',130,228,153,156,'奥丁（只询问）'],
 ['060','shira',36,98,75,58,'隋拉（只询问）'],
 ['050','heri',81,231,138,98,'赫理（只询问）'],
 ['066','gordon',41,212,170,171,'高登（只询问）'],
 ['015','manpis',45,180,168,123,'曼皮斯（只询问）'],
 ['052','elder',151,230,45,39,'村长老奶奶（只询问）'],
 ['021','preda',84,219,191,194,'普莱达（只询问）'],
 ['035','trial-guard',215,123,203,98,'哨兵（仅查看条件）'],
 ['131','canyon-guide',221,231,99,152,'莫纳斯（仅查看目的地）'],
 ['087','cavern-keeper',104,83,120,160,'卡兰斯（仅查看条件）']
];
// Each start is a synthetic free cell in layer 254, never a prediction of a live arrival.
// NPC coordinates come from research/s0/d/npcs.tsv. The two ranch IDs share geometry.
const waypoints=[
 ['059','rooney',143,140,160,69,'鲁尼'],
 ['115','saruni',63,60,148,119,'萨鲁你'],
 ['057','barret-057',91,110,159,104,'巴勒特'],
 ['057','ditt-057',91,110,152,47,'合成能手'],
 ['057','guild-057',91,110,121,95,'兵斌'],
 ['057','debi-057',91,110,163,89,'德比'],
 ['057','kelly-057',91,110,130,95,'凯利克'],
 ['057','hess-057',91,110,70,126,'赫斯'],
 ['183','barret-183',198,127,206,126,'巴勒特'],
 ['184','barret-184',198,127,206,126,'巴勒特']
];
assert.deepEqual(D.itinerary('057','rooney'),['057','003','017','059']);
assert.deepEqual(D.itinerary('059','barret-057'),['059','017','003','057']);
{
 // Exercise the actual destination-menu projection without loading any map asynchronously.
 const options=[],debug=[],daily={
  querySelector(selector){return ['002','057','059','063'].some(m=>selector==='option[value="'+m+'"]')?
    {after:(...nodes)=>options.push(...nodes)}:null},
  append(group){options.push(...group.rows)}
 };
 const document={getElementById:id=>id==='daily-destination'?daily:{add:option=>debug.push(option)},
  createElement(tag){assert.equal(tag,'optgroup');return {rows:[],append(n){this.rows.push(n)}}}};
 const window={FRONTIER_MAPS:globalThis.FRONTIER_MAPS};
 require('node:vm').runInNewContext(fs.readFileSync(path.join(__dirname,'../../web/frontier.js'),'utf8'),
   {document,window,Option:class{constructor(text,value){this.text=text;this.value=value}}});
 for(const [map,key,x,y,ax,ay,label] of [...waypoints,...fieldStops]){
  const data=dataFor(map),e=D.edge(map,key),match=options.filter(o=>o.value===key);
  assert.equal(match.length,1);
  assert.equal(match[0].text,(travelMaps.includes(map)?data.label+'（'+map+'）':data.label)+' · '+label);
  assert.deepEqual(D.itinerary(map,key),[map]);assert.equal(D.landmarkLabel(map,key),label);
  assert.deepEqual(D.markers(map).filter(m=>m.destination===key),[{destination:key,x:ax,y:ay,label}]);
  assert.equal(e.kind,'supply');assert.equal(e.to,map);assert.equal(e.radius,4);
  const origin={'031':'033','002':'006','060':'066','050':'052','066':'050','015':'063','052':'002','021':'015','035':'033','131':'033','087':'086'}[map];
  if(key.startsWith('monas-')){
   for(const from of ['057','067','031','111'])if(from!==map){
    assert.deepEqual(D.itinerary(from,key),[]);assert.equal(D.edge(from,key),null);
   }
  }
  const entryFrom=({'kambu-059':'017','kambu-063':'002','expedition-059':'017','expedition-063':'002','trial-059':'017','trial-063':'002','trial-067':'031','monas-067':'031','monas-059':'017','monas-063':'002'})[key]||origin;
  const layer=entryFrom?D.edge(entryFrom,map).arrivalLayer:254;
  assert(data.region_metadata.ordered_regions.some(r=>r.label===layer&&x>=r.xmin&&x<=r.xmax&&y>=r.ymin&&y<=r.ymax));
  if(entryFrom){
   const [left,right,top,bottom]=D.edge(entryFrom,map).arrival;
   assert(x>=left&&x<=right&&y>=top&&y<=bottom);
  }
  if(!travelMaps.includes(map))continue;
  assert.equal(debug.filter(o=>o.value===map).length,1);
  assert(!options.some(o=>o.value===map),'no walking menu for an NPC-only crossing');
  assert(!D.markers(map).some(m=>m.to),'no invented exit');
  for(const from of [...walkMaps,...travelMaps,'057','059','111']){
   if(from===map)continue;
   assert.deepEqual(D.itinerary(from,key),[]);assert.equal(D.edge(from,key),null);
   assert.equal(D.edge(from,map),null);assert.equal(D.edge(map,from),null);
  }
 }
}

// A short arrival may already be in range. Identical ranch map bytes never
// give the other map's marker, or a frame awaiting position sync, authority.
for(const map of ['183','184']){
 const f=frame(map,{x:202,y:127}),m=f.live.motion.get(0),e=D.edge(map,'barret-'+map);
 m.position_valid=true;
 assert.equal(D.plan(f,e).status,'at-service');
 assert.equal(D.plan(f,D.edge('057','barret-057')).status,'unavailable');
 const other=map==='183'?'184':'183';
 assert.equal(D.plan(f,D.edge(other,'barret-'+other)).status,'unavailable');
 m.position_requires_resync=true;
 assert.equal(D.plan(f,e).status,'unavailable');
 assert(!D.arrived(f,e));
}

// Static source excerpts from s_npc.MYD. Offsets 6990 (250), 7038 (251),
// 2718 (58, server type 2, N0058.sct), 3122 (66) and 9446 (300).
// Retain an occupied NPC footprint and the previous segment's reported C.
// Crossing a gate ends a case: no synthesized cross-map arrival or dispatch.
const walks=[
 ['160','angel-bee',29,74,48,90],['160','angel-bee',36,93,48,90],
 ['160','sharp-beetle',29,74,37,102],['160','sharp-beetle',36,93,37,102],
 ['160','sharp-beetle',48,90,37,102],['160','angel-bee',37,102,48,90],
 ...fieldStops,
 ['031','rudis-guard',32,93,202,138,'守门者蓝焰恶魔'],
 ['035','oasis-035',215,123,167,65,'仙人掌'],
 ['036','oasis-036',119,218,130,69,'仙人掌'],
 ['038','oasis-038',219,149,148,85,'仙人掌'],
 ...waypoints,
 ['057','warehouse',96,108,72,82],['057','teleporter',88,112,159,101],
 ['057','guild',174,85,70,151],['017','tree',37,136,125,87],
 ['059','migrita-shop',73,229,212,101],['111','bumai-shop',128,110,175,120],
 ['111','friendship',137,113,154,106],['111','friendship',137,93,154,106],
 ['113','forest-guide',121,226,63,41],['014','wetland',151,221,133,198],
 ['003','017',24,183],['017','003',195,30],['017','059',37,136],['059','017',29,65],
 ['059','023',73,229],['023','059',162,39],['023','014',30,172],['014','023',133,198],
 ['017','eckert',33,135,202,164],['017','flying-pig',202,160,181,90],
 ['014','ling',151,221,37,61],['014','green-veg',38,65,173,122],['014','ling',173,122,37,61],
 ['014','025',151,221],['025','boxing-rabbit',162,225,78,208],
 // Static NPC rows 5378 (217) and 2818 (60). Map 002 spawn layer 3 is
 // the flying dragon area, independent of any current monster position.
 ['025','063',162,225],['025','063',78,208],['025','014',26,136],
 ['063','hells-shop',221,188,145,174],['063','hells-shop',44,191,145,174],
 ['063','025',44,191],['063','002',221,188],
 ['002','lovid',130,228,134,121],['002','lovid',230,94,134,121],
 ['002','flying-dragon',134,117,179,203],['002','lovid',179,203,134,121],
 ['002','063',130,228],['002','006',230,94],
 ['006','002',56,217],['006','003',47,35],
 ['025','014',78,208],['014','023',180,35],
 ['111','112',165,28],['112','111',27,178],['111','113',204,122],['113','111',221,63],
 ['113','114',121,226],['114','113',31,200],
 // Separate synthetic departures near the opposite arrival areas. A real
 // map change always requires another server position and collision snapshot.
 ['057','160',101,85],['160','161',32,83],['160','057',226,78],
 ['161','017',65,225],['161','160',160,35],['017','161',196,30],
 ['025','015',26,136],['063','015',44,191],['015','025',129,23],['015','063',165,206],
 ['015','021',45,180],['021','015',175,30],['021','033',84,219],['033','021',172,35],
 ['033','031',168,225],['031','067',32,93],['067','031',111,94],['031','033',220,146],
 ['033','131',231,134],['131','033',221,231],['033','035',168,225],['035','033',50,54],
 ['035','036',218,127],['036','035',34,118],['036','038',122,220],['038','036',63,220],
 ['038','060',222,152],['060','038',209,137],['002','052',130,228],['063','052',44,191],
 ['052','002',151,25],['052','063',151,230],['052','050',151,230],['050','052',215,30],
 ['050','066',81,231],['066','050',235,98],['066','060',41,212],['060','066',96,36],
 ['060','081',36,98],['081','060',143,128],['081','082',73,128],['082','081',191,200],
 ['082','083',191,128],['083','082',142,126],['083','084',135,178],['084','083',150,145],
 ['084','085',150,102],['085','084',148,236],['085','086',147,29],['086','085',205,176],
 ['086','087',167,61],['087','086',104,83],
 // Original s_npc.MYD offsets 10390, 7858, 9989, 2769, 2869, 4090, 4185.
 ['015','fragrant-tree',45,180,86,79],['084','ancient-stele',150,102,119,124],
 ['057','town-gear',92,117,97,95],
 ['057','glory',92,117,89,118],
 ['059','migrita-arms',74,229,211,49],
 ['059','migrita-armor',74,229,206,44],
 ['059','migrita-accessory',74,229,208,56],
 ['063','hells-arms',44,191,192,140],
 ['063','hells-armor',44,191,183,138],
 ['063','hells-accessory',44,191,183,130],
 ['057','debi-057',117,91,163,89],
 ['057','mix-guild',104,106,145,192],['057','demia',104,106,128,86],
 ['023','dracula',203,149,55,69],['015','mutant-mouth',45,180,123,39],
 ['161','pincer',65,225,112,84],['050','sphinx',81,231,119,66],
 ['052','eye-south',150,231,122,176],['052','eye-east',122,176,167,115],
 ['052','eye-center',165,117,123,117],['052','eye-north',123,117,111,76],
 ['052','eye-center',111,76,123,117],['052','eye-south',123,117,122,176],
 ['052','eye-north',151,229,111,76],['052','eye-center',151,229,123,117],
 ['052','eye-south',167,115,122,176],['052','eye-east',228,161,167,115],
 ['059','fruit-farm',74,229,91,112],['063','fruit-vendor',44,191,189,80],
 ['059','tite',74,229,173,192],['060','beheru-shop',36,98,100,87],
 ['067','rudis-shop',31,175,115,90],['060','beheru-warehouse',96,36,98,144],
 ['067','rudis-warehouse',31,175,214,134],
 ['060','beheru-helper',95,148,179,53],
 ['060','beheru-weapon',95,148,98,169],
 ['060','beheru-armor',95,148,100,171],
 ['060','beheru-jewel',95,148,98,161],
 ['067','rudis-helper',31,175,171,204],
 ['067','rudis-weapon',31,175,225,28],
 ['067','rudis-armor',31,175,222,23],
 ['067','rudis-jewel',31,175,234,33]
];
const localWalks=[];
for(const [map,destination,x,y,ax,ay,label] of walks){
 const f=frame(map,{x,y}),edge=D.edge(map,destination),owner=f.sim.player,m=f.live.motion.get(0);
 m.position_valid=true;
 if(ax)assert.deepEqual(edge.anchor,{x:ax,y:ay});
 if(label){
  assert(f.nav.walkable({x,y}));
  assert(new DataView(f.collision.metadata.buffer).getUint16(2*(x*256+y),true)<100);
 }
 if(edge.kind==='supply'){
  const occupied=[[ax,ay]];
  // Nearby configured NPCs 283, 323, 975 and 1128, close to the 057 rancher.
  if(destination==='barret-057')occupied.push([159,101],[162,105],[160,105],[159,99]);
  for(const [cx,cy] of occupied)for(let u=cx-1;u<=cx+1;u++)for(let v=cy-1;v<=cy+1;v++){
   f.nav.flags[u*256+v]=f.collision.flags[u*256+v]=7;
  }
 }
 for(let i=0;i<=64;i++){
  const from={...owner.cell},p=D.plan(f,edge);
  if(p.status!=='ok'){
   assert.equal(p.status,edge.kind==='supply'?'at-service':edge.kind==='practice'?'at-practice':'at-exit',
    `${map} to ${destination} after ${i} steps at ${from.x},${from.y}: ${p.reason}`);
   assert.equal(D.arrived(f,edge),!!edge.kind);
   if(edge.kind==='supply')assert(p.requiresFreshService);
   if(label){
    const distance=Math.max(Math.abs(from.x-ax),Math.abs(from.y-ay));
    assert(i>0&&distance>=2&&distance<=4&&f.nav.walkable(from));
    assert(D.withinNpcRange(m,from,f.nav,[ax,ay]));
    localWalks.push({map,destination,segments:i,end:[from.x,from.y]});
   }
   break;
  }
  assert(i<64);assert(p.remaining<p.previousRemaining-1e-6);
  const next=actual(f,p);assert(D.valid(f,p,next));
  if(label){
   const metadata=new DataView(f.collision.metadata.buffer);
   assert(next.path.every(q=>f.nav.walkable(q)&&metadata.getUint16(2*f.nav.id(q),true)<100));
  }
  f.sim.plan(owner,p.goal);
  for(let tick=0;tick<1000&&N.partyMoveProgress(next,[owner])==='moving';tick++)f.sim.move(owner);
  assert.equal(N.partyMoveProgress(next,[owner]),'reached');
  m.cell=[from.x,from.y];m.target=[p.goal.x,p.goal.y];owner.motionRevision=++m.motion_revision;
 }
}
const e=D.edge('023','057'),fresh=()=>frame('023',{x:40,y:173},{open:true,pet:true});
for(const [name,mutate] of [
 ['epoch',f=>f.live.epoch++],['generation',f=>f.live.generation++],['entry',f=>f.collision.projection.entry_generation++],
 ['revision',f=>f.collision.projection.revision++],['nav revision',f=>f.nav.collisionRevision++],
 ['map',f=>f.world.map='006'],['resource',f=>f.collision.projection.map_sha256='0'.repeat(64)],
 ['collision ref',f=>{f.collision={...f.collision};f.live.collision.current=f.collision}],
 ['in-place flags',f=>{f.nav.flags[0]=7;f.collision.flags[0]=7}],['in-place metadata',f=>f.collision.metadata[0]^=1],
 ['position',f=>f.sim.player.cell.x++],['motion',f=>f.live.motion.get(0).motion_revision++],
 ['motion cell',f=>f.live.motion.get(0).cell[0]++],['pet generation',f=>f.sim.pets[0].generation++],
 ['pet variant',f=>f.live.ownerPets['0:0'].variant=1],['owner revision',f=>f.live.ownerRevision++],
 ['pending',f=>f.live.pending.set('move',{})],['actor moving',f=>f.sim.player.route.push({x:39,y:173})],
 ['dead',f=>f.world.player.hp=0],['operation',f=>f.world.shop_operation={status:'unknown'}]
]){
 const f=fresh(),p=D.plan(f,e);assert.equal(p.status,'ok',name);const a=actual(f,p);mutate(f);assert.equal(D.valid(f,p,a),false,name);
}
{
 const f=fresh(),p=D.plan(f,e),a=actual(f,p);a.actors[0].target[0]++;assert.equal(D.valid(f,p,a),false,'changed command plan');
 assert.equal(D.valid(f,{...p,context:{}},actual(f,p)),false,'unbound check');
}
{
 const f=fresh(),dv=new DataView(f.collision.metadata.buffer);
 for(let y=0;y<256;y++)dv.setUint16(2*(35*256+y),101,true);
 assert.equal(D.plan(f,e).status,'no-route','wrong exit wall cannot be crossed');
}
{
 const f=fresh(),dv=new DataView(f.collision.metadata.buffer);
 for(let x=19;x<=26;x++)for(let y=170;y<=177;y++)dv.setUint16(2*(x*256+y),0,true);
 assert.equal(D.plan(f,e).status,'no-route','bbox alone is not a gate');
}
{
 const f=fresh();f.nav.findNative=()=>({status:'stalled',path:[],visited:0});
 assert.equal(D.plan(f,e).status,'no-route','A* cannot replace failed native path');
}
{
 const f=fresh();f.live.motion.get(1).cell=[220,220];assert.equal(D.plan(f,e).status,'no-route','reported pet cannot reach bounded segment');
 const at=frame('023',{x:22,y:173},{open:true});assert.equal(D.plan(at,e).status,'at-exit');
 const unknown=fresh();unknown.world.map='999';assert.equal(D.plan(unknown,e).status,'unavailable');
}
// Floor two: prefer the verified middle cell without turning an observed
// non-transition at the edge into another movement request.
{
 const gate=D.edge('082','ancient-stele');
 for(const petCount of [0,3])for(const y of [199,200,201]){
  const f=frame('082',{x:192,y},{petCount}),plan=D.plan(f,gate);
  assert.equal(plan.status,'ok');
  assert.deepEqual(plan.goal,{x:194,y:200});
  const original=actual(f,plan);
  assert(D.valid(f,plan,original));
  const at=frame('082',{x:194,y},{petCount});
  at.live.motion.get(0).position_valid=true;
  assert.equal(D.plan(at,gate).status,'at-exit');
  assert.equal(D.atExit(at,gate),true);
  f.nav.flags[194*256+200]=f.collision.flags[194*256+200]=7;
  assert(!D.valid(f,plan,original));
  assert.equal(D.plan(f,gate).status,'no-route');
 }
}
for(const [zone,x,y,to] of [['085',148,234,'084'],['086',205,174,'085']]){
 const f=frame(zone,{x,y}),edge=D.edge(zone,to),idx=x*256+y;
 const original=D.plan(f,edge),flags=f.nav.flags[idx];
 assert.equal(original.status,'ok');
 const move=actual(f,original);
 f.nav.flags[idx]=f.collision.flags[idx]=flags|1;
 const blocked=D.plan(f,edge);
 assert.equal(blocked.status,'no-route');assert.equal(blocked.reason,'blocked-origin');
 assert(!blocked.goal&&!D.valid(f,original,move));
 f.nav.flags[idx]=f.collision.flags[idx]=flags;
 assert.equal(D.plan(f,edge).status,'ok');
}
// A native-shortened A* candidate used to send 112,143 -> 114,139 (cost grew
// 140.355339 -> 142.355339), then cycle 114,139 <-> 114,141. Both directions
// require the actual target's fresh masked cost, not the requested A* prefix.
for(const [start,reported,forbidden] of [
 [{x:112,y:143},[104,143],{x:114,y:139}],
 [{x:114,y:141},[114,139],{x:114,y:139}]
]){
 const f=frame('003',start);f.live.motion.get(0).cell=reported;
 const p=D.plan(f,D.edge('003','023'));
 assert(['ok','no-route'].includes(p.status));
 if(p.status==='ok'){
  assert.notDeepEqual(p.goal,forbidden,'reject cost-increasing native shortening');
  assert(p.remaining<p.previousRemaining-1e-6);assert(D.valid(f,p,actual(f,p)));
 }
 assert.deepEqual(f.live.motion.get(0).cell,reported,'reported C must never be rewritten as local T');
}
for(const x of [111,112]){
 const f=frame('003',{x:116,y:142});f.live.motion.get(0).cell=[x,143];
 const p=D.plan(f,D.edge('003','023'));
 assert.equal(p.status,'no-route');assert.equal(p.reason,'native-segment-unavailable');
 assert.deepEqual(f.live.motion.get(0).cell,[x,143],'no synthetic C=T bridge at the corner');
}
// Reproduce the T1798 north bridge approach with a fresh synthetic motion
// after each local animation. The previous start stays in C, even at turns.
{
 const f=frame('003',{x:24,y:183}),edge=D.edge('003','practice'),owner=f.sim.player,m=f.live.motion.get(0);
 const stops=[],seen=new Set();
 for(let i=0;i<=64;i++){
  const from={...owner.cell},raw=JSON.stringify(m),p=D.plan(f,edge);
  assert.equal(JSON.stringify(m),raw,'planner cannot advance the reported position');
  if(p.status==='at-exit'){
   assert.equal(new DataView(f.collision.metadata.buffer).getUint16(2*f.nav.id(from),true),edge.attr);
   break;
  }
  assert(i<64,'must reach the 006 exit within the daily walk budget');
  assert.equal(p.status,'ok',`bridge approach at ${from.x},${from.y}: ${p.reason}`);
  assert(p.remaining<p.previousRemaining-1e-6);
  const next=actual(f,p);
  assert(D.valid(f,p,next));
  const key=f.nav.id(p.goal);assert(!seen.has(key),'no cycle before the exit');seen.add(key);
  if(from.x===116&&from.y===142){
   assert.deepEqual(m.cell,[116,143],'the turn needs a fresh report from the bridge mouth');
   m.cell=[112,143];assert(!D.valid(f,p,next),'stale bridge reports must invalidate the step');
   m.cell=[116,143];
  }
  stops.push(p.goal);
  f.sim.plan(owner,p.goal);
  for(let tick=0;tick<1000&&N.partyMoveProgress(next,[owner])==='moving';tick++)f.sim.move(owner);
  assert.equal(N.partyMoveProgress(next,[owner]),'reached');
  m.cell=[from.x,from.y];m.target=[p.goal.x,p.goal.y];owner.motionRevision=++m.motion_revision;
 }
 const turn=stops.findIndex(p=>p.x===116&&p.y===143);
 assert(turn>=0,'stop before turning into the bridge');
 assert.deepEqual(stops.slice(turn+1,turn+3),[{x:116,y:142},{x:116,y:134}]);
}
const entrySeed=()=>{
 const f=frame('023',{x:40,y:173},{open:true});
 const m=f.live.motion.get(0);delete m.motion_revision;m.slot=0;m.position_valid=true;
 f.sim.player.motionRevision=0;
 f.world.owner_motion_eligibility={epoch:f.live.epoch,entry_generation:f.collision.projection.entry_generation,
  generation:1,kind:'entry',confirmed:false,target:null,motion_revision:null};
 return f;
};
{
 const f=entrySeed(),raw=JSON.stringify(f.live.motion.get(0)),p=D.plan(f,e);
 assert.equal(p.status,'ok','owner entry missing revision is a comparison baseline of zero');
 assert(D.valid(f,p,actual(f,p)));assert.equal(JSON.stringify(f.live.motion.get(0)),raw,'entry raw motion must remain unchanged');
 f.live.motion.get(0).motion_revision=0;assert.equal(D.valid(f,p,actual(f,p)),false,'raw missing-to-zero drift still invalidates');
}
for(const [name,mutate] of [
 ['null',f=>f.live.motion.get(0).motion_revision=null],['negative',f=>f.live.motion.get(0).motion_revision=-1],
 ['string',f=>f.live.motion.get(0).motion_revision='0'],['NaN',f=>f.live.motion.get(0).motion_revision=NaN],
 ['ordinary move',f=>f.world.owner_motion_eligibility.kind='move'],['confirmed',f=>f.world.owner_motion_eligibility.confirmed=true],
 ['proof target',f=>f.world.owner_motion_eligibility.target=[40,173]],['proof revision',f=>f.world.owner_motion_eligibility.motion_revision=0],
 ['invalid position',f=>f.live.motion.get(0).position_valid=false],['needs resync',f=>f.live.motion.get(0).position_requires_resync=true],
 ['C differs T',f=>f.live.motion.get(0).target=[41,173]],['owner generation',f=>{f.sim.player.generation=1;f.live.motion.get(0).generation=1}],
 ['entry mismatch',f=>f.world.owner_motion_eligibility.entry_generation++],['epoch mismatch',f=>f.world.owner_motion_eligibility.epoch++]
]){const f=entrySeed();mutate(f);assert.equal(D.plan(f,e).status,'unavailable','entry exception rejects '+name)}
{
 const f=frame('023',{x:40,y:173},{open:true,pet:true});delete f.live.motion.get(1).motion_revision;
 assert.equal(D.plan(f,e).status,'unavailable','pet missing revision never uses owner entry exception');
}
let frozenEntry=null;
if(process.env.DAILY_ROUTE_ENTRY_FIXTURE){
 // Explicit offline fixture input. This reads a frozen file, never a service.
 const raw=fs.readFileSync(process.env.DAILY_ROUTE_ENTRY_FIXTURE),state=JSON.parse(raw),data=dataFor(state.map);
 assert.equal(state.latest.length,1);assert.equal(state.latest[0].slot,0);
 const collision=C.decode(state.world.map_collision,data,state.epoch),nav=new N.Navigation(256,256,collision.flags);nav.replaceCollision(collision.flags);
 const u=structuredClone(state.latest[0]),start={x:u.cell[0],y:u.cell[1]},sim=new N.Simulation(nav,start,start,{petCount:0});
 Object.assign(sim.player,{serverSlot:u.slot,generation:u.generation,motionRevision:u.motion_revision??0,budget:u.budget,storedBudget:u.budget,deadline:u.deadline});
 sim.plan(sim.player,{x:u.target[0],y:u.target[1]});
 const f={data,nav,sim,collision,world:structuredClone(state.world),live:{ready:state.ready,epoch:state.epoch,generation:2,
  collision:{status:'active',current:collision},pending:new Set(),movingPost:false,slots:[0],motion:new Map([[0,u]]),
  ownerPets:structuredClone(state.world.pets),ownerRevision:state.world.pet_roster_revision}};
 const before=JSON.stringify(u),began=performance.now(),p=D.plan(f,D.edge(state.map,'057'));
 assert.equal(p.status,'ok','frozen actual entry hydrates into a usable next-segment plan');assert(D.valid(f,p,actual(f,p)));
 assert.equal(JSON.stringify(u),before);assert.equal(Object.hasOwn(u,'motion_revision'),false);
 frozenEntry={sha256:require('node:crypto').createHash('sha256').update(raw).digest('hex'),epoch:state.epoch,
  status:p.status,goal:p.goal,plan_ms:Number((performance.now()-began).toFixed(3)),raw_revision_unchanged:true};
}
const supply=D.edge('057','supply'),serviceFrame=(start={x:110,y:104})=>{
 const f=frame('057',start,{open:true});f.live.motion.get(0).position_valid=true;return f;
};
{
 const mix=D.edge('057','synthesis'),f=serviceFrame({x:104,y:106}),plan=D.plan(f,mix);
 assert.equal(D.edge('003','synthesis'),null);
 assert.deepEqual(mix.anchor,{x:119,y:108});assert.equal(plan.status,'ok');
 assert(D.valid(f,plan,actual(f,plan)));assert(!D.arrived(f,mix));
 const near=serviceFrame({x:116,y:106});
 assert(D.arrived(near,mix));assert(!D.arrived(near,supply));
 assert.equal(D.plan(near,mix).requiresFreshService,true);
 near.live.motion.get(0).position_valid=false;assert(!D.arrived(near,mix));
}
assert.equal(supply.kind,'supply');assert.deepEqual(supply.anchor,{x:100,y:104});assert.equal(supply.radius,4);
assert.equal(D.edge('003','supply'),null);assert.equal(D.edge('057','unknown-service'),null);
{
 const f=serviceFrame();f.live.motion.get(0).cell=[118,104];
 // Synthetic currently occupied NPC footprint. Planning uses current flags,
 // not the historical entity identity, and must stop outside this footprint.
 for(let x=99;x<=101;x++)for(let y=103;y<=105;y++){f.nav.flags[x*256+y]=7;f.collision.flags[x*256+y]=7}
 const before=JSON.stringify(f.live.motion.get(0)),p=D.plan(f,supply);
 assert.equal(p.status,'ok');assert(D.valid(f,p,actual(f,p)));assert(p.remaining<p.previousRemaining);
 assert.equal(JSON.stringify(f.live.motion.get(0)),before);assert.equal(D.arrived(f,supply),false);
 const dv=new DataView(f.collision.metadata.buffer);assert(actual(f,p).path.every(p=>dv.getUint16(2*(p.x*256+p.y),true)<100),'supply masks ALL exits');
 f.collision.projection.revision++;assert.equal(D.valid(f,p,actual(f,p)),false,'fresh service collision drift');
}
{
 const f=serviceFrame({x:104,y:104});f.live.motion.get(0).cell=[107,104];
 const p=D.plan(f,supply);assert.equal(p.status,'at-service');assert.equal(p.requiresFreshService,true);
 f.nav.find=()=>{throw Error('arrived must not run A*')};f.nav.findNative=()=>{throw Error('arrived must not plan movement')};
 assert(D.arrived(f,supply));assert.equal(D.valid(f,p,{}),false,'arrival is not a movement plan or service permission');
 assert.equal(D.arrived(f,D.edge('057','023')),false,'only supply has cheap arrival');
 f.live.motion.get(0).cell=[140,104];assert.equal(D.arrived(f,supply),false,'reported envelope remains required');
 assert.equal(D.plan(f,supply).reason,'service-motion-unconfirmed');
 f.live.motion.get(0).cell=[107,104];f.live.motion.get(0).position_valid=false;
 assert.equal(D.arrived(f,supply),false);assert.equal(D.plan(f,supply).status,'unavailable');
}
{
 const f=serviceFrame();f.nav.flags.fill(7);f.collision.flags.fill(7);
 for(let x=94;x<=114;x++)for(let y=96;y<=112;y++){f.nav.flags[x*256+y]=0;f.collision.flags[x*256+y]=0}
 const dv=new DataView(f.collision.metadata.buffer);for(let y=96;y<=112;y++)dv.setUint16(2*(108*256+y),101,true);
 assert.equal(D.plan(f,supply).status,'no-route','town service must never cross an exit to reach the landmark');
}
{
 const f=serviceFrame();
 for(let x=96;x<=104;x++)for(let y=100;y<=108;y++){f.nav.flags[x*256+y]=7;f.collision.flags[x*256+y]=7}
 assert.equal(D.plan(f,supply).status,'no-route','occupied service area cannot be treated as arrived');
 assert.equal(D.plan(serviceFrame(),{...supply,radius:16}).status,'unavailable','caller cannot widen the service area');
}
console.log(JSON.stringify({suite:'daily-route',scope:'offline synthetic actors over actual generated map resources',sixEdges:measured,gates:gates.length*2,additionalWalks:walks.length,localWalks,driftCases:20,entryRejectCases:15,frozenEntry,supply:'planning/arrival/envelope/obstacle/exit-mask/fresh-guard passed',result:'passed'},null,2));
