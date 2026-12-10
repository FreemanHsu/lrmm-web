"""Root actual864 zero-business audit. No game operations; retains original failure."""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path('/Users/jun/Repos/lrmm-web')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def need(v,m):
    if not v:raise AssertionError(m)
asset=load('t1418_actual_assets','var/t1417/partial_assets_budget_bridge.py')
out=ROOT/'var/t1411-resume_pets01';r=read(out/'report.json');rows=[json.loads(x)for x in (out/'packets.ndjson').read_text().splitlines()]
need(sha(out/'report.json')=='8af1c79b877eb9da6c3ade9f4ce30633251393fc34f7f1b0b05afe8d4ff2f751' and sha(out/'packets.ndjson')==r['raw_sha256']=='4c4d6d0307165317c98fa50a059149aa46146f2663d97d5c548709e6b9a4f759','Exact actual864 originals')
need(r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Actual fresh snapshot inside current clock window'),'Original failed report preserved')
need(r['normal_close_verified'] and r['source_hashes_stable'] and not r['errors'] and all(sha(ROOT/p)==h for p,h in r['source_sha256'].items()),'Frozen577 sources and normal close')
need([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout'] and all(q['http_status']==200 for q in r['requests']),'Actual zero business')
def one(name):
    values=[q['state']for q in r['steps']if q['step']==name];need(len(values)==1,'One exact boundary');return values[0]
fresh,last=one('fresh_complete'),one('root_failed_current');reference=asset.load_reference()
intervals=[dict(start=reference['evidence']['observed_start_utc'],end=reference['evidence']['observed_end_utc'],source='actual862_partial_normal_close'),
    dict(start=r['clock_start']['utc'],end=r['fresh_clock']['utc'],source='current_remaining_two_summons_fresh')]
independent=read(ROOT/'var/t1417/actual864-budget-bridge-result.json')
need([{k:v for k,v in q.items() if k!='source'} for q in intervals]==[{k:v for k,v in q.items() if k!='source'} for q in independent['intervals']], 'Same actual UTC intervals; evidence labels may differ')
intervals=independent['intervals']
proof=asset.compare_partial_fresh(fresh,rows,intervals=intervals,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
need(asset.equal(proof,independent['comparison']),'Independent complete endpoint audit agrees')
tail=asset.base.validate_step(fresh,last,rows,baseline=fresh)
need(not [q for q in rows if q['received_ms']>last['bridge_ms']],'No missing close raw tail')
need(set(last['world']['pets'])=={'0:0',*('1:'+str(i)for i in range(1,8))} and last['world']['pets']['0:0']['budget']==0,'Exact actual one-active endpoint')
loading=load('t1418_release_attest','var/t1082_observe_slot2.py');runtime=read(ROOT/'var/t1411-resume_pets01-runtime.json')
s=loading.local(runtime,expected_purpose='T1400 reviewed ordinary808 purchase and olive color; own loopback only')
need(all(asset.equal(s[k],r['terminal_state'][k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Fresh exact offline865 complete close864')
lease=read(ROOT/'var/t1411-resume_pets01-lease.json')
need(lease['status']=='released' and lease['report_sha256']==sha(out/'report.json') and lease['raw_sha256']==r['raw_sha256'],'Original normal release binding')
result=dict(status='root_zero_business864_assets_verified_original_failed',report_sha256=sha(out/'report.json'),raw_sha256=r['raw_sha256'],
    source_count=len(r['source_sha256']),normal_close_verified=True,offline_epoch=s['epoch'],original_report_status='failed',
    asset_mapping=proof,fresh_to_last_assets=tail,last_complete_step='root_failed_current',close_raw_tail=[],
    confirmed_active_slots=[0],remaining_summons=[1,2],business_POSTs=0,native_started=False,persistence_verified=False,vital_rollback_resolved=False,
    active_budget_boundary='Original pocket H+4c inherited3 versus new active67 B+4c1 zero; exact T616/T622/T270 classification only')
p=out/'root-zero-audit.json';need(not p.exists(),'Exclusive audit');p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],source_count=result['source_count'],offline_epoch=s['epoch'],business_POSTs=0)))
