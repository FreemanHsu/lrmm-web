"""Bounded pure preparation checks; no browser, guard substitute or live entry."""
from pathlib import Path
import ast
from copy import deepcopy
import gzip,hashlib,importlib.util,json,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
pure=ROOT/'var/t1469/gateway/owner_pet_positive_intent.py'
assert hashlib.sha256(pure.read_bytes()).hexdigest()=='4511aca3a0911e9192bf617519785c9287f3668aa0435a7cfc4081cee8805ae0'
spec=importlib.util.spec_from_file_location('owner_pet_positive_intent',pure)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
from skill_cast import skill_alarm
from live_owned_session import require
old=(ROOT/'tests/browser/test_self_effect_family_live.py').read_text()
tree=ast.parse(old);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='haste_bc')
env=dict(require=require,deepcopy=deepcopy,json=json,skill_alarm=skill_alarm,__file__=str(HERE/'owner_pet_positive_mode.py'))
exec(compile(ast.Module(body=[fn],type_ignores=[]),'<existing pure haste_bc>','exec'),env)
fragment=(HERE/'owner_pet_positive_mode.py').read_text();exec(compile(fragment,'<T1473 fragment>','exec'),env)
r=json.loads(gzip.decompress((ROOT/'docs/evidence/t1418-remaining-two-actual01/report.json.gz').read_bytes()))
historical=next(x['state'] for x in r['steps'] if x['step']=='before_normal_close')

def setup(order='ma'):
 b=deepcopy(historical);b['owner_pet_positive_capability']=deepcopy(m.PROFILE)
 b['world']['player']['stats'][11]=900 # Explicit synthetic missing60MP scenario, not new actual.
 a=deepcopy(b);target=env['owner_pet_positive_target'](b)
 body=dict(epoch=b['epoch'],request_id='12345678-1234-4234-8234-123456789abc',expected=dict(skill=2,level=7,mp=900),target=target)
 packets={'m':bytes.fromhex('bd030b4803'),'a':struct.pack('<BHBHH',0x99,(3<<13)|target['id'],1,2,0)}
 rows=[dict(epoch=b['epoch'],received_ms=b['bridge_ms']+i,data=packets[ch].hex())for i,ch in enumerate(order,1)]
 op=m.OwnerPetPositive(body['request_id'],target,0,mp=900,max_mp=b['world']['player']['stats'][13])
 for i,ch in enumerate(order,1):
  if ch=='m':op.observe_stats({11:840},i)
  else:op.observe_alarm(skill_alarm(packets['a']),i)
 a['world']['player']['stats'][11]=840;a['bridge_ms']+=len(rows)+1
 a['world']['skill_operation']=op.public()|dict(epoch=b['epoch'],started_ms=b['bridge_ms'])
 return b,a,body,rows

class CandidateTests(unittest.TestCase):
 def test_historical_target_is_selector_evidence_only(self):
  s=deepcopy(historical);s['owner_pet_positive_capability']=deepcopy(m.PROFILE)
  self.assertEqual(env['owner_pet_positive_target'](s),dict(kind=0,id=s['world']['player']['entity_id'],entry_generation=s['entry_generation'],generation=1,resource=543,level=200))
  self.assertLess(s['world']['pets']['0:0']['hp'],s['world']['pets']['0:0']['max_hp'])
 def test_selector_does_not_guess_or_move(self):
  for edit in (lambda s:s.pop('owner_pet_positive_capability'),lambda s:s['world']['pets']['0:0'].update(resource=278),lambda s:s['world']['pets']['0:0'].update(stats_current=False),lambda s:s['latest'][1].update(target=[95,107]),lambda s:s['latest'][1].update(generation=999),lambda s:s['world']['player'].update(type=True)):
   b,*_=setup();edit(b)
   with self.assertRaises((AssertionError,KeyError)):env['owner_pet_positive_target'](b)
 def test_real_model_two_orders_no_effect_proof(self):
  for order in ('ma','am'):
   args=setup(order);old=deepcopy(args);p=env['owner_pet_positive_proof'](*args)
   self.assertEqual(args,old);self.assertFalse(p['raw']['effect_observed'])
   self.assertEqual(p['receipt']['status'],'result_observed');self.assertEqual(len(p['raw']['success99']),1)
 def test_natural_growth_then_adjacent_debit(self):
  b,a,body,rows=setup();start=b['bridge_ms']
  rows.insert(0,dict(epoch=b['epoch'],received_ms=start+.5,data='bd030b8e03')) # 910
  rows[1]['data']='bd030b5203' # 850
  a['world']['player']['stats'][11]=850
  p=env['owner_pet_positive_proof'](b,a,body,rows)
  self.assertEqual([(x['before'][11],x['after'][11],x['debit'])for x in p['raw']['owner_deltas']],[(900,910,False),(910,850,True)])
 def test_missing_wrong_duplicate_alarm_or_debit_rejected(self):
  for change in ('missing_mp','missing99','wrong99','duplicate99','wrongmp','secondmp'):
   b,a,body,rows=setup()
   if change=='missing_mp':rows.pop(0)
   elif change=='missing99':rows.pop()
   elif change=='wrong99':rows[-1]['data']=struct.pack('<BHBHH',0x99,(3<<13)|(1<<10)|body['target']['id'],1,2,0).hex()
   elif change=='duplicate99':rows.append(dict(rows[-1],received_ms=rows[-1]['received_ms']+.1))
   elif change=='wrongmp':rows[0]['data']='bd030b4703'
   else:rows.append(dict(rows[0],received_ms=rows[-1]['received_ms']+.1,data='bd030b0c03'))
   with self.subTest(change=change),self.assertRaises(AssertionError):env['owner_pet_positive_proof'](b,a,body,rows)
 def test_owner_nonvital_budget_current_context_and_future_rows_rejected(self):
  for change in ('stat','budget','epoch','generation','future'):
   b,a,body,rows=setup()
   if change in ('stat','budget'):
    stats=deepcopy(a['world']['player']['stats']);stats[1]+=int(change=='stat')
    packet=b'\xbc\x03'+struct.pack('<14H',*stats)+struct.pack('<HB',a['world']['player']['free_points'],a['world']['player']['budget']+int(change=='budget'))
    rows.append(dict(epoch=b['epoch'],received_ms=rows[-1]['received_ms']+.1,data=packet.hex()))
   elif change=='epoch':a['epoch']+=1
   elif change=='generation':a['world']['pets']['0:0']['generation']+=1
   else:rows[-1]['received_ms']=a['bridge_ms']+1
   with self.subTest(change=change),self.assertRaises(AssertionError):env['owner_pet_positive_proof'](b,a,body,rows)
 def test_unknown_receipt_or_extra_body_is_not_success(self):
  for edit in (lambda a,b:a['world']['skill_operation'].update(status='unconfirmed'),lambda a,b:a['world']['skill_operation'].update(effect_observed=True),lambda a,b:b.update(extra=1),lambda a,b:b['target'].update(generation=99)):
   before,after,body,rows=setup();edit(after,body)
   with self.assertRaises(AssertionError):env['owner_pet_positive_proof'](before,after,body,rows)
 def test_budget_allows_only_four_exact_paths(self):
  req=[dict(path='/api/login',body={'select_character':True},http_status=200),dict(path='/api/characters/select',body=dict(epoch=1,selection_id=1,slot=0,name='arlen1707'),http_status=200)]
  env['owner_pet_positive_http_budget'](req)
  cast=req+[dict(path='/api/skill/owner-pet-positive',body={},http_status=200)]
  env['owner_pet_positive_http_budget'](cast,cast=True)
  env['owner_pet_positive_http_budget'](cast+[dict(path='/api/logout',body={},http_status=200)],final=True)
  for bad in (req+[dict(path='/api/resync',body={},http_status=200)],cast+cast[-1:],req[:1]):
   with self.assertRaises(AssertionError):env['owner_pet_positive_http_budget'](bad,cast=True)
 def test_missing_guard_fails_before_touching_any_object(self):
  with self.assertRaises(AssertionError):env['run_owner_pet_positive'](None,None,assets=None)
  with self.assertRaises(TypeError):env['run_owner_pet_positive'](None,None)
 def test_append_only_no_added_execution_entry(self):
  ft=ast.parse(fragment);self.assertFalse(any(isinstance(n,ast.If)for n in ft.body))
  run=next(n for n in ft.body if isinstance(n,ast.FunctionDef)and n.name=='run_owner_pet_positive')
  for call in (n for n in ast.walk(run)if isinstance(n,ast.Call)):
   if isinstance(call.func,ast.Attribute):self.assertNotIn(call.func.attr,('close','goto','reload','select_owned_character'))
  self.assertNotIn('/api/resync',ast.get_source_segment(fragment,run))
  combined=old[:old.rfind("if __name__ == '__main__':")]+fragment+'\n\n'+old[old.rfind("if __name__ == '__main__':"):]
  newtree=ast.parse(combined)
  for node in tree.body:
   if isinstance(node,(ast.FunctionDef,ast.ClassDef)):
    new=next(n for n in newtree.body if type(n)is type(node)and n.name==node.name)
    self.assertEqual(ast.dump(node,include_attributes=False),ast.dump(new,include_attributes=False))

if __name__=='__main__':unittest.main(verbosity=2)
