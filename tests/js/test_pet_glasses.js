'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {RemakePets,glassesLeft,glassesTime,gearNote,signature}=require('../../web/src/gameplay/pets.js');

function sample(){
 const ui=Object.create(RemakePets.prototype),calls=[],nodes={};
 const pet={id:'pet',kind:53,hp:20,mp:16,level:5,origin:'合成',place:'pocket',slot:1,bound:true,protected:true};
 const a={id:'fresh',kind:3306,slot:5,qty:1};
 const b={id:'used',kind:3306,slot:1,qty:1,bound:true,worn_ms:7_200_000};
 const bag=[a,b,{id:'belt',kind:1330,qty:1,slot:3}];
 ui.cards=[];ui.slot={validity:{},value:''};
 ui.glasses={value:'',options:[],replaceChildren(...rows){this.options=rows}};
 ui.list={value:pet.id};ui.main={value:''};ui.sub={value:''};
 ui.data={names:{53:'宠物'},list:[pet],dex:{recipes:[]}};
 ui.game={net:{game:(...args)=>calls.push(args)},npcs:{authorized:()=>false},enemy:()=>null,
  w:{map:'003',player:{gold:'0'},game:{bag}},world:{canvas:{dataset:{}}}};
 ui.ui={make:(_,id,textContent)=>({id,textContent,dataset:{}}),
  set:(node,text)=>node.textContent=text,el:key=>nodes[key]??={setAttribute(){}}};
 ui.syncGlasses(bag);
 return {ui,calls,pet,a,b,bag,nodes};
}

test('duration uses server milliseconds, no client countdown, one second still shows until expiry',()=>{
 const item={kind:3306};
 assert.equal(glassesLeft(item),54_000_000);
 assert.equal(glassesTime(item),'15:00:00');
 assert.equal(glassesTime({...item,worn_ms:3_660_000}),'13:59:00');
 assert.equal(glassesTime({...item,worn_ms:53_999_000}),'00:00:01');
 assert.equal(glassesTime({...item,worn_ms:53_999_999}),'1 毫秒');
 assert.equal(glassesTime({...item,worn_ms:54_000_000}),'00:00:00');
 for(const bad of [{kind:1330},{...item,worn_ms:-1},{...item,worn_ms:'1'}])assert.equal(glassesLeft(bad),null);
});

test('two glasses are selected by ID, ordered by current bag slot, and never silently substituted',()=>{
 const {ui,calls,a,b,bag}=sample();
 assert.deepEqual(ui.glasses.options.map(o=>o.value),['','used','fresh']);
 assert.match(ui.glasses.options[1].textContent,/格 2 · 13:00:00 · 绑定/);
 ui.act('glasses');assert.deepEqual(calls,[]);
 ui.glasses.value=b.id;
 [a.slot,b.slot]=[b.slot,a.slot];ui.syncGlasses(bag);
 assert.equal(ui.glasses.value,b.id);
 ui.act('glasses');assert.deepEqual(calls,[['pet_glasses',{target:'pet',other:'used'}]]);
 b.id='replacement';
 ui.act('glasses');ui.syncGlasses(bag);ui.act('glasses');
 assert.equal(ui.glasses.value,'');assert.equal(calls.length,1);
});

test('only a living pocket synthesis with a free slot can equip, even on direct activation',()=>{
 for(const patch of [{place:'vault'},{place:'team'},{hp:0},{petrified:true},{gear:{kind:1330}},
   {gear:{kind:3306}},{origin:'初宠'},{origin:'核心'},{origin:''}]){
  const {ui,pet,calls,nodes}=sample();ui.glasses.value='fresh';Object.assign(pet,patch);
  ui.paint();assert.equal(nodes['pet-glasses'].disabled,true);
  ui.act('glasses');assert.deepEqual(calls,[]);
 }
 for(const patch of [{kind:1330},{qty:2},{worn_ms:-1},{worn_ms:54_000_000}]){
  const {ui,a,calls}=sample();ui.glasses.value=a.id;Object.assign(a,patch);
  ui.act('glasses');assert.deepEqual(calls,[]);
 }
});

test('wear and binding read back separately from pet protection, with unequip available in combat',()=>{
 const {ui,pet,a,bag,nodes,calls}=sample();
 bag.splice(1,1);ui.syncGlasses([]);ui.syncGlasses(bag);ui.paint();
 assert.equal(ui.glasses.value,a.id);assert.equal(nodes['pet-glasses'].disabled,false);
 pet.gear={...a,slot:-1,worn_ms:60_000};bag.shift();ui.syncGlasses(bag);ui.paint();
 assert.match(nodes['pet-vitals'].textContent,/准确 \+7 · 剩余 14:59:00 · 宠物绑定 · 已保护/);
 assert.match(nodes['pet-gear-note'].textContent,/护镜未绑定\n计时暂停/);
 assert.equal(nodes['pet-equip'].disabled,true);
 assert.equal(nodes['pet-glasses'].disabled,true);
 pet.place='team';ui.paint();
 assert.match(nodes['pet-gear-note'].textContent,/正在计时/);
 assert.equal(nodes['pet-unequip'].disabled,false);
 assert.equal(ui.gear(pet).short,'准 +7\n14:59:00');
 ui.act('unequip');
 assert.deepEqual(calls,[['pet_unequip',{target:pet.id}]]);
 pet.hp=0;assert.match(gearNote(pet),/计时暂停/);
});

test('legacy belt still works on deployed starters and any equipment blocks a stale synthesis',()=>{
 const {ui,pet,nodes,calls}=sample();
 Object.assign(pet,{origin:'初宠',place:'team',protected:false});
 ui.paint();assert.equal(nodes['pet-equip'].disabled,false);
 ui.act('equip');
 pet.gear={id:'belt',kind:1330};ui.paint();
 assert.match(nodes['pet-vitals'].textContent,/宠物腰带 \+3 力量/);
 assert.equal(nodes['pet-unequip'].textContent,'卸腰带');
 ui.act('unequip');
 assert.deepEqual(calls,[['pet_equip',{target:'pet'}],['pet_unequip',{target:'pet'}]]);
 for(const kind of [1330,3306]){
  pet.gear.kind=kind;
  assert.equal(signature({...ui.data,near:true},{allowed:true,main:'pet',sub:'other'},1),null);
 }
});
