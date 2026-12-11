"""T1724 actual944 replay and explicitly synthetic checkpoint continuation. No live IO."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,importlib.machinery,sys,json,hashlib,struct,unittest,inspect
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sys.path[:0]=[str(R/'tests/browser'),str(R/'tests/unit'),str(R/'gateway')]
def load(name,path):
 sp=importlib.util.spec_from_file_location(name,path,loader=importlib.machinery.SourceFileLoader(name,str(path)));m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
original=load('t1724_assets_original',D/'fireball_growth_assets.py.before')
import fireball_growth_motion_ledger as ledger
import slot2_route023_assets as route
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
from pet_summon import PetSummon
from pet_recall import PetRecall
from owner_motion_commands import OwnerMotionCommands
from owner_pet_session import _rows
candidate=load('t1724_assets',D/'fireball_growth_assets.py')
flow=load('t1724_flow',D/'fireball_growth_once.py')
P=R/'var/t1718-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
assert hashlib.sha256((P/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))

def replay(module,wounded=False):
 fresh=state('fresh_entry');rg=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
 for item in r['root_asset_checks']:assert route.c.raw_equal(rg.observe(item['state'],rows),item['proof'])
 clock=[fresh['bridge_ms']]
 def module_fn(name,path):return module if path=='assets' else ledger if path=='motion' else flow
 ns=dict(module=module_fn,GROWTH='assets',MOTION='motion',SEGMENT='flow',safe_events=lambda o,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
 hook=next(n for n in ast.parse((R/'var/t1718/growth_root.py').read_text()).body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks')
 if wounded:
  for n in ast.walk(hook):
   if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='GrowthAssets':n.keywords.append(ast.keyword(arg='wounded023_growth',value=ast.Constant(True)))
 exec(compile(ast.fix_missing_locations(ast.Module(body=[hook],type_ignores=[])),'actual root hook; optional explicit flag only','exec'),ns)
 o=SimpleNamespace(assets=rg,route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[{}]},save=lambda:None,batch_budget=GrowthBudget(r['clock_start']['monotonic_ms'],map_id='023'))
 ops=r['growth_cycles'][0];initial=state('growth_cycle_0_fresh_candidate_unvalidated');hooks=ns['growth_hooks'](o,initial,cycle_index=0)
 states={x['state']['bridge_ms']:x['state']for x in r['steps']};states.update({x['before']['bridge_ms']:x['before']for x in r['business_prewrite_checks']})
 timeline=[(x['proof']['motion']['after_ms'],1,i,'check',x)for i,x in enumerate(r['root_growth_checks'])]+[(x['before']['bridge_ms'],0,i,'prewrite',x)for i,x in enumerate(r['business_prewrite_checks'])];timeline.sort(key=lambda x:x[:3]);seen=set()
 for t,_,i,kind,item in timeline:
  clock[0]=t
  if kind=='prewrite':
   proof=o.growth.prewrite(item['kind'],item['before'],item['body'],rows,events);assert route.c.raw_equal(proof,item['proof']);continue
  stage=item['stage'];after=states[t];body=None;before=after
  if stage in('fresh','complete'):before=initial
  elif stage=='before_recall':body=dict(epoch=after['epoch'],active_slot=0,expected_source=deepcopy(after['world']['pets']['0:0']))
  elif stage in('summon','before_summon','recall'):
   which='summon'if 'summon'in stage else'recall';before=ops[which]['before'];body=deepcopy(ops[which]['body'])
   if stage.startswith('before_'):body.pop('request_id',None)
  elif stage in('before_attack','attack_observation','settled'):before=ops['attack']['before'];body=ops['attack']['body']
  phase='attack'if stage=='attack_observation'else stage if stage in('summon','recall')else None
  if phase and phase not in seen:
   dispatch=deepcopy(next(x for x in r['dispatch_business']if x['kind']==phase));q=deepcopy(next(x for x in r['requests']if route.c.raw_equal(x['body'],dispatch['body'])))
   o.report.setdefault('dispatch_business',[]).append(dispatch);o.report['requests'].append(q);o.report['growth_cycles'][0][phase]=deepcopy(ops[phase]);seen.add(phase)
  if stage=='settled':hooks.settle(before,after,body,rows,[deepcopy(e)for e in events if e['id']<=after['last_event_id']])
  hooks.check(stage,before,after,body)
 for key in('root_growth_checks','root_settlement_checks','motion_http_registration'):assert route.c.raw_equal(o.report[key],r[key]),key
 last=state('growth_before_close');proof=o.growth.check('complete',initial,last,None,rows,events)
 return SimpleNamespace(assets=o.growth,motion=o.motion,initial=initial,final=last,rows=rows,events=events,proof=proof)

# Production lifecycle + owner seed methods from the existing synthetic fixture.
fx=load('t1724_fx',R/'var/t1635/fixture.py')
# Preserve production producer body, but use the true existing lifecycle sequence
# rather than the old all-synthetic fixture event-list length.
producer=inspect.getsource(fx.fixture.Synthetic.add).replace('seq=len(self.events)+1','seq=self.life.snapshot()["last_sequence"]+1')
exec(compile(__import__('textwrap').dedent(producer),'synthetic producer with real prefix sequence','exec'),fx.fixture.__dict__)
fx.fixture.Synthetic.add=fx.fixture.add
class Continuation(fx.FullFixture):
 def __init__(self,c):
  self.s=deepcopy(c.final);self.rows=deepcopy(c.assets.prefix);self.events=deepcopy(c.assets.events);self.t=self.s['bridge_ms']+1
  self.life=candidate.PetLifecycle(self.s['epoch'])
  for e in self.events:
   if e['type']=='owner_pets':
    wire=next(bytes.fromhex(q['data'])for q in self.rows if q['received_ms']==e['received_ms'])
    self.life.apply(wire,self.s['epoch'],e['sequence'])
  assert _rows(self.life.snapshot()['records'])==self.s['world']['pets']
  self.initial=deepcopy(self.s)
  self.commands=OwnerMotionCommands();self.commands.reset(self.s['epoch'],self.s['entry_generation'],self.s['world']['player']['cell']);self.commands.sequence=self.s['world']['owner_motion_eligibility']['generation']
 def emit(self,kind,t,**kw):
  self.events.append(dict(type=kind,id=self.events[-1]['id']+1 if self.events else 1,epoch=self.s['epoch'],bridge_ms=t,**kw));self.s['last_event_id']=self.events[-1]['id']
 def cycle(self,g,m):
  def prove(stage,b,body=None):return g.check(stage,b,self.s,body,self.rows,self.events)
  def register(kind,b,body,reply):m.register(kind,b,body,reply,http_status=200)
  b=deepcopy(self.s);body=dict(epoch=b['epoch'],active_slot=0,pocket_slot=1,expected_source=deepcopy(b['world']['pets']['1:1']),expected_target=None,request_id='synthetic-next-summon')
  prove('before_summon',b,body);g.prewrite('summon',b,body,self.rows,self.events)
  t=PetSummon(body['request_id'],1,0,self.life);reply={**t.public(),'status':'pending'};self.send(0x8d)
  self.add(b'\x8f\x01\x00',t);p=self.s['world']['pets']['0:0'];status=self.add(b'\xbc\x00'+struct.pack('<14H',*p['stats'])+bytes([p['synergy']]),t)
  self.s['world']['pet_operation']={**t.public(),'status':status};register('summon',b,body,reply);prove('summon',b,body)
  wire=b'\x6a'+struct.pack('<HH',4<<13|22<<3,197<<5)+bytes((0,25,184))+struct.pack('<H',1)+bytes(5)+struct.pack('<HH',100,100)+bytes(1);self.add(wire)
  b=deepcopy(self.s);e=b['world']['entities']['4:22'];body=dict(epoch=b['epoch'],target='4:22',expected_target={k:e[k]for k in('resource','entry_generation')},actor=0,generation=b['world']['pets']['0:0']['generation'])
  prove('before_attack',b,body);g.prewrite('attack',b,body,self.rows,self.events);self.send(0x7a);self.t+=1
  ticket=self.commands.reserve('attack');self.emit('owner_motion_eligibility',self.t,state=self.commands.view(self.s['latest'][0]));self.commands.gate(ticket);self.commands.sent(ticket);self.s['world']['owner_motion_eligibility']=self.commands.view(self.s['latest'][0]);self.emit('owner_motion_eligibility',self.t,state=self.s['world']['owner_motion_eligibility']);self.emit('attack_requested',self.t,actor=0,target='4:22');self.s['bridge_ms']=self.t+.25
  register('attack',b,body,{'sent':True});prove('attack_observation',b,body);self.death();self.rewards();self.hit();g.settle(b,self.s,body,self.rows,self.events)
  b=deepcopy(self.s);body=dict(epoch=b['epoch'],active_slot=0,expected_source=deepcopy(b['world']['pets']['0:0']),request_id='synthetic-next-recall');prove('before_recall',b,body);g.prewrite('recall',b,body,self.rows,self.events)
  t=PetRecall(body['request_id'],0,self.life);reply={**t.public(),'status':'pending'};p=b['world']['pets']['0:0'];raw=bytearray.fromhex(p['origin']['record_hex']);raw[:2]=b'\x01\x01';struct.pack_into('<HQQQ',raw,35,p['level'],int(p['experience']),int(p['base_experience']),int(p['next_experience']));struct.pack_into('<14H',raw,62,*p['stats']);raw[100]=p['synergy'];self.send(0x8c)
  for wire in(b'\x53\x00',b'\x8e\x00\x01'+bytes(12),b'\x67'+raw):status=self.add(wire,t)
  self.s['world']['pet_operation']={**t.public(),'status':status};register('recall',b,body,reply);prove('recall',b,body)
  return prove('complete',g.initial)

def next_checkpoint(c):
 m=ledger.MotionLedger.from_checkpoint(c.motion,c.final,c.rows,c.events)
 a=candidate.GrowthAssets.from_checkpoint(c.assets,c.final,c.rows,c.events,motion_check=m.check)
 return a,m

class Tests(unittest.TestCase):
 def test_actual944_default_complete_proofs_unchanged(self):
  old=replay(original);new=replay(candidate);self.assertEqual(old.proof,new.proof)
  self.assertEqual(new.final['world']['pets']['1:1']['hp'],177)
  with self.assertRaisesRegex(AssertionError,'Next round requires'):next_checkpoint(new)
  (D/'actual944-default.json').write_text(json.dumps(dict(actual=True,default_proofs_equal=True,root_checks=19,prewrites=6,settlement=1,final=new.proof),indent=2)+'\n')
 def test_actual_checkpoint177_then_synthetic_round_and_second_checkpoint(self):
  c=replay(candidate,True);saved=deepcopy(c.final);a,m=next_checkpoint(c)
  self.assertTrue(a.wounded023_growth);self.assertEqual(c.final,saved);flow.fresh_scope(c.final,map_id='023',checkpoint=True,wounded023_growth=True)
  f=Continuation(c);proof=f.cycle(a,m)
  c2=SimpleNamespace(assets=a,motion=m,final=deepcopy(f.s),rows=f.rows,events=f.events);a2,m2=next_checkpoint(c2)
  self.assertTrue(a2.wounded023_growth);self.assertEqual(len(a2.checkpoints),2);self.assertEqual(a2._checkpoint_start_ms,c.initial['bridge_ms']);self.assertEqual(a2.initial['world']['pets']['1:1']['hp'],177)
  self.assertEqual(len([x for x in a2.prefix if x['data'].startswith('66')]),len([x for x in c.assets.prefix if x['data'].startswith('66')]))
  (D/'checkpoint-combination.json').write_text(json.dumps(dict(first_checkpoint_actual944=True,second_round_and_checkpoint_synthetic=True,first=a.entry,synthetic_complete=proof,second=a2.entry,whole_clock_start=a2._checkpoint_start_ms),indent=2)+'\n')
 def test_synthetic_future177_full_bridge_entry_and_current_modules(self):
  bridge=load('t1724_fixed944_bridge',R/'var/t1723/reentry_assets.py')
  tree=ast.parse((R/'var/t1723/check.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='future')
  ns=dict(deepcopy=deepcopy,m=bridge,ref=bridge.load_reference(),PetLifecycle=candidate.PetLifecycle,_rows=_rows,Counter=__import__('collections').Counter)
  exec(compile(ast.Module(body=[fn],type_ignores=[]),'frozen T1723 synthetic future only','exec'),ns)
  s,rs,kw=ns['future']();es=[];life=candidate.PetLifecycle(s['epoch'])
  for i,row in enumerate(rs,1):
   b=bytes.fromhex(row['data'])
   if b[0]==0x67:
    life.apply(b,s['epoch'],i);snap=life.snapshot();es.append(dict(type='owner_pets',id=len(es)+1,epoch=s['epoch'],bridge_ms=row['received_ms'],received_ms=row['received_ms'],opcode=0x67,sequence=i,revision=snap['revision'],pets=_rows(snap['records']),actors_added=[],actors_removed=[],pending_cancelled_slots=[]))
   if b[0]==0x46 and not any(e['type']=='skills_state'for e in es):
    es.append(dict(type='skills_state',id=len(es)+1,epoch=s['epoch'],bridge_ms=row['received_ms'],received_ms=row['received_ms'],complete=True,skills=deepcopy(s['world']['skills']),skill_points=s['world']['skill_points']))
  s['last_event_id']=es[-1]['id'];self.assertEqual(_rows(life.snapshot()['records']),s['world']['pets'])
  frozen=deepcopy((s,rs,es));entry=bridge.compare_fresh(s,rs,**kw)
  m=ledger.MotionLedger(s,rs,es,map_id='023')
  a=candidate.GrowthAssets(s,rs,es,map_id='023',wounded023_growth=True,entry_check=lambda actual,raw:bridge.compare_fresh(actual,raw,**kw),motion_check=m.check)
  flow.fresh_scope(s,map_id='023',wounded023_growth=True)
  proof=a.check('fresh',s,s,None,rs,es);self.assertTrue(proof['full_assets_verified'] and proof['motion']['full_motion_verified']);self.assertEqual(s['world']['pets']['1:1']['hp'],177);self.assertEqual(frozen,(s,rs,es))
  with self.assertRaises(AssertionError):flow.fresh_scope(s,map_id='023')
  with self.assertRaises(AssertionError):candidate.GrowthAssets(s,rs,es,map_id='023',entry_check=lambda *x:entry,motion_check=m.check)
  (D/'synthetic-fresh177.json').write_text(json.dumps(dict(synthetic=True,actual_future=False,entry=entry,fresh=proof),indent=2)+'\n')
 def test_default_flow_report_and_ui_unchanged(self):
  from unittest.mock import patch
  old=load('t1724_old_control',R/'var/t1618/candidate/tests/unit/test_fireball_growth_once.py');old.Hooks.wait_idle=lambda self:None
  baseline=load('t1724_flow_before',D/'fireball_growth_once.py.before')
  outcomes=[]
  for module in (baseline,flow):
   old.d=module;x=old.Session();h=old.Hooks(x)
   with patch.object(module,'ROOT_REVIEWED',True):result=module.run_growth_once(x,hooks=h,enabled=True)
   outcomes.append((result,deepcopy(x.report),deepcopy(x.ui)))
  self.assertEqual(*outcomes)
 def test_flag_and_scope_rejections(self):
  c=replay(candidate,True);s=c.final
  for kwargs in({'wounded023_growth':1},{'wounded023_growth':True,'map_id':'003'},{'wounded023_growth':True,'prepared_active':True},{'wounded023_growth':True,'recall_only':True}):
   options=dict(map_id='023');options.update(kwargs)
   with self.subTest(kwargs=kwargs),self.assertRaises(AssertionError):flow.fresh_scope(s,**options)
   with self.assertRaises(AssertionError):candidate.GrowthAssets(s,rows,events,entry_check=lambda *a:(_ for _ in()).throw(RuntimeError('Should not reach entry')),motion_check=c.motion.check,**options)
  for value in (91,0,True,177.0):
   bad=deepcopy(s);p=bad['world']['pets']['1:1'];p['hp']=p['stats'][10]=value
   with self.subTest(value=value),self.assertRaises(AssertionError):flow.fresh_scope(bad,map_id='023',wounded023_growth=True)
   with self.assertRaises(AssertionError):candidate.GrowthAssets(bad,rows,events,entry_check=lambda *a:(_ for _ in()).throw(RuntimeError('Should not reach entry')),motion_check=c.motion.check,map_id='023',wounded023_growth=True)
  for field in('petmp','ownerhp','raw'):
   bad=deepcopy(s);rs=deepcopy(rows)
   if field=='petmp':bad['world']['pets']['1:1']['stats'][11]-=1
   elif field=='ownerhp':bad['world']['player']['hp']-=1;bad['world']['player']['stats'][10]-=1
   else:rs[0]['data']=rs[0]['data'][:-2]+'ff'
   with self.subTest(field=field),self.assertRaises(AssertionError):candidate.GrowthAssets.from_checkpoint(c.assets,bad,rs,events,motion_check=c.motion.check)
 def test_owner_damage_history_not_hidden_by_later_full_hp(self):
  c=replay(candidate,True);a,m=next_checkpoint(c);f=Continuation(c);before=deepcopy(f.s);hp=f.s['world']['player']['hp']
  f.add(b'\xbd\x03\x0a'+struct.pack('<H',hp-1));f.add(b'\xbd\x03\x0a'+struct.pack('<H',hp))
  with self.assertRaises(AssertionError):a.check('before_summon',before,f.s,None,f.rows,f.events)
if __name__=='__main__':unittest.main(verbosity=2)
