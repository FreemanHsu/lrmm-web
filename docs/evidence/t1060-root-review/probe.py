import sys,copy,json,base64,importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
sys.dont_write_bytecode=True
TREE=Path('/Users/jun/.codex/worktrees/t1060/lrmm-web')
sys.path.insert(0,str(TREE/'tests/unit'))
from test_npc300_guidance_flow import flow_mock,d
from test_tree_handoff_flow import gate_pair
spec=importlib.util.spec_from_file_location('root_review','/Users/jun/Repos/lrmm-web/var/t1060_root_runner.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
results=[]
raw=Path('/private/tmp/t1060-review/raw-empty.ndjson');raw.write_bytes(b'')
f,x=flow_mock(raw=str(raw));f.check=lambda s:s
before=dict(epoch=4,retry=0,entry_generation=8,latest=[dict(cell=[10,10],target=[10,10])],
 world=dict(map='113',player=dict(cell=[10,10]),map_collision=dict(flags_b64=base64.b64encode(bytes(65536)).decode(),metadata_b64=base64.b64encode(bytes(131072)).decode())),
 transport=dict(zone_connections=3),packet_counts={})
after=copy.deepcopy(before);after.update(epoch=5,retry=1,entry_generation=10,packet_counts={'zone:send:100':1,'zone:send:105':1})
after['transport']=dict(zone_connections=1,handoffs=[],last_close=dict(epoch=1,complete=True,roles=['login','manager','zone','zone','zone']))
x.snapshot.return_value=before;x.wait.return_value=after
x.page.evaluate.return_value=dict(status='ok',path=[dict(x=10,y=10)])
x.write.side_effect=lambda *a,**k:x.report['requests'].append(dict(path='/api/resync'))
f.receipts=[{}];f.boundary=lambda *a:None
try:f.recover('post_resync');failure=None
except Exception as e:failure=str(e)
results.append(dict(case='normal_resync_after_gate_attempt1_public4',failure=failure,POSTs=[q['path'] for q in x.report['requests']]))

# Production RootOwned.close, no parent I/O: start057 and current283 already near.
class Base:pass
Owned=r.make_session(Base,None,None,None,None,{}, {})
o=Owned.__new__(Owned)
a,b=gate_pair(6)
for s in (a,b):
 s.update(mode='standalone',connected=True,ready=True,phase='online')
 s['world']['player'].update(name=r.CHARACTER,type=0,entity_id=9)
a['world']['map']='057';b['world']['map']='111'
o.context=dict(epoch=a['epoch'],attempt=1,retry=0,map='057',entity_id=9,entry_generation=a['entry_generation'],transport=copy.deepcopy(a['transport']))
o.owned=True;o.report={'requests':[]};o.armed=None;o.recovery=None
o.last_move_before=None;o.last_move=None
o.last_npc=dict(epoch=a['epoch'],expected_resource=283,choice=2)
o.last_npc_before=copy.deepcopy(a)
o.state=lambda:b;o.save=lambda:None
calls=[];o.write=lambda *args,**kwargs:calls.append(args[0])
try:o.close();failure=None
except Exception as e:failure=str(e)
results.append(dict(case='cleanup_after_successful283_before_flow_adopt',failure=failure,POSTs=calls))
# Direct explicit original283 boundary has sufficient evidence and passes.
try:o.transition(a,b);failure=None
except Exception as e:failure=str(e)
results.append(dict(case='same283_boundary_directly_provable',failure=failure,adopted_map=o.context['map']))
print(json.dumps(results,indent=2))
