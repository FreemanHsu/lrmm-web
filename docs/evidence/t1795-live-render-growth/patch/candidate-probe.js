/* One synthetic source-level probe. No browser, network, timers or game writes.
 * Paint bodies are counters except actual EquipmentUI.paint on a tiny fake DOM.
 * Only GameplayUI/NpcUI/EquipmentUI event handlers are real: lower bound only. */
'use strict';
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert'),crypto=require('crypto');
const root=path.resolve(__dirname,'../../../..'),read=p=>fs.readFileSync(path.join(root,p),'utf8');
const candidate=process.argv[2]==='candidate';
const wp=read(candidate?'var/daily-loop/paint-candidate/web/world-player.js':'docs/evidence/t1795-live-render-growth/patch/world-player-base.js'),snap=JSON.parse(read('var/daily-loop/postcombat06b/state.json'));
const actionText=wp.slice(wp.indexOf('const actionUIs='),wp.indexOf('window.quickbarIntegration?.paint();window.inventoryDragUI?.paint();paintPetStatSource();paintDyeSource();paintReturnScrollSource();paintTargetSkillTitles();\nfunction loop'));
const eventText=wp.slice(wp.indexOf('function liveEvent(e){'),wp.indexOf('live=new window.LiveConnection('));
assert(actionText.includes('let actionPainting=false;')&&eventText.endsWith('}\n'));
const counters={paints:{},createdOptions:0,replaceChildren:0,quickbar:0};
const nodes=new Map(),node=key=>{if(!nodes.has(key))nodes.set(key,{replaceChildren(...xs){this.children=xs;counters.replaceChildren++}});return nodes.get(key)};
const doc={createElement(tag){assert.equal(tag,'option');counters.createdOptions++;return {}},getElementById:node};
const w={},live={epoch:snap.epoch,generation:1,ready:true},world=structuredClone(snap.world);
const context={window:w,document:doc,structuredClone,performance:{now:()=>0},live,liveWorld:world,
  fireballTarget:null,petHealTarget:null,el:node,upsertRemote:e=>{world.entities[e.key]=e},
  paintPetStatSource(){},paintDyeSource(){},paintReturnScrollSource(){}};
vm.createContext(context);
for(const p of ['web/gameplay-ui.js','web/npc-ui.js','web/equipment-ui.js'])vm.runInContext(read(p),context,{filename:p});
const names=[...new Set([...actionText.matchAll(/window\.([A-Za-z]+UI|gameplay)/g)].map(m=>m[1]))];
for(const name of names)w[name]={paint(){counters.paints[name]=(counters.paints[name]||0)+1},event(){}};
for(const name of ['chatUI','npc300GuidanceUI','inventoryDragUI'])w[name]={event(){},paint(){}};
w.quickbarIntegration={paint(){counters.quickbar++}};
const view={live};
Object.assign(w.gameplay,{v:view,world,hits:[],attacks:new Map(),log:[],fighting:new Set(),event:w.GameplayUI.prototype.event});
Object.assign(w.npcUI,{event:w.NpcUI.prototype.event});
Object.assign(w.equipmentUI,{event:w.EquipmentUI.prototype.event,v:view,world,boundStream:1,choice:null,
  $:key=>node('equipment-'+key),inspect:()=>({reason:''}),gate:()=>'',name:id=>'item'+id,operationText:()=>'',note:''});
w.equipmentUI.paint=function(){counters.paints.equipmentUI=(counters.paints.equipmentUI||0)+1;w.EquipmentUI.prototype.paint.call(this)};
vm.runInContext(actionText,context,{filename:'extracted-action-paint-wrapper'});
vm.runInContext(eventText,context,{filename:'extracted-liveEvent'});
const total=()=>Object.values(counters.paints).reduce((a,b)=>a+b,0);
const entity=structuredClone(Object.values(world.entities).find(e=>e.kind===4));assert(entity);
function run(n){
 const before={paints:total(),options:counters.createdOptions,replacements:counters.replaceChildren,quickbar:counters.quickbar};
 for(let i=0;i<n;i++)context.liveEvent({type:'entity',epoch:live.epoch,id:i+1,entity});
 return {events:n,original_panel_paint_calls:total()-before.paints,equipment_option_allocations:counters.createdOptions-before.options,
  equipment_replaceChildren_calls:counters.replaceChildren-before.replacements,complete_action_sweeps:counters.quickbar-before.quickbar};
}
const single=run(1),batch=run(100);const count=vm.runInContext('actionUIs.length',context);
assert.equal(single.complete_action_sweeps,candidate?1:4);assert.equal(single.original_panel_paint_calls,candidate?count+4:4*count);
assert.equal(single.equipment_replaceChildren_calls,candidate?4:8);assert.equal(batch.original_panel_paint_calls,100*single.original_panel_paint_calls);
const paths=[candidate?'var/daily-loop/paint-candidate/web/world-player.js':'docs/evidence/t1795-live-render-growth/patch/world-player-base.js','web/gameplay-ui.js','web/npc-ui.js','web/equipment-ui.js','var/daily-loop/postcombat06b/state.json'];
console.log(JSON.stringify({status:'candidate_or_baseline_fanout_verified',candidate,action_panels:count,single,batch,
  per_panel_paint_calls:counters.paints,input_sha256:Object.fromEntries(paths.map(p=>[p,crypto.createHash('sha256').update(read(p)).digest('hex')])),
  bounds:['Only3 real event handlers plus final gameplay.paint; all other handlers no-op, so real production fanout can exceed this count.',
    'All paint bodies except EquipmentUI replaced with counters. Equipment inspect/gate are inert and DOM is plain objects.',
    'Proves repeated calls and option allocation, not browser DOM/layout/GPU/GC cost or seconds of delay.',
    'No subscriptions constructed, no SSE stream or requests, no real game operation, no browser.']},null,2));
