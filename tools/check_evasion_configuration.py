"""T442 root opt-in: fixed skill1/lv1 evasion data and skill1 properties.

Import/help/digest are offline. One owned console login and fixed SELECT only.
No game actions, service access, arbitrary SQL, retry or skill execution success claim.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

import check_starter_reward_save as transport
import run_revive_math_probe as offline

prior = transport.prior
require = prior.require
ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'evasion-skill-1-level-1-configuration-v1'
SCHEMA_SOURCE_SHA256 = {
    's_SkillData.frm': '9f4bf2563f0bf8269510253dc9993031daaade0ff3ae376fbe3ebc32900c0835',
    's_SkillProperty.frm': '3cf2b4ec7c827d37cd1ec66daec5b8824086071c7418fdd8fc0e5136dcecdb60',
}
# Names/types pinned to the original FRM archive in the task document.
DATA_FIELDS = ('skill_index', 'level', 'consumedMp', 'maxTargetDistance',
               'targetRange', 'requireSP', 'continuityTime', 'coolTime')
PROPERTY_FIELDS = ('skillIndex', 'targetRangeClass', 'positiveEffect',
                   'effectIndex', 'effectingStat')
STRING_FIELDS = ('targetClass', 'pkTargetClass')
DATA_LIMITS = (255, 255, 255, 255, 255, 65535, 2**32-1, 2**32-1)
DATA_FROM = ('FROM S_Data.s_SkillData WHERE skill_index=1 AND level=1 LIMIT 2')
PROPERTY_FROM = ('FROM S_Data.s_SkillProperty WHERE skillIndex=1 LIMIT 2')
# Numeric-only transport: explicit byte length and all eight possible bytes.
# SQL is constructed solely from these immutable, local field names/positions.
PROJECTIONS = tuple('COALESCE(d.' + name + ',-1)' for name in DATA_FIELDS)
PROJECTIONS += tuple('COALESCE(p.' + name + ',-1)' for name in PROPERTY_FIELDS)
for _name in STRING_FIELDS:
    PROJECTIONS += ('COALESCE(LENGTH(p.' + _name + '),-1)',)
    PROJECTIONS += tuple('COALESCE(ASCII(SUBSTRING(CAST(p.' + _name
                         + ' AS BINARY),' + str(i) + ',1)),-1)' for i in range(1, 9))
PROJECTIONS += ('(SELECT COUNT(*) FROM (SELECT skill_index ' + DATA_FROM + ') dc)',
                '(SELECT COUNT(*) FROM (SELECT skillIndex ' + PROPERTY_FROM + ') pc)')
QUERY = ('SELECT ' + ','.join(PROJECTIONS)
         + ' FROM (SELECT ' + ','.join(DATA_FIELDS) + ' ' + DATA_FROM + ') d'
         + ' CROSS JOIN (SELECT ' + ','.join(PROPERTY_FIELDS + STRING_FIELDS)
         + ' ' + PROPERTY_FROM + ') p;')


def decode_string(values):
    """Restore bounded printable ASCII exactly; do not infer target semantics."""
    size, *codes = values
    require(1 <= size <= 8 and len(codes) == 8, 'String byte length')
    require(all(32 <= v <= 126 for v in codes[:size])
            and all(v == 0 for v in codes[size:]), 'String bytes or padding')
    return bytes(codes[:size]).decode('ascii')


def parse_rows(rows):
    require(type(rows) is list and len(rows) == 1 and type(rows[0]) is list
            and len(rows[0]) == 33, 'Exactly one complete fixed configuration required')
    row = rows[0]
    require(all(type(v) is int and 0 <= v <= 2**32-1 for v in row),
            'Strict unsigned numeric projection')
    require(row[:2] == [1, 1] and row[8] == 1 and row[-2:] == [1, 1],
            'Fixed identities and unique bounded counts')
    require(all(v <= bound for v, bound in zip(row[:8], DATA_LIMITS))
            and all(v <= 255 for v in row[8:13]), 'Original numeric field widths')
    data = dict(zip(DATA_FIELDS, row[:8]))
    properties = dict(zip(PROPERTY_FIELDS, row[8:13]))
    for i, name in enumerate(STRING_FIELDS):
        properties[name] = decode_string(row[13 + 9*i:22 + 9*i])
    return dict(schema_version=1, profile=PROFILE, skill=1, level=1,
                skill_data=data, skill_property=properties,
                bounded_row_counts=dict(skill_data=row[-2], skill_property=row[-1]))


def run_console(credentials):
    """Reuse the reviewed T310 transport; only this module supplies the SQL."""
    keys = ('system_user', 'system_password', 'db_user', 'db_password')
    require(type(credentials) is dict and set(credentials) == set(keys), 'Credential keys')
    require(all(type(credentials[k]) is str and 0 < len(credentials[k]) <= 1024
        and not any(c in credentials[k] for c in '\r\n\0') for k in keys), 'Credential shape')
    payload = dict(credentials, query=QUERY)
    try:
        process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'],
            input=transport.REMOTE.replace('PAYLOAD', repr(payload), 1),
            text=True, capture_output=True, timeout=50)
    except subprocess.TimeoutExpired:
        raise transport.transport_failure('ssh_timeout') from None
    except Exception:
        raise transport.transport_failure('transport_error') from None
    finally:
        payload.clear()
    if process.returncode != 0:
        raise transport.transport_failure('ssh_failed')
    try:
        require(len(process.stdout.encode()) <= 32768, 'Reply bound')
        reply = json.loads(process.stdout, object_pairs_hook=transport.unique_pairs)
        require(type(reply) is dict and reply.get('read_only') is True, 'Reply shape')
        if 'diagnostic' in reply:
            require(set(reply) == {'read_only', 'console_logged_out', 'diagnostic'}, 'Failure keys')
            diagnostic = transport.checked_diagnostic(reply['diagnostic'])
            require(type(reply['console_logged_out']) is bool and
                    reply['console_logged_out'] == diagnostic['console_logged_out'], 'Logout differs')
        else:
            require(set(reply) == {'read_only', 'console_logged_out', 'npc_columns', 'tabular_rows'}
                    and reply['console_logged_out'] is True and reply['npc_columns'] == [], 'Numeric reply')
            return parse_rows(reply['tabular_rows'])
    except Exception:
        raise transport.transport_failure('invalid_reply') from None
    raise transport.ConsoleFailure(diagnostic)


def source_fingerprints():
    names = ('tools/check_evasion_configuration.py',
        'tests/unit/test_evasion_configuration.py',
        'docs/tasks/T442-evasion-configuration.md',
        'tools/check_starter_reward_save.py', 'tools/check_created_character_save.py',
        'tools/check_inventory_save.py', 'tools/check_creation_slot.py',
        'tools/run_revive_math_probe.py', 'tools/starter_reward_save_model.py')
    return {name: prior.sha(prior.no_symlink(ROOT / name).read_bytes()) for name in names}


def run(result, args, sources):
    expected = offline.expected_offline(args.expected_offline_epoch,
                                       args.expected_close_epoch, args.expected_retry)
    def sample(label):
        require(source_fingerprints() == sources, 'Source drift')
        value = offline.offline_state()
        require(value == expected, 'Offline counters/close changed')
        result[label] = value
    sample('offline_before')
    credentials = {}
    try:
        credentials = prior.load_credentials(args.setup_doc)
        sample('offline_before_console')
        result['configuration_read_start_utc'] = datetime.now(timezone.utc).isoformat()
        result['configuration'] = run_console(credentials)
        result['configuration_read_end_utc'] = datetime.now(timezone.utc).isoformat()
        result.update(console_logged_in=True, console_logged_out=True)
    except transport.ConsoleFailure as error:
        result['diagnostic'] = error.diagnostic
        # Transport-only failure cannot prove whether a guest action happened.
        result['console_logged_in'] = (error.diagnostic['console_logged_in']
            if error.diagnostic['stage'] != 'transport' else None)
        result['console_logged_out'] = (error.diagnostic['console_logged_out']
            if error.diagnostic['stage'] != 'transport' else None)
        raise
    finally:
        credentials.clear()
        sample('offline_after')
    result.update(status='configuration_observed', source_sha256_end=sources)


def main(argv=None):
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        options = [v.split('=', 1)[0] for v in argv if v.startswith('--')]
        require(len(options) == len(set(options)), 'Repeated options')
        ap = prior.SafeParser(description=__doc__, allow_abbrev=False)
        for name in ('print-source-digest', 'exclusive-root-lease', 'execute-fixed-query'):
            ap.add_argument('--' + name, action='store_true')
        for name in ('gateway-pid', 'expected-offline-epoch', 'expected-close-epoch', 'expected-retry'):
            ap.add_argument('--' + name, type=int)
        for name in ('source-commit', 'loaded-source-commit', 'source-digest'):
            ap.add_argument('--' + name)
        for name in ('setup-doc', 'output'):
            ap.add_argument('--' + name, type=Path)
        args = ap.parse_args(argv)
        if args.print_source_digest:
            require(not any(v is not None and v is not False for k, v in vars(args).items()
                            if k != 'print_source_digest'), 'Mixed mode')
            print(prior.source_digest(source_fingerprints())); return 0
        require(args.execute_fixed_query and args.exclusive_root_lease
            and type(args.gateway_pid) is int and 0 < args.gateway_pid < 2**31
            and args.setup_doc and args.output
            and re.fullmatch('[0-9a-f]{40}', args.source_commit or '')
            and re.fullmatch('[0-9a-f]{40}', args.loaded_source_commit or '')
            and re.fullmatch('[0-9a-f]{64}', args.source_digest or ''), 'Explicit root attestations')
        offline.expected_offline(args.expected_offline_epoch, args.expected_close_epoch, args.expected_retry)
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Source digest')
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed'))); return 1
    result = dict(tool='T442', schema_version=1, configuration_profile=PROFILE, status='running', read_only=True, queries=[QUERY],
        maximum_console_logins=1, game_actions=False, service_process_access=False,
        runtime_loaded_verified=False, live_service_verified=False, skill_execution_verified=False,
        observation_scope='database_snapshot_only_not_runtime_memory',
        queries_sha256=[prior.sha(QUERY.encode())],
        original_schema_sha256=SCHEMA_SOURCE_SHA256,
        packet_success_verified=False, persistence_verified=False,
        source_digest=args.source_digest, source_sha256_start=sources,
        tool_disk_commit_attested=args.source_commit,
        gateway_loaded_commit_attested=args.loaded_source_commit,
        gateway_pid_attested=args.gateway_pid, exclusive_root_lease_attested=True,
        console_logged_in=None, console_logged_out=None,
        observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with prior.total_deadline():
            run(result, args, sources)
    except Exception:
        result.update(status='failed', error='inspection_failed')
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        prior.validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed'))); return 1
    print(json.dumps({k: result[k] for k in ('status', 'console_logged_in', 'console_logged_out')}))
    return 0 if result['status'] == 'configuration_observed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
