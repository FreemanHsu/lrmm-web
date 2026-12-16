/* NPC250 / quest 139. Read progress from the complete current bag, never kills or ground items. */
(function(root){
'use strict';
const profile=Object.freeze({quest:139,map:'057',name:'贝乐 合成员',title:'勇士工会任务第2阶段',accept:62,submit:72});
const deliveryMenu='收集10张拳击兔的皮，这很容易...你做到了吗？';
const deliveryText='我已经收到了10张拳击兔的皮。这是给你的薪酬，这是不是不够，但是对于新人来说已经足够了。不要失望，当你达到更高等级的时候，你会得到更多的回报的，好好努力';
const menuText='哇，你很幸运的，我们为新人准备了一些东西，但是，是什么呢？你想拥有它们吗？';
const acceptText='OK。马吉利塔的一个暴发户想用怪物的皮制作地毯。但是他需要的是一种特殊怪物的皮——拳击兔的皮。所以你的任务是到彼斯克罗猎杀拳击兔收集10张拳击兔的皮。祝你好运。';
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const validRow=(r,id,text)=>object(r)&&r.id===id&&r.text===text&&r.text_encoding_valid===true;
function menu(d,action=d?.options?.[0]?.id===72?'submit':'accept'){
 const [text,id,label]=action==='submit'?[deliveryMenu,72,'是的']:[menuText,62,'想啊'];
 return object(d)&&d.resource===250&&d.text===text&&d.text_encoding_valid===true&&
  Array.isArray(d.items)&&d.items.length===2&&validRow(d.items[0],0,text)&&validRow(d.items[1],id,label)&&
  Array.isArray(d.options)&&d.options.length===1&&validRow(d.options[0],id,label);
}
const hash=s=>typeof s==='string'&&/^[0-9a-f]{64}$/.test(s);
const validRoster=(r,removing=false)=>object(r)&&Object.keys(r).length===2&&Number.isSafeInteger(r.revision)&&r.revision>=0&&
 object(r.slots)&&Object.keys(r.slots).length<=(removing?20:19)&&Object.entries(r.slots).every(([key,t])=>
 /^1:(?:[0-9]|1[0-9])$/.test(key)&&Array.isArray(t)&&t.length===3&&Number.isSafeInteger(t[0])&&
 t[0]>0&&t[0]<=r.revision&&Number.isSafeInteger(t[1])&&t[1]>=0&&t[1]<=r.revision&&hash(t[2]));
function roster(w){
 if(w?.pets_snapshot_complete!==true||!object(w.pets))return null;
 const slots={};
 for(const [key,p] of Object.entries(w.pets)){
  if(!object(p)||p.storage!==1||key!=='1:'+p.slot)return null;
  slots[key]=[p.generation,p.projection_revision,p.origin?.raw_hash];
 }
 return {revision:w.pet_roster_revision,slots};
}
function firstFree(r){
 let slot=0;while(Object.hasOwn(r.slots,'1:'+slot))slot++;
 return slot;
}
const hides=inventory=>Object.values(inventory.pocket).filter(r=>r?.item===4418).sort((a,b)=>a.slot-b.slot);
const ordinary=x=>['option','option_level','duration','synergy','synergy_level'].every(k=>x[k]===0);
const counter=s=>typeof s==='string'&&/^(0|[1-9][0-9]{0,19})$/.test(s)&&BigInt(s)<(1n<<64n);
function blocked(hero,inventory,r){
 const rows=hides(inventory);
 if(rows.reduce((s,x)=>s+x.count,0)!==10||rows.some(x=>!Number.isInteger(x.count)||x.count<1||!ordinary(x)))return '仅支持背包恰好有 10 张普通莱皮恩的皮时交付。';
 if(!validRoster(r))return '请先收回出战宠物，保留一个口袋空位并等待同步。';
 if(![hero?.experience,hero?.next_experience].every(counter))return '请等待角色经验同步。';
 if(BigInt(hero.experience)+8000n>=BigInt(hero.next_experience))return '奖励会触发升级，请先正常练级，升至下一级后再核对。';
 return '';
}
// The host separately validates the complete expected asset shape and hero fields.
function eligible(action,expected){
 const q=expected?.quests,h=expected?.hero;
 if(!object(q)||q['138']!==2||[140,141,142].some(id=>Object.hasOwn(q,id))||
    !Number.isSafeInteger(h?.level)||h.level<15||h.level>65535)return false;
 if(action==='accept')return !Object.hasOwn(q,139)&&!Object.hasOwn(expected,'roster');
 return action==='submit'&&q['139']===1&&object(expected.inventory?.pocket)&&
  blocked(h,expected.inventory,expected.roster)==='';
}
// The host checks exact receipt keys, operation identity and observed dialog shape.
function receipt(op){
 const submit=op.action==='submit',text=submit?deliveryText:acceptText;
 if(op.status==='rejected'||!['accept','submit'].includes(op.action)||op.quest!==139||
    submit&&!eligible('submit',op.expected))return false;
 const o=op.observed;
 if(o===null)return op.status!=='confirmed';
 if(!op.write_started||!object(o))return false;
 if(o.quest!==null&&(o.quest?.quest!==139||o.quest?.state!==(submit?2:1)))return false;
 if(o.dialog!==null&&(o.dialog?.npc!==op.npc||o.dialog.text!==text||o.dialog.text_encoding_valid!==true||
    !Array.isArray(o.dialog.items)||o.dialog.items.length!==1||!validRow(o.dialog.items[0],0,text)))return false;
 if(submit){
  const p=o.pet,e=op.expected,rows=hides(e.inventory);
  if(p!==null&&(!object(p)||Object.keys(p).length!==6||p.storage!==1||p.resource!==101||p.level!==18||
      p.variant!==1||p.slot!==firstFree(e.roster)||!hash(p.raw_hash)))return false;
  if(o.experience!==null&&o.experience!==String(BigInt(e.hero.experience)+8000n))return false;
  if(!Array.isArray(o.consumed)||o.consumed.length>rows.length||o.consumed.some((r,i)=>!object(r)||
     Object.keys(r).length!==Object.keys(rows[i]).length||Object.keys(rows[i]).some(k=>r[k]!==rows[i][k])))return false;
  if(op.status==='confirmed'&&(!p||!o.experience||o.consumed.length!==rows.length))return false;
 }
 return op.status!=='confirmed'||!!(o.quest&&o.dialog);
}
const where='马吉利塔（057）贝乐（70，151）';
// The tracker and the status line must agree even between individual asset deltas.
function tracking(world,uncertain){
 const q=world.quests,h=world.player,rows=hides(world.inventory);
 const count=rows.reduce((s,x)=>s+x.count,0);
 const stop=(goal,advice)=>({count,goal,advice,destination:null});
 if(uncertain)return stop('核对任务结果','请先核对工会任务结果，暂未开放交付。');
 if(q[138]!==2||q[139]!==1||[140,141,142].some(id=>Object.hasOwn(q,id)))
  return stop('核对任务记录','请核对勇士工会前后阶段记录。');
 if(!Number.isInteger(h?.level)||h.level<15||h.level>65535)return stop('核对等级','请确认角色已达到 15 级。');
 if(count<10&&rows.every(ordinary))return {count,goal:'拳击兔',destination:'boxing-rabbit',
  advice:'前往彼斯克罗（025）击败 18 级拳击兔并拾取，按当前背包计数。'};
 const reason=blocked(h,world.inventory,roster(world));
 return reason?stop('核对交付条件',reason):{count,goal:'贝乐',destination:'guild',advice:`返回${where}，选择「是的」预览交付。`};
}
function progress(world,inventoryComplete,uncertain=false){
 if(world?.quests_snapshot_complete!==true||!object(world.quests)||world.quests['138']!==2)return '';
 const state=world.quests['139'];
 if(state===undefined)return `${profile.title}需要 15 级，可向${where}询问。`;
 if(state===2)return uncertain?'本次任务日志显示第二阶段已完成，扣料与奖励仍待核对。':`${profile.title}已完成，以当前任务日志为准。`;
 if(state!==1)return '勇士工会第二阶段进度待核对。';
 const prefix=profile.title+'进行中。';
 if(inventoryComplete!==true||!object(world.inventory?.pocket))return prefix+'等待背包完整同步。';
 const rows=Object.values(world.inventory.pocket).filter(r=>r?.item===4418);
 if(rows.some(r=>!Number.isInteger(r.count)||r.count<1||r.count>65535))return prefix+'请同步背包核对材料。';
 const {count,advice}=tracking(world,uncertain);
 return `${prefix}莱皮恩的皮（拳击兔的皮）${count} / 10。`+advice;
}
function deliveryPreview(expected){
 const locations=hides(expected.inventory).map(i=>`槽位 ${i.slot} × ${i.count}`).join('、');
 return `交付「${profile.title}」将扣除 10 张莱皮恩的皮（${locations}）。预计获得 8000 经验，18 级拳击兔核心进入宠物口袋 ${firstFree(expected.roster)}。奖励可能分开发放，提交后无法撤销，结果未明时请勿重试。`;
}
const preview='接取「勇士工会任务第2阶段」。前往彼斯克罗（025）寻找拳击兔，收集 10 张莱皮恩的皮。本次接取不扣材料，不领取奖励。';
const api=Object.freeze({profile,eligible,menu,receipt,progress,tracking,preview,deliveryPreview,roster,validRoster,firstFree});
root.QuestGuildHunt=api;
if(typeof module==='object'&&module.exports)module.exports=api;
})(typeof window==='object'?window:globalThis);
