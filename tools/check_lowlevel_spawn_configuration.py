"""T347 root opt-in: bounded numeric configuration of four existing maps.

Import/help/digest are offline. One owned console login and fixed SELECT only.
No game actions, service access, arbitrary SQL, retry, or runtime spawn claim.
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
MAPS = (57, 111, 112, 130)
MAX_MOBS = 64
WIDTH = 22
MAP_SQL = ','.join(map(str, MAPS))
FILTER = 's.start_base_level<=3 AND (' + ' OR '.join(
    f'm.zone_idx{i} IN ({MAP_SQL})' for i in range(6)) + ')'
JOIN = ' FROM S_Data.s_mob m JOIN S_Data.s_monster s ON s.type=m.monster_type WHERE ' + FILTER
MOB_FIELDS = ['m.idx', 'm.monster_type', 's.start_base_level'] + [
    f'm.{field}{i}' for i in range(6)
    for field in ('zone_idx', 'birth_zone_layernum', 'appear_rate')]
# COALESCE exposes NULL as an invalid numeric value instead of letting the
# established console numeric filter silently omit a result row. Counts catch
# other missing/non-numeric rows. A 65th candidate is a refusal, not absence.
ZONES = 'SELECT 3470,idx,COALESCE(mob_able,-1),' + ','.join(['0'] * 19) + (
    f' FROM S_Data.s_zone WHERE idx IN ({MAP_SQL}) ORDER BY idx LIMIT 5')
MOBS = 'SELECT 3471,' + ','.join(f'COALESCE({f},-1)' for f in MOB_FIELDS) + JOIN + (
    f' ORDER BY m.idx LIMIT {MAX_MOBS + 1}')
COUNTS = 'SELECT 3472,COUNT(*),' + ','.join(['0'] * 20) + (
    f' FROM (SELECT m.idx{JOIN} LIMIT {MAX_MOBS + 1}) bounded_mobs')
QUERY = f'({ZONES}) UNION ALL ({MOBS}) UNION ALL ({COUNTS});'


def parse_rows(rows):
    require(type(rows) is list and 5 <= len(rows) <= MAX_MOBS + 5, 'Row bound')
    require(all(type(r) is list and len(r) == WIDTH and all(type(n) is int
        and 0 <= n < 2**32 for n in r) for r in rows), 'Numeric fixed fields required')
    zones, mobs, counts = {}, [], []
    seen = set()
    for row in rows:
        if row[0] == 3470:
            require(row[1] in MAPS and row[1] not in zones and row[2] in (0, 1)
                    and row[3:] == [0] * 19, 'Zone row')
            zones[row[1]] = row[2]
        elif row[0] == 3471:
            require(row[1] not in seen and row[2] > 0 and row[3] <= 3, 'Candidate row')
            seen.add(row[1])
            groups = [dict(group=i, map=row[4+i*3], layer=row[5+i*3],
                           appear_rate=row[6+i*3]) for i in range(6)
                      if row[4+i*3] in MAPS]
            require(groups, 'Candidate must match an existing map')
            mobs.append(dict(mob_idx=row[1], resource=row[2], start_base_level=row[3],
                             configured_groups=groups))
        elif row[0] == 3472:
            require(row[2:] == [0] * 20, 'Count padding')
            counts.append(row[1])
        else:
            raise ValueError('Unknown marker')
    require(set(zones) == set(MAPS) and counts == [len(mobs)]
            and len(mobs) <= MAX_MOBS, 'Incomplete or saturated configuration result')
    return dict(zones=[dict(map=m, mob_able=zones[m]) for m in MAPS],
                candidates=sorted(mobs, key=lambda m: m['mob_idx']),
                candidate_count=len(mobs), candidate_limit_saturated=False)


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
    names = ('tools/check_lowlevel_spawn_configuration.py',
        'tests/unit/test_lowlevel_spawn_configuration.py',
        'docs/tasks/T347-lowlevel-spawn-configuration.md',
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
    result = dict(tool='T347', status='running', read_only=True, queries=[QUERY],
        maximum_console_logins=1, game_actions=False, service_process_access=False,
        runtime_spawns_verified=False, combat_safety_verified=False, funds_obtained=False,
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
