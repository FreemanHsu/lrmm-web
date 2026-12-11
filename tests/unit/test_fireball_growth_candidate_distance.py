"""Synthetic native-geometry fixtures; no new actual attack or server range claim."""
import json,shutil,subprocess,unittest
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/browser'))
import fireball_growth_once as flow
NODE=shutil.which('node') or '/Users/jun/.nvm/versions/node/v24.15.0/bin/node'

class CandidateDistanceTests(unittest.TestCase):
 def evaluate(self, *, cell=(181,143), target=(183,145), reported=(177,140), local=(177,140), limit=8, resource=197, path='ok', length=2, key=None, map_id='023'):
  config=dict(cell=cell,target=target,reported=reported,local=local,resource=resource,path=path,length=length,key=key,map=map_id)
  js='''const cfg=JSON.parse(process.argv[1]),predicate=eval(process.argv[2]);
const a={serverSlot:1,generation:10,cell:{x:cfg.local[0],y:cfg.local[1]},action:null,route:[],segment:null};
global.window={memberSelectionUI:{snapshot:()=>({mode:'single',actors:[{slot:1,generation:10}]})},worldPreview:{
 memberContext:()=>({ready:true}),live:{motion:new Map([[1,{generation:10,cell:cfg.reported}]])},sim:{pets:[a]},
 liveWorld:{map:cfg.map,map_collision:{metadata_b64:Buffer.alloc(131072).toString('base64')},entities:{'4:175':{kind:4,id:175,key:'4:175',resource:cfg.resource,entry_generation:15,hp:80,status:0,cell:cfg.cell,target:cfg.target}}},
 nav:{findNative:(start,goal)=>({status:cfg.path,path:Array.from({length:cfg.length},()=>goal)})}}};
console.log(JSON.stringify(predicate(cfg.key)));
'''
  return json.loads(subprocess.check_output([NODE,'-e',js,json.dumps(config),flow.candidate_for('023',max_distance=limit)],text=True))
 def test_near_current_and_destination_from_both_pet_positions(self):
  result=self.evaluate();self.assertEqual(len(result['candidates']),1)
  self.assertEqual(result['candidates'][0]['distances'],[4,4,6,6])
  self.assertEqual(len(self.evaluate(target=(185,148))['candidates']),1)
  for fields in ({'cell':(186,140)},{'target':(186,140)},{'reported':(169,140)},{'local':(169,140)}):
   with self.subTest(fields=fields):self.assertEqual(self.evaluate(**fields)['candidates'],[])
 def test_recorded966_geometry_is_outside_explicit_eight(self):
  # Coordinates from original966, evaluated in synthetic empty collision only.
  fields=dict(cell=(185,123),target=(181,118))
  self.assertEqual(self.evaluate(**fields)['candidates'],[])
  self.assertEqual(len(self.evaluate(**fields,limit=None)['candidates']),1)
 def test_resource_identity_map_and_native_route_remain_required(self):
  for fields in ({'resource':256},{'key':'4:999'},{'map_id':'003'},{'path':'stalled'},{'length':0},{'length':26}):
   with self.subTest(fields=fields):self.assertEqual(self.evaluate(**fields)['candidates'],[])
 def test_explicit_option_validation_and_default(self):
  self.assertEqual(flow.candidate_for(),flow.CANDIDATE)
  for value in (True,False,0,25,-1,8.0,'8'):
   with self.subTest(value=value):
    with self.assertRaises(AssertionError):flow.candidate_for('023',max_distance=value)
  for value in (1,8,24):self.assertIn(f'd<={value}',flow.candidate_for('023',max_distance=value))

if __name__=='__main__':unittest.main()
