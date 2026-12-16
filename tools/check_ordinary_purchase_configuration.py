"""T548 root-only, one fixed read-only 3704 configuration SELECT.

Help/digest/preflight are offline, without credentials or registry access.
Execution observes configuration only; it never enables a purchase provider.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

import check_storage_save as shared

ROOT = Path(__file__).resolve().parents[1]
configuration = shared.configuration
transport, prior = configuration.transport, configuration.prior
require, sha = prior.require, prior.sha
sys.path.insert(0, str(ROOT / 'gateway'))
try:
    from starter_reward_registry import _validate_registry, MAX_BYTES as REGISTRY_MAX_BYTES
finally:
    sys.path.pop(0)

FIELDS = ('idx', 'type', 'price', 'maxCnt', 'require_level', 'require_type',
          'require_value', 'equip_type', 'equip_part0', 'equip_part1', 'equip_part2',
          'block_part0', 'block_part1', 'duration', 'duration_type', 'restrict_type',
          'make_synergy_type', 'make_synergy_level', 'roll_spell_idx',
          'roll_spell_level', 'rarity', 'barter_price')
# Selected numeric observation bounds, not a claim to have queried DB metadata.
# Narrow wire/profile fields are checked additionally; unknown semantics stay raw.
FIELD_MAX = dict.fromkeys(FIELDS, 0xffffffff)
FIELD_MAX.update(idx=65535, type=255, maxCnt=65535, duration_type=255,
                 make_synergy_type=255, make_synergy_level=255)
QUERY = ('SELECT ' + ','.join('COALESCE(' + f + ',-1)' for f in FIELDS)
         + ' FROM S_Data.s_item WHERE idx=3704 LIMIT 2;')
QUERY_PLAN = (('item3704', QUERY),)
REMOTE = (shared.REMOTE_PREFIX
          + shared.REMOTE_RUNNER.replace('FIXED_PLAN', repr(QUERY_PLAN), 1)
          .replace('FRAME_BODY', configuration.NEW_ROWS, 1))
REGISTRY = 'var/starter-reward-characters/registry.json'
# Actual Python import closure plus this task's review contract. Deliberately no
# old save reports, nine-query models, or unrelated historical source inventories.
SOURCE_NAMES = (
    'tools/check_ordinary_purchase_configuration.py',
    'tests/unit/test_ordinary_purchase_configuration.py',
    'docs/tasks/T548-ordinary-purchase-configuration.md',
    'docs/research/ordinary-purchase-contract.md', 'docs/research/basic-shop.md',
    'tools/check_storage_save.py', 'tools/storage_save_model.py',
    'tools/check_storage_configuration.py', 'tools/check_starter_reward_save.py',
    'tools/check_created_character_save.py', 'tools/check_inventory_save.py',
    'tools/check_creation_slot.py', 'tools/starter_reward_save_model.py',
    'tools/research_item_duration.py', 'gateway/starter_reward_registry.py',
    'gateway/starter_reward_journal.py', 'gateway/durable_json_store.py',
    'gateway/starter_reward_snapshot.py', 'gateway/starter_reward_manifest.py',
    'gateway/pet_view.py', 'gateway/entry.py', 'gateway/remote_presence.py',
    'gateway/skill_effects.py', 'gateway/npc.py',
)
LIMITS = [
    'One fixed s_item idx3704 SELECT, 22 columns, LIMIT2 detects duplicate rows; no accounts or other items.',
    'Database configuration snapshot only, not loaded runtime memory, current catalog, price or availability.',
    'No provider approval: actual fresh catalog intersection and generation review remain required.',
    'Full caller-supplied offline JSON SHA and matching ready registry epoch; normal close epoch is offline epoch minus one.',
    'Offline file and registry bytes stay unchanged before credentials, before dispatch and after normal console logout.',
    'Root exclusive lease and stopped gateway are attestations; root checks processes and ports separately.',
    'One fresh console, zero retries; dispatch reservation is persisted before CONTINUE and may have executed on failure.',
    'Raw numeric observations remain provisional until normal console logout and final local guards succeed.',
    'No gameplay, HTTP, process discovery, SQL mutation, recovery or full-save claim.',
]


def parse_rows(rows):
    require(type(rows) is list and len(rows) == 1, 'Exactly one row; missing or duplicate refused')
    row = rows[0]
    require(type(row) is list and len(row) == len(FIELDS), 'Exactly 22 columns required')
    require(all(type(v) is int for v in row), 'Integers only; NULL and bool refused')
    require(all(0 <= v <= FIELD_MAX[k] for k, v in zip(FIELDS, row)),
            'NULL sentinel or numeric field bounds')
    actual = dict(zip(FIELDS, row))
    require(actual['idx'] == 3704, 'Fixed item identity')
    # These are review observations, not rules declaring every nonzero value
    # illegal. In particular restrict_type is never treated as a purchase ban.
    zero_fields = FIELDS[4:15] + FIELDS[16:]
    reasons = ['nonzero_' + k for k in zero_fields if actual[k] != 0]
    if actual['type'] != 2:
        reasons.append('type_differs_from_static_ordinary_candidate')
    if actual['maxCnt'] != 999:
        reasons.append('max_count_differs_from_static_candidate')
    return dict(fields=list(FIELDS), values=list(row), item=actual,
                review_reasons=reasons, provider_approved=False,
                static_price_matches=actual['price'] == 10000,
                live_catalog_verified=False, runtime_loaded_verified=False)


def read_json(path, maximum, expected_sha=None):
    with prior.no_symlink(path).open('rb') as source:
        raw = source.read(maximum + 1)
    require(len(raw) <= maximum, 'JSON byte bound')
    digest = sha(raw)
    require(expected_sha is None or digest == expected_sha, 'JSON bytes changed')
    value = json.loads(raw, object_pairs_hook=transport.unique_pairs,
                       parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
    return value, digest


def validate_offline(state, epoch):
    require(type(epoch) is int and 1 <= epoch < 2**53, 'Offline epoch bound')
    require(type(state) is dict and state.get('mode') == 'standalone'
            and state.get('phase') == 'offline' and state.get('ready') is False
            and state.get('connected') is False and type(state.get('epoch')) is int
            and state['epoch'] == epoch and type(state.get('retry')) is int
            and 0 <= state['retry'] < 2**53
            and all(k in state and state[k] is None for k in ('world', 'pending', 'character_selection')),
            'Complete strict offline state required')
    expected = dict(last_close=dict(epoch=epoch-1, complete=True, roles=['login', 'manager', 'zone']),
                    manager_login_result=None, zone_port=None, zone_connections=0, handoffs=[])
    require(json.dumps(state.get('transport'), sort_keys=True, allow_nan=False)
            == json.dumps(expected, sort_keys=True), 'Normal previous epoch transport close required')
    return state


def read_offline(args):
    state, digest = read_json(args.offline_state, transport.MAX_REPORT_BYTES, args.offline_state_sha256)
    validate_offline(state, args.offline_epoch)
    return digest


def persistent_epoch(epoch):
    value, digest = read_json(ROOT / REGISTRY, REGISTRY_MAX_BYTES)
    value = _validate_registry(value)
    require(value['epoch_state'] == 'ready' and value['epoch_high_water'] == epoch,
            'Matching ready registry epoch required')
    return dict(epoch_high_water=epoch, epoch_state='ready', sha256=digest)


def source_fingerprints():
    return {p: sha(prior.no_symlink(ROOT / p).read_bytes()) for p in SOURCE_NAMES}


def verify_source_commit(commit, sources):
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}', commit), 'Full source commit required')
    def git(*args):
        result = subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, timeout=10)
        require(result.returncode == 0, 'Source Git check')
        return result.stdout
    require(git('rev-parse', 'HEAD').decode().strip() == commit, 'Source HEAD differs')
    require(set(sources) == set(SOURCE_NAMES), 'Source inventory differs')
    for name, digest in sources.items():
        require(sha(git('show', commit + ':' + name)) == digest, 'Committed source bytes differ')


def console_stream(credentials):
    return shared.ConsoleStream(credentials, remote=REMOTE)


def run_console(credentials, before_query, observe, result, checkpoint):
    return shared.run_console(credentials, before_query, observe, result, checkpoint,
                              query_plan=QUERY_PLAN, stream_factory=console_stream)


def inspect_configuration(result, args, sources, checkpoint=lambda: None):
    credentials = {}
    def sample():
        require(source_fingerprints() == sources, 'Source drift')
        verify_source_commit(args.source_commit, sources)
        digest = read_offline(args)
        registry = persistent_epoch(args.offline_epoch)
        require(registry == result.setdefault('registry_before', registry), 'Registry bytes drift')
        result.setdefault('local_guard_samples', []).append(dict(
            registry=registry, offline_sha256=digest, checked_utc=datetime.now(timezone.utc).isoformat()))
    def before_query(index, step):
        sample()
        result.update(queries_dispatched=index+1, dispatch_may_have_executed=True)
        checkpoint()  # Reserve before CONTINUE; never erase this on failures.
    def observe(index, step, frame, rows):
        bounded = (type(rows) is list and len(rows) <= 2 and all(
            type(row) is list and len(row) == 22 and all(v is None or type(v) is int
            and -2**63 <= v < 2**64 for v in row) for row in rows))
        result['observation'] = dict(result_frame=frame,
            row_count=len(rows) if type(rows) is list else None, rows=rows if bounded else None)
        checkpoint()
        require(frame == 'complete', 'Complete result frame required')
        result['configuration'] = parse_rows(rows)
        checkpoint()
    try:
        sample(); checkpoint()
        credentials = prior.load_credentials(args.setup_doc)
        run_console(credentials, before_query, observe, result, checkpoint)
        require(result['console_logged_out'] is True and result['console_completed_steps'] == 1,
                'Normal complete console logout required')
    finally:
        credentials.clear()
        # Failure also checks local bytes/epoch, without another query or login.
        sample()
    result.update(source_sha256_end=sources, source_hashes_stable=True,
                  inspection_complete=True, observation_provisional=False, status='configuration_observed')


def argument_parser():
    parser = prior.SafeParser(description=__doc__, allow_abbrev=False)
    for name in ('print-source-digest', 'preflight-only', 'read-only', 'exclusive-root-lease',
                 'gateway-stopped', 'execute-fixed-query'):
        parser.add_argument('--' + name, action='store_true')
    for name in ('source-commit', 'source-digest', 'offline-state-sha256'):
        parser.add_argument('--' + name)
    for name in ('setup-doc', 'offline-state', 'output'):
        parser.add_argument('--' + name, type=Path)
    parser.add_argument('--offline-epoch', type=int)
    return parser


def main(argv=None):
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        flags = [v.split('=', 1)[0] for v in argv if v.startswith('--')]
        require(len(flags) == len(set(flags)), 'Duplicate options')
        args = argument_parser().parse_args(argv)
        if args.print_source_digest:
            require(not any(v for k, v in vars(args).items() if k != 'print_source_digest'), 'Mixed digest mode')
            print(prior.source_digest(source_fingerprints()))
            return 0
        require(all(v for k, v in vars(args).items() if k not in ('print_source_digest', 'preflight_only')),
                'Explicit root attestations required')
        require(all(re.fullmatch('[0-9a-f]{64}', v) for v in (args.source_digest, args.offline_state_sha256)),
                'SHA format')
        output = prior.validate_output(args.output)
        require(output.relative_to((ROOT / 'var').resolve()).parts[0].startswith('t548-'), 'New var/t548-* report')
        prior.no_symlink(args.setup_doc)  # Path only, not credential contents.
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Source digest differs')
        verify_source_commit(args.source_commit, sources)
        read_offline(args)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed', network_access=False,
                credentials_loaded=False, registry_access=False, output_created=False)))
            return 0
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T548', schema_version=1, status='running', read_only=True,
        item=3704, fields=list(FIELDS), queries=[QUERY], query_sha256=[sha(QUERY.encode())],
        maximum_queries=1, maximum_console_sessions=1, retries=0, queries_dispatched=0,
        dispatch_may_have_executed=False, console_sessions_started=0, console_completed_steps=0,
        console_logged_out=True, root_action_required=False, inspection_complete=False,
        observation_provisional=True, source_hashes_stable=False, source_commit=args.source_commit,
        source_digest=args.source_digest, source_sha256_start=sources,
        offline_file_sha256=args.offline_state_sha256, offline_epoch=args.offline_epoch,
        normal_close_epoch=args.offline_epoch-1, exclusive_root_lease_attested=True,
        gateway_stopped_attested=True, lock_acquired=False, game_actions=False, gateway_access=False,
        service_process_access=False, runtime_loaded_verified=False, live_catalog_verified=False,
        provider_approved=False, limits=LIMITS, observed_start_utc=datetime.now(timezone.utc).isoformat())
    writer = shared.ReportWriter(output)
    try:
        writer.write(result)
        with prior.total_deadline():
            inspect_configuration(result, args, sources, lambda: writer.write(result))
    except Exception:
        result.update(status='failed', error='inspection_failed', inspection_complete=False,
                      observation_provisional=True, source_hashes_stable=False)
    result['root_action_required'] = result['console_logged_out'] is not True
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        writer.write(result)
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({k: result[k] for k in ('status', 'queries_dispatched', 'console_logged_out', 'root_action_required')}))
    return 0 if result['inspection_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
