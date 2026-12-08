"""Recheck archived bounded SQL metadata/candidates; never connects or reads credentials."""
import hashlib
import json
from pathlib import Path
import subprocess
import check_synthesis_configuration as model

ROOT = Path(__file__).resolve().parents[1]


def verify():
    paths = ['docs/evidence/t650-synthesis-schema-02.json',
             'docs/evidence/t650-synthesis-candidates-01.json']
    reports = [json.loads((ROOT / path).read_text()) for path in paths]
    schema_report, report = reports
    for current in reports:
        assert current['status'] == 'configuration_observed'
        assert current['actual_sql'] is True and current['synthetic_events'] is False
        assert current['read_only'] is True and current['inspection_complete'] is True
        assert current['observation_provisional'] is False
        assert current['console_logged_out'] is True and current['root_action_required'] is False
        assert current['console_sessions_started'] == 1 and current['retries'] == 0
        assert current['offline_epoch'] == 270
        assert current['source_sha256_start'] == current['source_sha256_end']
        for path, digest in current['source_sha256_start'].items():
            body = subprocess.check_output(['git', 'show', current['source_commit'] + ':' + path], cwd=ROOT)
            assert hashlib.sha256(body).hexdigest() == digest
        for observation in current['step_observations'].values():
            assert observation['result_frame'] == 'complete'
            assert observation['row_count'] == len(observation['rows'])
    assert report['schema_report_sha256'] == hashlib.sha256((ROOT / paths[0]).read_bytes()).hexdigest()
    assert schema_report['source_commit'] == report['source_commit']
    assert schema_report['source_sha256_start'] == report['source_sha256_start']
    assert schema_report['offline_file_sha256'] == report['offline_file_sha256']
    metadata = schema_report['step_observations']
    profile = model.profile_from_rows(metadata['tables']['rows'], metadata['columns']['rows'])
    assert profile == schema_report['configuration'] == report['configuration']
    assert model.parse_tables(metadata['tables_after']['rows']) == profile['schema']
    for current, plan in zip(reports, (model.SCHEMA_PLAN, model.candidate_plan(profile))):
        assert current['queries'] == [query for _, query in plan]
        assert current['query_sha256'] == [hashlib.sha256(query.encode()).hexdigest() for _, query in plan]
        assert current['queries_dispatched'] == current['console_completed_steps'] == len(plan)
        steps = current['step_observations']
        assert steps['tables']['rows'] == metadata['tables']['rows'] == steps['tables_after']['rows']
        assert steps['columns']['rows'] == metadata['columns']['rows']
    steps = report['step_observations']
    candidates = model.parse_candidates(steps['candidates']['rows'], profile)
    recipes = model.parse_recipes(steps['recipes']['rows'], profile, candidates)
    assert candidates == report['candidates'] and recipes == report['recipes']
    return dict(status='verified_bounded_actual_configuration', source_commit=report['source_commit'],
        source_files=len(report['source_sha256_start']), metadata_queries=3, candidate_queries=5,
        reports={path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths},
        candidates=candidates, recipes=recipes,
        limitations=['Only the seven selected resources and pairs; no claim all recipes are absent.',
            'No game request, asset change, runtime-load verification, random outcome or save proof.',
            'Original failed metadata attempt remains failed and is separately archived.'])


def verify_partners():
    prior = verify()
    path = 'docs/evidence/t655-synthesis-partners-01.json'
    report = json.loads((ROOT / path).read_text())
    assert report['tool'] == 'T655' and report['mode'] == 'partners'
    assert report['status'] == 'configuration_observed' and report['actual_sql'] is True
    assert report['read_only'] is True and report['synthetic_events'] is False
    assert report['console_logged_out'] is True and report['console_sessions_started'] == 1
    assert report['root_action_required'] is False and report['observation_provisional'] is False
    assert report['inspection_complete'] is True and report['retries'] == 0
    assert report['schema_report_sha256'] == model.SCHEMA_SHA
    assert report['root_proof_sha256'] == model.ROOT_PROOF_SHA
    assert report['source_sha256_start'] == report['source_sha256_end']
    for name, digest in report['source_sha256_start'].items():
        body = subprocess.check_output(['git', 'show', report['source_commit'] + ':' + name], cwd=ROOT)
        assert hashlib.sha256(body).hexdigest() == digest
    schema = json.loads((ROOT / model.SCHEMA_ARCHIVE).read_text())
    assert report['offline_file_sha256'] == schema['offline_file_sha256'] and report['offline_epoch'] == 270
    steps = report['step_observations']; old = schema['step_observations']
    assert steps['tables']['rows'] == old['tables']['rows'] == steps['tables_after']['rows']
    assert steps['columns']['rows'] == old['columns']['rows']
    for observation in steps.values():
        assert observation['result_frame'] == 'complete' and observation['row_count'] == len(observation['rows'])
    profile = model.profile_from_rows(steps['tables']['rows'], steps['columns']['rows'])
    plan = model.partner_plan(profile)
    assert set(steps) == {step for step, _ in plan}
    assert report['queries'] == [query for _, query in plan]
    assert report['query_sha256'] == [hashlib.sha256(query.encode()).hexdigest() for _, query in plan]
    assert report['queries_dispatched'] == report['console_completed_steps'] == 6
    counts = model.parse_mode_counts(steps['mode_counts']['rows'])
    recipes = model.parse_partner_recipes(steps['partner_recipes']['rows'], profile, counts)
    species = model.parse_related_monsters(steps['related_monsters']['rows'], profile, recipes)
    assert report['configuration'] == profile and report['mode_counts'] == counts
    assert report['recipes'] == recipes and report['related_monsters'] == species
    return dict(status='verified_actual_current_pet_partners', source_commit=report['source_commit'],
        report_sha256=hashlib.sha256((ROOT / path).read_bytes()).hexdigest(),
        source_files=len(report['source_sha256_start']), queries=6, mode_counts=counts,
        recipes=recipes, related_monsters=species,
        limitations=['No core acquisition, runtime loading or actual C1/A0 outcome is inferred.',
            'Current four resources anchor a subset, not all 720 recipe implementation coverage.',
            'Normal SQL exit verified; no asset change or saved-character query.'])


if __name__ == '__main__':
    import sys
    assert sys.argv[1:] in ([], ['--partners'])
    print(json.dumps(verify_partners() if sys.argv[1:] else verify(), ensure_ascii=False, indent=2))
