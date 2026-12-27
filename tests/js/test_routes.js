'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {Adventure,routeIndex,routeStep}=require('../../web/src/gameplay/adventure.js');
const {zones}=require('../../server/internal/maps/atlas.json');
const maps=Object.entries(zones).map(([map,{walk,label}])=>({map,walk,label}));

// Derive distance to the destination independently of the server's BFS.
const stations=maps.filter(z=>z.map===z.walk).map(z=>z.map);
const distance=new Map(stations.map(s=>[s,new Map(stations.map(t=>[t,s===t?0:zones[s].travel.includes(t)?1:Infinity]))]));
for(const k of stations)for(const s of stations)for(const t of stations){
 const row=distance.get(s);
 row.set(t,Math.min(row.get(t),row.get(k)+distance.get(k).get(t)));
}
function world(map){
 const w={map,maps};
 const rides=zones[map].travel;
 if(!rides)return w;
 w.travel={near:true,cell:zones[map].stop.cell,cost:map==='057'?40:0,destinations:rides.map(map=>({map}))};
 w.transfers={};
 for(const t of stations){
  if(t===map)continue;
  const leg=rides.find(r=>distance.get(r).get(t)+1===distance.get(map).get(t));
  assert.ok(leg);
  (w.transfers[leg]??=[]).push(t);
 }
 return w;
}

test('all map pairs select free walks first or one real next station',()=>{
 assert.equal(maps.length,81);
 for(const z of maps){
  const w=world(z.map),index=routeIndex(w);
  for(const t of maps){
   const step=routeStep(w,index,t.map);
   if(z.map===t.map)assert.equal(step.type,'here');
   else if(z.walk===t.walk||z.map!==z.walk){
    assert.equal(step.type,'walk');
    assert.equal(step.to,z.walk===t.walk?t.map:z.walk);
   }else{
    assert.equal(step.type,'ride');
    assert.ok(zones[z.map].travel.includes(step.to));
    assert.equal(distance.get(step.to).get(t.walk)+1,distance.get(z.map).get(t.walk));
   }
  }
 }
});

test('quest 815 from 003 needs a walk, explicit 40 GP and free ride confirmations, then an NPC click',()=>{
 const sent=[];
 const adventure=Object.create(Adventure.prototype);
 let talked=false;
 const game={npcs:{authorized:()=>talked},world:{move:(...args)=>sent.push(args)},approach:q=>sent.push(['approach',q.cell]),net:{game:(...args)=>sent.push(args)}};
 Object.assign(adventure,{game,to:{},destination:{},ui:{el:()=>({scrollIntoView(){}})},paint(){}});
 const arrive=map=>{talked=false;game.w=world(map);adventure.index=routeIndex(game.w);adventure.to.value=''};
 const quest={map:'247',cell:[106,121]};
 const guide=()=>adventure.guideTo(quest.map,quest);
 arrive('003');guide();
 assert.deepEqual(sent.splice(0),[['navigate',{destination:'057'}]]);
 arrive('057');
 game.w.travel.near=false;
 guide();adventure.depart();
 assert.deepEqual(sent.splice(0),[['approach',game.w.travel.cell]]);
 game.w.travel.near=true;guide();guide();
 assert.equal(adventure.to.value,'244');
 assert.equal(sent.length,0);
 adventure.depart();assert.equal(sent.length,0);
 talked=true;adventure.depart();
 assert.deepEqual(sent.splice(0),[['travel',{target:'244',price:'40'}]]);
 arrive('244');guide();
 assert.equal(sent.length,0);
 assert.equal(adventure.to.value,'247');
 adventure.depart();assert.equal(sent.length,0);
 talked=true;adventure.depart();
 assert.deepEqual(sent.splice(0),[['travel',{target:'247',price:'0'}]]);
 arrive('247');guide();
 assert.deepEqual(sent.splice(0),[['approach',quest.cell]]);
});

test('missing and stale routes do not select an unrelated ride or charge a fare',()=>{
 const w=world('057');
 w.transfers={'247':['247']};
 const index=routeIndex(w);
 for(const target of ['247','999',''])assert.equal(routeStep(w,index,target).type,'blocked');
 Adventure.prototype.depart.call({game:{w,npcs:{authorized:()=>true},net:{game:()=>assert.fail('stale destination')}},to:{value:'247'}});
 assert.equal(routeStep(w,index,'035').type,'walk');
});

test('zone entry preserves selected destination without initiating another leg',t=>{
 const previous=global.Option;
 t.after(()=>{if(previous)global.Option=previous;else delete global.Option});
 global.Option=class {constructor(text,value){Object.assign(this,{text,value,dataset:{}})}};
 const select=()=>({value:'',options:[],replaceChildren(...children){this.options=children;this.value=children[0]?.value??''},add(option){this.options.push(option)}});
 const adventure=Object.create(Adventure.prototype);
 Object.assign(adventure,{ui:{el:()=>({}),set(){}},skill:select(),quest:select(),quick:select(),to:select(),destination:select(),assist:{sync(){},clear(){}}});
 const enter=map=>{
  const w=world(map);
  w.game={grants:{},skills:{rows:[]},quests:{rows:[{id:815,title:'万家灯火',map:'247',category:'challenge',state:0}]}};
  adventure.sync(w);
 };
 enter('057');
 assert.equal(adventure.destination.options.length,81);
 adventure.destination.value='247';adventure.quest.value='815';
 adventure.remember();adventure.clear(true);
 enter('244');
 assert.equal(adventure.destination.value,'247');
 assert.equal(adventure.quest.value,'815');
 const index=adventure.index;
 enter('244');
 assert.equal(adventure.index,index);
 adventure.clear(false);
 enter('057');
 assert.equal(adventure.destination.value,'057');
});
test('ride cancellation only clears unsubmitted drafts, pending receipts stay intact',()=>{
 const game={w:world('057'),npcs:{authorized:()=>true},net:{game(){assert.fail('no travel write')}}};
 const adventure=Object.create(Adventure.prototype),nodes=new Map();
 const el=id=>{if(!nodes.has(id))nodes.set(id,{});return nodes.get(id)};
 Object.assign(adventure,{game,to:{value:'244'},destination:{value:'247'},index:routeIndex(game.w),
  ui:{el,set:(n,v)=>n.textContent=v},paint(){this.paintTravel(game.w.travel,!!game.net.gameOp?.id)}});
 adventure.paint();
 assert.equal(el('travel-submit').disabled,false);
 assert.match(el('travel-submit').textContent,/244.*40 GP/);
 const op=game.net.gameOp={id:'receipt'};
 adventure.cancelTravel();
 adventure.depart();
 assert.equal(adventure.to.value,'244');
 assert.equal(op.id,'receipt');
 op.id=null;
 adventure.cancelTravel();
 assert.equal(adventure.to.value,'');
 assert.equal(adventure.destination.value,'247');
 assert.equal(el('travel-submit').disabled,true);
 assert.equal(el('travel-cancel').disabled,true);
 adventure.depart();
});
