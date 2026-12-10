"""Finite synthetic raw/model checks; archived866-derived fresh is NOT actual permission."""
import ast, importlib.util, json, struct, sys, unittest
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_self_effect_family_live as public
# Only test-time installation of the EXACT T1473 pure functions. No fallback in guard.
fragment=ROOT/'var/t1473/owner_pet_positive_mode.py'
names={'owner_pet_positive_equal','owner_pet_positive_target','owner_pet_positive_http_budget','owner_pet_positive_proof'}
t=ast.parse(fragment.read_text());nodes=[n for n in t.body if isinstance(n,ast.FunctionDef) and n.name in names]
assert len(nodes)==4
nodes += [n for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='OWNER_PET_POSITIVE_POSTS' for x in n.targets)]
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(fragment),'exec'),public.__dict__)

def load(name,path):
 s=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
fixture=load('t1475_synthetic_fixture','var/t1436/check.py')
a=load('t1475_assets','var/t1475/owner_pet_positive_assets.py')
from owner_pet_positive_intent import PROFILE,OwnerPetPositive
from skill_cast import skill_alarm

def fresh():
 s,rows,_,_=fixture.new_fixture();s['owner_pet_positive_capability']=deepcopy(PROFILE)
 req=[dict(path='/api/login',body={'select_character':True},http_status=200),
      dict(path='/api/characters/select',body=dict(epoch=s['epoch'],selection_id=1,slot=0,name='arlen1707'),http_status=200)]
 return s,rows,req

def append(s,rows,body):
 n=deepcopy(s);n['bridge_ms']+=10
 row=dict(epoch=n['epoch'],received_ms=n['bridge_ms']-1,data=body.hex())
 key='zone:receive:'+str(body[0]);n['packet_counts'][key]=n['packet_counts'].get(key,0)+1
 if body[0] in (0xbc,0xbd):
  if body[1]<3:
   life=a.preparation_lifecycle(s,rows);life.apply(body,s['epoch'],life.snapshot()['last_sequence']+1)
   n['world']['pets']=a._rows(life.snapshot()['records']);n['world']['pet_roster_revision']=life.snapshot()['revision']
  else:
   p=n['world']['player']
   if body[0]==0xbd:p['stats'][body[2]]=int.from_bytes(body[3:],'little')
   else:p['stats']=list(struct.unpack_from('<14H',body,2));p['free_points']=int.from_bytes(body[30:32],'little');p['budget']=body[32]
   for k,i in (('hp',10),('mp',11),('max_hp',12),('max_mp',13)):
    if k in p:p[k]=p['stats'][i]
 return n,rows+[row]

def cast(s,rows,order='ma'):
 target=public.owner_pet_positive_target(s);mp=s['world']['player']['stats'][11]
 body=dict(epoch=s['epoch'],request_id='12345678-1234-4234-8234-123456789abc',expected=dict(skill=2,level=7,mp=mp),target=target)
 pure=OwnerPetPositive(body['request_id'],target,0,mp=mp,max_mp=s['world']['player']['stats'][13]);n=deepcopy(s);rr=deepcopy(rows)
 packets={'m':struct.pack('<BBBH',0xbd,3,11,mp-60),'a':struct.pack('<BHBHH',0x99,(3<<13)|target['id'],1,2,0)}
 for i,ch in enumerate(order,1):
  n,rr=append(n,rr,packets[ch])
  if ch=='m':pure.observe_stats(dict(enumerate(n['world']['player']['stats'])),i)
  else:pure.observe_alarm(skill_alarm(packets[ch]),i)
 n['world']['skill_operation']=pure.public()|dict(epoch=s['epoch'],started_ms=s['bridge_ms'])
 n['packet_counts']['zone:send:152']=1
 return n,rr,body

class Checks(unittest.TestCase):
 def test_real_complete_entry_two_cast_orders_refresh_no_writes(self):
  for order in ('ma','am'):
   s,r,q=fresh();original=deepcopy((s,r));guard=a.OwnerPetPositiveAssets(s,r);guard.observe(s,r,requests=q)
   n,rr,b=cast(s,r,order);proof=guard.cast_proof(s,n,b,rr);guard.cast=proof
   request=q+[dict(path='/api/skill/owner-pet-positive',body=b,http_status=200)]
   self.assertTrue(guard.observe(n,rr,requests=request)['full_assets_verified'])
   self.assertTrue(guard.observe(deepcopy(n),deepcopy(rr),requests=deepcopy(request))['full_assets_verified'])
   self.assertEqual((s,r),original);self.assertIs(guard.cast_proof,public.owner_pet_positive_proof)
 def test_natural_pets_owner_and_tail_actual_reducer(self):
  s,r,q=fresh();guard=a.OwnerPetPositiveAssets(s,r);guard.observe(s,r,requests=q)
  p=s['world']['pets']['0:0'];n,rr=append(s,r,struct.pack('<BBBH',0xbd,0,11,p['stats'][11]+1))
  guard.observe(n,rr,requests=q)
  end,rr2=append(n,rr,struct.pack('<BBBH',0xbd,0,10,p['stats'][10]+1))
  proof=guard.tail_proof(n,rr2,end_ms=end['bridge_ms'])
  self.assertFalse(proof['full_assets_verified']);self.assertFalse(proof['complete_public_snapshot_after_tail'])
  self.assertEqual(proof['pets'],end['world']['pets']);self.assertEqual(guard.previous,n)
  t,rr3=append(n,rr,struct.pack('<BBBH',0xbd,0,11,p['stats'][11]))
  with self.assertRaises(AssertionError):guard.tail_proof(n,rr3,end_ms=t['bridge_ms'])
 def test_post_cast_owner_natural_gain_then_extra_debit_fails(self):
  s,r,q=fresh();g=a.OwnerPetPositiveAssets(s,r);g.observe(s,r,requests=q);n,rr,b=cast(s,r)
  g.cast=g.cast_proof(s,n,b,rr);q=q+[dict(path='/api/skill/owner-pet-positive',body=b,http_status=200)]
  g.observe(n,rr,requests=q)
  after,rr2=append(n,rr,struct.pack('<BBBH',0xbd,3,11,n['world']['player']['stats'][11]+2));g.observe(after,rr2,requests=q)
  bad,rr3=append(after,rr2,struct.pack('<BBBH',0xbd,3,11,after['world']['player']['stats'][11]-60))
  with self.assertRaises(AssertionError):g.observe(bad,rr3,requests=q)
 def test_exact_all_assets_and_origin_not_masked(self):
  s,r,q=fresh();g=a.OwnerPetPositiveAssets(s,r);g.observe(s,r,requests=q)
  edits=[lambda x:x['world']['player'].__setitem__('gold',1),lambda x:x['world']['player'].__setitem__('experience',1),
    lambda x:x['world'].__setitem__('skill_points',999),lambda x:x['world']['skills'][0].__setitem__('level',0),
    lambda x:x['world']['player'].__setitem__('budget',99),lambda x:x['world'].__setitem__('quests',{}),
    lambda x:x['world']['initial_sections']['0x44'].__setitem__('payload_hex','00'),
    lambda x:x['world']['pets']['0:1'].__setitem__('generation',99),
    lambda x:x['world']['pets']['1:1'].__setitem__('record_hex','00'*120),
    lambda x:next(iter(x['world']['inventory']['equipment'].values())).__setitem__('option',255)]
  for edit in edits:
   bad=deepcopy(s);edit(bad)
   with self.subTest(edit=repr(edit)),self.assertRaises(AssertionError):g.observe(bad,r,requests=q)
  for group,records in s['world']['inventory'].items():
   for slot,item in records.items():
    if (group,item['item']) in a.g.EXISTING_TIMERS:
     bad=deepcopy(s);bad['world']['inventory'][group][slot]['duration']-=1
     with self.assertRaises(AssertionError):g.observe(bad,r,requests=q)
 def test_real_pet_wrong_stats_mp_budget_and_timer_rejected(self):
  s,r,q=fresh();g=a.OwnerPetPositiveAssets(s,r);g.observe(s,r,requests=q)
  for actor,index,delta in ((0,11,-1),(1,10,-1),(2,4,1),(0,13,1)):
   n,rr=append(s,r,struct.pack('<BBBH',0xbd,actor,index,s['world']['pets']['0:'+str(actor)]['stats'][index]+delta))
   with self.assertRaises(AssertionError):g.observe(n,rr,requests=q)
  for change in ('synergy','budget','timer'):
   n=deepcopy(s);p=n['world']['pets']['0:0']
   if change=='timer':p['equipment_durations'][0]-=1
   else:p[change]+=1
   with self.assertRaises(AssertionError):g.observe(n,r,requests=q)
 def test_unknown_packet_clock_counter_extra_request_and_foreign_entry(self):
  s,r,q=fresh();g=a.OwnerPetPositiveAssets(s,r);g.observe(s,r,requests=q)
  for packet in (b'\x45\x00',b'\x85\x00',b'\x75\x00'):
   n,rr=append(s,r,packet)
   with self.assertRaises(AssertionError):g.observe(n,rr,requests=q)
  for edit in (lambda n:n.__setitem__('epoch',901),lambda n:n.__setitem__('entry_generation',999),
               lambda n:n.__setitem__('bridge_ms',s['bridge_ms']+180001),
               lambda n:n['packet_counts'].__setitem__('zone:send:None',True),
               lambda n:n['packet_counts'].__setitem__('zone:receive:189',True),
               lambda n:n['packet_counts'].__setitem__('zone:send:152',1)):
   n=deepcopy(s);edit(n)
   with self.assertRaises(AssertionError):g.observe(n,r,requests=q)
  with self.assertRaises(AssertionError):g.observe(s,r,requests=q+[dict(path='/api/resync',body={},http_status=200)])
 def test_cast_proof_cannot_hide_pre_cast_asset_changes_or_missing_raw(self):
  s,r,q=fresh();g=a.OwnerPetPositiveAssets(s,r);g.observe(s,r,requests=q)
  n,rr,b=cast(s,r);g.cast=g.cast_proof(s,n,b,rr);q=q+[dict(path='/api/skill/owner-pet-positive',body=b,http_status=200)]
  g.cast['before']['world']['player']['gold']-=1
  with self.assertRaises(AssertionError):g.observe(n,rr,requests=q)
  g.cast=g.cast_proof(s,n,b,rr)
  with self.assertRaises(AssertionError):g.observe(n,rr[:-1],requests=q)
 def test_boundary_ambiguity_and_true_heartbeat(self):
  s,r,q=fresh();g=a.OwnerPetPositiveAssets(s,r);g.observe(s,r,requests=q)
  n=deepcopy(s);n['bridge_ms']+=1;n['packet_counts']['zone:send:None']=1;g.observe(n,r,requests=q)
  bad,rr=append(n,r,struct.pack('<BBBH',0xbd,0,11,s['world']['pets']['0:0']['stats'][11]+1))
  rr[-1]['received_ms']=n['bridge_ms']
  with self.assertRaises(AssertionError):g.observe(bad,rr,requests=q)
  for changed in ([dict(r[0],data='00')]+r[1:], [v for v in r if not v['data'].startswith('68')]):
   with self.assertRaises(AssertionError):a.OwnerPetPositiveAssets(s,changed)

if __name__=='__main__':unittest.main(verbosity=2)
