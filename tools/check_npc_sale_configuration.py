"""T378 root opt-in: fixed NPC90 and seven ordinary-sale item configurations.

Import/help/digest are offline. One owned console login and fixed SELECT only.
No game actions, service access, arbitrary SQL, retry, quote or sale claim.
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
NPC_RESOURCE = 90
ITEMS = tuple(range(5904, 5911))
PROFILE = 'npc90-items5904-5910-configuration-v1'
WIDTH = 10
NPC_FIELDS = ('idx', 'type', 'birth_zone_idx', 'birth_zone_x', 'birth_zone_y',
              'sell_type', 'sell_ratio')
ITEM_FIELDS = ('idx', 'type', 'price', 'maxCnt', 'duration', 'duration_type',
               'restrict_type', 'make_synergy_type', 'make_synergy_level')
NPC_BOUNDS = (65535, 255, 65535, 255, 255, 255, 255)
ITEM_BOUNDS = (19999, 255, 4294967295, 65535, 65535, 255, 65535, 255, 255)
ITEM_SQL = ','.join(map(str, ITEMS))
NPC_SELECT = ('SELECT 3780,' + ','.join('COALESCE('+f+',-1)' for f in NPC_FIELDS)
              + ',0,0 FROM S_Data.s_npc WHERE idx=90 ORDER BY idx LIMIT 2')
ITEM_SELECT = ('SELECT 3781,' + ','.join('COALESCE('+f+',-1)' for f in ITEM_FIELDS)
               + ' FROM S_Data.s_item WHERE idx IN (' + ITEM_SQL + ') ORDER BY idx LIMIT 8')
# Counts also detect rows omitted by the established numeric console filter.
# Each count is bounded to the expected count plus one, not an entire table.
COUNT_SELECT = ('SELECT 3782,(SELECT COUNT(*) FROM (SELECT idx FROM S_Data.s_npc '
                'WHERE idx=90 LIMIT 2) bounded_npc),(SELECT COUNT(*) FROM '
                '(SELECT idx FROM S_Data.s_item WHERE idx IN (' + ITEM_SQL +
                ') LIMIT 8) bounded_items),' + ','.join(['0'] * 7))
QUERY = '(' + NPC_SELECT + ') UNION ALL (' + ITEM_SELECT + ') UNION ALL (' + COUNT_SELECT + ');'


def checked_fields(values, fields, bounds):
    require(len(values) == len(fields) and all(type(value) is int and
            0 <= value <= upper for value, upper in zip(values, bounds)),
            'Configuration field range')
    return dict(zip(fields, values))


def parse_rows(rows):
    require(type(rows) is list and len(rows) == 9, 'Exactly one NPC, seven items and counts required')
    require(all(type(row) is list and len(row) == WIDTH and all(type(n) is int
            and 0 <= n < 2**32 for n in row) for row in rows), 'Numeric fixed fields required')
    npc, items, counts = None, {}, None
    for row in rows:
        if row[0] == 3780:
            require(npc is None and row[1] == NPC_RESOURCE and row[8:] == [0, 0], 'NPC row')
            npc = checked_fields(row[1:8], NPC_FIELDS, NPC_BOUNDS)
        elif row[0] == 3781:
            require(row[1] in ITEMS and row[1] not in items, 'Item identity')
            items[row[1]] = checked_fields(row[1:], ITEM_FIELDS, ITEM_BOUNDS)
        elif row[0] == 3782:
            require(counts is None and row[3:] == [0] * 7, 'Count row')
            counts = row[1:3]
        else:
            raise ValueError('Unknown marker')
    require(npc is not None and set(items) == set(ITEMS) and counts == [1, 7],
            'Incomplete or duplicate configuration')
    return dict(schema_version=1, profile=PROFILE, npc=npc,
                items=[items[key] for key in ITEMS])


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
    names = ('tools/check_npc_sale_configuration.py',
        'tests/unit/test_npc_sale_configuration.py',
        'docs/tasks/T378-npc-sale-configuration.md',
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
        result['configuration'] = run_console(credentials)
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
    result = dict(tool='T378', schema_version=1, configuration_profile=PROFILE, status='running', read_only=True, queries=[QUERY],
        maximum_console_logins=1, game_actions=False, service_process_access=False,
        runtime_loaded_verified=False, live_service_verified=False, sale_quote_verified=False,
        sale_transaction_verified=False, funds_obtained=False,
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
