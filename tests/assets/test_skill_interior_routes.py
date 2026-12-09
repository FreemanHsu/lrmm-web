"""Real cached113/114 exit cells cannot be selected by ordinary skill surveys."""
import json,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/browser'))
from test_fireball_live import INTERIOR_PARTY

class InteriorRoutes(unittest.TestCase):
 def test_actual_gate_crossing_rejected_and_inner_route_allowed(self):
  for map_id,start,exit_to,inner in [('113',[224,59],[228,59],[220,59]),('114',[30,202],[26,202],[34,202])]:
   world=json.loads((ROOT/'web/maps'/map_id/'world.json').read_text())
   data=dict(world=world,start=start,exit_to=exit_to,inner=inner)
   js="""const fs=require('fs'),{Navigation}=require('./web/navigation.js'),v=JSON.parse(fs.readFileSync(0,'utf8'));
const nav=new Navigation(256,256,Buffer.from(v.world.flags_b64,'base64'));
const a={serverSlot:0,generation:0,cell:{x:v.start[0],y:v.start[1]}},m={slot:0,generation:0,cell:v.start};
const w={liveWorld:{map_collision:{metadata_b64:v.world.metadata_b64}},sim:{player:a,pets:[]},live:{motion:new Map([[0,m]])},nav};
const check=__CHECK__,plan=target=>({actors:[{slot:0,generation:0,target}]});
if(check(w,plan(v.exit_to))||!check(w,plan(v.inner)))throw Error('Original map exit/inner classification differs');
// Every actor and authoritative route matters, not merely owner endpoint.
const pet={serverSlot:1,generation:4,cell:{x:v.start[0],y:v.start[1]}},pm={slot:1,generation:4,cell:v.start};w.sim.pets=[pet];w.live.motion.set(1,pm);
if(check(w,{actors:[...plan(v.inner).actors,{slot:1,generation:4,target:v.exit_to}]}))throw Error('Pet route crossed exit');
w.sim.pets=[];m.cell=v.exit_to;
if(check(w,plan(v.inner)))throw Error('Authoritative path crossed exit');
console.log(JSON.stringify({map:v.world.map,exit_rejected:true,interior_allowed:true,pet_and_reported_guard:true}));""".replace('__CHECK__',INTERIOR_PARTY)
   r=subprocess.run(['node','-e',js],cwd=ROOT,input=json.dumps(data),text=True,capture_output=True)
   self.assertEqual(r.returncode,0,r.stderr);print(r.stdout.strip())

if __name__=='__main__':unittest.main()
