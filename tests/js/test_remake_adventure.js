const {test}=require('node:test');
const assert=require('node:assert/strict');
const {castFields,advice,skillDetails}=require('../../web/remake-adventure.js');
test('skill details distinguish hero requirements from the current skill rank',()=>{
 const row={description:'单体伤害',level:0,max_level:3,required_level:1,cost:10,mp:15,range:8,cooldown:5.5};
 const initial=skillDetails(row);
 assert.equal(initial.button,'学习 · 10 GP');
 assert.match(initial.detail,/学习需角色 Lv\.1/);
 assert.equal(initial.max,false);
 const next=skillDetails({...row,level:1,required_level:2,cost:20});
 assert.equal(next.button,'升级 · 20 GP');
 assert.match(next.detail,/升级需角色 Lv\.2/);
 const full=skillDetails({...row,level:3,required_level:0,cost:0});
 assert.equal(full.max,true);
 assert.equal(full.button,'已满级');
 assert.equal(full.detail,'单体伤害\n已满级\n15 MP · 8 格 · 冷却 5.5 秒');
 assert.match(skillDetails({...row,range:0}).detail,/· 自身 ·/);
});
test('cast payload targets only selected live actors',()=>{
 const row={key:'bite',enemy:true,pet:true},m={id:'owl'},p={id:'a',hp:2,place:'team'};
 assert.deepEqual(castFields(row,m,p),{key:'bite',target:'owl',other:'a'});
 for(const v of [null,{...p,hp:0},{...p,place:'vault'}])assert.equal(castFields(row,m,v),undefined);
 assert.equal(castFields(row,null,p),undefined);
 assert.deepEqual(castFields({key:'heal'},m,p),{key:'heal'});
});
test('starter guide distinguishes unlocking, wearing, and deployment',()=>{
 const w={game:{grants:{}}};
 assert.match(advice(w),/1000/);
 w.game.grants={gold:true,equipment:true,supplies:true};
 assert.match(advice(w),/穿戴/);
 Object.assign(w.game,{armor:5905,weapon:5911});
 assert.match(advice(w),/初宠/);
 w.game.grants.pet=true;
 assert.match(advice(w),/出战/);
});
test('shared entry opens the remake only on the local game profiles',async()=>{
 const fs=require('node:fs'),vm=require('node:vm');
 const script=fs.readFileSync(require.resolve('../../web/world-player.js'),'utf8');
 for(const [hostname,port,allowed] of [
  ['[::1]','18801',true],['[::1]','18802',true],['[::1]','18804',true],['[::1]','18872',true],
  ['[::1]','18803',false],['[::1]','18800',false],['localhost','18804',false],
 ]){
  let calls=0;
  const main={textContent:''};
  await vm.runInNewContext(script,{
   window:{location:{hostname,port,search:'?mode=remake'},startRemake:()=>calls++},
   URLSearchParams,document:{querySelector:()=>main}
  });
  assert.equal(calls,Number(allowed),hostname+':'+port);
  assert.equal(main.textContent==='',allowed);
 }
});
