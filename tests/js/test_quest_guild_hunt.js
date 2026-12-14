'use strict';
const assert=require('node:assert/strict');
const test=require('node:test');
const hunt=require('../../web/quest-guild-hunt.js');
const menuText='哇，你很幸运的，我们为新人准备了一些东西，但是，是什么呢？你想拥有它们吗？';
const accept='OK。马吉利塔的一个暴发户想用怪物的皮制作地毯。但是他需要的是一种特殊怪物的皮——拳击兔的皮。所以你的任务是到彼斯克罗猎杀拳击兔收集10张拳击兔的皮。祝你好运。';
const row=(id,text)=>({id,text,text_encoding_valid:true});
test('only the exact first-stage follow-up menu and Lv15+ qualify',()=>{
 const d={resource:250,text:menuText,text_encoding_valid:true,items:[row(0,menuText),row(62,'想啊')],options:[row(62,'想啊')]};
 assert.ok(hunt.menu(d));assert.equal(hunt.profile.accept,62);assert.equal(hunt.profile.submit,72);
 assert.ok(!hunt.menu({...d,options:[row(72,'是的')]}));
 assert.ok(!hunt.menu({...d,text:'其他任务'}));
 const expected={quests:{138:2},hero:{level:15}};
 assert.ok(hunt.eligible('accept',expected));assert.ok(!hunt.eligible('submit',expected));
 assert.ok(!hunt.eligible('accept',{...expected,hero:{level:14}}));
 assert.ok(!hunt.eligible('accept',{...expected,quests:{138:2,139:1}}));
});
test('acceptance requires actual A7 and matching applied 139 log',()=>{
 const op={quest:139,npc:3,action:'accept',status:'confirmed',write_started:true,observed:{
  quest:{quest:139,state:1},dialog:{npc:3,text:accept,text_encoding_valid:true,items:[row(0,accept)]}}};
 assert.ok(hunt.receipt(op));
 for(const patch of [{quest:null},{quest:{quest:138,state:1}},{dialog:null},{dialog:{...op.observed.dialog,npc:4}}]){
  assert.ok(!hunt.receipt({...op,observed:{...op.observed,...patch}}));
 }
 assert.ok(!hunt.receipt({...op,write_started:false}));
 assert.ok(!hunt.receipt({...op,action:'submit'}));
});
test('progress counts only actual pocket 4418 and never infers completion',()=>{
 const w={quests_snapshot_complete:true,quests:{138:2,139:1},player:{level:15},
  drops:{1:{item:4418,count:8}},inventory:{pocket:{0:{item:4417,count:1},1:{item:4418,count:4,
   option:0,option_level:0,duration:0,synergy:0,synergy_level:0}}}};
 assert.match(hunt.progress(w,true),/4 \/ 10.*彼斯克罗.*18 级拳击兔/);
 assert.match(hunt.progress(w,false),/等待背包/);
 w.inventory.pocket[2]={item:4418,count:6};
 assert.match(hunt.progress(w,true,true),/10 \/ 10.*暂未开放交付/);
 assert.doesNotMatch(hunt.progress(w,true),/已完成/);
 delete w.inventory.pocket[1];assert.match(hunt.progress(w,true),/6 \/ 10/);
 w.quests['139']=2;assert.match(hunt.progress(w,true),/已完成/);
 w.quests_snapshot_complete=false;assert.equal(hunt.progress(w,true),'');
});
