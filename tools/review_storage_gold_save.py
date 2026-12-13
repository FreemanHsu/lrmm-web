"""Fixed T520 archive replay: selected fields only, no new SQL or live reads."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import check_storage_gold_save as driver
import review_storage_stack_save as prior_review
import storage_gold_save_model as model

ROOT = Path(__file__).resolve().parents[1]
COMMIT = '6280224f831799fafd558979e7a0e2e225971cb9'
T520_SOURCES = prior_review.ARCHIVED_STORAGE_SOURCES | {
    'docs/evidence/t517-gold-recovery-01/report.json', 'docs/evidence/t517-root-verification.json',
    'docs/tasks/T518-storage-gold-save-model.md', 'docs/tasks/T520-storage-gold-save-driver.md',
    'tests/unit/test_storage_gold_save_driver.py', 'tests/unit/test_storage_gold_save_model.py',
    'tools/check_storage_gold_save.py', 'tools/storage_gold_save_model.py',
}
REPORT_SHA = '7afd8dd56e0a614facc56f3ee7d340fa1d3e1e316a7e71e74dad95f6963d0888'
OFFLINE_SHA = '7314ef2c2336650404899a1a9fccd5783959b7b5fdbb89ee9a64344fe3bfc495'


def review(path, current=False):
    def sha(raw): return hashlib.sha256(raw).hexdigest()
    raw = path.read_bytes()
    assert sha(raw) == REPORT_SHA
    r = json.loads(raw)
    assert r['tool'] == 'T520' and r['status'] == 'selected_fields_observed'
    assert all(r[k] is True for k in ('read_only','selected_fields_match','inspection_complete','console_logged_out'))
    assert all(r[k] is False for k in ('comparison_provisional_until_normal_logout','root_action_required','game_actions','service_process_access','gateway_access'))
    assert r.get('console_diagnostic') is None
    assert r['queries_dispatched'] == r['maximum_queries'] == r['console_completed_steps'] == 11
    assert r['maximum_console_sessions'] == r['console_sessions_started'] == 1 and r['retries'] == 0
    assert r['query_sha256'] == [sha(q.encode()) for q in model.QUERIES]
    assert r['fixed_target'] == dict(name='1707120702',slot=2,type=0)
    assert r['source_commit'] == COMMIT
    sources = r['source_sha256_start']
    assert len(sources) == 38 and sources == r['source_sha256_end']
    assert set(sources) == T520_SOURCES
    assert driver.prior.source_digest(sources) == r['source_digest']
    for name, digest in sources.items():
        assert sha(subprocess.check_output(['git','show',COMMIT+':'+name],cwd=ROOT)) == digest, name
        if current: assert sha((ROOT/name).read_bytes()) == digest, name
    baseline,_ = driver.read_baseline()
    assert r['baseline'] == baseline
    assert r['baseline_report_sha256'] == driver.REPORT_SHA
    assert r['baseline_root_proof_sha256'] == driver.ROOT_PROOF_SHA
    assert r['offline_evidence'] == dict(kind='pinned_historical_T517_terminal',epoch=134,close_epoch=133,
                                      retry=1,sha256=OFFLINE_SHA,live_http_sample=False)
    registry = r['registry_before']
    assert registry['epoch_high_water'] == 134 and registry['epoch_state'] == 'ready'
    assert len(r['local_guard_samples']) == 24
    for sample in r['local_guard_samples']:
        assert {k:sample[k] for k in registry} == registry
        assert sample['offline_file_sha256'] == OFFLINE_SHA
    data = prior_review.decode_observations(r)
    comparison = model.compare(data)
    assert comparison == r['comparison'] and comparison['state'] == 'compared_fields_match'
    assert comparison['character']['gold'] == 9100
    assert comparison['store']['stored_gold'] == 4199999900
    assert comparison['store']['store_state'] == 5 and comparison['items'] == []
    assert comparison['selected_inventory'][0]['serial'] == '0'
    return dict(status='verified_selected_gold_save',report_sha256=REPORT_SHA,source_commit=COMMIT,
        source_count=38,source_git_verified=True,source_current_verified=current,
        fixed_select_count=11,normal_console_logout_verified=True,local_guard_count=24,
        registry_before=registry,comparison=comparison,selected_fields_match=True,
        persistence='partial_field_observation',pet_sql_verified=False,
        full_inventory_sql_verified=False,crash_atomicity_verified=False,
        new_sql_queries=0,live_access=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',type=Path)
    p.add_argument('--current-sources',action='store_true')
    a = p.parse_args()
    print(json.dumps(review(a.report,a.current_sources),ensure_ascii=False,indent=2))
