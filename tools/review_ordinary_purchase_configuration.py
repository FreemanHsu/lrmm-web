"""Offline replay of the fixed actual T548 numeric configuration observation."""
import hashlib
import json
from pathlib import Path
import subprocess
import check_ordinary_purchase_configuration as driver

ROOT=Path(__file__).resolve().parents[1]
COMMIT='8b823b7b6ade4c0cd8f7bf249727ba2bb22791c8'
SHA='aec65c1611411509079070ff0f7685ce3be9c041295d60635da92d74139da863'

def review():
    raw=(ROOT/'docs/evidence/t548-ordinary-purchase-configuration-01.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SHA
    d=json.loads(raw)
    assert d['source_commit']==COMMIT and d['read_only'] and d['status']=='configuration_observed'
    assert d['queries_dispatched']==d['console_sessions_started']==d['console_completed_steps']==1
    assert d['console_logged_out'] and d['inspection_complete'] and not d['observation_provisional'] and not d['root_action_required']
    assert d['source_hashes_stable'] and d['source_sha256_start']==d['source_sha256_end']
    assert driver.prior.source_digest(d['source_sha256_start'])==d['source_digest']
    for name,digest in d['source_sha256_start'].items():
        assert driver.sha(subprocess.check_output(['git','show',COMMIT+':'+name],cwd=ROOT))==digest,name
    assert d['queries']==[driver.QUERY] and d['query_sha256']==[driver.sha(driver.QUERY.encode())]
    assert d['observation']['result_frame']=='complete' and d['observation']['row_count']==1
    assert driver.parse_rows(d['observation']['rows'])==d['configuration']
    assert len(d['local_guard_samples'])==3 and d['registry_before']['epoch_high_water']==147
    for sample in d['local_guard_samples']:
        assert sample['registry']==d['registry_before'] and sample['offline_sha256']==d['offline_file_sha256']
    assert not any(d[k] for k in ('provider_approved','live_catalog_verified','game_actions','gateway_access','service_process_access','runtime_loaded_verified'))
    return dict(status='verified_read_only_configuration',report_sha256=SHA,actual_selects=1,
                source_count=len(d['source_sha256_start']),item=d['configuration']['item'],provider_approved=False)

if __name__=='__main__':print(json.dumps(review(),ensure_ascii=False,indent=2))
