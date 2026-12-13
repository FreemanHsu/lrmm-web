'use strict';
// The production pocket click + roster reducer, with a synthetic DOM and no network.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
class Element {
 constructor(tag='div'){
  this.tagName=tag;this.dataset={};this.children=[];this.handlers={};this.value='';
  this.textContent='';this.classList={toggle(){}};
 }
 set innerHTML(_){throw Error('names are text')}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 after(node){this.next=node}
 addEventListener(type,fn){this.handlers[type]=fn}
 removeEventListener(type){delete this.handlers[type]}
 querySelectorAll(){return this.children}
 setAttribute(key,value){this[key]=value}
 remove(){this.removed=true}
}
const nodes=new Map(),document=new Element(),window={},sent=[];
const $=document.getElementById=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id)};
document.createElement=tag=>new Element(tag);
const monsters={2:{name:'黑球球'},85:{name:'蹦蹦兔'},53:{name:'奶嘴鹰'},208:{name:'变异邦迪'},
 29:{name:'飞天龙'},33:{name:'年兽'},213:{name:'皮皮'},69:{name:'<小魔女>'}};
const context=vm.createContext({document,window,structuredClone,Image:class{},GAMEPLAY_ASSETS:{},
 GAME_CATALOG:{items:{},monsters},Option:Element});
for(const file of ['gameplay-ui','pet-ui'])vm.runInContext(fs.readFileSync(__dirname+'/../../web/'+file+'.js','utf8'),context);
const live={ready:true,epoch:1,generation:2,entryGeneration:3,pending:new Set(),post:path=>sent.push(path)};
const game=window.gameplay=new window.GameplayUI({live},{}),pet=window.petUI=new window.PetUI({live});
const grid=$('pet-pocket-grid'),panel=$('pets-panel');
pet.configurePocketDrag({gate:()=>''});
const care=$('pet-detail').next,hints=care.next;
const text=node=>node.textContent+node.children.map(text).join('\n');
const read=()=>text(hints);
const hidden=()=>{assert.equal(hints.hidden,true);assert.equal(read(),'');assert.equal(hints.signature,null)};
const row=(slot,resource,sex,variant=1)=>({storage:1,slot,resource,sex,variant,generation:slot+1,
 hp:0,level:1,equipment_slots:0,name:'自定义名'});
const world={player:{hp:12,max_hp:12},pet_roster_revision:1,pets_snapshot_complete:true,skills_snapshot_complete:true,
 inventory:{pocket:{},equipment:{}},pickup_pending:{},combat:{},entities:{},drops:{},
 pets:{'1:0':row(0,2,0),'1:19':row(19,85,1)}};
function owner(pets){
 const e={type:'owner_pets',epoch:1,revision:world.pet_roster_revision+1,pets,actors_removed:[],actors_added:[]};
 game.event(e);pet.event(e);
}
function select(slot){grid.children[slot].onclick();grid.handlers.click()}
game.sync(world);pet.sync({world});hidden();
const before=structuredClone(world.pets);
select(19);
assert.match(read(),/仅供参考.*普通合成需异性/);
assert.match(read(),/主槽 0 黑球球（待复活） ＋ 副槽 19 蹦蹦兔（待复活） → 奶嘴鹰 · 异性/);
const reverseClick=read();select(0);assert.equal(read(),reverseClick);
assert.deepEqual(world.pets,before);
for(const [sex,expected] of [[0,'同性'],[undefined,'性别未知'],['1','性别未知'],[2,'性别未知'],[false,'性别未知']]){
 owner({...before,'1:19':row(19,85,sex,0)});
 assert.match(read(),new RegExp('蹦蹦兔 → 奶嘴鹰 · '+expected+'$'));
}
owner({'1:0':row(0,208,0,0),'1:2':row(2,213,0),'1:4':row(4,213,1),'1:18':row(18,29,1,0)});
const button=care.children[1];
assert.equal(button.tagName,'button');
assert.match(read(),/主槽 0 变异邦迪 ＋ 副槽 4 皮皮（待复活） → <小魔女> · 异性.*\n另有 2 组/);
assert.match(read(),/主槽 18 飞天龙 ＋ 副槽 0 变异邦迪 → 年兽 · 异性/);
assert.match(read(),/副槽 2 皮皮（待复活） → <小魔女> · 同性/);
const more=hints.children.at(-1);
assert.equal(more.tagName,'details');more.open=true;pet.paint();
assert.equal(hints.children.at(-1),more);
owner({'1:0':world.pets['1:0'],'1:2':{...row(2,213,1,0),status:1,generation:52}});
assert.equal(button,care.children[1],'partner changes preserve the summon controls');
assert.match(read(),/副槽 2 皮皮（待复活）.*异性/);
assert.doesNotMatch(read(),/飞天龙|副槽 4|另有/);
const current=structuredClone(world.pets);
owner({'1:0':current['1:0'],'1:8':{...current['1:2'],slot:8,generation:53}});
assert.match(read(),/副槽 8 皮皮/);assert.doesNotMatch(read(),/副槽 2/);
owner({'1:0':current['1:0'],'1:1':row(1,208,1),'0:2':{...row(2,213,1),storage:0},
 '1:3':row(4,213,1),'1:5':row(5,'213',1),'1:6':{...row(6,213,1),generation:0},
 '1:7':{...row(7,213,1),storage:2},'1:20':row(20,213,1)});
assert.match(read(),/没有匹配的已知配方/);assert.doesNotMatch(read(),/皮皮/);
game.selectedPet='0:2';pet.paint();hidden();
owner(current);select(0);
panel.hidden=true;pet.closePocketDrag();hidden();
panel.hidden=false;pet.paintPocketDrag();assert.match(read(),/皮皮/);
document.hidden=true;document.handlers.visibilitychange();hidden();
document.hidden=false;document.handlers.visibilitychange();assert.match(read(),/皮皮/);
for(const [object,key,value] of [[live,'ready',false],[live,'epoch',2],[live,'generation',3],
 [live,'entryGeneration',4],[world,'pets_snapshot_complete',false],[game,'world',null]]){
 const old=object[key];object[key]=value;pet.paintPocketDrag();hidden();
 object[key]=old;pet.paintPocketDrag();assert.match(read(),/皮皮/);
}
owner({...current,'1:0':{...current['1:0'],generation:61}});hidden();
select(0);owner({'1:2':current['1:2']});hidden();
// The unit suite also supplies every gate-reviewed direction. Selecting either
// material must preserve the direction even when the sub has a smaller slot.
for(const [main,sub,result] of JSON.parse(process.argv[2]||'[]')){
 for(const id of [main,sub,result])monsters[id]={name:'物种'+id};
 owner({'1:17':row(17,main,0,0),'1:3':row(3,sub,1,0)});
 for(const slot of [17,3]){
  select(slot);
  assert.equal(hints.children.length,2);
  assert.equal(hints.children[1].textContent,`主槽 17 物种${main} ＋ 副槽 3 物种${sub} → 物种${result} · 异性`);
 }
}
pet.destroyPocketDrag();assert.equal(hints.removed,true);assert.equal(document.handlers.visibilitychange,undefined);
assert.deepEqual(sent,[]);assert.equal(pet.selection,null);
console.log('Pet recipe hints: sparse slots, directions, sex, revival, roster changes and visibility passed.');
