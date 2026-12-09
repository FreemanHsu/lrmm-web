/* Pure fixed-eight geometry. No arrival claim or skill-send authorization. */
(function(root){
'use strict';
function cell(value,width,height){
 if(!Array.isArray(value)||value.length!==2||!Number.isInteger(value[0])||!Number.isInteger(value[1])
  ||value[0]<0||value[0]>=width||value[1]<0||value[1]>=height)return null;
 return [value[0],value[1]];
}
const distance=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
function evaluate(motion,destination,flags,attrs,width,height){
 if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||width>256||height<1||height>256
  ||!(flags instanceof Uint8Array)||!(attrs instanceof Uint16Array||Array.isArray(attrs))
  ||flags.length!==width*height||attrs.length!==width*height
  ||motion===null||typeof motion!=='object'||Array.isArray(motion))return null;
 // Index iteration rejects holes in ordinary arrays, too.
 for(let i=0;i<attrs.length;i++)if(!Number.isInteger(attrs[i])||attrs[i]<0||attrs[i]>65535)return null;
 const current=cell(motion.cell,width,height),target=cell(motion.target,width,height);
 destination=cell(destination,width,height);
 if(!current||!target||!destination||distance(current,target)===0)return null;
 for(const p of [current,target]){
  const index=p[0]*height+p[1];
  if((flags[index]&1)!==0||attrs[index]>=100||distance(p,destination)>8)return null;
 }
 const dx=Math.abs(current[0]-target[0]),dy=Math.abs(current[1]-target[1]),d=Math.max(dx,dy);
 let score=d,bound=d,checked=2;
 if(d>1){
  // Same sufficient range condition as movement_guard.reported_near.
  score=d+dx+dy;bound=Math.floor(score/2);
  if(distance(target,destination)+bound>8)return null;
  const left=target[0]-bound,right=target[0]+bound,top=target[1]-bound,bottom=target[1]+bound;
  if(left<0||right>=width||top<0||bottom>=height)return null;
  for(let x=left;x<=right;x++)for(let y=top;y<=bottom;y++)if(attrs[x*height+y]>=100)return null;
  checked=(2*bound+1)**2;
 }
 return Object.freeze({mode:'reported_motion_envelope',cell:Object.freeze(current),target:Object.freeze(target),
  destination:Object.freeze(destination),native_score:score,bound,checked_cells:checked});
}
const api=Object.freeze({evaluate});
if(typeof module!=='undefined'&&module.exports)module.exports=api;
else root.OwnerMotionEnvelope=api;
})(typeof globalThis!=='undefined'?globalThis:this);
