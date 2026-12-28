'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {next,task}=require('../../web/src/ui/guide.js');

function pet(kind,patch={}){
 return {kind,place:'pocket',slot:kind===2?0:1,level:kind===2?1:3,hp:20,id:String(kind),...patch};
}
function world(){
 return {map:'057',player:{level:1},game:{grants:{},quests:{rows:[]},
  pets:{list:[],near:true,mix_skill:0,names:{2:'黑球球',85:'蹦蹦兔'},revive_cost:30,
   dex:{recipes:[{main:2,sub:85,main_level:1,sub_level:3}]}}}};
}
function supplied(){
 const w=world(),g=w.game;
 g.grants={gold:true,equipment:true,supplies:true,pet:true};g.weapon=5911;g.armor=5905;
 return w;
}
test('ordinary starter, re-entry and early grant in either order never offer a completed grant',()=>{
 const w=world(),g=w.game;
 assert.equal(next(w).step,'gold');
 g.grants.gold=true;
 assert.match(next(w).hint,/领取装备和药水/);
 g.grants.equipment=true;
 assert.equal(next(w).control,'grant-supplies');
 g.grants.supplies=true;
 assert.equal(next(w).step,'equip');
 g.weapon=5911;g.armor=5905;
 assert.equal(next(w).step,'adopt');
 g.pets.granted=true;g.pets.list=[pet(85)];
 assert.match(next(w).hint,/蹦蹦兔.*出战/);
 g.pets.list[0].place='team';
 assert.match(next(w).hint,/前往 003.*黑球球/);
 assert.deepEqual(next(w),next(JSON.parse(JSON.stringify(w))));
 const other=supplied();
 other.game.pets.list=[pet(2,{place:'team'})];
 assert.match(next(other).hint,/蹦蹦兔/);
});
test('only the owner sees the next pickup, fallen core shows cost and actual scroll availability',()=>{
 const w=supplied();
 w.map='003';w.game.pets.list=[pet(2,{place:'team'})];
 w.drops=[{mine:false,kind:100085,name:'蹦蹦兔核心'}];
 assert.equal(next(w).step,'hunt');
 w.game.pets.pity={2:9,85:4};
 assert.match(next(w).hint,/蹦蹦兔.*连续未掉 4 次/);
 w.game.pets.pity={2:9,85:0};
 assert.doesNotMatch(next(w).hint,/未掉/);
 w.game.pets.pity={85:14};
 w.drops[0].mine=true;
 assert.equal(next(w).step,'pickup');
 assert.doesNotMatch(next(w).hint,/未掉/);
 w.game.pets.list.push(pet(85,{hp:0}));w.game.pets.near=false;
 assert.equal(next(w).step,'revive');
 assert.match(next(w).hint,/30 GP/);
 assert.doesNotMatch(next(w).hint,/复活卷/);
 w.game.bag=[{kind:434,qty:1}];
 assert.match(next(w).hint,/复活卷/);
 assert.doesNotMatch(next(w).hint,/回城卷轴/);
 w.game.bag=[{kind:431,qty:1}];
 assert.match(next(w).hint,/回城卷轴.*回城/);
 assert.doesNotMatch(next(w).hint,/复活卷/);
 assert.equal(next(w).control,'pet-approach');
 w.map='057';
 assert.doesNotMatch(next(w).hint,/回城卷轴/);
 w.game.pets.near=true;
 assert.equal(next(w).control,'pet-revive');
 assert.match(next(w).hint,/选中口袋2.*蹦蹦兔.*复活 30 GP/);
});
test('a legitimate duplicate can be used, honor gear, place, discovery, direction and failure state',()=>{
 const w=supplied(),book=w.game.pets;
 book.list=[pet(2,{hp:0,id:'old'}),pet(2,{place:'team'}),pet(85,{place:'vault'})];
 assert.equal(next(w).step,'retrieve');
 assert.equal(next(w).window,'bag');assert.equal(next(w).control,'storage-open');
 assert.match(next(w).hint,/仓库管理员/);
 book.list[2].place='pocket';book.list[2].gear={kind:1330};
 assert.equal(next(w).step,'belt');
 delete book.list[2].gear;
 book.near=false;
 assert.equal(next(w).step,'home');
 book.near=true;
 assert.equal(next(w).step,'recall');
 book.list[1].place='pocket';
 assert.equal(next(w).step,'preview');
 const recipe={main:'2',sub:'85',cost:101,chance:79,rate_bp:7900,allowed:true,misses:1};
 book.previews=[{...recipe,main:'85',sub:'2',cost:240},recipe];
 assert.match(next(w).hint,/此前失败 1 次.*主.*黑球球.*副.*蹦蹦兔.*101 GP.*79%/);
 recipe.allowed=false;recipe.reason='金币不足';
 assert.match(next(w).hint,/金币不足/);
 book.dex.recipes=[];
 assert.equal(next(w).step,'discover');
 book.mix_skill=1;
 assert.equal(next(w).step,'daily');
});
test('actual unfinished task wins after relog, completed tasks and unrelated maps are excluded',()=>{
 const w=world();
 w.game.pets.mix_skill=1;
 w.game.quests.rows=[{state:2,title:'完成',map:'057',allowed:true},{state:0,title:'新',map:'057',allowed:true},
  {state:1,title:'继续',map:'003',npc:'德比'}];
 assert.match(next(w).hint,/继续.*003/);
 assert.equal(task(w,'057').title,'新');
 assert.equal(task(w,'003').state,1);
 assert.equal(task(w,'087'),undefined);
});
test('guided selection only targets the closest live missing starter, no command or fallback',()=>{
 const {chooseStarter}=require('../../web/src/ui/guide.js');
 const {RemakeGame}=require('../../web/src/gameplay/panel.js');
 const w=supplied(),calls=[];
 w.player.cell=[4,5];w.map='003';
 w.game.pets.list=[pet(2,{place:'team'})];
 w.monsters=[{id:'other',kind:2,cell:[4,5],hp:20},{id:'dead',kind:85,cell:[4,5],hp:0},
  {id:'far',kind:85,cell:[25,16],hp:20},{id:'near',kind:85,cell:[6,7],hp:20}];
 const game={w,net:{connected:true},closestEnemy:RemakeGame.prototype.closestEnemy,
  click:(...args)=>calls.push(args)};
 assert.equal(game.closestEnemy().id,'other');
 chooseStarter(game,2);
 chooseStarter(game,85);
 assert.deepEqual(calls,[[{id:'near',action:'attack'},true]]);
 game.net.connected=false;chooseStarter(game,85);
 game.net.connected=true;
 w.map='057';chooseStarter(game,85);
 w.map='003';w.drops=[{mine:true,kind:100085,name:'蹦蹦兔核心'}];chooseStarter(game,85);
 w.drops=[];w.monsters.length=2;chooseStarter(game,85);
 assert.equal(calls.length,1);
});
