'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
{
 const {caption,entries}=require('../../web/quest-journal.js');
 const pocket={};
 const w={quests_snapshot_complete:true,inventory:{pocket},quests:{145:2,146:1},
   drops:{1:{item:4426,count:20}},player:{experience:'8000'}};
 const log=()=>Object.fromEntries(entries(w.quests,{}).map(r=>[r.id,r.status]));
 const note=id=>caption(id,w.quests[id],w);
 assert.deepEqual(log(),{145:'日志完成 · 待核',146:'进行中 · 待核'});
 for(const id of ['145','146']){
  assert.match(note(id),/暂停交付[\s\S]*叶子.*10年的克拉卡斯果实/);
  assert.match(note(id),/水果箱子 ×0.*10年的克拉卡斯果实 ×0/);
  assert.match(note(id),/8000.*不能/);
  assert.doesNotMatch(note(id),/可交付|已送达|前往|已领取/);
 }
 for(const [slot,item,count] of [[0,4423,1],[1,4424,3],[2,4425,2],[3,4426,1],[79,4426,1]])
  pocket[slot]={slot,item,count};
 assert.match(note('145'),/水果箱子 ×1.*10年的克拉卡斯果实 ×2/);
 pocket[79].slot=80;
 assert.match(note('146'),/背包数量待同步/);
 assert.doesNotMatch(note('145'),/×/);
 w.quests={146:255};
 assert.deepEqual(log(),{146:'状态待核对'});
 assert.match(note('146'),/暂停交付/);
 w.quests={145:2};
 assert.deepEqual(log(),{145:'已完成'});
 assert.doesNotMatch(note('145'),/冲突|果实/);
}
{
 const {caption}=require('../../web/quest-journal.js');
 const pocket={0:{slot:0,item:4361,count:8},1:{slot:1,item:4361,count:2},2:{slot:2,item:4362,count:10}};
 const w={quests_snapshot_complete:true,quests:{165:1,166:1,167:1},inventory:{pocket},
          drops:{1:{item:4362,count:10}}};
 assert.match(caption('165',1,w),/布迈.*沃普/);
 const hint=()=>caption('166',1,w);
 assert.match(hint(),/迷之碎片 10\/10.*神秘碎片 10\/20/);
 assert.match(hint(),/仅一类.*扣/);
 pocket[2].count=20;
 assert.match(hint(),/20\/20/);
 assert.doesNotMatch(hint(),/已完成|可以交付|仅一类/);
 pocket[0].count=1;
 assert.match(hint(),/仅一类/);
 pocket[2].count=1;
 assert.doesNotMatch(hint(),/仅一类/);
 pocket[3]={slot:3,item:4363,count:1};
 assert.match(caption('167',1,w),/友谊的标记 1.*24 小时/);
 pocket[3].slot=4;
 assert.match(hint(),/待同步/);
 w.quests[166]=2;
 assert.doesNotMatch(caption('166',2,w),/待同步|10\/10/);
 w.quests_snapshot_complete=false;
 assert.match(caption('166',2,w),/待核实/);
}
{
 const {entries,caption}=require('../../web/quest-journal.js');
 const teeth={slot:5,item:8423,count:2};
 const w={quests_snapshot_complete:true,quests:{161:1,162:1,163:1},inventory:{pocket:{5:teeth}},
  combat:{events:[{damage:10}]},drops:{1:{item:8423,count:8}}};
 assert.deepEqual(entries({},{163:{name:'猎杀',sheet:true}}),[]);
 assert.match(caption('161',1,w),/购买新手皮甲/);
 assert.match(caption('162',1,w),/狩猎.*合成.*请勿/);
 assert.match(caption('163',1,w),/一枚.*背包.*2 枚/);
 for(const id of ['161','162','163']){
  const read=()=>caption(id,w.quests[id],w);
  const before=read();
  assert.match(before,/最多.*999 枚/);
  assert.match(before,/日志不显示个人击杀数/);
  w.combat.events.push({damage:99});w.drops[2]={item:8423,count:1};
  assert.equal(read(),before);
  assert.equal(caption(id,2,w),'任务状态待核实。');
  w.quests_snapshot_complete=false;assert.equal(read(),'任务状态待核实。');
  w.quests_snapshot_complete=true;w.quests[id]=3;assert.equal(read(),'任务状态待核实。');
  w.quests[id]=2;assert.match(read(),/^日志已结束.*奖励.*另行核对/);
  assert.doesNotMatch(read(),/999|背包|点击|前往/);
  delete w.quests[id];assert.equal(caption(id,1,w),'任务状态待核实。');
 }
 w.quests[163]=1;
 w.inventory.pocket[7]={...teeth,slot:7,count:4};
 assert.match(caption('163',1,w),/背包.*6 枚/);
 w.inventory.pocket[7].slot=5;
 assert.match(caption('163',1,w),/背包数量待同步/);
}
{
 const {entries,caption}=require('../../web/quest-journal.js');
 assert.deepEqual(entries({},{109:{name:'兰克西斯的测试',sheet:true}}),[]);
 for(const [i,label] of ['20 级，标题写 30 级','55 级运动猫','75 级斯凯波','90 级翁克来斯','100 级风特思'].entries()){
  const id=String(109+i),w={quests_snapshot_complete:true,quests:{[id]:1}};
  const text=caption(id,1,w);
  assert.ok(text.includes(label)&&text.includes('暂不开放交付')&&text.includes('奖励随机'));
  assert.equal(text.includes('无法确认会扣哪只'),i===1);
  if(i>1)assert.ok(text.includes('各 '+[1,5,10][i-2]+' 件'));
  assert.equal(text.includes('名称不一致'),i===4);
  w.quests_snapshot_complete=false;
  assert.equal(caption(id,1,w),'任务状态待核实。');
  w.quests_snapshot_complete=true;
  for(const state of [0,'1',true,3,undefined]){
   w.quests[id]=state;
   assert.equal(caption(id,state,w),'任务状态待核实。');
  }
  w.quests[id]=2;
  assert.equal(caption(id,1,w),'任务状态待核实。');
  assert.match(caption(id,2,w),/^已完成。随机奖励需另核/);
 }
}
{
 const {caption}=require('../../web/quest-journal.js');
 const w={quests_snapshot_complete:true,quests:{169:2,170:1},inventory:{pocket:{}}};
 const describe=i=>caption('170',1,w,i);
 [4286,4286,8017,8018,8019,4293].forEach((item,slot)=>w.inventory.pocket[slot]={slot,item,count:slot+1});
 assert.match(describe(0),/龙之炎 ×3.*\n.*\n小玻璃瓶 ×3 · 龙鳞\n大玻璃瓶 ×4 · 龙的宝玉/);
 assert.doesNotMatch(describe(0),/解除诅咒|冲突/);
 for(const [index,expected] of ['龙之炎','暗之魔法书','独角兽之角','天使之翼','昆虫化石','生命之花','鬼魂的宝藏','钢铁之心'].entries()){
  assert.ok(describe(index).includes(expected));
  assert.equal(describe(index).includes('冲突'),index>=6);
 }
 assert.match(describe(6),/魔法棒[\s\S]*混沌的结晶[\s\S]*红金属、机械生命的钥匙/);
 assert.match(describe(7),/钢铁之心 ×6[\s\S]*红金属[\s\S]*机械生命的钥匙[\s\S]*魔法棒、混沌的结晶/);
 w.inventory.pocket[5].slot=7;
 assert.match(describe(7),/钢铁之心 待同步/);
 w.quests_snapshot_complete=false;
 assert.doesNotMatch(describe(0),/玻璃瓶/);
 w.quests_snapshot_complete=true;delete w.quests[169];
 assert.doesNotMatch(describe(0),/玻璃瓶/);
 w.quests={169:2,170:2};
 for(const id of ['169','170'])assert.match(caption(id,2,w),/无需再次交药/);
 console.log('Kelly: eight family menus, disputed results, counts and closed quests passed');
}
global.window={};
{
 const {caption}=require('../../web/quest-journal.js');
 const w={map:'057',quests_snapshot_complete:true,quests:{1:1},inventory:{pocket:{}}};
 const view=()=>caption('1',1,w);
 for(const id of ['1','2'])for(const status of [1,2])
  assert.match(caption(id,status,w),/图示 3000 GP 在本服未启用/);
 assert.doesNotMatch(caption('104',1,w),/3000 GP/);
 const history={quests_snapshot_complete:true,quests:{1:2,2:2}};
 const tree=()=>caption('2',2,history);
 assert.match(tree(),/3000 GP.*\n.*树之诅咒.*未列入.*占卜师/);
 assert.doesNotMatch(tree(),/已经问过|已交接|100，100|背包持有|掉落线索/);
 assert.doesNotMatch(caption('2',1,history),/占卜师/);
 history.quests_snapshot_complete=false;
 assert.doesNotMatch(tree(),/未列入|占卜师/);
 history.quests_snapshot_complete=true;
 for(const status of [1,2,0,127]){
  history.quests[3]=status;
  assert.doesNotMatch(tree(),/未列入|占卜师/);
  assert.equal(tree().includes('可在任务簿查看'),status===1);
 }
 assert.equal(Object.keys(history.quests).length,3);
 delete history.quests[3];
 for(const id of [4,9,12]){
  history.quests[id]=1;
  assert.doesNotMatch(tree(),/未列入|占卜师/);
  delete history.quests[id];
 }
 assert.match(view(),/静默无语.*声音的消失/);
 assert.equal(view().split('马吉利塔北部（003）').length,2);
 assert.match(view(),/声音的起源 · 天使蜜蜂。\n声音的传播 · 刺球。\n声音的消失 · 尖甲虫。/);
 const plain={option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 for(const item of [354,356])w.inventory.pocket[item-354]={...plain,item,count:1,slot:item-354};
 assert.match(view(),/掉落线索 · 马吉利塔北部（003）\n声音的传播 · 刺球。$/);
 w.inventory.pocket[1]={...plain,item:355,count:1,slot:1,duration:88};
 assert.match(view(),/声音的传播 0 \/ 1[\s\S]*刺球/);
 w.inventory.pocket[1].duration=0;
 assert.doesNotMatch(view(),/掉落线索|刺球|尖甲虫|天使蜜蜂/);
}
{
 const {caption}=require('../../web/quest-journal.js');
 const w={map:'017',quests_snapshot_complete:true,quests:{104:1},player:{type:3},
  entities:{},drops:{},inventory:{pocket:{},equipment:{1:{slot:1,item:178,count:1}}}};
 const view=()=>caption('104',w.quests[104],w);
 const pig={key:'4:2',kind:4,id:2,resource:93,hp:120,max_hp:120,status:0,entry_generation:17};
 const necklace={id:5,item:178,count:1,kind:0,generation:2};
 w.entities['4:2']=pig;w.drops[5]=necklace;
 assert.match(view(),/祝福项链 0 \/ 1[\s\S]*奶嘴鹰可见 0 只、飞天猪可见 1 只。地面可见 1 堆/);
 for(const id of [0,1023,1024,8191,8192,65535]){
  const key='4:'+id;
  w.entities={[key]:{...pig,id,key}};
  assert.ok(view().includes('飞天猪可见 '+(id<=8191?1:0)+' 只'),String(id));
 }
 w.entities={};
 for(const edit of [{key:'4:3'},{id:1},{kind:5},{entry_generation:0},{resource:53},{hp:0},{status:1},{status:null},
      {hp:121},{hp:65536,max_hp:65536},{max_hp:0},{max_hp:undefined},{max_hp:65536},{max_hp:120.5}]){
  w.entities['4:2']={...pig,...edit};assert.match(view(),/飞天猪可见 0 只/);
 }
 assert.match(view(),/奶嘴鹰可见 0 只/);
 w.entities['4:2']={...pig,resource:53,entry_generation:18};
 assert.match(view(),/奶嘴鹰可见 1 只、飞天猪可见 0 只/);
 for(const edit of [{id:1},{kind:1},{generation:0},{item:179},{count:0},{count:65536}]){
  w.drops[5]={...necklace,...edit};assert.doesNotMatch(view(),/地面可见/);
 }
 w.drops[5]=necklace;w.map='014';
 assert.match(view(),/东海岸（017）· 奶嘴鹰、飞天猪/);
 assert.doesNotMatch(view(),/可见/);
 w.map='017';w.quests_snapshot_complete=false;assert.doesNotMatch(view(),/掉落线索/);
 w.quests_snapshot_complete=true;w.inventory.pocket[0]={slot:1,item:178,count:1};
 assert.doesNotMatch(view(),/掉落线索/);
 w.inventory.pocket[0].slot=0;assert.doesNotMatch(view(),/掉落线索/);
 w.inventory.pocket={};w.quests[104]=2;assert.doesNotMatch(view(),/掉落线索/);
 w.quests={133:1};assert.doesNotMatch(caption('133',1,w),/掉落线索/);
 w.quests[132]=2;assert.match(caption('133',1,w),/斯芬克思/);
 w.player.type=0;assert.doesNotMatch(caption('133',1,w),/掉落线索/);
 w.quests={1:1};w.inventory.pocket[0]={slot:0,item:355,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
 const missing=caption('1',1,w);
 assert.match(missing,/天使蜜蜂[\s\S]*尖甲虫/);assert.doesNotMatch(missing,/刺球/);
 w.quests={131:1};w.inventory.pocket={};w.player.type=2;
 w.entities['4:2']={...pig,resource:372};w.drops[5]={...necklace,item:4448};
 const crown=()=>caption('131',1,w);
 assert.match(crown(),/象牙海岸（112），另见希南的秘密通道（181）/);
 assert.doesNotMatch(crown(),/可见/);
 for(const zone of ['112','181']){
  w.map=zone;assert.ok(crown().includes('（'+zone+'），另见'));
  assert.match(crown(),/蓝龙可见 1 只。地面可见 1 堆/);
  assert.equal(crown().split('蓝龙可见').length,2);
 }
 w.inventory.pocket[0]={slot:0,item:4448,count:1};
 assert.doesNotMatch(crown(),/掉落线索|可见/);
 w.player.type=3;w.quests={135:1};w.map='036';
 w.entities['4:2']={...pig,resource:268};w.drops[5]={...necklace,item:4416};
 const parts=()=>caption('135',1,w);
 assert.equal(parts().split('双子峡谷（036）').length,2);
 assert.doesNotMatch(parts(),/地面可见/);
 w.inventory.pocket[0]={slot:0,item:4415,count:1};
 assert.match(parts(),/苏夫来克之手 · 苏夫来克可见 1 只/);
 w.inventory.pocket[0].count=2;
 assert.doesNotMatch(parts(),/苏夫来克之手 ·/);assert.match(parts(),/苏夫来克的部品 ·/);
 console.log('Quest drops: matched map, living identity, stack changes and inventory-only totals passed');
}
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'));
vm.runInThisContext(fs.readFileSync(__dirname+'/../../web/live-connection.js','utf8'));
(async()=>{
 const world={player:{nickname:0},quests:{},quests_snapshot_complete:false};
 const ui=Object.create(window.GameplayUI.prototype);let posts=0,notes=0;
 const live=new window.LiveConnection(()=>{},()=>{},()=>{},e=>ui.event(e));
 live.ready=true;live.epoch=7;live.post=()=>posts++;
 Object.assign(ui,{world,v:{live},generation:0,attacks:new Map(),fighting:new Set(),paint(){},note(){notes++},inventoryNote(){}});
 let id=0;const send=(data,stream=live.generation,valid)=>live.event({id:++id,epoch:7,...data},stream,valid);
 const partial={type:'quests_state',quests:{'161':1,'65535':255,'0':0},complete:false};
 await send(partial);assert.deepEqual(world.quests,partial.quests);assert.equal(world.quests_snapshot_complete,false);
 partial.quests['161']=99;assert.equal(world.quests['161'],1,'incoming mutable objects are not retained');
 await send({type:'quests_state',quests:{'162':2},complete:true});assert.deepEqual(world.quests,{'162':2});assert.equal(world.quests_snapshot_complete,true);
 for(const nickname of [65535,1,1,0]){await send({type:'nickname',nickname});assert.equal(world.player.nickname,nickname)}
 const before=JSON.stringify(world);
 for(const quests of [null,[],{'01':1},{'-1':1},{'65536':1},{'__proto__':null,'bad':1},{'161':256},{'161':-1},{'161':true},{'161':1.5}])await send({type:'quests_state',quests,complete:true});
 for(const complete of [null,0,1,'true',undefined])await send({type:'quests_state',quests:{},complete});
 for(const nickname of [-1,65536,1.5,NaN,Infinity,true,null,'1'])await send({type:'nickname',nickname});
 for(const epoch of [6,8,undefined]){await send({type:'quests_state',epoch,quests:{},complete:false});await send({type:'nickname',epoch,nickname:5})}
 for(const data of [{type:'quests_state',quests:{},complete:false},{type:'nickname',nickname:5}]){
  await send(data,live.generation-1);await send(data,live.generation,()=>false);
  live.ready=false;await send(data);live.ready=true;
 }
 assert.equal(JSON.stringify(world),before);assert.equal(posts,0);assert.equal(notes,0,'state projection never announces reward completion');
 await send({type:'phase',phase:'reconnecting'});assert.equal(ui.world,null);
 live.ready=true;live.epoch=8;ui.sync({player:{nickname:9},quests:{},quests_snapshot_complete:false});
 await send({type:'nickname',nickname:8});assert.equal(ui.world.player.nickname,9);
 await send({type:'quests_state',epoch:8,quests:{},complete:true});assert.equal(ui.world.quests_snapshot_complete,true);
 assert.equal(posts,0);
 console.log('Quest/nickname: absolute server projection, complete barrier, strict epoch/stream, malformed isolation, no requests or reward claims passed');
})().catch(e=>{console.error(e);process.exitCode=1});

{
 const {entries,caption}=require('../../web/quest-journal.js');
 const catalog={1:{group:0,name:'开端',sheet:true},104:{group:1,name:'同名',sheet:true},105:{group:1,name:'同名'},106:{group:1,name:'未接'}};
 const rows=entries({1:2,104:1,105:1,65535:255,0:0},catalog);
 assert.deepEqual(rows.map(r=>r.id),['104','105','1','0','65535']);
 assert.deepEqual(rows.map(r=>r.status),['进行中','进行中','已完成','状态待核对','状态待核对']);
 assert.deepEqual(rows.map(r=>r.category),['一般','一般','世界','其他','其他']);
 assert.deepEqual(rows.map(r=>r.sheet),[true,false,true,false,false]);
 assert.equal(rows.at(-1).title,'未收录任务');
 assert.match(caption('106',1),/1000 GP 在本服未启用/);
 assert.match(caption('141',1),/回贝乐/);
 assert.match(caption('141',2),/已完成/);
 assert.match(caption('139',1),/消耗 10 张/);
}

{
 const {caption}=require('../../web/quest-journal.js');
 const bag={};
 const w={player:{type:3,level:29},inventory:{pocket:bag,equipment:{1:{slot:1,item:4411,count:1}}},quests:{132:2,133:1}};
 const add=(slot,item,count)=>bag[slot]={slot,item,count};
 const text=(id,state=1)=>caption(String(id),state,w);
 add(0,4410,4);add(79,4410,2);add(1,4411,1);
 assert.match(text(132),/控制装置固定板 6 \/ 6/);
 assert.match(text(133),/还需升到 30 级[\s\S]*输入装置 1 \/ 2/);
 w.player.level=30;add(2,4411,1);
 assert.match(text(133),/已满足 30 级[\s\S]*输入装置 2 \/ 2/);
 delete w.quests[132];assert.doesNotMatch(text(133),/背包|收取/);
 w.player.type=2;assert.doesNotMatch(text(132),/收取/);
 for(const [type,ids] of [[0,[114,117,118,119]],[1,[122,123,124,125]],[2,[128,129,130,131]],[3,[134,135,136,137]]]){
  for(const id of ids){
   w.player.type=(type+1)%4;
   assert.match(text(id),/核对角色/);
   assert.doesNotMatch(text(id),/背包持有|移除|口袋符合/);
   w.player.type=type;
   assert.match(text(id),/只读，未开放交付/);
   assert.doesNotMatch(text(id,2),/口袋符合|背包持有|移除|尝试扣/);
   assert.match(text(id,0),/待核对/);
  }
 }
 w.player.type=0;assert.match(text(114),/从任务 115 开始/);
 w.pets_snapshot_complete=true;
 const pet=(slot,resource,level,storage=1)=>({storage,slot,resource,level,generation:100*resource+slot+storage*20});
 w.pets={'1:0':pet(0,489,90),'1:1':pet(1,490,65),'0:2':pet(2,490,70,0)};
 assert.match(text(117),/红蝙蝠龙 ×0/);
 w.pets['1:1'].level=66;assert.match(text(117),/红蝙蝠龙 ×1/);
 w.player.type=1;
 add(4,4428,1);add(5,4427,4);
 assert.match(text(122),/白色荒野（167，65）[\s\S]*4428） 1 \/ 1/);
 assert.match(text(123),/4429） 0 \/ 1/);
 w.pets={'1:0':pet(0,281,80),'1:1':pet(1,282,79),'1:2':pet(2,538,1)};
 assert.match(text(124),/尝试移除[\s\S]*五尾狐 ×1、伊夫来克 ×1、风特思 ×0/);
 w.pets['1:1'].generation=w.pets['1:2'].generation;
 assert.match(text(124),/名单待同步/);
 assert.match(text(125),/查验令牌，尝试扣除戒指/);
 w.player.type=2;add(6,4442,1);assert.match(text(131),/尝试扣 5 枚[\s\S]*印章\(5\) 1 \/ 5/);
 w.player.type=3;add(7,106,5);assert.match(text(136),/只检查 5 份[\s\S]*钢铁 5 \/ 10/);
 assert.match(text(135),/呀呀鸟之翼 0 \/ 1/);
 add(8,4419,10);add(9,4420,10);add(10,4421,3);
 assert.match(text(140),/熟的香柚 3 \/ 10/);
 add(11,4423,1);add(12,4422,2);
 assert.match(text(142),/恰好 1 份[\s\S]*被封印的箱子 2 \/ 1/);
 assert.doesNotMatch(text(142),/送到/);
 Object.assign(bag[10],{count:10,option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
 assert.match(text(140),/已集齐/);assert.doesNotMatch(text(140),/采摘/);
 bag[10].count=11;assert.match(text(140),/恰好 10 份/);
 assert.match(text(145),/水果箱子 1 \/ 1/);
 assert.doesNotMatch(text(145),/交给/);
 Object.assign(bag[11],{option:0,option_level:0,duration:0,synergy:0,synergy_level:0});
 assert.match(text(145),/交给/);
 bag[11].duration=3;assert.doesNotMatch(text(145),/交给/);bag[11].duration=0;
 bag[11].count=2;assert.match(text(145),/只能交付一个普通水果箱子.*\n.*2 \/ 1/);bag[11].count=1;
 for(const state of [1,2,0]){
  w.quests[146]=state;
  assert.match(text(145,2),/记录冲突/);assert.match(text(146,state),/请求结束任务 145/);
  assert.doesNotMatch(text(145),/背包持有|交给/);
 }
 add(13,178,1);add(14,178,3);add(15,179,2);
 assert.match(text(107),/15 点奖励未启用.*全部[\s\S]*项链 ×4、女神的腰带 ×2、精灵的戒指 ×0/);
 assert.match(text(104),/只查验.*项链[\s\S]*4 \/ 1/);
 assert.match(text(106,2),/全部三类圣物，包括重复件，未开放交付/);
 assert.match(text(106,2),/请保留三类圣物的全部物品/);
 assert.match(text(107,2),/请保留三类圣物的全部物品/);
 assert.match(text(106,2),/背包保留 · 祝福项链 ×4、女神的腰带 ×2、精灵的戒指 ×0/);
 assert.doesNotMatch(text(106,1),/背包保留/);
 assert.match(text(106,2),/单格数量异常/);
 assert.doesNotMatch(text(107),/背包槽/);
 bag[14].count=bag[15].count=1;
 assert.match(text(107),/背包槽 · 项链 13、14，腰带 15/);
 assert.doesNotMatch(text(107),/共需|扣除 3 件/);
 add(78,180,1);add(77,180,1);bag[77].option=1;
 for(const detail of [text(106,2),text(107)]){
  assert.match(detail,/背包槽 · 项链 13、14，腰带 15，戒指 77、78/);
  assert.match(detail,/脚本将请求扣除 5 件/);
  assert.match(detail,/脚本中的 15 点奖励未启用/);
 }
 delete bag[77];delete bag[78];
 for(const id of [1,2,104,105,106,132,133,138,139,140,141,142,143,144]){
  assert.doesNotMatch(text(id,2),/背包持有|永久移除|交付一份|收取|采摘|交出/);
  assert.match(text(id,255),/待核对/);
 }
 w.pets={'1:0':pet(0,61,2),'0:1':pet(1,61,8,0)};
 assert.match(text(143),/永久移除[\s\S]*口袋 1 只，出战 1 只/);
 bag[79].slot=3;
 assert.doesNotMatch(text(106,2),/背包槽|请求扣除/);
 for(const id of [1,2,107,136,140,169])assert.match(text(id),/待同步/);
 w.player.type=1;assert.match(text(121),/4427）待同步/);
 w.player.type=2;assert.match(text(127),/印章\(1\) 待同步/);
 console.log('Quest sheets: four classes, ambiguous costs, legacy log conflicts, separated items and pets passed');
}

{
 const {caption}=require('../../web/quest-journal.js');
 const w={inventory:{pocket:{}},player:{level:96}};
 const bag=w.inventory.pocket;
 for(const [i,color] of ['红','灰','蓝','土黄'].entries()){
  for(const grade of [0,1,2]){
   const slot=i*3+grade;
   bag[slot]={slot,item:8622+slot,count:slot+1};
  }
  const note=caption(String(189+i),1,w);
  assert.ok(note.includes(color+'色光悬浮石碎片')&&note.includes('背包持有 '+(1+i*3)+' / 10'));
  assert.match(note,/原图写 5 个.*\n.*未核实独立击杀计数/);
  const unknown=caption(String(212+i),1,w);
  assert.match(unknown,/交付条件待核对/);
  assert.doesNotMatch(unknown,/持有|各扣|已击杀/);
 }
 bag[79]={slot:79,item:8622,count:2};
 assert.ok(caption('189',1,w).includes('背包持有 3 / 10'));
 for(const [i,each] of [1,10,1,10,20,40].entries()){
  const note=caption(String(193+i),1,w);
  assert.ok(note.includes('本服 '+(95+10*i)+' 级（当前 96 级）'));
  assert.ok(note.includes((i<2?'原矿':'结晶体')+'各 '+each+' 个'));
  assert.match(note,/脚本尝试扣除.*\n.*结算待核/);
  assert.ok(note.includes(i<2?'红 2、灰 5、蓝 8、土黄 11':'红 3、灰 6、蓝 9、土黄 12'));
 }
 for(const id of ['189','193','198','215']){
  assert.match(caption(id,2,w),/日志已完成/);
  assert.doesNotMatch(caption(id,2,w),/持有|已发放|各扣/);
  assert.match(caption(id,0,w),/状态待核对/);
 }
 w.inventory.pocket={};assert.ok(caption('189',1,w).includes('持有 0 / 10'));
 for(const bad of [null,[],{0:{slot:1,item:8622,count:10}},{1:{slot:1,item:8623,count:true}}]){
  w.inventory.pocket=bad;
  for(const id of ['189','193'])assert.match(caption(id,1,w),/背包数量待同步/);
 }
}

{
 const {caption}=require('../../web/quest-journal.js');
 const pocket={0:{slot:0,item:338,count:2},7:{slot:7,item:338,count:3},
  8:{slot:8,item:369,count:1},9:{slot:9,item:368,count:1}};
 const w={inventory:{pocket,equipment:{0:{slot:0,item:366,count:2}}}};
 for(const [offset,text] of ['各扣 1 份水果','扣 1 把口琴','保留它','全部三种材料','全部精灵的手套',
  '另选进入地牢','绞纱（338）','奖励随机','全部碎玻璃片和棱镜','未启用'].entries()){
  const id=String(offset+3);
  assert.ok(caption(id,1,w).includes(text));
  assert.doesNotMatch(caption(id,2,w),/背包持有|交付/);
  assert.match(caption(id,0,w),/待核对/);
  assert.match(caption(id,1,{}),/待同步/);
 }
 for(const [id,reward] of Object.entries({3:'5 个自由点',4:'3000 GP',5:'5 个自由点',6:'5000 GP',11:'10000 GP',12:'5 个自由点'})){
  for(const state of [1,2])assert.ok(caption(id,state,w).includes('未启用图示的 '+reward));
 }
 assert.match(caption('9',1,w),/雨之戒指 ×1、卡奥斯宝盒 ×0、绞纱 ×5/);
 assert.doesNotMatch(caption('9',1,w),/风之靴/);
 for(const bad of [null,{slot:1,item:338,count:1},{slot:2,item:338,count:0},
  {slot:2,item:338,count:'3'},{slot:2,item:338,count:65536},{slot:2,item:false,count:2}]){
  pocket[2]=bad;
  assert.match(caption('9',1,w),/绞纱（338）.*\n背包数量待同步/);
 }
}

{
 const {caption}=require('../../web/quest-journal.js');
 const w={player:{type:1,level:9},quests_snapshot_complete:true,quests:{120:1},inventory:{pocket:{},equipment:{}}};
 const f={player:{type:2,level:30},quests:{126:1},inventory:{pocket:{0:{slot:0,item:4437,count:3}}}};
 assert.match(caption('126',1,f),/赫斯[\s\S]*泡泡龙的角 3 \/ 10.*来源待核/);
 assert.doesNotMatch(caption('126',1,w),/交出/);
 const complete={...f,quests:{126:2},inventory:{pocket:{12:{slot:12,item:4438,count:1}}}};
 assert.match(caption('126',2,complete),/已满足 30 级要求[\s\S]*找赫斯接第二阶段/);
 assert.doesNotMatch(caption('126',2,{...complete,player:{type:2,level:29}}),/找赫斯接/);
 assert.doesNotMatch(caption('126',2,{...complete,inventory:{pocket:{1:{slot:1,item:4438,count:1},2:{slot:2,item:4438,count:1}}}}),/找赫斯接/);
 assert.doesNotMatch(caption('126',2,{...complete,inventory:f.inventory}),/找赫斯接/);
 assert.match(caption('126',2,{...complete,quests:{126:2,127:1}}),/查看第二阶段日志/);
 assert.match(caption('126',2,{...complete,quests:{126:2,127:2}}),/第二阶段也已完成.*博士鹰王核心/);
 assert.doesNotMatch(caption('126',2,{...complete,quests:{126:2,127:0}}),/第二阶段也已完成/);
 assert.match(caption('127',2,f),/标记为待复活.*先复活再召唤/);
 assert.match(caption('127',1,f),/南、东、中、北/);
 assert.match(caption('127',1,f),/变异大眼的皮 0 \/ 5[\s\S]*博士鹰王/);
 assert.match(caption('120',1,w),/网页指引[\s\S]*已接取[\s\S]*当前 9 级，还需升到 10 级/);
 w.player.level=10;
 const text=caption('120',1,w);
 assert.match(text,/马吉利塔（057）阿弗莱德（88，131）.*直接交付/);
 assert.match(text,/预计获得.*4427.*600 经验.*30 级/);
 w.quests[120]=2;
 assert.match(caption('120',2,w),/已完成[\s\S]*4427）0 \/ 1[\s\S]*接第二阶段/);
 w.inventory.pocket={1:{slot:1,item:4427,count:1},2:{slot:2,item:4432,count:3},4:{slot:4,item:4432,count:4}};
 w.inventory.equipment[1]={item:4432,count:3};
 assert.match(caption('120',2,w),/4427）1 \/ 1/);
 w.quests[121]=1;w.player.level=30;
 assert.match(caption('120',2,w),/第二阶段已接取/);
 const second=caption('121',1,w);
 assert.match(second,/已满足 30 级要求/);
 assert.match(second,/4427）1 \/ 1.*人龙的角（4432）7 \/ 10/);
 assert.match(second,/罗林克斯平原（050）.*人龙[\s\S]*整理成一堆.*宠物口袋/);
 assert.match(second,/阿弗莱德（88，131）.*交出戒指和 10 个角.*4428.*五尾狐.*20000 经验/);
 assert.match(second,/30 级五尾狐[\s\S]*「我不想要这个宠物蛋」只继续对话。下一页选择「谢谢。」并确认提交/);
 assert.match(caption('121',1,{...w,inventory:null}),/待同步/);
 assert.doesNotMatch(caption('121',1,{...w,player:{type:3}}),/交出|预计获得/);
 assert.doesNotMatch(caption('121',255,w),/已接取|已完成|交出/);
 w.quests[121]=2;
 assert.match(caption('121',2,w),/已完成[\s\S]*核对新戒指.*后续任务以服务器日志为准/);
 assert.doesNotMatch(caption('121',2,w),/交出|已获得|已到账|谢谢|宠物蛋/);
}

{
 // Exercise the actual journal renderer with no browser, network or asset reads.
 class Node{
  constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.style={};this.offsetTop=0}
  setAttribute(k,v){this[k]=v}
  append(...children){for(const c of children){if(typeof c==='object')c.parentNode=this;this.children.push(c)}}
  replaceChildren(...children){for(const c of this.children)if(typeof c==='object')c.parentNode=null;this.children=[];this.append(...children)}
  querySelector(){return this.children.find(c=>c['aria-pressed']==='true')}
 }
 const list=new Node('list'),sheet=new Node('figure');
 const panel={querySelector:key=>key==='figure'?sheet:list};
 const document={getElementById:()=>panel,createElement:tag=>new Node(tag)};
 const context=vm.createContext({document,window:{document,QUEST_CATALOG:{
  120:{group:1,name:'英雄任务第1阶段'},121:{group:1,name:'英雄任务第2阶段'},
  132:{group:1,name:'英雄任务第1阶段',sheet:true}}}});
 vm.runInContext(fs.readFileSync(__dirname+'/../../web/quest-journal.js','utf8'),context);
 const paint=context.window.paintQuestJournal;
 paint({quests:{}},false);
 assert.equal(panel.hidden,true,'an empty quest log must not leave a blank journal');
 const w={player:{type:1,level:8},quests:{120:1,132:2},inventory:{pocket:{}}};
 paint(w,false);
 const note=sheet.children[0],button=list.children[0];
 assert.equal(note.tag,'figcaption');assert.match(note.textContent,/当前 8 级/);
 w.player.level=10;paint(w,false);
 assert.equal(list.children[0],button);assert.equal(sheet.children[0],note);
 assert.match(note.textContent,/当前 10 级/);
 list.children[1].onclick();
 const original=sheet.children[0];assert.equal(original.src,'quest-journal/132.png');
 w.player.level=11;paint(w,false);assert.equal(sheet.children[0],original);
 w.quests={120:2,121:1,999:2};w.player.level=30;
 paint(w,false);assert.equal(list.children[0].dataset.quest,'121');
 const selected=list.children[0],second=sheet.children[0];
 assert.match(second.textContent,/4432）0 \/ 10/);
 Object.assign(w,{map:'050',quests_snapshot_complete:true,entities:{},drops:{}});
 w.entities['4:0']={kind:4,key:'4:0',id:0,entry_generation:5,resource:41,status:0,hp:431,max_hp:431};
 paint(w,false);
 assert.match(second.textContent,/人龙可见 1 只/);
 w.entities['4:0'].status=1;
 w.drops[0]={id:0,kind:0,item:4432,count:1,generation:7};
 paint(w,false);
 assert.match(second.textContent,/4432）0 \/ 10[\s\S]*人龙可见 0 只[\s\S]*地面可见 1 堆/);
 delete w.drops[0];paint(w,false);
 assert.match(second.textContent,/4432）0 \/ 10/);
 assert.doesNotMatch(second.textContent,/地面可见/);
 w.inventory.pocket[3]={slot:3,item:4432,count:10};paint(w,false);
 assert.equal(list.children[0],selected);assert.equal(sheet.children[0],second);
 assert.match(second.textContent,/4432）10 \/ 10/);
 assert.doesNotMatch(second.textContent,/人龙可见/);
 delete w.quests_snapshot_complete;
 list.children.at(-1).onclick();
 assert.match(sheet.children[0].textContent,/暂无对应的原版任务页/);
 w.quests={115:1};w.player.type=0;paint(w,false);
 assert.match(sheet.children[0].textContent,/迪特[\s\S]*合成能手.*600 经验.*红蝙蝠龙[\s\S]*永久移除/);
 const current=sheet.children[0],progress=()=>{paint(w,false);assert.equal(sheet.children[0],current);return current.textContent};
 assert.match(progress(),/宠物名单待同步/);
 w.pets_snapshot_complete=true;
 const dragon={storage:1,slot:19,resource:488,variant:1,level:1,generation:23};
 w.pets={'1:19':dragon,'0:0':{...dragon,storage:0,slot:0,generation:1,level:31,variant:0}};
 assert.match(progress(),/26 级及以上[\s\S]*口袋达标 0 只。当前 1 级，待复活。出战 1 只不计入/);
 dragon.level=25;assert.match(progress(),/达标 0 只/);
 dragon.level=26;assert.match(progress(),/达标 1 只/);
 dragon.level=27;assert.match(progress(),/达标 1 只/);
 w.pets['1:1']={...dragon,slot:1,generation:5,level:1};
 assert.match(progress(),/达标 1 只。交付可能移除口袋里全部同种宠物，包括低等级的/);
 w.pets['1:1'].resource=489;assert.doesNotMatch(progress(),/全部同种宠物/);
 for(const change of [{generation:1},{storage:0},{slot:18},{level:'27'},{level:0},{resource:null}]){
  w.pets['1:19']={...dragon,...change};
  assert.match(progress(),/名单待同步/);assert.doesNotMatch(progress(),/口袋达标/);
 }
 const active={...dragon,storage:0,slot:2,generation:24,variant:0,level:25};
 w.pets={'0:2':active};
 assert.match(progress(),/出战槽 3，当前 25 级/);
 assert.doesNotMatch(progress(),/请先收回/);
 active.level=26;
 assert.match(progress(),/口袋达标 0 只。出战 1 只不计入。出战槽 3，当前 26 级。请先收回/);
 for(let i=0;i<20;i++)w.pets['1:'+i]={...dragon,resource:489,slot:i,generation:i+100};
 assert.match(progress(),/口袋已满，请先留出一个空位/);
 w.pets={'1:19':{...active,storage:1,slot:19,generation:25}};
 assert.match(progress(),/达标 1 只。当前 26 级/);
 assert.doesNotMatch(progress(),/出战槽|级，待复活/);
 w.pets={};assert.match(progress(),/达标 0 只/);
 w.quests[115]=2;paint(w,false);assert.doesNotMatch(sheet.children[0].textContent,/口袋达标|永久移除/);
 w.quests[116]=1;w.pets={'1:19':{...dragon,resource:489,level:30}};paint(w,false);
 list.children[0].onclick();assert.match(sheet.children[0].textContent,/20000 经验.*进阶红蝙蝠龙[\s\S]*46 级[\s\S]*达标 0 只。当前 30 级，待复活/);
 w.pets['1:19'].level=46;paint(w,false);assert.match(sheet.children[0].textContent,/达标 1 只/);
 w.pets['1:19'].resource=488;paint(w,false);assert.match(sheet.children[0].textContent,/达标 0 只/);
 delete w.quests[116];w.quests[115]=1;
 w.player.type=3;paint(w,false);
 assert.doesNotMatch(sheet.children[0].textContent,/600 经验/);
 w.quests={169:1};w.inventory={pocket:{}};paint(w,false);
 assert.match(sheet.children[0].textContent,/解除诅咒药水 0 \/ 1/);
 w.inventory.pocket[4]={slot:4,item:8019,count:1};paint(w,false);
 assert.match(sheet.children[0].textContent,/药水 1 \/ 1/);
 w.quests={169:2,170:1};paint(w,false);list.children[0].onclick();
 assert.match(sheet.children[0].textContent,/制作暂未开放/);
 paint(null,false);assert.equal(panel.hidden,true);assert.equal(list.children.length,0);
 console.log('Profession journal: 120/121 level, live bag counts, old sheet and selection isolation passed');
}
