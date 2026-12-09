import sys,importlib.util,json,io,hashlib
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web')
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=load('runner',ROOT/'var/t1039_root_runner.py');a=load('auth',r.AUTH_SOURCE)
report=json.loads((ROOT/'var/t1039-moving-actual02/report.json').read_text());states={s['step']:s['state']for s in report['steps']};initial=states['login_gateway'];current=states['login_roster']
with (ROOT/'var/standalone-events.ndjson').open('rb')as f:f.seek(report['authentication_journal_offset']);data=f.read()
rows=[]
for line in data.splitlines():
 q=json.loads(line)
 if initial['last_event_id']<q['id']<=current['last_event_id']:rows.append(q)
class Memory:
 def __init__(self,rows):self.data=b'\n'.join(json.dumps(q).encode() for q in rows)+b'\n'
 def stat(self):return SimpleNamespace(st_size=len(self.data))
 def open(self,mode):return io.BytesIO(self.data)
def verify(rows):
 filtered=r.root_auth_rows(a,Memory(rows),0,initial,current)
 return a.auth_boundary(initial,current,report['requests'],filtered)
def denied(rows):
 try:verify(rows)
 except (AssertionError,ValueError,KeyError):return True
 return False
proof=verify(rows);print('actual metadata',{'initial_epoch':initial['epoch'],'selection_epoch':proof['context']['epoch'],'event_count':len(rows),'hero_count':sum(q['type']=='hero_revival'for q in rows),'selection_proved':proof['selection_id']==current['character_selection']['selection_id']})
i=next(i for i,q in enumerate(rows)if q['type']=='hero_revival');results={}
for label,change in [('operation',lambda q:q['state'].update(operation={})),('eligible_true',lambda q:q['state'].update(eligible=True)),('death_revision_one',lambda q:q['state'].update(death_revision=1)),('wrong_id',lambda q:q.update(id=q['id']+1)),('later_epoch',lambda q:q.update(epoch=q['epoch']+1)),('extra_state',lambda q:q['state'].update(extra=None)),('eligible_int_zero',lambda q:q['state'].update(eligible=0)),('death_revision_false',lambda q:q['state'].update(death_revision=False)),('death_revision_float',lambda q:q['state'].update(death_revision=0.0))]:
 mutated=deepcopy(rows);change(mutated[i]);results[label+'_rejected']=denied(mutated)
mutated=deepcopy(rows);mutated.insert(i+1,deepcopy(mutated[i]));results['duplicate_rejected']=denied(mutated)
mutated=deepcopy(rows);hero=mutated.pop(i);j=next(j for j,q in enumerate(mutated)if q['type']=='protocol');mutated.insert(j+1,hero);results['after_protocol_rejected']=denied(mutated)
mutated=deepcopy(rows);mutated[0]['token']='private-test';filtered=r.root_auth_rows(a,Memory(mutated),0,initial,current);results['token_filtered']=all('token'not in q for q in filtered)
mutated=deepcopy(rows);hero=mutated.pop(i);j=next(j for j,q in enumerate(mutated)if q['type']=='phase'and q.get('phase')=='login');mutated.insert(j,hero);results['before_login_rejected']=denied(mutated)
mutated=deepcopy(rows);mutated[i]['bridge_ms']=current['bridge_ms']+1;results['beyond_snapshot_rejected']=denied(mutated)
filtered=r.root_auth_rows(a,Memory(rows),0,initial,current);results['only_one_removed']=len(filtered)==len(rows)-1 and not any(q['type']=='hero_revival'for q in filtered)
results['archive_hash_unchanged']=hashlib.sha256(r.AUTH_SOURCE.read_bytes()).hexdigest()==r.AUTH_SHA
assert all(results.values()),results
print(results)
print('runner_sha256',hashlib.sha256((ROOT/'var/t1039_root_runner.py').read_bytes()).hexdigest())
