"""Pure remote78 tests;903 visibility actual, slot2 gate fixtures synthetic."""
from pathlib import Path
from copy import deepcopy
import importlib.util,json,sys,unittest
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
mod=load('slot2_exit_assets',HERE/'slot2_exit_assets.py')
f=load('slot2_tests',ROOT/'var/t1615/test_slot2_exit_assets_public.py')
result=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(f));assert result.wasSuccessful()
r=json.load(open(ROOT/'var/t1582-exit01/report.json'));state=next(q['state']for q in r['steps']if q['step']=='entered_003')
rows=[json.loads(x)for x in (ROOT/'var/t1582-exit01/packets.ndjson').read_text().splitlines()if x]
prefix=mod.c.prefix(state,rows);observed=mod.remote_visibility(903,prefix)
assert len(observed['proved78'])==1 and observed['entity_generation']==7
for key,e in observed['entities'].items():assert mod.c.raw_equal({k:state['world']['entities'][key].get(k)for k in e},e)
(HERE/'actual903-visibility.json').write_text(json.dumps(dict(scope='actual903 visibility only, not slot2 assets',bridge_ms=state['bridge_ms'],proof=observed),indent=2)+'\n')
entryrow=next(x for x in prefix if x['data'].startswith(('6a','6b','6c')) and mod.entity_entry(bytes.fromhex(x['data']))['key']=='4:21')
motion=observed['proved78'][0]

def add_visibility(v,which='new',bad=None):
 b,a,body,requests,rs,geo=v;epoch=a['epoch']if which=='new'else b['epoch']
 cutoff=a['bridge_ms']if which=='new'else b['bridge_ms']
 when=cutoff-2 if which=='new'else cutoff-2
 injected=[]
 if bad!='missing':
  q=deepcopy(entryrow);q.update(epoch=epoch,received_ms=when);injected.append(q)
 q=deepcopy(motion);q.update(epoch=epoch,received_ms=when+1)
 if bad=='kind':
  raw=bytearray.fromhex(q['data']);raw[1:3]=(5<<13|21).to_bytes(2,'little');q['data']=raw.hex()
 if bad=='malformed':q['data']+='00'
 if bad=='stale':injected[0]['epoch']=epoch-1
 if bad=='removed':
  injected.append(dict(epoch=epoch,received_ms=when+0.5,data=(b'\x6d'+(4<<13|21<<3).to_bytes(2,'little')).hex()))
 injected.append(q);rs.extend(injected);rs.sort(key=lambda x:x['received_ms'])
 # Build the legal synthetic public visibility using the unchanged actual reducer.
 if bad is None:
  target=a if which=='new'else b
  proof=mod.remote_visibility(epoch,mod.c.prefix(target,rs));target['world']['entity_generation']=proof['entity_generation']
  target['world']['entities'].update(deepcopy(proof['entities']))
  for x in injected:
   k='zone:receive:'+str(bytes.fromhex(x['data'])[0]);target['packet_counts'][k]=target['packet_counts'].get(k,0)+1
  if which=='old':
   for x in injected:
    k='zone:receive:'+str(bytes.fromhex(x['data'])[0]);a['packet_counts'][k]=a['packet_counts'].get(k,0)+1
 return v

checks=[]
for name,bad in [('legal_new78',None),('missing_entry','missing'),('wrong_kind','kind'),('stale_entry','stale'),('bad_length','malformed'),('removed_then78','removed')]:
 v=add_visibility(list(f.fixture()),bad=bad);before=deepcopy(v)
 try:p=mod.gate_proof(*v)
 except (AssertionError,ValueError,KeyError)as e:
  assert bad is not None,(name,str(e));checks.append(dict(name=name,rejected=str(e)))
 else:
  assert bad is None,name;checks.append(dict(name=name,synthetic_accepted=True))
 assert mod.c.raw_equal(v,before)
# Proven monster from old entry prefix, fresh old-tail78 before B0: no after fabrication.
v=list(f.fixture());b,a,body,req,rs,geo=v
q=deepcopy(entryrow);q.update(epoch=b['epoch'],received_ms=b['bridge_ms']-1);rs.append(q)
p=mod.remote_visibility(b['epoch'],mod.c.prefix(b,sorted(rs,key=lambda x:x['received_ms'])))
b['world']['entities'].update(p['entities']);b['world']['entity_generation']=p['entity_generation']
k='zone:receive:'+str(bytes.fromhex(q['data'])[0]);b['packet_counts'][k]=b['packet_counts'].get(k,0)+1;a['packet_counts'][k]=a['packet_counts'].get(k,0)+1
q=deepcopy(motion);q.update(epoch=b['epoch'],received_ms=b['bridge_ms']+1.5);rs.append(q);rs.sort(key=lambda x:x['received_ms']);a['packet_counts']['zone:receive:120']=1
mod.gate_proof(*v);checks.append(dict(name='old_prefix_monster_then_oldtail78',synthetic_accepted=True))
# Current entity with status1 remains dead;78 does not revive or remove it.
base=[deepcopy(x)for x in prefix if x['data'].startswith('66')];e=deepcopy(entryrow);raw=bytearray.fromhex(e['data']);raw[5]=1;e['data']=raw.hex();base.extend([e,deepcopy(motion)]);base.sort(key=lambda x:x['received_ms']);p=mod.remote_visibility(903,base);assert p['entities']['4:21']['status']==1
checks.append(dict(name='entry_dead_status_preserved',synthetic_accepted=True))
(HERE/'checks.json').write_text(json.dumps(dict(old_cases=17,actual903_visibility=True,new_cases=checks),indent=2)+'\n')
print('PASS17 old + actual903 visibility +',len(checks),'new finite cases')
