"""T650 root-only bounded synthesis configuration; two explicit offline-gated modes.

schema-only discovers exact tables/selected ordinals; candidates requires that
successful report by SHA and revalidates metadata before any configuration data.
Each invocation owns one fresh console, fixed SELECTs, zero retries.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from types import FunctionType
import check_quest2_acceptance_save as accepted

safe, shared, prior = accepted.safe, accepted.shared, accepted.prior
require, sha, exact = accepted.require, accepted.sha, accepted.exact
ROOT = Path(__file__).resolve().parents[1]
RESOURCES = (197, 208, 247, 256, 278, 327, 341)
EPOCH = 270
SERIAL = '7716523971272904706'
TABLES = {1: 's_mix', 2: 's_monster'}
ORDINALS = {1: (1, 2, 3, 4, 5, 6), 2: (1, 3, 4, 29)}
ROLES = {1: ('type', 'main', 'main_mixnum', 'sub', 'sub_mixnum', 'result'),
         2: ('resource', 'race', 'baselevel', 'forbid')}
BITS = {1: 8, 2: 16, 3: 24, 4: 32, 5: 64}
TEXT_TYPES = {6: 'char', 7: 'varchar', 8: 'tinytext', 9: 'text', 10: 'mediumtext', 11: 'longtext'}
DECIMAL_MAX = 4294967295
SOURCE_NAMES = tuple(sorted(set(accepted.SOURCE_NAMES) | {
    'tools/check_synthesis_configuration.py', 'tests/unit/test_synthesis_configuration.py',
    'docs/tasks/T650-synthesis-config.md', 'docs/tasks/T646-pet-synthesis-contract.md',
    'docs/evidence/t646-pet-synthesis-contract.json', 'tools/research_pet_synthesis.py'}))
LIMITS = [
    'Configuration only: seven fixed resources and their directional type2/resource, type1/race-resource, type0/race-race recipes.',
    'Selected ordinals only; exact identifiers and known integer/text metadata required; no names, complete rows, accounts or character SQL.',
    'Each data value must be 1..10 ASCII decimal digits within u32; NULL/invalid lexical values never become zero.',
    '1001st recipe is an overflow sentinel, never a truncated successful 1000-row result; transport byte limits can refuse earlier.',
    'Thresholds are mixnum, not level; forbid bits remain raw; directions and duplicate recipe rows are retained.',
    'No runtime loading, recipe precedence within a type, sex/core drop, availability, probability, gameplay or save verification.',
    'No automatic follow-up from metadata mode; root explicitly binds the successful schema report before candidate mode.',
    'Root lease/stopped-gateway declarations are not locks; root separately checks exclusive offline270 ownership.',
    'One fresh console per invocation, zero retries; unknown exit or final drift leaves provisional evidence and requires root action.',
    'Separate SELECTs do not establish an atomic configuration snapshot.']


def encoded_identifier(field):
    # Four ASCII bytes per numeric cell keeps all output exactly representable
    # even in JSON consumers with IEEE754 numbers. No arbitrary text emitted.
    return [f'COALESCE(CAST(CONV(HEX(SUBSTRING({field},{i},4)),16,10) AS UNSIGNED),0)'
            for i in range(1, 65, 4)]


TAG = "CASE BINARY TABLE_NAME WHEN 's_mix' THEN 1 WHEN 's_monster' THEN 2 ELSE 0 END"
TABLE_QUERY = ('SELECT '+TAG+",(BINARY TABLE_TYPE='BASE TABLE'),OCTET_LENGTH(TABLE_SCHEMA),"
    + ','.join(encoded_identifier('TABLE_SCHEMA'))
    + " FROM information_schema.TABLES WHERE BINARY TABLE_NAME IN ('s_mix','s_monster')"
    + ' ORDER BY BINARY TABLE_NAME,BINARY TABLE_SCHEMA LIMIT 3;')
COLUMN_QUERY = ('SELECT '+TAG+",ORDINAL_POSITION,CASE DATA_TYPE WHEN 'tinyint' THEN 1"
    + " WHEN 'smallint' THEN 2 WHEN 'mediumint' THEN 3 WHEN 'int' THEN 4 WHEN 'bigint' THEN 5"
    + ''.join(f" WHEN '{name}' THEN {tag}" for tag, name in TEXT_TYPES.items()) + " ELSE 0 END,"
    + "(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES'),OCTET_LENGTH(COLUMN_NAME),"
    + ','.join(encoded_identifier('COLUMN_NAME'))
    + " FROM information_schema.COLUMNS WHERE (BINARY TABLE_NAME='s_mix' AND ORDINAL_POSITION BETWEEN 1 AND 6)"
    + " OR (BINARY TABLE_NAME='s_monster' AND ORDINAL_POSITION IN (1,3,4,29))"
    + ' ORDER BY BINARY TABLE_NAME,BINARY TABLE_SCHEMA,ORDINAL_POSITION LIMIT 11;')
SCHEMA_PLAN = (('tables', TABLE_QUERY), ('columns', COLUMN_QUERY), ('tables_after', TABLE_QUERY))


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, 'Integer bound')
    return value


def identifier(length, cells):
    integer(length, 1, 64)
    require(type(cells) is list and len(cells) == 16, 'Identifier width')
    raw = b''
    for i, cell in enumerate(cells):
        integer(cell, 0, 2**32-1)
        size = min(4, max(0, length-i*4))
        require(size or cell == 0, 'Identifier padding')
        require(cell < 256**size if size else cell == 0, 'Identifier chunk width')
        raw += cell.to_bytes(size, 'big') if size else b''
    name = raw.decode('ascii')
    require(re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,63}', name) is not None, 'Safe exact identifier')
    return name


def numeric_rows(rows, width, maximum, *, nullable=False):
    require(type(rows) is list and len(rows) <= maximum, 'Row bound')
    require(all(type(row) is list and len(row) == width and all((nullable and v is None) or
        (type(v) is int and -2**63 <= v < 2**64) for v in row) for row in rows), 'Complete numeric rows')


def parse_tables(rows):
    numeric_rows(rows, 19, 3)
    require(len(rows) == 2, 'Exactly two unique tables; duplicates/other schemas refused')
    found = {}
    for tag, base, length, *cells in rows:
        require(tag in TABLES and tag not in found and base == 1, 'Unique base table')
        found[tag] = identifier(length, cells)
    require(set(found) == set(TABLES) and len(set(found.values())) == 1, 'One exact configuration schema')
    return found[1]


def parse_columns(rows):
    numeric_rows(rows, 22, 11)
    require(len(rows) == 10, 'Exactly ten selected columns')
    found = {}
    for tag, ordinal, dtype, unsigned, nullable, length, *cells in rows:
        require(tag in ORDINALS and ordinal in ORDINALS[tag] and (tag, ordinal) not in found,
                'Unique known ordinal')
        require(dtype in (BITS.keys() | TEXT_TYPES.keys()) and unsigned in (0, 1)
            and nullable in (0, 1) and (dtype in BITS or unsigned == 0), 'Known integer/text schema')
        found[tag, ordinal] = dict(name=identifier(length, cells), ordinal=ordinal,
                                  data_type=dtype, unsigned=unsigned, nullable=nullable)
    require(set(found) == {(t, o) for t in ORDINALS for o in ORDINALS[t]}, 'Complete selected schema')
    out = {}
    for tag in TABLES:
        selected = [found[tag, o] for o in ORDINALS[tag]]
        require(len({c['name'] for c in selected}) == len(selected), 'Distinct selected names')
        out[TABLES[tag]] = dict(zip(ROLES[tag], selected))
    return out


def profile_from_rows(tables, columns):
    return dict(schema=parse_tables(tables), columns=parse_columns(columns))


def quote(name):
    require(type(name) is str and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,63}', name), 'SQL identifier')
    return '`'+name+'`'


def decimal_projection(meta):
    """No trim, sign, exponent, whitespace or loose CAST conversion is allowed.

    Length and ASCII non-digit exclusion fully constrain the lexeme before CAST.
    The ten-digit comparison is binary text, never MySQL numeric coercion.
    Leading zeroes are decimal digits; the whole lexeme is still limited to ten.
    """
    field = quote(meta['name'])
    require(meta['data_type'] in (BITS.keys() | TEXT_TYPES.keys()), 'Known projection type')
    raw = 'CAST('+field+' AS CHAR)' if meta['data_type'] in BITS else field
    length = 'OCTET_LENGTH('+raw+')'
    return ('CASE WHEN '+length+' BETWEEN 1 AND 10 AND BINARY '+raw
        + " NOT REGEXP '[^0-9]' AND ("+length+"<10 OR BINARY "+raw
        + "<=BINARY '4294967295') THEN CAST("+raw+' AS UNSIGNED) ELSE NULL END')


def candidate_plan(profile):
    schema = quote(profile['schema'])
    # Fixed aliases ensure WHERE/ORDER/subqueries compare only checked numbers,
    # including for nullable text schemas. No bare source-column predicates.
    def projected(table, roles, alias):
        columns = profile['columns'][table]
        return ('(SELECT '+','.join(decimal_projection(columns[k])+' AS '+quote(k) for k in roles)
                +' FROM '+schema+'.'+quote(table)+') AS '+alias)
    mix_table = projected('s_mix', ROLES[1], 'mix_numbers')
    monster_table = projected('s_monster', ROLES[2], 'monster_numbers')
    m = {k: quote(k) for k in ROLES[1]}; s = {k: quote(k) for k in ROLES[2]}
    resource_sql = ','.join(map(str, RESOURCES))
    races = ('SELECT '+s['race']+' FROM '+monster_table+' WHERE '+s['resource']
             +' IN ('+resource_sql+')')
    predicate = ('('+m['type']+'=2 AND '+m['main']+' IN ('+resource_sql+') AND '+m['sub']+' IN ('+resource_sql+'))'
        +' OR ('+m['type']+'=1 AND '+m['main']+' IN ('+races+') AND '+m['sub']+' IN ('+resource_sql+'))'
        +' OR ('+m['type']+'=0 AND '+m['main']+' IN ('+races+') AND '+m['sub']+' IN ('+races+'))')
    fields = ','.join(m[k] for k in ROLES[1])
    return (('tables', TABLE_QUERY), ('columns', COLUMN_QUERY),
        ('candidates', 'SELECT '+','.join(s[k] for k in ROLES[2])+' FROM '+monster_table
            +' WHERE '+s['resource']+' IN ('+resource_sql+') ORDER BY '+s['resource']+' LIMIT 8;'),
        ('recipes', 'SELECT '+fields+' FROM '+mix_table+' WHERE '+predicate+' ORDER BY '+fields+' LIMIT 1001;'),
        ('tables_after', TABLE_QUERY))


def checked_values(rows, columns):
    for row in rows:
        for value, meta in zip(row, columns):
            maximum = DECIMAL_MAX
            if meta['data_type'] in BITS:
                bits = BITS[meta['data_type']]
                maximum = min(maximum, 2**(bits if meta['unsigned'] else bits-1)-1)
            integer(value, 0, maximum)


def parse_candidates(rows, profile):
    numeric_rows(rows, 4, 8)
    require([r[0] for r in rows] == list(RESOURCES), 'Exactly seven sorted unique resources')
    checked_values(rows, [profile['columns']['s_monster'][role] for role in ROLES[2]])
    # Preserve raw config values, without claiming wire level or legal recipes.
    return [dict(zip(ROLES[2], row)) for row in rows]


def parse_recipes(rows, profile, candidates):
    numeric_rows(rows, 6, 1001)
    require(len(rows) <= 1000, '1001st row proves candidate recipe overflow')
    checked_values(rows, [profile['columns']['s_mix'][role] for role in ROLES[1]])
    require(rows == sorted(rows), 'Deterministic recipe order')
    races = {r['race'] for r in candidates}; resources = set(RESOURCES)
    result = []
    for row in rows:
        kind, main, _, sub, _, outcome = row
        require(kind in (0, 1, 2) and outcome > 0, 'Known recipe type and positive result')
        require(main in (resources if kind == 2 else races)
            and sub in (races if kind == 0 else resources), 'Directional candidate relevance')
        result.append(dict(zip(ROLES[1], row)))
    return result


def source_fingerprints():
    return {p: sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}


verify_source_commit = FunctionType(accepted.verify_source_commit.__code__, globals())


def read_inputs(args):
    require(args.offline_epoch == EPOCH, 'Fixed offline270')
    terminal, _ = safe.read_json(args.offline_state, 4*1024*1024, args.offline_state_sha256)
    safe.validate_offline(terminal, EPOCH)
    require(exact(terminal['retry'], 1), 'Normal offline270/retry1')
    require(type(terminal.get('bridge_ms')) in (int, float)
        and 0 <= terminal['bridge_ms'] < float('inf'), 'Finite observation time')
    profile = None
    if args.mode == 'candidates':
        report, _ = safe.read_json(args.schema_report, 1024*1024, args.schema_report_sha256)
        required = dict(tool='T650', mode='schema-only', status='configuration_observed', read_only=True,
            actual_sql=True, synthetic_events=False, inspection_complete=True, observation_provisional=False,
            source_hashes_stable=True, root_action_required=False, console_logged_out=True,
            maximum_console_sessions=1, console_sessions_started=1, retries=0,
            maximum_queries=3, queries_dispatched=3, console_completed_steps=3,
            source_commit=args.source_commit, offline_epoch=EPOCH, offline_file_sha256=args.offline_state_sha256)
        require(all(exact(report.get(k), v) for k, v in required.items()), 'Completed actual schema evidence binding')
        require(report.get('queries') == [q for _, q in SCHEMA_PLAN]
            and report.get('query_sha256') == [sha(q.encode()) for _, q in SCHEMA_PLAN], 'Exact schema queries')
        sources = source_fingerprints()
        require(report.get('source_sha256_start') == sources == report.get('source_sha256_end')
            and report.get('source_digest') == prior.source_digest(sources), 'Schema source bytes binding')
        observed = report['step_observations']
        for step, _ in SCHEMA_PLAN:
            require(observed[step]['result_frame'] == 'complete'
                and observed[step]['row_count'] == len(observed[step]['rows']), 'Complete schema frame')
        profile = profile_from_rows(observed['tables']['rows'], observed['columns']['rows'])
        require(parse_tables(observed['tables_after']['rows']) == profile['schema']
            and exact(report.get('configuration'), profile), 'Recomputed schema profile')
    lease, _ = safe.read_json(args.root_lease, 65536, args.root_lease_sha256)
    wanted = dict(owner='root', status='active', character='1707120702', slot=2, serial=SERIAL,
        source_commit=args.source_commit, offline_epoch=EPOCH, offline_retry=1,
        offline_state_sha256=args.offline_state_sha256, gateway_stopped=True,
        mode=args.mode, schema_report_sha256=args.schema_report_sha256,
        account_ref='configured test account (not emitted)')
    require(all(exact(lease.get(k), v) for k, v in wanted.items()) and type(lease.get('purpose')) is str
        and 'T650' in lease['purpose'] and type(lease.get('expected_end')) is str
        and bool(lease['expected_end']), 'Root exclusive lease binding')
    return dict(mode=args.mode, profile=profile, offline_retry=1)


def inspect_configuration(result, args, sources, expected, plan, checkpoint=lambda: None):
    data = {}; credentials = {}; profile = None; candidates = None
    remote = (shared.REMOTE_PREFIX+shared.REMOTE_RUNNER.replace('FIXED_PLAN', repr(plan), 1)
              .replace('FRAME_BODY', accepted.FRAME_BODY, 1))
    def sample():
        require(source_fingerprints() == sources, 'Source drift')
        verify_source_commit(args.source_commit, sources)
        require(exact(read_inputs(args), expected), 'Input drift')
        registry = safe.persistent_epoch(EPOCH)
        require(exact(registry, result.setdefault('registry_before', registry)), 'Registry drift')
        result.setdefault('local_guard_samples', []).append(dict(registry=registry,
            offline_sha256=args.offline_state_sha256, lease_sha256=args.root_lease_sha256,
            checked_utc=datetime.now(timezone.utc).isoformat()))
    def before_query(index, step):
        sample(); result.update(queries_dispatched=index+1, dispatch_may_have_executed=True); checkpoint()
    def observe(index, step, frame, rows):
        nonlocal profile, candidates
        width, maximum = {'tables': (19, 3), 'tables_after': (19, 3), 'columns': (22, 11),
                          'candidates': (4, 8), 'recipes': (6, 1001)}[step]
        bounded = True
        try: numeric_rows(rows, width, maximum, nullable=True)
        except ValueError: bounded = False
        result.setdefault('step_observations', {})[step] = dict(result_frame=frame,
            row_count=len(rows) if type(rows) is list else None, rows=rows if bounded else None)
        checkpoint()
        require(frame == 'complete' and bounded, 'Complete numeric frame')
        if step == 'tables': parse_tables(rows)
        elif step == 'columns':
            profile = profile_from_rows(data['tables'], rows)
            if expected['profile'] is not None:
                require(exact(profile, expected['profile']), 'Metadata differs from pinned schema')
            result['configuration'] = profile
        elif step == 'candidates':
            candidates = parse_candidates(rows, profile); result['candidates'] = candidates
        elif step == 'recipes': result['recipes'] = parse_recipes(rows, profile, candidates)
        elif step == 'tables_after':
            require(exact(rows, data['tables']), 'Table metadata changed')
        data[step] = rows; checkpoint()
    try:
        sample(); checkpoint(); credentials = prior.load_credentials(args.setup_doc)
        shared.run_console(credentials, before_query, observe, result, checkpoint, query_plan=plan,
                           stream_factory=lambda c: shared.ConsoleStream(c, remote=remote))
    finally:
        credentials.clear(); sample()
    require(result.get('console_logged_out') is True and result.get('console_completed_steps') == len(plan)
        and result.get('queries_dispatched') == len(plan) and set(data) == {s for s, _ in plan}, 'Complete normal exit')
    result.update(status='configuration_observed', inspection_complete=True, observation_provisional=False,
                  source_hashes_stable=True, source_sha256_end=sources, root_action_required=False)


def argument_parser():
    p = prior.SafeParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--mode', choices=('schema-only', 'candidates'))
    for n in ('print-source-digest', 'preflight-only', 'execute-fixed-queries', 'read-only',
              'exclusive-root-lease', 'gateway-stopped'): p.add_argument('--'+n, action='store_true')
    for n in ('source-commit', 'source-digest', 'offline-state-sha256', 'root-lease-sha256', 'schema-report-sha256'):
        p.add_argument('--'+n)
    for n in ('offline-state', 'root-lease', 'schema-report', 'setup-doc', 'output'):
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
            require(not any(v for k, v in vars(args).items() if k != 'print_source_digest'), 'Mixed digest mode')
            print(prior.source_digest(source_fingerprints())); return 0
        require(args.preflight_only != args.execute_fixed_queries, 'Choose preflight or execution')
        optional = {'print_source_digest', 'preflight_only', 'execute_fixed_queries', 'schema_report', 'schema_report_sha256'}
        require(all(v for k, v in vars(args).items() if k not in optional), 'Explicit root inputs/attestations')
        require(bool(args.schema_report) == bool(args.schema_report_sha256) == (args.mode == 'candidates'), 'Exact mode inputs')
        require(all(re.fullmatch('[0-9a-f]{64}', v) for k, v in vars(args).items()
            if v and (k.endswith('sha256') or k == 'source_digest')), 'SHA format')
        output = prior.validate_output(args.output)
        require(output.relative_to((ROOT/'var').resolve()).parts[0].startswith('t650-'), 'New var/t650-* output')
        prior.no_symlink(args.setup_doc)  # Path only; never contents in preflight.
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Source digest')
        verify_source_commit(args.source_commit, sources); expected = read_inputs(args)
        plan = SCHEMA_PLAN if args.mode == 'schema-only' else candidate_plan(expected['profile'])
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed', network_access=False, credentials_loaded=False,
                                 registry_access=False, output_created=False, maximum_queries=len(plan))))
            return 0
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed'))); return 1
    result = dict(tool='T650', mode=args.mode, status='running', read_only=True, actual_sql=True,
        synthetic_events=False, source_commit=args.source_commit, source_digest=args.source_digest,
        source_sha256_start=sources, offline_file_sha256=args.offline_state_sha256,
        root_lease_sha256=args.root_lease_sha256, schema_report_sha256=args.schema_report_sha256,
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
            inspect_configuration(result, args, sources, expected, plan, lambda: writer.write(result))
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
