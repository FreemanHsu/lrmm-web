'use strict';
// Pure native-path reconstruction. Actual DOM is not fabricated or queried.
const fs=require('fs'),path=require('path'),N=require('../../web/navigation.js');
const input=JSON.parse(fs.readFileSync(path.join(__dirname,'geometry-input.json')));
const out=input.map(s=>{
 const nav=new N.Navigation(256,256,Buffer.from(s.collision.flags_b64,'base64'));
 const bytes=Buffer.from(s.collision.metadata_b64,'base64');
 const attr=p=>bytes.readUInt16LE(2*(p.x*256+p.y));
 const assumedLocal=s.latest.target;
 return {label:s.label,bridge_ms:s.bridge_ms,local_assumption:'completed prior normal segment target; not raw server arrival',local:assumedLocal,reported:s.latest.cell,
 monsters:s.monsters.map(e=>({key:e.key,entry_generation:e.entry_generation,cell:e.cell,target:e.target,distance:Math.max(Math.abs(assumedLocal[0]-e.cell[0]),Math.abs(assumedLocal[1]-e.cell[1])),paths:[e.cell,...(e.target?[e.target]:[])].flatMap(to=>[assumedLocal,s.latest.cell].map(from=>{const p=nav.findNative({x:from[0],y:from[1]},{x:to[0],y:to[1]},0);return {from,to,status:p.status,points:p.path.length,foreign_metadata:p.path.filter(v=>attr(v)>=100).map(v=>({cell:[v.x,v.y],attribute:attr(v)})),qualifies:p.status==='ok'&&p.path.length>0&&p.path.length<=25&&p.path.every(v=>attr(v)<100)};}))}))};
});
fs.writeFileSync(path.join(__dirname,'geometry-result.json'),JSON.stringify(out,null,2)+'\n');console.log(JSON.stringify(out));
