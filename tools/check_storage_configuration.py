"""T461 root opt-in: fixed read-only storage NPC placement configuration.

Import/help/digest are offline. Execution requires root exclusivity attestation;
this tool acquires no game lock and never calls a gateway or game service.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

import check_starter_reward_save as transport

prior = transport.prior
require = prior.require
ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'storage-npc-type3-maps57-111-112-130-v1'
FIELDS = ('idx', 'type', 'birth_zone_idx', 'birth_zone_x', 'birth_zone_y')
MAPS = (57, 111, 112, 130)
MAX_ROWS = 64
QUERY = ('SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y '
         'FROM S_Data.s_npc WHERE type=3 AND birth_zone_idx IN (57,111,112,130) '
         'ORDER BY birth_zone_idx,idx LIMIT 65;')
# The reviewed transport's numeric-only filter silently drops NULL rows. Keep
# every tabular line (and malformed one-column numeric/NULL lines), then reject
# missing/non-numeric cells locally. Authentication/SQL/logout code is unchanged.
OLD_ROWS = "    rows=[list(map(int,line.strip().split('\\t'))) for line in output.splitlines() if re.fullmatch(r'-?\\d+(?:\\t-?\\d+)+',line.strip())]"
NEW_ROWS = r"""    rows=[]
    for line in output.splitlines():
        line=line.strip('\r')
        if '\t' in line or re.fullmatch(r'-?[0-9]+|NULL',line):
            rows.append([int(v) if re.fullmatch(r'-?[0-9]{1,20}',v) else None
                         for v in line.split('\t')])"""
require(transport.REMOTE.count(OLD_ROWS) == 1, 'Reviewed transport parser changed')
REMOTE = transport.REMOTE.replace(OLD_ROWS, NEW_ROWS, 1)
SOURCE_NAMES = (
    'tools/check_storage_configuration.py', 'tests/unit/test_storage_configuration.py',
    'docs/tasks/T461-storage-configuration.md',
    'tools/check_evasion_configuration.py', 'tools/check_npc_configuration.py',
    'tools/check_starter_reward_save.py', 'tools/check_created_character_save.py',
    'tools/check_inventory_save.py', 'tools/check_creation_slot.py',
    'tools/starter_reward_save_model.py', 'tools/research_item_duration.py',
    'gateway/starter_reward_snapshot.py', 'gateway/starter_reward_manifest.py',
    'gateway/pet_view.py', 'gateway/entry.py', 'gateway/skill_effects.py', 'gateway/npc.py',
)
LIMITS = (
    'Only S_Data.s_npc type3 in maps57/111/112/130 and five public numeric columns.',
    'LIMIT65 detects overflow; at most64 rows are accepted, never silently truncated.',
    'Zero rows is a valid configuration observation, not proof of service unavailability.',
    'Database snapshot only: not running memory, current kind5 index or live service verification.',
    'No account/save rows, gameplay, process access, automatic retry or recovery.',
    'Root exclusivity is an attestation, not an acquired lock or process verification.',
    'Transport loss can leave query/logout unknown; root must resolve before any further query.',
)


def parse_rows(rows):
    require(type(rows) is list and len(rows) <= MAX_ROWS, 'Configuration row bound exceeded')
    seen = set()
    previous = None
    for row in rows:
        require(type(row) is list and len(row) == len(FIELDS), 'Five numeric columns required')
        require(all(type(v) is int for v in row), 'Strict integer configuration')
        idx, kind, zone, x, y = row
        require(0 <= idx <= 65535 and kind == 3 and zone in MAPS
                and 0 <= x <= 255 and 0 <= y <= 255, 'Configuration field bounds')
        key = (zone, idx)
        require(idx not in seen and (previous is None or previous < key),
                'Unique NPC identity and ordered rows required')
        seen.add(idx)
        previous = key
    return dict(profile=PROFILE, fields=list(FIELDS), rows=[list(row) for row in rows],
                row_count=len(rows), empty_observation=not rows)


def run_console(credentials):
    keys = ('system_user', 'system_password', 'db_user', 'db_password')
    require(type(credentials) is dict and set(credentials) == set(keys), 'Credential keys')
    require(all(type(credentials[k]) is str and 0 < len(credentials[k]) <= 1024
                and not any(c in credentials[k] for c in '\r\n\0') for k in keys), 'Credential shape')
    payload = dict(credentials, query=QUERY)
    try:
        process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'],
            input=REMOTE.replace('PAYLOAD', repr(payload), 1), text=True,
            capture_output=True, timeout=50)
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
            require(type(reply['console_logged_out']) is bool
                    and reply['console_logged_out'] == diagnostic['console_logged_out'], 'Logout differs')
        else:
            require(set(reply) == {'read_only', 'console_logged_out', 'npc_columns', 'tabular_rows'}
                    and reply['console_logged_out'] is True and reply['npc_columns'] == [], 'Numeric reply')
            return parse_rows(reply['tabular_rows'])
    except Exception:
        raise transport.transport_failure('invalid_reply') from None
    raise transport.ConsoleFailure(diagnostic)


def source_fingerprints():
    return {name: prior.sha(prior.no_symlink(ROOT / name).read_bytes()) for name in SOURCE_NAMES}


def verify_source_commit(commit, sources):
    """Local read-only Git; every dependency must be tracked and equal to HEAD."""
    require(re.fullmatch('[0-9a-f]{40}', commit or ''), 'Source commit format')
    def git(*args):
        result = subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, timeout=10)
        require(result.returncode == 0, 'Source Git verification')
        return result.stdout
    require(git('rev-parse', 'HEAD').decode().strip() == commit, 'Source HEAD differs')
    tracked = set(git('ls-files', '-z', '--', *SOURCE_NAMES).decode().split('\0'))
    require(set(sources) == set(SOURCE_NAMES) and set(sources) <= tracked, 'All sources tracked')
    for name, digest in sources.items():
        require(prior.sha(git('show', commit + ':' + name)) == digest, 'Committed source bytes differ')


def run(result, args, sources):
    def guard():
        require(source_fingerprints() == sources, 'Source drift')
        verify_source_commit(args.source_commit, sources)
    guard()
    credentials = {}
    try:
        credentials = prior.load_credentials(args.setup_doc)
        guard()
        result['configuration_read_start_utc'] = datetime.now(timezone.utc).isoformat()
        result['configuration'] = run_console(credentials)
        result['configuration_read_end_utc'] = datetime.now(timezone.utc).isoformat()
        result.update(console_logged_in=True, console_logged_out=True)
    except transport.ConsoleFailure as error:
        result['diagnostic'] = error.diagnostic
        for name in ('console_logged_in', 'console_logged_out'):
            result[name] = error.diagnostic[name] if error.diagnostic['stage'] != 'transport' else None
        raise
    finally:
        credentials.clear()
        guard()
    result.update(status='configuration_observed', source_sha256_end=sources)


def main(argv=None):
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        options = [v.split('=', 1)[0] for v in argv if v.startswith('--')]
        require(len(options) == len(set(options)), 'Repeated options')
        ap = prior.SafeParser(description=__doc__, allow_abbrev=False)
        for name in ('print-source-digest', 'exclusive-root-lease', 'allow-read-only'):
            ap.add_argument('--' + name, action='store_true')
        for name in ('source-commit', 'source-digest'):
            ap.add_argument('--' + name)
        for name in ('setup-doc', 'output'):
            ap.add_argument('--' + name, type=Path)
        args = ap.parse_args(argv)
        if args.print_source_digest:
            require(not any(v is not None and v is not False for k, v in vars(args).items()
                            if k != 'print_source_digest'), 'Mixed mode')
            print(prior.source_digest(source_fingerprints()))
            return 0
        require(args.allow_read_only and args.exclusive_root_lease and args.setup_doc and args.output
                and re.fullmatch('[0-9a-f]{40}', args.source_commit or '')
                and re.fullmatch('[0-9a-f]{64}', args.source_digest or ''), 'Explicit root attestations')
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Source digest')
        verify_source_commit(args.source_commit, sources)
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T461', schema_version=1, configuration_profile=PROFILE, status='running',
        read_only=True, queries=[QUERY], queries_sha256=[prior.sha(QUERY.encode())],
        maximum_queries=1, maximum_console_logins=1, maximum_accepted_rows=MAX_ROWS,
        query_row_limit=65, retries=0, game_actions=False, service_process_access=False,
        gateway_access=False, lock_acquired=False, exclusive_root_lease_attested=True,
        runtime_loaded_verified=False, live_service_verified=False, kind5_index_verified=False,
        observation_scope='database_snapshot_only_not_runtime_memory', limits=list(LIMITS),
        source_digest=args.source_digest, source_sha256_start=sources,
        source_commit_verified=args.source_commit, console_logged_in=None, console_logged_out=None,
        observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        with prior.total_deadline():
            run(result, args, sources)
    except Exception:
        result.update(status='failed', error='inspection_failed')
    result['root_action_required'] = result['console_logged_out'] is not True
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        prior.validate_output(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, allow_nan=False, indent=2) + '\n')
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({k: result[k] for k in ('status', 'console_logged_in', 'console_logged_out')}))
    return 0 if result['status'] == 'configuration_observed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
