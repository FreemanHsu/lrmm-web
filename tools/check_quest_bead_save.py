"""T590 root-only fixed selected save observation; offline help/digest/preflight.
One fresh console; five fixed SELECTs; no retry, writes or arbitrary account/SQL.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import quest_bead_save_model as model

safe=model.saved.safe
shared,prior=safe.shared,safe.prior
require,sha,exact=model.require,safe.sha,model.exact
ROOT=Path(__file__).resolve().parents[1]
QUERY_PLAN=model.QUERY_PLAN
SOURCE_NAMES=tuple(sorted({p for p in safe.SOURCE_NAMES if p.endswith('.py')} | {
    'tools/check_stack_purchase_save.py','tools/storage_pet_save_model.py','tools/storage_stack_save_model.py',
    'tools/check_quest_bead_save.py','tools/quest_bead_save_model.py',
    'tests/unit/test_quest_bead_save.py','docs/tasks/T590-quest-bead-save.md'}))
OLD_CELL="int(v) if re.fullmatch(r'-?[0-9]{1,20}',v) else None"
require(safe.configuration.NEW_ROWS.count(OLD_CELL)==1,'Reviewed frame changed')
FRAME_BODY=("    def cell(v):\n"
    "        if v=='NULL':return None\n"
    "        if re.fullmatch(r'-?[0-9]{1,20}',v):return int(v)\n"
    "        raise ControlledFailure('internal')\n"
    +safe.configuration.NEW_ROWS.replace(OLD_CELL,'cell(v)',1))
REMOTE=shared.REMOTE_PREFIX+shared.REMOTE_RUNNER.replace('FIXED_PLAN',repr(QUERY_PLAN),1).replace('FRAME_BODY',FRAME_BODY,1)
LIMITS=[
    'Fixed owner1/slot2/type0/name1707120702/serial7716523971272904706; identity before and after.',
    'All current pocket slots/counts/additional fields and empty equipment; gold only from u_hero.',
    'Public level/free points/stats/quests are input context, NOT SQL-verified; no XP or hidden quest claims.',
    'No warehouse/pet SQL, no permanent item serial identity inference; zero/repeated item serial allowed.',
    'Root proof binds actual final public evidence; partial does not become a passed gameplay report.',
    'Separate SELECTs; no transaction snapshot, save queue barrier, crash durability or full-save claim.',
    'Lease/stopped gateway are root attestations, not a process lock; root verifies exclusivity separately.',
    'One fresh console/zero retries; unknown exit/results remain provisional; no automatic redispatch.']


def source_fingerprints():
    return {p:sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}


def verify_source_commit(commit,sources):
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}',commit),'Full source commit')
    def git(*args):
        p=subprocess.run(['git','-C',str(ROOT),*args],capture_output=True,timeout=10)
        require(p.returncode==0,'Source Git check');return p.stdout
    require(git('rev-parse','HEAD').decode().strip()==commit and set(sources)==set(SOURCE_NAMES),'Source HEAD/inventory')
    for name,digest in sources.items():require(sha(git('show',commit+':'+name))==digest,'Committed source differs')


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
        and all(proof.get(k) is True for k in ('save_inspection_authorized',
          'complete_final_public_snapshot_verified','no_unresolved_economic_result')),'Root actual proof binding')
    lease,_=safe.read_json(args.root_lease,65536,args.root_lease_sha256)
    wanted=dict(owner='root',status='active',character=model.NAME,slot=2,serial=model.SERIAL,
        source_commit=args.source_commit,live_source_commit=args.live_source_commit,
        offline_epoch=args.offline_epoch,offline_retry=terminal['retry'],
        offline_state_sha256=args.offline_state_sha256,live_report_sha256=args.live_report_sha256,
        root_verification_sha256=args.root_verification_sha256,gateway_stopped=True,
        account_ref='configured test account (not emitted)')
    require(all(exact(lease.get(k),v) for k,v in wanted.items()) and type(lease.get('purpose')) is str
        and 'T590' in lease['purpose'] and type(lease.get('expected_end')) is str and bool(lease['expected_end']), 'Root lease binding')
    expected['input_report_status']=report['status']
    return expected


def observation(step,frame,rows):
    width,maximum=model.WIDTHS[step]
    valid=frame=='complete' and type(rows) is list and len(rows)<=maximum and all(type(r) is list
        and len(r)==width and all(v is None or type(v) is int and -2**63<=v<2**64 for v in r) for r in rows)
    return dict(result_frame=frame,row_count=len(rows) if type(rows) is list else None,
        rows=[[str(v) if step!='schema' and i==2 and type(v) is int else v for i,v in enumerate(r)]
              for r in rows] if valid else None)


def inspect_save(result,args,sources,expected,checkpoint=lambda:None):
    metadata={};bag=[];credentials={}
    def sample():
        require(source_fingerprints()==sources,'Source drift');verify_source_commit(args.source_commit,sources)
        require(exact(read_inputs(args),expected),'Input drift')
        registry=safe.persistent_epoch(args.offline_epoch)
        require(exact(registry,result.setdefault('registry_before',registry)),'Registry bytes drift')
        result.setdefault('local_guard_samples',[]).append(dict(registry=registry,
            offline_sha256=args.offline_state_sha256,lease_sha256=args.root_lease_sha256,
            checked_utc=datetime.now(timezone.utc).isoformat()))
    def before_query(index,step):
        sample();result.update(queries_dispatched=index+1,dispatch_may_have_executed=True);checkpoint()
    def observe(index,step,frame,rows):
        result.setdefault('step_observations',{})[step]=observation(step,frame,rows);checkpoint()
        require(frame=='complete' and result['step_observations'][step]['rows'] is not None,'Complete numeric frame')
        parsed=model.validate_step(step,rows,metadata,expected)
        if step=='bag':bag.extend(parsed)
        if step=='identity_after':
            result['comparison']=dict(selected_fields_match=True,character=expected['character'],
                gold=expected['public_player']['gold'],inventory=bag,item_serials_observed_not_pinned=True,
                level_free_points_sql_verified=False,quest_sql_verified=False,pets_sql_verified=False,
                metadata=[dict(table=t,column=c,type=dtype,unsigned=bool(unsigned))
                          for (t,c),(dtype,unsigned) in sorted(metadata.items())])
        checkpoint()
    try:
        sample();checkpoint();credentials=prior.load_credentials(args.setup_doc)
        shared.run_console(credentials,before_query,observe,result,checkpoint,query_plan=QUERY_PLAN,
            stream_factory=lambda c:shared.ConsoleStream(c,remote=REMOTE))
    finally:
        credentials.clear();sample()
    require(result.get('console_logged_out') is True and result.get('console_completed_steps')==len(QUERY_PLAN)
        and result.get('queries_dispatched')==len(QUERY_PLAN)
        and result.get('comparison',{}).get('selected_fields_match') is True,'Complete observations and normal logout')
    result.update(status='selected_fields_observed',inspection_complete=True,observation_provisional=False,
                  source_hashes_stable=True,root_action_required=False)


def argument_parser():
    p=prior.SafeParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-fixed-queries','read-only','exclusive-root-lease','gateway-stopped'):
        p.add_argument('--'+n,action='store_true')
    for n in ('source-commit','source-digest','live-source-commit','offline-state-sha256','live-report-sha256',
              'root-lease-sha256','root-verification-sha256'):p.add_argument('--'+n)
    for n in ('offline-state','live-report','root-lease','root-verification','setup-doc','output'):p.add_argument('--'+n,type=Path)
    p.add_argument('--offline-epoch',type=int);return p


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
        require(output.relative_to((ROOT/'var').resolve()).parts[0].startswith('t590-'),'Fresh var/t590-* report')
        prior.no_symlink(args.setup_doc)  # Path only, never contents during preflight.
        sources=source_fingerprints();require(prior.source_digest(sources)==args.source_digest,'Source digest differs')
        verify_source_commit(args.source_commit,sources);expected=read_inputs(args)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed',network_access=False,credentials_loaded=False,
                registry_access=False,output_created=False)));return 0
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')));return 1
    result=dict(tool='T590',status='running',read_only=True,source_commit=args.source_commit,source_digest=args.source_digest,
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
