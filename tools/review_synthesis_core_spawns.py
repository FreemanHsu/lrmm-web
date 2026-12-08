"""Offline root recheck of the bounded T657 numeric SQL observation."""
import hashlib
import json
from pathlib import Path
import subprocess
import check_synthesis_core_spawns as model

ROOT = Path(__file__).resolve().parents[1]
REPORT = 'docs/evidence/t657-synthesis-core-spawns-01.json'


def verify():
    path = ROOT / REPORT
    report = json.loads(path.read_text())
    sha = lambda body: hashlib.sha256(body).hexdigest()
    assert report['tool'] == 'T657' and report['status'] == 'configuration_observed'
    assert report['actual_sql'] is True and report['synthetic_events'] is False
    assert report['read_only'] is True and report['inspection_complete'] is True
    assert report['observation_provisional'] is False and report['console_logged_out'] is True
    assert report['root_action_required'] is False
    assert report['console_sessions_started'] == 1 and report['retries'] == 0
    assert report['queries_dispatched'] == report['console_completed_steps'] == 5
    assert report['source_sha256_start'] == report['source_sha256_end']
    for name, digest in report['source_sha256_start'].items():
        body = subprocess.check_output(['git', 'show', report['source_commit'] + ':' + name], cwd=ROOT)
        assert sha(body) == digest
    assert report['source_digest'] == model.prior.source_digest(report['source_sha256_start'])
    assert report['queries'] == [query for _, query in model.QUERY_PLAN]
    assert report['query_sha256'] == [sha(query.encode()) for _, query in model.QUERY_PLAN]
    steps = report['step_observations']
    assert set(steps) == {name for name, _ in model.QUERY_PLAN}
    for observation in steps.values():
        assert observation['result_frame'] == 'complete'
        assert observation['row_count'] == len(observation['rows'])
    assert steps['tables']['rows'] == steps['tables_after']['rows']
    model.parse_tables(steps['tables']['rows'])
    assert model.parse_columns(steps['columns']['rows']) == report['selected_metadata']
    mobs = model.parse_mobs(steps['mobs']['rows'])
    zones = model.parse_zones(steps['zones']['rows'], mobs)
    assert mobs == report['mobs']
    assert model.summarize(mobs, zones) == report['configuration']
    selected = [g for g in report['configuration']['candidate_groups']
                if g['resource'] == 21 and g['map'] == 23]
    assert selected == [dict(resource=21, mob_idx=43, group=0, map=23, layer=1,
                             appear_rate=20, zone_present=True, mob_able=1)]
    return dict(status='verified_actual_synthesis_partner_spawn_configuration',
        source_commit=report['source_commit'], report_sha256=sha(path.read_bytes()),
        source_files=len(report['source_sha256_start']), queries=5,
        mob_rows=len(mobs), zone_rows=len(zones), selected_candidate=selected[0],
        normal_console_exit=True, missing_zone_rows=report['configuration']['missing_zone_rows'],
        limitations=['Selected configuration numeric rows only, not runtime spawns, natural core/sex probability or save proof.',
            'Zero unused group references retained; no zone0 row exists in selected result.',
            'Five SELECTs are not an atomic snapshot; no game assets changed.'])


if __name__ == '__main__':
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
