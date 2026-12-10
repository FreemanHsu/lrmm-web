'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const SOURCE=process.env.OWNER_PET_POSITIVE_UI_SOURCE||path.resolve(__dirname,'../../web/owner-pet-positive-ui.js');
const copy=x=>JSON.parse(JSON.stringify(x));
class Element{constructor(){this.textContent='';this.value='';this.disabled=false;this.children=[]}replaceChildren(...xs){this.children=xs}set innerHTML(_){throw Error('Unsafe HTML')}}
const PROFILE={profile_id:'owner2-level7-own-pet-v1',skill:2,level:7,target:'own_active_pet',mp_cost:60,max_distance:8,cooldown_ms:4500,duration_ms:4500,effect:2};
const stats=(hp=50,mp=180,maxHP=60,maxMP=200)=>[1,2,3,4,5,6,7,8,9,10,hp,mp,maxHP,maxMP];
const pet=slot=>({storage:0,slot,generation:10+slot,resource:543+slot,name:'合成宠物<'+slot+'>',level:200,hp:50,max_hp:60,stats:stats(50,20,60,30),stats_current:true,status:0});
const state=()=>({phase:'online',ready:true,epoch:3,entry_generation:8,last_event_id:5,owner_pet_positive_capability:copy(PROFILE),world:{map:'111',player:{name:'1707120690',type:0,entity_id:22,hp:50,max_hp:60,stats:stats(),status:0},skills_snapshot_complete:true,skills:[{skill:2,level:7,allocated_sp:60}],pets_snapshot_complete:true,pets:{'0:0':pet(0),'0:1':pet(1),'0:2':pet(2),'1:0':{...pet(0),storage:1}},combat:{target:null},skill_operation:null}});
const receipt=(body,status='pending')=>({kind:'owner_pet_positive',epoch:body.epoch,request_id:body.request_id,skill:2,level:7,target:copy(body.target),expected:{mp:body.expected.mp,cost:60},status,mp_observed:status==='result_observed',result_observed:status==='result_observed',effect_observed:false,started_ms:123.5,...(status==='result_observed'?{raw_result:1}:{})});
function setup(s=state()){
 const nodes=new Map(['skill','target','select','confirm','cancel','preview','status','results'].map(k=>['owner-pet-positive-'+k,new Element])),calls=[];let count=0,eventId=5,refreshes=0,shared='';
 const forbidden=()=>{throw Error('No direct network/timer/audio/animation')};
 const ctx=vm.createContext({window:{},document:{createElement:()=>new Element,getElementById:id=>{assert(nodes.has(id),'semantic ID '+id);return nodes.get(id)}},crypto:{randomUUID:()=>'owner-positive-'+(++count)},fetch:forbidden,Audio:forbidden,setTimeout:forbidden,setInterval:forbidden});
 vm.runInContext(fs.readFileSync(SOURCE,'utf8'),ctx);
 const live={ready:true,epoch:3,generation:1,lastId:5,pending:new Set(),motion:new Map([0,1,2,3].map(slot=>[slot,{slot,generation:slot?slot+9:0,cell:[100+slot,100],target:[100+slot,100],position_valid:true}]))};
 live.post=(p,b)=>new Promise((resolve,reject)=>calls.push({path:p,body:copy(b),resolve,reject}));live.refresh=()=>{refreshes++;return Promise.resolve()};
 const view={live,ownerPetPositiveGate:()=>shared},ui=new ctx.window.OwnerPetPositiveUI(view);ui.sync(s);
 return {ui,live,view,calls,UI:ctx.window.OwnerPetPositiveUI,node:id=>nodes.get('owner-pet-positive-'+id),choose:slot=>{nodes.get('owner-pet-positive-target').value=String(slot);nodes.get('owner-pet-positive-target').onchange()},event:(op,patch={},stream=live.generation)=>ui.event({type:'skill_operation',epoch:live.epoch,id:++eventId,operation:op,...patch},stream),get refreshes(){return refreshes},set shared(x){shared=x}};
}

test('T1506 real production7 public trajectories integrate with current UI',async()=>{
 const data=JSON.parse(fs.readFileSync('var/t1506/model-public.json','utf8'));let observed=0;
 for(const scenario of data.scenarios){const s=state();s.owner_pet_positive_capabilities=data.profiles;s.world.skills.push({skill:7,level:5,allocated_sp:50});
  const x=setup(s);x.node('skill').value='7';x.node('skill').onchange();assert(x.ui.select());const p=x.ui.confirm(),r=x.calls[0];assert.deepEqual(r.body.expected,{skill:7,level:5,mp:180});
  for(const op of scenario.rows){assert(x.UI.validOperation(op),scenario.name);x.event(op);assert.deepEqual(copy(x.ui.operation),op,scenario.name);observed++}
  r.resolve(scenario.rows.at(-1));await p;assert.equal(x.calls.length,1);assert.equal(x.ui.operation.effect_observed,false);
 }
 console.log('Synthetic production trajectories='+data.scenarios.length+', public observations='+observed);
});
