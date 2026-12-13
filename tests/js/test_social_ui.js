'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Node{
 constructor(){this.children=[];this.dataset={}}
 append(node){this.children.push(node)}
 replaceChildren(){this.children=[]}
 contains(node){return node===this||this.children.some(n=>n.contains(node))}
 hasAttribute(){return true}
 get valueAsNumber(){return Number(this.value)}
 find(action){return Object.values(this.dataset).includes(action)?this:this.children.map(n=>n.find(action)).find(Boolean)}
}
function fixture(){
 const nodes={},el=id=>nodes[id]??=new Node();
 const document={getElementById:el,querySelectorAll:()=>[],createElement:()=>new Node()};
 const target={key:'3:9',name:'Other',entry_generation:4,kind:3};
 const window={crypto:require('node:crypto').webcrypto,chatUI:{chat:{contacts:{peers:[{...target,generation:4}]}}}};
 vm.runInNewContext(fs.readFileSync(__dirname+'/../../web/social-ui.js','utf8'),{window});
 const c={epoch:3,phase:'online',generation:11,world:{entities:{'3:9':target},player:{gold:20},inventory:{pocket:{}}},ready:true};
 const base={epoch:3,entry_generation:8,revision:1};
 const trade={...base,allowed:['invite'],mine:{gold:0,items:[]},theirs:{gold:0,items:[]},status:'idle'};
 const party={...base,active:true,members:[],capabilities:{invite:true}};
 const calls=[],post=(path,body)=>new Promise((resolve,reject)=>calls.push({path,body,resolve,reject}));
 const ui=new window.SocialUI({document,getContext:()=>c,post});
 ui.sync({...c,...base,party,player_trade:trade},c.generation);
 const event=(revision,patch={})=>ui.event({type:'player_trade',epoch:3,player_trade:{...trade,peer:target,locked:true,status:'both_ready',allowed:['confirm','cancel'],revision,...patch}});
 const find=action=>el('social-trade').find(action);
 return {ui,c,el,target,calls,event,find,party};
}
(async()=>{
 {
  const {ui,c,target,calls}=fixture();
  c.world.entities[target.key]={...target,entry_generation:5};
  await ui.invite('party',target);await ui.invite('trade',target);assert.equal(calls.length,0);
  c.world.entities[target.key]=target;
  const sent=ui.invite('party',target);ui.invite('party',target);
  assert.equal(calls.length,1);assert.equal(calls[0].body.target.entry_generation,4);
  ui.clear();calls[0].resolve({party:{revision:4}});await sent;
  assert.equal(ui.party,null);assert.equal(c.world.party,undefined);
 }
 {
  const {ui,event,find,calls}=fixture();
  event(3);find('confirm').onclick();const commit=find('commit');
  event(4,{theirs:{gold:5,items:[]}});commit.onclick();
  assert.equal(find('commit'),undefined);assert.equal(calls.length,0);
  event(3);event(5,{entry_generation:7});assert.equal(ui.trade.revision,4);
  find('confirm').onclick();const current=find('commit');current.onclick();current.onclick();
  assert.equal(calls.length,1);assert.equal(calls[0].body.action,'confirm');
  assert.equal(calls[0].body.expected.theirs.gold,5);
  event(6,{status:'confirmed',allowed:['invite'],locked:false});
  calls[0].reject(Error('late'));await new Promise(setImmediate);
  assert.equal(ui.trade.status,'confirmed');assert.equal(ui.uncertain,null);
 }
 {
  const {ui,event,find,calls}=fixture();
  event(2,{status:'open',allowed:['gold','cancel'],max_gold:10});
  find('gold').onclick();assert.equal(calls[0].body.expected_gold,20);
  calls[0].reject(Error('lost'));await new Promise(setImmediate);
  assert.ok(find('gold').disabled);find('gold').onclick();assert.equal(calls.length,1);
  event(3,{status:'unconfirmed',allowed:[]});assert.equal(find('gold'),undefined);
 }
 {
  const {ui,el,calls,party}=fixture();
  const incoming={...party,revision:2,invitation:{name:'Other',id:9},capabilities:{accept:true,decline:true}};
  ui.event({type:'party_state',epoch:3,party:incoming});
  assert.equal(el('social-notice').hidden,false);
  const accept=el('social-party').find('accept');
  ui.event({type:'party_state',epoch:3,party:{...party,revision:3}});
  accept.onclick();assert.equal(calls.length,0);
 }
 console.log('Party and exchange views passed: fresh appearances, revisions, confirmation, unknown, privacy and stale actions');
})().catch(e=>{console.error(e);process.exitCode=1});
