'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {Conversations,lines,roster}=require('../../web/src/gameplay/npc.js');

function scene(){
 const shop={map:'057',cell:[100,104],name:'普通道具商人'};
 const storage={map:'057',cell:[73,84],name:'仓库管理员'};
 const first={map:'057',npc:'德比',cell:[163,89],id:1,state:0};
 const guide={map:'057',npc:'修灯人阿澜',cell:[91,110],id:401,state:0};
 const w={map:'057',motion:{moving:false},player:{cell:[91,110]},travel:{cell:[91,110]},
  game:{economy:{shop,storage},quests:{rows:[first,guide]}}};
 const calls=[],game={w,clockOffset:0,net:{connected:true,async npc(...args){calls.push(args);this.contact=null}},
  approach:n=>calls.push(['walk',n.cell]),economy:{}};
 const convo=new Conversations(game),actors=roster(w);
 return {w,game,convo,calls,person:key=>actors.find(a=>a.key===key)};
}
function contact(f,target,branch){
 const {game,convo,person}=f;
 convo.person=person(target);
 convo.owner=target;convo.map=game.w.map;convo.revision=8;
 game.net.contact={target,branch,near:true,revision:8,expires:Date.now()+30000};
}

test('a navigation button only walks, and the blocked warehouse foot has a distinct reachable point',()=>{
 const f=scene(),{convo,game,person}=f;
 convo.locate('shop');convo.locate('storage');
 assert.deepEqual(f.calls,[['walk',[100,105]],['walk',[73,84]]]);
 assert.deepEqual(person('storage').cell,[72,82]);
 assert.equal(game.net.contact,undefined);
 assert.deepEqual(lines(person('shop'),game.w).map(x=>x.branch),['buy','sell','workshop']);
 assert.deepEqual(lines({resource:57},game.w),[]);
 assert.deepEqual(lines(person('pet'),game.w).map(x=>x.key),['pet','travel','quest:401']);
 assert.equal(lines(person('quest:1'),game.w)[0].branch,'intro2');
 game.w.game.quests.rows[0].state=1;
 assert.equal(lines(person('quest:1'),game.w)[0].branch,'quest');
});

test('approach never commits, walking out of range or changing maps retires the selection',()=>{
 const f=scene(),{convo,game,w,calls}=f;
 contact(f,'shop','sell');
 const ok=()=>convo.authorized('shop','sell');
 assert.equal(ok(),true);
 assert.equal(convo.authorized('shop','buy'),false);
 assert.equal(convo.authorized('storage','storage'),false);
 w.motion.moving=true;assert.equal(ok(),false);
 w.motion.moving=false;game.net.contact.near=false;assert.equal(ok(),false);
 w.player.cell=[84,104];convo.sync();assert.equal(calls.length,0);
 w.player.cell=[83,104];convo.sync();assert.equal(convo.owner,null);
 assert.deepEqual(calls,[['close','shop','',8]]);
 contact(f,'storage','storage');w.player.cell=[88,82];convo.sync();assert.equal(convo.owner,'storage');
 w.map='003';convo.sync();assert.equal(convo.owner,null);
 contact(f,'pet','pet');w.player.cell=[91,93];convo.sync();assert.equal(convo.owner,null);
});

test('logout and map changes retire the greeting and buttons capturing an old quote',()=>{
 for(const leave of ['logout','zone']){
  const f=scene(),{convo,w}=f;
  contact(f,'shop','buy');
  convo.text={textContent:'旧猎人，出发前核对格位'};
  convo.options={buttons:['立即出发','取消行程'],replaceChildren(){this.buttons=[]}};
  if(leave==='zone'){w.map='003';convo.sync()}
  else convo.end();
  assert.equal(convo.text.textContent,'');
  assert.deepEqual(convo.options.buttons,[]);
  assert.equal(convo.person,null);
  assert.equal(convo.revision,null);
 }
});

test('an abandoned response cannot authorize a window or revoke a newer contact',async()=>{
 for(const replacement of [true,false]){
  const f=scene(),{convo,game,calls}=f;
  let resolve;
  const answer=new Promise(done=>{resolve=done});
  const close=game.net.npc.bind(game.net);
  game.net.npc=(op,...args)=>op==='open'?answer:close(op,...args);
  const waiting=convo.request('open','shop');
  convo.end();
  game.net.contact={revision:replacement?11:10};
  resolve({revision:10});
  assert.equal(await waiting,false);
  assert.equal(convo.revision,null);
  assert.deepEqual(calls,replacement?[]:[['close','shop','',10]]);
 }
});

test('the synthesis assistant has a separate contact and offers only pet care',()=>{
 const f=scene(),{convo,game,person}=f;
 const actor=person('assistant');
 assert.deepEqual([actor.cell,actor.resource,actor.sprite],[[119,108],28,3]);
 assert.deepEqual(lines(actor,game.w).map(x=>x.branch),['pet']);
 convo.locate('assistant');
 assert.deepEqual(f.calls,[['walk',[119,110]]]);
 assert.equal(convo.authorized('pet','pet'),false);
 contact(f,'assistant','pet');
 assert.equal(convo.authorized('pet','pet'),true);
 assert.equal(convo.authorized('travel','travel'),false);
 game.net.contact.near=false;
 assert.equal(convo.authorized('pet','pet'),false);
 game.w.map='003';
 assert.equal(roster(game.w).some(a=>a.key==='assistant'),false);
});

test('original travel NPCs show only their own directed destinations and require a current bag instance',()=>{
 const {passageOffer}=require('../../web/src/gameplay/npc.js');
 const {w}=scene(),p=w.game.passage={id:229,target:'passage:229',foot:[162,96],point:[162,94],item:170,cost:500,
  choices:[{map:'060',label:'贝赫鲁',choice:2},{map:'014',label:'伊斯拉布湿地',choice:7}]};
 w.player.gold='499';w.game.bag=[];w.game.economy.vault=[{kind:170,qty:1}];
 const actor=roster(w).find(v=>v.key===p.target);
 assert.equal(actor.resource,229);assert.deepEqual(actor.cell,p.foot);
 assert.deepEqual(actor.services[0].point,p.point);
 assert.deepEqual(lines(actor,w).map(d=>d.branch),['to:060','to:014']);
 assert.equal(passageOffer(w,'to:070',1),null);
 const denied=passageOffer(w,'to:014',1);
 assert.equal(denied.order,undefined);assert.match(denied.text,/仓库/);assert.match(denied.text,/还差 1 GP/);
 w.player.gold='500';w.game.bag=[{kind:170,id:'ring',qty:1,slot:2}];
 const quote=passageOffer(w,'to:014',1);
 assert.deepEqual(quote.order,{npc:p.target,target:'014',key:'ring',confirm:true,price:'500'});
 w.game.bag[0].id='new';
 assert.notEqual(passageOffer(w,'to:014',1).stamp,quote.stamp);
 Object.assign(p,{id:300,item:8178,cost:0,target:'passage:300',choices:[{map:'116',label:'希南遗址入口',choice:22}]});
 w.game.bag=[{kind:8178,id:'dead',qty:1,slot:0,expires_at:2},{kind:8178,id:'valid',qty:1,slot:1,expires_at:3}];
 assert.equal(passageOffer(w,'to:116',2).order.key,'valid');
 assert.equal(passageOffer(w,'to:116',3).order,undefined);
 assert.equal(passageOffer(w,'to:117',2),null);
});
