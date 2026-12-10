/* Pure backing-coordinate selection; no DOM, commands, preferences or timers. */
(function(root){
'use strict';
const integer=v=>Number.isSafeInteger(v)&&v>=0;
const finite=v=>typeof v==='number'&&Number.isFinite(v);
function shape(value,keys){
 if(value===null||typeof value!=='object'||Array.isArray(value))return false;
 const own=Reflect.ownKeys(value);
 return own.length===keys.length&&keys.every(key=>Object.hasOwn(value,key)&&Object.hasOwn(Object.getOwnPropertyDescriptor(value,key),'value'));
}
function list(value,valid){
 if(!Array.isArray(value)||value.length>4||Reflect.ownKeys(value).length!==value.length+1)return false;
 for(let i=0;i<value.length;i++)if(!Object.hasOwn(value,i)||!valid(value[i]))return false;
 return value.every((row,i)=>i===0||row.slot>value[i-1].slot);
}
const xy=p=>shape(p,['x','y'])&&finite(p.x)&&finite(p.y);
const member=p=>shape(p,['slot','generation'])&&integer(p.slot)&&p.slot<=3&&integer(p.generation);
const point=p=>shape(p,['slot','generation','x','y'])&&integer(p.slot)&&p.slot<=3&&integer(p.generation)&&finite(p.x)&&finite(p.y);
const membersCopy=rows=>rows.map(({slot,generation})=>({slot,generation}));
const bounds=(a,b)=>({left:Math.min(a.x,b.x),top:Math.min(a.y,b.y),right:Math.max(a.x,b.x),bottom:Math.max(a.y,b.y)});
function rectangleMembers(start,end,points){
 if(!xy(start)||!xy(end)||!list(points,point))return null;
 const r=bounds(start,end);
 return membersCopy(points.filter(p=>r.left<=p.x&&p.x<=r.right&&r.top<=p.y&&p.y<=r.bottom));
}
function binding(value,points){
 if(!shape(value,['mode','epoch','entry_generation','revision','actors'])||!integer(value.epoch)||!integer(value.entry_generation)||!integer(value.revision)||!list(value.actors,member))return false;
 const count=value.actors.length;
 if(!(value.mode==='none'?count===0:value.mode==='single'?count===1:value.mode==='subset'?count>=2:value.mode==='all'?count===points.length:false))return false;
 return value.actors.every(a=>points.some(p=>a.slot===p.slot&&a.generation===p.generation));
}
function frameCopy(f){
 if(!shape(f,['ready','blocked','binding','points','camera','width','height'])||f.ready!==true||f.blocked!==false||!list(f.points,point)||!f.points.length||!xy(f.camera)||!integer(f.width)||f.width<1||f.width>8192||!integer(f.height)||f.height<1||f.height>8192||!binding(f.binding,f.points))return null;
 return {ready:true,blocked:false,binding:{mode:f.binding.mode,epoch:f.binding.epoch,entry_generation:f.binding.entry_generation,revision:f.binding.revision,actors:membersCopy(f.binding.actors)},
  points:f.points.map(({slot,generation,x,y})=>({slot,generation,x,y})),camera:{x:f.camera.x,y:f.camera.y},width:f.width,height:f.height};
}
function eventValid(e,stage){
 if(!shape(e,['pointerId','button','buttons','x','y','altKey','ctrlKey','metaKey','shiftKey'])||!integer(e.pointerId)||!finite(e.x)||!finite(e.y)||!['altKey','ctrlKey','metaKey','shiftKey'].every(k=>e[k]===false))return false;
 return stage==='update'?(e.button===-1||e.button===2)&&e.buttons===2:e.button===2&&e.buttons===(stage==='begin'?2:0);
}
const endPoint=(e,f)=>({x:Math.min(f.width-1,Math.max(0,e.x)),y:Math.min(f.height-1,Math.max(0,e.y))});
class MemberMarquee {
 #gesture=null;
 begin(event,frame){
  if(this.#gesture){this.cancel();return false}
  const f=frameCopy(frame);
  if(!f||!eventValid(event,'begin')||event.x<0||event.x>f.width-1||event.y<0||event.y>f.height-1){this.cancel();return false}
  const start={x:event.x,y:event.y};
  this.#gesture={pointerId:event.pointerId,frame:f,signature:JSON.stringify(f),start,end:{...start}};
  return true;
 }
 #advance(event,frame,stage){
  const g=this.#gesture,f=frameCopy(frame);
  if(!g||!f||!eventValid(event,stage)||event.pointerId!==g.pointerId||JSON.stringify(f)!==g.signature){this.cancel();return false}
  g.end=endPoint(event,f);return true;
 }
 update(event,frame){return this.#advance(event,frame,'update')}
 finish(event,frame){
  if(!this.#advance(event,frame,'finish'))return {status:'cancelled'};
  const g=this.#gesture;this.cancel();
  if(Math.hypot(g.end.x-g.start.x,g.end.y-g.start.y)<6)return {status:'cancelled'};
  const members=rectangleMembers(g.start,g.end,g.frame.points);
  return members.length?{status:'selected',expected:g.frame.binding,members}:{status:'empty'};
 }
 cancel(){this.#gesture=null}
 get rect(){const g=this.#gesture;return g?bounds(g.start,g.end):null}
}
if(typeof module!=='undefined'&&module.exports)module.exports={rectangleMembers,MemberMarquee};
if(root){root.rectangleMembers=rectangleMembers;root.MemberMarquee=MemberMarquee}
})(typeof window!=='undefined'?window:globalThis);
