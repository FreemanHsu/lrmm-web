'use strict';
// Actual component, synthetic DOM/transport only; no HTTP or browser.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.children=[];this.textContent='';this.disabled=false}replaceChildren(...x){this.children=x}set innerHTML(_){throw Error('unsafe HTML')}}
function pet(slot,variant=1){const raw='00'.repeat(120),hash='a'.repeat(64);return {storage:1,slot,variant,generation:slot+1,stats_current:true,level:38,equipment_slots:0,stats:[0,1,2,3,4,5,6,7,8,9,4,3,10,10],hp:4,max_hp:10,name:'<img onerror=bad>',resource:327,record_hex:raw,raw_hash:hash,origin:{record_hex:raw,raw_hash:hash,storage:1,slot},custom_source_field:{keep:true}}}
function state(){const targets=[1,4].map(slot=>({pocket_slot:slot,source_generation:slot+1,level:38,fee:8901,maximum_fee:22698,price_profile:'verified-test'}));return {epoch:7,entry_generation:8,world:{map:'057',pets_snapshot_complete:true,skills_snapshot_complete:true,player:{gold:100000,hp:10,max_hp:10},entities:{'5:3':{key:'5:3',id:3,kind:5,resource:28}},pets:{'1:1':pet(1),'1:4':pet(4),'1:7':pet(7,0)}},pet_revive_capabilities:{28:{all_revive:true,open:true,map:'057'}},pet_revive_service:{pending:null,uncertain:false,service:{service:'pet_revive',npc:3,mode:0,tax_ratio_raw:100,resource:28,request_id:'service',revision:3},bulk_quote:{profile_id:'pet-revive-all-verified-v1',targets,quoted_total:17802,maximum_total_fee:45396,gold_before:100000,affordable:true}},pet_revive_all_operation:null,pet_revive_all_operations:[]}}
function setup(s=state()){
 const nodes=new Map(),calls=[];let uuid=0,hook=null;
 const node=k=>{const full='pet-revive-all-'+k;if(!nodes.has(full))nodes.set(full,new Element);return nodes.get(full)};
 const w={petReviveUI:{hidden:new Set,paymentBusy:()=>false,externalBusy:()=>false,flow:{pending:null,uncertain:false}}};
 const live={epoch:s.epoch,generation:1,ready:true,pending:new Set,post(path,body){return new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}))}};
 const context=vm.createContext({window:w,document:{getElementById:k=>node(k.replace('pet-revive-all-','')),createElement:()=>new Element},crypto:{randomUUID(){if(hook)hook();return 'request-'+(++uuid)}}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-revive-all-ui.js','utf8'),context);
 const ui=w.petReviveAllUI=new w.PetReviveAllUI({live});Object.defineProperty(w.petReviveUI,'busy',{get(){throw Error('recursive busy read')}});ui.sync(s);
 return {ui,w,live,calls,node,s,set uuidHook(fn){hook=fn},event:op=>ui.event({epoch:live.epoch,type:'pet_revive_all_operation',operation:op}),start(){node('preview').onclick();return node('confirm').onclick()}};
}
function receipt(body,status='pending'){
 const s=body.expected_service;return {kind:'pet_revive_all',request_id:body.request_id,epoch:body.epoch,npc:s.npc,resource:s.resource,tax_ratio_raw:s.tax_ratio_raw,service_request_id:s.request_id,service_revision:s.revision,quoted_total:body.expected_quotes.reduce((n,r)=>n+r.fee,0),maximum_total_fee:body.maximum_total_fee,gold_before:body.expected_gold,status,targets:body.expected_quotes.map(r=>({...copy(r),status:'not_observed',be_sequence:null,a4_sequence:null,gold_before:null,gold_after:null,observed_debit:null})),observed_gold:body.expected_gold,confirmed_total_fee:0,pending_gold:null,partial_observed:false};
}
function progress(op,indices,status='pending',debit){op=copy(op);let gold=op.gold_before,seq=10;for(const i of indices){const row=op.targets[i],cost=debit??row.fee;Object.assign(row,{status:cost===row.fee?'confirmed':'conflict',be_sequence:seq++,a4_sequence:seq++,gold_before:gold,gold_after:gold-cost,observed_debit:cost});gold-=cost}op.observed_gold=gold;op.confirmed_total_fee=op.targets.filter(t=>t.status==='confirmed').reduce((n,t)=>n+t.fee,0);op.partial_observed=indices.length>0&&op.targets.some(t=>t.status!=='confirmed');op.status=status;return op}
const tests=[];const test=(name,fn)=>tests.push([name,fn]);
test('town assistants require matching revival capability and service',async()=>{
 for(const [map,resource] of [['060',19],['067',21]]){
  const s=state();s.world.map=map;s.world.entities['5:3'].resource=resource;
  s.pet_revive_service.service.resource=resource;s.pet_revive_capabilities[resource]={all_revive:true,open:true,map};
  const x=setup(s);x.ui.preview();assert(x.ui.choice);x.node('cancel').onclick();assert.equal(x.calls.length,0);
  s.world.map='057';const y=setup(s);y.ui.preview();assert(!y.ui.choice);
 }
});
test('complete preview names costs max20 array; cancel zero POST and no asset mutation',async()=>{
 const x=setup(),before=copy(x.s);x.node('preview').onclick();assert.equal(x.node('confirm').disabled,false);assert.equal(x.ui.choice.data.pockets.length,20);assert.equal(x.ui.choice.data.pockets[0],null);assert.match(x.node('summary').textContent,/17802.*45396.*100000/);assert.match(x.node('targets').children[0].textContent,/<img onerror=bad>/);x.node('cancel').onclick();await x.ui.confirm();assert.equal(x.calls.length,0);assert.deepEqual(x.s,before);
});
test('no capability/service/NPC/current source silently disables whole batch',async()=>{
 const mutations=[s=>delete s.entry_generation,s=>s.entry_generation=true,s=>s.entry_generation=0,s=>s.entry_generation=Number.MAX_SAFE_INTEGER+1,s=>delete s.pet_revive_capabilities[28].all_revive,s=>s.pet_revive_capabilities[28].all_revive=1,s=>s.world.entities['5:3'].resource=90,s=>s.pet_revive_service.service.tax_ratio_raw=true,s=>s.pet_revive_service.service.extra=1,s=>s.pet_revive_service.uncertain=true,s=>s.world.pets_snapshot_complete=false,s=>s.world.pets['1:1'].variant=2,s=>s.world.pets['1:7'].variant=null,s=>s.world.pets['1:7'].stats_current=false,s=>s.world.pets['1:1'].origin.raw_hash='b'.repeat(64),s=>s.world.pets['1:1'].stats[11]=11,s=>s.world.pets['1:4'].generation=true,s=>s.world.pets['1:2']=pet(2),s=>delete s.world.pets['1:4']];
 for(const change of mutations){const s=state();change(s);const x=setup(s);x.ui.preview();await x.ui.confirm();assert.equal(x.calls.length,0);assert.equal(x.node('confirm').disabled,true)}
});
test('quotes must include all targets exact generation and total without local price estimates',async()=>{
 for(const change of [q=>q.targets.pop(),q=>q.targets.reverse(),q=>q.targets[0].level=35,q=>q.targets[0].source_generation++,q=>q.targets[0].fee=true,q=>q.targets[0].extra=1,q=>q.targets[0].maximum_fee=1,q=>q.targets[1].price_profile='other',q=>q.targets.forEach(t=>t.price_profile='   '),q=>q.quoted_total++,q=>q.maximum_total_fee++,q=>q.affordable=1,q=>q.gold_before--]){const s=state();change(s.pet_revive_service.bulk_quote);const x=setup(s);x.ui.preview();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const s=state();s.world.pets['1:1'].level=99;s.pet_revive_service.bulk_quote=null;const x=setup(s);x.ui.preview();assert.equal(x.ui.choice,null);
});
test('insufficient highest fee remains read-only visible even quoted total affordable',async()=>{
 const s=state();s.world.player.gold=s.pet_revive_service.bulk_quote.gold_before=20000;s.pet_revive_service.bulk_quote.affordable=false;const x=setup(s);x.ui.preview();assert.ok(x.ui.choice);assert.match(x.node('summary').textContent,/余额不足/);assert.equal(x.node('confirm').disabled,true);await x.ui.confirm();assert.equal(x.calls.length,0);
});
test('all20 including live pet and empty slots frozen; mutation after preview refuses',async()=>{
 for(const change of [x=>x.s.world.pets['1:7'].custom_source_field.keep=false,x=>x.s.world.pets['1:0']=pet(0,0),x=>x.s.world.player.gold--,x=>x.ui.flow.service.revision++,x=>x.ui.flow.bulk_quote.targets[0].maximum_fee++,x=>x.live.generation++,x=>x.live.epoch++,x=>x.ui.world=copy(x.ui.world)]){const x=setup();x.ui.preview();change(x);await x.ui.confirm();assert.equal(x.calls.length,0)}
});
test('shared gates cover old one/query/close/scroll without recursive busy',async()=>{
 for(const change of [o=>o.paymentBusy=()=>true,o=>o.flight={},o=>o.intent={},o=>o.flow.pending={},o=>o.flow.uncertain=true,o=>o.localUnknown=true,o=>o.closeFlight={},o=>o.externalBusy=()=>true]){const x=setup();change(x.w.petReviveUI);assert.equal(x.ui.busy,false);x.ui.preview();await x.ui.confirm();assert.equal(x.calls.length,0)}
 const x=setup();x.w.petReviveScrollUI={busy:true};x.ui.preview();assert.equal(x.ui.choice,null);
});
test('one UUID exact API body and double confirmation cannot reenter',async()=>{
 const x=setup(),p=x.start();await x.ui.confirm();assert.equal(x.calls.length,1);const c=x.calls[0];assert.equal(c.path,'/api/pets/revive/all');assert.deepEqual(Object.keys(c.body).sort(),['epoch','request_id','expected_service','expected_pockets','expected_quotes','expected_gold','maximum_total_fee'].sort());assert.equal(c.body.expected_pockets.length,20);assert.deepEqual(c.body.expected_pockets[7],x.s.world.pets['1:7']);x.ui.cancel();assert.equal(x.ui.busy,true);x.calls[0].resolve({status:'confirmed'});await p;assert.equal(x.ui.busy,true);assert.equal(x.ui.operation,null);assert.match(x.node('status').textContent,/待同步/);
});
test('UUID synchronous source change is rejected before POST',async()=>{const x=setup();x.uuidHook=()=>x.s.world.pets['1:7'].generation++;await x.start();assert.equal(x.calls.length,0)});
test('SSE terminal before late HTTP rejection wins and allows explicit next intent only',async()=>{
 const x=setup(),p=x.start(),op=progress(receipt(x.calls[0].body),[0,1],'confirmed');x.event(op);assert.equal(x.ui.busy,false);x.calls[0].reject(Object.assign(Error('late'),{serverRejected:true}));await p;assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.calls.length,1);assert.match(x.node('status').textContent,/2\/2.*全部/);x.event(receipt(x.calls[0].body));assert.equal(x.ui.operation.status,'confirmed');
});
test('non-prefix partial progress and timeout retain observed row, no retry',async()=>{
 const x=setup(),p=x.start(),op=progress(receipt(x.calls[0].body),[1]);x.event(op);assert.equal(x.ui.operation.targets[0].status,'not_observed');assert.match(x.node('status').textContent,/1\/2.*其余/);x.event({...op,status:'unconfirmed'});x.calls[0].resolve({});await p;x.ui.cancel();await x.ui.confirm();assert.equal(x.calls.length,1);assert.equal(x.ui.busy,true);assert.equal(x.ui.operation.targets[1].observed_debit,8901);
});
test('actual different fee retained as conflict, never price success',async()=>{
 const x=setup(),p=x.start(),op=progress(receipt(x.calls[0].body),[0],'conflict',9000);x.event(op);assert.equal(x.ui.operation.status,'conflict');assert.match(x.node('targets').children[0].textContent,/预计 8901.*实际扣款 9000/);x.calls[0].reject(Error('late'));await p;assert.equal(x.ui.busy,true);
});
test('A4 without BE is valid conflict with actual A4 and null fee evidence',async()=>{
 const x=setup(),p=x.start(),op=receipt(x.calls[0].body,'conflict');Object.assign(op.targets[1],{status:'conflict',a4_sequence:12});op.partial_observed=true;x.event(op);assert.equal(x.ui.operation.status,'conflict');assert.match(x.node('targets').children[1].textContent,/实际扣款 待核/);x.calls[0].resolve({});await p;
});
test('BE only is pending unknown slot; duplicates do not pretend any A4',async()=>{
 const x=setup(),p=x.start(),op=receipt(x.calls[0].body);op.pending_gold={sequence:10,gold_before:100000,gold_after:91099};op.observed_gold=91099;x.event(op);x.event(copy(op));assert.equal(x.ui.operation.confirmed_total_fee,0);assert.match(x.node('status').textContent,/0\/2.*尚未配对/);x.calls[0].resolve({});await p;assert.equal(x.ui.busy,true);
});
test('malformed receipt and frozen envelope mismatch cannot settle local request',async()=>{
 const changes=[o=>o.request_id='foreign',o=>o.service_revision++,o=>o.targets[0].source_generation++,o=>o.targets[0].fee++,o=>o.targets[0].gold_after=true,o=>o.targets[0].be_sequence=o.targets[0].a4_sequence,o=>o.confirmed_total_fee--,o=>o.targets[0].a4_sequence=null,o=>o.maximum_total_fee++,o=>o.targets[0].extra=1,o=>o.extra=1,o=>o.targets=[null]];
 for(const change of changes){const x=setup(),p=x.start(),op=progress(receipt(x.calls[0].body),[0,1],'confirmed');change(op);assert.doesNotThrow(()=>x.event(op));assert.equal(x.ui.operation,null);assert.equal(x.ui.busy,true);x.calls[0].resolve({});await p}
});
test('partial progress cannot regress, different receipt cannot release it',async()=>{
 const x=setup(),p=x.start(),start=receipt(x.calls[0].body),partial=progress(start,[0]);x.event(partial);x.event(start);assert.equal(x.ui.operation.targets[0].status,'confirmed');x.event({...progress(start,[0,1],'confirmed'),request_id:'other'});assert.equal(x.ui.operation.status,'pending');x.calls[0].resolve({});await p;
});
test('full history own request wins over unrelated latest confirmed receipt',async()=>{
 const x=setup(),p=x.start(),own=progress(receipt(x.calls[0].body),[0,1],'confirmed'),latest={...copy(own),request_id:'other'};const s=copy(x.s);s.pet_revive_all_operations=[own,latest];s.pet_revive_all_operation=latest;x.ui.sync(s);assert.equal(x.ui.operation.request_id,own.request_id);assert.equal(x.ui.busy,false);x.calls[0].reject(Error('late'));await p;assert.equal(x.ui.operation.request_id,own.request_id);
});
test('unrelated latest or corrupt duplicate history cannot unlock unknown request',async()=>{
 const x=setup(),p=x.start(),own=receipt(x.calls[0].body),other={...progress(own,[0,1],'confirmed'),request_id:'other'};x.calls[0].reject(Error('unknown'));await p;const s=copy(x.s);s.pet_revive_all_operation=other;s.pet_revive_all_operations=[own,own];x.ui.sync(s);assert.equal(x.ui.busy,true);await x.ui.confirm();assert.equal(x.calls.length,1);
});
test('new epoch prior terminal is history only; old promises/SSE never change new selection',async()=>{
 const x=setup(),p=x.start(),old=progress(receipt(x.calls[0].body),[1],'unconfirmed');x.live.epoch=8;x.live.generation++;const s=state();s.epoch=8;s.entry_generation=9;s.pet_revive_all_operation={...old,prior_session:true};x.ui.sync(s);x.ui.preview();const before=x.node('status').textContent;assert.equal(x.ui.busy,false);assert.match(before,/上次历史/);x.ui.event({epoch:7,type:'pet_revive_all_operation',operation:progress(old,[0,1],'confirmed')});x.calls[0].reject(Error('old'));await p;assert.equal(x.node('status').textContent,before);assert.ok(x.ui.choice);
});
test('same epoch replaced stream keeps outstanding lock; late HTTP changes no note',async()=>{
 const x=setup(),p=x.start();x.live.generation++;x.ui.sync(copy(x.s));const before=x.node('status').textContent;x.calls[0].reject(Object.assign(Error('old rejected'),{serverRejected:true}));await p;assert.equal(x.ui.busy,true);assert.equal(x.node('status').textContent,before);assert.equal(x.calls.length,1);
});
test('clear hides preview without releasing possibly sent request; explicit unsent rejection releases',async()=>{
 const x=setup(),p=x.start();x.ui.clear();x.calls[0].reject(Error('lost'));await p;assert.equal(x.ui.busy,true);const y=setup(),q=y.start();y.calls[0].reject(Object.assign(Error('invalid source'),{serverRejected:true}));await q;assert.equal(y.ui.busy,false);assert.equal(y.ui.request,null);
});
test('service close hides current quote but retains observed results',async()=>{
 const x=setup(),p=x.start(),op=progress(receipt(x.calls[0].body),[1],'unconfirmed');x.event(op);x.ui.event({epoch:7,type:'pet_revive_service',state:{pending:null,service:null,uncertain:false,bulk_quote:null}});assert.match(x.node('status').textContent,/1\/2/);assert.equal(x.node('targets').children.length,2);assert.equal(x.node('preview').disabled,true);x.calls[0].resolve({});await p;
});
test('render-time shared/source change is rechecked before actual post',async()=>{
 for(const mutate of [x=>x.s.world.pets['1:7'].custom_source_field.keep=false,x=>x.w.petReviveUI.localUnknown=true]){
  const x=setup(),paint=x.ui.paint.bind(x.ui);let changed=false;x.ui.paint=()=>{paint();if(x.ui.flight&&!changed){changed=true;mutate(x)}};await x.start();assert.equal(x.calls.length,0);assert.equal(x.ui.request,null);assert.equal(x.ui.flight,null);
 }
});
test('two zero-fee rows still require distinct original BE then A4 sequences',async()=>{
 const s=state();s.pet_revive_service.bulk_quote.targets.forEach(q=>q.fee=0);s.pet_revive_service.bulk_quote.quoted_total=0;const x=setup(s),p=x.start(),op=progress(receipt(x.calls[0].body),[0,1],'confirmed');const bad=copy(op);bad.targets[1].be_sequence=bad.targets[0].be_sequence;x.event(bad);assert.equal(x.ui.operation,null);x.event(op);assert.equal(x.ui.operation.status,'confirmed');assert.equal(x.ui.operation.confirmed_total_fee,0);x.calls[0].resolve({});await p;
});
test('out-of-order first A4 conflict retains later slot confirmation',async()=>{
 const x=setup(),p=x.start(),op=progress(receipt(x.calls[0].body),[1]);x.event(op);op.status='conflict';Object.assign(op.targets[0],{status:'conflict',a4_sequence:14});x.event(op);assert.equal(x.ui.operation.status,'conflict');assert.equal(x.ui.operation.targets[1].status,'confirmed');assert.equal(x.ui.operation.targets[0].a4_sequence,14);x.calls[0].resolve({});await p;
});
test('unexpected positive gold BE retains conflict and observed balance increase',async()=>{
 const x=setup(),p=x.start(),op=receipt(x.calls[0].body,'conflict');op.pending_gold={sequence:10,gold_before:100000,gold_after:100001};op.observed_gold=100001;x.event(op);assert.equal(x.ui.operation.status,'conflict');assert.equal(x.ui.operation.observed_gold,100001);assert.equal(x.ui.operation.targets[0].observed_debit,null);x.calls[0].resolve({});await p;
});
test('pending BE cannot vanish or revert without a matched result',async()=>{
 const x=setup(),p=x.start(),start=receipt(x.calls[0].body),op=copy(start);op.pending_gold={sequence:10,gold_before:100000,gold_after:91099};op.observed_gold=91099;x.event(op);x.event(start);assert.ok(x.ui.operation.pending_gold);const matched=progress(start,[0]);x.event(matched);assert.equal(x.ui.operation.pending_gold,null);assert.equal(x.ui.operation.targets[0].status,'confirmed');x.calls[0].resolve({});await p;
});
test('terminal conflict is latched against later purported confirmed and receipt is copied',async()=>{
 const x=setup(),p=x.start(),start=receipt(x.calls[0].body),op=progress(start,[1],'unconfirmed');x.event(op);op.targets[1].fee=1;assert.equal(x.ui.operation.targets[1].fee,8901);x.event(progress(start,[0,1],'confirmed'));assert.equal(x.ui.operation.status,'unconfirmed');x.calls[0].resolve({});await p;
});
test('prior pending/nonprior old epoch cannot become current proof or history',async()=>{
 for(const prior of [true,false]){const x=setup(),p=x.start(),op=receipt(x.calls[0].body);op.prior_session=prior;x.live.epoch++;const s=state();s.epoch=x.live.epoch;s.pet_revive_all_operation=op;x.ui.sync(s);assert.equal(x.ui.operation,null);assert.equal(x.ui.history,null);assert.equal(x.ui.busy,false);x.calls[0].resolve({});await p}
});

test('non-candidate A4 global conflict preserves partial observation without invented row',async()=>{
 const x=setup(),p=x.start(),op=receipt(x.calls[0].body,'conflict');op.partial_observed=true;x.event(op);assert.equal(x.ui.operation.status,'conflict');assert.equal(x.ui.operation.partial_observed,true);assert.equal(x.ui.operation.targets.length,2);assert.equal(x.ui.operation.targets.filter(r=>r.a4_sequence!==null).length,0);assert.match(x.node('status').textContent,/未归属于本次目标.*不计为目标复活成功/);x.calls[0].resolve({});await p;assert.equal(x.ui.busy,true);
});
test('second unmatched BE conflict preserves first pending evidence and latest actual gold',async()=>{
 const x=setup(),p=x.start(),op=receipt(x.calls[0].body);op.pending_gold={sequence:10,gold_before:100000,gold_after:91099};op.observed_gold=91099;x.event(op);
 const next=copy(op);next.observed_gold=82198;x.event(next);assert.equal(x.ui.operation.observed_gold,91099);
 next.status='conflict';x.event(next);assert.equal(x.ui.operation.status,'conflict');assert.equal(x.ui.operation.observed_gold,82198);assert.deepEqual(copy(x.ui.operation.pending_gold),op.pending_gold);assert.ok(x.ui.operation.targets.every(r=>r.status==='not_observed'));x.calls[0].resolve({});await p;assert.equal(x.ui.busy,true);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name)}console.log(`${tests.length} bulk revive UI groups passed; synthetic offline only.`)})().catch(e=>{console.error(e);process.exitCode=1});
