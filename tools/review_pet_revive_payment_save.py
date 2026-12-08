"""Root offline review of T643 fixed five-SELECT observations; never SQL I/O."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import pet_revive_payment_save_model as model

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'docs/evidence/t643-paid-revive-save-01.json'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text())

def review():
    r=read(REPORT)
    assert r['tool']=='T643' and r['status']=='selected_fields_observed'
    assert all(r[k] is True for k in ('read_only','console_logged_out','inspection_complete','source_hashes_stable'))
    assert all(r[k] is False for k in ('root_action_required','observation_provisional'))
    assert r['maximum_queries']==r['queries_dispatched']==r['console_completed_steps']==5
    assert r['maximum_console_sessions']==r['console_sessions_started']==1 and r['retries']==0
    assert r['queries']==[query for _,query in model.QUERY_PLAN]
    assert r['query_sha256']==[hashlib.sha256(q.encode()).hexdigest() for q in r['queries']]
    assert r['source_sha256_start']==r['source_sha256_end']
    assert r['source_digest']==model.safe.prior.source_digest(r['source_sha256_start'])
    for name,digest in r['source_sha256_start'].items():
        assert hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+name],cwd=ROOT)).hexdigest()==digest
    live_path=ROOT/'docs/evidence/t641-paid-revive-actual01/report.json'
    proof_path=ROOT/'docs/evidence/t641-root-verification-01.json'
    offline_path=ROOT/'docs/evidence/t641-offline-final-state-01.json'
    assert sha(live_path)==r['live_report_sha256'] and sha(proof_path)==r['root_verification_sha256']
    assert sha(offline_path)==r['offline_file_sha256']
    proof,live=read(proof_path),read(live_path)
    assert all(proof[k] is True for k in model.PROOF_FLAGS)
    baseline=read(ROOT/model.BASELINE)
    assert sha(ROOT/model.BASELINE)==model.BASELINE_SHA
    base=next(x['state'] for x in baseline['steps'] if x['step']=='before_normal_close')
    expected=model.snapshot(live,r['offline_epoch'],live['source_commit'],base)
    assert r['expected']==dict(expected,input_report_status='passed')
    data,metadata={},{}
    assert list(r['step_observations'])==[step for step,_ in model.QUERY_PLAN]
    for step,_ in model.QUERY_PLAN:
        observation=r['step_observations'][step]
        assert observation['result_frame']=='complete' and observation['row_count']==len(observation['rows'])
        rows=[[int(v) if type(v) is str else v for v in row] for row in observation['rows']]
        model.validate_step(step,rows,metadata,expected);data[step]=rows
    assert model.comparison(data,metadata,expected)==r['comparison']
    assert r['registry_before']['epoch_high_water']==r['offline_epoch']==264
    assert r['registry_before']['epoch_state']=='ready' and r['local_guard_samples']
    assert all(s['registry']==r['registry_before'] for s in r['local_guard_samples'])
    target=next(p for p in r['comparison']['pets'] if p['hench_order']==1)
    assert target['state']==0 and target['baselevel']==16 and target['hp']==131
    return dict(status='verified_selected_paid_revive_saved_fields',report_sha256=sha(REPORT),
        source_commit=r['source_commit'],live_source_commit=live['source_commit'],
        live_report_sha256=sha(live_path),source_files_verified=len(r['source_sha256_start']),
        fixed_selects=5,console_sessions=1,console_logged_out=True,offline_epoch=264,
        gold=r['comparison']['gold'],six_pets_selected_fields_match=True,target=target,
        limits=['No SQL preimage, permanent wire identity or serial continuity claim.',
            'Selected wallet/pet columns only; no atomic/full-save or crash durability claim.'])

if __name__=='__main__':
    proof=review()
    if sys.argv[1:]==['--write-proof']:
        (ROOT/'docs/evidence/t643-root-verification-01.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    else:assert not sys.argv[1:]
    print(proof['status'])
