/* Quest26–29. Only the reviewed write menus are actionable here. */
(function(root){
'use strict';
const stages=[140,141,142];
const names={4410:'控制装置固定板',4411:'输入装置',4435:'合成助手工会认证书',4436:'变种大嘴怪的样品',4423:'水果箱子',4419:'未熟的香柚',4420:'熟透的香柚',4421:'熟的香柚',4422:'被封印的箱子',875:'精炼的命中石',876:'精炼的攻击石'};
const menus=[
 {quest:132,resource:207,map:'057',name:'狄默亚',action:'accept',id:32,label:'好的',
  text:'不错。我想我找到了合适的人。首先，我们必须解决控制单元。根据我的研究，你可以到米格瑞塔中部草原猎杀钳子怪，就能得到控制装置固定板 。我们需要6个，让我们开始吧。',reply:null},
 {quest:132,resource:207,map:'057',name:'狄默亚',action:'submit',id:42,label:'是的，我找到了',
  text:'好了，你找到了控制装置固定板？',reply:'我要开始装配控制装置固定板了。我准备好下一个任务会通知你的'},
 {quest:133,resource:207,map:'057',name:'狄默亚',action:'accept',id:62,label:'好的',
  text:'我需要更多的零件——输入装置。根据我的研究，你可以到罗林克斯平原抓住斯芬克思就能得到，我需要2个。',reply:null},
 {quest:133,resource:207,map:'057',name:'狄默亚',action:'submit',id:72,label:'我带来了',
  text:'你有没有带来输入装置？',reply:'好。你带来的输入设备虽然不完全一样，但我会搞定的。我准备好下一个任务会通知你的'},
 {quest:143,resource:248,map:'057',name:'合成员',action:'accept',id:22,label:'恩',
  text:'首先，我们会给你一个会员认证书。有一个简单的考验，后来会是困难的，但任务越危险，奖励越丰盛。你想参加考验吗？',reply:'这是非常明智的选择。好吧，我会提供考验的信息给你。这是常见的合成行会的要求。找一个达Q拉宠物蛋给我。谢谢'},
 {quest:143,resource:248,map:'057',name:'合成员',action:'submit',id:32,label:'是的',
  text:'啊~{name} 你找到达Q拉宠物蛋了？',reply:'哇。您做的很好，对于新人来说，你做到已经很不容易了。@恭喜！{name}，你现在已经是我们工会的一员了。我希望能和你们成为好朋友。这个证书你要保管好，不要把它弄丢了！再见。'},
 {quest:144,resource:248,map:'057',name:'合成员',action:'accept',id:52,label:'什么任务？',
  text:'我只想指派一个人。你要接受本次任务吗？一个简单的任务',reply:'此任务来自突变研究所。在欧文草原和古德草原周围发现了一种奇怪的怪物。研究说说它可能是怪物突变形成的一个变种，它们需要采集一个样品回来研究。因为比较危险，所以他们想委托你这个勇士去完成。我们不知道那个怪物叫什么？但是它嘴很大，我们暂且叫它变种大嘴怪吧'},
 {quest:144,resource:248,map:'057',name:'合成员',action:'submit',id:62,label:'找到了一个样品',
  text:'找到样品了没？',reply:'呵呵，这确实是一个变种。这个就交给研究所去处理吧，这是给你的奖励'},
 {quest:145,resource:206,map:'059',name:'农场主',action:'accept',id:12,label:'好的',
  text:'我本来是要送东西到黑尔斯波的，但是我这边还有其他事情要做。所以......你能帮我吗？',reply:'这是一箱水果，你帮我送到黑尔斯波的水果商贩那里吧。要注意安全哦，这天真够热的'},
 {quest:145,resource:205,map:'063',name:'水果商贩',action:'submit',id:2,label:'我来了一箱水果',
  text:'我订购的水果送来了吗？嗯..你是谁？',reply:'嗯，这箱水果不错，谢谢你了'},
 {quest:140,resource:250,map:'057',name:'贝乐 合成员',action:'accept',id:92,label:'而且什么？',
  text:'好吧。我会告诉你一个新的任务。马吉利塔杂货商人需要一种材料制作药水。水果名称叫香柚。只能从欧文草原的香柚树上得到。您应该四处好好的找找，因为它是很难找到的。而且...',reply:'我们需要10年以上醇香的香柚10个，但是它们很难区分，你必要要像蜜蜂一样的辛勤的工作才能找到哦。谢谢了。'},
 {quest:140,resource:250,map:'057',name:'贝乐 合成员',action:'submit',id:102,label:'好的，给你',
  text:'采摘到需要的水果了吗？',reply:'哦~10年以上的醇香的香柚。谢谢你的努力这是杂货商人留下的礼物，请收好'},
 {quest:141,resource:250,map:'057',name:'贝乐 合成员',action:'accept',id:122,label:'好的',
  text:'OK。我要告诉你新的任务。黑尔斯波警卫队委托我们到劳吉塔地下4层去确认一下古老石碑上面的内容。我们会准备好住宿和食物的，这是我刚收到的委托，你想试试吗？',reply:'好吧。劳吉塔地下城位于黑尔斯波，这是很容易找到。当你完成后来找我，我会送你一件礼物。谢谢。'},
 {quest:141,resource:250,map:'057',name:'贝乐 合成员',action:'submit',id:132,label:'是的，很简单',
  text:'你已经探索过了？',reply:'哦，你看过石碑的内容了，能讲给我听听吗？这是给你的礼物，请收好'},
 {quest:142,resource:250,map:'057',name:'贝乐 合成员',action:'accept',id:152,label:'好的',
  text:'嗯..这个箱子散发着恶臭...虽然如此，但是你还是要帮我把它转交给米格瑞塔的媞特吧',reply:'拿好这个箱子。您不需要再来找我了..'},
 {quest:140,resource:320,map:'015',name:'香气之树',action:'gather',id:2,label:'采摘水果',
  text:'我是散发着香气的香柚树，我还没有被人采摘过，所以有很多果实，你想干什么呢？',reply:null},
 {quest:141,resource:268,map:'084',name:'久远的石碑',action:'inspect',id:12,label:'恩，看过内容了',
  text:'地下4层挖出了……，这真是一件愚蠢的事情',reply:null},
 {quest:142,resource:311,map:'059',name:'媞特',action:'submit',id:12,label:'什么？',
  text:'这就是我一直在寻找的，谢谢你了。也许我太……',reply:'当你老了，你就会明白的。这是给你的经验'},
];
const refusals={132: '收集控制装置固定板是一项艰巨的任务。你最好快点！什么？你忘了如何得到它？米格瑞塔中部草原钳子怪，你可以从那得到它。', 133: '你没有找到2个输入装置，如果你忘了在哪里找到，你可以到罗林克斯平原抓住斯芬克思', 143: '恩，你还没有达Q拉宠物蛋，虽然我不是一个出色的宠物合成师，但是我都能做到', 144: '你没有带回来样品'};
const refusal='你已经查看过石碑的内容了吗？';
const fruit={
 4419:'你采摘到了一个未熟的香柚，它不能吃也不能入药',
 4420:'你采摘到了一个熟透的香柚，它虽然美味可口，但是不能入药',
 4421:'你采摘到了一个醇香的香柚，它不但美味可口，而且还能入药',
};
const rewards={132:600n,133:20000n,140:23000n,141:23000n,142:23000n,143:600n,144:8100n,145:8000n};
const levels={132:1,133:30,140:20,141:25,142:25,143:1,144:20,145:1};
const costs={132:[4410,6],133:[4411,2],140:[4421,10],142:[4422,1],144:[4436,1],145:[4423,1]};
const grants={140:876,141:875,143:4435};
const tracks={
 132:{title:'英雄任务第1阶段',npc:'狄默亚',home:'demia',target:'钳子怪',route:'pincer',map:'米格瑞塔中部草原（161）'},
 133:{title:'英雄任务第2阶段',npc:'狄默亚',home:'demia',target:'斯芬克思',route:'sphinx',map:'罗林克斯平原（050）'},
 143:{title:'合成工会第1阶段',npc:'罗伊',home:'mix-guild',target:'达Q拉',route:'dracula',map:'米格瑞塔南部草原（023）'},
 144:{title:'合成工会第2阶段',npc:'罗伊',home:'mix-guild',target:'变种大嘴怪',route:'mutant-mouth',map:'欧文草原（015）'}
};
const experience=q=>rewards[q];
// Mirror the pinned s_LvUserInfo prefix, checked by test_quest_collection_sources.
const nextXP=[
 0,14,54,139,290,530,889,1400,2100,3028,4402,6550,9422,13104,17757,23569,30753,39848,51299,
 65136,81751,102368,127144,156754,193506,239082,292971,356475,431088,518526,620762,740921,
 874300,1021824,1184451,1363170,1558999,1772989,2007498,2263771,2543093,2846783,3176198,
 3532730,3917808,4334679
];
const counter=x=>typeof x==='string'&&/^(0|[1-9][0-9]{0,19})$/.test(x)&&BigInt(x)<(1n<<64n);
const crosses=(h,q)=>counter(h?.experience)&&counter(h.next_experience)&&BigInt(h.experience)+experience(q)>=BigInt(h.next_experience);
function levelTarget(h,g,xp){
 const end=nextXP.findIndex(n=>BigInt(n)>BigInt(xp)),start=h.level;
 if(!g||Object.keys(g).length!==3||end<=start||g.base_experience!==String(nextXP[start-1])||
    BigInt(h.experience)<BigInt(g.base_experience)||h.next_experience!==String(nextXP[start]))return null;
 const points=(n,gain)=>Number.isInteger(n)&&n>=0&&n+(end-start)*gain<=65535;
 return points(g.free_points,5)&&points(g.skill_points,1)?end:null;
}
function growthPrefix(g,expected,target,final){
 if(g===null)return !final;
 if(!g||Object.keys(g).length!==5||!Number.isInteger(g.level))return false;
 const diff=g.level-expected.hero.level,prior=expected.growth;
 return diff>0&&g.level<=target&&(!final||g.level===target)&&g.free_points===prior.free_points+5*diff&&
   (g.skill_points===null&&!final||g.skill_points===prior.skill_points+diff)&&
   g.base_experience===String(nextXP[g.level-1])&&g.next_experience===String(nextXP[g.level]);
}
const title=q=>tracks[q]?.title||(q===145?'水果外卖':'勇士工会任务第'+(q-137)+'阶段');
for(const m of menus){m.title=title(m.quest);Object.freeze(m)}
const action=(q,a)=>menus.find(m=>m.quest===q&&m.action===a);
const profile=q=>action(q,'accept');
const stage=quests=>quests?.[138]===2&&quests[139]===2?stages.find(q=>quests[q]!==2):undefined;
function candidate(c){
 const r=c?.expected_resource,log=c?.expected?.quests;
 const q=r===207?(log?.[132]===2?133:132):r===248?(log?.[143]===2?144:143):[205,206].includes(r)?145:stage(log);
 const p=action(q,c?.action);
 if(!p||p.resource!==r)return null;
 return p.text.includes('{name}')?{...p,text:p.text.replace('{name}',()=>c.expected?.hero?.name)}:p;
}
const row=(r,id,text)=>r?.id===id&&r.text===text&&r.text_encoding_valid===true;
const recognizes=d=>menus.some(m=>m.resource===d?.resource&&m.id===d?.options?.[0]?.id);
function menu(d,p){
 return !!p&&d?.resource===p.resource&&d.text===p.text&&d.text_encoding_valid===true&&
  Array.isArray(d.items)&&d.items.length===2&&row(d.items[0],0,p.text)&&row(d.items[1],p.id,p.label)&&
  Array.isArray(d.options)&&d.options.length===1&&row(d.options[0],p.id,p.label);
}
const count=(pocket,item)=>Object.values(pocket).filter(r=>r.item===item).reduce((n,r)=>n+r.count,0);
const base={option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
const plain=r=>Object.keys(base).every(k=>r[k]===0);
const same=(r,w)=>!!r&&!!w&&Object.keys(r).length===Object.keys(w).length&&Object.keys(w).every(k=>r[k]===w[k]);
function addition(pocket,item){
 const rows=Object.values(pocket).filter(r=>r.item===item);
 if(rows.length){
  const r=rows[0];
  if([4422,4423,4435].includes(item)||rows.length>1||!plain(r)||r.count>=(fruit[item]?100:999))return null;
  return {...r,count:r.count+1};
 }
 let slot=0;while(Object.hasOwn(pocket,slot))slot++;
 return slot<80?{slot,item,count:1,...base}:null;
}
const pets=(q,a)=>[143,144].includes(q)&&a==='submit';
const boy=q=>q===132||q===133;
const sourceFields=['slot','name','resource','level','variant','sex'];
function source(w){
 const rows=Object.values(w?.pets||{}).filter(p=>p?.resource===61);
 const r=rows[0];
 if(rows.length!==1||r.storage!==1||![r.equipment_items,r.equipment_durations].every(a=>Array.isArray(a)&&a.length===3&&a.every(n=>n===0)))return null;
 return Object.fromEntries(sourceFields.map(k=>[k,r[k]]));
}
function extras(w,q,a){
 const out=boy(q)?{role_type:w?.player?.type}:{};
 if(a==='submit'&&crosses(w?.player,q)){
  out.growth={base_experience:w.player.base_experience,free_points:w.player.free_points,
   skill_points:w.skills_snapshot_complete===true?w.skill_points:null};
 }
 if(!pets(q,a))return out;
 const roster=root.QuestGuildHunt?.roster(w);
 return q===143?{...out,roster,source:source(w)}:{...out,roster};
}
function eligible(q,a,e,heroBefore){
 if(!e||typeof e!=='object')return false;
 const copy={...e};
 delete copy.growth;
 if(boy(q))delete copy.role_type;
 if(pets(q,a)){
  delete copy.roster;
  if(q===143)delete copy.source;
 }
 return heroBefore(copy)&&!!plan(q,a,e);
}
function stageValid(q,e){
 if(q===145)return !Object.hasOwn(e.quests,146);
 if(boy(q))return e.role_type===3&&![134,135,136,137].some(n=>Object.hasOwn(e.quests,n))&&
  (q===132?!Object.hasOwn(e.quests,133):e.quests[132]===2);
 if(q===143||q===144)return q===143?!Object.hasOwn(e.quests,144):e.quests[143]===2;
 return stage(e.quests)===q&&!stages.some(n=>n>q&&Object.hasOwn(e.quests,n));
}
function plan(q,a,e){
 const p=action(q,a);
 if(!p||!stageValid(q,e)||(a==='accept'?Object.hasOwn(e.quests,q):e.quests[q]!==1)||e.hero.level<levels[q])return null;
 if(pets(q,a)){
  if(!root.QuestGuildHunt?.validRoster(e.roster,q===143))return null;
  const s=e.source;
  if(q===143&&(!s||Object.keys(s).length!==sourceFields.length||s.resource!==61||typeof s.name!=='string'||
     !Number.isInteger(s.slot)||!Object.hasOwn(e.roster.slots,'1:'+s.slot)||![0,1].includes(s.sex)||
     !Number.isInteger(s.level)||s.level<1||s.level>65535||!Number.isInteger(s.variant)||s.variant<0||s.variant>255))return null;
 }
 const xp=a==='submit'?String(BigInt(e.hero.experience)+experience(q)):null;
 const crossing=xp&&BigInt(xp)>=BigInt(e.hero.next_experience);
 const target=crossing?levelTarget(e.hero,e.growth,xp):null;
 if(crossing?!target:Object.hasOwn(e,'growth'))return null;
 const bag=bagPlan(q,a,e.inventory.pocket);
 return bag&&{...bag,xp,p,target};
}
function bagPlan(q,a,before){
 const pocket={...before};
 if(Object.values(pocket).some(r=>!r.item||!r.count))return null;
 const [cost,needed]=a==='submit'&&costs[q]||[];
 const consumed=Object.values(pocket).filter(r=>r.item===cost).sort((l,r)=>l.slot-r.slot);
 if(cost&&(count(pocket,cost)!==needed||!consumed.every(plain)))return null;
 for(const r of consumed)delete pocket[r.slot];
 const reward=a==='submit'?grants[q]:a==='accept'&&q===142?4422:a==='accept'&&q===145?4423:null;
 const items=a==='gather'?[4419,4420,4421]:reward?[reward]:[];
 if(a==='gather'&&count(pocket,4421)>=10)return null;
 const gains=items.map(id=>addition(pocket,id));
 if(gains.some(r=>!r))return null;
 return {consumed,gains};
}
function receipt(op){
 const {quest:q,action:a,observed:o,status}=op;
 const spec=plan(q,a,op.expected);
 if(!spec)return false;
 if(a==='inspect'){
  return o===null&&(status==='sent'?op.write_started:['pending','conflict','unconfirmed'].includes(status));
 }
 if(status==='sent')return false;
 if(o===null)return !['confirmed','rejected'].includes(status);
 const {consumed,gains,xp,p,target}=spec,d=o.dialog,gather=a==='gather';
 if(target?!growthPrefix(o.growth,op.expected,target,!!o.experience):Object.hasOwn(o,'growth'))return false;
 if(!op.write_started||!Array.isArray(o.consumed)||o.consumed.length>consumed.length||
    o.consumed.some((r,i)=>!same(r,consumed[i]))||o.experience!==null&&o.experience!==xp||
    o.item!==null&&(o.consumed.length!==consumed.length||!gains.some(r=>same(r,o.item)))||
    o.quest!==null&&(gather||o.quest.quest!==q||o.quest.state!==(a==='accept'?1:2)))return false;
 if(d&&(d.npc!==op.npc||d.items.length!==1||!row(d.items[0],0,d.text)))return false;
 if(status==='rejected')return a==='submit'&&!!d&&d.text===(q===141?refusal:refusals[q])&&
    !o.quest&&!o.item&&!o.experience&&!o.consumed.length&&!o.pet&&!o.growth;
 if(pets(q,a)){
  const v=o.pet;
  if(status==='confirmed'&&!v)return false;
  if(v!==null){
   if(q===143){if(!same(v,op.expected.source))return false}
   else if(!v||Object.keys(v).length!==6||v.resource!==29||v.level!==20||v.variant!==1||v.storage!==1||
           v.slot!==root.QuestGuildHunt.firstFree(op.expected.roster)||typeof v.raw_hash!=='string'||!/^[0-9a-f]{64}$/.test(v.raw_hash))return false;
  }
 }
 const silent=boy(q)&&a==='accept';
 if(d&&(gather?o.item?d.text!==fruit[o.item.item]:!Object.values(fruit).includes(d.text):d.text!==p.reply?.replace('{name}',()=>op.expected.hero.name)))return false;
 return status!=='confirmed'||!!((silent?!d:d)&&(gather||o.quest)&&o.consumed.length===consumed.length&&
  o.experience===xp&&!!o.item===!!gains.length);
}
const tree='欧文草原（015）香气之树（86，79）';
const stone='劳吉塔地下4层（084）久远的石碑（119，124）';
const box='米格瑞塔（059）媞特（173，192）';
const belle='马吉利塔（057）贝乐（70，151）';
function preview(c){
 const p=candidate(c),target=plan(p.quest,c.action,c.expected).target;
 return previewText(c)+(target?' 预计升至 '+target+' 级，按实际等级、自由点、技能点和经验回执核对。':'');
}
function previewText(c){
 const p=candidate(c),q=p.quest,a=c.action,planNow=plan(q,a,c.expected);
 if(tracks[q]&&a==='accept'){
  const t=tracks[q];
  return '接取「'+p.title+'」。前往'+t.map+'寻找'+t.target+'。'+(q===143?'取得宠物核心后返回。交付时将永久移除该宠物。':'收集'+names[costs[q][0]]+' × '+costs[q][1]+'。');
 }
 if(q===143){
  const s=c.expected.source;
  return '永久交出宠物口袋 '+s.slot+' 的达Q拉「'+s.name+'」（'+s.level+' 级）。预计获得合成助手工会认证书和 600 经验。无法撤销，确认前请核对宠物。';
 }
 if(q===144)return '扣除变种大嘴怪的样品一件（背包 '+planNow.consumed[0].slot+'）。预计获得飞天龙核心（宠物口袋 '+root.QuestGuildHunt.firstFree(c.expected.roster)+'）和 8100 经验。无法撤销。';
 if(a==='gather')return '采摘一次，不扣金币。随机获得一种香柚，只有“熟的香柚”可入药。已收集 '+count(c.expected.inventory.pocket,4421)+'/10。';
 if(a==='inspect')return '确认已读石碑。石碑不会直接回复，请返回贝乐处核实，勿重复操作。';
 if(a==='accept'&&q===145)return '接取「水果外卖」，领取水果箱子一件，送往黑尔斯波（063）水果商贩（189，80）。';
 if(a==='accept')return '接取「'+p.title+'」。'+(q===140?'前往'+tree+'，采集 10 个熟的香柚。':
  q===141?'前往'+stone+'，阅读并确认内容。':'领取被封印的箱子，送至'+box+'。');
 const cost=planNow.consumed.map(r=>names[r.item]+' × '+r.count+'（背包 '+r.slot+'）').join('、');
 return '交付「'+p.title+'」。'+(cost?'将扣除'+cost+'。':'由贝乐核对石碑进度。')+
  '预计获得 '+experience(q)+' 经验'+(planNow.gains.length?'和'+names[planNow.gains[0].item]+' × 1':'')+'。提交后不可撤销，以实际到账为准。';
}
function describe(op,label){
 const o=op.observed;
 if(op.status==='sent')return '石碑阅读已发送。隐藏进度未确认，请回贝乐处核对。';
 if(op.status==='rejected'&&op.quest!==141)return '交付被拒绝。'+o.dialog.text;
 if(op.status==='rejected')return '贝乐尚未认可石碑进度，请前往'+stone+'阅读。';
 const parts=[op.status==='confirmed'?({gather:'采摘已确认。',accept:'接取已确认。',submit:'交付已确认。'})[op.action]:label];
 if(o?.consumed.length)parts.push('扣除'+o.consumed.map(r=>names[r.item]+' × '+r.count).join('、')+'。');
 if(o?.pet)parts.push(op.quest===143?'已移除宠物口袋 '+o.pet.slot+' 的达Q拉。':'飞天龙核心进入宠物口袋 '+o.pet.slot+'。');
 if(o?.item)parts.push('获得'+names[o.item.item]+' × 1。');
 if(o?.experience)parts.push('经验 '+op.expected.hero.experience+' → '+o.experience+'（+'+experience(op.quest)+'）。');
 if(o?.growth)parts.push('等级 '+op.expected.hero.level+' → '+o.growth.level+'，自由点 '+o.growth.free_points+
  '，技能点 '+(o.growth.skill_points??'待核对')+'。');
 if(o?.quest&&op.status!=='confirmed')parts.push('日志已更新，奖励仍待核对。');
 return (tracks[op.quest]?title(op.quest)+' · ':'')+parts.join('');
}
// D013.0.1 uses the same species-wide removal loop as D008.0.1.
// A count is not an instruction to walk to the hand-in with several pets.
function draculaCheck(w){
 if(w.pets_snapshot_complete!==true||!w.pets||typeof w.pets!=='object'||Array.isArray(w.pets))return '等待宠物名单同步';
 const pets=Object.values(w.pets),matches=pets.filter(p=>p?.resource===61);
 if(pets.some(p=>!Number.isInteger(p?.resource)||p.resource<1))return '等待宠物名单同步';
 if(matches.length>1)return '口袋中的达Q拉可能全部被移除，请先寄存多余的达Q拉';
 if(!matches.length)return '';
 if(pets.some(p=>p.storage!==1))return '请先收回出战宠物';
 if(!source(w))return '请先核对达Q拉并卸下装备';
 if(!root.QuestGuildHunt?.validRoster(root.QuestGuildHunt.roster(w),true))return '等待宠物名单同步';
 return '';
}
function materialProgress(w,q){
 const bag=w.inventory.pocket;
 if(!stageValid(q,{quests:w.quests,role_type:w.player?.type}))return {reason:'任务记录冲突，请先核对前后阶段'};
 if(!Number.isInteger(w.player?.level)||w.player.level<levels[q])return {reason:'达到 '+levels[q]+' 级后再核对交付'};
 if(costs[q]){
  const [item,needed]=costs[q],n=count(bag,item);
  if(n>needed||Object.values(bag).some(r=>r.item===item&&!plain(r)))
   return {reason:'请核对背包，需要恰好 '+needed+' 份普通材料（'+names[item]+'）'};
  if(n<needed){
   if(q===142)return {reason:'缺少被封印的箱子，请核对背包和仓库'};
   if(q===140&&!bagPlan(q,'gather',bag))return {reason:'请先核对三种香柚的堆叠和背包空间'};
   return {ready:false};
  }
 }
 return bagPlan(q,'submit',bag)?{ready:true}:{reason:'请先核对奖励物品的堆叠和背包空间'};
}
function trackProgress(w,q,waiting){
 const bag=w.inventory.pocket;
 const blocked=reason=>({reason});
 if(waiting?.(q))return blocked('请先核对任务结果，勿重复提交');
 if(boy(q))return materialProgress(w,q);
 if(q===143){
  const reason=draculaCheck(w);
  if(reason)return blocked(reason);
  if(!source(w))return {ready:false};
  if(count(bag,4435))return blocked('背包已有认证书，请核对任务记录');
  if(!addition(bag,4435))return blocked('请留一格背包空间领取认证书');
 }else{
  if(!Number.isInteger(w.player?.level)||w.player.level<levels[q])return blocked('达到 20 级后再核对交付');
  const samples=Object.values(bag).filter(r=>r.item===4436);
  if(!samples.length)return {ready:false};
  if(samples.length!==1||samples[0].count!==1||!plain(samples[0]))
   return blocked('背包需要恰好一份普通变种大嘴怪的样品');
  if(!root.QuestGuildHunt?.validRoster(root.QuestGuildHunt.roster(w)))
   return blocked('请先收回出战宠物，留一个宠物口袋空位并等待同步');
 }
 return {ready:true};
}
function trackObjectives(w,waiting){
 const rows=[];
 for(const key of Object.keys(tracks)){
  const q=Number(key),t=tracks[q];
  if(w.quests[q]!==1||!stageValid(q,{quests:w.quests,role_type:w.player?.type}))continue;
  if(q===143&&w.pets_snapshot_complete!==true)continue;
  const [item,needed]=costs[q]||[null,1];
  const n=q===143?Object.values(w.pets||{}).filter(p=>p?.resource===61).length:count(w.inventory.pocket,item);
  const {reason,ready}=trackProgress(w,q,waiting);
  if(reason){
   rows.push({title:t.title,progress:'待核对',goal:'核对交付条件',destination:null});
   continue;
  }
  rows.push({title:t.title,progress:(q===143?'达Q拉':names[item])+' '+n+'/'+needed,
   goal:ready?t.npc:t.target,destination:ready?t.home:t.route});
 }
 return rows;
}
function trackText(w,waiting){
 const lines=[];
 for(const q of [132,133,143,144]){
  if(!stageValid(q,{quests:w.quests,role_type:w.player?.type}))continue;
  const t=tracks[q],site=boy(q)?'狄默亚（128，86）':'合成工会罗伊（145，192）';
  if(!Object.hasOwn(w.quests,q)&&w.map==='057')lines.push(t.title+'需 '+levels[q]+' 级，向'+site+'询问。');
  if(w.quests[q]!==1)continue;
  const levelUp=crosses(w.player,q);
  const {reason,ready}=trackProgress(w,q,waiting);
  if(reason){lines.push(t.title+'进行中。'+reason+'。');continue}
  if(ready&&boy(q)){
   const [item,n]=costs[q];
   lines.push(t.title+'进行中。已备齐'+names[item]+' × '+n+'，返回马吉利塔的'+site+'交付。'+(levelUp?'预计交付后升级。':''));
   continue;
  }
  if(ready){
   const change=q===143?'将永久交出唯一的达Q拉，领取认证书':'将扣除一份样品，领取飞天龙核心';
   lines.push(t.title+'进行中。返回马吉利塔的'+site+'核对。确认交付后'+change+'。');
   continue;
  }
  const extra=q===143?'请只保留一只无装备的达Q拉，收回所有出战宠物后交付。':
   q===144?'请收回所有出战宠物，并保留一个口袋空位。':'';
  lines.push(t.title+'进行中。前往'+t.map+'寻找'+t.target+'，返回马吉利塔的'+site+'交付。'+extra+(levelUp?'预计交付后升级。':''));
 }
 return lines.join(' ');
}
function fruitObjective(w,waiting=false){
 // Keep a disputed active 146 visible even if the server already marked 145
 // complete. Never create a 145 route from a 146 row or from either item.
 if(w.quests[145]!==1&&w.quests[146]===1)
  return {title:'找克拉卡斯的叶子',progress:'任务记录冲突',goal:'暂停交付',destination:null};
 if(w.quests[145]!==1)return null;
 if(!stageValid(145,w))return {title:title(145),progress:'任务记录冲突',goal:'暂停交付',destination:null};
 if(waiting)return {title:title(145),progress:'待核对',goal:'核对任务结果',destination:null};
 const pocket=w.inventory.pocket,n=count(pocket,4423);
 const ready=n===1&&Object.values(pocket).some(r=>r.item===4423&&plain(r));
 return {title:title(145),progress:'水果箱子 '+n+'/1',goal:ready?'水果商贩':'核对背包',destination:ready?'fruit-vendor':null};
}
function fruitText(w,waiting=false){
 if(!stageValid(145,w))return '任务记录冲突。任务 146 可能写入任务 145 的完成记录。请保留水果箱子和克拉卡斯果实，暂停交付。';
 if(waiting)return '水果外卖请先核对任务结果，勿重复提交。';
 if(w.quests[145]===1){
  const goal=fruitObjective(w);
  if(!goal.destination)return '水果外卖进行中。'+goal.progress+'。请核对背包，只能交付一个普通水果箱子。';
  const levelUp=crosses(w.player,145);
  return '水果外卖进行中。'+goal.progress+'。送至黑尔斯波（063）水果商贩（189，80）。'+
   (levelUp?'预计交付后升级。':'');
 }
 if(w.quests[145]===2)return '水果外卖日志已完成。';
 return w.map==='059'?'水果外卖可向米格瑞塔（059）农场主（91，112）询问。':'';
}
function objective(w,uncertain,op){
 const q=stage(w.quests);
 if(!q||w.quests[q]!==1)return null;
 const n=count(w.inventory.pocket,q===140?4421:4422);
 const read=q===141&&op?.quest===141&&op.action==='inspect'&&op.status==='sent';
 const reason=uncertain?'核对任务结果':materialProgress(w,q).reason;
 const [progress,goal,destination]=q===140?['熟的香柚 '+n+'/10',n<10?'香气之树':'贝乐',n<10?'fragrant-tree':'guild']:
  q===141?[read?'阅读已发送':'核对石碑',read?'贝乐':'久远的石碑',read?'guild':'ancient-stele']:
  ['被封印的箱子 '+n+'/1','媞特',n?'tite':null];
 return {title:title(q),progress,goal:reason?(uncertain?'核对任务结果':'核对交付条件'):goal,destination:reason?null:destination,reason};
}
function progress(w,ready,uncertain,op){
 const q=stage(w.quests);
 if(uncertain)return '请先核对工会操作、背包和奖励。';
 if(!q)return '勇士工会五个阶段的日志均已完成。';
 const lead=title(q);
 if(!stageValid(q,w))return lead+'任务记录冲突，请先核对前后阶段。';
 if(!Object.hasOwn(w.quests,q))return lead+'需 '+(q===140?20:25)+' 级，请向'+belle+'询问。';
 if(w.quests[q]!==1||!ready)return lead+'等待任务与背包同步。';
 const row=objective(w,false,op);
 if(row.reason)return lead+'进行中。'+row.progress+'。'+row.reason+'。';
 let next=q===140?(row.destination==='guild'?'返回'+belle+'交付。':'前往'+tree+'。每次随机采得一个，未熟和熟透的都不能入药。'):
  q===141?(row.destination==='guild'?'返回'+belle+'确认。':'阅读'+stone+'，选择「恩，看过内容了」，再回贝乐处核对。'):
  row.destination?'送到'+box+'，无需再回贝乐处。':'请核对背包和仓库。';
 if((q!==140||row.destination==='guild')&&crosses(w.player,q))next+='预计交付后升级。';
 return lead+'进行中。'+row.progress+'。'+next;
}
const api=Object.freeze({profile,candidate,recognizes,menu,plan,pets,eligible,extras,trackText,trackObjectives,receipt,preview,describe,objective,progress,fruitObjective,fruitText});
root.QuestGuildLate=api;
if(typeof module==='object'&&module.exports)module.exports=api;
})(typeof window==='object'?window:globalThis);
