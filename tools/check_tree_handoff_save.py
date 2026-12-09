"""T1046 root-only before/after selected observation. Offline help/digest/preflight.
One unchanged controlled console, five fixed SELECTs, zero retries.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from types import FunctionType
import check_quest2_acceptance_save as accepted_driver
import tree_handoff_save_model as model

safe = model.safe
shared, prior = safe.shared, safe.prior
require, sha, exact = model.require, safe.sha, model.exact
ROOT = Path(__file__).resolve().parents[1]
QUERY_PLAN = model.QUERY_PLAN
FRAME_BODY = accepted_driver.FRAME_BODY
REMOTE = shared.REMOTE_PREFIX + shared.REMOTE_RUNNER.replace('FIXED_PLAN', repr(QUERY_PLAN), 1).replace('FRAME_BODY', FRAME_BODY, 1)
SOURCE_NAMES = tuple(sorted(set(accepted_driver.SOURCE_NAMES) | {
    'tools/check_tree_handoff_save.py', 'tools/tree_handoff_save_model.py',
    'tests/unit/test_tree_handoff_save.py', 'gateway/quest_handoff.py',
    'docs/tasks/T1046-tree-handoff-selected-save.md', 'docs/tasks/T1035-tree-handoff-contract.md',
    'docs/tasks/T1041-tree-handoff-integration-contract.md'}))
LIMITS = [
    'Fixed owner1/slot2/type0/name1707120702/serial7716523971272904706, fresh identity before and after.',
    'Only task1/2 logs and hidden9/10/61/1001; no bag/pets/warehouse/experience or write SQL.',
    'Before observes any valid hidden10 value or absence; absent, zero and SQL NULL remain distinct.',
    'Static61<1/1001>=1/9>=1 and public2state2 do not prove current Lua VM preconditions.',
    'After binds original before report and unique action; root proves origin/exclusivity/time mapping.',
    'A7 does not return AddSwitchCount bool; repeated requests may add1 modulo65536.',
    'Single-addw compatibility is not action attribution, memory-state equality or write success.',
    'Selected independent SELECTs are not atomic, a save barrier or crash durability proof.',
    'UI hidden_count/null, hidden_write_verified/false and persistence_verified/false remain unchanged.',
    'Gateway stopped/exclusive lease are root attestations, not a process lock.',
    'One fresh console, five SELECTs, zero retries; unknown exit remains provisional.']


def source_fingerprints():
    return {p: sha(prior.no_symlink(ROOT / p).read_bytes()) for p in SOURCE_NAMES}


def _bind(function):
    require(function.__closure__ is None, 'Reviewed executor gained a closure')
    return FunctionType(function.__code__, globals(), function.__name__, function.__defaults__)


verify_source_commit = _bind(accepted_driver.verify_source_commit)
inspect_save = _bind(accepted_driver.inspect_save)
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
    require(report.get('tool') == 'T1046-root-input' and report.get('mode') == args.mode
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
        and type(lease.get('purpose')) is str and 'T1046' in lease['purpose']
        and type(lease.get('expected_end')) is str and bool(lease['expected_end']), 'Root stopped lease binding')
    issued, checked, expires = [model.utc(lease[k]) for k in ('issued_utc', 'offline_checked_utc', 'expires_utc')]
    now = datetime.now(timezone.utc)
    require(issued <= checked <= now < expires and (expires-issued).total_seconds() <= 900
        and proof.get('offline_checked_utc') == lease['offline_checked_utc'], 'Fresh bounded exclusive lease')
    expected = dict(mode=args.mode, character=model.CHARACTER, offline_epoch=args.offline_epoch)
    if args.mode == 'before':
        require(args.before_report is None and args.before_report_sha256 is None
            and report.get('handoff') is None and report.get('before_report_sha256') is None
            and proof.get('handoff_not_yet_attempted') is True, 'Before observes only, no prior action')
    else:
        require(args.before_report is not None and model.digest(args.before_report_sha256), 'Actual before report required')
        before, _ = safe.read_json(args.before_report, 4*1024*1024, args.before_report_sha256)
        image = model.before_image(before)
        require(all(model.digest(report.get(k)) and proof.get(k) == report[k]
            for k in ('execution_report_sha256', 'time_source_sha256')), 'Original execution and clock evidence SHA binding')
        action = model.handoff_result(report['handoff'])
        require(report.get('before_report_sha256') == args.before_report_sha256
            and proof.get('before_report_sha256') == args.before_report_sha256
            and lease.get('before_report_sha256') == args.before_report_sha256
            and proof.get('handoff_request_id') == action['request_id']
            and all(proof.get(k) is True for k in ('before_report_actual_verified',
                'unique_handoff_verified', 'original_result_verified', 'interval_exclusive_verified',
                'time_mapping_verified')), 'Root before/unique original action binding')
        require(model.utc(before['observed_end_utc']) < model.utc(action['write_observed_utc'])
            <= model.utc(action['result_observed_utc']) <= checked
            and type(before.get('offline_epoch')) is int
            and before['offline_epoch'] < action['epoch'] < args.offline_epoch,
            'Before/action/after UTC and epoch ordering')
        expected.update(before_image=image, before_report_sha256=args.before_report_sha256,
                        handoff_result=action, execution_report_sha256=report['execution_report_sha256'],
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
        require(output.is_relative_to((ROOT/'var/t1046').resolve()),'Fresh var/t1046 report')
        prior.no_symlink(args.setup_doc)  # Path only, never contents during preflight.
        sources=source_fingerprints();require(prior.source_digest(sources)==args.source_digest,'Source digest differs')
        verify_source_commit(args.source_commit,sources);expected=read_inputs(args)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed',network_access=False,credentials_loaded=False,
                registry_access=False,output_created=False)));return 0
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')));return 1
    result=dict(tool='T1046',mode=args.mode,status='running',read_only=True,source_commit=args.source_commit,source_digest=args.source_digest,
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
