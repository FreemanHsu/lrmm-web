"""T671 root-only fixed selected SQL adapter; does not start a browser.
Offline import/help/digest/preflight. Reuses T643's single-console executor.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from types import FunctionType
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway'),str(ROOT/'tests/browser')]
import check_pet_revive_payment_save as driver
import synthesis_result_save_model as model
import test_pet_synthesis_execute_live as live
safe,shared,prior=driver.safe,driver.shared,driver.prior
require,sha,exact=model.require,safe.sha,model.exact
QUERY_PLAN=model.QUERY_PLAN
REMOTE=shared.REMOTE_PREFIX+shared.REMOTE_RUNNER.replace('FIXED_PLAN',repr(QUERY_PLAN),1).replace('FRAME_BODY',driver.FRAME_BODY,1)
REPORT='docs/evidence/t668-synthesis-actual01/report.json'
RAW='docs/evidence/t668-synthesis-actual01/transition-packets.ndjson'
PROOF='docs/evidence/t668-root-verification-01.json'
RECOVERED='docs/evidence/t668-root-recovered-state-01.json'
CLOSE='docs/evidence/t668-root-close-01.json'
PINS={REPORT:'4e53894fa0461ad66f1c0766c96ec0627cfb23778c902d8196566c57ed501196',
      RAW:'de92c800bbf73e1edaa783fc10832f71b73a7a8ca87e9e6e839fc1917d51a84a',
      PROOF:'f0b1dfdbbca5b1c85f9787f3a2c317171eb32acdc9ab7a689bd4378f172814e6',
      RECOVERED:'f1cf2d0b1d3854db59b9d9fc0526eb80fb68bbe3895eb2f92ffb6d66536e64f1',
      CLOSE:'74a6515653cb3c72a56cf970b52ae2daf2351757a8dacfb5088dac2a6421ee67'}
# Freeze the imported local Python closure; no configuration/cache/asset scan.
IMPORTED=tuple(sorted({str(Path(m.__file__).resolve().relative_to(ROOT)) for m in tuple(sys.modules.values())
    if getattr(m,'__file__',None) and Path(m.__file__).suffix=='.py'
    and any(Path(m.__file__).resolve().is_relative_to(ROOT/p) for p in ('tools','gateway','tests/browser'))}))
SOURCE_NAMES=tuple(sorted(set(driver.SOURCE_NAMES)|set(IMPORTED)|set(PINS)|{
    'tests/browser/test_synthesis_result_save.py','tools/synthesis_result_save_model.py',
    'tests/unit/test_synthesis_result_save_driver.py','docs/tasks/T671-synthesis-result-save.md'}))
LIMITS=[
    'Dedicated owner1/slot2/type0/1707120702/serial7716523971272904706 only; identity before/after.',
    'Six fixed SELECTs; hero gold, all12 item slots and six pets0/2/3/4/5/6; overflow rows cause refusal.',
    'Uses established T643/T247 mappings including mixnum, empty open capacity and three equipment durations.',
    'Techniques verified by actual44 reentry only; SQL technique mapping unavailable and not guessed.',
    'Original T668 failed/conflict stays historical; this is neither a new A0 nor a repaired confirmation.',
    'Owner cumulative XP, unmapped base/derived pet stats, pet timer units and unselected save fields not compared.',
    'No prior SQL image, serial continuity, permanent wire identity, atomic snapshot, full save or crash durability claim.',
    'One fresh console/zero retries; incomplete frame/unknown logout/source drift stays provisional.',
    'Stopped gateway/lease are root attestations; root verifies exclusivity. No game/API/browser action.']


def _bind(fn):
    require(fn.__closure__ is None,'Reviewed executor closure changed')
    return FunctionType(fn.__code__,globals(),fn.__name__,fn.__defaults__)


verify_source_commit=_bind(driver.verify_source_commit)
inspect_save=_bind(driver.inspect_save)
argument_parser=_bind(driver.argument_parser)
observation=model.observation


def source_fingerprints():
    sources={p:sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}
    require(all(sources[p]==v for p,v in PINS.items()),'Immutable T668 history changed')
    return sources


def baseline():
    r,p,s,c=(safe.read_json(ROOT/x,32*1024*1024,PINS[x])[0] for x in (REPORT,PROOF,RECOVERED,CLOSE))
    data=prior.no_symlink(ROOT/RAW).read_bytes();require(sha(data)==PINS[RAW],'Historical raw binding')
    raw=live.raw_rows(data)
    require(r['tool']=='T668' and r['status']=='failed' and r['actual_game_server'] is True
        and r['synthetic_events'] is False and p['status']=='verified_actual_synthesis_success_after_conflict_recovery'
        and p['report_sha256']==PINS[REPORT] and p['raw_sha256']==PINS[RAW]
        and p['actual_A0_count']==1 and p['actual_success'] is True and p['full_assets_recovered'] is True,
        'Already root-verified result; original failure remains untouched')
    rr=[x for x in raw if x['epoch']==307];cuts=[i for i,x in enumerate(rr) if x['data'].startswith('c2')]
    require(len(cuts)==1,'Unique historical query');result=rr[cuts[0]+1:]
    require([x['data'][:2] for x in result]==['91','91','67','be','a3']
        and result[0]['data']=='9100' and result[1]['data']=='9101'
        and result[2]['data'].startswith('6701000d01') and result[3]['data']=='befc1b2b00'
        and result[4]['data']==p['actual_A3']=='a30d0100020200', 'Pinned actual success packet sequence')
    model.assets(s);live.entry_raw(s,raw)
    op=s['pet_synthesis_operation']
    require(s['epoch']==308 and op['status']=='conflict' and op['prior_session'] is True
        and c['final_state']['pet_synthesis_operation']==op and c['prior_epoch']==308, 'Preserved old conflict')
    live.offline(c['final_state'],309,attempt=308,zones=1,retry=1)
    return s


def read_inputs(args):
    report,_=safe.read_json(args.live_report,32*1024*1024,args.live_report_sha256)
    terminal,_=safe.read_json(args.offline_state,4*1024*1024,args.offline_state_sha256)
    for state in (terminal,report['terminal_state']):
        safe.validate_offline(state,args.offline_epoch)
        require(type(state.get('bridge_ms')) in (int,float) and 0<=state['bridge_ms']<float('inf'),'Finite observation time')
    require(exact({k:v for k,v in terminal.items() if k!='bridge_ms'},
        {k:v for k,v in report['terminal_state'].items() if k!='bridge_ms'}),'Exact actual terminal')
    base=baseline();expected=model.snapshot(report,args.offline_epoch,args.live_source_commit,base)
    proof,_=safe.read_json(args.root_verification,256*1024,args.root_verification_sha256)
    require(proof.get('status')=='verified_synthesis_result_display_and_recovery'
        and proof.get('report_sha256')==args.live_report_sha256 and proof.get('source_commit')==args.live_source_commit
        and proof.get('raw_sha256')==report.get('raw_sha256')
        and all(proof.get(k) is True for k in model.PROOF_FLAGS), 'Root T670 proof and save authorization')
    raw_path=prior.no_symlink(args.live_report.with_name('transition-packets.ndjson'))
    require(raw_path.stat().st_size<=32*1024*1024,'Bounded T670 raw');data=raw_path.read_bytes()
    require(sha(data)==proof['raw_sha256'],'Actual T670 raw binding');raw=live.raw_rows(data)
    entries=[x['state'] for x in report['steps'] if x.get('step','').startswith('entry_')]
    require(len(entries)==2 and base['epoch']<entries[0]['epoch']<entries[1]['epoch']==expected['snapshot_epoch']
        and set(r['epoch'] for r in raw)=={s['epoch'] for s in entries}, 'Exactly initial and resync raw entries')
    require(exact(report['requests'][2]['body'],{'epoch':entries[0]['epoch']}),'Resync owns first entry')
    for state,record in zip(entries,report['entries']):
        require(exact(model.assets(state),model.assets(base)) and state['pet_synthesis_operation'] is None,
            'Full assets and absent new receipt at both entries')
        require(exact(live.entry_raw(state,raw),record['raw']),'Actual complete new66/six67/68/44')
    require(len(report['entries'])==2 and not any(r['data'][:2] in ('91','be','a3','9c','c2','75') for r in raw),
        'No movement or economic raw replay in read-only recovery')
    final=next(x['state'] for x in report['steps'] if x.get('step')=='before_normal_close')
    live.entry_raw(final,raw)
    live.offline(terminal,args.offline_epoch,attempt=final['epoch'],zones=1,retry=final['retry'])
    lease,_=safe.read_json(args.root_lease,65536,args.root_lease_sha256)
    wanted=dict(owner='root',status='active',character=model.NAME,slot=2,serial=model.SERIAL,
        source_commit=args.source_commit,live_source_commit=args.live_source_commit,
        offline_epoch=args.offline_epoch,offline_retry=terminal['retry'],offline_state_sha256=args.offline_state_sha256,
        live_report_sha256=args.live_report_sha256,root_verification_sha256=args.root_verification_sha256,
        gateway_stopped=True,account_ref='configured test account (not emitted)')
    require(all(exact(lease.get(k),v) for k,v in wanted.items()) and type(lease.get('purpose')) is str
        and 'T671' in lease['purpose'] and type(lease.get('expected_end')) is str and bool(lease['expected_end']), 'Root exclusive lease binding')
    expected['input_report_status']=report['status'];expected['raw_sha256']=proof['raw_sha256']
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
        require(all(re.fullmatch('[0-9a-f]{64}',getattr(args,k)) for k in vars(args) if k.endswith('sha256') or k=='source_digest'),'SHA format')
        output=prior.validate_output(args.output)
        require(output.relative_to((ROOT/'var').resolve()).parts[0].startswith('t671-'),'Fresh var/t671-* report')
        prior.no_symlink(args.setup_doc)  # Path only; no contents in preflight.
        sources=source_fingerprints();require(prior.source_digest(sources)==args.source_digest,'Source digest differs')
        verify_source_commit(args.source_commit,sources);expected=read_inputs(args)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed',network_access=False,credentials_loaded=False,
                registry_access=False,output_created=False)));return 0
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')));return 1
    result=dict(tool='T671',status='running',read_only=True,source_commit=args.source_commit,source_digest=args.source_digest,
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
