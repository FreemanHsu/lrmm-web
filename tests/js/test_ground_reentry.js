// Deterministic local UI checks. No real transport, account, clock or timers.
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
class Element {
 constructor(text='',value=''){
  this.textContent=text;this.value=value;this.dataset={};this.children=[];
  this.classList={toggle(){}};this.style={getPropertyValue:k=>this.style[k],setProperty:(k,v)=>this.style[k]=v};
 }
 setAttribute(k,v){this[k]=v}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
}
const item={id:0,kind:0,item:354,count:2,cell:[10,10],generation:90};
const core={id:0,kind:1,resource:197,variant:1,cell:[10,10],generation:91};
function fixture(drop=item){
 const dom=new Map(),calls=[];let now=0;
 const $=id=>{if(!dom.has(id))dom.set(id,new Element());return dom.get(id)};
 const window={},document={createElement:()=>new Element(),getElementById:$};
 const context=vm.createContext({document,window,crypto,structuredClone,Image:Element,Option:Element,
  WorldNavigation:{gridToWorld:(x,y)=>({x,y})},GAMEPLAY_ASSETS:{},GAME_CATALOG:{monsters:{},items:{354:{name:'测试物品'}}},performance:{now:()=>now}});
 for(const file of ['gameplay-ui','battle-hud'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),context);
 const owner={cell:[10,10],target:[10,10],position_requires_resync:true,position_valid:true};
 const live={ready:true,epoch:12,entryGeneration:6,generation:1,motion:new Map([[0,owner]]),pending:new Set(),
  async post(path,data){
   calls.push({path,data:structuredClone(data)});
   if(path==='/api/resync')return {resyncing:true,epoch:12};
   return {request_id:data.request_id,kind:drop.kind?'pickup_core':'pickup_item',status:'pending',drop:data.expected};
  }};
 const sim={player:{cell:{x:10,y:10},route:[]},pets:[]};
 const original={map:'017',player:{name:'合成角色',type:0,hp:20,max_hp:30,entity_id:22},
  pets:{},pets_snapshot_complete:true,inventory:{pocket:{},equipment:{}},combat:{target:null},
  entities:{},drops:{0:structuredClone(drop)},pickup_pending:{},inventory_operation:null};
 const next=structuredClone({...original,drops:{}});
 const game=new window.GameplayUI({live,sim,command(){throw Error('unexpected move')}},{});
 const hud=window.battleHUD=window.BattleHUD.mount(game);
 const paint=game.paint.bind(game);
 game.paint=()=>{paint();hud.paint()};
 game.sync(original);game.selectDrop('0');
 function phase(phase){live.ready=false;game.event({type:'phase',epoch:live.epoch,phase})}
 function enter(){
  phase('reconnecting');phase('reconnecting');live.epoch++;
  for(const p of ['login','characters','entering'])phase(p);
  live.entryGeneration+=5;owner.position_requires_resync=false;
  game.sync(next);live.ready=true;game.event({type:'ready'});
 }
 function event(type,fields={}){game.event({type,epoch:live.epoch,...fields})}
 function arrive(patch={}){event('drop',{drop:{...structuredClone(drop),generation:2,...patch}})}
 const hint=()=>game.dropHintState(),click=()=>hudButton('drop-reselect').onclick();
 function hudButton(id){return $('battle-focus').children.find(el=>el.id===id)}
 return {$,live,sim,game,original,next,calls,phase,enter,event,arrive,hint,click,hudButton,
  tick(ms){now+=ms;hud.motionChanged(sim)},request(){return $('drop-pickup').onclick()}};
}
(async()=>{
 // Only two intact presses on the same incarnation may reuse the normal
 // button. A replacement or a vanished target must never send a command.
 for(const kind of [0,1,4])for(const race of ['none','press','between','after','busy','lost','disabled','stream']){
  const x=fixture(kind===1?core:item),g=x.game;
  const row={key:'4:2',kind:4,id:2,resource:93,entry_generation:1,hp:31,max_hp:31,status:0,cell:[10,10]};
  if(kind===4)x.original.entities[row.key]=row;
  let hit=kind===4?row:x.original.drops[0],clicked=0;
  const replace=()=>{hit[kind===4?'entry_generation':'generation']++};
  const button=x.$(kind===4?'battle-attack':'drop-pickup');
  button.click=()=>clicked++;
  g.sceneHit=()=>hit;
  const tap=()=>g.pickAt(10,10,g.sceneStamp(hit));
  assert.equal(tap(),true);
  if(race==='between')replace();
  const press=g.sceneStamp(hit);
  if(race==='press')replace();
  if(race==='lost')hit=null;
  assert.equal(g.pickAt(10,10,press),true);
  if(race==='after')replace();
  if(race==='busy')g.busy=true;
  if(race==='disabled')button.disabled=true;
  if(race==='stream')x.live.generation++;
  g.activateScene(10,10);g.activateScene(10,10);
  assert.equal(clicked,race==='none'?1:0,kind+' '+race);
  assert.equal(x.calls.length,0);
 }
 for(const kind of [0,1,4])for(const race of ['none','overlap','revision','combat','flight','walking','lost']){
  const x=fixture(kind===1?core:item),g=x.game,w=x.original;
  const monster={key:'4:2',kind:4,id:2,resource:93,entry_generation:1,hp:31,max_hp:31,status:0,cell:[10,10]};
  if(kind===4){w.drops={};w.entities[monster.key]=monster;g.pos=()=>({x:10,y:10})}
  const button=x.$(kind===4?'battle-attack':'drop-pickup');
  let clicks=0;button.click=()=>clicks++;
  const press=g.sceneStamp(g.sceneHit(10,10,true));
  g.pickAt(10,10,press);
  if(race==='overlap')w.drops[3]={...item,id:3};
  if(race==='revision')x.live.entryGeneration++;
  if(race==='combat')w.combat.target='4:2';
  if(race==='flight')g.attackFlight={};
  if(race==='walking')x.live.movingPost={};
  if(race==='lost'){w.entities={};w.drops={}}
  g.activateScene(10,10,true);g.activateScene(10,10,true);
  assert.equal(clicks,race==='none'?1:0,'single '+kind+' '+race);
 }
 // Either press may become ambiguous even if the scene clears by dblclick.
 for(const kind of [0,1,4])for(const race of ['first-down','first-up','last-down','last-up','activate']){
  const x=fixture(kind===1?core:item),g=x.game,w=x.original;
  if(kind===4){
   w.drops={};w.entities['4:2']={key:'4:2',kind:4,id:2,resource:93,entry_generation:1,hp:31,max_hp:31,status:0,cell:[10,10]};
   g.pos=()=>({x:10,y:10});
  }
  let clicks=0;
  x.$(kind===4?'battle-attack':'drop-pickup').click=()=>clicks++;
  for(const step of ['first','last']){
   const press=g.sceneStamp(g.sceneHit(10,10));
   if(race===step+'-up')w.drops[3]={...item,id:3};
   assert.equal(g.pickAt(10,10,press,race!==step+'-down'),true);
   delete w.drops[3];
  }
  if(race==='activate')w.drops[3]={...item,id:3};
  g.activateScene(10,10);
  assert.equal(clicks,0,'double '+kind+' '+race);
 }
 for(const d of [item,core]){
  const x=fixture(d);await x.request();
  assert.deepEqual(x.calls,[{path:'/api/resync',data:{epoch:12}}]);
  assert.equal(x.game.selectedDrop,null);assert.equal(x.game.selectedDropSnapshot,null);
  assert.equal(x.game.selectedDropContext,null);assert.equal(x.hint(),null);
  await x.request();assert.equal(x.calls.length,1);
  x.enter();
  assert.match(x.hint().text,/等待地面同步/);
  for(const list of ['monster-list','drop-list'])assert.match(x.$(list).children[0].textContent,/等待更新/);
  assert.doesNotMatch(x.$('battle-status').textContent,/重建战斗|地面物品已同步/);
  x.event('drop',{epoch:12,drop:d});assert.equal(x.hint().candidate,undefined);
  x.arrive({id:1});assert.equal(x.hint().candidate,undefined);
  x.arrive();assert.equal(x.hint().candidate,x.next.drops[0]);
  assert.equal(x.game.selectedDrop,null);assert.equal(x.$('drop-pickup').disabled,true);
  x.click();assert.equal(x.calls.length,1);assert.equal(x.game.selectedDrop,'0');assert.equal(x.hint(),null);
  assert.equal(x.game.selectedDropSnapshot.generation,2);
  assert.equal(x.$('drop-pickup').disabled,false);await x.request();
  assert.equal(x.calls.length,2);assert.equal(x.calls[1].path,d.kind?'/api/core/pickup':'/api/pickup');
  assert.deepEqual(x.calls[1].data.expected,{...d,generation:2});assert.equal(x.calls[1].data.epoch,13);
  assert.equal(x.next.inventory_operation.status,'pending');assert.deepEqual(x.next.inventory.pocket,{});
 }
 for(const scenario of ['character','type','map','epoch','entry','stream','logout','selecting','transitioning','clear','long','second']){
  const x=fixture();await x.request();
  if(scenario==='character')x.next.player.name='其他人';
  if(scenario==='type')x.next.player.type=1;
  if(scenario==='map')x.next.map='014';
  if(scenario==='epoch')x.live.epoch++;
  if(scenario==='entry')x.live.entryGeneration=1;
  if(scenario==='stream')x.live.generation++;
  if(['logout','selecting','transitioning'].includes(scenario))x.phase(scenario==='logout'?'offline':scenario);
  if(scenario==='clear')x.game.clear();
  if(scenario==='long')x.tick(30000);
  x.enter();if(scenario==='second')x.game.sync(structuredClone(x.next));
  x.arrive();assert.equal(x.hint(),null,scenario);assert.equal(x.calls.length,1);
 }
 for(const [drop,patch] of [[item,{count:1}],[item,{item:353}],[item,{kind:1}],[core,{variant:0}],
  [core,{resource:1}],[item,{generation:0}],[item,{cell:[10,11]}]]){
  const x=fixture(drop);await x.request();x.enter();x.arrive(patch);
  assert.match(x.hint().text,/过期/);x.arrive();assert.ok(!x.hint().candidate);
  x.click();assert.equal(x.game.selectedDrop,null);assert.equal(x.calls.length,1);
 }
 for(const scenario of ['replaced','removed','pickup','changed','expired','locked','missing','cancel','new-stream','new-entry']){
  const x=fixture();await x.request();x.enter();x.arrive();const candidate=x.hint().candidate;
  if(scenario==='replaced')x.arrive({generation:3});
  if(scenario==='removed'||scenario==='pickup'){x.event(scenario==='removed'?'drop_removed':'pickup',{drop_id:0});x.arrive()}
  if(scenario==='changed')candidate.generation++;
  if(scenario==='expired'){x.tick(15001);assert.match(x.hudButton('drop-recovery').textContent,/过期/);x.tick(5000);assert.equal(x.hint(),null);assert.equal(x.$('drop-cancel').disabled,true)}
  if(scenario==='locked')x.next.inventory_operation={status:'unconfirmed'};
  if(scenario==='missing')delete x.next.drops[0];
  if(scenario==='cancel'){const before=x.game.generation;x.$('drop-cancel').onclick();assert.equal(x.game.generation,before)}
  if(scenario==='new-stream')x.live.generation++;
  if(scenario==='new-entry')x.live.entryGeneration++;
  assert.equal(x.game.reselectDrop(candidate),false,scenario);assert.equal(x.game.selectedDrop,null);
  assert.equal(x.calls.length,1);
 }
 // HTTP can be later than the re-entry. No hint on unknown outcomes or wrong echo.
 for(const reply of ['yes','no','error','stale']){
  const x=fixture();let finish;
  x.live.post=()=>new Promise((resolve,reject)=>{finish=()=>reply==='error'?reject(Error('loss')):resolve({resyncing:reply!=='no',epoch:reply==='stale'?11:12})});
  const request=x.request();x.enter();x.arrive();assert.equal(x.hint(),null);
  finish();await request;
  assert.equal(!!x.hint()?.candidate,reply==='yes',reply);assert.equal(x.game.selectedDrop,null);
 }
 // In direct mode only the new, visibly matching observation may be
 // requested. Never carry an economic request across the resync boundary.
 for(const drop of [item,core])for(const race of ['none','flight','resync','moving','unknown','replace','disabled','mode','entry','prior-error']){
  const x=fixture(drop);x.$('direct-scene').checked=true;
  x.$('drop-pickup').click=()=>x.request();
  await x.request();x.enter();x.tick(2500);x.click();
  assert.equal(x.calls.length,1);
  x.arrive();
  assert.equal(x.hudButton('drop-reselect').textContent,'拾取当前掉落');
  assert.equal(x.calls.length,1);
  if(race==='flight')x.game.attackFlight={};
  if(race==='resync')x.live.motion.get(0).position_requires_resync=true;
  if(race==='moving')x.live.movingPost={};
  if(race==='unknown')x.next.pet_operation={status:'unknown'};
  if(race==='replace')x.next.drops[0]={...x.next.drops[0],generation:3};
  if(race==='disabled')x.$('drop-list').disabled=true;
  if(race==='mode')x.$('direct-scene').checked=false;
  if(race==='entry')x.live.entryGeneration++;
  if(race==='prior-error')x.next.inventory_operation={status:'confirmed',recovery_required:true};
  x.click();
  if(race!=='none'){assert.equal(x.calls.length,1,race);continue}
  x.click();
  assert.equal(x.calls.length,2);
  assert.equal(x.calls[1].path,drop.kind?'/api/core/pickup':'/api/pickup');
  assert.equal(x.calls[1].data.epoch,13);
  assert.deepEqual(x.calls[1].data.expected,{...drop,generation:2});
 }
 // Only a matching owner hit resets this timer. It is strictly a visual cue.
 const x=fixture(),target='4:1',warning=()=>x.hudButton('battle-no-hit').textContent;
 x.original.entities[target]={kind:4,key:target,id:1,resource:197,entry_generation:1,hp:40,max_hp:40,status:0,cell:[12,10]};
 x.game.chooseMonster(target);x.event('attack_requested',{actor:3,target});
 x.tick(7999);assert.equal(warning(),'');
 x.event('combat',{source:'0:22',target,damage:12});x.event('combat',{source:'3:22',target,damage:0});
 x.tick(1);assert.match(warning(),/停攻.*靠近/);
 x.event('combat',{source:'3:22',target,damage:1});assert.equal(warning(),'');
 x.sim.player.route=[{}];x.tick(9000);assert.equal(warning(),'');
 x.sim.player.route=[];x.tick(1);assert.match(warning(),/未见命中/);
 x.event('attack_stopped');x.tick(9000);assert.equal(warning(),'');assert.equal(x.calls.length,0);
 console.log('Ground re-entry: one manual reselect, exact item/core, phase and receipt races, expiry, no-hit reminder. Synthetic only.');
})().catch(error=>{console.error(error);process.exitCode=1});
