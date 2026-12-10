from pathlib import Path
import importlib.util,json,hashlib,datetime as dt
R=Path('/Users/jun/Repos/lrmm-web');s=importlib.util.spec_from_file_location('t1422_actual_return',R/'var/t1422_return.py');w=importlib.util.module_from_spec(s);s.loader.exec_module(w)
w.PRIOR_PINS=w.read(R/'var/t1422-return-pins.json');r=w.read(w.OUT/'report.json');rows=[json.loads(x)for x in (w.OUT/'packets.ndjson').read_text().splitlines()]
w.require(r['status']=='observed_return057_requires_root_review' and not r['errors'] and r['normal_close_verified'] is True and r['source_hashes_stable'] is True and r['ended_offline'] is True,'Completed ordinary return')
w.require(all(w.sha(R/p)==h for p,h in r['source_sha256'].items()) and w.sha(w.OUT/'packets.ndjson')==r['raw_sha256'],'Actual execution sources/raw unchanged')
paths=[q['path']for q in r['requests']];w.require(paths==['/api/login','/api/characters/select','/api/inventory/use-return-scroll','/api/logout'] and all(q['http_status']==200 for q in r['requests']),'One return and exact normal close')
def one(n):
 v=[q['state']for q in r['steps']if q['step']==n];w.require(len(v)==1,'Unique '+n);return v[0]
fresh,cancel,before,after,last=map(one,('return_fresh','return_cancelled','return_before','return_candidate_unvalidated','return_final'))
prior=w.prior_guard(fresh,rows);w.require(w.strict_equal(prior,r['prior808_mapping']),'Complete808 predecessor binding')
w.assets.idle_proof(fresh,cancel,rows);w.assets.idle_proof(cancel,before,rows)
body=r['requests'][2]['body'];proof=w.assets.return_proof(before,after,body,rows);w.require(json.dumps(proof,sort_keys=True,allow_nan=False)==json.dumps(r['return_assets'],sort_keys=True,allow_nan=False),'Actual one-scroll full asset proof')
w.assets.idle_proof(after,last,rows);tail=[q for q in rows if q['received_ms']>last['bridge_ms']];w.require(not tail,'No unreviewed close tail')
w.require(fresh['epoch']==868 and last['epoch']==869 and last['world']['map']=='057' and last['world']['inventory']['pocket']['1']['count']==97 and fresh['world']['inventory']['pocket']['1']['count']==98,'Actual source98 to97 and057 destination')
actual=w.attest(w.read(w.RUNTIME));w.require(all(w.strict_equal(actual[k],r['terminal_state'][k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Current exact offline close')
w.require(actual['epoch']==870 and actual['transport']['last_close']==dict(epoch=868,complete=True,roles=['login','manager','zone']),'Same-client return then normal close')
audit=dict(status='root_return_precondition_verified',report_sha256=w.sha(w.OUT/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),normal_close_verified=True,offline_epoch=actual['epoch'],final_step='return_final',prior808_mapping=prior,return_assets=proof,close_raw_tail=tail,one_return=True,source_before=98,source_after=97,actual_destination='057',selected_save_verified=False)
w.put(w.OUT/'root-audit.json',audit)
lease=w.read(w.LEASE);lease.update(status='released',released_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),normal_close_verified=True,offline_epoch=actual['epoch'],report_sha256=audit['report_sha256'],raw_sha256=audit['raw_sha256'],audit_sha256=w.sha(w.OUT/'root-audit.json'))
w.put(w.RELEASED,lease)
print(json.dumps({k:audit[k]for k in ('status','source_count','offline_epoch','source_before','source_after','actual_destination')}))
