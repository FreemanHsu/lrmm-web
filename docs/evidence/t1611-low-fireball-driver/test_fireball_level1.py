"""T1611 synthetic offline boundaries. No browser, account or socket."""
import ast,copy,importlib.util,json,struct,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1611'
sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway'),str(ROOT/'tests/unit')]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
D=load('t1611_candidate',OUT/'candidate/tests/browser/test_fireball_live.py')
OLD=load('t1611_original',OUT/'original-test_fireball_live.py')
from fireball_intent import Fireball
from fireball_profiles import profile
from skill_cast import fireball_damage_alarm
TARGET={'key':'4:23','resource':1,'entry_generation':7}
def state(level=1,mp=15):
 return {'epoch':2,'phase':'online','ready':True,'packet_counts':{'zone:send:100':1,'zone:send:105':1},'fireball_capability':profile(level),'latest':[dict(slot=0,cell=[10,10],target=[10,10],position_valid=True)],'world':{'map':'112','player':{'stats':[1]*11+[mp,73,15],'hp':73,'name':'synthetic','cell':[10,10],'entity_id':1,'budget':4},'pets':{},'inventory':{'pocket':{},'equipment':{}},'skills':[dict(skill=8,level=level,allocated_sp=5 if level==1 else 65)],'skill_points':0,'quests':{},'pets_snapshot_complete':True,'skills_snapshot_complete':True,'quests_snapshot_complete':True,'initial_sections':{'0x44':{}},'entities':{'4:23':dict(TARGET,kind=4,id=23,status=0,hp=100,cell=[11,10])}}}
def alarm(result=1,damage=12):return struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|23,result,8,damage)
def rows(level=1):
 high=17 if level==1 else 132
 return [dict(epoch=2,data=(bytes([0xbd,3,11])+struct.pack('<H',v)).hex()) for v in (high,high-profile(level)['mp_cost'])]+[dict(epoch=2,data=alarm().hex(),redactions=[])]
def public(level=1):
 m=Fireball('actual-model-synthetic',TARGET,15 if level==1 else 130,0,profile=profile(level))
 m.observe_owner_stats({11:(15 if level==1 else 130)-profile(level)['mp_cost']},1)
 m.observe_alarm(fireball_damage_alarm(alarm(),level),2)
 return dict(m.public(),epoch=2)
class LevelOne(unittest.TestCase):
 def test_level_is_authority_not_override(self):
  s=state();before=copy.deepcopy(s);self.assertEqual(D.choose(s,level=1),s['world']['entities']['4:23']);self.assertEqual(s,before)
  for level in (True,1.0,'1',0,2,3,4,6):
   with self.subTest(level=level),self.assertRaises(AssertionError):D.choose(s,level=level)
  for change in (lambda q:q['world']['skills'][0].update(level=0),lambda q:q['world']['skills'][0].update(level=5),lambda q:q['world']['skills'].append(copy.deepcopy(q['world']['skills'][0])),lambda q:q['world']['skills'][0].update(level=True),lambda q:q.update(fireball_capability=profile(5)),lambda q:q['fireball_capability'].update(cooldown_ms=3500),lambda q:q['fireball_capability'].update(level=True),lambda q:q['world']['player']['stats'].__setitem__(11,14)):
   q=copy.deepcopy(s);change(q)
   with self.assertRaises(AssertionError):D.choose(q,level=1)
  self.assertTrue(D.cast_ready(s,level=1));self.assertFalse(D.cast_ready(s))
 def test_default_and_stun_selection_and_raw_outputs_equal(self):
  s=state(5,130);self.assertEqual(D.choose(s),OLD.choose(s))
  rr=rows(5);self.assertEqual(D.proofs(rr,2,TARGET,130),OLD.proofs(rr,2,TARGET,130))
  q=state();q['monster_stun_capability']=dict(skill=4,level=6,target='monster',mp_cost=90,max_distance=8,cooldown_ms=6500,duration_ms=5500);q['world']['skills']=[dict(skill=4,level=6)];q['world']['player']['stats'][11]=90
  self.assertEqual(D.choose(q,stun=True),OLD.choose(q,stun=True))
 def test_raw_level_one_exact_adjacent_debit_and_failure_tail(self):
  rr=rows();r=D.proofs(rr,2,TARGET,15,level=1);self.assertEqual(r['adjacent_mp_debits'][0]['before'],17);self.assertEqual(r['adjacent_mp_debits'][0]['after'],2)
  self.assertEqual(D.proofs(rr,2,TARGET,15)['adjacent_mp_debits'],[])
  self.assertEqual(D.proofs(rr,3,TARGET,15,level=1)['alarms'],[])
  for code in (0,14):
   rr[-1]['data']=alarm(code,65535).hex();r=D.proofs(rr,2,TARGET,15,level=1)
   self.assertEqual(r['alarms'][0]['raw_result'],code);self.assertNotIn('damage',r['alarms'][0])
  rr[-1].update(data=alarm().hex(),redactions=[{'offset':6,'length':2}])
  with self.assertRaises(AssertionError):D.proofs(rr,2,TARGET,15,level=1)
 def test_owner_bc_exact33_and_bd_adjacent_baseline(self):
  def bc(mp):
   stats=[1]*14;stats[10]=73;stats[12]=73;stats[11]=mp;stats[13]=30
   return (b'\xbc\x03'+struct.pack('<14HHB',*stats,74,4)).hex()
  bd=lambda mp:(b'\xbd\x03\x0b'+struct.pack('<H',mp)).hex()
  for seq in ((bc(17),bd(2)),(bd(17),bc(2))):
   rr=[dict(epoch=2,data=b)for b in seq]
   proof=D.proofs(rr,2,TARGET,15,level=1)
   self.assertEqual([(q['before'],q['after'])for q in proof['adjacent_mp_debits']],[(17,2)])
  for bad in (bytes.fromhex(bc(2))[:-2],bytes.fromhex(bc(2))[:-1]+b'\x00'):
   with self.assertRaises(AssertionError):D.proofs([dict(epoch=2,data=bad.hex())],2,TARGET,17,level=1)
  # The old31B path falsely accepted pet-size ownerBC; this changed deliberately.
  malformed=bytes.fromhex(bc(2))[:-2].hex()
  self.assertEqual(len(OLD.proofs([dict(epoch=2,data=malformed)],2,TARGET,67)['adjacent_mp_debits']),1)
 def test_real_model_receipt_bound_to_level_cost_and_generation(self):
  op=public();self.assertEqual(op['status'],'confirmed');D.fireball_receipt(op,2,op['request_id'],TARGET,15,level=1)
  for change in (lambda q:q.update(level=5),lambda q:q['expected'].update(cost=65),lambda q:q['expected'].update(mp=16),lambda q:q['target'].update(entry_generation=8),lambda q:q.update(request_id='old'),lambda q:q.update(epoch=3),lambda q:q.update(level=True)):
   q=copy.deepcopy(op);change(q)
   with self.assertRaises(AssertionError):D.fireball_receipt(q,2,op['request_id'],TARGET,15,level=1)
  m=Fireball('partial',TARGET,15,0,profile=profile(1));m.observe_alarm(fireball_damage_alarm(alarm(),1),1);m.finish('unconfirmed');self.assertEqual(m.public()['status'],'unconfirmed');self.assertFalse(m.public()['mp_observed'])
 def test_prepared_wrong_authority_stops_before_page_or_write(self):
  x=Mock();s=state();s['world']['skills'][0]['level']=0
  with self.assertRaises(AssertionError):D.run_prepared(x,OUT/'never-read',s,level=1)
  self.assertEqual(x.mock_calls,[])
 def test_prepared_flow_actual_model_cost_body_cancel_and_recovery(self):
  start=state();raw_rows=[dict(epoch=2,data='bd030b0000'),dict(epoch=2,data=alarm().hex(),redactions=[])]
  op=public();result=copy.deepcopy(start);result['world']['skill_operation']=op;result['world']['player']['stats'][11]=0;result['packet_counts']['zone:send:152']=1
  recovered=copy.deepcopy(result);recovered['epoch']=3;recovered['packet_counts']={'zone:send:100':1,'zone:send:105':1}
  with tempfile.TemporaryDirectory(dir=OUT)as temp:
   raw=Path(temp)/'raw.ndjson';raw.write_text('')
   class X:
    def __init__(self):self.page=Mock();self.page.evaluate.return_value=True;self.report={'requests':[],'errors':[]};self.current=start;self.extra_sources=();self.source={};self.closed=False
    def save(self):pass
    def panel(self,*a):pass
    def shot(self,*a):pass
    def state(self):return self.current
    def snapshot(self,label,state=None):return self.current if state is None else state
    def click(self,selector,path,body,**kw):
     self_body=copy.deepcopy(body);self_body['request_id']=op['request_id'];self.report['requests'].append(dict(path=path,body=self_body,http_status=200));self.current=result;raw.write_text(''.join(json.dumps(q)+'\n' for q in raw_rows))
    def wait(self,predicate,**kw):assert predicate(self.current);return self.current
    def write(self,path,body,action,**kw):self.report['requests'].append(dict(path=path,body=body,http_status=200));self.current=recovered
    def close(self):self.closed=True
   x=X()
   with patch.object(D,'source_hashes',return_value={}):D.run_prepared(x,raw,start,level=1)
   self.assertEqual([r['path']for r in x.report['requests']],['/api/skill/fireball','/api/resync'])
   self.assertEqual(x.report['requests'][0]['body']['expected'],{'skill':8,'level':1,'mp':15})
   self.assertTrue(x.report['cancel_zero_POST']);self.assertTrue(x.report['recovery_no_replay']);self.assertTrue(x.closed)
   self.assertEqual(x.report['cast_receipt'],op);self.assertEqual(x.report['raw_proofs']['adjacent_mp_debits'][0]['after'],0)
   self.assertEqual(x.report['status'],'observed_confirmed_requires_asset_review')
 def test_navigation_and_unrelated_skill_unchanged(self):
  a=ast.parse((OUT/'original-test_fireball_live.py').read_text());b=ast.parse((OUT/'candidate/tests/browser/test_fireball_live.py').read_text());functions=lambda t:{n.name:ast.dump(n,include_attributes=False)for n in t.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
  x,y=functions(a),functions(b)
  for name in x.keys()-{'choose','cast_ready','proofs','run'}:self.assertEqual(x[name],y[name],name)
  self.assertEqual(D.PLAN,OLD.PLAN);self.assertEqual(D.INTERIOR_PARTY,OLD.INTERIOR_PARTY)
if __name__=='__main__':
 # Run the existing seven driver checks against candidate, without editing tests.
 sys.modules['test_fireball_live']=D
 legacy=load('t1611_legacy_tests',ROOT/'tests/unit/test_fireball_live_driver.py')
 suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(LevelOne),unittest.defaultTestLoader.loadTestsFromModule(legacy)])
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 (OUT/'checks.json').write_text(json.dumps({'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'synthetic_only':True},indent=2)+'\n')
 raise SystemExit(not result.wasSuccessful())
