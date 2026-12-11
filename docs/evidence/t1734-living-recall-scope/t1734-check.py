"""Finite pure candidate checks. New 21/75/17 entry and all HTTP/UI are synthetic.
Original948 values are observed; future persistence/entry authorization is not.
"""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
import ast,hashlib,importlib.util,inspect,json,struct,sys,unittest
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sys.path[:0]=[str(R/'tests/browser'),str(R/'tests/unit'),str(R/'gateway')]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
fx=load('t1734_fixture',R/'var/t1635/fixture.py')
g=load('t1734_assets',D/'fireball_growth_assets.py')
l=load('t1734_ledger',D/'fireball_growth_motion_ledger.py')
f=load('t1734_flow',D/'fireball_growth_once.py')
oldg=load('t1734_old_assets',D/'fireball_growth_assets.py.before') if False else None
# SourceFileLoader is needed for immutable .before suffixes.
def before(name,filename):
 import importlib.machinery
 loader=importlib.machinery.SourceFileLoader(name,str(D/(filename+'.before')));spec=importlib.util.spec_from_loader(name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m);return m
oldg=before('t1734_before_assets','fireball_growth_assets.py')
oldl=before('t1734_before_motion','fireball_growth_motion_ledger.py')
oldf=before('t1734_before_flow','fireball_growth_once.py')
actual=json.loads((R/'var/t1730-growth01/report.json').read_text())
actual_state=next(x['state']for x in reversed(actual['steps'])if x.get('step')=='root_failed_current_candidate_unvalidated')
actual_pet=deepcopy(actual_state['world']['pets']['0:0'])
assert (actual_state['epoch'],actual_pet['level'],actual_pet['hp'],actual_pet['stats'][11],actual_pet['max_hp'],actual_pet['stats'][13],actual_pet['experience'])==(948,21,75,17,196,60,'82869')
(D/'observed-scope.json').write_text(json.dumps(dict(actual=True,original_status=actual['status'],epoch=948,selected={k:actual_pet[k]for k in('resource','level','experience','hp','max_hp','stats','variant')},future_entry_verified=False),indent=2)+'\n')
fx.growth=g;fx.ledger=l
source=inspect.getsource(fx.prepared_fixture)
source=source.replace("raw[1:3]=b'\\x00\\x00';", "raw[1:3]=b'\\x00\\x00';struct.pack_into('<HQQQ',raw,36,actual_pet['level'],int(actual_pet['experience']),int(actual_pet['base_experience']),int(actual_pet['next_experience']));struct.pack_into('<14H',raw,63,*actual_pet['stats']);raw[101]=actual_pet['synergy'];")
source=source.replace(' f.life=fixture.PetLifecycle', " f.s['world']['map']='023'\n for row in f.rows:\n  if row['data'].startswith('66'):\n   wire=bytearray.fromhex(row['data']);struct.pack_into('<H',wire,21,23);row['data']=wire.hex()\n f.life=fixture.PetLifecycle")
fx.actual_pet=actual_pet
exec(compile(source,'synthetic023 active21 using observed948 values','exec'),fx.__dict__)
OPTS=dict(prepared_active=True,map_id='023',recall_only=True)
def setup():
 fixture,entry=fx.prepared_fixture()
 motion=l.MotionLedger(fixture.s,fixture.rows,fixture.events,**OPTS)
 assets=g.GrowthAssets(fixture.s,fixture.rows,fixture.events,entry_check=entry,motion_check=motion.check,**OPTS)
 return fixture,motion,assets

def recall(fixture,motion,assets,body,*,add_bc=True):
 b=deepcopy(fixture.s)
 assets.prewrite('recall',b,body,fixture.rows,fixture.events)
 assets.prewrite('recall',b,body,fixture.rows,fixture.events)
 tracker=fx.PetRecall(body['request_id'],0,fixture.life);reply={**tracker.public(),'status':'pending'}
 p=b['world']['pets']['0:0'];raw=bytearray.fromhex(p['origin']['record_hex']);raw[:2]=b'\x01\x01'
 struct.pack_into('<HQQQ',raw,35,p['level'],int(p['experience']),int(p['base_experience']),int(p['next_experience']))
 struct.pack_into('<14H',raw,62,*p['stats']);raw[100]=p['synergy']
 fixture.send(0x8c)
 frames=([b'\xbc\x00'+struct.pack('<14H',*p['stats'])+bytes([p['synergy']])]if add_bc else[])+[b'\x53\x00',b'\x8e\x00\x01'+bytes(12),b'\x67'+raw]
 for wire in frames:status=fixture.add(wire,tracker)
 fixture.s['world']['pet_operation']={**tracker.public(),'status':status}
 motion.register('recall',b,body,reply,http_status=200)
 return reply

def full_flow(*,bd=False,after_freeze_bd=False):
 fixture,motion,assets=setup();records=[];calls=[]
 class Page:
  def locator(self,selector):
   assert selector in('#pet-recall-source','#pet-recall-preview')
   def select(v):
    calls.append(('select',v))
    if bd:
     fixture.add(b'\xbd\x00\x0a'+struct.pack('<H',77));fixture.add(b'\xbd\x00\x0b'+struct.pack('<H',19))
   return SimpleNamespace(select_option=select,text_content=lambda:'当前首空口袋槽 1')
  def evaluate(self,*a):raise AssertionError('No attack geometry in recall-only')
 class Session:
  page=Page()
  def __init__(self):self.report={'requests':[]}
  def state(self):return deepcopy(fixture.s)
  def save(self):pass
  def panel(self,p):assert p=='pets';calls.append(('panel',p))
  def click(self,selector,path,expected,**kw):
   assert selector=='#pet-recall-confirm' and path==f.RECALL
   body=dict(deepcopy(expected),request_id='synthetic-only-recall')
   if after_freeze_bd:fixture.add(b'\xbd\x00\x0a'+struct.pack('<H',78))
   reply=recall(fixture,motion,assets,body)
   self.report['requests'].append(dict(path=path,body=body,http_status=200))
   return reply
 x=Session()
 hooks=SimpleNamespace(check=lambda stage,b,a,body:assets.check(stage,b,a,body,fixture.rows,fixture.events),rows=lambda s:fixture.rows,events=lambda s:fixture.events,clock=lambda:fixture.t,wait_idle=lambda:None,settle=lambda *a:(_ for _ in ()).throw(AssertionError('No attack settlement')))
 with patch.object(f,'ROOT_REVIEWED',True),patch.object(f.OwnedSession,'snapshot',lambda x,label,s:records.append((label,deepcopy(s)))):
  result=f.run_growth_once(x,hooks=hooks,enabled=True,**OPTS)
 return fixture,motion,assets,result,x,records

class Tests(unittest.TestCase):
 def test_actual948_scope_and_original_rejection(self):
  with self.assertRaises(AssertionError):oldf.fresh_scope(actual_state,**OPTS)
  self.assertIs(f.fresh_scope(actual_state,**OPTS),actual_state)
  fixture,m,a=setup()
  with self.assertRaises(AssertionError):oldl.MotionLedger(fixture.s,fixture.rows,fixture.events,**OPTS)
  with self.assertRaises(AssertionError):oldg.GrowthAssets(fixture.s,fixture.rows,fixture.events,entry_check=lambda *x:None,motion_check=m.check,**OPTS)
 def test_complete_normal_recall_and_pre_ui_naturalBD(self):
  for bd in(False,True):
   with self.subTest(bd=bd):
    fixture,m,a,result,x,records=full_flow(bd=bd)
    self.assertEqual(result['status'],'business_segment_observed');self.assertEqual(result['attack_count'],0)
    self.assertEqual([v['path']for v in x.report['requests']],[f.RECALL]);self.assertEqual(set(m._registered),{'recall'})
    self.assertEqual(set(fixture.s['world']['pets']),{f'1:{i}'for i in range(6)})
    p=fixture.s['world']['pets']['1:1'];self.assertEqual((p['level'],p['hp'],p['stats'][11],p['experience']),(21,77 if bd else 75,19 if bd else 17,'82869'))
    self.assertEqual(a.recall['proof']['receipt']['status'],'confirmed');self.assertIsNone(a.attack);self.assertIsNone(a.summon)
    self.assertFalse(result['persistence_verified'])
    with self.assertRaisesRegex(AssertionError,'Recall-only'):l.MotionLedger.from_checkpoint(m,fixture.s,fixture.rows,fixture.events)
    with self.assertRaises(AssertionError):g.GrowthAssets.from_checkpoint(a,fixture.s,fixture.rows,fixture.events,motion_check=m.check)
    (D/('synthetic-bd-chain.json'if bd else'synthetic-chain.json')).write_text(json.dumps(dict(synthetic=True,future_entry_verified=False,flow=result,recall_proof=a.recall,complete=a.check('complete',a.initial,fixture.s,None,fixture.rows,fixture.events)),indent=2)+'\n')
 def test_post_observation_BD_race_rejects_without_retry(self):
  with self.assertRaisesRegex(AssertionError,'Current full pet prewrite'):full_flow(after_freeze_bd=True)
 def test_scope_types_limits_and_other_modes_unchanged(self):
  fixture,m,a=setup();s=fixture.s
  for field,val in [('level',22),('level',True),('hp',True),('hp',0),('hp',197),('max_hp',196.0),('variant',1),('resource',209)]:
   v=deepcopy(s);v['world']['pets']['0:0'][field]=val
   with self.subTest(field=field,value=val):
    with self.assertRaises(AssertionError):f.fresh_scope(v,**OPTS)
    with self.assertRaises(AssertionError):l.MotionLedger(v,fixture.rows,fixture.events,**OPTS)
  for idx,val in[(11,-1),(11,61),(11,True),(12,0),(13,60.0)]:
   v=deepcopy(s);v['world']['pets']['0:0']['stats'][idx]=val
   with self.assertRaises(AssertionError):f.fresh_scope(v,**OPTS)
  for opts in[dict(prepared_active=True,map_id='003',recall_only=True),dict(prepared_active=False,map_id='023',recall_only=True),dict(prepared_active=True,map_id='023',recall_only=1),dict(prepared_active=True,map_id='023'),dict(prepared_active=True,map_id='023',recall_only=True,wounded023_growth=True)]:
   with self.assertRaises(AssertionError):f.fresh_scope(s,**opts)
  bad=deepcopy(s);bad['world']['player']['hp']-=1
  with self.assertRaises(AssertionError):f.fresh_scope(bad,**OPTS)
 def test_full_guard_rejects_decrease_even_if_restored_and_progression(self):
  for which in('hp','mp','ownerhp','ownermp','xp','bc','mixedwrite','inventory','otherpet','unknown'):
   fixture,m,a=setup();s=deepcopy(fixture.s)
   if which in('hp','mp','ownerhp','ownermp'):
    actor=3 if which.startswith('owner')else 0;idx=11 if which.endswith('mp')else 10
    value=fixture.s['world']['player']['stats'][idx]if actor==3 else fixture.s['world']['pets']['0:0']['stats'][idx]
    fixture.add(bytes([0xbd,actor,idx])+struct.pack('<H',value-1));fixture.add(bytes([0xbd,actor,idx])+struct.pack('<H',value))
   elif which=='xp':fixture.add(b'\xb6\x00'+struct.pack('<Q',82870))
   elif which=='bc':fixture.add(b'\xbc\x00'+struct.pack('<14H',*fixture.s['world']['pets']['0:0']['stats'])+b'\x00')
   elif which=='mixedwrite':fixture.send(0x7a)
   elif which=='inventory':next(iter(fixture.s['world']['inventory']['pocket'].values()))['count']+=1
   elif which=='otherpet':fixture.s['world']['pets']['1:0']['hp']-=1
   else:fixture.add(b'\x01')
   with self.subTest(which=which):
    with self.assertRaises(AssertionError):a.check('recall_eligibility',s,fixture.s,None,fixture.rows,fixture.events)
  fixture,m,a=setup()
  for kind in('attack','summon'):
   with self.assertRaises(AssertionError):a.prewrite(kind,fixture.s,{},fixture.rows,fixture.events)
   with self.assertRaises(AssertionError):m.register(kind,fixture.s,{}, {},http_status=200)
 def test_actual_battle_identity_damage_restored_and_death(self):
  # Production 7C uses battle kind:owner entity, never storage 0:0.
  fixture,m,a=setup();initial=deepcopy(fixture.s);owner=initial['world']['player']['entity_id']
  wire=b'\x7c'+struct.pack('<HHBHH',(4<<13)|9,owner,0,2,0)
  self.assertEqual(g.attack_event(wire,owner)['target'],'0:'+str(owner))
  fixture.add(wire);fixture.add(b'\xbd\x00\x0a'+struct.pack('<H',75))
  self.assertEqual(fixture.s['world']['pets']['0:0']['hp'],75)
  with self.assertRaisesRegex(AssertionError,'Recall-only owned damage stop'):a.check('recall_eligibility',initial,fixture.s,None,fixture.rows,fixture.events)
  def gate(path):
   tree=ast.parse(path.read_text())
   node=next(n for n in ast.walk(tree)if isinstance(n,ast.If)and ast.unparse(n.test)=='self.recall_only'and any(isinstance(q,ast.Name)and q.id=='recall_bc_count'for q in ast.walk(n)))
   fn=ast.FunctionDef(name='gate',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=x)for x in('self','logical','recall')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=node.body,decorator_list=[])
   ns=dict(require=g.require,equal=g.equal,parse_pet_control=g.parse_pet_control,attack_event=g.attack_event)
   exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'exact recall-only gate','exec'),ns);return ns['gate']
  old=gate(D/'fireball_growth_assets.pre-battle-id-fix.py');new=gate(D/'fireball_growth_assets.py')
  death=b'\x6e'+struct.pack('<H',owner)+bytes([1,20,20])+bytes(5)
  raw=lambda b:dict(epoch=initial['epoch'],received_ms=initial['bridge_ms']+1,data=b.hex())
  for kind,body in [('7C',wire),('7B',b'\x7b'+struct.pack('<HBHH',(4<<13)|owner,0,2,0)),('6E',death)]:
   with self.subTest(kind=kind):
    old(a,[raw(body)],None)
    with self.assertRaisesRegex(AssertionError,'Recall-only owned (damage|death) stop'):new(a,[raw(body)],None)
  # B8 and owner BC are not a permitted way to hide post-fresh mutations.
  ownerbc=b'\xbc\x03'+struct.pack('<14H',*initial['world']['player']['stats'])+bytes(3)
  for body in (b'\xb8\x00',b'\xb6\x03',b'\x46\x03\x00',ownerbc):
   with self.assertRaises(AssertionError):new(a,[raw(body)],None)
  (D/'battle-identity-correction.json').write_text(json.dumps(dict(synthetic=True,owner_entity_id=owner,production_target=g.attack_event(wire,owner)['target'],old_gate_missed=['7C','7B','6E'],corrected_gate_rejects=True,final_hp_restored=75),indent=2)+'\n')
 def test_actual942_same_value_BC_counterexamples_use_new_gate(self):
  old=load('t1734_bc942',R/'var/t1715/check.py')
  tree=ast.parse((D/'fireball_growth_assets.py').read_text())
  node=next(n for n in ast.walk(tree)if isinstance(n,ast.If)and ast.unparse(n.test)=='self.recall_only'and any(isinstance(q,ast.Name)and q.id=='recall_bc_count'for q in ast.walk(n)))
  fn=ast.FunctionDef(name='gate',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=x)for x in('self','logical','recall')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=node.body,decorator_list=[])
  ns=dict(require=g.require,equal=g.equal,parse_pet_control=g.parse_pet_control,attack_event=g.attack_event)
  exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'current candidate exact gate','exec'),ns)
  old.ns=ns;old.candidate=g;old.ledger=l;old.D=D
  old.Tests('test_exact_gate_rejects_unbound_duplicate_changed_and_outside_BC').test_exact_gate_rejects_unbound_duplicate_changed_and_outside_BC()
 def test_original_actual942_complete_proof_identical(self):
  old=load('t1734_actual942',R/'var/t1715/check.py');old.ledger=oldl
  _,_,baseline=old.replay(oldg);old.ledger=l
  _,_,changed=old.replay(g);self.assertEqual(baseline,changed)
  (D/'actual942-replay.json').write_text(json.dumps(dict(actual=True,original_status='failed',candidate_complete_proof_equal=True,proof_count=len(changed['proofs']),raw_report_rewritten=False,full_assets_verified=all(v['full_assets_verified']for v in changed['proofs'])),indent=2)+'\n')
 def test_old_default_actual_replays_equal(self):
  import test_fireball_growth_actual_replay as old
  for folder,prepared in [('t1641-normal-active-recall',True),('t1647-first-slot2-growth',False)]:
   old.GrowthAssets=oldg.GrowthAssets;old.MotionLedger=oldl.MotionLedger;baseline=old.replay(folder,prepared)
   old.GrowthAssets=g.GrowthAssets;old.MotionLedger=l.MotionLedger;changed=old.replay(folder,prepared)
   self.assertEqual(baseline.proofs,changed.proofs)
if __name__=='__main__':unittest.main(verbosity=2)
