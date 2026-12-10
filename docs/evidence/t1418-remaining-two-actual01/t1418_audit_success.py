"""Root finite actual866 two remaining summons audit; read-only runtime release."""
from pathlib import Path
import importlib.util,json,datetime as dt
ROOT=Path('/Users/jun/Repos/lrmm-web')
s=importlib.util.spec_from_file_location('t1418_success_wrapper',ROOT/'var/t1411_web.py');w=importlib.util.module_from_spec(s);s.loader.exec_module(w)
asset=w.module('t1418_success_asset','var/t1413/asset_guard.py');bridge=w.module('t1418_success_bridge','var/t1417/partial_assets_budget_bridge.py')
cfg=w.config('resume_pets');r=w.read(cfg.out/'report.json');rows=[json.loads(x)for x in (cfg.out/'packets.ndjson').read_text().splitlines()]
w.require(r['status']=='observed_requires_root_review' and r['normal_close_verified'] is True and r['source_hashes_stable'] is True and not r['errors'],'Complete two summons and close')
w.require(all(w.sha(ROOT/p)==h for p,h in r['source_sha256'].items()) and w.sha(cfg.out/'packets.ndjson')==r['raw_sha256'],'Frozen582 actual sources/raw')
w.require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/pets/summon','/api/logout'] and all(q['http_status']==200 for q in r['requests']),'Exactly two remaining summons')
def one(label):return w.cross.unique(r,label)
fresh=one('fresh_complete');old,_,last,oldrows=w.recent_reference()
intervals=[dict(start=old['observed_start_utc'],end=old['observed_end_utc'],source='actual864_zero_business_normal_close'),dict(start=r['clock_start']['utc'],end=r['fresh_clock']['utc'],source='current_remaining_two_summons_fresh')]
freshproof=bridge.compare_entries(last,fresh,oldrows,rows,intervals=intervals,expected_active_slots=(0,),current_start=r['clock_start'],current_fresh=r['fresh_clock'])
w.require(w.equal(freshproof,r['fresh_partial_mapping']['comparison']) and not freshproof['budget_bridges'],'Whole actual864 to fresh mapping; no new budget exception')
proofs=[];previous=fresh
for i,q in enumerate(r['requests'][2:4],1):
 before,after=one('pet'+str(i)+'_before'),one('pet'+str(i)+'_candidate')
 asset.validate_step(previous,before,rows,baseline=fresh)
 proof=asset.validate_step(before,after,rows,body=q['body'],baseline=fresh)
 w.require(w.equal(proof['receipt'],r['lifecycle_proofs'][i-1]) and q['body']['active_slot']==i and q['body']['pocket_slot']==(0,6,7)[i],'Exact actual remaining source and receipt')
 proofs.append(proof);previous=after
final=one('before_normal_close');tail=asset.validate_step(previous,final,rows,baseline=fresh)
w.require(set(final['world']['pets'])=={'0:0','0:1','0:2',*('1:'+str(i)for i in range(1,6))},'Three active and five pocket')
rawtail=[x for x in rows if x['received_ms']>final['bridge_ms']]
life=w.preparation_lifecycle(final,rows)
from pet_control import parse_pet_control
from test_pet_target_live import _rows
for row in rawtail:
 w.require(row['epoch']==final['epoch'] and row['received_ms']<=r['terminal_state']['bridge_ms'],'Bounded actual close tail')
 data=bytes.fromhex(row['data']);v=parse_pet_control(data)
 w.require(len(data)==5 and data[0]==0xbd and v['active_slot'] in (0,1,2) and v['index'] in (10,11),'Only actual natural active vital deltas in close tail')
 before=_rows(life.snapshot()['records'])['0:'+str(v['active_slot'])]['stats']
 w.require(before[v['index']]<=v['value']<=before[v['index']+2],'Tail vital nondecreasing within actual max')
 life.apply(data,final['epoch'],life.snapshot()['last_sequence']+1)
derived=_rows(life.snapshot()['records'])
runtime=w.read(cfg.runtime);actual=w.attest(runtime)
w.require(all(w.equal(actual[k],r['terminal_state'][k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Fresh exact owned normal close')
audit=dict(status='root_remaining_two_summons_verified',report_sha256=w.sha(cfg.out/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),normal_close_verified=True,offline_epoch=actual['epoch'],fresh_mapping=freshproof,operation_assets=proofs,final_assets=tail,close_raw_tail=rawtail,raw_tail_derived_pets=derived,complete_public_snapshot_after_tail=False,last_complete_step='before_normal_close',native_started=False,persistence_verified=False,vital_rollback_resolved=False)
w.put(cfg.out/'root-audit.json',audit)
lease=w.read(cfg.lease);lease.update(status='released',released_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),report_sha256=audit['report_sha256'],raw_sha256=r['raw_sha256'],audit_sha256=w.sha(cfg.out/'root-audit.json'),normal_close_verified=True,offline_epoch=actual['epoch'],completed_summons=2,native_started=False)
w.put(cfg.released,lease)
print(json.dumps(dict(status=audit['status'],epoch=final['epoch'],offline_epoch=actual['epoch'],raw=len(rows),clock_start=r['clock_start'],pets={k:dict(resource=p['resource'],stats=p['stats'],budget=p['budget'],equipment_durations=p['equipment_durations'])for k,p in final['world']['pets'].items()if p['storage']==0})))
