import sys,copy,json,importlib.util,uuid,base64
from types import SimpleNamespace
from unittest.mock import patch
sys.dont_write_bytecode=True
sys.path[:0]=['/Users/jun/Repos/lrmm-web/tests/browser','/Users/jun/Repos/lrmm-web/gateway']
import live_owned_session as live
spec=importlib.util.spec_from_file_location('t1068_root_review','/Users/jun/Repos/lrmm-web/var/t1060_root_runner.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.CHARACTER='arlen1707';r.SLOT=0;r.CHARACTER_PROFILE='slot0-pocket8'
lease=dict(phase='preparation',script_sha256='pin',expires_at_utc='2099-01-01T00:00:00+00:00')
class Base(live.OwnedSession):
 def state(self):return copy.deepcopy(self.current)
 def save(self):pass
Owned=r.make_session(Base,None,None,None,SimpleNamespace(lease='unread',lease_sha256='pin'),{},lease)
def fixture():
 o=Owned.__new__(Owned);o.current=dict(mode='standalone',epoch=5,retry=0,phase='online',connected=True,ready=True,entry_generation=9,
  transport={'zone_connections':1,'handoffs':[]},pending=None,latest=[dict(slot=i,generation=1,cell=[10,10],target=[10,10],position_valid=True,attack=False) for i in range(4)],
  world=dict(map='003',player=dict(name='arlen1707',type=0,entity_id=22,level=200,hp=100),
   pets={f'{0 if i<3 else 1}:{i if i<3 else i-2}':dict(generation=1,storage=0 if i<3 else 1,slot=i if i<3 else i-2) for i in range(8)},
   combat=dict(events=[],target=None),pet_operation=None,inventory_operation=None,pickup_pending={}))
 o.context=dict(epoch=5,attempt=5,retry=0,map='003',entity_id=22,entry_generation=9,transport=copy.deepcopy(o.current['transport']))
 o.report=dict(requests=[],errors=[]);o.source={};o.extra_sources=();o.recovery=None;o.resync_stages=set();o.confirmed_recalls=[]
 o.last_move=o.last_move_before=o.last_npc=o.last_npc_before=None
 o.current['npc_session']=dict(pending=None,uncertain=False)
 for row in o.current['latest']:row.update(motion_revision=1,budget=4,deadline=100,received_ms=100)
 o.current['world'].update(pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True,
  synthesis_techniques_complete=True,initial_sections={'0x44':{}},
  map_collision=dict(status='active',epoch=5,map='003',width=256,height=256,metadata_b64=base64.b64encode(bytes(131072)).decode()))
 return o
cases=[('base',lambda o:None),('prior_recall_pending',lambda o:(o.report['requests'].append(dict(path='/api/pets/recall',body=dict(active_slot=0,request_id='previous'))),o.current['world'].update(pet_operation=dict(status='pending',request_id='previous')))),
 ('prior_recall_unconfirmed',lambda o:(o.report['requests'].append(dict(path='/api/pets/recall',body=dict(active_slot=0,request_id='previous'))),o.current['world'].update(pet_operation=dict(status='unconfirmed',request_id='previous')))),
 ('global_move_pending',lambda o:o.current.update(pending=dict(request_id='move'))),
 ('source_not_stationary',lambda o:o.current['latest'][2].update(target=[11,10])),
 ('source_position_invalid',lambda o:o.current['latest'][2].update(position_valid=False)),
 ('economic_pending',lambda o:o.current['world'].update(inventory_operation=dict(status='pending')))]
results=[]
with patch.object(r,'sha',return_value='pin'),patch.object(live,'source_hashes',return_value={}):
 for name,mutate in cases:
  o=fixture();mutate(o)
  body=dict(epoch=5,active_slot=1,expected_source=copy.deepcopy(o.current['world']['pets']['0:1']),request_id=str(uuid.uuid4()))
  o.armed=('/api/pets/recall',{k:v for k,v in body.items() if k!='request_id'},True)
  class Route:
   request=SimpleNamespace(method='POST',url=live.ORIGIN+'/api/pets/recall',post_data_json=body)
   continued=False;aborted=False
   def continue_(self):self.continued=True
   def abort(self):self.aborted=True
  route=Route();o.guard(route)
  results.append(dict(case=name,continued=route.continued,aborted=route.aborted,errors=o.report['errors']))
assert results[0]['continued'] is True
assert all(not row['continued'] and row['aborted'] for row in results[1:])
print(json.dumps(results,indent=2))
