"""Read-only actual862 audit and release after exact owned normal close."""
from pathlib import Path
import importlib.util,hashlib,json,datetime as dt
ROOT=Path('/Users/jun/Repos/lrmm-web')
spec=importlib.util.spec_from_file_location('t1411_actual_wrapper',ROOT/'var/t1411_web.py')
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
out=ROOT/'var/t1411-prepare_pets01';r=w.read(out/'report.json')
def need(v,m):
    if not v:raise AssertionError(m)
def step(name):
    rows=[q['state']for q in r['steps']if q['step']==name];need(len(rows)==1,'Unique actual boundary');return rows[0]
need(r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Complete native party motion fields required'),'Exact preserved original failure')
need(r['normal_close_verified'] is True and r['ended_offline'] is True and r['source_hashes_stable'] is True and not r['errors'],'Actual normal closure/source proof')
need(all(w.sha(ROOT/p)==h for p,h in r['source_sha256'].items()),'Frozen570 actual sources')
need(w.sha(out/'packets.ndjson')==r['raw_sha256'],'Original raw hash')
rows=[json.loads(line)for line in (out/'packets.ndjson').read_text().splitlines()]
need([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/logout'],'Exactly one summon; no other business')
fresh,before,after,last=(step(k)for k in ('fresh_complete','pet0_before','pet0_candidate','root_failed_current'))
import test_equipment_enchant_live as flow
need(w.equal(flow.refined_entry_proof(rows,fresh),r['fresh_original_entry']),'Full original fresh entry')
asset=w.module('t1411_actual_asset','var/t1413/asset_guard.py')
life=w.preparation_lifecycle(before,rows);body=r['requests'][2]['body']
proof=w.positive_lifecycle(before,after,{k:v for k,v in body.items()if k!='request_id'},body['request_id'],life,rows,summon=True,pocket_slot=0,active_slot=0)
need(w.equal([proof],r['lifecycle_proofs']) and proof['receipt']['status']=='confirmed','Exact actual first summon')
full=asset.validate_step(before,after,rows,body=body,baseline=fresh)
need(w.equal(full,next(q['proof']for q in r['asset_checks']if q['label']=='confirmed0')),'Independent complete first operation assets')
tail=asset.validate_step(after,last,rows,baseline=fresh)
need(not [q for q in rows if q['received_ms']>last['bridge_ms']],'No unobserved raw close tail')
need(set(last['world']['pets'])=={'0:0',*('1:'+str(i)for i in range(1,8))},'One active seven pocket actual endpoint')
need(last['world']['pets']['0:0']['resource']==543 and all(q['cell']==q['target']==[94,107]for q in last['latest']),'Stationary exact selected source')
motion=next(q for q in last['latest']if q['slot']==1)
need(motion['deadline'] is None and motion['position_source']=='owner_stationary_report' and motion['generation']==last['world']['pets']['0:0']['generation'] and motion['motion_revision']==0,'Specific driver assumption mismatch')
runtime=w.read(ROOT/'var/t1411-prepare_pets01-runtime.json');actual=w.attest(runtime)
need(all(w.equal(actual[k],r['terminal_state'][k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Fresh exact863 complete close862')
audit=dict(status='root_partial_summon_verified_original_run_failed',report_sha256=w.sha(out/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),
    actual_epoch=862,offline_epoch=actual['epoch'],normal_close_verified=True,first_summon=proof,complete_asset_proof=full,post_confirmation_assets=tail,
    last_complete_step='root_failed_current',close_raw_tail=[],actual_motion=motion,
    remaining_summons=[dict(pocket_slot=6,active_slot=1,resource=2035),dict(pocket_slot=7,active_slot=2,resource=2034)],
    native_started=False,persistence_verified=False,vital_rollback_resolved=False,scope='First543 confirmed; original whole run remains failed; never replay source0')
w.put(out/'root-partial-audit.json',audit)
lease=w.read(ROOT/'var/t1411-prepare_pets01-lease-active.json')
lease.update(status='released',released_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),report_sha256=audit['report_sha256'],raw_sha256=r['raw_sha256'],
    audit_sha256=w.sha(out/'root-partial-audit.json'),normal_close_verified=True,offline_epoch=actual['epoch'],completed_summons=1,remaining_summons=2,native_started=False)
w.put(ROOT/'var/t1411-prepare_pets01-lease.json',lease)
print(json.dumps(dict(status=audit['status'],normal_close_verified=True,offline_epoch=actual['epoch'],active_pets=1,remaining_summons=2,released=True)))
