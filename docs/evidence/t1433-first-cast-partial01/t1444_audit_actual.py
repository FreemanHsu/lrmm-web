from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,sys,tarfile
sys.dont_write_bytecode=True;R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import single7_assets as a
D=R/'var/t1433-single7-02';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read(D/'report.json');rows=[json.loads(x)for x in(D/'packets.ndjson').read_text().splitlines()]
assert r['status']=='failed'and r['failure']==dict(type='AssertionError',message='Unknown/forbidden transaction or movement RX')and not r['errors']and r['normal_close_verified']is True and r['source_hashes_stable']is True
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/skills/allocate','/api/skill/self-effect','/api/logout']and all(q['http_status']==200 for q in r['requests'])
source=r['source_sha256']
with tarfile.open(D/'execution-sources.tar.gz','r:gz')as tf:
 mm=tf.getmembers();assert len(mm)==len(source)==611 and {v.name for v in mm}==set(source)
 for v in mm:assert v.isfile()and not Path(v.name).is_absolute()and '..'not in Path(v.name).parts and hashlib.sha256(tf.extractfile(v).read()).hexdigest()==source[v.name]
fresh=next(q['state']for q in r['steps']if q['step']=='fresh_entry');g=a.SingleSevenAssets(fresh,rows);n=2;observations=[]
for q in r['steps']:
 s=q['state'];label=q['step']
 if s['epoch']!=874 or s['bridge_ms']<fresh['bridge_ms']:continue
 if label.startswith('single7_allocation_result'):g.allocation=deepcopy(r['root_allocation_receipt']);n=3
 if label.startswith('single7_cast_result'):g.cast=deepcopy(r['root_cast_receipt']);n=4
 observations.append(dict(step=label,proof=g.observe(s,rows,requests=r['requests'][:n])))
for name,fn in(('allocation',a.allocation_proof),('cast',a.cast_proof)):
 for prefix in('root_','single7_'):
  proof=r[prefix+name+'_receipt'];assert a.c.raw_equal(proof,fn(proof['before'],proof['after'],proof['body'],rows))
last=r['steps'][-1]['state'];assert r['steps'][-1]['step']=='root_failed_current'and observations[-1]['proof']['effect_ended']is True and observations[-1]['proof']['recovered']is False
assert not[q for q in rows if q['epoch']==874 and q['received_ms']>last['bridge_ms']]
assert last['world']['skill_points']==3 and last['world']['player']['gold']==7978624 and last['world']['player']['stats'][11]==6 and [q for q in last['world']['skills']if q['skill']==7]==[dict(skill=7,level=1,allocated_sp=5)]
lease=read(R/'var/t1433-lease02.json');close=read(D/'root-close-audit.json');assert lease['status']=='released'and lease['report_sha256']==close['report_sha256']==sha(D/'report.json')and lease['raw_sha256']==r['raw_sha256']==sha(D/'packets.ndjson')and close['offline_epoch']==875
out=dict(status='root_first7_allocation_cast_end_verified_original_failed',original_status='failed',report_sha256=sha(D/'report.json'),raw_sha256=sha(D/'packets.ndjson'),archive_sha256=sha(D/'execution-sources.tar.gz'),source_count=611,root_replay_source_sha256=sha(R/'tests/browser/single7_assets.py'),proof_count=len(observations),all_six_pocket_assets=True,one_allocation=True,one_cast=True,server_effect_end=True,owner_BC_exact_repeat=True,normal_close_verified=True,offline_epoch=875,lease_released=True,completed_recovery=False,hard_refresh=False,selected_save=False,active_pet_vital_fixed=False)
assert not(D/'root-audit.json').exists();(D/'root-audit.json').write_text(json.dumps(out,indent=2)+'\n');(D/'root-replayed-assets.json').write_text(json.dumps(observations,indent=2)+'\n');print(json.dumps(out))
