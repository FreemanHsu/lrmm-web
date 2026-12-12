/* NPC250 / quest 139. Read progress from the complete current bag, never kills or ground items. */
(function(root){
'use strict';
const profile=Object.freeze({quest:139,map:'057',name:'贝乐 合成员',title:'勇士工会任务第2阶段',accept:62});
const menuText='哇，你很幸运的，我们为新人准备了一些东西，但是，是什么呢？你想拥有它们吗？';
const acceptText='OK。马吉利塔的一个暴发户想用怪物的皮制作地毯。但是他需要的是一种特殊怪物的皮——拳击兔的皮。所以你的任务是到彼斯克罗猎杀拳击兔收集10张拳击兔的皮。祝你好运。';
const object=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const validRow=(r,id,text)=>object(r)&&r.id===id&&r.text===text&&r.text_encoding_valid===true;
function menu(d){
 return object(d)&&d.resource===250&&d.text===menuText&&d.text_encoding_valid===true&&
  Array.isArray(d.items)&&d.items.length===2&&validRow(d.items[0],0,menuText)&&validRow(d.items[1],62,'想啊')&&
  Array.isArray(d.options)&&d.options.length===1&&validRow(d.options[0],62,'想啊');
}
// The host separately validates the complete expected asset shape and hero fields.
function eligible(action,expected){
 const q=expected?.quests,h=expected?.hero;
 return action==='accept'&&object(q)&&q['138']===2&&![139,140,141,142].some(id=>Object.hasOwn(q,id))&&
  Number.isSafeInteger(h?.level)&&h.level>=15&&h.level<=65535;
}
// The host checks exact receipt keys, operation identity and observed dialog shape.
function receipt(op){
 if(op.status==='rejected'||op.action!=='accept'||op.quest!==139)return false;
 const o=op.observed;
 if(o===null)return op.status!=='confirmed';
 if(!op.write_started||!object(o))return false;
 if(o.quest!==null&&(o.quest?.quest!==139||o.quest?.state!==1))return false;
 if(o.dialog!==null&&(o.dialog?.npc!==op.npc||o.dialog.text!==acceptText||o.dialog.text_encoding_valid!==true||
    !Array.isArray(o.dialog.items)||o.dialog.items.length!==1||!validRow(o.dialog.items[0],0,acceptText)))return false;
 return op.status!=='confirmed'||!!(o.quest&&o.dialog);
}
function progress(world,inventoryComplete){
 if(world?.quests_snapshot_complete!==true||!object(world.quests)||world.quests['138']!==2)return '';
 const state=world.quests['139'],where='马吉利塔（057）贝乐（70，151）';
 if(state===undefined)return `${profile.title}需要 15 级，可向${where}询问。`;
 if(state===2)return `${profile.title}已完成，以当前任务日志为准。`;
 if(state!==1)return '勇士工会第二阶段进度待核对。';
 const prefix=profile.title+'进行中。';
 if(inventoryComplete!==true||!object(world.inventory?.pocket))return prefix+'等待背包完整同步。';
 const rows=Object.values(world.inventory.pocket).filter(r=>r?.item===4418);
 if(rows.some(r=>!Number.isInteger(r.count)||r.count<1||r.count>10))return prefix+'请同步背包核对材料。';
 const count=rows.reduce((total,r)=>total+r.count,0);
 return `${prefix}莱皮恩的皮（拳击兔的皮）${count} / 10。`+
  (count<10?'前往彼斯克罗（025）击败 18 级拳击兔并拾取，按当前背包计数。':
   `背包材料已齐，请回${where}核对。暂未开放交付。`);
}
const preview='接取「勇士工会任务第2阶段」。前往彼斯克罗（025）寻找拳击兔，收集 10 张莱皮恩的皮。本次接取不扣材料，不领取奖励。';
const api=Object.freeze({profile,eligible,menu,receipt,progress,preview});
root.QuestGuildHunt=api;
if(typeof module==='object'&&module.exports)module.exports=api;
})(typeof window==='object'?window:globalThis);
