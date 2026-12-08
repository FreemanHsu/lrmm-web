"""T657 root-only fixed nine-partner spawn configuration; no runtime claims.
One fresh console, five bounded SELECTs, zero retries. Help/digest/preflight
never access credentials, registry, network or create output.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from types import FunctionType
import check_synthesis_configuration as synthesis

accepted = synthesis.accepted
safe, shared, prior = accepted.safe, accepted.shared, accepted.prior
require, sha, exact = accepted.require, accepted.sha, accepted.exact
ROOT = Path(__file__).resolve().parents[1]
EPOCH, SERIAL = synthesis.EPOCH, synthesis.SERIAL
RESOURCES = (21, 29, 77, 101, 195, 213, 249, 258, 272)
MAX_MOBS = 64
MAX_ZONES = MAX_MOBS * 6
FIELDS = {
    's_mob': ('idx', 'monster_type') + tuple(f'{field}{i}' for i in range(6)
        for field in ('zone_idx', 'birth_zone_layernum', 'appear_rate')),
    's_zone': ('idx', 'mob_able'),
}
TAGS = {i*100+j: (table, name) for i, (table, names) in enumerate(FIELDS.items(), 1)
        for j, name in enumerate(names, 1)}
SOURCE_NAMES = tuple(sorted(set(synthesis.SOURCE_NAMES) | {
    'tools/check_synthesis_core_spawns.py', 'tests/unit/test_synthesis_core_spawns.py',
    'docs/tasks/T657-synthesis-core-spawns.md', 'docs/tasks/T347-lowlevel-spawn-configuration.md',
    'tools/check_lowlevel_spawn_configuration.py', 'docs/evidence/t655-root-verification-01.json',
    'gateway/pet_synthesis_recipes.py'}))
LIMITS = [
    'Fixed nine T655 partner resources only; at most 64 mob rows and 384 related zones, with overflow sentinels.',
    'All six groups retain zero, negative and unknown numbers; no group is excluded by rate, layer or enabled value.',
    'NULL projection means SQL NULL or invalid/out-of-range integer text; never coerced to zero.',
    'No implicit varchar comparison: predicates use strict ASCII decimal projections only.',
    'Missing resources/zone rows are reported, not invented or interpreted as runtime absence.',
    'Candidate map/layer numbers are configuration references only, not actual spawns, routes, combat safety or core-drop/sex probabilities.',
    'Separate SELECTs are not an atomic configuration snapshot; root checks XMP and actual client independently.',
    'Root lease/stopped-gateway declarations are not locks; root checks exclusive offline270 ownership.',
    'One fresh console; zero retries; incomplete frames, overflow, drift or unknown exit remain provisional.',
]
quote, numeric_rows, integer = synthesis.quote, synthesis.numeric_rows, synthesis.integer
TABLE_QUERY = ("SELECT CASE BINARY TABLE_NAME WHEN 's_mob' THEN 1 WHEN 's_zone' THEN 2 ELSE 0 END,"
    "(BINARY TABLE_TYPE='BASE TABLE') FROM information_schema.TABLES"
    " WHERE BINARY TABLE_SCHEMA='S_Data' AND BINARY TABLE_NAME IN ('s_mob','s_zone')"
    " ORDER BY BINARY TABLE_NAME LIMIT 3;")
COLUMN_QUERY = ('SELECT CASE ' + ''.join(
    f"WHEN BINARY TABLE_NAME='{t}' AND BINARY COLUMN_NAME='{n}' THEN {tag} "
    for tag, (t, n) in TAGS.items()) + 'ELSE 0 END,ORDINAL_POSITION,CASE DATA_TYPE'
    + ''.join(f" WHEN '{name}' THEN {tag}" for tag, name in
        {1:'tinyint',2:'smallint',3:'mediumint',4:'int',5:'bigint',**synthesis.TEXT_TYPES}.items())
    + " ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES')"
    + " FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='S_Data' AND ("
    + ' OR '.join("(BINARY TABLE_NAME='"+table+"' AND BINARY COLUMN_NAME IN ("
        + ','.join("'"+name+"'" for name in names)+'))' for table,names in FIELDS.items())
    + ') ORDER BY 1 LIMIT 23;')


def decimal_projection(name):
    # All source values are first rendered as text. Binary digit exclusion and
    # length/range tests precede DECIMAL conversion, even in WHERE/JOIN filters.
    # DECIMAL(20,0) covers signed64 through unsigned64 without wraparound.
    raw = quote(name)
    length = 'OCTET_LENGTH('+raw+')'
    negative = 'SUBSTRING('+raw+',2)'
    return ('CASE WHEN '+length+' BETWEEN 1 AND 20 AND BINARY '+raw
        + " NOT REGEXP '[^0-9]' AND ("+length+"<20 OR BINARY "+raw
        + "<=BINARY '18446744073709551615') THEN CAST("+raw+' AS DECIMAL(20,0))'
        + ' WHEN LEFT('+raw+",1)='-' AND "+length+' BETWEEN 2 AND 20 AND BINARY '+negative
        + " NOT REGEXP '[^0-9]' AND ("+length+"<20 OR BINARY "+negative
        + "<=BINARY '9223372036854775808') THEN CAST("+raw+' AS DECIMAL(20,0)) ELSE NULL END')


def projected(table, names, alias):
    return ('(SELECT '+','.join(decimal_projection('v'+str(i))+' AS '+quote(n) for i,n in enumerate(names))
        +' FROM (SELECT '+','.join('CAST('+quote(n)+' AS CHAR) AS '+quote('v'+str(i))
            for i,n in enumerate(names))+' FROM `S_Data`.'+quote(table)+') AS raw_text) AS '+alias)


RESOURCE_SQL = ','.join(map(str, RESOURCES))
MOB_QUERY = ('SELECT '+','.join('m.'+quote(n) for n in FIELDS['s_mob'])
    +' FROM '+projected('s_mob',FIELDS['s_mob'],'m')
    +' WHERE m.`monster_type` IN ('+RESOURCE_SQL+') ORDER BY m.`idx` LIMIT 65;')
# The prior complete mob query must have <=64 rows before dispatching this.
# Thus <=384 distinct zone references are possible. Duplicates are retained
# by the zone query so ambiguous metadata cannot silently collapse to one row.
ZONE_QUERY = ('SELECT z.`idx`,z.`mob_able` FROM '+projected('s_zone',FIELDS['s_zone'],'z')
    +' WHERE EXISTS (SELECT 1 FROM '+projected('s_mob',('monster_type',)
        +tuple(f'zone_idx{i}' for i in range(6)),'m')
    +' WHERE m.`monster_type` IN ('+RESOURCE_SQL+') AND z.`idx` IN ('
    +','.join(f'm.`zone_idx{i}`' for i in range(6))+')) ORDER BY z.`idx` LIMIT 385;')
QUERY_PLAN = (('tables',TABLE_QUERY),('columns',COLUMN_QUERY),('mobs',MOB_QUERY),
              ('zones',ZONE_QUERY),('tables_after',TABLE_QUERY))


def parse_tables(rows):
    numeric_rows(rows,2,3)
    require(rows == [[1,1],[2,1]], 'Exactly two S_Data base tables')


def parse_columns(rows):
    numeric_rows(rows,5,23)
    require(len(rows)==22, 'Exactly 22 selected fields')
    found = {}; ordinals = set()
    for tag, ordinal, dtype, unsigned, nullable in rows:
        require(tag in TAGS and tag not in found, 'Unique selected metadata tag')
        table,name = TAGS[tag]
        integer(ordinal,1,4096)
        require((table,ordinal) not in ordinals, 'Unique table ordinal')
        ordinals.add((table,ordinal))
        require(dtype in (synthesis.BITS.keys() | synthesis.TEXT_TYPES.keys())
            and unsigned in (0,1) and nullable in (0,1)
            and (dtype in synthesis.BITS or unsigned==0), 'Known integer/text metadata')
        found[tag] = dict(table=table,name=name,ordinal=ordinal,data_type=dtype,unsigned=unsigned,nullable=nullable)
    require(set(found)==set(TAGS), 'Complete selected metadata')
    return [found[tag] for tag in sorted(found)]


def parse_mobs(rows):
    numeric_rows(rows,20,65,nullable=True)
    require(len(rows)<=MAX_MOBS, '65th mob is overflow, not truncated success')
    ids = [r[0] for r in rows]
    require(all(type(i) is int for i in ids) and ids==sorted(set(ids)), 'Known unique sorted mob idx')
    require(all(r[1] in RESOURCES for r in rows), 'Only fixed partners')
    return [dict(mob_idx=r[0],resource=r[1],groups=[dict(group=i,map=r[2+3*i],
        layer=r[3+3*i],appear_rate=r[4+3*i]) for i in range(6)]) for r in rows]


def parse_zones(rows, mobs):
    numeric_rows(rows,2,MAX_ZONES+1,nullable=True)
    require(len(rows)<=MAX_ZONES, '385th zone is overflow')
    ids = [r[0] for r in rows]
    require(all(type(i) is int for i in ids) and ids==sorted(set(ids)), 'Known unique sorted zone idx')
    related = {g['map'] for m in mobs for g in m['groups'] if g['map'] is not None}
    require(set(ids)<=related, 'Only related zones; changed references refused')
    return [dict(map=idx,mob_able=enabled) for idx,enabled in rows]


def summarize(mobs, zones):
    by_map = {z['map']:z for z in zones}
    groups = [dict(resource=m['resource'],mob_idx=m['mob_idx'],**g,
        zone_present=g['map'] in by_map,
        mob_able=by_map.get(g['map'],{}).get('mob_able')) for m in mobs for g in m['groups']]
    # Do not filter zeros, disabled flags or unusual numeric values. Root
    # decides whether a reference identifies a real existing XMP map/layer.
    return dict(mobs=mobs,zones=zones,candidate_groups=groups,
        resources_without_mob_rows=[r for r in RESOURCES if not any(m['resource']==r for m in mobs)],
        missing_zone_rows=sorted({g['map'] for g in groups if g['map'] is not None and not g['zone_present']}),
        unknown_group_fields=[dict(mob_idx=g['mob_idx'],group=g['group'],
            fields=[k for k in ('map','layer','appear_rate') if g[k] is None]) for g in groups
            if any(g[k] is None for k in ('map','layer','appear_rate'))],
        runtime_spawns_verified=False,core_drop_probability_verified=False)


def source_fingerprints():
    return {p:sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}


verify_source_commit = FunctionType(accepted.verify_source_commit.__code__, globals())


def read_inputs(args):
    require(args.offline_epoch==EPOCH, 'Fixed offline270')
    terminal,_ = safe.read_json(args.offline_state,4*1024*1024,args.offline_state_sha256)
    safe.validate_offline(terminal,EPOCH)
    require(exact(terminal['retry'],1), 'Normal offline270/retry1')
    require(type(terminal.get('bridge_ms')) in (int,float)
        and 0<=terminal['bridge_ms']<float('inf'), 'Finite observation time')
    lease,_ = safe.read_json(args.root_lease,65536,args.root_lease_sha256)
    wanted = dict(owner='root',status='active',character='1707120702',slot=2,serial=SERIAL,
        source_commit=args.source_commit,offline_epoch=EPOCH,offline_retry=1,
        offline_state_sha256=args.offline_state_sha256,gateway_stopped=True,
        account_ref='configured test account (not emitted)')
    require(all(exact(lease.get(k),v) for k,v in wanted.items()) and type(lease.get('purpose')) is str
        and 'T657' in lease['purpose'] and type(lease.get('expected_end')) is str
        and bool(lease['expected_end']), 'Root exclusive lease binding')
    # Preserve complete checked inputs for per-query/final drift comparison.
    return dict(terminal=terminal,lease=lease)


def inspect_configuration(result,args,sources,expected,checkpoint=lambda:None):
    data = {}; credentials = {}
    remote = (shared.REMOTE_PREFIX+shared.REMOTE_RUNNER.replace('FIXED_PLAN',repr(QUERY_PLAN),1)
        .replace('FRAME_BODY',accepted.FRAME_BODY,1))
    def sample():
        require(source_fingerprints()==sources, 'Source drift')
        verify_source_commit(args.source_commit,sources)
        require(exact(read_inputs(args),expected), 'Input drift')
        registry = safe.persistent_epoch(EPOCH)
        require(exact(registry,result.setdefault('registry_before',registry)), 'Registry drift')
        result.setdefault('local_guard_samples',[]).append(dict(registry=registry,
            offline_sha256=args.offline_state_sha256,lease_sha256=args.root_lease_sha256,
            checked_utc=datetime.now(timezone.utc).isoformat()))
    def before_query(index,step):
        sample(); result.update(queries_dispatched=index+1,dispatch_may_have_executed=True); checkpoint()
    def observe(index,step,frame,rows):
        width,maximum = {'tables':(2,3),'columns':(5,23),'mobs':(20,65),
            'zones':(2,MAX_ZONES+1),'tables_after':(2,3)}[step]
        bounded = True
        try: numeric_rows(rows,width,maximum,nullable=True)
        except ValueError: bounded=False
        result.setdefault('step_observations',{})[step] = dict(result_frame=frame,
            row_count=len(rows) if type(rows) is list else None,rows=rows if bounded else None)
        checkpoint()
        require(frame=='complete' and bounded, 'Complete numeric frame')
        if step=='tables': parse_tables(rows)
        elif step=='columns': result['selected_metadata']=parse_columns(rows)
        elif step=='mobs': result['mobs']=parse_mobs(rows)
        elif step=='zones':
            zones=parse_zones(rows,result['mobs'])
            result['configuration']=summarize(result['mobs'],zones)
        elif step=='tables_after': require(exact(rows,data['tables']), 'Table metadata changed')
        data[step]=rows; checkpoint()
    try:
        sample(); checkpoint(); credentials=prior.load_credentials(args.setup_doc)
        shared.run_console(credentials,before_query,observe,result,checkpoint,query_plan=QUERY_PLAN,
            stream_factory=lambda c:shared.ConsoleStream(c,remote=remote))
    finally:
        credentials.clear(); sample()
    require(result.get('console_logged_out') is True and result.get('console_completed_steps')==len(QUERY_PLAN)
        and result.get('queries_dispatched')==len(QUERY_PLAN) and set(data)=={s for s,_ in QUERY_PLAN}, 'Complete normal exit')
    result.update(status='configuration_observed',inspection_complete=True,observation_provisional=False,
        source_hashes_stable=True,source_sha256_end=sources,root_action_required=False)


def argument_parser():
    p = prior.SafeParser(description=__doc__, allow_abbrev=False)
    for n in ('print-source-digest', 'preflight-only', 'execute-fixed-queries', 'read-only',
              'exclusive-root-lease', 'gateway-stopped'): p.add_argument('--'+n, action='store_true')
    for n in ('source-commit', 'source-digest', 'offline-state-sha256', 'root-lease-sha256'):
        p.add_argument('--'+n)
    for n in ('offline-state', 'root-lease', 'setup-doc', 'output'):
        p.add_argument('--'+n, type=Path)
    p.add_argument('--offline-epoch', type=int)
    return p


def main(argv=None):
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        flags = [v.split('=', 1)[0] for v in argv if v.startswith('--')]
        require(len(flags) == len(set(flags)), 'Duplicate options')
        args = argument_parser().parse_args(argv)
        if args.print_source_digest:
            require(not any(v is not None and v is not False for k, v in vars(args).items() if k != 'print_source_digest'), 'Mixed digest mode')
            print(prior.source_digest(source_fingerprints())); return 0
        require(args.preflight_only != args.execute_fixed_queries, 'Choose preflight or execution')
        optional = {'print_source_digest', 'preflight_only', 'execute_fixed_queries'}
        require(all(v for k, v in vars(args).items() if k not in optional), 'Explicit root inputs/attestations')
        require(all(re.fullmatch('[0-9a-f]{64}', v) for k, v in vars(args).items()
            if v and (k.endswith('sha256') or k == 'source_digest')), 'SHA format')
        output = prior.validate_output(args.output)
        prefix = 't657-'
        require(output.relative_to((ROOT/'var').resolve()).parts[0].startswith(prefix), 'New task output')
        prior.no_symlink(args.setup_doc)  # Path only; never contents in preflight.
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Source digest')
        verify_source_commit(args.source_commit, sources); expected = read_inputs(args)
        plan = QUERY_PLAN
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed', network_access=False, credentials_loaded=False,
                                 registry_access=False, output_created=False, maximum_queries=len(plan))))
            return 0
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed'))); return 1
    result = dict(tool='T657', status='running', read_only=True, actual_sql=True,
        synthetic_events=False, source_commit=args.source_commit, source_digest=args.source_digest,
        source_sha256_start=sources, offline_file_sha256=args.offline_state_sha256,
        root_lease_sha256=args.root_lease_sha256,
        offline_epoch=EPOCH, maximum_queries=len(plan), maximum_console_sessions=1, retries=0,
        queries_dispatched=0, queries=[q for _, q in plan], query_sha256=[sha(q.encode()) for _, q in plan],
        dispatch_may_have_executed=False, console_sessions_started=0, console_completed_steps=0,
        console_logged_out=True, inspection_complete=False, observation_provisional=True,
        source_hashes_stable=False, root_action_required=False, limits=LIMITS,
        observed_start_utc=datetime.now(timezone.utc).isoformat())
    writer = shared.ReportWriter(output)
    try:
        writer.write(result)
        with prior.total_deadline():
            inspect_configuration(result, args, sources, expected, lambda: writer.write(result))
    except Exception:
        result.update(status='failed', error='inspection_failed', inspection_complete=False,
                      observation_provisional=True, source_hashes_stable=False)
    result['root_action_required'] = result['status'] == 'failed' or result['console_logged_out'] is not True
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try: writer.write(result)
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed', root_action_required=True))); return 1
    print(json.dumps({k: result[k] for k in ('status', 'queries_dispatched', 'console_logged_out', 'root_action_required')}))
    return 0 if result['inspection_complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
