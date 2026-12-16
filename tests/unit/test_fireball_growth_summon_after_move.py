"""Archived931 before + synthetic8F/BC from real OwnerPetSession; no live actions.
The route prefix/full asset approval is a required external boundary, not mocked
as a new live success. These tests cover only subsequent motion projection.
"""
from pathlib import Path
from copy import copy,deepcopy
from types import SimpleNamespace
import gzip,hashlib,json,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import fireball_growth_motion as m
from owner_pet_session import OwnerPetSession
from pet_snapshot import PetSnapshot

class Fixture(OwnerPetSession):
 def __init__(self,state,raw,stationary=False):
  self.s=deepcopy(state);self.epoch=self.s['epoch'];self.entry_generation=self.s['entry_generation'];self.world=self.s['world'];self.latest=m.motions(self.s)
  self.rows=m.snapshot_rx_prefix(self.s,raw);self.owner_pets=m.preparation_lifecycle(self.s,self.rows)
  self.world['pet_roster_entry_generation']=self.entry_generation
  if stationary:self.latest[0]['target']=deepcopy(self.latest[0]['cell']) # explicit synthetic legacy stationary comparison only
  self.client=SimpleNamespace(zone=object());self.owner_pet_context=(self.epoch,self.client,self.world,self.client.zone,self.entry_generation)
  self.loaded=True;self.ready=True;self.pending=None;self.motion_proof=True;self.motion_attack_tainted=False
  self.pet_snapshot=PetSnapshot();self.pet_snapshot.finish();self.skill_rx_seq=self.owner_pets.snapshot()['last_sequence'];self.events=[];self.time=self.s['bridge_ms'];self.delay_ms=0
 def emit(self,kind,**data):
  self.s['last_event_id']+=1;self.events.append(dict(id=self.s['last_event_id'],type=kind,epoch=self.epoch,bridge_ms=self.time,**deepcopy(data)))
 def snapshot(self):
  self.s['latest']=list(deepcopy(self.latest).values());self.s['bridge_ms']=self.time+.5;return deepcopy(self.s)
 def summon(self):
  before=self.snapshot();body=dict(epoch=self.epoch,pocket_slot=1,active_slot=0,expected_source=deepcopy(self.world['pets']['1:1']),expected_target=None,request_id='synthetic_931_summon')
  tracker=m.PetSummon(body['request_id'],1,0,self.owner_pets);reply={**tracker.public(),'status':'pending'};src=self.world['pets']['1:1']
  for b in(b'\x8f\x01\x00',struct.pack('<BB14HB',0xbc,0,*src['stats'],src['synergy'])):
   prev=copy(self.owner_pets);self.time+=10;self.skill_rx_seq+=1;self.rows.append(dict(epoch=self.epoch,received_ms=self.time,data=b.hex()))
   k='zone:receive:'+str(b[0]);self.s['packet_counts'][k]=self.s['packet_counts'].get(k,0)+1
   self.observe_owner_pet(b,self.time);status=tracker.observe(b,prev,self.owner_pets,self.epoch,self.skill_rx_seq)
  self.world['pet_operation']={**tracker.public(),'status':status};return before,self.snapshot(),body,reply

def prove(f,v):
 return m.motion_proof(v[0],v[1],f.rows,f.events,v[2],v[3],phase='summon',map_id='023')

class SummonAfterOwnerMoveTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  folder=ROOT/'docs/evidence/t1678-map023-two-gates';pins=json.loads((folder/'PINS.json').read_text())
  def read(name):
   b=(folder/name).read_bytes();assert hashlib.sha256(b).hexdigest()==pins[name]
   return gzip.decompress(b)
  report=json.loads(read('report.json.gz'))
  cls.state=deepcopy(report['root_asset_checks'][-1]['state'])
  cls.rows=[json.loads(x)for x in read('packets.ndjson.gz').splitlines()]
  assert cls.state['epoch']==931 and cls.state['latest'][0]['cell']==[160,159]and cls.state['latest'][0]['target']==[164,151]
 def test_normal75_unequal_preserves_projection_uncertainty(self):
  f=Fixture(self.state,self.rows);v=f.summon();frozen=deepcopy((v,f.rows,f.events));p=prove(f,v)
  self.assertTrue(p['full_motion_verified']);self.assertFalse(p['full_assets_verified']);self.assertFalse(p['server_arrival_verified'])
  seed=p['latest'][1]
  self.assertEqual(seed['cell'],[160,159]);self.assertEqual(seed['target'],[160,159]);self.assertFalse(seed['position_valid'])
  self.assertEqual(seed['position_source'],'owner_projection');self.assertIsNone(seed['deadline']);self.assertEqual(seed['motion_revision'],0)
  self.assertEqual(p['latest'][0],v[0]['latest'][0]);self.assertEqual(frozen,(v,f.rows,f.events))
 def test_false_arrival_and_invalid_owner_rejected(self):
  f=Fixture(self.state,self.rows);v=f.summon()
  for field,value in [('cell',[164,151]),('target',[164,151]),('position_valid',True),('position_source','owner_stationary_report')]:
   with self.subTest(pet_field=field):
    bad=list(deepcopy(v));bad[1]['latest'][1][field]=value
    with self.assertRaises(AssertionError):prove(f,bad)
  for field,value in [('position_valid',False),('position_requires_resync',True)]:
   with self.subTest(owner_field=field):
    bad=list(deepcopy(v));bad[0]['latest'][0][field]=value
    with self.assertRaises(AssertionError):prove(f,bad)
 def test_entry_binding_is_exact_for_both_formats(self):
  f=Fixture(self.state,self.rows);v=f.summon()
  for x in (None,True,f.entry_generation+1):
   with self.subTest(entry=x):
    prior=deepcopy(f.events)
    if x is None:del f.events[0]['entry_generation']
    else:f.events[0]['entry_generation']=x
    with self.assertRaisesRegex(AssertionError,'Exact lifecycle'):prove(f,v)
    f.events=prior
  del v[0]['world']['pet_roster_entry_generation']
  with self.assertRaisesRegex(AssertionError,'Roster must'):prove(f,v)
  del v[1]['world']['pet_roster_entry_generation']
  with self.assertRaisesRegex(AssertionError,'Exact lifecycle'):prove(f,v)
  for e in f.events:del e['entry_generation']
  self.assertTrue(prove(f,v)['full_motion_verified'])
 def test_legacy_stationary_seed_is_unchanged(self):
  f=Fixture(self.state,self.rows,stationary=True);v=f.summon();p=prove(f,v);seed=p['latest'][1]
  self.assertTrue(seed['position_valid']);self.assertEqual(seed['position_source'],'owner_stationary_report')
  self.assertEqual(seed['cell'],seed['target']);self.assertEqual(seed['cell'],v[0]['latest'][0]['cell'])
  self.assertIsNone(seed['deadline']);self.assertEqual(seed['motion_revision'],0);self.assertFalse(p['server_arrival_verified'])

if __name__=='__main__':unittest.main()
