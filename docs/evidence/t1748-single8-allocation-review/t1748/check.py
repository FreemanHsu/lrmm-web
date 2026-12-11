"""Clearly synthetic future22/SP>=5 raw entry and allocation. No live acceptance."""
from pathlib import Path
from copy import deepcopy
import importlib.util,sys,struct,unittest,json
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sys.dont_write_bytecode=True;sys.path[:0]=[str(D),str(R/'tests/browser'),str(R/'tests/unit'),str(R/'gateway')]
import skill8_allocation_assets as a
import test_single7_assets as old
from skill_allocation import SkillAllocationIntent
from skill_allocation_profiles import profile
from fireball_profiles import profile as fireball_profile

def fixture(sp=5,level=22):
 s,rows=old.historical();s=deepcopy(s);rows=deepcopy(rows)
 s['world']['map']='023';s['world']['player']['level']=level;s['world']['skill_points']=sp
 for r in rows:
  wire=bytearray.fromhex(r['data'])
  if wire[0]==0x66:struct.pack_into('<H',wire,21,23);struct.pack_into('<H',wire,25,level)
  elif wire[0]==0x46:wire[1:3]=struct.pack('<H',sp)
  r['data']=wire.hex()
 s['skill_allocation_operation']=None;s['fireball_capability']=None
 s['skill_allocation_capabilities']['skills']['8']=profile(8)
 s['last_event_id']=100
 return s,rows

def guard(sp=5):
 s,r=fixture(sp)
 with patch.object(a,'ROOT_REVIEWED',True):g=a.SkillEightAllocationAssets(s,r,enabled=True)
 g.cancelled(s,r);body=g.intent(s)|dict(request_id='17480000-0000-4000-8000-000000000001')
 g.prewrite(s,g.intent(s),r);g.prewrite(s,body,r,dispatch=True)
 return g,s,r,body

def project(s,rows,model,b,events):
 old.append(s,rows,b)
 if b[0]==0x46:s['world']['skill_points']=int.from_bytes(b[1:],'little')
 elif b[0]==0x47:s['world']['skills']=[deepcopy(a.AFTER)if q['skill']==8 else q for q in s['world']['skills']]
 model.observe(b,sequence=len(events)+1);s['skill_allocation_operation']=dict(model.public(),epoch=s['epoch'])
 s['fireball_capability']=fireball_profile(a.single(s['world']['skills'])['level'])
 for kind in('skills_state','skill_allocation_operation'):
  s['last_event_id']+=1;e=dict(type=kind,id=s['last_event_id'],epoch=s['epoch'],bridge_ms=s['bridge_ms'])
  if kind=='skills_state':e.update(skills=deepcopy(s['world']['skills']),skill_points=s['world']['skill_points'],complete=True,fireball_capability=deepcopy(s['fireball_capability']))
  else:e['operation']=deepcopy(s['skill_allocation_operation'])
  events.append(e)

def chain(order=(0x47,0x46),sp=5):
 g,s,r,body=guard(sp);s=deepcopy(s);r=deepcopy(r);events=[]
 s['packet_counts']['zone:send:72']=1
 model=SkillAllocationIntent(body['request_id'],8,5,body['expected'],profile(8),sequence=0)
 probes=[]
 for op in order:
  b=b'\x46'+struct.pack('<H',sp-5)if op==0x46 else bytes.fromhex('47000108010500aabbccdd00')
  project(s,r,model,b,events)
  probes.append(g.observe(s,r,skill_events=events))
 requests=[dict(path=a.PATH,body=deepcopy(body),http_status=200)]
 proof=g.result(s,r,requests=requests,skill_events=events)
 return g,s,r,events,body,proof,probes

class Checks(unittest.TestCase):
 def test_disabled_current20_SP3_and_future_gate(self):
  s,r=fixture()
  with self.assertRaisesRegex(AssertionError,'Disabled'):a.SkillEightAllocationAssets(s,r,enabled=True)
  with patch.object(a,'ROOT_REVIEWED',True):
   with self.assertRaises(AssertionError):a.SkillEightAllocationAssets(s,r)
   for sp,lv in((3,20),(5,20),(4,22),(5,True)):
    x,rr=fixture(sp,lv)
    with self.assertRaises(AssertionError):a.SkillEightAllocationAssets(x,rr,enabled=True)
 def test_full_raw_two_orders_nonzero47_tail_and_remaining_SP(self):
  for order,sp in[((0x47,0x46),5),((0x46,0x47),7)]:
   g,s,r,es,b,p,probes=chain(order,sp)
   self.assertFalse(probes[0]['allocation_confirmed']);self.assertTrue(probes[1]['allocation_confirmed'])
   self.assertEqual(s['world']['skill_points'],sp-5);self.assertEqual(a.single(s['world']['skills']),a.AFTER)
   self.assertTrue(p['proof']['full_assets_verified']);self.assertFalse(p['proof']['persistence_verified'])
   self.assertEqual(s['fireball_capability'],fireball_profile(1))
   (D/('synthetic-'+str(sp)+'-proof.json')).write_text(json.dumps(dict(synthetic=True,future_owner22_not_observed=True,proof=p),indent=2)+'\n')
 def test_cancel_arm_dispatch_once_and_stale_body(self):
  s,r=fixture()
  with patch.object(a,'ROOT_REVIEWED',True):g=a.SkillEightAllocationAssets(s,r,enabled=True)
  bad=[dict(path=a.PATH,body={},http_status=200)]
  with self.assertRaises(AssertionError):g.cancelled(s,r,requests=bad)
  self.assertTrue(g.poisoned)
  for key,value in(('skill',7),('points',True),('epoch',True)):
   g,s,r,b=guard();b[key]=value
   with self.assertRaises(AssertionError):g.prewrite(s,b,r,dispatch=True)
  g,s,r,b=guard()
  with self.assertRaises(AssertionError):g.prewrite(s,b,r,dispatch=True)
 def test_missing_unknown_late_and_wrong_skill_packets_stop(self):
  for mutation in('missing46','missing47','wrongskill','duplicate47','oldtime','badstatus','prior'):
   g,s,r,es,b,p,proofs=chain();g,s0,r0,b0=guard();s=deepcopy(s);r=deepcopy(r);es=deepcopy(es)
   if mutation in('missing46','missing47'):r=[v for v in r if not(v['received_ms']>s0['bridge_ms']and v['data'].startswith('46'if mutation=='missing46'else'47'))]
   elif mutation=='wrongskill':next(v for v in r if v['data'].startswith('47'))['data']='470001070105000000000000'
   elif mutation=='duplicate47':old.append(s,r,bytes.fromhex('470001080105000000000000'))
   elif mutation=='oldtime':next(v for v in r if v['data'].startswith('47'))['received_ms']=s0['bridge_ms']
   elif mutation=='badstatus':s['skill_allocation_operation']['status']='unconfirmed'
   else:s['skill_allocation_operation']['prior_session']=True
   with self.subTest(mutation=mutation):
    with self.assertRaises(AssertionError):g.observe(s,r,skill_events=es)
    self.assertTrue(g.poisoned)
    with self.assertRaises(AssertionError):g.prewrite(s0,b0,r0)
 def test_full_assets_wrong_context_unknown_write(self):
  for field in('gold','budget','inventory','pet','skill','44','epoch','entry','latest','extra_write','new49','duration'):
   g,s,r,b=guard();x=deepcopy(s);rr=deepcopy(r)
   if field in('gold','budget'):x['world']['player'][field]+=1
   elif field in('inventory','duration'):next(iter(x['world']['inventory']['pocket'].values()))['count'if field=='inventory'else'duration']+=1
   elif field=='pet':x['world']['pets']['1:0']['stats'][10]-=1
   elif field=='skill':x['world']['skills'][0]['allocated_sp']+=1
   elif field=='44':x['world']['initial_sections']['0x44']['payload_hex']='00'
   elif field in('epoch','entry'):x['epoch'if field=='epoch'else'entry_generation']+=1
   elif field=='latest':x['latest'][0]['generation']+=1
   elif field=='extra_write':x['packet_counts']['zone:send:152']=1
   else:old.append(x,rr,b'\x49\x08'+bytes(7))
   with self.subTest(field=field):
    with self.assertRaises(AssertionError):g.observe(x,rr)
 def test_skills_state_full_projection_and_http_binding(self):
  for change in('oldskill','capability','missing','epoch','order','http','body'):
   _,s,r,es,b,p,_=chain();g,_,_,_=guard();events=deepcopy(es);requests=[dict(path=a.PATH,body=deepcopy(b),http_status=200)]
   if change=='oldskill':events[0]['skills'][0]['level']+=1
   elif change=='capability':events[0]['fireball_capability']=None
   elif change=='missing':events.pop(0)
   elif change=='epoch':events[0]['epoch']-=1
   elif change=='order':events.reverse()
   elif change=='http':requests[0]['http_status']=500
   else:requests[0]['body']['expected']['skill_points']=6
   with self.subTest(change=change):
    with self.assertRaises(AssertionError):g.result(s,r,requests=requests,skill_events=events)
 def test_real_request_status_completion_and_natural_prewrite(self):
  g,s,r,b=guard();s=deepcopy(s);r=deepcopy(r);s['packet_counts']['zone:send:72']=1
  model=SkillAllocationIntent(b['request_id'],8,5,b['expected'],profile(8),sequence=0)
  s['skill_allocation_operation']=dict(model.public(),epoch=s['epoch'])
  request=dict(path=a.PATH,body=deepcopy(b));g.observe(s,r,requests=[request])
  es=[]
  for wire in(bytes.fromhex('470001080105000000000000'),bytes.fromhex('460000')):project(s,r,model,wire,es)
  request['http_status']=200
  self.assertTrue(g.result(s,r,requests=[request],skill_events=es)['proof']['allocation_confirmed'])
  # Same expected SP does not authorize another arm or changed prior request.
  with self.assertRaises(AssertionError):g.prewrite(s,b,r,dispatch=True,requests=[request])
 def test_natural_owner_BD_and_damage_then_recovered_reject(self):
  s,r=fixture();s['world']['player']['stats'][11]-=1
  for row in r:
   if row['data'].startswith('66'):
    b=bytearray.fromhex(row['data']);struct.pack_into('<H',b,80,s['world']['player']['stats'][11]);row['data']=b.hex()
  with patch.object(a,'ROOT_REVIEWED',True):g=a.SkillEightAllocationAssets(s,r,enabled=True)
  x=deepcopy(s);rr=deepcopy(r);old.append(x,rr,b'\xbd\x03\x0b'+struct.pack('<H',s['world']['player']['stats'][11]+1));x['world']['player']['stats'][11]+=1
  self.assertTrue(g.observe(x,rr)['full_assets_verified'])
  s,r=fixture()
  with patch.object(a,'ROOT_REVIEWED',True):g=a.SkillEightAllocationAssets(s,r,enabled=True)
  old.append(s,r,b'\xbd\x03\x0a'+struct.pack('<H',s['world']['player']['hp']-1));old.append(s,r,b'\xbd\x03\x0a'+struct.pack('<H',s['world']['player']['hp']))
  with self.assertRaises(AssertionError):g.observe(s,r)
if __name__=='__main__':unittest.main(verbosity=2)
