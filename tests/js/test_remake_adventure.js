const {test}=require('node:test');
const assert=require('node:assert/strict');
const {castFields,advice}=require('../../web/remake-adventure.js');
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
  ['[::1]','18801',true],['[::1]','18802',true],['[::1]','18804',true],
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
