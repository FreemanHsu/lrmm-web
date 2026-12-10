"""Independent finite T1617 review: pure modules, actual visibility + synthetic gate."""
from pathlib import Path
from copy import deepcopy
import importlib.util,json,sys,hashlib
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
g=load('slot2_exit_assets',ROOT/'var/t1617/slot2_exit_assets.py')
f=load('review_fixture',ROOT/'var/t1615/test_slot2_exit_assets_public.py')
r=json.loads((ROOT/'var/t1582-exit01/report.json').read_text());s=next(x['state']for x in r['steps']if x['step']=='entered_003')
rows=[json.loads(x)for x in (ROOT/'var/t1582-exit01/packets.ndjson').read_text().splitlines()if x]
prefix=g.c.prefix(s,rows);original=deepcopy(prefix)
p=g.remote_visibility(903,prefix)
assert p['entity_generation']==7 and len(p['proved78'])==1
assert len([e for e in p['events']if e['kind']=='non_monster_entry_metadata' and e['entity']['kind']==5])==2
for k,v in p['entities'].items():assert g.c.raw_equal(v,{n:s['world']['entities'][k].get(n)for n in v})
assert g.c.raw_equal(prefix,original)
checks=['actual903 NPC2/globalgeneration7/monster projection and original78 exact']
for name,mut in [('bad_length',lambda a:a.__setitem__('data',a['data']+'00')),('wrong_epoch',lambda a:a.__setitem__('epoch',902))]:
 bad=deepcopy(prefix);row=next(x for x in bad if x['data'].startswith('78'));mut(row)
 try:g.remote_visibility(903,bad)
 except (AssertionError,ValueError,KeyError):checks.append(name+' rejected')
 else:raise AssertionError(name)
bad=[x for x in deepcopy(prefix)if not(x['data'].startswith(('6a','6b','6c')) and g.entity_entry(bytes.fromhex(x['data']))['key']=='4:21')]
try:g.remote_visibility(903,bad)
except (AssertionError,ValueError,KeyError):checks.append('78 without current monster rejected')
else:raise AssertionError('missing monster')
v=list(f.fixture());b,a,body,req,rs,geo=v
# Use the real two NPC and current monster entry/motion bytes in a synthetic new entry.
vs=[deepcopy(x)for x in prefix if x['data'].startswith(('6a','6b','6c','6d','78'))]
for i,x in enumerate(vs):x.update(epoch=a['epoch'],received_ms=a['bridge_ms']-20+i)
rs+=vs;rs.sort(key=lambda x:x['received_ms'])
q=g.remote_visibility(a['epoch'],g.c.prefix(a,rs));a['world']['entity_generation']=q['entity_generation'];a['world']['entities']=deepcopy(q['entities'])
for x in vs:
 k='zone:receive:'+str(bytes.fromhex(x['data'])[0]);a['packet_counts'][k]=a['packet_counts'].get(k,0)+1
old=deepcopy(v);proof=g.gate_proof(*v)
assert len(proof['entry']['remote_visibility']['proved78'])==1 and g.c.raw_equal(v,old)
checks.append('synthetic full gate allows proved78 without changing original inputs')
a['packet_counts']['zone:receive:120']+=1
try:g.gate_proof(*v)
except (AssertionError,ValueError,KeyError):checks.append('unexplained extra78 counter rejected')
else:raise AssertionError('counter')
out=dict(candidate_sha256=hashlib.sha256((ROOT/'var/t1617/slot2_exit_assets.py').read_bytes()).hexdigest(),checks=checks,scope='pure review; actual903 visibility only; slot2 gate synthetic')
(ROOT/'var/t1616/t1617-checks.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS',len(checks),'finite checks',out['candidate_sha256'])
