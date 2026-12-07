"""T572 root-only task1 log/switches7,8,1000 save observation.
Help, digest and preflight are offline. One fresh console, fixed SELECTs only.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import check_ordinary_purchase_configuration as safe

ROOT=Path(__file__).resolve().parents[1]
shared,prior,transport=safe.shared,safe.prior,safe.transport
require,sha=safe.require,safe.sha
NAME,SLOT,SERIAL,EPOCH='1707120702',2,'7716523971272904706',168
REPORT='docs/evidence/t569-quest-live-01/report.json'
PROOF='docs/evidence/t569-root-verification.json'
OFFLINE='docs/evidence/t569-offline-final-state.json'
PINS={REPORT:'ae39298cbd79be71d5f21d7e06d6c67de997233dce12b4bd116250214ee55d53',
      PROOF:'558ad11347dfb7e925c009be3bd42aa335c21325fef72ac0ad2a7c0b30eafd73',
      OFFLINE:'01c354aa7660e527a455be12a0b43ecc114192ba9639d73be0db72d3620c213a'}
# Reviewed console import closure, not historical driver/report inventories.
SOURCE_NAMES=tuple(sorted({p for p in safe.SOURCE_NAMES if p.endswith('.py')} | {
    'tools/check_quest_acceptance_save.py','tests/unit/test_quest_acceptance_save_driver.py',
    'docs/tasks/T572-quest-acceptance-save.md','docs/tasks/T570-quest-save-scope.md',*PINS}))
COLUMNS={'u_QuestLog':('id_idx','hero_order','quest_index','quest_state','start_time','end_time','end_count'),
         'u_hero_quest':('id_idx','hero_order','switch_number','success_count','success_time')}
TYPES=('tinyint','smallint','mediumint','int','bigint','datetime','timestamp')
TAGS={t:i for i,t in enumerate(COLUMNS,1)}
TARGET="serial="+SERIAL+" AND BINARY name=BINARY '"+NAME+"'"
IDENTITY_QUERY=('SELECT id_idx,hero_order,CAST(serial AS CHAR),'
    "COALESCE(BINARY name=BINARY '"+NAME+"',0) FROM gamedata.u_hero WHERE "+TARGET+' LIMIT 2;')
# Scalar LIMIT2 refuses duplicate identity instead of silently choosing an owner.
OWNER='id_idx=(SELECT id_idx FROM gamedata.u_hero WHERE '+TARGET+' AND hero_order=2 LIMIT 2) AND hero_order=2'


def schema_query():
    choices=["WHEN BINARY TABLE_NAME='"+t+"' AND BINARY COLUMN_NAME='"+c+"' THEN "+str(TAGS[t]*100+i)
             for t in COLUMNS for i,c in enumerate(COLUMNS[t],1)]
    return ('SELECT CASE '+' '.join(choices)+' END,ORDINAL_POSITION,CASE DATA_TYPE '
        +' '.join("WHEN '"+t+"' THEN "+str(i) for i,t in enumerate(TYPES,1))
        +" ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') FROM information_schema.COLUMNS WHERE "
        +' OR '.join("(BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='"+t
          +"' AND BINARY COLUMN_NAME IN ("+','.join("'"+c+"'" for c in COLUMNS[t])+'))' for t in COLUMNS)+' LIMIT 13;')


QUERY_PLAN=(('identity_before',IDENTITY_QUERY),('quest_schema',schema_query()),
    ('quest_log','SELECT quest_index,quest_state,UNIX_TIMESTAMP(start_time),UNIX_TIMESTAMP(end_time),end_count '
     'FROM gamedata.u_QuestLog WHERE '+OWNER+' AND quest_index=1 LIMIT 2;'),
    ('hidden_switches','SELECT switch_number,success_count,UNIX_TIMESTAMP(success_time) '
     'FROM gamedata.u_hero_quest WHERE '+OWNER+' AND switch_number IN (7,8,1000) ORDER BY switch_number LIMIT 4;'),
    ('identity_after',IDENTITY_QUERY))
# Old parser maps all unknown text to None. Only literal mysql NULL is NULL here.
OLD_CELL="int(v) if re.fullmatch(r'-?[0-9]{1,20}',v) else None"
require(safe.configuration.NEW_ROWS.count(OLD_CELL)==1,'Reviewed frame changed')
FRAME_BODY=("    def cell(v):\n"
            "        if v=='NULL':return None\n"
            "        if re.fullmatch(r'-?[0-9]{1,20}',v):return int(v)\n"
            "        raise ControlledFailure('internal')\n"
            +safe.configuration.NEW_ROWS.replace(OLD_CELL,'cell(v)',1))
REMOTE=shared.REMOTE_PREFIX+shared.REMOTE_RUNNER.replace('FIXED_PLAN',repr(QUERY_PLAN),1).replace('FRAME_BODY',FRAME_BODY,1)
WIDTHS=dict(identity_before=(4,2),quest_schema=(5,13),quest_log=(5,2),hidden_switches=(3,4),identity_after=(4,2))
LIMITS=[
    'Selected task1 public log and hidden switches7/8/1000 only; no other assets or account-table reads.',
    'No SQL before-state: hidden values are observations, never switch1000 increment or refusal-delta proof.',
    'New43 verifies current public log only; never an old action ACK or hidden-switch proof.',
    'NULL and absent hidden rows stay distinct; UNIX_TIMESTAMP uses current DB time semantics.',
    'Separate SELECTs, no atomic snapshot, save barrier, crash durability or full quest-loop claim.',
    'Root lease/stopped gateway are attestations; root checks exclusive ownership/processes separately.',
    'One fresh console, zero retries; ambiguous exit remains provisional and requires root resolution.']


def exact(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def uint(value,bits=32):
    return type(value) is int and 0<=value<2**bits


def bounded(rows,width,maximum):
    return type(rows) is list and len(rows)<=maximum and all(type(row) is list and len(row)==width
        and all(v is None or type(v) is int and -2**63<=v<2**64 for v in row) for row in rows)


def identity(rows):
    require(bounded(rows,4,1) and len(rows)==1,'Unique selected identity')
    owner,slot,serial,name_matches=rows[0]
    require(uint(owner) and owner>0 and exact([slot,serial,name_matches],[SLOT,int(SERIAL),1]),'Fixed identity/slot')
    return owner


def validate_schema(rows):
    expected={TAGS[t]*100+i:(t,c) for t in COLUMNS for i,c in enumerate(COLUMNS[t],1)}
    require(bounded(rows,5,12) and len(rows)==12,'Exact selected metadata')
    result,ordinals={},set()
    for tag,ordinal,kind,unsigned,nullable in rows:
        require(all(type(v) is int for v in (tag,ordinal,kind,unsigned,nullable)) and tag in expected
            and tag not in result and 1<=ordinal<=1024 and 1<=kind<=len(TYPES)
            and unsigned in (0,1) and nullable in (0,1),'Typed metadata')
        table,column=expected[tag]
        require((table,ordinal) not in ordinals,'Duplicate ordinal');ordinals.add((table,ordinal))
        dtype=TYPES[kind-1]
        if column.endswith('_time'):
            require(dtype in ('datetime','timestamp') and unsigned==0,'Time schema')
        else:
            require(dtype in TYPES[:5],'Integer schema')
            if column in ('id_idx','hero_order','quest_index','quest_state','switch_number'):
                require(nullable==0,'Nonnullable key/state')
        result[tag]=dict(table=table,column=column,ordinal=ordinal,type=dtype,unsigned=bool(unsigned),nullable=bool(nullable))
    return {(v['table'],v['column']):v for v in result.values()}


def validate_values(rows,schema,table,columns,maximum):
    require(bounded(rows,len(columns),maximum),'Bounded numeric rows')
    for row in rows:
        for column,value in zip(columns,row):
            meta=schema[table,column]
            # UNIX_TIMESTAMP can yield NULL even for NOT NULL zero/invalid dates.
            if column.endswith('_time'):require(value is None or uint(value),'Timestamp observation bound')
            elif value is None:require(meta['nullable'],'Unexpected NULL')
            else:
                bits={'tinyint':8,'smallint':16,'mediumint':24,'int':32,'bigint':64}[meta['type']]
                wire_bits=8 if column=='quest_state' else 16
                require(uint(value,min(wire_bits,bits-(not meta['unsigned']))),'Schema/wire value bound')


def validate_log(rows,schema):
    validate_values(rows,schema,'u_QuestLog',COLUMNS['u_QuestLog'][2:],1)
    require(len(rows)==1 and rows[0][0]==1 and rows[0][1]==1 and exact(rows[0][4],0),'Accepted task1 state/count')
    return dict(zip(COLUMNS['u_QuestLog'][2:],rows[0]))


def validate_switches(rows,schema):
    validate_values(rows,schema,'u_hero_quest',COLUMNS['u_hero_quest'][2:],3)
    keys=[r[0] for r in rows]
    require(keys==sorted(set(keys)) and set(keys)<={7,8,1000},'Unique selected switches')
    found={r[0]:r for r in rows}
    return {str(k):dict(present=k in found,success_count=found[k][1] if k in found else None,
        success_time=found[k][2] if k in found else None) for k in (7,8,1000)}


def observation(step,frame,rows):
    valid=frame=='complete' and bounded(rows,*WIDTHS[step])
    return dict(result_frame=frame,row_count=len(rows) if type(rows) is list else None,
        rows=[[str(v) if step.startswith('identity_') and i==2 and type(v) is int else v
               for i,v in enumerate(row)] for row in rows] if valid else None)


def source_fingerprints():
    sources={p:sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}
    require(all(sources[p]==v for p,v in PINS.items()),'Pinned actual evidence differs');return sources


def verify_source_commit(commit,sources):
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}',commit),'Full source commit')
    def git(*args):
        reply=subprocess.run(['git','-C',str(ROOT),*args],capture_output=True,timeout=10)
        require(reply.returncode==0,'Source Git check');return reply.stdout
    require(git('rev-parse','HEAD').decode().strip()==commit and set(sources)==set(SOURCE_NAMES),'Source HEAD/inventory')
    for name,digest in sources.items():require(sha(git('show',commit+':'+name))==digest,'Committed source differs')


def read_inputs(args):
    report,_=safe.read_json(ROOT/REPORT,8*1024*1024,PINS[REPORT])
    proof,_=safe.read_json(ROOT/PROOF,65536,PINS[PROOF])
    offline,_=safe.read_json(ROOT/OFFLINE,4*1024*1024,PINS[OFFLINE])
    require(proof['status']=='verified_actual_task1_accept_refusal_and_recovery'
        and proof['report_sha256']==PINS[REPORT] and proof['terminal_sha256']==PINS[OFFLINE]
        and proof['source_commit']==report['source_commit'] and proof['offline_epoch']==EPOCH
        and proof['retry']==1 and proof['ports_released'] is True,'Root actual verification')
    require(report['tool']=='T569' and report['status']=='passed' and report['actual_game_server'] is True
        and report['synthetic_events'] is False and report['root_action_required'] is False
        and all(report[k] is True for k in ('ended_offline','normal_close_verified','source_hashes_stable','quest1_in_progress')),
        'Actual completed report')
    for terminal in (offline,report['terminal_state']):
        safe.validate_offline(terminal,EPOCH);require(exact(terminal['retry'],1),'Offline168 retry1')
    require(exact({k:v for k,v in offline.items() if k!='bridge_ms'},
                  {k:v for k,v in report['terminal_state'].items() if k!='bridge_ms'}),'Pinned offline terminal')
    states=[s['state'] for s in report['steps'] if s['step']=='before_normal_close']
    require(len(states)==1,'Unique final online snapshot');state=states[0];world=state['world']
    require(state['phase']=='online' and state['mode']=='standalone' and state['ready'] is True
        and state['connected'] is True and exact(state['epoch'],167) and exact(state['retry'],1)
        and state['pending'] is None and state['character_selection'] is None
        and exact(state['transport']['zone_connections'],1),'Final owned online epoch')
    chosen=[c for c in state['characters'] if exact(c['slot'],SLOT)]
    require(len(chosen)==1 and chosen[0]['name']==NAME and exact(chosen[0]['type'],0)
        and world['player']['name']==NAME and exact(world['player']['type'],0)
        and world['quests_snapshot_complete'] is True and exact(world['quests'],{'1':1}),'Final task1 public snapshot')
    lease,_=safe.read_json(args.root_lease,65536,args.root_lease_sha256)
    wanted=dict(owner='root',status='active',character=NAME,slot=SLOT,serial=SERIAL,
        source_commit=args.source_commit,offline_epoch=EPOCH,offline_retry=1,
        offline_state_sha256=PINS[OFFLINE],live_report_sha256=PINS[REPORT],root_verification_sha256=PINS[PROOF],
        gateway_stopped=True,account_ref='configured test account (not emitted)')
    require(all(exact(lease.get(k),v) for k,v in wanted.items()) and type(lease.get('purpose')) is str
        and 'T572' in lease['purpose'] and type(lease.get('expected_end')) is str and bool(lease['expected_end']),'Root lease binding')
    return dict(character=dict(name=NAME,slot=SLOT,serial=SERIAL),public_quest={'1':1},
        snapshot_epoch=167,offline_epoch=EPOCH,report_source_commit=report['source_commit'])


def finalize(result):
    require(result.get('console_logged_out') is True and result.get('console_completed_steps')==len(QUERY_PLAN)
        and result.get('queries_dispatched')==len(QUERY_PLAN) and result.get('comparison',{}).get('public_task1_matches') is True,
        'Matching observations and normal logout required')
    result.update(status='selected_fields_observed',inspection_complete=True,observation_provisional=False,
        source_hashes_stable=True,root_action_required=False)


def inspect_save(result,args,sources,expected,checkpoint=lambda:None):
    data={};schema={};credentials={}
    def sample():
        require(source_fingerprints()==sources,'Source drift');verify_source_commit(args.source_commit,sources)
        require(exact(read_inputs(args),expected),'Input drift')
        registry=safe.persistent_epoch(EPOCH)
        require(exact(registry,result.setdefault('registry_before',registry)),'Registry bytes drift')
        result.setdefault('local_guard_samples',[]).append(dict(registry=registry,offline_sha256=PINS[OFFLINE],
            lease_sha256=args.root_lease_sha256,checked_utc=datetime.now(timezone.utc).isoformat()))
    def before_query(index,step):
        sample();result.update(queries_dispatched=index+1,dispatch_may_have_executed=True)
        checkpoint()  # Reserve before CONTINUE; failure never erases dispatch.
    def observe(index,step,frame,rows):
        result.setdefault('step_observations',{})[step]=observation(step,frame,rows);checkpoint()
        require(frame=='complete' and result['step_observations'][step]['rows'] is not None,'Complete numeric frame')
        if step.startswith('identity_'):
            owner=identity(rows)
            if step=='identity_after':require(owner==identity(data['identity_before']),'Owner changed')
        elif step=='quest_schema':schema.update(validate_schema(rows))
        elif step=='quest_log':validate_log(rows,schema)
        elif step=='hidden_switches':validate_switches(rows,schema)
        data[step]=rows
        if step=='identity_after':
            result['comparison']=dict(character=expected['character'],public_task1_matches=True,
                public_log=validate_log(data['quest_log'],schema),hidden_switches=validate_switches(data['hidden_switches'],schema),
                metadata=list(schema.values()),hidden_delta_verified=False,old_action_ack_inferred=False)
        checkpoint()
    try:
        sample();checkpoint();credentials=prior.load_credentials(args.setup_doc)
        shared.run_console(credentials,before_query,observe,result,checkpoint,query_plan=QUERY_PLAN,
            stream_factory=lambda c:shared.ConsoleStream(c,remote=REMOTE))
    finally:
        credentials.clear();sample()
    finalize(result)


def argument_parser():
    p=prior.SafeParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-fixed-queries','read-only','exclusive-root-lease','gateway-stopped'):
        p.add_argument('--'+n,action='store_true')
    for n in ('source-commit','source-digest','root-lease-sha256'):p.add_argument('--'+n)
    for n in ('root-lease','setup-doc','output'):p.add_argument('--'+n,type=Path)
    return p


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
        require(all(re.fullmatch('[0-9a-f]{64}',getattr(args,k)) for k in ('source_digest','root_lease_sha256')),'SHA format')
        output=prior.validate_output(args.output)
        require(output.relative_to((ROOT/'var').resolve()).parts[0].startswith('t572-'),'Fresh var/t572-* report')
        prior.no_symlink(args.setup_doc)  # Path only, never credential contents.
        sources=source_fingerprints();require(prior.source_digest(sources)==args.source_digest,'Source digest differs')
        verify_source_commit(args.source_commit,sources);expected=read_inputs(args)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed',network_access=False,credentials_loaded=False,
                registry_access=False,output_created=False)));return 0
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')));return 1
    result=dict(tool='T572',status='running',read_only=True,source_commit=args.source_commit,source_digest=args.source_digest,
        source_sha256_start=sources,pinned_evidence=PINS,root_lease_sha256=args.root_lease_sha256,offline_epoch=EPOCH,
        expected=expected,maximum_queries=len(QUERY_PLAN),maximum_console_sessions=1,retries=0,queries_dispatched=0,
        queries=[q for _,q in QUERY_PLAN],query_sha256=[sha(q.encode()) for _,q in QUERY_PLAN],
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
