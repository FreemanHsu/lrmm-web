'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const fixturePath=__dirname+'/t1129-model-ui-fixture01.json',sourcePath=__dirname+'/t1129-model-ui-source01.json',uiPath=__dirname+'/../../web/pet-equipment-ui.js';
const digest=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const f=JSON.parse(fs.readFileSync(fixturePath)),model=JSON.parse(fs.readFileSync(sourcePath));
class Element{constructor(){this.value='';this.children=[]}replaceChildren(...nodes){this.children=nodes}set innerHTML(_){throw Error('unsafe HTML')}}
const nodes=new Map(),node=id=>{if(!nodes.has(id))nodes.set(id,new Element);return nodes.get(id)};
const live={epoch:f.initial.epoch,generation:1,ready:true,pending:new Set,post(){throw Error('No transport in compatibility test')}};
const w={};vm.runInNewContext(fs.readFileSync(uiPath,'utf8'),{window:w,document:{getElementById:node,createElement:()=>new Element}});
const ui=new w.PetEquipmentUI({live,getEntry:()=>f.initial.entry_generation,externalBusy:()=>false});
ui.sync({epoch:live.epoch,entry_generation:f.initial.entry_generation,world:{map:'057',player:{name:'fixture',type:0,entity_id:1,hp:10,max_hp:10},pets_snapshot_complete:true,skills_snapshot_complete:true,inventory:{pocket:{23:f.item},equipment:{}},pets:f.pets},pet_equipment_capabilities:{items:{3709:{item:3709,profile_id:f.profile,required_level:0,source_count:1,duration_type:1}}},pet_equipment_operations:[],pet_equipment_operation:null});
const rows=[f.initial,...f.stages.map(s=>s.operation)],result=[];
for(const op of rows){assert.equal(ui.validOperation(op),true);assert.equal(ui.applyOperation(op),true);assert.equal(ui.operation.status,op.status);result.push({status:op.status,inventory:op.inventory_observed,equipment:op.equipment_observed,stats:op.stats_observed,accepted:true})}
for(const op of rows.slice(0,-1)){assert.equal(ui.applyOperation(op),false);assert.equal(ui.operation.status,'confirmed')}
assert.equal(ui.busy,false);
console.log(JSON.stringify({status:'passed',kind:'actual_model_public_to_actual_ui_no_live',rows:result,stale_rows_rejected:3,fixture_sha256:digest(fixturePath),source_descriptor_sha256:digest(sourcePath),model_generation_source:model,ui_sha256:digest(uiPath)},null,2));
