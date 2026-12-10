"""T1061 root-only before/after selected observation. Offline help/digest/preflight.
One unchanged controlled console, four fixed SELECTs, zero retries.
"""
import copy
import hashlib
import os
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from types import FunctionType
import check_quest2_acceptance_save as accepted_driver
import npc300_guidance_save_model as model

safe = model.safe
shared, prior = safe.shared, safe.prior
require, sha, exact = model.require, safe.sha, model.exact
ROOT = Path(__file__).resolve().parents[1]
QUERY_PLAN = model.QUERY_PLAN
FRAME_BODY = accepted_driver.FRAME_BODY
REMOTE = shared.REMOTE_PREFIX + shared.REMOTE_RUNNER.replace('FIXED_PLAN', repr(QUERY_PLAN), 1).replace('FRAME_BODY', FRAME_BODY, 1)
SOURCE_NAMES = tuple(sorted(set(accepted_driver.SOURCE_NAMES) | {
    'tools/check_tree_handoff_save.py', 'tools/tree_handoff_save_model.py',
    'tools/check_npc300_guidance_save.py', 'tools/npc300_guidance_save_model.py',
    'tests/unit/test_npc300_guidance_save.py', 'gateway/quest_handoff.py',
    'gateway/npc300_guidance.py', 'gateway/quest_state.py', 'gateway/npc.py',
    'gateway/pet_revive_scroll.py', 'gateway/consumables.py',
    'gateway/gameplay.py', 'gateway/equipment.py', 'gateway/pet_control.py',
    'gateway/pet_growth.py', 'gateway/pet_lifecycle.py', 'gateway/pet_equipment.py', 'gateway/pet_revive.py',
    'gateway/shop.py', 'gateway/pet_revive_intent.py',
    'gateway/standalone.py', 'gateway/bridge.py',
    'docs/tasks/T1061-npc300-selected-save-contract.md',
    'docs/tasks/T1061-npc300-selected-save.md',
    'docs/tasks/T1053-npc165-admission.md', 'docs/tasks/T1054-npc300-guidance-contract.md',
    'docs/tasks/T1056-npc300-session-contract.md',
    'docs/evidence/t817-npc300-entry/quest54.lua',
    'docs/evidence/t817-npc300-entry/quest54.json',
    'docs/evidence/t817-npc300-entry/native-excerpts.txt'}))
LIMITS = [
    'Fixed owner1/slot2/type0/name1707120702/serial7716523971272904706; actual identity before/after.',
    'Only selected u_QuestLog165/167 and its metadata; no unrelated switches or write SQL.',
    'Missing rows, SQL NULL, zero and all schema-valid u8 states remain distinct.',
    'Before has no required quest status; web >=200 admission is not a database/original rule.',
    'Original 42/A7 receipts and root-bound interval show visible results, not Lua return values.',
    'UNIX_TIMESTAMP uses DB date semantics; dates/counts are observations, not predicted ACKs.',
    'Independent SELECTs are not atomic, a save barrier, crash durability or complete save.',
    'Root gateway-stopped/exclusive lease attestations are not a process lock.',
    'One fresh console, four SELECTs, zero retries; unknown exit remains provisional.']


def source_fingerprints():
    return {p: sha(prior.no_symlink(ROOT / p).read_bytes()) for p in SOURCE_NAMES}


def _bind(function):
    require(function.__closure__ is None, 'Reviewed executor gained a closure')
    return FunctionType(function.__code__, globals(), function.__name__, function.__defaults__)


verify_source_commit = _bind(accepted_driver.verify_source_commit)
_inspect_selected = _bind(accepted_driver.inspect_save)


def shutdown_registry(proof):
    """Read fixed stopped local files, streaming the full original journal SHA.

    No JSON parsing or reporting of earlier log records; only the exact final
    phase event is retained. The old API snapshot and registry are never edited.
    """
    journal = prior.no_symlink(ROOT / model.SHUTDOWN_JOURNAL)
    digest = hashlib.sha256()
    total, tail = 0, b''
    with journal.open('rb') as stream:
        before = os.fstat(stream.fileno())
        require(before.st_size == proof['journal_bytes'], 'Frozen journal byte size')
        while True:
            chunk = stream.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            require(total <= model.MAX_SHUTDOWN_JOURNAL, 'Journal byte bound')
            digest.update(chunk)
            tail = (tail + chunk)[-(model.MAX_SHUTDOWN_EVENT + 1):]
        after = os.fstat(stream.fileno())
    require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)
        == (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
        and total == proof['journal_bytes'] and digest.hexdigest() == proof['journal_sha256'],
        'Frozen full journal SHA and identity')
    require(tail.endswith(b'\n') and (b'\n' in tail[:-1] or total == len(tail)),
        'Complete bounded final journal line')
    last = tail[:-1].rsplit(b'\n',1)[-1]
    require(0 < len(last) <= model.MAX_SHUTDOWN_EVENT, 'Final event byte bound')
    event = json.loads(last, object_pairs_hook=safe.transport.unique_pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite event')))
    require(exact(event, proof['last_event']), 'Original final phase event differs')
    registry, registry_sha = safe.read_json(ROOT / model.SHUTDOWN_REGISTRY,
        safe.REGISTRY_MAX_BYTES, proof['registry_sha256'])
    registry = safe._validate_registry(registry)
    require(registry['epoch_state'] == 'ready'
        and exact(registry['epoch_high_water'], proof['registry_epoch']), 'Exact ready shutdown registry')
    return dict(epoch_high_water=registry['epoch_high_water'], epoch_state='ready', sha256=registry_sha,
        api_offline_epoch=proof['api_offline_epoch'], journal_sha256=proof['journal_sha256'],
        journal_bytes=total, last_event=event)


class ShutdownSafe:
    """Per-execution facade; never mutate shared safe or another driver's globals."""
    def __init__(self, wrapped, proof):
        self.wrapped, self.proof = wrapped, copy.deepcopy(proof)

    def __getattr__(self, name):
        return getattr(self.wrapped, name)

    def persistent_epoch(self, epoch):
        require(exact(epoch, self.proof['api_offline_epoch']), 'Unchanged original API epoch')
        return shutdown_registry(self.proof)


def inspect_save(result, args, sources, expected, checkpoint=lambda: None):
    """Keep the reviewed executor's completion sentinel private to its own copy.

    Its historic public_tasks_match=True tail gate means valid observations,
    not actual task compatibility. Every persisted/external view instead uses
    the truthful comparison and the explicitly named validity flag.
    """
    internal = copy.deepcopy(result)

    def publish():
        visible = copy.deepcopy(internal)
        comparison = visible.get('comparison')
        if comparison is not None:
            comparison['public_tasks_match'] = (
                comparison['database_after_matches_visible_result']
                if expected['mode'] == 'after' else None)
        result.clear()
        result.update(visible)

    def checkpoint_selected():
        publish()
        checkpoint()
        if 'comparison' in internal:
            internal['comparison']['public_tasks_match'] = (
                internal['comparison'].get('selected_observation_valid') is True)

    executor = _inspect_selected
    if 'gateway_shutdown' in expected:
        namespace = dict(globals(), safe=ShutdownSafe(safe, expected['gateway_shutdown']))
        executor = FunctionType(_inspect_selected.__code__, namespace,
            _inspect_selected.__name__, _inspect_selected.__defaults__)
    try:
        executor(internal, args, sources, expected, checkpoint_selected)
    finally:
        publish()

observation = model.observation


def argument_parser():
    parser = _bind(accepted_driver.argument_parser)()
    parser.add_argument('--mode', choices=('before', 'after'))
    parser.add_argument('--before-report', type=Path)
    parser.add_argument('--before-report-sha256')
    return parser


def read_inputs(args):
    report, _ = safe.read_json(args.live_report, 32*1024*1024, args.live_report_sha256)
    terminal, _ = safe.read_json(args.offline_state, 4*1024*1024, args.offline_state_sha256)
    safe.validate_offline(terminal, args.offline_epoch)
    require(exact(report['terminal_state'], terminal), 'Exact fresh terminal evidence')
    require(type(terminal.get('bridge_ms')) in (int, float)
        and 0 <= terminal['bridge_ms'] < float('inf'), 'Finite terminal observation time')
    require(report.get('tool') == 'T1061-root-input' and report.get('mode') == args.mode
        and report.get('actual_game_server') is True and report.get('synthetic_events') is False
        and exact(report.get('character'), model.CHARACTER)
        and type(args.live_source_commit) is str and re.fullmatch('[0-9a-f]{40}', args.live_source_commit)
        and report.get('source_commit') == args.live_source_commit, 'Actual root input identity/source/mode')
    proof, _ = safe.read_json(args.root_verification, 256*1024, args.root_verification_sha256)
    require(proof.get('report_sha256') == args.live_report_sha256
        and proof.get('terminal_sha256') == args.offline_state_sha256
        and proof.get('source_commit') == args.live_source_commit and proof.get('mode') == args.mode
        and all(proof.get(k) is True for k in model.PROOF_FLAGS), 'Root actual input proof')
    lease, _ = safe.read_json(args.root_lease, 65536, args.root_lease_sha256)
    wanted = dict(owner='root', status='active', character=model.NAME, slot=2, serial=model.SERIAL,
        source_commit=args.source_commit, live_source_commit=args.live_source_commit,
        offline_epoch=args.offline_epoch, offline_retry=terminal['retry'], mode=args.mode,
        offline_state_sha256=args.offline_state_sha256, live_report_sha256=args.live_report_sha256,
        root_verification_sha256=args.root_verification_sha256, gateway_stopped=True,
        account_ref='configured test account (not emitted)')
    require(all(exact(lease.get(k), v) for k, v in wanted.items())
        and type(lease.get('purpose')) is str and 'T1061' in lease['purpose']
        and type(lease.get('expected_end')) is str and bool(lease['expected_end']), 'Root stopped lease binding')
    issued, checked, expires = [model.utc(lease[k]) for k in ('issued_utc', 'offline_checked_utc', 'expires_utc')]
    now = datetime.now(timezone.utc)
    require(issued <= checked <= now < expires and (expires-issued).total_seconds() <= 900
        and proof.get('offline_checked_utc') == lease['offline_checked_utc'], 'Fresh bounded exclusive lease')
    expected = dict(mode=args.mode, character=model.CHARACTER, offline_epoch=args.offline_epoch)
    if 'gateway_shutdown' in proof:
        expected['gateway_shutdown'] = model.validate_shutdown(
            proof['gateway_shutdown'], terminal, args.offline_state_sha256)
    if args.mode == 'before':
        require(args.before_report is None and args.before_report_sha256 is None
            and report.get('guidance_actions') is None and report.get('before_report_sha256') is None
            and proof.get('guidance_not_yet_attempted') is True, 'Before observes only, no prior action')
    else:
        require(args.before_report is not None and model.digest(args.before_report_sha256), 'Actual before report required')
        before, _ = safe.read_json(args.before_report, 4*1024*1024, args.before_report_sha256)
        image = model.before_image(before)
        require(all(model.digest(report.get(k)) and proof.get(k) == report[k]
            for k in ('execution_report_sha256', 'time_source_sha256')), 'Original execution and clock evidence SHA binding')
        actions = model.guidance_results(report['guidance_actions'])
        require(report.get('before_report_sha256') == args.before_report_sha256
            and proof.get('before_report_sha256') == args.before_report_sha256
            and lease.get('before_report_sha256') == args.before_report_sha256
            and exact(proof.get('guidance_request_ids'), [a['request_id'] for a in actions])
            and all(proof.get(k) is True for k in ('before_report_actual_verified',
                'unique_guidance_actions_verified', 'original_result_verified', 'interval_exclusive_verified',
                'time_mapping_verified')), 'Root before/unique original action binding')
        require(type(before.get('offline_epoch')) is int and all(
            model.utc(before['observed_end_utc']) < model.utc(action['write_observed_utc'])
            <= model.utc(action['result_observed_utc']) <= checked
            and before['offline_epoch'] < action['epoch'] < args.offline_epoch for action in actions),
            'Before/action/after UTC and epoch ordering')
        expected.update(before_image=image, before_report_sha256=args.before_report_sha256,
                        guidance_results=actions, execution_report_sha256=report['execution_report_sha256'],
                        time_source_sha256=report['time_source_sha256'])
    return expected


def main(argv=None):
    try:
        argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
        require(len(flags)==len(set(flags)),'Duplicate options');args=argument_parser().parse_args(argv)
        if args.print_source_digest:
            require(not any(v for k,v in vars(args).items() if k!='print_source_digest'),'Mixed digest mode')
            print(prior.source_digest(source_fingerprints()));return 0
        require(args.preflight_only != args.execute_fixed_queries,'Choose preflight or execution')
        require(all(v for k,v in vars(args).items() if k not in ('print_source_digest','preflight_only','execute_fixed_queries','before_report','before_report_sha256')),
                'Explicit root inputs/attestations')
        require(all(re.fullmatch('[0-9a-f]{64}',getattr(args,k)) for k,v in vars(args).items() if v is not None and (k.endswith('sha256') or k=='source_digest')),
                'SHA format')
        output=prior.validate_output(args.output)
        require(output.is_relative_to((ROOT/'var/t1061').resolve()),'Fresh var/t1061 report')
        prior.no_symlink(args.setup_doc)  # Path only, never contents during preflight.
        sources=source_fingerprints();require(prior.source_digest(sources)==args.source_digest,'Source digest differs')
        verify_source_commit(args.source_commit,sources);expected=read_inputs(args)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed',network_access=False,credentials_loaded=False,
                registry_access=False,output_created=False)));return 0
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')));return 1
    result=dict(tool='T1061',mode=args.mode,status='running',read_only=True,source_commit=args.source_commit,source_digest=args.source_digest,
        source_sha256_start=sources,live_report_sha256=args.live_report_sha256,offline_file_sha256=args.offline_state_sha256,
        root_verification_sha256=args.root_verification_sha256,root_lease_sha256=args.root_lease_sha256,
        offline_epoch=args.offline_epoch,expected=expected,maximum_queries=len(QUERY_PLAN),maximum_console_sessions=1,
        retries=0,queries_dispatched=0,queries=[q for _,q in QUERY_PLAN],query_sha256=[sha(q.encode()) for _,q in QUERY_PLAN],
        dispatch_may_have_executed=False,console_sessions_started=0,console_completed_steps=0,console_logged_out=True,
        inspection_complete=False,observation_provisional=True,source_hashes_stable=False,root_action_required=False,
        limits=LIMITS,observed_start_utc=datetime.now(timezone.utc).isoformat())
    writer=shared.ReportWriter(output)
    try:
        writer.write(result)
        with prior.total_deadline():inspect_save(result,args,sources,expected,lambda:writer.write(result))
        result['source_sha256_end']=sources
    except Exception:
        result.update(status='failed',error='inspection_failed',inspection_complete=False,observation_provisional=True,source_hashes_stable=False)
    result['root_action_required']=result['status']=='failed' or result['console_logged_out'] is not True
    result['observed_end_utc']=datetime.now(timezone.utc).isoformat()
    try:writer.write(result)
    except Exception:
        print(json.dumps(dict(status='failed',error='output_failed',root_action_required=True)));return 1
    print(json.dumps({k:result[k] for k in ('status','queries_dispatched','console_logged_out','root_action_required')}))
    return 0 if result['inspection_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
