"""T1431 finite archive/AST checks only; imports no project execution module."""
from pathlib import Path
import ast,gzip,hashlib,json,struct
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1431'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
D=R/'docs/evidence/t1418-remaining-two-actual01';N=R/'docs/evidence/t1411-native-not-started01'
rbytes=gzip.decompress((D/'report.json.gz').read_bytes());r=json.loads(rbytes);a=json.loads((D/'root-audit.json').read_text());lease=json.loads((D/'t1411-resume_pets02-lease.json').read_text())
rows=[json.loads(l)for l in (D/'packets.ndjson').read_text().splitlines()]
assert r['status']=='observed_requires_root_review' and not r['errors'] and r['normal_close_verified'] is True
assert a['status']=='root_remaining_two_summons_verified' and a['report_sha256']==hashlib.sha256(rbytes).hexdigest()
assert a['raw_sha256']==r['raw_sha256']==sha(D/'packets.ndjson')
assert lease['status']=='released' and lease['report_sha256']==a['report_sha256']
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/pets/summon','/api/logout']
assert [q['body']['active_slot']for q in r['requests'] if q['path']=='/api/pets/summon']==[1,2]
last=next(s['state']for s in r['steps']if s['step']=='before_normal_close')
tail=[q for q in rows if q['received_ms']>last['bridge_ms']]
assert tail==a['close_raw_tail'] and len(tail)==2
stats=list(last['world']['pets']['0:0']['stats']);observations=[]
for q in tail:
 b=bytes.fromhex(q['data']);assert len(b)==5 and b[:2]==b'\xbd\x00' and b[2]in(10,11)
 v=struct.unpack_from('<H',b,3)[0];observations.append({'raw':q,'index':b[2],'before':stats[b[2]],'after':v});assert v>=stats[b[2]];stats[b[2]]=v
assert stats==a['raw_tail_derived_pets']['0:0']['stats'] and a['complete_public_snapshot_after_tail'] is False
active={k:v for k,v in last['world']['pets'].items()if v['storage']==0}
assert set(active)=={'0:0','0:1','0:2'} and [active['0:'+str(i)]['resource']for i in range(3)]==[543,2035,2034]
nrows=[json.loads(l)for l in (N/'native.ndjson').read_text().splitlines()]
assert [q['type']for q in nrows]==['capture_listening','capture_stopped']
assert nrows[-1]['connections']==nrows[-1]['connections_completed']==0
assert json.loads((N/'lease.json').read_text())['status']=='released'
# Do not execute imported source. Check exact relevant function source windows.
def sourcefn(path,name):
 s=(R/path).read_text();t=ast.parse(s);n=next(x for x in t.body if isinstance(x,ast.FunctionDef)and x.name==name)
 return ast.get_source_segment(s,n),{'path':path,'start':n.lineno,'end':n.end_lineno}
recall,wr=sourcefn('var/t1411_web.py','recall_predecessor')
assert "<900"in recall and "closed_requires_web_assets"in recall and "normal_close_verified"in recall
cmp,cr=sourcefn('var/t1417/partial_assets_budget_bridge.py','compare_entries')
assert "if expected_active_slots==(0,):_partial_time"in cmp and "wall_seconds']<=901"in cmp
an,ar=sourcefn('var/t1414/analyze-budget.py','analyze')
assert "zone==[plan['a'],plan['b']]"in an and "p['stats'][11]>p['low_max']"in an and "0<wall<=900"in an
facts={'status':'finite_offline_source_checks_passed','actual_reference':{'report_sha256':a['report_sha256'],'raw_sha256':a['raw_sha256'],'source_commit':r['source_commit'],'source_count':len(r['source_sha256']),'epoch':last['epoch'],'start_utc':r['observed_start_utc'],'end_utc':r['observed_end_utc'],'map':last['world']['map'],'cell':last['world']['player']['cell'],'active':{k:{f:v[f]for f in ('resource','budget','stats','synergy','equipment_items','equipment_durations','generation','origin')}for k,v in active.items()},'raw_tail':observations,'complete_public_snapshot_after_tail':False},'old_native':{'events':[q['type']for q in nrows],'connections':0,'usable_as_AB':False},'source_windows':[wr,cr,ar],'execution_performed':False,'fresh_current_state_observed':False}
(O/'facts.json').write_text(json.dumps(facts,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'status':facts['status'],'old_native_connections':0,'history_active':[v['resource']for v in active.values()],'tail_fields':observations,'checks':'archive binding + original request slots + true tail decode + zero journal + three exact AST scope checks','not_live':True},indent=2))
