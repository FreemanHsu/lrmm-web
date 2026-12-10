"""T1504 local synthetic review: real public proof/model/asset reducer, no browser."""
from pathlib import Path
from copy import deepcopy
import ast,hashlib,importlib.util,json,struct,sys,unittest
R=Path(__file__).resolve().parents[2];O=R/'var/t1504';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
paths=['tests/browser/test_self_effect_family_live.py','tests/browser/owner_pet_positive_assets.py','gateway/owner_pet_positive_intent.py','var/t1503/self-family-before-shield-driver.py','var/t1475/owner_pet_positive_assets.py','var/t1475/check.py','var/t1436/check.py']
def hashes():return {p:hashlib.sha256((R/p).read_bytes()).hexdigest()for p in paths}
start=hashes()
def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
import test_self_effect_family_live as public
import owner_pet_positive_assets as a
from owner_pet_positive_intent import PROFILE,SHIELD_PROFILE,OwnerPetPositive
from skill_cast import skill_alarm
fixture=load('t1504_existing_fixture','var/t1436/check.py');oldassets=load('t1504_old_assets','var/t1475/owner_pet_positive_assets.py')
legacy=ast.parse((R/'var/t1475/check.py').read_text());append_node=next(n for n in legacy.body if isinstance(n,ast.FunctionDef)and n.name=='append')
env=dict(deepcopy=deepcopy,struct=struct,a=a);exec(compile(ast.Module(body=[append_node],type_ignores=[]),'<existing T1475 append>','exec'),env);append=env['append']
def fresh(skill=2):
 s,rows,_,_=fixture.new_fixture();s['owner_pet_positive_capability']=deepcopy(PROFILE)
 if skill==7:s['owner_pet_positive_capabilities']=[deepcopy(PROFILE),deepcopy(SHIELD_PROFILE)]
 req=[dict(path='/api/login',body={'select_character':True},http_status=200),dict(path='/api/characters/select',body=dict(epoch=s['epoch'],selection_id=1,slot=0,name='arlen1707'),http_status=200)]
 return s,rows,req

def cast(s,rows,order='ma',*,skill=2,level=7):
 target=public.owner_pet_positive_target(s,skill=skill,level=level);mp=s['world']['player']['stats'][11];cost=public.owner_pet_positive_driver_profile(skill,level)['mp_cost']
 body=dict(epoch=s['epoch'],request_id='12345678-1234-4234-8234-123456789abc',expected=dict(skill=skill,level=level,mp=mp),target=target)
 pure=OwnerPetPositive(body['request_id'],target,0,mp=mp,max_mp=s['world']['player']['stats'][13],skill=skill,level=level);n=deepcopy(s);rr=deepcopy(rows)
 packets={'m':struct.pack('<BBBH',0xbd,3,11,mp-cost),'a':struct.pack('<BHBHH',0x99,(3<<13)|target['id'],1,skill,0)}
 for i,ch in enumerate(order,1):
  n,rr=append(n,rr,packets[ch])
  if ch=='m':pure.observe_stats(dict(enumerate(n['world']['player']['stats'])),i)
  else:pure.observe_alarm(skill_alarm(packets[ch]),i)
 n['world']['skill_operation']=pure.public()|dict(epoch=s['epoch'],started_ms=s['bridge_ms']);n['packet_counts']['zone:send:152']=1
 return n,rr,body

# Reuse eight original asset tests against the public module without importing
# old check.py's injection of obsolete public proof functions. Partial identity
# changes by design; the underlying proof remains the real public function.
class_node=next(n for n in legacy.body if isinstance(n,ast.ClassDef)and n.name=='Checks')
src=ast.get_source_segment((R/'var/t1475/check.py').read_text(),class_node).replace('self.assertIs(guard.cast_proof,public.owner_pet_positive_proof)','self.assertIs(guard.cast_proof.func,public.owner_pet_positive_proof)')
for skill,level in ((2,7),(7,5)):
 class BoundAssets:
  def __new__(cls,*args,**kwargs):return a.OwnerPetPositiveAssets(*args,skill=skill,level=level,**kwargs)
 # Freeze closure values; no asset/proof gate is replaced.
 import types
 proxy=types.SimpleNamespace(**{k:getattr(a,k)for k in dir(a)if not k.startswith('__')})
 proxy.OwnerPetPositiveAssets=lambda *args,_skill=skill,_level=level,**kw:a.OwnerPetPositiveAssets(*args,skill=_skill,level=_level,**kw)
 ns=dict(unittest=unittest,deepcopy=deepcopy,struct=struct,a=proxy,public=public,
         fresh=lambda _skill=skill:fresh(_skill),append=append,
         cast=lambda s,r,order='ma',_skill=skill,_level=level:cast(s,r,order,skill=_skill,level=_level))
 exec(compile(src,'<original T1475 tests on real public helper>','exec'),ns)
 cls=ns['Checks'];cls.__name__='OriginalAssetsSkill'+str(skill);cls.__qualname__=cls.__name__;globals()[cls.__name__]=cls
del cls

class ReviewChecks(unittest.TestCase):
 def test_unrelated_driver_and_asset_functions_unchanged(self):
  oldtext=(R/paths[3]).read_text();newtext=(R/paths[0]).read_text();old=ast.parse(oldtext);new=ast.parse(newtext)
  allowed={'owner_pet_positive_target','owner_pet_positive_proof','run_owner_pet_positive'}
  changed=[]
  for n in old.body:
   if isinstance(n,(ast.FunctionDef,ast.ClassDef)):
    other=next(x for x in new.body if type(x)is type(n)and x.name==n.name)
    if n.name in allowed:changed.append(n.name)
    else:self.assertEqual(ast.dump(n,include_attributes=False),ast.dump(other,include_attributes=False),n.name)
  self.assertEqual(set(changed),allowed)
  self.assertEqual([ast.dump(n,include_attributes=False)for n in old.body if isinstance(n,ast.If)],[ast.dump(n,include_attributes=False)for n in new.body if isinstance(n,ast.If)])
  ao=ast.parse((R/paths[4]).read_text());an=ast.parse((R/paths[1]).read_text());oc=next(n for n in ao.body if isinstance(n,ast.ClassDef));nc=next(n for n in an.body if isinstance(n,ast.ClassDef))
  for n in oc.body:
   if isinstance(n,ast.FunctionDef)and n.name not in ('__init__','_replay'):
    self.assertEqual(ast.dump(n,include_attributes=False),ast.dump(next(x for x in nc.body if isinstance(x,ast.FunctionDef)and x.name==n.name),include_attributes=False),n.name)
 def test_default_two_full_results_identical_to_frozen_guard(self):
  for order in ('ma','am'):
   s,r,q=fresh();old=oldassets.OwnerPetPositiveAssets(s,r);new=a.OwnerPetPositiveAssets(s,r)
   self.assertEqual(old.observe(s,r,requests=q),new.observe(s,r,requests=q))
   n,rr,b=cast(s,r,order);old.cast=old.cast_proof(s,n,b,rr);new.cast=new.cast_proof(s,n,b,rr)
   self.assertEqual(old.cast,new.cast);q=q+[dict(path='/api/skill/owner-pet-positive',body=b,http_status=200)]
   self.assertEqual(old.observe(n,rr,requests=q),new.observe(n,rr,requests=q))
   end,tailrows=append(n,rr,struct.pack('<BBBH',0xbd,3,11,n['world']['player']['stats'][11]+1))
   self.assertEqual(old.tail_proof(n,tailrows,end_ms=end['bridge_ms']),new.tail_proof(n,tailrows,end_ms=end['bridge_ms']))
 def test_seven_wrong_skill_cost_and_body_cannot_prove(self):
  for which in ('skill','cost','body','receipt','missing99'):
   s,r,q=fresh(7);n,rr,b=cast(s,r,skill=7,level=5)
   if which=='skill':rr[-1]['data']=struct.pack('<BHBHH',0x99,(3<<13)|b['target']['id'],1,2,0).hex()
   if which=='cost':rr[-2]['data']=struct.pack('<BBBH',0xbd,3,11,s['world']['player']['stats'][11]-60).hex()
   if which=='body':b['expected'].update(skill=2,level=7)
   if which=='receipt':n['world']['skill_operation'].update(skill=2,level=7)
   if which=='missing99':rr=rr[:-1]
   with self.subTest(which=which),self.assertRaises(AssertionError):public.owner_pet_positive_proof(s,n,b,rr,skill=7,level=5)
 def test_capabilities_closed_and_no_old_fallback_for_seven(self):
  for values in (None,[],[SHIELD_PROFILE,PROFILE],[PROFILE,PROFILE],[dict(SHIELD_PROFILE,mp_cost=60)],[dict(SHIELD_PROFILE,skill=True)]):
   s,r,q=fresh(7);s['owner_pet_positive_capabilities']=deepcopy(values)
   with self.assertRaises(AssertionError):a.OwnerPetPositiveAssets(s,r,skill=7,level=5)
  s,r,q=fresh()
  with self.assertRaises(AssertionError):a.OwnerPetPositiveAssets(s,r,skill=7,level=5)
  for pair in ((7,7),(2,5),(True,7),(7,5.0),(18,1)):
   with self.assertRaises(AssertionError):public.run_owner_pet_positive(None,None,assets=None,skill=pair[0],level=pair[1])
 def test_frozen_selected_profile_does_not_accept_other_cast(self):
  s,r,q=fresh(7);g=a.OwnerPetPositiveAssets(s,r,skill=7,level=5);g.observe(s,r,requests=q)
  n,rr,b=cast(s,r,skill=2,level=7);g.cast=public.owner_pet_positive_proof(s,n,b,rr)
  with self.assertRaises(AssertionError):g.observe(n,rr,requests=q+[dict(path='/api/skill/owner-pet-positive',body=b,http_status=200)])
  # Removing selected capability or changing its cost after construction fails.
  for edit in (lambda n:n.update(owner_pet_positive_capabilities=[PROFILE]),lambda n:n['owner_pet_positive_capabilities'][1].update(mp_cost=60)):
   bad=deepcopy(s);edit(bad)
   with self.assertRaises(AssertionError):g.observe(bad,r,requests=q)
 def test_same_millisecond_natural_before_write_and_no_guard(self):
  s,r,q=fresh(7);n,rr,b=cast(s,r,skill=7,level=5);rr[-2]['received_ms']=s['bridge_ms']
  with self.assertRaises(AssertionError):public.owner_pet_positive_proof(s,n,b,rr,skill=7,level=5)
  # Owner rises after before snapshot, then actual adjacent50MP. Full guard
  # checks real reducer; it does not demand net preimage50 if raw proves rise.
  stats=s['world']['player']['stats'];old=struct.pack('<14H',*stats)
  raw66=next(x for x in r if x['data'].startswith('66'));packet=bytes.fromhex(raw66['data']);self.assertEqual(packet.count(old),1)
  stats[11]-=5;raw66['data']=packet.replace(old,struct.pack('<14H',*stats)).hex()
  if 'mp'in s['world']['player']:s['world']['player']['mp']=stats[11]
  natural,r2=append(s,r,struct.pack('<BBBH',0xbd,3,11,stats[11]+1))
  n,rr,b2=cast(natural,r2,skill=7,level=5);g=a.OwnerPetPositiveAssets(s,r,skill=7,level=5);g.observe(s,r,requests=q)
  g.observe(natural,r2,requests=q);g.cast=g.cast_proof(natural,n,b2,rr)
  self.assertTrue(g.observe(n,rr,requests=q+[dict(path='/api/skill/owner-pet-positive',body=b2,http_status=200)])['full_assets_verified'])
  with self.assertRaises(AssertionError):public.run_owner_pet_positive(None,None,assets=None,skill=7,level=5)

if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
 assert hashes()==start,'Reviewed source changed during bounded check'
 (O/'source-sha256.json').write_text(json.dumps(start,indent=2)+'\n')
 sys.exit(0 if result.wasSuccessful()else 1)
