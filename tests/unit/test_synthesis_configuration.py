"""T650 synthetic in-memory metadata/console fixtures; never live SQL evidence."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import subprocess
import sqlite3
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
import check_synthesis_configuration as m


def encoded(name):
    raw = name.encode('ascii')
    return [len(raw)]+[int.from_bytes(raw[i:i+4], 'big') for i in range(0, 64, 4)]


def data_fixture():
    tables = [[tag, 1, *encoded('S_Data')] for tag in m.TABLES]
    columns = []
    names = {1: ('type', 'main', 'main_mixnum', 'sub', 'sub_mixnum', 'result'),
             2: ('type', 'race', 'start_base_level', 'mix_forbid')}
    for tag in m.ORDINALS:
        for ordinal, name in zip(m.ORDINALS[tag], names[tag]):
            columns.append([tag, ordinal, 4, 1, 0, *encoded(name)])
    candidates = [[r, i % 3, 1+i, i] for i, r in enumerate(m.RESOURCES)]
    recipes = [[0, 0, 0, 1, 2, 401], [1, 1, 1, 197, 0, 402],
               [2, 197, 3, 208, 4, 403], [2, 208, 0, 197, 0, 404]]
    return dict(tables=tables, columns=columns, tables_after=copy.deepcopy(tables),
                candidates=candidates, recipes=recipes)


def observed_metadata_shape(dtype=0):
    # Names/ordinals/nullable reflect root metadata01. dtype0 remains UNKNOWN:
    # selecting a TEXT_TYPES code below is synthetic until root's next metadata.
    data = data_fixture()
    names = {1: ('mode','mainnum','maingrade','subnum','subgrade','result'),
             2: ('type','race','start_base_level','mix_restrict')}
    data['columns'] = [[tag, ordinal, dtype, 0, 1, *encoded(name)]
        for tag in m.ORDINALS for ordinal,name in zip(m.ORDINALS[tag],names[tag])]
    return data


def fixture(mode='schema-only'):
    args = SimpleNamespace(mode=mode, source_commit='a'*40, offline_epoch=270,
        source_digest=m.prior.source_digest({}),
        offline_state=Path('/synthetic/offline'), offline_state_sha256='b'*64,
        root_lease=Path('/synthetic/lease'), root_lease_sha256='c'*64,
        schema_report=Path('/synthetic/schema') if mode=='candidates' else None,
        schema_report_sha256='d'*64 if mode=='candidates' else None,
        setup_doc=Path('/never-read-credentials'))
    offline = dict(mode='standalone', phase='offline', ready=False, connected=False, epoch=270,
        retry=1, world=None, pending=None, character_selection=None, bridge_ms=1,
        transport=dict(last_close=dict(epoch=269, complete=True, roles=['login','manager','zone']),
                       manager_login_result=None, zone_port=None, zone_connections=0, handoffs=[]))
    lease = dict(owner='root', status='active', character='1707120702', slot=2, serial=m.SERIAL,
        source_commit=args.source_commit, offline_epoch=270, offline_retry=1,
        offline_state_sha256=args.offline_state_sha256, gateway_stopped=True, mode=mode,
        schema_report_sha256=args.schema_report_sha256, account_ref='configured test account (not emitted)',
        purpose='T650 synthetic test', expected_end='normal logout')
    data = data_fixture(); profile = m.profile_from_rows(data['tables'], data['columns'])
    inputs = {args.offline_state: offline, args.root_lease: lease}
    if mode == 'candidates':
        inputs[args.schema_report] = dict(tool='T650', mode='schema-only', status='configuration_observed',
            read_only=True, actual_sql=True, synthetic_events=False, inspection_complete=True,
            observation_provisional=False, source_hashes_stable=True, root_action_required=False,
            console_logged_out=True, maximum_console_sessions=1, console_sessions_started=1, retries=0,
            maximum_queries=3, queries_dispatched=3, console_completed_steps=3, source_commit=args.source_commit,
            offline_epoch=270, offline_file_sha256=args.offline_state_sha256, source_sha256_start={},
            source_sha256_end={}, source_digest=m.prior.source_digest({}), configuration=profile,
            queries=[q for _,q in m.SCHEMA_PLAN], query_sha256=[m.sha(q.encode()) for _,q in m.SCHEMA_PLAN],
            step_observations={s:dict(result_frame='complete',row_count=len(data[s]),rows=data[s]) for s,_ in m.SCHEMA_PLAN})
    expected = dict(mode=mode, profile=profile if mode=='candidates' else None, offline_retry=1)
    plan = m.candidate_plan(profile) if mode=='candidates' else m.SCHEMA_PLAN
    return args, inputs, expected, data, plan


class Stream:
    def __init__(self, data, plan, broken=False, frame='complete'):
        self.sent=[]; self.replies=[]; self.closed=False; self.broken=broken
        for i,(step,_) in enumerate(plan):
            self.replies.extend([dict(kind='ready',index=i), dict(kind='rows',index=i,frame=frame,rows=data[step])])
        self.replies.append(dict(kind='final',read_only=True,console_logged_out=True,
            completed=len(plan),stopped=False,diagnostic=None))
    def send(self,value):
        self.sent.append(value)
        if value=='STOP\n':self.replies=[]
    def receive(self):
        if self.broken and len(self.replies)==1:raise ValueError('synthetic unknown logout')
        if not self.replies:raise ValueError('stopped')
        return self.replies.pop(0)
    def close(self):self.closed=True
    def finish(self):pass


class Tests(unittest.TestCase):
    def inspect(self, mode='candidates', mutate=None, broken=False, drift=False, frame='complete'):
        args,_,expected,data,plan=fixture(mode)
        if mutate:mutate(data)
        stream=Stream(data,plan,broken,frame);result=dict(inspection_complete=False,observation_provisional=True)
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'verify_source_commit',None),(m,'read_inputs',expected),
                (m.safe,'persistent_epoch',dict(epoch_high_water=270,epoch_state='ready',sha256='e'*64)),
                (m.prior,'load_credentials',{}),(m.shared,'ConsoleStream',stream)):
                stack.enter_context(patch.object(target,name,return_value=value))
            stack.enter_context(patch.object(m,'source_fingerprints',return_value={},
                side_effect=[{}]*(len(plan)+1)+[{'drift':True}] if drift else None))
            try:m.inspect_configuration(result,args,{},expected,plan)
            except (ValueError,KeyError):return result,stream,False
        return result,stream,True

    def test_fixed_sql_plan_no_account_or_general_sql(self):
        _,_,_,_,plan=fixture('candidates')
        self.assertEqual([s for s,_ in plan],['tables','columns','candidates','recipes','tables_after'])
        for _,sql in (*m.SCHEMA_PLAN,*plan):
            self.assertTrue(sql.startswith('SELECT '));self.assertEqual(sql.count(';'),1)
            self.assertNotIn('SELECT *',sql)
            self.assertNotRegex(sql.lower(),r'\b(update|insert|delete|replace|prepare|execute|gamedata|u_hero|u_hench|account)\b')
            self.assertIn(' LIMIT ',sql)
        self.assertIn('LIMIT 1001;',dict(plan)['recipes'])
        self.assertIn('`main` IN (197,208,247,256,278,327,341)',dict(plan)['recipes'])
        self.assertEqual(len(m.accepted.QUERY_PLAN),8) # No shared plan mutation.

    def test_metadata_exact_identifiers_ordinals_and_unknowns_refused(self):
        data=data_fixture()
        profile=m.profile_from_rows(data['tables'],data['columns'])
        self.assertEqual(profile['schema'],'S_Data')
        self.assertEqual(profile['columns']['s_monster']['forbid']['ordinal'],29)
        for name in ('a','abcdefg','_'+('x'*63)):
            self.assertEqual(m.identifier(*[encoded(name)[0],encoded(name)[1:]]),name)
        for name in ('a-b','a`b','1bad'):
            with self.assertRaises(ValueError):m.identifier(encoded(name)[0],encoded(name)[1:])
        mutations=[lambda d:d['tables'].append(d['tables'][0]),
            lambda d:d['tables'][0].__setitem__(1,0), lambda d:d['tables'][1].__setitem__(0,1),
            lambda d:d['tables'].__setitem__(1,[2,1,*encoded('Other')]),
            lambda d:d['columns'].pop(),lambda d:d['columns'].append(d['columns'][0]),
            lambda d:d['columns'][0].__setitem__(2,0),lambda d:d['columns'][0].__setitem__(4,2),
            lambda d:d['columns'][0].__setitem__(1,9),lambda d:d['columns'][0].__setitem__(3,True)]
        for change in mutations:
            d=copy.deepcopy(data);change(d)
            with self.assertRaises(ValueError):m.profile_from_rows(d['tables'],d['columns'])

    def test_observed_nullable_metadata_shape_does_not_guess_unknown_type(self):
        actual_shape=observed_metadata_shape()
        with self.assertRaises(ValueError):m.profile_from_rows(actual_shape['tables'],actual_shape['columns'])
        for dtype,name in m.TEXT_TYPES.items():
            data=observed_metadata_shape(dtype)
            profile=m.profile_from_rows(data['tables'],data['columns'])
            self.assertEqual(profile['columns']['s_mix']['type']['name'],'mode')
            self.assertEqual(profile['columns']['s_monster']['forbid']['name'],'mix_restrict')
            self.assertTrue(all(c['nullable']==1 and c['data_type']==dtype
                for table in profile['columns'].values() for c in table.values()))
            self.assertIn("WHEN '"+name+"' THEN "+str(dtype),m.COLUMN_QUERY)
            self.assertEqual(len(m.parse_candidates(data['candidates'],profile)),7)
            for step,col in (('candidates',1),('recipes',2)):
                rows=copy.deepcopy(data[step]);rows[0][col]=None
                with self.assertRaises(ValueError):
                    if step=='candidates':m.parse_candidates(rows,profile)
                    else:m.parse_recipes(rows,profile,m.parse_candidates(data['candidates'],profile))

    def test_text_decimal_projection_and_predicates_use_strict_checked_values(self):
        data=observed_metadata_shape(7);profile=m.profile_from_rows(data['tables'],data['columns'])
        plan=dict(m.candidate_plan(profile))
        # Execute the generated SELECTs against an in-memory syntax adapter.
        # Only MySQL BINARY collation keywords are removed (SQLite default text
        # comparison is binary); regexp/octet_length are explicit pure functions.
        # This is semantic synthetic coverage, not a MySQL compatibility claim.
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.create_function('regexp',2,lambda pattern,value: None if value is None else
            int(re.search(pattern,str(value)) is not None))
        db.create_function('octet_length',1,lambda value: None if value is None else len(str(value).encode('utf-8')))
        def sql(query):return re.sub(r'\bBINARY\s+','',query).replace('`S_Data`.','')
        db.execute('CREATE TABLE s_monster(type TEXT,race TEXT,start_base_level TEXT,mix_restrict TEXT)')
        db.executemany('INSERT INTO s_monster VALUES (?,?,?,?)',[[str(x) for x in row] for row in data['candidates']])
        db.execute('CREATE TABLE s_mix(mode TEXT,mainnum TEXT,maingrade TEXT,subnum TEXT,subgrade TEXT,result TEXT)')
        db.executemany('INSERT INTO s_mix VALUES (?,?,?,?,?,?)',[[str(x) for x in row] for row in data['recipes']])
        self.assertEqual([list(r) for r in db.execute(sql(plan['candidates']))],data['candidates'])
        self.assertEqual([list(r) for r in db.execute(sql(plan['recipes']))],data['recipes'])
        expression=sql(m.decimal_projection(dict(name='value',data_type=7)))
        for value,wanted in [('0',0),('197',197),('0000000197',197),('4294967295',4294967295),
            ('4294967296',None),('9999999999',None),('00000000197',None),('',None),(None,None),
            ('197junk',None),(' 197',None),('197 ',None),('+197',None),('-1',None),('1e2',None),
            ('1.0',None),('197\n',None),('１２３',None),('1\x00',None)]:
            with self.subTest(value=value):
                self.assertEqual(db.execute('SELECT '+expression+' FROM (SELECT ? AS value)',[value]).fetchone()[0],wanted)
        # Malformed identifying fields cannot match by loose MySQL conversion;
        # invalid non-identifying values in an otherwise relevant row yield NULL
        # and are rejected by the host, rather than silently becoming zero.
        db.execute("INSERT INTO s_monster VALUES ('197junk','1','1','0')")
        self.assertEqual(len(list(db.execute(sql(plan['candidates'])))),7)
        db.execute("INSERT INTO s_mix VALUES ('2junk','197','0','208','0','401')")
        db.execute("INSERT INTO s_mix VALUES ('2','197junk','0','208','0','401')")
        self.assertEqual(len(list(db.execute(sql(plan['recipes'])))),4)
        db.execute("INSERT INTO s_mix VALUES ('2','197','bad','208','0','401')")
        rows=[list(r) for r in db.execute(sql(plan['recipes']))]
        self.assertEqual(len(rows),5);self.assertTrue(any(row[2] is None for row in rows))
        with self.assertRaises(ValueError):m.parse_recipes(rows,profile,m.parse_candidates(data['candidates'],profile))

    def test_both_modes_single_console_exact_dispatch_and_normal_exit(self):
        for mode,n in (('schema-only',3),('candidates',5)):
            result,stream,ok=self.inspect(mode)
            self.assertTrue(ok);self.assertTrue(result['inspection_complete']);self.assertFalse(result['observation_provisional'])
            self.assertEqual(result['console_sessions_started'],1);self.assertEqual(result['queries_dispatched'],n)
            self.assertEqual(stream.sent,['CONTINUE '+str(i)+'\n' for i in range(n) for _ in range(2)])
            self.assertTrue(stream.closed)
            if mode=='schema-only':self.assertNotIn('candidates',result)

    def test_schema_failures_stop_before_candidates_and_plan_drift_refused(self):
        for mutate in (lambda d:d['columns'][0].__setitem__(2,0),
                       lambda d:d['columns'][0].__setitem__(3,0)):
            result,stream,ok=self.inspect(mutate=mutate)
            self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],2)
            self.assertIn('STOP\n',stream.sent);self.assertTrue(result['observation_provisional'])
        result,_,ok=self.inspect(mutate=lambda d:d['tables_after'][0].__setitem__(1,0))
        self.assertFalse(ok);self.assertFalse(result['inspection_complete'])

    def test_candidate_cardinality_schema_bounds_and_null_fail_closed(self):
        mutations=[lambda d:d['candidates'].pop(),lambda d:d['candidates'].append(d['candidates'][0]),
            lambda d:d['candidates'].reverse(),lambda d:d['candidates'][0].__setitem__(1,None),
            lambda d:d['candidates'][0].__setitem__(2,-1),lambda d:d['candidates'][0].__setitem__(3,2**32)]
        for mutate in mutations:
            result,_,ok=self.inspect(mutate=mutate)
            self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],3)

    def test_directional_recipes_thresholds_duplicates_and_empty_result(self):
        _,_,expected,data,_=fixture('candidates');p=expected['profile']
        candidates=m.parse_candidates(data['candidates'],p)
        recipes=m.parse_recipes(data['recipes'],p,candidates)
        self.assertEqual(recipes[2]['main'],197);self.assertEqual(recipes[2]['sub'],208)
        self.assertEqual(recipes[2]['main_mixnum'],3);self.assertNotIn('min_level',recipes[2])
        self.assertEqual(recipes[3]['result'],404)
        self.assertEqual(len(m.parse_recipes([data['recipes'][0]]*2,p,candidates)),2)
        self.assertEqual(m.parse_recipes([],p,candidates),[])
        for row in ([3,197,0,208,0,401],[1,197,0,1,0,401],[0,0,0,208,0,401],
                    [2,999,0,208,0,401],[2,197,0,208,0,0],[2,197,0,208,None,401]):
            with self.assertRaises(ValueError):m.parse_recipes([row],p,candidates)

    def test_1001_sentinel_is_failure_never_truncated_success(self):
        _,_,expected,data,_=fixture('candidates');p=expected['profile']
        candidates=m.parse_candidates(data['candidates'],p)
        self.assertEqual(len(m.parse_recipes([data['recipes'][0]]*1000,p,candidates)),1000)
        result,_,ok=self.inspect(mutate=lambda d:d.__setitem__('recipes',[d['recipes'][0]]*1001))
        self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],4)
        self.assertEqual(result['step_observations']['recipes']['row_count'],1001)
        self.assertNotIn('recipes',result)

    def test_unknown_exit_bad_frame_and_final_source_drift_no_retry(self):
        for kwargs in (dict(broken=True),dict(drift=True),dict(frame='missing_done')):
            result,stream,ok=self.inspect(**kwargs)
            self.assertFalse(ok);self.assertFalse(result['inspection_complete']);self.assertTrue(result['observation_provisional'])
            self.assertEqual(result['console_sessions_started'],1);self.assertLessEqual(result['queries_dispatched'],5)
            self.assertTrue(stream.closed)

    def test_offline_lease_and_schema_evidence_bound_to_same_source(self):
        for mode in ('schema-only','candidates'):
            args,inputs,expected,_,_=fixture(mode)
            with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')), \
                 patch.object(m,'source_fingerprints',return_value={}):
                self.assertEqual(m.read_inputs(args),expected)
            mutations=[(args.root_lease,'mode','other'),(args.root_lease,'gateway_stopped',False),
                (args.root_lease,'source_commit','0'*40),(args.root_lease,'serial',int(m.SERIAL)),
                (args.offline_state,'retry',0),(args.offline_state,'epoch',271)]
            if mode=='candidates':mutations += [(args.schema_report,k,v) for k,v in (
                ('synthetic_events',True),('actual_sql',False),('status','failed'),('observation_provisional',True),
                ('source_commit','0'*40),('queries_dispatched',2),('source_sha256_end',{'drift':'x'}))]
            for path,key,value in mutations:
                changed=copy.deepcopy(inputs);changed[path][key]=value
                with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(changed[p],'synthetic')), \
                     patch.object(m,'source_fingerprints',return_value={}):
                    with self.subTest(mode=mode,key=key),self.assertRaises(ValueError):m.read_inputs(args)

    def test_valid_preflight_has_no_credentials_registry_network_or_output(self):
        for mode in ('schema-only','candidates'):
            args,inputs,_,_,_=fixture(mode)
            argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped',
                  '--output',str(ROOT/'var/t650-synthetic/report.json')]
            for key,value in vars(args).items():
                if value is not None:argv.extend(['--'+key.replace('_','-'),str(value)])
            with contextlib.ExitStack() as stack:
                for target,name in ((m.prior,'load_credentials'),(m.safe,'persistent_epoch'),
                                    (m.shared,'ConsoleStream'),(m.shared,'ReportWriter')):
                    stack.enter_context(patch.object(target,name,side_effect=AssertionError(name)))
                stack.enter_context(patch.object(m,'source_fingerprints',return_value={}))
                stack.enter_context(patch.object(m,'verify_source_commit',return_value=None))
                stack.enter_context(patch.object(m.prior,'no_symlink',side_effect=lambda p:p))
                stack.enter_context(patch.object(m.prior,'validate_output',return_value=ROOT/'var/t650-synthetic/report.json'))
                stack.enter_context(patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')))
                output=stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                self.assertEqual(m.main(argv),0)
                self.assertEqual(json.loads(output.getvalue())['status'],'preflight_passed')

    def test_frame_parser_preserves_numeric_null_and_rejects_text(self):
        namespace={'re':__import__('re'),'ControlledFailure':ValueError}
        exec('def parse(output):\n'+m.accepted.FRAME_BODY+'\n    return result_frame,rows',namespace)
        parse=namespace['parse']
        self.assertEqual(parse('LRMM_ROWS_BEGIN\n1\tNULL\t4294967295\nLRMM_QUERY_DONE:0\n'),
                         ('complete',[[1,None,4294967295]]))
        with self.assertRaises(ValueError):parse('LRMM_ROWS_BEGIN\n1\tsecret\nLRMM_QUERY_DONE:0\n')
        self.assertEqual(parse('LRMM_QUERY_DONE:0\n')[0],'missing_begin')

    def test_help_digest_and_import_closure_are_offline(self):
        with patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')), \
             patch.object(m.safe,'persistent_epoch',side_effect=AssertionError('registry')), \
             patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('network')), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(['--print-source-digest']),0)
            self.assertEqual(m.main(['--preflight-only']),1)
            with self.assertRaises(SystemExit) as stopped:m.argument_parser().parse_args(['--help'])
            self.assertEqual(stopped.exception.code,0)
        # A fresh interpreter measures this tool's closure even when the default
        # suite has already imported unrelated drivers in this process.
        script = """import json,sys
from pathlib import Path
sys.path.insert(0,'tools')
import check_synthesis_configuration as m
root=Path.cwd()
paths={Path(x.__file__).resolve().relative_to(root).as_posix()
       for x in tuple(sys.modules.values()) if getattr(x,'__file__',None)
       and Path(x.__file__).resolve().is_relative_to(root)}
print(json.dumps(sorted(paths-set(m.SOURCE_NAMES))))
"""
        result=subprocess.run([sys.executable,'-B','-c',script],cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout),[])



if __name__=='__main__':unittest.main()
