"""T507 fixed, purely offline review of the preserved failed observation.

No credentials, sockets, SQL, registry, gateway, live state or retry. The original
failed report is never modified. Only known serial columns are decoded from
canonical decimal strings; every other value remains an actual integer/NULL.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

import check_storage_stack_save as original
import storage_stack_save_model as model

ROOT = Path(__file__).resolve().parents[1]
REPORT_NAME = 'docs/evidence/t507-stack-save-01.json'
# The evidence may be archived only in the main checkout when reviewing in a
# task tree. Both paths are fixed, and the content pin is identical.
MAIN_REPORT = Path('/Users/jun/Repos/lrmm-web') / REPORT_NAME
REPORT_SHA = 'f5413cac473346046df15eb88df59572d5e78b36aad7d6c68b0b4459ce49160b'
SOURCE_COMMIT = 'dcddec52e34ad8a94f6713e13260a789366a608a'
SOURCE_DIGEST = 'ad35541c6de10d3a0435d9dd77e094c37b3c3adae6556df580f0f72a12fead12'
# The T507 and T520 archives share these 30 paths at their respective commits.
# Keep the historical allowlists independent of today's driver import closure.
ARCHIVED_STORAGE_SOURCES = frozenset({
    'docs/tasks/T461-storage-configuration.md', 'docs/tasks/T475-storage-save.md',
    'docs/tasks/T505-stack-save-model.md',
    'gateway/durable_json_store.py', 'gateway/entry.py', 'gateway/npc.py',
    'gateway/pet_view.py', 'gateway/settings.py', 'gateway/skill_effects.py',
    'gateway/standalone.py', 'gateway/starter_reward_journal.py',
    'gateway/starter_reward_manifest.py', 'gateway/starter_reward_registry.py',
    'gateway/starter_reward_session.py', 'gateway/starter_reward_snapshot.py',
    'tests/unit/test_storage_configuration.py', 'tests/unit/test_storage_save.py',
    'tests/unit/test_storage_stack_save_model.py',
    'tools/check_created_character_save.py', 'tools/check_creation_slot.py',
    'tools/check_evasion_configuration.py', 'tools/check_inventory_save.py',
    'tools/check_npc_configuration.py', 'tools/check_starter_reward_save.py',
    'tools/check_storage_configuration.py', 'tools/check_storage_save.py',
    'tools/research_item_duration.py', 'tools/starter_reward_save_model.py',
    'tools/storage_save_model.py', 'tools/storage_stack_save_model.py',
})
T507_SOURCES = ARCHIVED_STORAGE_SOURCES | {
    'docs/evidence/t503-root-verification.json', 'docs/evidence/t503-stack-deposit-01/report.json',
    'docs/tasks/T507-stack-save-driver.md', 'tests/unit/test_storage_stack_save_driver.py',
    'tools/check_storage_stack_save.py',
}
OFFLINE_SHA = '54fc13cabba2d545908892ecc3ca0651a8f87bcc2ddbcd9fa2093b81e16aaaec'
REGISTRY_SHA = '3300edd4d03be54b23cb4cd1e52336f42c6ea3702e45a5d0a252e1b9718f4549'
RULE_PINS = {
    'docs/evidence/t250-starter-reward-save-04.json': '5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e',
    'docs/evidence/t120-merged-save.json': '7e920f0e7e11f0af8edb552117562ec10f1b3b810e073d577949bdfcacb8b822',
    'docs/evidence/t128-split-save.json': 'd93221afaea51773a5f1fc9fe668573d04aa133dabc2488eb960e51f7533b932',
}
require, sha, exact = original.require, original.sha, original.exact
SERIAL_COLUMNS = dict(identity_before=5, identity_after=5, items=0, hero=0, bag=0)
SHAPES = dict(tables=(2,5), storage_schema=(5,16), role_schema=(5,19),
    identity_before=(8,1), identity_after=(8,1), counts_before=(2,3), counts_after=(2,3),
    store=(4,2), items=(11,61), hero=(4,2), bag=(10,3))
LIMITS = [
    'Independent offline review of a fixed failed T507 report; original status remains failed and inspection_complete false.',
    'No new SQL or game action, credential/registry read, live HTTP sample, login or process access.',
    'Normal console logout and eleven complete SELECT frames are verified from the pinned original report.',
    'Original source35 is checked against Git dcddec52, not against the later current checkout.',
    'Original source/offline/registry guards cover 23 samples; no post-logout guard exists after the local parse failure.',
    'Ordinary item serial0 and repeated item serials are established by T113/T120/T250; addresses remain unique.',
    'Cross-domain serial equality is observed, not an identity proof or corruption assertion; no general split serial rule is proved.',
    'Original driver LIMITS said overlap requires serial review; this separate review applies the corrected evidence-backed item rule.',
    'Only selected bag2/store0 fields, state5, GP9000 and stored gold4200000000 match; serials/timestamps stay observed.',
    'No full inventory/pet save, transaction atomicity, crash durability or save-queue barrier proof.'
]


def read_original():
    path = ROOT/REPORT_NAME if (ROOT/REPORT_NAME).exists() else MAIN_REPORT
    report, digest = original.read_json(path, original.transport.MAX_REPORT_BYTES, REPORT_SHA)
    require(digest == REPORT_SHA, 'Fixed original failed report required')
    return report


def verify_historical_sources(report):
    sources = report['source_sha256_start']
    require(type(sources) is dict and len(sources) == 35 and set(sources) == T507_SOURCES,
            'Exact original source35 inventory required')
    require(original.prior.source_digest(sources) == SOURCE_DIGEST, 'Original source digest differs')
    for name, digest in sources.items():
        require(type(digest) is str and re.fullmatch('[0-9a-f]{64}', digest), 'Original source SHA format')
        result = subprocess.run(['git', '-C', str(ROOT), 'show', SOURCE_COMMIT+':'+name],
                                capture_output=True, timeout=10)
        require(result.returncode == 0 and sha(result.stdout) == digest, 'Original committed source bytes differ')
    for name, digest in RULE_PINS.items():
        original.read_json(ROOT/name, original.transport.MAX_REPORT_BYTES, digest)
    return dict(source_commit=SOURCE_COMMIT, source_digest=SOURCE_DIGEST, source_file_count=35,
                committed_bytes_verified=True, rule_evidence_sha256=dict(RULE_PINS))


def validate_envelope(report):
    require(report['tool'] == 'T507' and report['schema_version'] == 1
        and report['status'] == 'failed' and report['error'] == 'inspection_failed'
        and report['read_only'] is True and report['selected_fields_match'] is False
        and report['inspection_complete'] is False and report['comparison_provisional_until_normal_logout'] is True
        and report['console_logged_out'] is True and report['root_action_required'] is False,
        'Preserved failed report with confirmed normal logout required')
    require(all(exact(report[k],v) for k,v in dict(queries_dispatched=11, maximum_queries=11,
        console_completed_steps=11, maximum_console_sessions=1, console_sessions_started=1, retries=0).items())
        and report['query_step'] == 'identity_after' and report['game_actions'] is False
        and report['gateway_access'] is False and report['service_process_access'] is False,
        'Exactly one complete read-only fixed plan required')
    require(report['source_commit'] == SOURCE_COMMIT and report['source_digest'] == SOURCE_DIGEST
        and exact(report['query_sha256'], [sha(q.encode()) for q in model.QUERIES])
        and exact(report['fixed_target'], dict(name=model.NAME,slot=model.SLOT,type=0))
        and report['baseline_report_sha256'] == original.REPORT_SHA
        and report['baseline_root_proof_sha256'] == original.ROOT_PROOF_SHA,
        'Fixed query, source, target and baseline pins required')
    require(exact(report['offline_evidence'], dict(kind='pinned_historical_T503_terminal',epoch=126,
        close_epoch=125,retry=1,sha256=OFFLINE_SHA,live_http_sample=False)), 'Historical offline pin differs')
    registry = dict(epoch_high_water=126,epoch_state='ready',sha256=REGISTRY_SHA)
    require(exact(report['registry_before'],registry) and len(report['local_guard_samples']) == 23,
            'Original 23 local guards required')
    for sample in report['local_guard_samples']:
        require(set(sample) == {*registry,'checked_utc','offline_file_sha256'}
            and exact({k:sample[k] for k in registry},registry)
            and sample['offline_file_sha256'] == OFFLINE_SHA, 'Original local guard drift')
    diagnostic = original.transport.checked_diagnostic(report['console_diagnostic'])
    require(all(diagnostic[k] is True for k in ('console_logged_in','console_logged_out',
        'console_echo_disabled','console_echo_restored','query_done','query_command_sent'))
        and diagnostic['stage'] == 'logout' and diagnostic['code'] == 'internal'
        and diagnostic['last_prompt'] == 'login' and exact(diagnostic['query_exit_code'],0)
        and diagnostic['sql_error_code'] is None, 'Known host-stop normal logout required')


def decode_observations(report):
    observations = report['step_observations']
    require(type(observations) is dict and set(observations) == set(SHAPES), 'Exact eleven result groups required')
    data = {}
    for step,_ in model.QUERY_PLAN:
        frame = observations[step]
        require(type(frame) is dict and set(frame) == {'result_frame','row_count','rows'}
            and frame['result_frame'] == 'complete' and type(frame['row_count']) is int,
            'Complete result frame required')
        rows = frame['rows'];width,maximum = SHAPES[step]
        require(type(rows) is list and frame['row_count'] == len(rows) <= maximum, 'Reported row count/bound differs')
        decoded = []
        for row in rows:
            require(type(row) is list and len(row) == width, 'Exact numeric row width required')
            values = []
            for column,value in enumerate(row):
                if column == SERIAL_COLUMNS.get(step):
                    require(type(value) is str and re.fullmatch(r'0|[1-9][0-9]{0,19}',value)
                        and int(value) < 2**64, 'Canonical unsigned64 decimal serial required')
                    values.append(int(value))
                else:
                    require(value is None or type(value) is int and -2**63 <= value < 2**64,
                            'Only original integer/NULL nonserial values allowed')
                    values.append(value)
            decoded.append(values)
        data[step] = decoded
    return data


def review():
    report = read_original()
    validate_envelope(report)
    provenance = verify_historical_sources(report)
    data = decode_observations(report)
    comparison = model.compare(data)
    return dict(tool='T507-offline-review',schema_version=1,status='selected_fields_reviewed_offline',
        original_report_sha256=REPORT_SHA,original_status='failed',original_inspection_complete=False,
        original_report_modified=False,original_normal_console_logout_verified=True,
        original_complete_query_count=11,historical_source_verification=provenance,
        local_parser_failure=dict(error='ValueError: Item bounds',source='storage_save_model.item',
                                  rejected_field='item serial > 0',actual_item_serials=['0','0']),
        corrected_rule='unsigned64 item serial, zero and repeats allowed; unique storage/bag addresses',
        review_source_sha256={name:sha(original.prior.no_symlink(ROOT/name).read_bytes()) for name in (
            'tools/review_storage_stack_save.py','tools/storage_stack_save_model.py')},
        comparison=comparison,selected_fields_match=comparison['state']=='compared_fields_match',
        review_complete=True,new_sql_queries=0,network_access=False,credentials_loaded=False,
        registry_access=False,game_actions=False,persistence='partial_field_observation',limits=LIMITS,
        reviewed_utc=datetime.now(timezone.utc).isoformat())


def main(argv=None):
    try:
        parser=original.prior.SafeParser(description=__doc__,allow_abbrev=False)
        parser.add_argument('--output',type=Path,required=True)
        raw=list(sys.argv[1:] if argv is None else argv)
        args=parser.parse_args(raw)
        require(sum(a=='--output' or a.startswith('--output=') for a in raw)==1,'One fresh output required')
        output=original.prior.validate_output(args.output)
        result=review()
        original.ReportWriter(output).write(result)
    except Exception:
        print(json.dumps(dict(status='refused',error='offline_review_failed')))
        return 1
    print(json.dumps({k:result[k] for k in ('status','selected_fields_match','original_status','new_sql_queries')}))
    return 0 if result['selected_fields_match'] else 1


if __name__=='__main__':raise SystemExit(main())
