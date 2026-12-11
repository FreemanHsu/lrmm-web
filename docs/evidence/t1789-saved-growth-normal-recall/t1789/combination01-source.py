"""Two synthetic future023 paths through fixed948 bridge and true recall modules.
Only AST-extracts root growth_hooks/CurrentActiveEntry; never imports root main.
"""
from pathlib import Path
from copy import copy,deepcopy
from types import SimpleNamespace
import ast,datetime as dt,hashlib,importlib.util,json,struct,sys,unittest
from unittest.mock import patch
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
base=load('t1736_fixed948','var/t1788/reentry_assets.py')
after_entry=load('t1736_same_entry','var/t1788/entry_after_fresh.py')
assert after_entry.base.PINS==base.PINS
import fireball_growth_assets as ga
import fireball_growth_motion_ledger as ml
import fireball_growth_once as flow
import slot2_route023_assets as route
from pet_recall import PetRecall
from pet_lifecycle import PetLifecycle
from owner_pet_session import OwnerPetSession,_active,_rows
from live_owned_session import OwnedSession,require
# Extract only fixture definitions; check.py top-level outputs/run matrix never execute.
ft=ast.parse((R/'var/t1735/check.py').read_text());env=dict(m=base,ref=base.load_reference(),deepcopy=deepcopy,dt=dt,Counter=__import__('collections').Counter,SimpleNamespace=SimpleNamespace)
exec(compile(ast.fix_missing_locations(ast.Module(body=[n for n in ft.body if isinstance(n,ast.FunctionDef)and n.name in ('future','rebuild')],type_ignores=[])),'Existing synthetic future definitions','exec'),env)
_original_future=env['future']
def future_with_current_owner():
 s,rows,kw=_original_future();role=s['world']['player']
 row=next(r for r in rows if r['data'].startswith('66'));raw=bytearray.fromhex(row['data'])
 for offset,width,key in ((25,2,'level'),(27,4,'gold'),(33,8,'experience'),(41,8,'base_experience'),(49,8,'next_experience'),(104,2,'free_points')):
  raw[offset:offset+width]=int(role[key]).to_bytes(width,'little')
 raw[23:25]=bytes(role['cell']);s['latest'][0]['cell']=list(role['cell']);s['latest'][0]['target']=list(role['cell']);struct.pack_into('<14H',raw,58,*role['stats']);row['data']=raw.hex()
 # A new initial46 is the current4. Old actual growth46 is not a new entry row.
 keep=[];seen=0
 for row in rows:
  if row['data'].startswith('46'):
   seen+=1
   if seen>2:continue
   row['data']='460400'
  keep.append(row)
 rows=keep;env['rebuild'](s,rows)
 return s,rows,kw
env['future']=future_with_current_owner

class Fixture:
 def __init__(self):
  self.s,self.rows,self.clock=env['future']();self.events=[];self.t=self.s['bridge_ms']
  self.life=PetLifecycle(self.s['epoch']);latest={0:deepcopy(self.s['latest'][0])}
  for seq,row in enumerate(self.rows,1):
   b=bytes.fromhex(row['data'])
   if b[0]==0x67:
    previous=_active(self.life.snapshot()['records']);self.life.apply(b,self.s['epoch'],seq);active=_active(self.life.snapshot()['records']);added=[]
    for slot,record in active.items():
     if slot not in previous:
      host=SimpleNamespace(latest=latest,pending=None,world=self.s['world'],motion_proof=True,motion_attack_tainted=False)
      seed=OwnerPetSession._owner_pet_seed(host,slot,record,row['received_ms'],True);latest[slot]=seed;added.append(deepcopy(seed))
    self.emit('owner_pets',row['received_ms'],received_ms=row['received_ms'],opcode=0x67,sequence=seq,revision=self.life.snapshot()['revision'],pets=_rows(self.life.snapshot()['records']),actors_added=added,actors_removed=[],pending_cancelled_slots=[])
   elif b[0]==0x46 and not any(e['type']=='skills_state'for e in self.events):
    self.emit('skills_state',row['received_ms'],complete=True,skills=deepcopy(self.s['world']['skills']),skill_points=self.s['world']['skill_points'])
  assert base.equal(self.s['world']['pets'],_rows(self.life.snapshot()['records']))
  assert base.equal(self.s['latest'],list(latest.values()))
  self.bridge=base.compare_fresh(self.s,self.rows,**self.clock)
  self.fresh=deepcopy(self.s);self.fresh_rows=deepcopy(self.rows)
 def emit(self,kind,t,**kw):
  self.events.append(dict(type=kind,id=len(self.events)+1,epoch=self.s['epoch'],bridge_ms=t,**kw));self.s['last_event_id']=self.events[-1]['id']
 def add(self,wire,tracker=None):
  self.t+=1;self.rows.append(dict(epoch=self.s['epoch'],received_ms=self.t,data=wire.hex()))
  key='zone:receive:'+str(wire[0]);self.s['packet_counts'][key]=self.s['packet_counts'].get(key,0)+1
  prior=copy(self.life);oldactive=_active(prior.snapshot()['records']);seq=prior.snapshot()['last_sequence']+1
  self.life.apply(wire,self.s['epoch'],seq);newactive=_active(self.life.snapshot()['records'])
  status=tracker.observe(wire,prior,self.life,self.s['epoch'],seq)if tracker else None
  removed=[dict(slot=slot,generation=p['generation'])for slot,p in oldactive.items()if slot not in newactive or newactive[slot]['generation']!=p['generation']]
  assert not(set(newactive)-set(oldactive)),'Only recall retirement, no summon'
  self.s['latest']=[m for m in self.s['latest']if m['slot']not in{v['slot']for v in removed}]
  self.s['world'].update(pets=_rows(self.life.snapshot()['records']),pet_roster_revision=self.life.snapshot()['revision'])
  self.emit('owner_pets',self.t,received_ms=self.t,opcode=wire[0],sequence=seq,revision=self.life.snapshot()['revision'],pets=deepcopy(self.s['world']['pets']),actors_added=[],actors_removed=removed,pending_cancelled_slots=[])
  self.s['bridge_ms']=self.t+.25
  return status

rootpath=R/'var/t1789/growth_root.py';roottext=rootpath.read_text();tree=ast.parse(roottext)
nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in ('growth_hooks','CurrentActiveEntry')]
assert len(nodes)==2
(D/'root-extracted.py').write_text('\n\n'.join(ast.get_source_segment(roottext,n)for n in nodes)+'\n')


def run_case(natural=False,wrong_request=False,wrong_dispatch=False,updates=0,mutation=None,idle_stop=False):
 fixture=Fixture();history=[];observations=[]
 lookup={'tests/browser/fireball_growth_assets.py':ga,'tests/browser/fireball_growth_motion_ledger.py':ml,'tests/browser/fireball_growth_once.py':flow}
 ns=dict(require=require,SimpleNamespace=SimpleNamespace,deepcopy=deepcopy,route=route,entry_after=after_entry,OwnedSession=OwnedSession,
   module=lambda name,path:lookup[path],GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',
   cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=fixture.s['bridge_ms'])),LOCAL_IDLE='synthetic_current_UI_idle',safe_events=lambda owned,s:deepcopy([e for e in fixture.events if e['id']<=s['last_event_id']]))
 exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'root growth_hooks only','exec'),ns)
 class Page:
  def locator(self,selector):
   assert selector in ('#pet-recall-source','#pet-recall-preview')
   return SimpleNamespace(select_option=lambda v:history.append(('select',v)),text_content=lambda:'当前首空口袋槽 1')
  def evaluate(self,script,*args):
   assert script==ns['LOCAL_IDLE'];return dict(epoch=fixture.s['epoch'],ready=True,idle=True)
  def wait_for_timeout(self,n):
   assert n==100
   if idle_stop:
    fixture.t+=n;fixture.s['bridge_ms']=fixture.t+.25
   else:
    hp=fixture.s['world']['pets']['0:0']['hp'];fixture.add(bytes([0xbd,0,10])+(min(hp+2,fixture.s['world']['pets']['0:0']['stats'][12])).to_bytes(2,'little'))
 class Owned:
  page=Page();route_pending=None
  def __init__(self):
   self.armed=None;self.attempts=0
   self.report={'errors':[],'requests':[],'growth_cycles':[{}],'clock_start':deepcopy(fixture.clock['current_start'])}
   self.assets=ns['CurrentActiveEntry'](fixture.fresh,fixture.fresh_rows)
  def state(self):return deepcopy(fixture.s)
  def rows(self):return deepcopy(fixture.rows)
  def save(self):pass
  def panel(self,name):assert name=='pets'
  def click(self,selector,path,expected,**kwargs):
   assert path=='/api/pets/recall' and selector=='#pet-recall-confirm'
   self.attempts+=1
   if self.attempts<=updates:
    hp=fixture.s['world']['pets']['0:0']['hp']
    fixture.add(bytes([0xbd,0,10])+(min(hp+2,fixture.s['world']['pets']['0:0']['stats'][12])).to_bytes(2,'little'))
    if mutation=='damage':fixture.add(bytes([0xbd,0,10])+(hp-1).to_bytes(2,'little'))
    if mutation=='identity':fixture.s['world']['pets']['0:0']['generation']+=1
    if mutation=='armed':self.armed=('uncertain',)
    if mutation=='http':self.report['requests'].append(dict(path=path))
    if mutation=='dispatch':self.report['dispatch_business']=[dict(kind='recall')]
   flow.recheck_unsent_recall(self,self.state(),expected)
   body=dict(deepcopy(expected),request_id='17140000-0000-4000-8000-000000000001')
   self.growth.prewrite('recall',self.state(),expected,self.rows(),fixture.events)
   # A real original BD may arrive between arm and dispatch; same value preserves
   # source but advances lifecycle revision, so use no mutation for positive path.
   dispatch=self.state();self.growth.prewrite('recall',dispatch,body,self.rows(),fixture.events)
   self.report.setdefault('dispatch_business',[]).append(dict(kind='recall',cycle_index=0,before=deepcopy(dispatch),body=deepcopy(body)))
   tracker=PetRecall(body['request_id'],0,fixture.life);reply=dict(tracker.public(),status='pending')
   p=fixture.s['world']['pets']['0:0'];raw=bytearray.fromhex(p['origin']['record_hex']);raw[:2]=b'\x01\x01';raw[61]=3;struct.pack_into('<14H',raw,62,*p['stats']);raw[100]=p['synergy']
   key='zone:send:140';fixture.s['packet_counts'][key]=fixture.s['packet_counts'].get(key,0)+1
   for b in(b'\xbc\x00'+struct.pack('<14H',*p['stats'])+bytes([p['synergy']]),b'\x53\x00',b'\x8e\x00\x01'+bytes(12),b'\x67'+raw):status=fixture.add(b,tracker)
   fixture.s['world']['pet_operation']=dict(tracker.public(),status=status)
   if wrong_dispatch:self.report['dispatch_business'][-1]['body']['expected_source']['hp']-=1
   sent=deepcopy(body)
   if wrong_request:sent['expected_source']['hp']-=1
   self.report['requests'].append(dict(path=path,body=sent,http_status=200))
   return reply
 owned=Owned()
 if natural:fixture.add(b'\xbd\x00\x0a\x59\x00')
 entryproof=owned.assets.observe(fixture.s,fixture.rows)
 owned.hooks=ns['growth_hooks'](owned,fixture.s,cycle_index=0)
 with patch.object(flow,'ROOT_REVIEWED',True),patch.object(OwnedSession,'snapshot',lambda x,label,s:observations.append(dict(label=label,state=deepcopy(s)))):
  result=flow.run_growth_once(owned,hooks=owned.hooks,enabled=True,prepared_active=True,cycle_index=0,map_id='023',recall_only=True)
 assert [q['path']for q in owned.report['requests']]==['/api/pets/recall']
 assert set(owned.motion._registered)=={'recall'} and owned.growth.summon is None and owned.growth.attack is None
 assert owned.motion._registered['recall']['before']==owned.report['dispatch_business'][0]['before']
 assert set(fixture.s['world']['pets'])=={f'1:{i}'for i in range(6)}
 assert fixture.s['world']['pets']['1:1']['experience']=='102369'
 assert fixture.s['world']['pets']['1:1']['hp']==(91 if natural else 89)+2*updates
 assert owned.attempts==updates+1
 assert len(owned.report.get('unsent_recall_source_refreshes',[]))==updates
 assert all(p['proof']['full_assets_verified'] and p['proof']['motion']['full_motion_verified']for p in owned.report['root_growth_checks'])
 return dict(synthetic=True,actual_recall=False,status=result['status'],bridge=fixture.bridge,entry_after=entryproof,root_growth_checks=owned.report['root_growth_checks'],http=owned.report['requests'],dispatch=owned.report['dispatch_business'],registration=owned.report['motion_http_registration'],final=deepcopy(fixture.s))

class Tests(unittest.TestCase):
 def test_no_new_BD_stops_in_existing_eight_second_window(self):
  with self.assertRaisesRegex(AssertionError,'within8seconds'):run_case(idle_stop=True)

 def test_BD_between_full_check_and_ARM_refreshes_once(self):
  result=run_case(updates=1);(D/'one-unsent-refresh.json').write_text(json.dumps(result,indent=2)+'\n')
 def test_two_BD_races_then_exactly_one_HTTP(self):
  run_case(updates=2)
 def test_three_BD_races_stop_without_HTTP(self):
  with self.assertRaisesRegex(AssertionError,'three unsent preparations'):run_case(updates=3)
 def test_damage_identity_or_already_started_stop(self):
  for mutation in ('damage','identity','armed','http','dispatch'):
   with self.subTest(mutation=mutation),self.assertRaises(AssertionError):run_case(updates=1,mutation=mutation)

 def test_strict79_17_unique_recall(self):
  result=run_case();(D/'root-synthetic79.json').write_text(json.dumps(result,indent=2)+'\n')
 def test_natural_BD_then_unique_recall(self):
  result=run_case(natural=True);(D/'root-synthetic81.json').write_text(json.dumps(result,indent=2)+'\n')
 def test_reject_unproved_initial182_and_bad_HTTP_binding(self):
  s,rows,kw=env['future']();b=next(r for r in rows if r['data'].startswith('670000'));raw=bytearray.fromhex(b['data']);struct.pack_into('<H',raw,83,182);b['data']=raw.hex();env['rebuild'](s,rows)
  with self.assertRaises(AssertionError):base.compare_fresh(s,rows,**kw)
  with self.assertRaises(AssertionError):run_case(wrong_request=True)
  with self.assertRaisesRegex(AssertionError,'Actual operation/dispatch/request body must agree'):run_case(wrong_dispatch=True)
if __name__=='__main__':
 paths={Path(v.__file__).resolve() for v in list(sys.modules.values()) if getattr(v,'__file__',None) and str(getattr(v,'__file__','')).endswith('.py') and Path(v.__file__).resolve().is_relative_to(R)}
 paths.update((Path(__file__).resolve(),rootpath,R/'var/t1735/check.py'))
 source=lambda:{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(paths)}
 before=source();result=unittest.main(verbosity=2,exit=False).result;after=source()
 assert before==after,'Inputs changed during finite check'
 (D/'inputs.json').write_text(json.dumps(dict(direct_and_imported_python_sha256=before,fixed986_pins=base.PINS,stable_during_checks=True,tests_run=result.testsRun,passed=result.wasSuccessful(),scope='Synthetic future, no real reentry or recall'),indent=2)+'\n')
 sys.exit(0 if result.wasSuccessful()else 1)
