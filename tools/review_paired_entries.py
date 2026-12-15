"""Compare the paired-door landing predicate to every cell of the two archive layers."""
from collections import defaultdict
import json
import subprocess

from client_terrain_audit import CROSSINGS, ROOT, check, fixture


NODE = r"""
'use strict';
const assert=require('node:assert/strict');
const D=require('./web/daily-route.js');
const pairs=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
let checked=0, inside=0, overlap=0;
for(const {src,dest,doors} of pairs){
 const edges=doors.map(({attr,layer,alternate})=>{
  const e=D.edge(src,dest,alternate);
  assert.equal(e.to,dest);
  assert.equal(e.attr,attr);
  assert.equal(e.arrivalLayer,layer);
  return e;
 });
 // Decode x and y independently of the page's row/index conventions.
 const hits=[0,0];
 for(let y=0;y<256;y++)for(let x=0;x<256;x++){
  let matched=0;
  for(const [i,edge] of edges.entries()){
   const [l,r,t,b]=doors[i].bounds;
   const expected=x>=l&&x<=r&&y>=t&&y<=b;
   if(D.landingMatches(edge,dest,[x,y])!==expected)
    throw Error(JSON.stringify({src,dest,i,x,y,expected}));
   if(expected){hits[i]++;matched++}
   checked++;
  }
  if(matched===2)overlap++;
 }
 assert.deepEqual(hits,doors.map(d=>d.cells));
 inside+=hits[0]+hits[1];
}
assert.equal(checked,16*256*256);
assert.equal(overlap,0);
console.log(JSON.stringify({checked,inside,outside:checked-inside,overlap}));
"""


def audit():
    groups=defaultdict(list)
    for dest in CROSSINGS:
        # fixture checks both the verified server rows and the client region metadata.
        for door in fixture(dest,crossings=True)['arrivals']:
            groups[door['source'],dest].append(door)
    pairs=[]
    for (src,dest),doors in groups.items():
        if len(doors)==1:
            continue
        check(len(doors)==2 and {d['alternate'] for d in doors}=={True,False},'gate pair')
        check(all(d['alternate']==(d['attr'] in CROSSINGS[src]) for d in doors),'return labels')
        pairs.append(dict(src=src,dest=dest,doors=doors))
    check(len(pairs)==8 and all(len(groups.get((p["dest"],p["src"]),()))==2 for p in pairs),'eight directed pairs')
    subprocess.run(['node','--no-sparkplug','-e',NODE],input=json.dumps(pairs),text=True,
                   cwd=ROOT,timeout=120,check=True)


if __name__=='__main__':
    audit()
