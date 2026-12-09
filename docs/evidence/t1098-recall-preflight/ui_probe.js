'use strict';
// Offline original PetUI with actual frozen rows, synthetic event delivery only.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const ROOT='/Users/jun/Repos/lrmm-web';
const report=JSON.parse(fs.readFileSync(ROOT+'/var/t1090-pet18-other-actual01/report.json'));
const snap=n=>structuredClone(report.steps.find(x=>x.step===n).state);
class Node{constructor(){this.children=[];this.value='';this.disabled=false;this.textContent=''}append(n){this.children.push(n)}replaceChildren(...n){this.children=n}}
function setup(){const nodes=new Map(),$=id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)};
 const ctx={window:{},document:{getElementById:$,createElement:()=>new Node()},crypto:{randomUUID:()=>{throw Error('No submit allowed')}}};
 vm.createContext(ctx);vm.runInContext(fs.readFileSync(ROOT+'/web/pet-ui.js','utf8'),ctx);
 const s=snap('before_recall');const live={ready:true,epoch:s.epoch,generation:1,pending:new Set(),post:()=>{throw Error('No POST allowed')}};
 const ui=new ctx.window.PetUI({live});ctx.window.petUI=ui;ui.sync({world:s.world});
 const select=()=>{$('pet-recall-source').value='0';$('pet-recall-source').onchange()};
 const observe=()=>({gate:ui.gate(),sending:ui.sending,flight:!!ui.flight,validSelection:ui.validSelection(),disabled:$('pet-recall-confirm').disabled,selection:ui.selection?.kind??null,mp:ui.world.pets['0:0'].stats[11],revision:ui.world.pets['0:0'].projection_revision});
 return {ui,live,select,observe};}
const out={evidence_type:'synthetic browser event timing; actual frozen report rows; not actual DOM diagnosis',cases:[]};
let x=setup();x.select();assert.equal(x.observe().disabled,false);out.cases.push({case:'settled actual before_recall projection',state:x.observe()});
x.ui.world.pets['0:0']=snap('failed_current').world.pets['0:0'];x.ui.event({type:'owner_pets',epoch:769});
assert.equal(x.observe().disabled,true);assert.equal(x.ui.selection,null);out.cases.push({case:'later actual MP51 row delivered after choice',state:x.observe()});
x.select();assert.equal(x.observe().disabled,false);out.cases.push({case:'normal change selection after late row',state:x.observe()});
x=setup();x.ui.sending=true;x.ui.flight={request_id:x.ui.world.pet_operation.request_id};x.select();assert.equal(x.ui.selection,null);
out.cases.push({case:'synthetic prior flight blocks selection',state:x.observe()});
x.ui.finishFlight(x.ui.world.pet_operation);x.ui.paint();assert.equal(x.observe().disabled,true);out.cases.push({case:'terminal settles without automatically selecting',state:x.observe()});
x.select();assert.equal(x.observe().disabled,false);out.cases.push({case:'normal selection after settle',state:x.observe()});
x=setup();x.select();x.ui.sync({world:structuredClone(x.ui.world)});assert.equal(x.observe().disabled,true);out.cases.push({case:'synthetic same-entry sync clears selection',state:x.observe()});
out.post_count=0;console.log(JSON.stringify(out,null,2));
