"""Replay fixed T541 actual pet recovery save/serial evidence; no SQL or game access."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import check_storage_pet_withdraw_save as driver

ROOT = Path(__file__).resolve().parents[1]
COMMIT = 'e7c89f9ed1ddfa807ad2154d90c24997c2c75e2f'
REPORT_SHA = '34c70a22dbcbc20c4d53da560207a78c13d87e6367e9d180509e42dd40f05e58'


def review(path, current=False):
    sha = lambda raw: hashlib.sha256(raw).hexdigest()
    raw = path.read_bytes()
    assert sha(raw) == REPORT_SHA
    report = json.loads(raw)
    assert report['tool'] == 'T541' and report['status'] == 'selected_fields_observed'
    assert report['source_commit'] == report['source_commit_end'] == COMMIT
    assert report['read_only'] is True and report['selected_fields_match'] is True
    assert report['inspection_complete'] is True and report['console_logged_out'] is True
    assert report['comparison_provisional_until_normal_logout'] is False
    assert report['root_action_required'] is False and report['retries'] == 0
    assert not any(report[k] for k in ('game_actions', 'gateway_access', 'service_process_access'))
    assert report['console_sessions_started'] == report['maximum_console_sessions'] == 1
    assert report['queries_dispatched'] == report['console_completed_steps'] == report['maximum_queries'] == 9
    sources = report['source_sha256_start']
    assert report['source_hashes_stable'] is True and sources == report['source_sha256_end']
    assert report['source_digest'] == driver.prior.source_digest(sources)
    for name, digest in sources.items():
        assert sha(subprocess.check_output(['git', 'show', COMMIT+':'+name], cwd=ROOT)) == digest, name
        if current:
            assert sha((ROOT/name).read_bytes()) == digest, name
    summary, terminal, public, storage, historical = driver.read_baseline()
    assert report['baseline'] == summary
    assert report['baseline_report_sha256'] == driver.REPORT_SHA
    assert report['baseline_root_proof_sha256'] == driver.ROOT_PROOF_SHA
    assert report['offline_evidence'] == dict(kind='pinned_historical_T539_terminal', epoch=145,
        close_epoch=144, retry=1, sha256=driver.OFFLINE_SHA, live_http_sample=False)
    assert terminal['epoch'] == 145
    assert report['query_sha256'] == [sha(sql.encode()) for _, sql in driver.QUERY_PLAN]
    observations = report['step_observations']
    assert list(observations) == [name for name, _ in driver.QUERY_PLAN]
    data = {}
    for name, obs in observations.items():
        assert obs['result_frame'] == 'complete' and obs['row_count'] == len(obs['rows'])
        serial_column = 5 if name.startswith('identity_') else 0 if name in ('pocket', 'stored') else None
        data[name] = [[int(value) if i == serial_column else value for i, value in enumerate(row)]
                      for row in obs['rows']]
    comparison = driver.model.compare(data, public, storage)
    assert comparison == report['comparison'] and comparison['selected_fields_match'] is True
    metadata = driver.model.validate_metadata(data['role_schema'], ('u_hero',))
    metadata.update(driver.model.validate_metadata(data['pet_schema'], ('u_hench_1', 'u_store_hench_1')))
    assert report['metadata'] == [dict(table=t, column=c, **value) for (t, c), value in metadata.items()]
    assert comparison['counts'] == dict(pocket=6, stored=0)
    continuity = driver.serial_continuity(comparison, historical)
    assert continuity == report['serial_continuity'] and continuity['match'] is True
    assert report['serial_continuity_match'] is True
    assert comparison['pocket'][5]['serial'] == historical['stored'][0]['serial'] == '7716543578150952972'
    assert comparison['pocket'][:5] == historical['pocket'] and comparison['stored'] == []
    assert comparison['character'] == historical['character']
    assert summary['old_receipt']['status'] == 'unconfirmed'
    assert summary['old_receipt']['source_observed'] is False
    assert summary['old_receipt']['destination_observed'] is True
    guard = report['registry_before']
    assert guard['epoch_high_water'] == 145 and guard['epoch_state'] == 'ready'
    assert len(report['local_guard_samples']) == 20
    for sample in report['local_guard_samples']:
        assert all(sample[k] == v for k, v in guard.items())
        assert sample['offline_file_sha256'] == driver.OFFLINE_SHA
    return dict(status='verified_pet_withdraw_save_serial_continuity', source_commit=COMMIT,
        report_sha256=REPORT_SHA, source_count=len(sources), source_git_verified=True,
        source_current_verified=current, registry_guard_samples=20, actual_selects=9,
        selected_fields_match=True, normal_console_logout_verified=True,
        pocket=comparison['pocket'], stored=comparison['stored'], offline_epoch=145,
        serial_continuity_verified=True, previous_report_sha256=driver.PREVIOUS_REPORT_SHA,
        old_receipt_confirmed=False,
        limitations=['T538-to-T541 selected SQL serial continuity only; no wire serial binding or earlier historical claim.',
            'Selected layout/resources only; no full growth/equipment/duration/other-assets SQL.',
            'No atomic snapshot, save queue barrier or crash durability.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('--current-sources', action='store_true')
    args = parser.parse_args()
    print(json.dumps(review(args.report, args.current_sources), ensure_ascii=False, indent=2))
