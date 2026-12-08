"""T657 synthetic offline SQL/console fixtures; no actual database execution."""
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_synthesis_core_spawns as m
from test_synthesis_configuration import fixture as old_fixture, Stream


def fixture():
    args,inputs,_,_,_=old_fixture()
    for key in ('mode','schema_report','schema_report_sha256'):delattr(args,key)
    inputs[args.root_lease].update(purpose='T657 synthetic')
    columns=[[tag,i+1,7,0,1] for i,tag in enumerate(m.TAGS)]
    data=dict(tables=[[1,1],[2,1]],columns=columns,tables_after=[[1,1],[2,1]],
        mobs=[[8,21,57,2,100,0,0,0,111,-1,0,-1,5,999,130,None,None,999,3,1]],
        zones=[[-1,-1],[0,0],[57,1],[111,7],[130,None]])
    return args,inputs,dict(terminal=inputs[args.offline_state],lease=inputs[args.root_lease]),data


class Tests(unittest.TestCase):
    def inspect(self,mutate=None,broken=False,drift=None,frame='complete'):
        args,_,expected,data=fixture()
        if mutate:mutate(data)
        stream=Stream(data,m.QUERY_PLAN,broken,frame)
        result=dict(inspection_complete=False,observation_provisional=True)
        credentials={'synthetic':'never actual'}
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'verify_source_commit',None),(m,'read_inputs',expected),
                (m.safe,'persistent_epoch',{'epoch_high_water':270}),(m.prior,'load_credentials',credentials),
                (m.shared,'ConsoleStream',stream)):
                stack.enter_context(patch.object(target,name,return_value=value))
            source=stack.enter_context(patch.object(m,'source_fingerprints',return_value={}))
            if drift: source.side_effect=[{}]*6+[{'drift':True}]
            try:m.inspect_configuration(result,args,{},expected)
            except (ValueError,KeyError):return result,stream,False,credentials
        return result,stream,True,credentials

    def test_fixed_scope_and_metadata_names(self):
        self.assertEqual(len(m.QUERY_PLAN),5)
        self.assertEqual(len(m.TAGS),22)
        for _,sql in m.QUERY_PLAN:
            self.assertTrue(sql.startswith('SELECT '));self.assertEqual(sql.count(';'),1)
            self.assertIn(' LIMIT ',sql);self.assertNotIn('SELECT *',sql)
            self.assertNotRegex(sql.lower(),r'\b(update|insert|delete|replace|account|u_hero|u_hench|core_rate)\b')
        self.assertIn('LIMIT 65;',m.MOB_QUERY);self.assertIn('LIMIT 385;',m.ZONE_QUERY)
        self.assertIn('IN (21,29,77,101,195,213,249,258,272)',m.MOB_QUERY)
        proof=json.loads((ROOT/'docs/evidence/t655-root-verification-01.json').read_text())
        actual={r[k] for r in proof['recipes'] for k in ('main','sub')}-{208,278,327,341}
        self.assertEqual(set(m.RESOURCES),actual)
        self.assertEqual(len(m.accepted.QUERY_PLAN),8)

    def test_selected_metadata_unknown_duplicate_missing_types_stop_before_data(self):
        for mutate in (lambda d:d['tables'].pop(),lambda d:d['tables'].append([1,1]),
            lambda d:d['tables'][0].__setitem__(1,0),lambda d:d['columns'].pop(),
            lambda d:d['columns'].append(d['columns'][0]),lambda d:d['columns'][0].__setitem__(2,0),
            lambda d:d['columns'][0].__setitem__(3,1),lambda d:d['columns'][0].__setitem__(4,True),
            lambda d:d['columns'][1].__setitem__(1,1)):
            result,stream,ok,_=self.inspect(mutate)
            self.assertFalse(ok);self.assertLessEqual(result['queries_dispatched'],2)
            self.assertNotIn('mobs',result);self.assertIn('STOP\n',stream.sent)
        _,_,_,d=fixture()
        for dtype in (*m.synthesis.BITS,*m.synthesis.TEXT_TYPES):
            columns=copy.deepcopy(d['columns']);columns[0][2]=dtype
            self.assertEqual(m.parse_columns(columns)[0]['data_type'],dtype)

    def test_groups_zero_negative_unknown_and_disabled_preserved(self):
        result,stream,ok,credentials=self.inspect()
        self.assertTrue(ok);self.assertEqual(credentials,{})
        self.assertEqual(result['queries_dispatched'],5);self.assertEqual(result['console_sessions_started'],1)
        self.assertTrue(stream.closed)
        self.assertEqual(stream.sent,['CONTINUE '+str(i)+'\n' for i in range(5) for _ in range(2)])
        cfg=result['configuration'];groups=cfg['candidate_groups']
        self.assertEqual(len(groups),6)
        self.assertEqual([(g['map'],g['layer'],g['appear_rate'],g['mob_able']) for g in groups],
            [(57,2,100,1),(0,0,0,0),(111,-1,0,7),(-1,5,999,-1),(130,None,None,None),(999,3,1,None)])
        self.assertEqual(cfg['missing_zone_rows'],[999])
        self.assertEqual(cfg['unknown_group_fields'],[dict(mob_idx=8,group=4,fields=['layer','appear_rate'])])
        self.assertNotIn(21,cfg['resources_without_mob_rows'])
        self.assertFalse(cfg['runtime_spawns_verified']);self.assertFalse(cfg['core_drop_probability_verified'])

    def test_no_mobs_missing_zones_and_null_references_are_not_invented(self):
        result,_,ok,_=self.inspect(lambda d:d.update(mobs=[],zones=[]))
        self.assertTrue(ok);self.assertEqual(result['configuration']['candidate_groups'],[])
        self.assertEqual(result['configuration']['resources_without_mob_rows'],list(m.RESOURCES))
        result,_,ok,_=self.inspect(lambda d:d.update(zones=[]))
        self.assertTrue(ok);self.assertEqual(result['configuration']['missing_zone_rows'],[-1,0,57,111,130,999])
        result,_,ok,_=self.inspect(lambda d:(d['mobs'][0].__setitem__(2,None),d['zones'].pop(2)))
        self.assertTrue(ok);self.assertIsNone(result['configuration']['candidate_groups'][0]['map'])

    def test_bounds_duplicates_unrelated_and_malformed_rows_refused_with_original_rows(self):
        mutations=[lambda d:d['mobs'].append(d['mobs'][0]),lambda d:d['mobs'][0].__setitem__(0,None),
            lambda d:d['mobs'][0].__setitem__(1,208),lambda d:d['mobs'][0].__setitem__(3,True),
            lambda d:d['zones'].append([1000,1]),lambda d:d['zones'].insert(0,[-1,1]),
            lambda d:d['zones'][0].__setitem__(0,None),lambda d:d['tables_after'][0].__setitem__(1,0)]
        for mutate in mutations:
            result,stream,ok,_=self.inspect(mutate)
            self.assertFalse(ok);self.assertTrue(result['observation_provisional']);self.assertIn('STOP\n',stream.sent)
        _,_,_,d=fixture()
        for count in (64,65):
            rows=[[i,*d['mobs'][0][1:]] for i in range(count)]
            if count==64:self.assertEqual(len(m.parse_mobs(rows)),64)
            else:
                result,_,ok,_=self.inspect(lambda d:d.update(mobs=rows))
                self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],3)
                self.assertEqual(result['step_observations']['mobs']['rows'],rows)
        rows=[[i,1] for i in range(385)]
        result,_,ok,_=self.inspect(lambda d:d.update(zones=rows))
        self.assertFalse(ok);self.assertEqual(result['step_observations']['zones']['rows'],rows)

    def test_strict_decimal_sql_semantics_and_filters(self):
        db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        db.create_function('regexp',2,lambda p,v:None if v is None else int(re.search(p,str(v)) is not None))
        db.create_function('octet_length',1,lambda v:None if v is None else len(str(v).encode()))
        db.create_function('leftpart',2,lambda v,n:None if v is None else str(v)[:n])
        adapt=lambda q:re.sub(r'\bBINARY\s+','',q).replace('`S_Data`.','').replace('LEFT(','leftpart(')
        expression=adapt(m.decimal_projection('value'))
        for value,wanted in [('0',0),('-1',-1),('00021',21),('-0001',-1),('4294967296',4294967296),
            ('-9223372036854775808',-9223372036854775808),('18446744073709551616',None),
            ('-9223372036854775809',None),('000000000000000000001',None),('',None),(None,None),
            ('21junk',None),(' 21',None),('21 ',None),('+21',None),('1e2',None),('1.0',None),
            ('21\n',None),('１２３',None),('1\x00',None),('-',None),('--1',None)]:
            with self.subTest(value=value):
                self.assertEqual(db.execute('SELECT '+expression+' FROM (SELECT ? AS value)',[value]).fetchone()[0],wanted)
        # SQLite cannot represent unsigned64 exactly; do not pretend this adapter
        # verifies MySQL numeric representation. Host preserves the full frame domain.
        _,_,_,d=fixture()
        full=copy.deepcopy(d['mobs']);full[0][4]=2**64-1
        self.assertEqual(m.parse_mobs(full)[0]['groups'][0]['appear_rate'],2**64-1)
        for table,names in m.FIELDS.items():
            db.execute('CREATE TABLE '+table+'('+','.join('`'+n+'` TEXT' for n in names)+')')
        insert='INSERT INTO s_mob VALUES ('+','.join('?' for _ in range(20))+')'
        db.executemany(insert,[[None if v is None else str(v) for v in r] for r in d['mobs']])
        db.executemany('INSERT INTO s_zone VALUES (?,?)',[[str(v) if v is not None else None for v in r] for r in d['zones']])
        for sql,wanted in ((m.MOB_QUERY,d['mobs']),(m.ZONE_QUERY,d['zones'])):
            self.assertEqual([list(r) for r in db.execute(adapt(sql))],wanted)
        for resource in ('21junk','+21',' 21','２１'):
            row=copy.deepcopy(d['mobs'][0]);row[0]=9;row[1]=resource;db.execute(insert,row)
        self.assertEqual([list(r) for r in db.execute(adapt(m.MOB_QUERY))],d['mobs'])
        db.execute("INSERT INTO s_zone VALUES ('57junk','1')")
        self.assertEqual([list(r) for r in db.execute(adapt(m.ZONE_QUERY))],d['zones'])

    def test_unknown_exit_bad_frame_and_final_drift_remain_provisional(self):
        for kwargs in (dict(broken=True),dict(drift=True),dict(frame='missing_done')):
            result,stream,ok,credentials=self.inspect(**kwargs)
            self.assertFalse(ok);self.assertFalse(result['inspection_complete'])
            self.assertTrue(result['observation_provisional']);self.assertEqual(credentials,{})
            self.assertEqual(result['console_sessions_started'],1);self.assertTrue(stream.closed)

    def test_exact_offline270_and_root_lease(self):
        args,inputs,expected,_=fixture()
        with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')):
            self.assertEqual(m.read_inputs(args),expected)
        for path,key,value in [(args.offline_state,'epoch',271),(args.offline_state,'retry',0),
            (args.offline_state,'ready',True),(args.offline_state,'bridge_ms',float('nan')),
            (args.root_lease,'purpose','T655'),(args.root_lease,'source_commit','0'*40),
            (args.root_lease,'serial',int(m.SERIAL)),(args.root_lease,'gateway_stopped',False)]:
            changed=copy.deepcopy(inputs);changed[path][key]=value
            with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(changed[p],'synthetic')):
                with self.subTest(key=key),self.assertRaises(ValueError):m.read_inputs(args)

    def test_preflight_and_cli_refusals_have_no_external_effects(self):
        args,inputs,_,_=fixture()
        argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped',
            '--output',str(ROOT/'var/t657-synthetic/report.json')]
        for key,value in vars(args).items():argv+=['--'+key.replace('_','-'),str(value)]
        with contextlib.ExitStack() as stack:
            for target,name in ((m.prior,'load_credentials'),(m.safe,'persistent_epoch'),
                (m.shared,'ConsoleStream'),(m.shared,'ReportWriter')):
                stack.enter_context(patch.object(target,name,side_effect=AssertionError(name)))
            stack.enter_context(patch.object(m,'source_fingerprints',return_value={}))
            stack.enter_context(patch.object(m,'verify_source_commit',return_value=None))
            stack.enter_context(patch.object(m.prior,'no_symlink',side_effect=lambda p:p))
            stack.enter_context(patch.object(m.prior,'validate_output',return_value=ROOT/'var/t657-synthetic/report.json'))
            stack.enter_context(patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')))
            out=stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            self.assertEqual(m.main(argv),0)
            self.assertEqual(json.loads(out.getvalue())['maximum_queries'],5)
            for bad in ([],['--query','SELECT 1'],['--resource','21'],['--print-source-digest','--offline-epoch','0'],
                ['--read-only','--read-only'],['--execute-fixed-queries']):self.assertEqual(m.main(bad),1)

    def test_real_source_inventory_and_import_closure(self):
        sources=m.source_fingerprints();self.assertEqual(set(sources),set(m.SOURCE_NAMES))
        script="""import json,sys
from pathlib import Path
sys.path.insert(0,'tools')
import check_synthesis_core_spawns as m
root=Path.cwd()
paths={Path(x.__file__).resolve().relative_to(root).as_posix() for x in tuple(sys.modules.values())
       if getattr(x,'__file__',None) and Path(x.__file__).resolve().is_relative_to(root)}
print(json.dumps(sorted(paths-set(m.SOURCE_NAMES))))
"""
        result=subprocess.run([sys.executable,'-B','-c',script],cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(json.loads(result.stdout),[])


if __name__=='__main__':unittest.main()
