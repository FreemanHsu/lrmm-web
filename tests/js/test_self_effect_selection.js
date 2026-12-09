'use strict';
// T966: synthetic transport scheduling of T964's observed 28/MP/99/45 outcome.
// Actual01 recorded packets, not HTTP-vs-SSE delivery timing; this regression
// exercises the real HTTP-first refresh path which reproduces its final UI.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const copy=x=>JSON.parse(JSON.stringify(x));
const speed=require('../../docs/evidence/t961-speed-configuration/profiles.json').rows.map(r=>({skill:r[0],level:r[1],target:'self',mp_cost:r[2],effect:r[11],cooldown_ms:r[7],duration_ms:r[6]}));
const profiles=[{skill:1,level:7,mp_cost:55,effect:1,cooldown_ms:5000,duration_ms:4500},{skill:2,level:7,mp_cost:60,effect:2,cooldown_ms:4500,duration_ms:4500},{skill:3,level:5,mp_cost:50,effect:3,cooldown_ms:6000,duration_ms:5500},{skill:7,level:5,mp_cost:50,effect:5,cooldown_ms:7000,duration_ms:6500}].map(p=>({...p,target:'self'})).concat(speed);
class Element{constructor(){this.textContent='';this.disabled=false;this.value='';this.children=[]}replaceChildren(...rows){this.children=rows}}
function state(){return {epoch:595,phase:'online',ready:true,last_event_id:87,latest:[],metrics:[],self_effect_capabilities:{profiles:copy(profiles)},world:{clock:{},map:'003',player:{name:'SYNTHETIC',type:0,entity_id:22,hp:39543,max_hp:39543,status:0,stats:[0,0,0,0,0,0,0,0,0,0,39543,915,39543,915]},skills_snapshot_complete:true,skills:profiles.filter(p=>p.skill!==28||p.level===3).map(p=>({skill:p.skill,level:p.level})),skill_effects:{epoch:595,kind:3,entity:22,complete:true,effects:[],known_absent:[]},skill_operation:null}}}
function receipt(body,status='confirmed'){
 const p=profiles.find(p=>p.skill===body.expected.skill&&p.level===body.expected.level),yes=status==='confirmed';
 return {kind:'self_effect',epoch:body.epoch,request_id:body.request_id,skill:p.skill,level:p.level,target:'self',status,expected:{mp:body.expected.mp,cost:p.mp_cost,effect:p.effect},mp_observed:yes,success_observed:yes,effect_observed:yes,...(yes?{raw_result:1}:{})};
}
function setup(){
 const nodes=new Map(),calls=[],phases=[],s=state();let ui,view,id=87,opens=0,refreshes=0;
 const node=id=>{if(!nodes.has(id))nodes.set(id,new Element);return nodes.get(id)};
 const window={QuickbarUI:class{constructor(){}dragPayload(){}paint(){}},gameplay:{world:s.world,skillPanel:{open(){opens++}}}};
 const context=vm.createContext({window,location:{origin:'http://offline.invalid'},document:{getElementById:node,createElement:()=>new Element,addEventListener(){}},crypto:{randomUUID:()=>`synthetic-${calls.length+1}`},clearTimeout(){},performance:{now:()=>0},fetch(){throw Error('Network forbidden')}});
 for(const file of ['skill-catalog.js','self-evasion-ui.js','quickbar-integration.js','live-connection.js'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file,'utf8'),context);
 const live=new window.LiveConnection(async next=>{view.liveWorld=next.world;window.gameplay.world=next.world;ui.sync(next)},()=>{},()=>{},e=>{if(e.type==='phase')phases.push(e.phase);ui.event(e)});
 live.epoch=595;live.generation=1;live.ready=true;live.lastId=87;
 live.openEvents=()=>{refreshes++}; // No EventSource/network; restore through real sync below.
 live.post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body:copy(body),resolve,reject}));
 view={live,liveWorld:s.world,selfEvasionGate:()=>''};ui=new window.SelfEvasionUI(view);window.selfEvasionUI=ui;ui.sync(s);
 const quick=new window.QuickbarIntegration(view,{});
 const event=e=>{id++;ui.event({epoch:live.epoch,id,stream:live.generation,...e})};
 return {ui,live,calls,s,phases,quick,node:id=>node('self-evasion-'+id),get refreshes(){return refreshes},get opens(){return opens},event,
  choose(skill){const p=profiles.find(p=>p.skill===skill);node('self-evasion-choice').value=`${skill}:${p.level}`;node('self-evasion-choice').onchange()},
  async restore(next){id=next.last_event_id;await live.sync(next,live.generation)}};
}
const tests=[],test=(name,fn)=>tests.push([name,fn]);
for(const skill of [28,1,2,3,7])test(`HTTP before SSE: same-owner refresh preserves ${skill} selection without preview or resend`,async()=>{
 const x=setup();assert.equal(x.quick.activate({kind:'skill',id:skill,caster:0}).ok,true);const key=x.ui.selectedKey;
 x.ui.cancel();assert.equal(x.calls.length,0);assert.equal(x.quick.activate({kind:'skill',id:skill,caster:0}).ok,true);
 const pending=x.ui.cast(),call=x.calls[0];call.resolve({status:'pending'});await pending;
 assert.deepEqual(x.phases,['reconnecting']);assert.equal(x.refreshes,1);assert.equal(x.ui.preview,null);assert.equal(x.ui.select(),false);
 const next=state(),op=receipt(call.body);next.last_event_id=100;next.world.skill_operation=op;next.world.player.stats[11]-=op.expected.cost;next.world.skill_effects.effects=[{skill,effect:op.expected.effect}];
 await x.restore(next);assert.equal(x.ui.selectedKey,key);assert.equal(x.node('choice').value,key);assert.equal(x.ui.preview,null);assert.equal(x.ui.busy,false);assert.equal(x.node('cast').disabled,true);
 assert.match(x.node('status').textContent,/效果生效中/);assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 if(skill===28){assert.match(x.node('status').textContent,/共享冷却 25 秒/);assert.match(x.node('status').textContent,/配置持续时间 8 分钟/);assert.doesNotMatch(x.node('status').textContent,/回避术效果/)}
});
test('SSE-first sequence MP, 99, 45 and stats retains selection; late HTTP never refreshes or resends',async()=>{
 const x=setup();x.quick.activate({kind:'skill',id:28,caster:0});const pending=x.ui.cast(),call=x.calls[0];x.event({type:'skill_operation',operation:receipt(call.body,'pending')});
 x.ui.world.player.stats[11]=845;x.event({type:'vitals',actor_kind:3,index:11,value:845});
 const op=receipt(call.body,'pending');op.mp_observed=true;op.success_observed=true;op.raw_result=1;x.event({type:'skill_operation',operation:op});
 x.event({type:'skill_effects',state:{...x.s.world.skill_effects,effects:[{skill:28,effect:13}]}});x.event({type:'skill_operation',operation:receipt(call.body)});x.event({type:'player_stats',actor_kind:3,stats:x.ui.world.player.stats});
 call.reject(Error('late HTTP'));await pending;assert.equal(x.ui.selectedKey,'28:3');assert.equal(x.calls.length,1);assert.equal(x.refreshes,0);
});
test('user choice after confirmation survives duplicate receipt and refresh; receipt and choice are named separately',async()=>{
 const x=setup();x.quick.activate({kind:'skill',id:28,caster:0});const pending=x.ui.cast(),call=x.calls[0];x.event({type:'skill_operation',operation:receipt(call.body)});call.resolve({status:'confirmed'});await pending;
 x.choose(2);x.event({type:'skill_operation',operation:receipt(call.body)});assert.equal(x.ui.selectedKey,'2:7');
 assert.match(x.node('status').textContent,/施放收据：速攻术 · 3 级 · 70 MP/);assert.match(x.node('status').textContent,/当前选择：强击术 · 7 级/);
 x.live.refresh();x.ui.event({type:'phase',phase:'reconnecting'}); // Repeated transport outage must retain preference.
 const next=state();next.last_event_id=110;next.world.skill_operation=receipt(call.body);await x.restore(next);
 assert.equal(x.ui.selectedKey,'2:7');assert.equal(x.ui.preview,null);assert.equal(x.calls.length,1);
 assert.equal(x.quick.activate({kind:'skill',id:7,caster:0}).ok,true);assert.equal(x.ui.selectedKey,'7:5');assert.equal(x.calls.length,1);
});
test('different epoch, map, actor or explicit clear discards suspended selection; stale results cannot restore preview',async()=>{
 for(const change of ['epoch','map','actor','clear']){
  const x=setup();x.quick.activate({kind:'skill',id:28,caster:0});const pending=x.ui.cast(),call=x.calls[0];x.live.refresh();const next=state();next.last_event_id=110;
  if(change==='epoch'){x.live.epoch++;next.epoch++;next.world.skill_effects.epoch++;next.world.skill_operation={...receipt(call.body),prior_session:true}}
  if(change==='map')next.world.map='057';if(change==='actor'){next.world.player.entity_id++;next.world.skill_effects.entity++}if(change==='clear')x.ui.clear();
  await x.restore(next);assert.equal(x.ui.selectedKey,'1:7');assert.equal(x.ui.preview,null);assert.equal(x.ui.operation,null);
  call.reject(Error('old HTTP'));await pending;assert.equal(x.calls.length,1);assert.equal(x.refreshes,1);
 }
});
test('incomplete or changed learned snapshot never grants authorization to retained display preference',async()=>{
 const x=setup();x.quick.activate({kind:'skill',id:28,caster:0});x.live.refresh();const next=state();next.last_event_id=110;next.world.skills_snapshot_complete=false;await x.restore(next);
 assert.equal(x.ui.select(),false);await x.ui.cast();assert.equal(x.calls.length,0);assert.equal(x.ui.preview,null);
 const fresh=state();fresh.last_event_id=120;fresh.world.skills=fresh.world.skills.filter(p=>p.skill!==28);await x.restore(fresh);assert.equal(x.ui.selectedKey,'1:7');assert.equal(x.ui.preview,null);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name)}console.log(tests.length+' selection groups passed; synthetic offline authority, no browser or live cast.')})().catch(e=>{console.error(e);process.exitCode=1});
