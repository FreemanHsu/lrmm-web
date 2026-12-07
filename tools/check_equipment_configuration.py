"""T387 root opt-in: fixed three equipment items and hero type0 configuration.

Import/help/digest are offline. One owned console login and fixed SELECT only.
No game actions, service access, arbitrary SQL, retry or equipment success claim.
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
ITEMS = (5910, 6162, 9004)
PROFILE = 'items5910-6162-9004-hero0-equipment-configuration-v1'
ITEM_FIELDS = ('idx', 'type', 'maxCnt', 'require_level', 'require_type',
               'require_value', 'equip_type', 'equip_part0', 'equip_part1',
               'equip_part2', 'block_part0', 'block_part1', 'duration',
               'duration_type', 'restrict_type', 'ech_type6', 'ech_typenum6', 'ech_x6')
HERO_FIELDS = ('type', 'equip_able')
WIDTH = 1 + len(ITEM_FIELDS)
U32_MAX = 2**32 - 1
ITEM_SQL = ','.join(map(str, ITEMS))
ITEM_SELECT = ('SELECT 3870,' + ','.join('COALESCE('+f+',-1)' for f in ITEM_FIELDS)
               + ' FROM S_Data.s_item WHERE idx IN (' + ITEM_SQL + ') ORDER BY idx LIMIT 4')
HERO_SELECT = ('SELECT 3871,' + ','.join('COALESCE('+f+',-1)' for f in HERO_FIELDS)
               + ',' + ','.join(['0'] * (WIDTH - 3))
               + ' FROM S_Data.s_hero WHERE type=0 ORDER BY type LIMIT 2')
# Bounded counts expose duplicate or NULL/non-numeric rows omitted by the
# established console numeric filter. No full-table counts or extra identities.
COUNT_SELECT = ('SELECT 3872,(SELECT COUNT(*) FROM (SELECT idx FROM S_Data.s_item '
                'WHERE idx IN (' + ITEM_SQL + ') LIMIT 4) bounded_items),'
                '(SELECT COUNT(*) FROM (SELECT type FROM S_Data.s_hero '
                'WHERE type=0 LIMIT 2) bounded_hero),' + ','.join(['0'] * (WIDTH - 3)))
QUERY = '(' + ITEM_SELECT + ') UNION ALL (' + HERO_SELECT + ') UNION ALL (' + COUNT_SELECT + ');'


def expected_configuration():
    # T385 static expectations; never substitute these for actual observations.
    items = [dict(zip(ITEM_FIELDS, (key, 1, 0, level, 0, 0, 23, 6, 0, 0,
                                  6, 0, 0, 0, 2, 0, 0, 0)))
             for key, level in zip(ITEMS, (5, 102, 140))]
    return dict(hero={'type': 0, 'equip_able': 201318434}, items=items)


def parse_rows(rows):
    require(type(rows) is list and len(rows) == 5,
            'Exactly three items, one hero and counts required')
    require(all(type(row) is list and len(row) == WIDTH and all(type(n) is int
            and 0 <= n <= U32_MAX for n in row) for row in rows), 'Numeric u32 fixed fields required')
    hero, items, counts = None, {}, None
    for row in rows:
        if row[0] == 3870:
            require(row[1] in ITEMS and row[1] not in items, 'Item identity')
            items[row[1]] = dict(zip(ITEM_FIELDS, row[1:]))
        elif row[0] == 3871:
            require(hero is None and row[1] == 0 and row[3:] == [0] * (WIDTH - 3), 'Hero row')
            hero = dict(zip(HERO_FIELDS, row[1:3]))
        elif row[0] == 3872:
            require(counts is None and row[3:] == [0] * (WIDTH - 3), 'Count row')
            counts = row[1:3]
        else:
            raise ValueError('Unknown marker')
    require(hero is not None and set(items) == set(ITEMS) and counts == [3, 1],
            'Incomplete or duplicate configuration')
    actual = dict(hero=hero, items=[items[key] for key in ITEMS])
    expected = expected_configuration()
    differences = []
    for name, observed, wanted in [('hero0', hero, expected['hero'])] + [
            ('item' + str(key), items[key], value) for key, value in zip(ITEMS, expected['items'])]:
        for field in wanted:
            if observed[field] != wanted[field]:
                differences.append(dict(record=name, field=field, expected=wanted[field], actual=observed[field]))
    return dict(schema_version=1, profile=PROFILE, **actual,
                matches_static_expectation=not differences, differences=differences)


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
    names = ('tools/check_equipment_configuration.py',
        'tests/unit/test_equipment_configuration.py',
        'docs/tasks/T387-equipment-configuration.md',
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
    result = dict(tool='T387', schema_version=1, configuration_profile=PROFILE, status='running', read_only=True, queries=[QUERY],
        maximum_console_logins=1, game_actions=False, service_process_access=False,
        runtime_loaded_verified=False, live_service_verified=False, equipment_transaction_verified=False,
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
