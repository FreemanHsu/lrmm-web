'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {choices,classic,restore,assign,activate,numberKey}=require('../../web/src/ui/shortcuts.js');
function fixture(){
 const calls=[];
 const rows=Array.from({length:30},(_,i)=>({key:'spell'+i,name:'技能 '+i,level:i%2,mp:i}));
 const w={player:{stats:{hp:20,mp:50}},game:{max_hp:50,max_mp:50,skills:{rows},
  economy:{items:{}},bag:[{id:'late',kind:8344,slot:4,qty:2},{id:'first',kind:8344,slot:2,qty:1}]}};
 const game={w,net:{connected:true,state:{ready:true,world:w},game:(...args)=>calls.push(args)},
  adventure:{assist:{manual(){}},cast:s=>calls.push(s.key)},pets:{selected:()=>null}};
 return {game,calls,options:choices(w)};
}
test('restore a validated character layout; swap an occupied slot without duplicating commands',()=>{
 const {options}=fixture(),base=classic(options);
 assert.equal(base.length,20);
 assert.equal(base[8],'skill/spell8');
 assert.equal(base[17],'skill/spell17');
 const swapped=assign(base,0,base[12]);
 assert.equal(swapped[12],base[0]);
 const changed=assign(assign(swapped,1,'use/8344'),5,'');
 assert.equal(changed[5],'');
 assert.equal(changed[1],'use/8344');
 assert.deepEqual(restore(changed,options),changed);
 const legacy=changed.slice(0,18);
 assert.deepEqual(restore(legacy,options),[...legacy.slice(0,9),'',...legacy.slice(9),'']);
 assert.deepEqual(restore([...legacy.slice(0,17),'unknown'],options),base);
 for(const broken of [null,{},[],[...changed,''],[...base.slice(1),base[1]],[...base.slice(1),'unknown']])
  assert.deepEqual(restore(broken,options),base);
});
test('resolve potion stacks in slot order and reject missing, full or pending uses',()=>{
 const {game,calls,options}=fixture();
 const hp=options.get('use/8344');
 assert.equal(hp.qty,3);
 assert.equal(activate(game,hp),'');
 assert.deepEqual(calls,[['use',{target:'first'}]]);
 game.net.gameOp={id:'waiting'};
 assert.match(activate(game,hp),/等待确认/);
 game.net.gameOp={};
 game.w.player.stats.hp=50;
 assert.match(activate(game,hp),/已满/);
 assert.match(activate(game,options.get('use/4339')),/补给/);
 assert.match(activate(game,options.get('pet/mp')),/存活/);
 assert.equal(calls.length,1);
});
test('new medicine hotkeys choose only explicit fighters and keep an empty kind bound across login',()=>{
 const {game,calls}=fixture(),g=game.w.game;
 g.economy.items[4368]={name:'小红',medicine:{stat:'hp',amount:60,delay_ms:315}};
 g.economy.items[8115]={name:'石化复活卷'};
 g.pets={list:[{id:'owl',slot:1,place:'team',hp:5}]};
 game.economy={now:()=>100,chooseMedicine:id=>{calls.push(['choose',id]);return ''},useItem:(...args)=>calls.push(args)};
 const empty=choices(game.w),keys=assign(classic(empty),0,'use/4368');
 assert.deepEqual(restore(keys,empty),keys);
 assert.match(activate(game,empty.get(keys[0])),/补给/);
 assert.equal(empty.has('use/8115'),false);
 g.bag.push({kind:4368,id:'later',slot:15,qty:4},{kind:4368,id:'now',slot:6,qty:3});
 const choice=choices(game.w).get(keys[0]);
 assert.match(choice.detail,/4368.*HP \+60.*×7/);
 game.field={mode:'hero'};
 activate(game,choice);
 activate(game,choice,true);
 game.field.mode='all';activate(game,choice);
 game.field.mode='owl';activate(game,choice);
 game.field.group={ids:['owl','hero']};activate(game,choice);
 assert.deepEqual(calls,[['now','hero'],['choose','now'],['choose','now'],['now','owl'],['choose','now']]);
 game.field.group=null;g.pets.list[0].id='replacement';
 assert.match(activate(game,choice),/出战成员/);
 g.economy.medicine_ready={4368:125};assert.match(activate(game,choice,true),/25 毫秒/);
 g.bag.pop();assert.match(activate(game,choice),/背包格/);
 assert.equal(calls.length,5);
});

test('a visible inspection conflicting with a medicine hotkey requires an explicit choice',()=>{
 const {game,calls}=fixture(),g=game.w.game;
 g.economy.items[4368]={name:'强力药水',medicine:{stat:'hp',amount:60,delay_ms:315}};
 g.pets={list:[{id:'first',place:'team',hp:4},{id:'second',place:'team',hp:12}]};
 g.bag.push({kind:4368,id:'dose',slot:2,qty:1});
 const shell={hidden:false},choice=choices(game.w).get('use/4368');
 game.npcs={desk:{all:new Map([['pets',{shell}]])}};
 game.pets={selected:()=>g.pets.list[1]};
 game.economy={now:()=>10,chooseMedicine:id=>calls.push(['choose',id]),useItem:(...v)=>calls.push(v)};
 for(const mode of ['hero','first','second']){
  game.field={mode};activate(game,choice);
 }
 shell.hidden=true;game.field.mode='hero';activate(game,choice);
 assert.deepEqual(calls,[['choose','dose'],['choose','dose'],['dose','second'],['dose','hero']]);
});

test('check learned state, cooldown, connection and target before using the original cast method',()=>{
 const {game,calls,options}=fixture(),choice=options.get('skill/spell1');
 assert.match(activate(game,options.get('skill/spell0')),/未学习/);
 choice.skill.remaining_ms=100;
 assert.match(activate(game,choice),/冷却/);
 choice.skill.remaining_ms=0;choice.skill.enemy=true;
 game.enemy=()=>null;
 assert.match(activate(game,choice),/怪物/);
 game.enemy=()=>({id:'m'});
 activate(game,choice);
 game.net.connected=false;
 assert.match(activate(game,choice),/同步/);
 assert.deepEqual(calls,['spell1']);
});
test('reject keyboard repeats and composition without swallowing normal text editing',()=>{
 const event={target:{},key:'3'};
 assert.equal(numberKey(event),2);
 for(let i=1;i<=10;i++){
  assert.equal(numberKey({...event,key:'F'+i}),i-1);
  assert.equal(numberKey({...event,key:'F'+i,isComposing:true}),-1);
  assert.equal(numberKey({...event,key:'F'+i,metaKey:true}),-1);
 }
 for(const patch of [{isComposing:true},{repeat:true},{altKey:true},{metaKey:true},{ctrlKey:true},
                      {keyCode:229},{key:'0'},{key:'F11'},{key:'F12'},{target:{closest:()=>true}},{defaultPrevented:true}]){
  assert.equal(numberKey({...event,...patch}),-1);
 }
});

test('pet innate shortcuts resolve the current occupant and never fall back to another pet',()=>{
 const {game,calls}=fixture(),p={id:'a',hp:1,mp:10,place:'team',slot:1,innate:{name:'强击术',mp:5,level:1}};
 game.adventure.castInnate=pet=>calls.push(pet.id);
 game.w.game.pets={list:[p]};
 const key='innate/1',choice=choices(game.w).get(key);
 p.effective_mp=4;assert.match(activate(game,choice),/MP/);p.effective_mp=5;
 assert.equal(activate(game,choice),'');
 game.w.game.skills.innate_ms={a:50};
 assert.match(activate(game,choice),/冷却/);
 game.w.game.pets.list=[{...p,id:'b'}];
 assert.match(activate(game,choice),/出战位/);
 assert.equal(activate(game,choices(game.w).get(key)),'');
 assert.deepEqual(calls,['a','b']);
});
