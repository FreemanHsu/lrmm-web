"""T394 root-only fixed SELECT observation after pinned T392 9004 restoration.

Import/help/digest are offline. No arbitrary SQL, game action, retry, or
full-record/crash durability claim. Credentials use the reviewed stdin transport.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import urllib.request
import check_starter_reward_save as transport
import check_equipment_live as live

ROOT = Path(__file__).resolve().parents[1]
prior = transport.prior
require, sha = prior.require, prior.sha
load_credentials = transport.load_credentials
strict_offline, expected_offline = transport.strict_offline, transport.expected_offline
REPORT = 'docs/evidence/t392-equipment-live-02/report.json'
REPORT_SHA = 'e5e8f86bbc5d828943c07af0f406092aa4ef4771478da6db069cc4e8238fc14c'
LOADED = '2f19f8560649cf1941a542b849235f69803d6bbc'
OWN = ('tools/check_equipment_save.py', 'tests/unit/test_equipment_save_driver.py',
       'docs/tasks/T394-equipment-save.md')
TABLES = ('u_hero', 'u_item')
# Existing save/load SQL archive names hp/mp; maxHP is derived and is NOT selected.
COLUMNS = {'u_hero': transport.model.HERO_COLUMNS + ('baselevel', 'hp', 'mp'),
           'u_item': transport.model.ITEM_COLUMNS}
MARKERS = {'u_hero': 3942, 'u_item': 3943}
IDENTITY_QUERY = ("SELECT 3940,COUNT(*),COALESCE(MIN(id_idx),0),COALESCE(MIN(hero_order),0),"
    "COALESCE(MIN(serial),0),COALESCE(MIN(hero_type),0),COALESCE(MIN(baselevel),0) "
    "FROM (SELECT id_idx,hero_order,serial,hero_type,baselevel FROM gamedata.u_hero "
    "WHERE BINARY name=BINARY 'arlen1707' LIMIT 2) fixed_identity;")
TABLE_QUERY = ("SELECT BINARY TABLE_TYPE='BASE TABLE',CONCAT('NPC_COL_',TABLE_NAME) "
    "FROM information_schema.TABLES WHERE BINARY TABLE_SCHEMA='gamedata' "
    "AND BINARY TABLE_NAME IN ('u_hero','u_item') LIMIT 3;")
SCHEMA_QUERY = ("SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',TABLE_NAME,'__',COLUMN_NAME,'__',"
    "DATA_TYPE,'__',(COLUMN_TYPE LIKE '%unsigned%'),'__',(IS_NULLABLE='YES')) "
    "FROM information_schema.COLUMNS WHERE " + ' OR '.join(
        "(BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='"+t+"' AND BINARY COLUMN_NAME IN ("
        + ','.join("'"+c+"'" for c in COLUMNS[t]+(('name',) if t=='u_hero' else ()))+')'
        + ')' for t in TABLES)
    + ' ORDER BY BINARY TABLE_NAME,ORDINAL_POSITION LIMIT '+str(sum(map(len,COLUMNS.values()))+2)+';')
COUNT_QUERY = ('SELECT 3944,COUNT(*) FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=0 '
    'UNION ALL SELECT 3945,COUNT(*) FROM gamedata.u_item WHERE id_idx=1 AND hero_order=0;')
DATA_QUERIES = {t: f'SELECT {MARKERS[t]},'
    + ("COALESCE(BINARY name=BINARY 'arlen1707',0)," if t=='u_hero' else '')
    + ','.join('COALESCE(`'+c+'`,-1)' for c in COLUMNS[t])
    + ' FROM gamedata.'+t+' WHERE id_idx=1 AND hero_order=0 ORDER BY '
    + ('serial LIMIT 2;' if t=='u_hero' else 'socket_type,socket_num,serial LIMIT 96;') for t in TABLES}
QUERY_PLAN = (('identity_before',IDENTITY_QUERY,'tabular_rows'),('tables',TABLE_QUERY,'npc_columns'),
    ('schemas',SCHEMA_QUERY,'npc_columns'),('counts_before',COUNT_QUERY,'tabular_rows'),
    *((t,DATA_QUERIES[t],'tabular_rows') for t in TABLES),
    ('counts_after',COUNT_QUERY,'tabular_rows'),('identity_after',IDENTITY_QUERY,'tabular_rows'))
QUERIES = tuple(q for _,q,_ in QUERY_PLAN)
# Shared bounded script and diagnostics, independent allowlist: no rebinding of
# another module's QUERIES, and no legacy helper capable of arbitrary SQL.
REMOTE = transport.REMOTE
MAX_CONSOLE_BYTES = transport.MAX_CONSOLE_BYTES
unique_pairs = transport.unique_pairs
checked_diagnostic = transport.checked_diagnostic
transport_failure = transport.transport_failure
ConsoleFailure = transport.ConsoleFailure


def offline_state():
    # Inspect the actual response before a legacy summary drops world/Zone data.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), prior.NoRedirect())
    request = urllib.request.Request(prior.STATE_URL, method='GET')
    with opener.open(request, timeout=5) as response:
        require(response.status == 200 and response.geturl() == prior.STATE_URL, 'Unexpected state response')
        raw = response.read(transport.MAX_REPORT_BYTES + 1)
    require(len(raw) <= transport.MAX_REPORT_BYTES, 'State response too large')
    state = json.loads(raw, object_pairs_hook=unique_pairs)
    require(type(state) is dict and 'world' in state and state['world'] is None,
            'Actual empty offline world required')
    require(type(state.get('transport')) is dict
            and state['transport'].get('zone_connections') == 0
            and state['transport'].get('handoffs') == [], 'Actual closed Zone required')
    clean = prior.require_offline(state)
    clean['world'] = None
    clean['transport'].update(zone_connections=0, handoffs=[])
    return clean


def source_fingerprints():
    result = transport.source_fingerprints()
    result.update(live.hashes())
    for p in (*OWN, REPORT): result[p] = sha(prior.no_symlink(ROOT/p).read_bytes())
    require(result[REPORT] == REPORT_SHA, 'Pinned equipment report differs')
    return result


def read_evidence():
    return transport.read_report(ROOT/REPORT, REPORT_SHA)


def validate_report(report):
    require(report['tool']=='T392' and report['status']=='observed'
        and report['actual_game_server'] is True and report['synthetic_events'] is False
        and report['errors']==[] and all(report.get(k) is True for k in
            ('ended_offline','cancel_zero_post','refresh_zero_action','assets_stable','source_hashes_stable')),
        'Completed actual equipment evidence required')
    expected = expected_offline(52,51)
    strict_offline(report['last_terminal_state'], expected)
    require(report['closes']==[expected['transport']['last_close']]
        and report['selected_identity']==dict(epoch=51,selection_id=3,slot=0,name='arlen1707')
        and report['before_public']['inventory']==report['after_public']['inventory'], 'Final restoration differs')
    current=report['after_public']; player=current['player']
    require(current['epoch']==51 and player['name']=='arlen1707' and player['type']==0
        and player['level']==200 and player['gold']==4172224835 and player['hp']==37609
        and player['max_hp']==39543 and len(current['inventory']['pocket'])==20
        and len(current['inventory']['equipment'])==11 and '19' not in current['inventory']['pocket'],
        'Fixed actual final assets differ')
    require([r['path'] for r in report['requests'] if r['method']=='POST']==live.POSTS,
        'Unexpected actual action trace')
    for kind in ('unequip','equip'):
        receipt=report[kind]['receipt']
        require(receipt['kind']==kind and receipt['epoch']==51 and receipt['pocket_slot']==19
            and receipt['equipment_slot']==6 and receipt['status']=='confirmed'
            and receipt['assets_status']=='assets_confirmed' and all(receipt[k] is True for k in
                ('inventory_observed','equipment_observed','assets_confirmed','stats_observed')),
            'Both authoritative receipts required')
    require(current['inventory']['equipment']['6']==dict(slot=6,item=9004,count=1,option=8,
        option_level=10,duration=0,synergy=194,synergy_level=24), 'Restored 9004 differs')
    transport.model.validate_static_evidence()
    return current


def preflight(args, sources, report):
    require(args.loaded_gateway_commit==LOADED and args.gateway_owner_pid==report['gateway_owner_pid']==80279
        and report['gateway_owner_cwd']==str(ROOT) and report['process_identity_is_root_attestation'] is True,
        'Root process/loaded attestation differs')
    require(sha((ROOT/REPORT).read_bytes())==REPORT_SHA, 'Pinned report changed')
    frozen=transport.git_fingerprints(args.source_commit,sources)
    require(set(OWN)<=frozen.keys() and all(sources[p]==h for p,h in frozen.items()), 'Source freeze differs')
    # The actual T392 loaded proof enumerates gateway Python modules only.
    # The shared SQL source freeze also includes cipher-table.json; retain its
    # freeze without falsely adding it to the historical module inventory.
    loaded=live.tree_sources({p:h for p,h in sources.items()
        if p.startswith('gateway/') and p.endswith('.py')},LOADED,gateway_only=True)
    require(loaded==report['loaded_gateway_sha256'], 'Loaded gateway differs')
    require(all(sources.get(p)==h for p,h in report['source_sha256_start'].items()),
        'Actual equipment source differs')
    return validate_report(report)


def identity(rows):
    require(type(rows) is list and len(rows)==1 and type(rows[0]) is list
        and len(rows[0])==7 and all(type(v) is int and 0<=v<2**64 for v in rows[0]), 'Identity row required')
    marker,count,uid,slot,serial,hero_type,level=rows[0]
    require((marker,count,uid,slot,hero_type,level)==(3940,1,1,0,0,200) and serial>0,
        'Unique arlen1707 uid1 slot0 identity required')
    return dict(uid=uid,slot=slot,serial=str(serial),name='arlen1707',type=hero_type,level=level)


def schema(rows):
    expected={(t,c) for t in TABLES for c in COLUMNS[t]+(('name',) if t=='u_hero' else ())}
    require(type(rows) is list and len(rows)==len(expected), 'Selected schema cardinality differs')
    result,ordinals={},set()
    for row in rows:
        require(type(row) is dict and set(row)=={'name','ordinal'} and type(row['ordinal']) is int
            and 0<row['ordinal']<=4096 and type(row['name']) is str, 'Invalid metadata')
        parts=row['name'].split('__'); require(len(parts)==5,'Invalid metadata encoding')
        t,c,dtype,unsigned,nullable=parts
        require((t,c) in expected and (t,c) not in result and (t,row['ordinal']) not in ordinals
            and unsigned in ('0','1') and nullable in ('0','1'), 'Unknown/duplicate metadata')
        allowed=('char','varchar','binary','varbinary') if c=='name' else transport.model.INTEGER_BITS
        require(dtype in allowed and (c!='serial' or dtype=='bigint'), 'Unsupported column type')
        result[t,c]=dict(type=dtype,unsigned=unsigned=='1',nullable=nullable=='1',ordinal=row['ordinal'])
        ordinals.add((t,row['ordinal']))
    return result


def counts(rows):
    require(type(rows) is list and len(rows)==2 and all(type(r) is list and len(r)==2
        and all(type(v) is int for v in r) for r in rows), 'Counts required')
    require(sorted(rows)==[[3944,1],[3945,31]], 'Fixed one hero/31 items required')
    return {'u_hero':1,'u_item':31}


def compare(current, ident, metadata, rows, counts_before, counts_after):
    meta=schema(metadata)
    require(counts(counts_before)==counts(counts_after), 'Cardinality changed')
    require(type(rows) is dict and set(rows)==set(TABLES), 'Both selected row groups required')
    stored={}; differences=[]
    def check(path,wanted,actual):
        if wanted!=actual: differences.append(dict(path=path,expected=wanted,actual=actual))
    for t in TABLES:
        require(type(rows[t]) is list and len(rows[t])==counts(counts_before)[t], 'Missing/truncated selected rows')
        stored[t]=[]
        for row in rows[t]:
            extra=2 if t=='u_hero' else 1
            require(type(row) is list and len(row)==len(COLUMNS[t])+extra
                and all(type(v) is int and 0<=v<2**64 for v in row)
                and row[0]==MARKERS[t] and (t!='u_hero' or row[1]==1), 'Invalid/NULL/wrong selected row')
            record=dict(zip(COLUMNS[t],row[extra:]))
            for c,v in record.items():
                m=meta[t,c]; bits=transport.model.INTEGER_BITS[m['type']]-(not m['unsigned'])
                require(v<2**bits,'Value exceeds observed column type')
            require(record['id_idx']==ident['uid'] and record['hero_order']==ident['slot'], 'Owner differs')
            stored[t].append(record)
    hero=stored['u_hero'][0]; p=current['player']
    require(str(hero['serial'])==ident['serial'] and hero['hero_type']==0, 'Hero identity differs')
    for c,v in dict(baselevel=p['level'],gold=p['gold'],hp=p['hp'],mp=p['stats'][11],
        nickname=p['nickname'],now_zone_idx=int(current['map']),now_zone_x=p['cell'][0],
        now_zone_y=p['cell'][1],skill_point=current['skill_points']).items(): check('hero.'+c,v,hero[c])
    actual={}
    for r in stored['u_item']:
        key=(r['socket_type'],r['socket_num'])
        require(r['socket_type'] in (0,2) and 0<=r['socket_num']<(80 if key[0]==0 else 15)
            and r['item_idx']>0 and r['count']>0 and key not in actual, 'Duplicate/invalid item address')
        actual[key]=r
    wanted={(kind,int(k)):r for bag,kind in (('pocket',0),('equipment',2))
            for k,r in current['inventory'][bag].items()}
    check('items.addresses',[list(k) for k in sorted(wanted)],[list(k) for k in sorted(actual)])
    durations=[]
    for key in sorted(wanted.keys() & actual.keys()):
        a,b=wanted[key],actual[key]
        for c,f in (('item_idx','item'),('count','count'),('opt','option'),('opt_level','option_level'),
            ('synergy','synergy'),('synergy_level','synergy_level')): check(f'items.{key[0]}:{key[1]}.{c}',a[f],b[c])
        if key==(2,6):
            # T387 proves this selected 9004 profile has duration/duration_type
            # zero; the pinned source and restored item both have duration0.
            # Only this ordinary item gets the exact zero rule, never timers.
            require(a['item']==9004 and a['duration']==0, 'Fixed ordinary target differs')
            check('items.2:6.duration',0,b['duration'])
        # Raw duration is deliberately retained for every item, never forced to
        # equal a wire remaining-time projection. No generic timer mapping here.
        durations.append(dict(address=list(key),item=a['item'],public_raw=a['duration'],
            stored_raw=b['duration'],interpretation='ordinary_9004_zero_compared' if key==(2,6)
                else 'unmapped_not_compared'))
    for group in stored.values():
        for r in group:
            for c,v in r.items():
                if c=='serial' or v>2**53-1: r[c]=str(v)
    return dict(state='mismatch' if differences else 'compared_fields_match',
        persistence='partial_field_observation',differences=differences,stored=stored,
        selected_columns={t:list(c) for t,c in COLUMNS.items()},duration_observations=durations,
        public_hp=p['hp'],public_max_hp=p['max_hp'],max_hp_verified=False,pet_fields_verified=False,
        limits=['All item slots/quantities/options/synergies compared, including equipment 11; only target9004 duration0 compared.',
                'Item SQL serial observed; no prior serial continuity or permanent wire identity proved.',
                'No pet, maxHP, derived stats, timestamps, skills or quest persistence comparison.',
                'Separate SELECTs do not prove atomic save queues or crash durability.'])


def run_console(payload):
    require(type(payload) is dict and set(payload) == {'system_user', 'system_password',
            'db_user', 'db_password', 'query'} and payload['query'] in QUERIES,
            'Only fixed query payloads permitted')
    require(all(type(payload[k]) is str and payload[k] and len(payload[k]) <= 1024
                and '\n' not in payload[k] and '\r' not in payload[k] and '\0' not in payload[k]
                for k in ('system_user', 'system_password', 'db_user', 'db_password')),
            'Invalid private credential transport')
    import subprocess
    try:
        process = subprocess.run(['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-'],
            input=REMOTE.replace('PAYLOAD', repr(payload), 1), text=True, capture_output=True, timeout=50)
    except subprocess.TimeoutExpired:
        raise transport_failure('ssh_timeout') from None
    except OSError:
        raise transport_failure('transport_error') from None
    except Exception:
        raise transport_failure('internal') from None
    if process.returncode != 0:
        raise transport_failure('ssh_failed')
    try:
        require(len(process.stdout.encode()) <= MAX_CONSOLE_BYTES, 'Reply bound')
        reply = json.loads(process.stdout, object_pairs_hook=unique_pairs)
        require(type(reply) is dict, 'Reply object required')
        if 'diagnostic' in reply:
            require(set(reply) == {'read_only', 'console_logged_out', 'diagnostic'}
                    and reply['read_only'] is True, 'Invalid failure envelope')
            diagnostic = checked_diagnostic(reply['diagnostic'])
            require(type(reply['console_logged_out']) is bool
                    and reply['console_logged_out'] == diagnostic['console_logged_out'], 'Logout differs')
        else:
            return reply
    except Exception:
        raise transport_failure('invalid_reply') from None
    raise ConsoleFailure(diagnostic)



def inspect_save(result, sources, setup_doc, expected, current, evidence_guard):
    credentials={}; index=0
    def sample():
        require(source_fingerprints()==sources,'Source drift')
        evidence_guard()
        state=offline_state()
        clean=strict_offline(state,expected)
        require(state.get('world') is None and state['transport'].get('zone_connections')==0
            and state['transport'].get('handoffs')==[], 'Complete offline state required')
        require(source_fingerprints()==sources,'Source drift')
        clean['world']=None
        clean['transport'].update(zone_connections=0,handoffs=[])
        result.setdefault('offline_samples',[]).append(clean)
    def query(step):
        nonlocal index
        require(index<len(QUERY_PLAN) and QUERY_PLAN[index][0]==step,'Fixed query order required')
        _,sql,key=QUERY_PLAN[index]
        sample(); index+=1
        result.update(query_step=step,queries_dispatched=index,console_logged_out=False)
        try:
            reply=run_console(dict(credentials,query=sql))
            require(type(reply) is dict and set(reply)=={'read_only','console_logged_out','npc_columns','tabular_rows'}
                and reply['read_only'] is True and reply['console_logged_out'] is True, 'Read/logout unconfirmed')
            result['console_logged_out']=True
        except ConsoleFailure as exc:
            result['console_diagnostic']=exc.diagnostic
            result['console_logged_out']=exc.diagnostic['console_logged_out']
            raise
        finally: sample()
        require(type(reply['npc_columns']) is list and len(reply['npc_columns'])<=64
            and type(reply['tabular_rows']) is list and len(reply['tabular_rows'])<=96
            and not reply['tabular_rows' if key=='npc_columns' else 'npc_columns'], 'Unexpected reply capacity/shape')
        return reply[key]
    try:
        sample() # Source/evidence/offline gates must precede credential read.
        credentials=load_credentials(setup_doc)
        ident=identity(query('identity_before')); result['identity']=ident
        tables=query('tables')
        require(type(tables) is list and len(tables)==2 and all(type(r) is dict
            and set(r)=={'ordinal','name'} and type(r['ordinal']) is int and r['ordinal']==1
            for r in tables) and {r['name'] for r in tables}==set(TABLES),'Base tables required')
        metadata=query('schemas'); schema(metadata)
        before=query('counts_before'); counts(before)
        rows={t:query(t) for t in TABLES}
        after=query('counts_after'); counts(after)
        require(identity(query('identity_after'))==ident,'Identity changed during inspection')
        comparison=compare(current,ident,metadata,rows,before,after)
        sample()
        result.update(status='selected_fields_observed',inspection_complete=True,
            selected_fields_match=comparison['state']=='compared_fields_match',comparison=comparison,
            metadata=metadata,counts_before=before,counts_after=after,source_sha256_end=sources)
    finally: credentials.clear()


def argument_parser():
    parser=prior.SafeParser(description=__doc__,allow_abbrev=False)
    for name in ('exclusive-root-lease','loaded-source-attested','read-only','print-source-digest'):
        parser.add_argument('--'+name,action='store_true')
    for name in ('source-digest','source-commit','loaded-gateway-commit'):
        parser.add_argument('--'+name)
    for name in ('setup-doc','output'): parser.add_argument('--'+name,type=Path)
    for name in ('gateway-owner-pid','expected-offline-epoch','expected-close-epoch'):
        parser.add_argument('--'+name,type=int)
    return parser


def main(argv=None):
    try:
        raw=list(sys.argv[1:] if argv is None else argv)
        flags=[v.split('=',1)[0] for v in raw if v.startswith('--')]
        require(len(flags)==len(set(flags)),'Duplicate options refused')
        args=argument_parser().parse_args(raw)
        options=vars(args).copy(); options.pop('print_source_digest')
        if args.print_source_digest:
            require(not any(options.values()),'Mixed digest mode refused')
            print(prior.source_digest(source_fingerprints())); return 0
        require(all(options.values()),'All root execution opt-ins required')
        require(re.fullmatch('[0-9a-f]{64}',args.source_digest)
            and re.fullmatch('[0-9a-f]{40}',args.source_commit), 'Explicit source freeze required')
        expected=expected_offline(args.expected_offline_epoch,args.expected_close_epoch)
        require(expected==expected_offline(52,51),'Pinned normal-close boundary required')
        output=prior.validate_output(args.output)
        require(output.name.startswith('t394-equipment-save-'),'New T394 output required')
        prior.no_symlink(args.setup_doc)
        sources=source_fingerprints()
        require(prior.source_digest(sources)==args.source_digest,'Reviewed source digest differs')
        report=read_evidence(); current=preflight(args,sources,report)
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed'))); return 1
    result=dict(tool='T394',status='running',read_only=True,game_actions=False,retries=0,
        selected_fields_match=False,inspection_complete=False,persistence='partial_field_observation',
        exclusive_root_lease_attested=True,loaded_source_attested_by_root=True,
        process_identity_is_root_attestation=True,gateway_owner_pid=args.gateway_owner_pid,
        gateway_owner_cwd=str(ROOT),loaded_gateway_commit=LOADED,loaded_gateway_sha256=report['loaded_gateway_sha256'],
        source_sha256_start=sources,source_digest=args.source_digest,source_commit_attested=args.source_commit,
        evidence_sha256={REPORT:REPORT_SHA},expected_offline=expected,console_logged_out=True,
        queries_dispatched=0,maximum_queries=len(QUERY_PLAN),query_sha256=[sha(q.encode()) for q in QUERIES],
        current_public=current,browser_reentry_verified=False,
        observed_start_utc=datetime.now(timezone.utc).isoformat())
    try:
        def guard(): require(read_evidence()==report,'Equipment evidence changed')
        with prior.total_deadline():
            inspect_save(result,sources,args.setup_doc,expected,current,guard)
    except Exception:
        result.update(status='failed',error='inspection_failed',selected_fields_match=False,
            inspection_complete=False,root_action_required=not result['console_logged_out'])
    result['observed_end_utc']=datetime.now(timezone.utc).isoformat()
    try:
        output=prior.validate_output(output); output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('x') as stream: stream.write(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    except Exception:
        print(json.dumps(dict(status='failed',error='output_failed'))); return 1
    print(json.dumps({k:result[k] for k in ('status','read_only','selected_fields_match')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] else 1


if __name__=='__main__': raise SystemExit(main())
