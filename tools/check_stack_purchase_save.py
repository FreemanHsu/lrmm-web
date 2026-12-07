"""T554 root-only selected save observation; offline help/digest/preflight.
One fresh console, fixed SELECT whitelist, no retries or SQL writes.
"""
from datetime import datetime, timezone
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import check_ordinary_purchase_configuration as safe
import storage_pet_save_model as pets
import storage_stack_save_model as items

ROOT=Path(__file__).resolve().parents[1]
shared,prior,transport=safe.shared,safe.prior,safe.transport
require,sha=safe.require,safe.sha
model=items.prior
NAME,SLOT,SERIAL='1707120702',2,'7716523971272904706'
T552='docs/evidence/t552-ordinary-purchase-live-02/report.json'
T541='docs/evidence/t541-pet-withdraw-save-01.json'
PINS={T552:'832260de7c4239badd00117562d613f2bb8e81cffdf9b85242dffe3d2d7b3092',
      T541:'34c70a22dbcbc20c4d53da560207a78c13d87e6367e9d180509e42dd40f05e58'}
SOURCE_NAMES=tuple(sorted(set(p for p in safe.SOURCE_NAMES if p.endswith('.py'))|{
    'tools/check_stack_purchase_save.py','tools/storage_pet_save_model.py','tools/storage_stack_save_model.py',
    'tests/unit/test_stack_purchase_save_driver.py','docs/tasks/T554-stack-purchase-save.md',*PINS,
    'docs/evidence/t541-root-verification.json','docs/evidence/t552-root-verification-02.json'}))
COLUMNS={'u_hero':model.ROLE_COLUMNS,'u_item':model.BAG_COLUMNS,
    'u_store':('id_idx','store_gold','store_state'),'u_store_item':('id_idx',),
    'u_store_hench_1':('id_idx',),'u_hench_1':pets.COLUMNS['u_hench_1']}
TAGS={t:i for i,t in enumerate(COLUMNS,1)}
SCHEMA_GROUPS={'role_schema':('u_hero','u_item'),
    'store_schema':('u_store','u_store_item','u_store_hench_1'),'pet_schema':('u_hench_1',)}


def schema_query(tables):
    choices=["WHEN BINARY TABLE_NAME='"+t+"' AND BINARY COLUMN_NAME='"+c+"' THEN "+str(TAGS[t]*100+i)
             for t in tables for i,c in enumerate(COLUMNS[t],1)]
    return ('SELECT CASE '+' '.join(choices)+' END,ORDINAL_POSITION,CASE DATA_TYPE '
        +' '.join("WHEN '"+t+"' THEN "+str(i) for i,t in enumerate(model.TYPES,1))
        +" ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') FROM information_schema.COLUMNS WHERE "
        +' OR '.join("(BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='"+t
          +"' AND BINARY COLUMN_NAME IN ("+','.join("'"+c+"'" for c in COLUMNS[t])+'))' for t in tables)
        +' LIMIT '+str(sum(len(COLUMNS[t]) for t in tables)+1)+';')


TABLE_QUERY=('SELECT CASE BINARY TABLE_NAME '+' '.join("WHEN '"+t+"' THEN "+str(i) for t,i in TAGS.items())
    +" END,BINARY TABLE_TYPE='BASE TABLE' FROM information_schema.TABLES WHERE BINARY TABLE_SCHEMA='gamedata' "
    +"AND BINARY TABLE_NAME IN ("+','.join("'"+t+"'" for t in COLUMNS)+') LIMIT 7;')
BAG_QUERY=('SELECT serial,item_idx,socket_type,socket_num,count,opt,opt_level,duration,synergy,synergy_level '
    'FROM gamedata.u_item WHERE '+model.OWNER+' AND hero_order=2 ORDER BY socket_type,socket_num,serial LIMIT 14;')
STORE_QUERY='SELECT store_gold,store_state FROM gamedata.u_store WHERE '+model.OWNER+' LIMIT 2;'
EMPTY_QUERY=('SELECT 1,COUNT(*) FROM gamedata.u_store_item WHERE '+model.OWNER
    +' UNION ALL SELECT 2,COUNT(*) FROM gamedata.u_store_hench_1 WHERE '+model.OWNER+' LIMIT 2;')
QUERY_PLAN=(('tables',TABLE_QUERY),*((k,schema_query(v)) for k,v in SCHEMA_GROUPS.items()),
    ('identity_before',pets.IDENTITY_QUERY),('hero',model.HERO_QUERY),('store',STORE_QUERY),
    ('bag',BAG_QUERY),('pets',pets.POCKET_QUERY.replace('LIMIT 24','LIMIT 7')),
    ('empty_stores',EMPTY_QUERY),('identity_after',pets.IDENTITY_QUERY))
REMOTE=shared.REMOTE_PREFIX+shared.REMOTE_RUNNER.replace('FIXED_PLAN',repr(QUERY_PLAN),1).replace(
    'FRAME_BODY',safe.configuration.NEW_ROWS,1)
ITEM_FIELDS=('slot','item','count','option','option_level','duration','synergy','synergy_level')
LIMITS=[
    'Selected fields only; no full growth/raw pet records, atomic snapshot, save barrier or crash durability.',
    'Fixed name/slot/type resolves account internally; unique character serial and owner shard gate asset reads.',
    'Thirteen pocket gameplay fields, empty equipment, wallet, shared-account GP/capacity and empty stores.',
    'Six pet locations/resources/permanent serials compared with actual T541; no wire serial binding.',
    'Item serials are observations, including zero/repeats; no permanent item-serial continuity claim.',
    'Warehouse expectation is T552 actual F8, not a new directory observation by the later purchase.',
    'Root lease/stopped gateway are attestations, not locks/process checks; root checks ports/processes.',
    'One console/fixed SELECTs/zero retries; no mutation, game, HTTP or process discovery.',
    'Incomplete results/unknown logout remain provisional and require root action; never resend SQL.']


def exact(a,b):
    return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def source_fingerprints():
    result={p:sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}
    require(all(result[p]==v for p,v in PINS.items()),'Recent evidence bytes differ')
    return result


def verify_source_commit(commit,sources):
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}',commit),'Full source commit')
    def git(*args):
        p=subprocess.run(['git','-C',str(ROOT),*args],capture_output=True,timeout=10)
        require(p.returncode==0,'Source Git check');return p.stdout
    require(git('rev-parse','HEAD').decode().strip()==commit,'Source HEAD differs')
    require(set(sources)==set(SOURCE_NAMES),'Source inventory differs')
    for name,digest in sources.items():
        require(sha(git('show',commit+':'+name))==digest,'Committed source bytes differ')


def snapshot(report,expected_count,offline_epoch):
    require(type(expected_count) is int and expected_count in (2,3),'Explicit count 2 or 3')
    require(report.get('tool') in ('T552','T553') and report.get('status')=='passed'
        and report.get('actual_game_server') is True and report.get('synthetic_events') is False
        and all(report.get(k) is True for k in ('ended_offline','normal_close_verified','source_hashes_stable'))
        and report.get('root_action_required') is False,'Completed actual report required')
    require(re.fullmatch('[0-9a-f]{40}',report.get('source_commit','')) is not None,'Actual source commit')
    safe.validate_offline(report['terminal_state'],offline_epoch)
    selected=[s for s in report['steps'] if s.get('step')=='before_normal_close']
    require(len(selected)==1,'Unique before_normal_close snapshot')
    state=selected[0]['state'];world=state['world'];player=world['player']
    require(state['mode']=='standalone' and state['phase']=='online' and state['connected'] is True
        and state['ready'] is True and exact(state['epoch'],offline_epoch-1)
        and state['pending'] is None and state['character_selection'] is None
        and exact(state['transport']['zone_connections'],1),'Owned final online snapshot')
    chosen=[c for c in state['characters'] if exact(c.get('slot'),SLOT)]
    require(len(chosen)==1 and chosen[0]['name']==NAME and exact(chosen[0]['type'],0)
        and player['name']==NAME and exact(player['type'],0),'Selected slot2 identity')
    require(model.uint(player['gold']) and player['gold']==(9100 if expected_count==2 else 4100),'Final wallet')
    inventory=world['inventory'];pocket=inventory['pocket']
    require(exact(inventory['equipment'],{}) and set(pocket)=={str(i) for i in range(13)},'Thirteen pocket/no equipment')
    projected=[]
    for i in range(13):
        r=pocket[str(i)]
        require(set(r)==set(ITEM_FIELDS) and all(type(v) is int for v in r.values()) and r['slot']==i,'Item fields/address')
        items.item(0,r['item'],r['slot'],r['count'],r['option'],r['option_level'],r['duration'],r['synergy'],r['synergy_level'],maximum_slot=80)
        projected.append(copy.deepcopy(r))
    require(exact(projected[12],dict(slot=12,item=3704,count=expected_count,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)),'Ordinary3704 stack')
    require(world['pets_snapshot_complete'] is True and set(world['pets'])=={'1:'+str(i) for i in range(6)},'Complete six pets')
    pet_rows=[]
    for key,p in world['pets'].items():
        require(all(type(p[k]) is int for k in ('storage','slot','resource')) and key==str(p['storage'])+':'+str(p['slot']),'Pet address types')
        pet_rows.append({k:p[k] for k in ('storage','slot','resource')})
    return dict(gold=player['gold'],inventory=projected,pets=sorted(pet_rows,key=lambda p:p['slot']),
        snapshot_epoch=state['epoch'],report_source_commit=report['source_commit'])


def read_baseline():
    report,_=safe.read_json(ROOT/T552,4*1024*1024,PINS[T552]);base=snapshot(report,2,153)
    proof,_=safe.read_json(ROOT/'docs/evidence/t552-root-verification-02.json',65536)
    require(proof['report_sha256']==PINS[T552] and proof['status']=='verified_actual_quantity2_purchase_and_budget_withdrawal','T552 root acceptance')
    state=next(s['state'] for s in report['steps'] if s['step']=='before_normal_close')
    require(exact(state['storage_session']['state']['catalog'],dict(unowned=0,pet_capacity=60,pets={},item_capacity=60,items={},stored_gold=4199989900)),'T552 warehouse catalog')
    old,_=safe.read_json(ROOT/T541,4*1024*1024,PINS[T541])
    proof,_=safe.read_json(ROOT/'docs/evidence/t541-root-verification.json',65536)
    require(proof['report_sha256']==PINS[T541] and proof['status']=='verified_pet_withdraw_save_serial_continuity'
        and proof['normal_console_logout_verified'] is True and old['inspection_complete'] is True
        and old['console_logged_out'] is True and old['selected_fields_match'] is True
        and old['console_completed_steps']==9 and old['root_action_required'] is False,'T541 SQL acceptance')
    observed=old['step_observations']['pocket']
    require(observed['result_frame']=='complete' and observed['row_count']==6,'T541 actual six rows')
    actual=[]
    for serial,storage,slot,resource in observed['rows']:
        require(type(serial) is str and re.fullmatch('[1-9][0-9]{0,19}',serial) and int(serial)<2**64,'T541 decimal serial')
        actual.append(dict(serial=serial,storage=storage,slot=slot,resource=resource))
    require(exact(actual,proof['pocket']) and proof['stored']==[] and len({p['serial'] for p in actual})==6
        and exact([{k:p[k] for k in ('storage','slot','resource')} for p in actual],base['pets']),'Accepted pets')
    require(old['comparison']['character']['serial']==SERIAL,'T541 character serial')
    return base,actual


def read_inputs(args):
    report,_=safe.read_json(args.live_report,4*1024*1024,args.live_report_sha256)
    expected=snapshot(report,args.expected_count,args.offline_epoch);baseline,historical=read_baseline()
    require(exact(expected['inventory'][:12],baseline['inventory'][:12])
        and exact(expected['pets'],baseline['pets']),'Original twelve items/six pets preserved')
    terminal,_=safe.read_json(args.offline_state,4*1024*1024,args.offline_state_sha256)
    safe.validate_offline(terminal,args.offline_epoch)
    # A post-close root GET changes only the bridge monotonic observation time.
    # Retain both whole-file SHAs; all economic, identity and transport fields stay exact.
    for state in (terminal,report['terminal_state']):
        require(type(state.get('bridge_ms')) in (int,float) and 0<=state['bridge_ms']<float('inf'),
                'Finite bridge observation time')
    require(exact({k:v for k,v in terminal.items() if k!='bridge_ms'},
                  {k:v for k,v in report['terminal_state'].items() if k!='bridge_ms'}),
            'Stable actual report terminal differs')
    lease,_=safe.read_json(args.root_lease,65536,args.root_lease_sha256)
    wanted=dict(owner='root',status='active',character=NAME,slot=2,source_commit=args.source_commit,
        offline_epoch=args.offline_epoch,offline_state_sha256=args.offline_state_sha256,
        live_report_sha256=args.live_report_sha256,expected_count=args.expected_count,
        account_ref='configured test account (not emitted)')
    require(all(exact(lease.get(k),v) for k,v in wanted.items()) and type(lease.get('purpose')) is str
        and 'T554' in lease['purpose'] and type(lease.get('expected_end')) is str and bool(lease['expected_end']),'Root lease binding')
    expected.update(stored_gold=4199989900,store_state=5,historical_pets=historical)
    return expected


def validate_schema(value,tables):
    expected={TAGS[t]*100+i:(t,c) for t in tables for i,c in enumerate(COLUMNS[t],1)}
    model.rows(value,5,len(expected));require(len(value)==len(expected),'Complete selected metadata')
    result={};positions=set()
    for tag,ordinal,kind,unsigned,nullable in value:
        require(tag in expected and tag not in result and 1<=ordinal<=1024
            and 1<=kind<=len(model.TYPES) and unsigned in (0,1) and nullable in (0,1),'Metadata shape')
        t,c=expected[tag];dtype=model.TYPES[kind-1]
        require((t,ordinal) not in positions,'Duplicate schema ordinal');positions.add((t,ordinal))
        require((dtype in ('char','varchar') and unsigned==0) if c=='name' else dtype in model.TYPES[:5],'Column type')
        if c=='serial':require(dtype=='bigint' and unsigned==1,'Unsigned u64 serial')
        result[tag]=(t,c,dtype,unsigned)
    return result


def identity(value):
    require(pets.identity(value)==SERIAL,'Fixed character serial')


def compare(data,expected):
    require(set(data)=={n for n,_ in QUERY_PLAN},'Complete fixed results')
    model.rows(data['tables'],2,6)
    require(len(data['tables'])==6 and {tuple(r) for r in data['tables']}=={(i,1) for i in TAGS.values()},'Six base tables')
    schema={}
    for name,tables in SCHEMA_GROUPS.items():
        for t,c,dtype,unsigned in validate_schema(data[name],tables).values():schema[t,c]=(dtype,unsigned)
    identity(data['identity_before']);identity(data['identity_after'])
    def values(name,width,count,table,columns):
        rows=model.rows(data[name],width,count);require(len(rows)==count,'Selected row count')
        for r in rows:
            for c,v in zip(columns,r):
                dtype,unsigned=schema[table,c];bits=(8,16,24,32,64)[model.TYPES.index(dtype)]
                require(model.uint(v,bits-(not unsigned)),'Value exceeds selected schema')
        return rows
    role=values('hero',4,1,'u_hero',('serial','hero_order','hero_type','gold'))[0]
    require(exact(role[:3],[int(SERIAL),SLOT,0]) and role[3]==expected['gold'],'Saved role/wallet differs')
    store=values('store',2,1,'u_store',('store_gold','store_state'))[0]
    require(exact(store,[expected['stored_gold'],expected['store_state']]),'Shared-account GP/capacity')
    bag=[]
    for r in values('bag',10,13,'u_item',('serial','item_idx','socket_type','socket_num','count','opt','opt_level','duration','synergy','synergy_level')):
        require(r[2]==0,'Equipment must be empty');bag.append(items.item(r[0],r[1],r[3],*r[4:],maximum_slot=80))
    bag.sort(key=lambda r:r['slot'])
    require(exact([{k:r[k] for k in ITEM_FIELDS} for r in bag],expected['inventory']),'All thirteen saved item fields')
    selected=[]
    for serial,storage,slot,resource in values('pets',4,6,'u_hench_1',('serial','position','hench_order','monster_type')):
        selected.append(dict(serial=str(serial),storage=storage,slot=slot,resource=resource))
    selected.sort(key=lambda r:r['slot']);require(exact(selected,expected['historical_pets']),'Six pet identities/layout/resources')
    model.rows(data['empty_stores'],2,2)
    require(len(data['empty_stores'])==2 and {tuple(r) for r in data['empty_stores']}=={(1,0),(2,0)},'Empty account warehouses')
    return dict(selected_fields_match=True,character=dict(name=NAME,slot=SLOT,type=0,serial=SERIAL,gold=role[3]),
        stored_gold=store[0],store_state=store[1],inventory=bag,pets=selected,warehouse_items_empty=True,
        warehouse_pets_empty=True,warehouse_expectation_source=T552,item_serials_observed_not_pinned=True)


WIDTHS=dict(tables=(2,7),role_schema=(5,19),store_schema=(5,6),pet_schema=(5,7),
    identity_before=(9,1),identity_after=(9,1),hero=(4,2),store=(2,2),bag=(10,14),pets=(4,7),empty_stores=(2,2))


def observation(step,frame,rows):
    width,maximum=WIDTHS[step]
    bounded=type(rows) is list and len(rows)<=maximum and all(type(r) is list and len(r)==width
        and all(v is None or type(v) is int and -2**63<=v<2**64 for v in r) for r in rows)
    serial_index=5 if step.startswith('identity_') else 0 if step in ('hero','bag','pets') else None
    return dict(result_frame=frame,row_count=len(rows) if type(rows) is list else None,
        rows=[[str(v) if i==serial_index and type(v) is int else v for i,v in enumerate(r)] for r in rows] if bounded else None)


def validate_asset_step(step,rows,expected):
    """Reject a malformed/mismatching selected result before permitting the next SQL."""
    if step=='hero':
        require(exact(rows,[[int(SERIAL),SLOT,0,expected['gold']]]),'Saved identity/wallet')
    elif step=='store':
        require(exact(rows,[[expected['stored_gold'],expected['store_state']]]),'Saved shared store')
    elif step=='bag':
        parsed=[]
        for r in rows:
            require(r[2]==0,'No equipment')
            p=items.item(r[0],r[1],r[3],*r[4:],maximum_slot=80)
            parsed.append({k:p[k] for k in ITEM_FIELDS})
        require(exact(sorted(parsed,key=lambda p:p['slot']),expected['inventory']),'Saved pocket fields')
    elif step=='pets':
        parsed=[dict(serial=str(r[0]),storage=r[1],slot=r[2],resource=r[3]) for r in rows]
        require(exact(sorted(parsed,key=lambda p:p['slot']),expected['historical_pets']),'Saved pet identities')
    elif step=='empty_stores':
        require(len(rows)==2 and {tuple(r) for r in rows}=={(1,0),(2,0)},'Empty warehouses')


def finalize(result):
    require(result.get('console_logged_out') is True and result.get('console_completed_steps')==len(QUERY_PLAN)
        and result.get('queries_dispatched')==len(QUERY_PLAN) and result.get('comparison',{}).get('selected_fields_match') is True,
        'Complete matching results and normal logout required')
    result.update(status='selected_fields_observed',inspection_complete=True,observation_provisional=False,
        source_hashes_stable=True,root_action_required=False)


def inspect_save(result,args,sources,expected,checkpoint=lambda:None):
    data={};credentials={}
    def sample():
        require(source_fingerprints()==sources,'Source drift');verify_source_commit(args.source_commit,sources)
        require(exact(read_inputs(args),expected),'Actual inputs drift')
        registry=safe.persistent_epoch(args.offline_epoch)
        require(exact(registry,result.setdefault('registry_before',registry)),'Registry byte drift')
        result.setdefault('local_guard_samples',[]).append(dict(registry=registry,offline_sha256=args.offline_state_sha256,
            lease_sha256=args.root_lease_sha256,checked_utc=datetime.now(timezone.utc).isoformat()))
    def before_query(index,step):
        sample();result.update(queries_dispatched=index+1,dispatch_may_have_executed=True);checkpoint()
    def observe(index,step,frame,rows):
        result.setdefault('step_observations',{})[step]=observation(step,frame,rows);checkpoint()
        require(frame=='complete' and result['step_observations'][step]['rows'] is not None,'Complete numeric frame')
        model.rows(rows,*WIDTHS[step])  # NULL/bool/float stops before any further SELECT.
        validate_asset_step(step,rows,expected)
        if step=='tables':
            model.rows(rows,2,6);require(len(rows)==6 and {tuple(r) for r in rows}=={(i,1) for i in TAGS.values()},'Six base tables')
        elif step in SCHEMA_GROUPS:validate_schema(rows,SCHEMA_GROUPS[step])
        elif step.startswith('identity_'):identity(rows)
        data[step]=rows
        if step=='identity_after':result['comparison']=compare(data,expected)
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
    for n in ('print-source-digest','preflight-only','execute-fixed-queries','read-only','exclusive-root-lease','gateway-stopped'):p.add_argument('--'+n,action='store_true')
    for n in ('source-commit','source-digest','offline-state-sha256','live-report-sha256','root-lease-sha256'):p.add_argument('--'+n)
    for n in ('offline-state','live-report','root-lease','setup-doc','output'):p.add_argument('--'+n,type=Path)
    p.add_argument('--offline-epoch',type=int);p.add_argument('--expected-count',type=int,choices=(2,3));return p


def main(argv=None):
    try:
        argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
        require(len(flags)==len(set(flags)),'Duplicate options');args=argument_parser().parse_args(argv)
        if args.print_source_digest:
            require(not any(v for k,v in vars(args).items() if k!='print_source_digest'),'Mixed digest mode')
            print(prior.source_digest(source_fingerprints()));return 0
        require(args.preflight_only != args.execute_fixed_queries,'Choose preflight or execution')
        require(all(v for k,v in vars(args).items() if k not in ('print_source_digest','preflight_only','execute_fixed_queries')),'Explicit root inputs/attestations')
        require(all(re.fullmatch('[0-9a-f]{64}',getattr(args,k)) for k in
            ('source_digest','offline_state_sha256','live_report_sha256','root_lease_sha256')),'SHA format')
        output=prior.validate_output(args.output)
        require(output.relative_to((ROOT/'var').resolve()).parts[0].startswith('t554-'),'Fresh var/t554-* output')
        prior.no_symlink(args.setup_doc)  # Path only, no credential contents.
        sources=source_fingerprints();require(prior.source_digest(sources)==args.source_digest,'Source digest differs')
        verify_source_commit(args.source_commit,sources);expected=read_inputs(args)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed',network_access=False,credentials_loaded=False,registry_access=False,output_created=False)));return 0
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')));return 1
    result=dict(tool='T554',status='running',read_only=True,source_commit=args.source_commit,source_digest=args.source_digest,
        source_sha256_start=sources,live_report_sha256=args.live_report_sha256,offline_file_sha256=args.offline_state_sha256,
        root_lease_sha256=args.root_lease_sha256,offline_epoch=args.offline_epoch,expected_count=args.expected_count,
        maximum_queries=len(QUERY_PLAN),maximum_console_sessions=1,retries=0,queries_dispatched=0,
        queries=[q for _,q in QUERY_PLAN],query_sha256=[sha(q.encode()) for _,q in QUERY_PLAN],
        dispatch_may_have_executed=False,console_sessions_started=0,console_completed_steps=0,console_logged_out=True,
        inspection_complete=False,observation_provisional=True,source_hashes_stable=False,root_action_required=False,
        limits=LIMITS,expected=expected,observed_start_utc=datetime.now(timezone.utc).isoformat())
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
