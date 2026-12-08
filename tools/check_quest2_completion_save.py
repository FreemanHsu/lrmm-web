"""T626 root-only task2 completion save observation; offline help/digest/preflight.
Uses the unchanged T610 eight-SELECT console executor, once, without retries.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from types import FunctionType
import check_quest2_acceptance_save as accepted_driver
import quest2_completion_save_model as model

safe = model.safe
shared, prior = safe.shared, safe.prior
require, sha, exact = model.require, safe.sha, model.exact
ROOT = Path(__file__).resolve().parents[1]
QUERY_PLAN = model.QUERY_PLAN
FRAME_BODY, REMOTE = accepted_driver.FRAME_BODY, accepted_driver.REMOTE
SOURCE_NAMES = tuple(sorted(set(accepted_driver.SOURCE_NAMES) | {
    'tools/check_quest2_completion_save.py', 'tools/quest2_completion_save_model.py',
    'tests/unit/test_quest2_completion_save.py', 'docs/tasks/T626-quest2-completion-save.md',
    model.HISTORICAL_REPORT}))
LIMITS = [
    'Fixed owner1/slot2/type0/name1707120702/serial7716523971272904706; identity before and after.',
    'Task1/2 logs; switches8/9/10/1001; complete final public bag, empty equipment and actual gold.',
    'T610 historical baseline is not immediate SQL before-state; switch10 is observation only.',
    'No reopen251/gameplay; T615 current receipt or T630 explicitly historical actual02 proof binds consumption.',
    'Actual timestamps retained; literal NULL is not zero; unknown schema/values fail closed.',
    'No pet/warehouse/experience SQL; no permanent item identity or full-save claim.',
    'Separate SELECTs do not prove atomic snapshot, save barrier or crash durability.',
    'New43 is current state, never an old action ACK; final assets come from actual restored snapshot.',
    'Lease/stopped gateway are root attestations, not a process lock; root verifies exclusivity.',
    'One fresh console/zero retries; unknown exit/results remain provisional; no automatic redispatch.']


def source_fingerprints():
    sources = {p: sha(prior.no_symlink(ROOT / p).read_bytes()) for p in SOURCE_NAMES}
    require(sources[model.HISTORICAL_REPORT] == model.HISTORICAL_SHA, 'Historical T610 evidence differs')
    return sources


# Bind reviewed function code to our namespace without changing old module globals.
# This shares exactly the T610 dispatch, frame, finally and unknown-exit logic.
# No eval/source rewrite, global monkeypatch or duplicate console implementation.
def _bind(function):
    require(function.__closure__ is None, 'Reviewed executor gained a closure')
    return FunctionType(function.__code__, globals(), function.__name__, function.__defaults__)


verify_source_commit = _bind(accepted_driver.verify_source_commit)
inspect_save = _bind(accepted_driver.inspect_save)
argument_parser = _bind(accepted_driver.argument_parser)
observation = model.observation


def read_inputs(args):
    report,_=safe.read_json(args.live_report,32*1024*1024,args.live_report_sha256)
    terminal,_=safe.read_json(args.offline_state,4*1024*1024,args.offline_state_sha256)
    for state in (terminal,report['terminal_state']):
        safe.validate_offline(state,args.offline_epoch)
        require(type(state.get('bridge_ms')) in (int,float) and 0<=state['bridge_ms']<float('inf'),'Finite observation time')
    require(exact({k:v for k,v in terminal.items() if k!='bridge_ms'},
                  {k:v for k,v in report['terminal_state'].items() if k!='bridge_ms'}),'Exact actual terminal')
    expected=model.snapshot(report,args.offline_epoch,args.live_source_commit)
    proof,_=safe.read_json(args.root_verification,256*1024,args.root_verification_sha256)
    require(proof.get('report_sha256')==args.live_report_sha256
        and proof.get('terminal_sha256')==args.offline_state_sha256
        and proof.get('source_commit')==args.live_source_commit
        and all(proof.get(k) is True for k in model.PROOF_FLAGS),'Root actual proof binding')
    if report.get('tool') == 'T630':
        historical = expected['historical_submission']
        require(proof.get('submission_report_sha256') == historical['report_sha256']
            and proof.get('submission_source_commit') == historical['source_commit'],
            'Root proof must bind original submission separately from current recovery')
    lease,_=safe.read_json(args.root_lease,65536,args.root_lease_sha256)
    wanted=dict(owner='root',status='active',character=model.NAME,slot=2,serial=model.SERIAL,
        source_commit=args.source_commit,live_source_commit=args.live_source_commit,
        offline_epoch=args.offline_epoch,offline_retry=terminal['retry'],
        offline_state_sha256=args.offline_state_sha256,live_report_sha256=args.live_report_sha256,
        root_verification_sha256=args.root_verification_sha256,gateway_stopped=True,
        account_ref='configured test account (not emitted)')
    require(all(exact(lease.get(k),v) for k,v in wanted.items()) and type(lease.get('purpose')) is str
        and 'T626' in lease['purpose'] and type(lease.get('expected_end')) is str and bool(lease['expected_end']), 'Root lease binding')
    expected['input_report_status']=report['status']
    return expected



def main(argv=None):
    try:
        argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
        require(len(flags)==len(set(flags)),'Duplicate options');args=argument_parser().parse_args(argv)
        if args.print_source_digest:
            require(not any(v for k,v in vars(args).items() if k!='print_source_digest'),'Mixed digest mode')
            print(prior.source_digest(source_fingerprints()));return 0
        require(args.preflight_only != args.execute_fixed_queries,'Choose preflight or execution')
        require(all(v for k,v in vars(args).items() if k not in ('print_source_digest','preflight_only','execute_fixed_queries')),
                'Explicit root inputs/attestations')
        require(all(re.fullmatch('[0-9a-f]{64}',getattr(args,k)) for k in vars(args) if k.endswith('sha256') or k=='source_digest'),
                'SHA format')
        output=prior.validate_output(args.output)
        require(output.relative_to((ROOT/'var').resolve()).parts[0].startswith('t626-'),'Fresh var/t626-* report')
        prior.no_symlink(args.setup_doc)  # Path only, never contents during preflight.
        sources=source_fingerprints();require(prior.source_digest(sources)==args.source_digest,'Source digest differs')
        verify_source_commit(args.source_commit,sources);expected=read_inputs(args)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed',network_access=False,credentials_loaded=False,
                registry_access=False,output_created=False)));return 0
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')));return 1
    result=dict(tool='T626',status='running',read_only=True,source_commit=args.source_commit,source_digest=args.source_digest,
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
