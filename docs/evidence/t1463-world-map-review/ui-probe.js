'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('web/world-map-ui.js','utf8');const pack=require('../../web/world-map/world-map-assets.js');
const report=JSON.parse(fs.readFileSync('var/t1444-completed01/report.json','utf8'));const original=report.steps.find(x=>x.step==='recovered').state;
const nodes=new Map();const node=id=>{if(!nodes.has(id))nodes.set(id,{hidden:true,style:{},attrs:{},events:{},src:'',naturalWidth:0,naturalHeight:0,addEventListener(k,f){this.events[k]=f},removeEventListener(k){delete this.events[k]},setAttribute(k,v){this.attrs[k]=v},removeAttribute(k){delete this.attrs[k];if(k==='src')this.src=''}});return nodes.get(id)};
const forbidden=()=>{throw Error('network/game forbidden')};const window={document:{getElementById:node},fetch:forbidden,worldPreview:{live:{post:forbidden}}};vm.runInNewContext(source,{window,fetch:forbidden,XMLHttpRequest:forbidden,WebSocket:forbidden,EventSource:forbidden});
const ui=new window.WorldMapUI({document:window.document,assets:pack}),image=node('world-map-image'),marker=node('world-map-marker');
const snapshotBefore=JSON.stringify(original);ui.sync(original,20);assert(marker.hidden);image.naturalWidth=800;image.naturalHeight=600;image.events.load();assert.equal(marker.hidden,false);assert(Math.abs(parseFloat(marker.style.left)-57.625)<1e-12);assert.equal(marker.style.top,`${565/600*100}%`);assert.equal(JSON.stringify(original),snapshotBefore);
// New identities/maps below are explicit synthetic mutations, not new actuals.
const newer=JSON.parse(snapshotBefore);newer.epoch++;newer.entry_generation=1;newer.map=newer.world.map='111';newer.world.owner_motion_eligibility.epoch=newer.epoch;newer.world.owner_motion_eligibility.entry_generation=1;delete newer.world.entry_generation;
ui.sync(newer,21);assert.equal(marker.style.left,'11.25%');ui.sync(original,20);assert.equal(marker.style.left,'11.25%');
image.events.error();assert(marker.hidden);assert(image.hidden);image.events.load();assert(!marker.hidden);
ui.clear();image.events.load();assert(marker.hidden);assert.equal(marker.style.left,'');ui.sync(original,20);assert(marker.hidden);
ui.sync(newer,21);assert(!marker.hidden);newer.world.player={...newer.world.player};image.events.load();assert(marker.hidden);
for(const map of ['130','999']){const s=JSON.parse(snapshotBefore);s.epoch+=3;s.entry_generation=1;s.map=s.world.map=map;s.world.owner_motion_eligibility.epoch=s.epoch;s.world.owner_motion_eligibility.entry_generation=1;delete s.world.entry_generation;ui.sync(s,22);assert(marker.hidden);assert.equal(marker.style.left,'')}
ui.destroy();image.events.load?.();assert(marker.hidden);assert.equal(Object.keys(image.events).length,0);
console.log('PASS actual877 structure+real212 pack; synthetic newer/stale/error/clear/identity/x0/unknown checks, no browser or requests');
