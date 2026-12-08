'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Node{constructor(){this.children=[];this.value='';this.disabled=false;this.textContent=''}append(n){this.children.push(n)}replaceChildren(...n){this.children=n}}
function setup(){
 const nodes=new Map(),$=id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)},sent=[];
 const context={window:{},document:{getElementById:$,createElement:()=>new Node()},crypto:{randomUUID:()=>`test-${sent.length}`}};
 vm.createContext(context);vm.runInContext(fs.readFileSync(__dirname+'/../../web/pet-ui.js','utf8'),context);
 const live={ready:true,epoch:5,generation:2,pending:new Set(),post:async(path,body)=>{sent.push({path,body});return {kind:'pet_summon',request_id:body.request_id,pocket_slot:body.pocket_slot,active_slot:body.active_slot,source_generation:body.expected_source.generation,epoch:body.epoch,status:'pending'}},refresh:async()=>{live.refreshCount=(live.refreshCount||0)+1}};
 const world={player:{hp:10,max_hp:10},pets_snapshot_complete:true,skills_snapshot_complete:true,pets:{'1:0':{storage:1,slot:0,generation:7,variant:0,equipment_slots:3,hp:4,max_hp:4,resource:208,name:'<img>',origin:{hash:'origin'},projection_revision:0}},inventory_operation:null,pickup_pending:{},combat:{target:null}};
 const ui=new context.window.PetUI({live});context.window.petUI=ui;ui.sync({world});
 const select=()=>{$('pet-summon-source').value='0';$('pet-summon-target').value='2';ui.select()};
 return {ui,live,world,sent,$,select};
}
const receipt=(body,status)=>({kind:'pet_summon',request_id:body.request_id,pocket_slot:body.pocket_slot,active_slot:body.active_slot,source_generation:body.expected_source.generation,epoch:body.epoch,status});
(async()=>{
 let x=setup();x.select();assert.equal(x.$('pet-summon-confirm').disabled,false);x.$('pet-summon-cancel').onclick();assert.equal(x.sent.length,0);assert.equal(x.ui.selection,null);
 x=setup();x.select();const before=JSON.stringify(x.world.pets);await x.ui.submit();assert.equal(x.sent.length,1);assert.equal(x.sent[0].path,'/api/pets/summon');assert.equal(x.sent[0].body.active_slot,2);assert.equal(x.sent[0].body.expected_target,null);assert.equal(JSON.stringify(x.world.pets),before);await x.ui.submit();assert.equal(x.sent.length,1);assert.equal(x.ui.busy,true);
 for(const edit of [w=>w.pets_snapshot_complete=false,w=>w.skills_snapshot_complete=false,w=>w.player.hp=0,w=>w.pets['1:0'].variant=1,w=>w.pets['1:0'].equipment_slots=4,w=>w.pets['1:0'].generation=true,w=>w.pets['0:2']={storage:0},w=>w.skill_operation={status:'pending'},w=>w.inventory_operation={status:'unconfirmed'},w=>w.pickup_pending.a=1,w=>w.combat.target='4:8']){
  x=setup();edit(x.world);x.select();await x.ui.submit();assert.equal(x.sent.length,0);
 }
 // Real269 source fields from archived67; transport response remains synthetic.
 const f=JSON.parse(fs.readFileSync(__dirname+'/../fixtures/synthesis-269-success.json','utf8'));
 const raw=Buffer.from(f.result_packets[2],'hex');
 x=setup();Object.assign(x.world.pets['1:0'],{resource:raw.readUInt16LE(3),variant:raw[31],hp:raw.readUInt16LE(83),max_hp:raw.readUInt16LE(87),equipment_slots:raw[102]});
 assert.equal(x.world.pets['1:0'].hp,0);const original=JSON.stringify(x.world.pets);x.select();assert.equal(x.$('pet-summon-confirm').disabled,false);await x.ui.submit();assert.equal(x.sent.length,1);assert.equal(x.sent[0].body.expected_source.hp,0);assert.equal(JSON.stringify(x.world.pets),original);
 for(const hp of [-1,65536,true,false,null,undefined,'0',0.5,NaN,Infinity]){x=setup();x.world.pets['1:0'].hp=hp;x.select();await x.ui.submit();assert.equal(x.sent.length,0)}
 x=setup();Object.assign(x.world.pets['1:0'],{hp:0,status:1});x.select();await x.ui.submit();assert.equal(x.sent.length,0);
 for(const count of [0,1,2,3]){
  x=setup();x.world.pets['1:0'].equipment_slots=count;x.select();assert.equal(x.$('pet-summon-confirm').disabled,false);await x.ui.submit();assert.equal(x.sent.length,1);assert.equal(x.sent[0].body.expected_source.equipment_slots,count);
 }
 for(const count of [-1,4,255,true,false,null,undefined,'0',0.5,NaN,Infinity]){
  x=setup();x.world.pets['1:0'].equipment_slots=count;x.select();await x.ui.submit();assert.equal(x.sent.length,0);
 }
 x=setup();x.world.pets['1:0'].equipment_slots=0;x.select();x.world.pets['1:0'].equipment_slots=1;await x.ui.submit();assert.equal(x.sent.length,0);
 x=setup();x.select();x.world.pets['1:0']={...x.world.pets['1:0'],generation:8};x.ui.event({type:'owner_pets'});assert.equal(x.ui.selection,null);assert.equal(x.$('pet-summon-confirm').disabled,true);
 // T215 synthetic owner rows: 6E/recall state1 blocks selection; authoritative
 // A4 projects the same state byte as variant/status0, then a new choice works.
 x=setup();Object.assign(x.world.pets['1:0'],{variant:1,status:1,hp:0,projection_revision:2});x.ui.event({type:'owner_pets'});assert.equal(x.ui.sourceSupported(x.world.pets['1:0']),false);x.select();await x.ui.submit();assert.equal(x.sent.length,0);
 Object.assign(x.world.pets['1:0'],{variant:0,status:0,hp:4,projection_revision:3,provenance:'revive'});x.ui.event({type:'owner_pets'});assert.equal(x.ui.selection,null);assert.equal(x.ui.sourceSupported(x.world.pets['1:0']),true);x.select();await x.ui.submit();assert.equal(x.sent.length,1);assert.equal(x.sent[0].body.expected_source.status,0);assert.equal(x.sent[0].body.expected_source.provenance,'revive');
 for(const finish of ['pending','error','confirmed']){
  x=setup();x.select();let resolve,reject,body;x.live.post=async(path,b)=>{body=b;return new Promise((a,z)=>{resolve=a;reject=z})};
  const flight=x.ui.submit();x.ui.event({type:'pet_operation',epoch:5,operation:receipt(body,'confirmed')});x.$('pet-summon-cancel').onclick();
  if(finish==='error')reject(Error('late'));else resolve(receipt(body,finish));await flight;assert.equal(x.world.pet_operation.status,'confirmed');assert.equal(x.live.refreshCount,undefined);
 }
 x=setup();x.select();x.live.post=async()=>{throw Error('network')};await x.ui.submit();assert.equal(x.world.pet_operation.status,'unconfirmed');assert.equal(x.live.refreshCount,1);assert.equal(x.ui.busy,true);
 x=setup();x.select();let finish,body;x.live.post=async(p,b)=>{body=b;return new Promise(r=>finish=r)};const old=x.ui.submit();x.live.epoch=6;const fresh={...x.world,pet_operation:null};x.ui.sync({world:fresh});finish(receipt(body,'confirmed'));await old;assert.equal(fresh.pet_operation,null);assert.equal(x.ui.sending,false);
 x=setup();x.select();let finish2,body2;x.live.post=async(p,b)=>{body2=b;return new Promise(r=>finish2=r)};const old2=x.ui.submit();const replacement={...x.world,pet_operation:null};x.ui.sync({world:replacement});assert.equal(x.ui.busy,true);x.select();await x.ui.submit();finish2(receipt(body2,'confirmed'));await old2;assert.equal(x.live.refreshCount,1);assert.equal(replacement.pet_operation.status,'unconfirmed');
 x=setup();x.select();x.live.post=async()=>{throw Object.assign(Error('源宠物已变化'),{serverRejected:true})};await x.ui.submit();assert.equal(x.world.pet_operation,null);assert.equal(x.live.refreshCount,1);assert.match(x.$('pet-summon-status').textContent,/网关未提交召唤/);assert.equal(x.ui.busy,false);
 x=setup();x.ui.event({type:'pet_operation',epoch:6,operation:{kind:'pet_summon',epoch:6,status:'confirmed'}});assert.equal(x.world.pet_operation,undefined);
 console.log('PetUI: explicit choice, real body, unchanged assets, gates, source generation, SSE precedence, unknown recovery and snapshot/epoch isolation passed');
})().catch(e=>{console.error(e);process.exitCode=1});
