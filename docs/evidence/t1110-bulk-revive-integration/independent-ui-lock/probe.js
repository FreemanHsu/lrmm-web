'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const ROOT='/Users/jun/Repos/lrmm-web',OUT=__dirname;
const files=['web/pet-revive-all-ui.js','web/pet-revive-ui.js','web/inventory-transfer-ui.js'];
const source=Object.fromEntries(files.map(p=>[p,fs.readFileSync(ROOT+'/'+p,'utf8')]));
for(const [p,s] of Object.entries(source))fs.writeFileSync(OUT+'/'+p.split('/').pop()+'.original',s);
const fixtureCode=fs.readFileSync(ROOT+'/tests/js/test_pet_revive_all_ui.js','utf8');
const stateCode=fixtureCode.slice(fixtureCode.indexOf('function pet('),fixtureCode.indexOf('function setup('));
class Element{constructor(){this.children=[];this.textContent='';this.disabled=false;this.hidden=false;this.value=''}replaceChildren(...x){this.children=x}}
function setup(patched,block){
 const nodes=new Map(),$=id=>{if(!nodes.has(id))nodes.set(id,new Element);return nodes.get(id)},w={},calls=[],trace=[];
 const live={epoch:7,generation:1,ready:true,pending:new Set,post(path,body){calls.push({path,body});return Promise.resolve({})}};
 const context=vm.createContext({window:w,document:{getElementById:$,createElement:()=>new Element},crypto:{randomUUID:()=> 'probe-id'},console});
 vm.runInContext(stateCode+'\nthis.fixture=state();',context);const s=context.fixture;s.world.inventory={pocket:{},equipment:{}};s.world.pickup_pending={};s.world.combat={target:null};
 for(const path of files){let code=source[path];if(path==='web/pet-revive-ui.js'){if(!patched)code=code.replace('root.inventoryTransferUI?.localBusy?.()||root.petStatItemUI?.busy','root.inventoryTransferUI?.locked?.()');else code=code.replace('root.inventoryTransferUI?.locked?.()','root.inventoryTransferUI?.localBusy?.()||root.petStatItemUI?.busy');}vm.runInContext(code,context)}
 const view={live,$};w.petReviveUI=new w.PetReviveUI(view);w.petReviveAllUI=new w.PetReviveAllUI(view);w.inventoryTransferUI=new w.InventoryTransferUI(view);
 // Same root synchronization order; final paint after all owners have fresh state.
 w.petReviveAllUI.sync(s);w.petReviveUI.sync(s);w.inventoryTransferUI.sync(s);w.petReviveAllUI.paint();
 const oldExt=w.petReviveUI.externalBusy.bind(w.petReviveUI),local=w.inventoryTransferUI.localBusy.bind(w.inventoryTransferUI);
 w.petReviveUI.externalBusy=function(){const result=oldExt();trace.push({allBusy:w.petReviveAllUI.busy,oldBusy:w.petReviveUI.busy,transferLocal:local(),transferLocked:w.inventoryTransferUI.locked(),external:result});return result};
 if(block==='petStat')w.petStatItemUI={busy:true};
 if(block==='transferFlight')w.inventoryTransferUI.flight={request_id:'other'};
 if(block==='transferUnknown')w.inventoryTransferUI.uncertain=true;
 if(block==='onePayment')w.petReviveUI.paymentFlight={request_id:'one'};
 return {w,calls,trace,$};
}
(async()=>{
 const results=[];
 for(const [patched,block] of [[false,null],[true,null],[true,'petStat'],[true,'transferFlight'],[true,'transferUnknown'],[true,'onePayment']]){
  const x=setup(patched,block);x.w.petReviveAllUI.preview();await x.w.petReviveAllUI.confirm();
  const result={patched,block,posts:x.calls.length,note:x.w.petReviveAllUI.note,trace:x.trace};
  assert.equal(result.posts,patched&&!block?1:0);if(patched&&!block){assert.equal(x.w.petReviveAllUI.busy,true);assert.equal(x.calls[0].path,'/api/pets/revive/all')}
  results.push(result);
 }
 fs.writeFileSync(OUT+'/probe-02.json',JSON.stringify({results,source_sha256:Object.fromEntries(Object.entries(source).map(([p,s])=>[p,crypto.createHash('sha256').update(s).digest('hex')]))},null,2)+'\n');
 console.log(JSON.stringify(results.map(({trace,...r})=>({...r,trace_self_feedback:trace.filter(t=>t.allBusy)})),null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
