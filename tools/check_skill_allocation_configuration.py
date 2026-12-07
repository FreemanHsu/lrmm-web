"""T412 root opt-in: fixed skill1..31 maximum levels and cumulative SP thresholds.

Import/help/digest are offline. One owned console login and fixed SELECT only.
No game actions, service access, arbitrary SQL, retry or skill allocation success claim.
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
PROFILE = 'skill-allocation-1-31-configuration-v1'
PROPERTY_SELECT = ('SELECT 4120,COALESCE(skillIndex,-1),COALESCE(maxLevel,-1),0 '
    'FROM S_Data.s_SkillProperty WHERE skillIndex BETWEEN 1 AND 31 ORDER BY skillIndex LIMIT 32')
DATA_SELECT = ('SELECT 4121,COALESCE(skill_index,-1),COALESCE(level,-1),COALESCE(requireSP,-1) '
    'FROM S_Data.s_SkillData WHERE skill_index BETWEEN 1 AND 31 ORDER BY skill_index,level LIMIT 311')
COUNTS = ('SELECT 4122,(SELECT COUNT(*) FROM (SELECT skillIndex FROM S_Data.s_SkillProperty '
    'WHERE skillIndex BETWEEN 1 AND 31 LIMIT 32) p),(SELECT COUNT(*) FROM (SELECT skill_index '
    'FROM S_Data.s_SkillData WHERE skill_index BETWEEN 1 AND 31 LIMIT 311) d),0')
QUERY = '('+PROPERTY_SELECT+') UNION ALL ('+DATA_SELECT+') UNION ALL ('+COUNTS+');'


def parse_rows(rows):
    require(type(rows) is list and 2 <= len(rows) <= 342, 'Bounded rows required')
    require(all(type(r) is list and len(r)==4 and all(type(v) is int and 0<=v<=2**32-1 for v in r)
                for r in rows), 'Strict unsigned numeric rows')
    properties, data, counts = {}, {}, None
    for marker, skill, value, tail in rows:
        if marker==4120:
            require(1<=skill<=31 and skill not in properties and tail==0, 'Property identity or padding')
            properties[skill]=value
        elif marker==4121:
            require(1<=skill<=31 and (skill,value) not in data, 'Data identity')
            data[skill,value]=tail
        elif marker==4122:
            require(counts is None and tail==0, 'Counts identity or padding')
            counts=(skill,value)
        else: raise ValueError('Unknown marker')
    require(set(properties)==set(range(1,32)) and counts==(len(properties),len(data))
            and 0<len(data)<311, 'Incomplete, omitted or saturated rows')
    profiles, unavailable = {}, {}
    for skill, maximum in sorted(properties.items()):
        values=[data.get((skill,level)) for level in range(1,maximum+1)] if 1<=maximum<=9 else []
        if not 1<=maximum<=9: reason='max_level_outside_supported_range'
        elif any(v is None for v in values): reason='missing_threshold'
        elif any(v>65535 for v in values): reason='threshold_outside_u16'
        elif values!=sorted(values): reason='thresholds_not_nondecreasing'
        else:
            profiles[str(skill)]={'skill':skill,'max_level':maximum,'thresholds':values}
            continue
        unavailable[str(skill)]=reason
    return dict(schema_version=1,profile=PROFILE,
        properties=[{'skill':k,'max_level':v} for k,v in sorted(properties.items())],
        thresholds=[{'skill':k,'level':l,'required_sp':v} for (k,l),v in sorted(data.items())],
        supported_profiles=profiles,unavailable_profiles=unavailable)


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
    names = ('tools/check_skill_allocation_configuration.py',
        'tests/unit/test_skill_allocation_configuration.py',
        'docs/tasks/T412-skill-allocation-configuration.md',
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
    result = dict(tool='T412', schema_version=1, configuration_profile=PROFILE, status='running', read_only=True, queries=[QUERY],
        maximum_console_logins=1, game_actions=False, service_process_access=False,
        runtime_loaded_verified=False, live_service_verified=False, skill_allocation_verified=False,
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
