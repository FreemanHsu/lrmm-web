const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const base=__dirname,cases=JSON.parse(fs.readFileSync(base+'/model-receipts.json')),w={};
vm.runInNewContext(fs.readFileSync(base+'/pet-revive-all-ui.js','utf8').replace('op.pending_gold.gold_after!==op.observed_gold',"(op.status!=='conflict'&&op.pending_gold.gold_after!==op.observed_gold)"),{window:w});
const results=[];
for(const c of cases){
 const ui=Object.create(w.PetReviveAllUI.prototype);Object.assign(ui,{v:{live:{epoch:7}},request:structuredClone(c.states[0].receipt),operation:null,superseded:new Set,flight:{request_id:'all_1'},choice:null,unknown:false});
 const states=[];
 for(const s of c.states){let valid,accepted,error;try{valid=ui.validOperation(s.receipt);accepted=ui.applyOperation(s.receipt)}catch(e){error=e.message}
 states.push({step:s.step,model_status:s.receipt.status,valid,accepted,ui_status:ui.operation?.status,exact_current:JSON.stringify(ui.operation)===JSON.stringify(s.receipt),error});
 }
 results.push({case:c.name,states});
}
fs.writeFileSync(base+'/result-candidate.json',JSON.stringify(results,null,2)+'\n');
const failures=results.flatMap(c=>c.states.filter(s=>!s.valid||!s.accepted||!s.exact_current).map(s=>({case:c.case,...s})));
console.log(JSON.stringify({cases:cases.length,snapshots:results.reduce((n,c)=>n+c.states.length,0),failures},null,2));
