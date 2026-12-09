'use strict';
// Offline geometry only; full target/session/send gates belong to the caller.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const E=require('../../web/owner-motion-envelope.js');
const vectors=JSON.parse(fs.readFileSync(path.join(__dirname,'../fixtures/owner_motion_envelope.json'),'utf8'));
const args=()=>[{cell:[8,8],target:[12,8]},[14,8],new Uint8Array(400),new Array(400).fill(0),20,20];
for(const row of vectors){
 const flags=new Uint8Array(row.width*row.height),attrs=new Array(flags.length).fill(0);
 for(const [x,y,v] of row.flags_patch||[])flags[x*row.height+y]=v;
 for(const [x,y,v] of row.attrs_patch||[])attrs[x*row.height+y]=v;
 for(const a of [attrs,Uint16Array.from(attrs)])
  assert.deepEqual(E.evaluate(row.motion,row.destination,flags,a,row.width,row.height),row.expected,row.name);
}
// Independent original score demonstrates an off-row alternative to the path.
const score=(p,t)=>{const dx=Math.abs(p[0]-t[0]),dy=Math.abs(p[1]-t[1]),d=Math.max(dx,dy);return d<=1?d:d+dx+dy};
assert.equal(score([8,8],[12,8]),8);assert.equal(score([9,9],[12,8]),7);
const alternative=args();assert(E.evaluate(...alternative));alternative[3][9*20+9]=100;assert.equal(E.evaluate(...alternative),null);
for(const [i,values] of [
 [0,[null,undefined,[],{}, {cell:[8,8]}]],
 [1,[null,{},[1],[1,2,3],[true,8],[8.5,8],[NaN,8],[Infinity,8]]],
 [2,[null,[],new Array(400).fill(0),new Uint8Array(399),new Uint8Array(401),new Uint8ClampedArray(400)]],
 [3,[null,new Uint8Array(400),new Array(399).fill(0),new Array(401).fill(0),new Array(400)]],
 [4,[true,false,0,-1,257,20.5,NaN,null,'20']], [5,[true,0,257,20.5,Infinity,null]]]){
 for(const value of values){const a=args();a[i]=value;assert.equal(E.evaluate(...a),null,`invalid argument ${i}`)}
}
for(const field of ['cell','target'])for(const value of [null,[true,8],[8.5,8],[NaN,8],[8],[8,8,8],{x:8,y:8}]){
 const a=args();a[0][field]=value;assert.equal(E.evaluate(...a),null);
}
for(const value of [true,-1,65536,0.5,NaN,null,'0',undefined]){
 const a=args();a[3][399]=value;assert.equal(E.evaluate(...a),null,'all metadata must be exact u16');
}
const a=args(),original=structuredClone(a),result=E.evaluate(...a);assert.deepEqual(a,original);
for(const v of [result,result.cell,result.target,result.destination])assert(Object.isFrozen(v));
assert.throws(()=>{result.bound=0},TypeError);assert.throws(()=>{result.cell[0]=12},TypeError);
a[0].cell[0]=12;a[1][0]=19;a[2][0]=1;a[3][0]=100;
assert.deepEqual([result.cell,result.target,result.destination],[[8,8],[12,8],[14,8]]);
const timing=args();Object.assign(timing[0],{deadline:0,elapsed:999999,rtt:0,reached:true,arrival:true});
assert.deepEqual(E.evaluate(...timing).cell,[8,8]);assert.deepEqual(E.evaluate(...timing).target,[12,8]);
timing[0].target=[8,8];assert.equal(E.evaluate(...timing),null);
// A target record is not an accepted destination; caller must check movement.
const moving=args();moving[1]={cell:[14,8],target:[15,8]};assert.equal(E.evaluate(...moving),null);
const browser={};vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../../web/owner-motion-envelope.js'),'utf8'),browser);
assert.equal(typeof browser.OwnerMotionEnvelope.evaluate,'function');assert(Object.isFrozen(browser.OwnerMotionEnvelope));
console.log(`Owner motion envelope: ${vectors.length} shared vectors plus strict input, score counterexample and immutable-result checks passed (offline)`);
