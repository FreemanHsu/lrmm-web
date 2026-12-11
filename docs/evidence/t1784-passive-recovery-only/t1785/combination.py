"""Synthetic future993 save, actual public reducers and root callbacks; no live APIs."""
from pathlib import Path
from copy import copy,deepcopy
from types import SimpleNamespace
from unittest.mock import patch
import ast,hashlib,importlib.util,json,struct,sys,unittest
R=Path.cwd();sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
import fireball_growth_once as flow,fireball_growth_assets as ga,fireball_growth_motion_ledger as ml
import slot2_route023_assets as route
from live_owned_session import OwnedSession,require
from test_slot2_completed_growth_reference import future
from pet_lifecycle import PetLifecycle
from pet_summon import PetSummon
from pet_recall import PetRecall
from owner_pet_session import OwnerPetSession,_active,_rows
sp=importlib.util.spec_from_file_location('reference993',R/'var/t1783/reentry_assets.py');base=importlib.util.module_from_spec(sp);sp.loader.exec_module(base)
root=ast.parse((R/'var/t1785/growth_root.py').read_text());node=next(n for n in root.body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks')
class Fixture:
 def __init__(self):
  self.s,self.rows,self.clock=future(base.load_reference());self.events=[];self.t=self.s['bridge_ms'];self.life=PetLifecycle(self.s['epoch'])
  for seq,row in enumerate(self.rows,1):
   b=bytes.fromhex(row['data'])
   if b[0]==0x67:
    self.life.apply(b,self.s['epoch'],seq)
    self.emit('owner_pets',row['received_ms'],received_ms=row['received_ms'],opcode=0x67,sequence=seq,revision=self.life.snapshot()['revision'],pets=_rows(self.life.snapshot()['records']),actors_added=[],actors_removed=[],pending_cancelled_slots=[])
   elif b[0]==0x46 and not any(e['type']=='skills_state'for e in self.events):self.emit('skills_state',row['received_ms'],complete=True,skills=deepcopy(self.s['world']['skills']),skill_points=self.s['world']['skill_points'])
  self.bridge=base.compare_fresh(self.s,self.rows,**self.clock)
 def emit(self,kind,t,**kw):
  self.events.append(dict(type=kind,id=len(self.events)+1,epoch=self.s['epoch'],bridge_ms=t,**kw));self.s['last_event_id']=self.events[-1]['id']
 def add(self,wire,tracker=None):
  self.t+=1;self.rows.append(dict(epoch=self.s['epoch'],received_ms=self.t,data=wire.hex()));key='zone:receive:'+str(wire[0]);self.s['packet_counts'][key]=self.s['packet_counts'].get(key,0)+1
  prior=copy(self.life);oldactive=_active(prior.snapshot()['records']);seq=prior.snapshot()['last_sequence']+1
  self.life.apply(wire,self.s['epoch'],seq);active=_active(self.life.snapshot()['records']);status=tracker.observe(wire,prior,self.life,self.s['epoch'],seq)if tracker else None
  removed=[dict(slot=slot,generation=p['generation'])for slot,p in oldactive.items()if slot not in active or active[slot]['generation']!=p['generation']]
  latest={p['slot']:p for p in self.s['latest']};added=[]
  for slot,p in active.items():
   if slot not in oldactive:
    seed=OwnerPetSession._owner_pet_seed(SimpleNamespace(latest=latest,pending=None,world=self.s['world'],motion_proof=True,motion_attack_tainted=False),slot,p,self.t,False);latest[slot]=seed;added.append(deepcopy(seed))
  for p in removed:latest.pop(p['slot'],None)
  self.s['latest']=list(latest.values());self.s['world'].update(pets=_rows(self.life.snapshot()['records']),pet_roster_revision=self.life.snapshot()['revision'])
  self.emit('owner_pets',self.t,received_ms=self.t,opcode=wire[0],sequence=seq,revision=self.life.snapshot()['revision'],pets=deepcopy(self.s['world']['pets']),actors_added=added,actors_removed=removed,pending_cancelled_slots=[])
  self.s['bridge_ms']=self.t+.25;return status

def run(*,damage=False,timeout=False):
 f=Fixture();lookup={'tests/browser/fireball_growth_assets.py':ga,'tests/browser/fireball_growth_motion_ledger.py':ml,'tests/browser/fireball_growth_once.py':flow}
 ns=dict(require=require,SimpleNamespace=SimpleNamespace,deepcopy=deepcopy,route=route,OwnedSession=OwnedSession,module=lambda name,path:lookup[path],GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=f.s['bridge_ms'])),LOCAL_IDLE='synthetic_idle',safe_events=lambda o,s:deepcopy([e for e in f.events if e['id']<=s['last_event_id']]))
 exec(compile(ast.Module(body=[node],type_ignores=[]),'<root callbacks>','exec'),ns)
 class Page:
  def locator(self,selector):
   assert selector in ('#pet-summon-source','#pet-summon-target','#pet-recall-source','#pet-recall-preview')
   return SimpleNamespace(select_option=lambda value:None,text_content=lambda:'当前首空口袋槽 1')
  def evaluate(self,script,*args):
   assert script==ns['LOCAL_IDLE'];return dict(epoch=f.s['epoch'],ready=True,idle=True)
  def wait_for_timeout(self,ms):
   f.t+=ms;p=f.s['world']['pets']['0:0']
   # Explicit synthetic natural updates, never a claim about server timing.
   for index in (10,11):
    value=p['stats'][index]if timeout else min(p['stats'][index]+2,p['stats'][index+2])
    if damage and index==10:value=p['stats'][index]-1
    f.add(bytes((0xbd,0,index))+value.to_bytes(2,'little'))
 class Owned:
  page=Page();route_pending=None;armed=None
  def __init__(self):
   self.report=dict(requests=[],errors=[],growth_cycles=[{}],clock_start=deepcopy(f.clock['current_start']));self.assets=route.Route023Assets(f.s,f.rows,allow_terminal_interior=True)
  def state(self):return deepcopy(f.s)
  def rows(self):return deepcopy(f.rows)
  def save(self):pass
  def panel(self,name):assert name=='pets'
  def click(self,selector,path,expected,**kwargs):
   kind='summon'if path==flow.SUMMON else'recall';assert path in (flow.SUMMON,flow.RECALL)
   self.growth.prewrite(kind,self.state(),expected,self.rows(),f.events)
   body=dict(deepcopy(expected),request_id='17850000-0000-4000-8000-00000000000'+str(len(self.report['requests'])))
   dispatch=self.state();self.growth.prewrite(kind,dispatch,body,self.rows(),f.events)
   self.report.setdefault('dispatch_business',[]).append(dict(kind=kind,cycle_index=0,before=dispatch,body=deepcopy(body)))
   tracker=PetSummon(body['request_id'],1,0,f.life)if kind=='summon'else PetRecall(body['request_id'],0,f.life);reply=dict(tracker.public(),status='pending')
   key='zone:send:'+str(0x8d if kind=='summon'else 0x8c);f.s['packet_counts'][key]=f.s['packet_counts'].get(key,0)+1
   p=deepcopy(expected['expected_source']);bc=b'\xbc\x00'+struct.pack('<14H',*p['stats'])+bytes([p['synergy']])
   if kind=='summon':packets=[b'\x8f\x01\x00',bc]
   else:
    raw=bytearray.fromhex(p['origin']['record_hex']);raw[:2]=b'\x01\x01';raw[61]=3;struct.pack_into('<14H',raw,62,*p['stats']);raw[100]=p['synergy'];packets=[bc,b'\x53\x00',b'\x8e\x00\x01'+bytes(12),b'\x67'+raw]
   for b in packets:status=f.add(b,tracker)
   f.s['world']['pet_operation']=dict(tracker.public(),status=status)
   self.report['requests'].append(dict(path=path,body=deepcopy(body),http_status=200));return reply
 o=Owned();o.hooks=ns['growth_hooks'](o,f.s,cycle_index=0)
 with patch.object(flow,'ROOT_REVIEWED',True),patch.object(OwnedSession,'snapshot',lambda o,label,s:s):result=flow.run_growth_once(o,hooks=o.hooks,enabled=True,cycle_index=0,map_id='023',recovery_only=True)
 assert [q['path']for q in o.report['requests']]==[flow.SUMMON,flow.RECALL]and not o.growth.attack and not o.growth.settled
 assert all(c['proof']['full_assets_verified']and c['proof']['motion']['full_motion_verified']and c['proof']['recovery_only']for c in o.report['root_growth_checks'])
 assert set(f.s['world']['pets'])=={f'1:{i}'for i in range(6)}
 assert result['passive_recovery_status']==('deadline_without_attack'if timeout else'full_from_server')
 assert f.s['world']['pets']['1:1']['stats'][10:14]==([91,29,211,62]if timeout else[211,62,211,62])
 return dict(synthetic=True,actual_game_server=False,status=result['status'],proof_count=len(o.report['root_growth_checks']),last_proof=o.report['root_growth_checks'][-1],HTTP=o.report['requests'])
class Tests(unittest.TestCase):
 def test_full_recovery_and_recall(self):
  p=run();(R/'var/t1785/synthetic-full.json').write_text(json.dumps(p,indent=2)+'\n')
 def test_damage_is_not_healed_away(self):
  with self.assertRaisesRegex(AssertionError,'vital decrease'):run(damage=True)
if __name__=='__main__':unittest.main(verbosity=2)
