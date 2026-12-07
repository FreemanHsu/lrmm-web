"""T228 offline tests: all HTTP, credentials, SSH and console paths are mocked."""
import contextlib
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_starter_manifest as probe
sys.path.pop(0)


def schema(table):
    names = probe.ITEM_COLUMNS if table == 'item' else probe.MONSTER_COLUMNS
    # String DDL and nullable columns are deliberately valid fixture metadata.
    return [[str(i), name, 'varchar', 'YES', ''] for i, name in enumerate(names, 1)]


def items():
    return [[str(idx), '1', '100', '0', '0'] for idx in reversed(probe.ITEM_IDS)]


def monsters():
    return [[str(idx), '1', '0', '62', '50', '0', '0'] for idx in reversed(probe.MONSTER_IDS)]


def responses():
    result = [dict(status='ok', read_only=True, console_logged_out=True,
                   fingerprints=[dict(path=p, sha256=probe.ZONE_SHA) for p in probe.IMAGE_PATHS])]
    for rows in (schema('item'), schema('monster'), items(), monsters()):
        result.append(dict(status='ok', read_only=True, console_logged_out=True, tabular_rows=rows))
    return result


class ValidationTests(unittest.TestCase):
    def test_fixed_archive_and_queries(self):
        probe.validate_archive()
        queries = probe.fixed_queries()
        self.assertEqual(set(queries), {'item_schema','monster_schema','item_rows','monster_rows'})
        for query in queries.values():
            self.assertEqual(query.count(';'), 1)
            self.assertTrue(query.startswith('SELECT '))
            self.assertNotIn('*', query)
            self.assertNotIn('DEFAULT', query)
        self.assertEqual(queries['item_rows'], 'SELECT idx,type,maxCnt,duration,duration_type FROM S_Data.s_item WHERE idx IN (5904,5905,5906,5907,5908,5909,5910,8115,8326,8423,8593) ORDER BY idx;')
        self.assertEqual(queries['monster_rows'], 'SELECT type,start_base_level,restrict_type,sp,sexratio,duration,duration_type FROM S_Data.s_monster WHERE type IN (208,278,327,341) ORDER BY type;')

    def test_string_nullable_ddl_is_accepted_without_inventing_integer_constraints(self):
        for table in ('item', 'monster'):
            for dtype in ('varchar','text','int','decimal','char'):
                rows = schema(table)
                rows[0][2] = dtype
                got = probe.validate_schema(rows, table)
                self.assertEqual(got[0]['data_type'], dtype)
                self.assertEqual(got[0]['nullable'], 'YES')
                self.assertEqual(len(got), 50 if table == 'item' else 31)

    def test_schema_missing_extra_reordered_or_mutated_rejected(self):
        for table in ('item', 'monster'):
            original = schema(table)
            bad = [None, original[:-1], original + original[:1], list(reversed(original))]
            for index, value in ((0,'0'), (1,'other'), (2,'SECRET\n'), (3,'UNKNOWN'), (4,'SECRET')):
                rows = copy.deepcopy(original)
                rows[0][index] = value
                bad.append(rows)
            rows = copy.deepcopy(original)
            rows[0] += ['default secret']
            bad.append(rows)
            for rows in bad:
                with self.subTest(table=table, rows=rows), self.assertRaises(probe.ManifestValidationError):
                    probe.validate_schema(rows, table)

    def test_numeric_order_is_local_and_raw_input_unchanged(self):
        for table, rows, ids in (('item', items(), probe.ITEM_IDS), ('monster', monsters(), probe.MONSTER_IDS)):
            before = copy.deepcopy(rows)
            key = 'idx' if table == 'item' else 'type'
            got = probe.validate_rows(rows, table)
            self.assertEqual([row[key] for row in got], list(ids))
            self.assertEqual(got, probe.validate_rows(list(reversed(rows)), table))
            self.assertEqual(rows, before)
            rows[0][0] = '000' + rows[0][0]
            self.assertEqual(got, probe.validate_rows(rows, table))

    def test_all_fields_strict_decimal_and_widths(self):
        for table, factory, bounds in (('item',items,(65535,255,65535,65535,255)),
                                       ('monster',monsters,(2047,65535,255,255,255,65535,255))):
            for column, maximum in enumerate(bounds):
                for value in (None, True, 1, 1.0, '', 'NULL', '-1', '+1', ' 1', '1 ', '1.0',
                              '1e0', '１', '1x', str(maximum+1), '0'*11):
                    rows = factory()
                    rows[0][column] = value
                    with self.subTest(table=table, column=column, value=value), self.assertRaises(ValueError):
                        probe.validate_rows(rows, table)
                if column:
                    for value in ('0', str(maximum)):
                        rows = factory()
                        rows[0][column] = value
                        probe.validate_rows(rows, table)

    def test_exact_id_sets_and_row_shapes(self):
        for table, factory in (('item',items), ('monster',monsters)):
            original = factory()
            bad = [None, {}, original[:-1], original + original[:1]]
            for row in (original[1], ['0']+original[0][1:], original[0][:-1], original[0]+['0']):
                rows = copy.deepcopy(original)
                rows[0] = row
                bad.append(rows)
            for rows in bad:
                with self.assertRaises(ValueError): probe.validate_rows(rows, table)
        with self.assertRaises(ValueError): probe.validate_rows([], 'arbitrary')
        with self.assertRaises(ValueError): probe.validate_schema([], 'arbitrary')

    def derive(self, item_rows=None, monster_rows=None):
        return probe.derive_manifest(probe.validate_rows(items() if item_rows is None else item_rows, 'item'),
                                     probe.validate_rows(monsters() if monster_rows is None else monster_rows, 'monster'))

    def test_capacity_branches_and_duplicate_calls_preserved(self):
        for capacity, expected in ((0,1),(1,0),(98,0),(99,99),(65535,99)):
            rows = items()
            next(row for row in rows if row[0] == '8593')[2] = str(capacity)
            derived = self.derive(rows)
            self.assertEqual(derived['positive_item_calls'][1]['capacity_supported_quantity'], expected)
            self.assertEqual(len(derived['positive_item_calls']), 12)
            self.assertEqual(derived['capacity_supported_totals']['5908'], 2)
            self.assertEqual(derived['capacity_supported_totals']['5909'], 2)
            self.assertEqual(derived['negative_item_call']['requested'], -999)
            self.assertEqual(derived['pet_call_resources'], [208,208,208,341,327,278])
            self.assertFalse(derived['full_claim_verified'])
            self.assertFalse(derived['runtime_verified'])
            self.assertFalse(derived['random_outcomes_verified'])

    def test_sp_candidates_not_sp_count_or_default_and_levels_not_random(self):
        for sp, expected in ((2,[1]), (32,[5]), (42,[1,3,5]), (255,[1,2,3,4,5])):
            rows = monsters()
            rows[0][3] = str(sp)
            row = next(p for p in self.derive(monster_rows=rows)['monster_configuration'] if p['type']==341)
            self.assertEqual(row['sp_candidates'], expected)
            self.assertEqual(row['sp_candidate_count'], len(expected))
            self.assertEqual(row['initial_current_level_parameter'], 1)
            self.assertEqual(row['maximum_level_parameter'], 26)
        rows[0][2] = '16'
        self.assertEqual(self.derive(monster_rows=rows)['monster_configuration'][-1]['maximum_level_parameter'], 1)
        for sp in (0,1,64,128,193):
            rows[0][3] = str(sp)
            with self.assertRaises(probe.ManifestValidationError) as error: self.derive(monster_rows=rows)
            self.assertEqual(error.exception.reason, 'empty_sp_candidates')

    def test_level_overflow_is_explicit_even_if_restrict_would_override(self):
        rows = monsters()
        rows[0][1] = '65510'
        self.assertEqual(self.derive(monster_rows=rows)['monster_configuration'][-1]['maximum_level_parameter'], 65535)
        for restrict in ('0', '16'):
            rows[0][1:3] = ['65511', restrict]
            with self.assertRaises(probe.ManifestValidationError) as error: self.derive(monster_rows=rows)
            self.assertEqual(error.exception.reason, 'level_parameter_overflow')


class InspectionTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.sources = {'safe.py': '0'*64}
        self.hashes = self.stack.enter_context(patch.object(probe,'source_fingerprints',return_value=self.sources))
        self.state = self.stack.enter_context(patch.object(probe,'offline_state',side_effect=probe.expected_offline))
        self.archive = self.stack.enter_context(patch.object(probe,'validate_archive'))
        self.credentials = dict(system_user='SECRET', system_password='SECRET', db_user='SECRET', db_password='SECRET')
        self.load = self.stack.enter_context(patch.object(probe,'load_credentials',return_value=self.credentials))
        self.console = self.stack.enter_context(patch.object(probe,'run_console',side_effect=responses()))
        self.stack.enter_context(patch('socket.socket',side_effect=AssertionError('No real socket')))
        self.stack.enter_context(patch('subprocess.run',side_effect=AssertionError('No real process')))
        self.result = dict(status='running', images_match_reference=False, console_logged_out=False)

    def inspect(self): probe.inspect(self.result,self.sources,Path('unused'))

    def no_claims(self):
        self.assertFalse(self.result['images_match_reference'])
        for key in ('items','monsters','schemas','images','raw_decimal_rows','configuration_derivation','console_reads'):
            self.assertNotIn(key,self.result)
        self.assertNotIn('SECRET',json.dumps(self.result))

    def test_five_fixed_reads_schemas_before_data_and_no_partial_claims(self):
        self.inspect()
        self.assertEqual([c.args[1] for c in self.console.call_args_list], ['images',*probe.fixed_queries()])
        self.assertEqual(self.state.call_count,12)
        self.assertEqual(self.hashes.call_count,27)
        self.assertEqual(self.result['status'],'configuration_observed')
        self.assertEqual(len(self.result['items']),11)
        self.assertEqual(len(self.result['monsters']),4)
        self.assertEqual([r['idx'] for r in self.result['items']],list(probe.ITEM_IDS))
        self.assertEqual([int(r[0]) for r in self.result['raw_decimal_rows']['item']],list(probe.ITEM_IDS))
        self.assertEqual(set(self.result['items'][0]),set(probe.ITEM_FIELDS))
        self.assertEqual(set(self.result['monsters'][0]),set(probe.MONSTER_FIELDS))
        self.assertEqual(self.result['configuration_sha256'],probe.source_digest(dict(items=self.result['items'],monsters=self.result['monsters'])))
        self.assertEqual(self.credentials,{})
        self.assertNotIn('SECRET',json.dumps(self.result))
        self.assertNotIn('/root/',json.dumps(self.result))

    def test_every_offline_sample_and_source_guard_fails_closed(self):
        for index in range(12):
            states = [probe.expected_offline() for _ in range(12)]
            states[index]['epoch'] = 6
            self.state.side_effect = states
            self.console.side_effect = responses()
            with self.subTest(sample=index), self.assertRaises(ValueError): self.inspect()
            self.no_claims()
        self.state.side_effect = probe.expected_offline
        for index in range(27):
            self.hashes.side_effect = [self.sources]*index + [{'changed':'SECRET'}]
            self.console.side_effect = responses()
            with self.subTest(source_guard=index), self.assertRaises(ValueError): self.inspect()
            self.no_claims()

    def test_offline_identity_and_archive_required_before_credentials(self):
        for mutation in ({'retry':1},{'ready':True},{'connected':True},{'phase':'online'},
                         {'epoch':True},{'transport':{'last_close':{'epoch':4,'complete':False,'roles':[]}}}):
            self.state.side_effect = None
            self.state.return_value = dict(probe.expected_offline(),**mutation)
            with self.assertRaises(ValueError): self.inspect()
        self.state.side_effect = probe.expected_offline
        self.archive.side_effect = ValueError('SECRET')
        with self.assertRaises(ValueError): self.inspect()
        self.load.assert_not_called()
        self.console.assert_not_called()

    def test_each_schema_and_data_failure_stops_and_publishes_no_rows(self):
        for index in range(1,5):
            values = responses()
            values[index]['tabular_rows'] = values[index]['tabular_rows'][:-1]
            self.console.reset_mock()
            self.console.side_effect = values
            with self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count,index+1)
            self.no_claims()
        values = responses()
        values[-1]['tabular_rows'][0][3] = '0'
        self.console.side_effect = values
        with self.assertRaises(ValueError): self.inspect()
        self.assertEqual(self.result['configuration_diagnostic'],'empty_sp_candidates')
        self.no_claims()

    def test_images_exact_and_first(self):
        base = responses()[0]['fingerprints']
        for bad in (base[:-1],base+[base[0]],[base[0]]*3,
                    [dict(path=p,sha256='0'*64) for p in probe.IMAGE_PATHS]):
            values = responses()
            values[0]['fingerprints'] = bad
            self.console.reset_mock()
            self.console.side_effect = values
            with self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count,1)
            self.no_claims()

    def test_logout_metadata_errors_and_exception_are_redacted_no_retry(self):
        for change in ({'console_logged_out':False},{'read_only':1},{'status':'failed'},
                       {'extra':'SECRET'},{'failure_stage':'SECRET'}):
            values = responses()
            values[0].update(change)
            self.console.reset_mock()
            self.console.side_effect = values
            with self.assertRaises(ValueError): self.inspect()
            self.assertEqual(self.console.call_count,1)
            self.no_claims()
        self.console.side_effect = subprocess.TimeoutExpired('SECRET',50)
        with self.assertRaises(subprocess.TimeoutExpired): self.inspect()
        self.assertEqual(self.credentials,{})
        self.no_claims()

    def args(self,out):
        return ['--exclusive-root-lease','--read-only','--gateway-pid','42453',
                '--loaded-source-commit','c4aaff5','--source-commit','54154c3',
                '--source-digest',probe.source_digest(self.sources),'--setup-doc','unused','--output',str(out)]

    def test_cli_rejects_arbitrary_missing_mixed_duplicate_and_stale_controls(self):
        cases = [[],['--query','SECRET'],['--operation','item_rows'],['--print-source-digest','--read-only'],
                 ['--print-source-digest','--print-source-digest'],['--read-o'],['--gateway-pid','SECRET']]
        for name,value in (('--gateway-pid','39791'),('--loaded-source-commit','54154c3'),
                           ('--source-digest','0'*64),('--source-commit','SECRET')):
            args = self.args(ROOT/'var/t228-test-no-write.json')
            args[args.index(name)+1] = value
            cases.append(args)
        for args in cases:
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(probe.main(args),1)
            self.assertNotIn('SECRET',out.getvalue()+err.getvalue())
        self.load.assert_not_called()
        self.console.assert_not_called()

    def test_cli_success_and_failure_keep_observation_boundaries(self):
        for fail in (False,True):
            with tempfile.TemporaryDirectory() as directory:
                out = Path(directory)/'report.json'
                self.console.side_effect = RuntimeError('SECRET failure') if fail else responses()
                with patch.object(probe,'validate_output',return_value=out), contextlib.redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(probe.main(self.args(out)),int(fail))
                report = json.loads(out.read_text())
                self.assertEqual(report['status'],'failed' if fail else 'configuration_observed')
                for field in ('game_actions','loaded_configuration_verified','full_claim_verified',
                              'random_outcomes_verified','service_enabled','lock_acquired'):
                    self.assertIs(report[field],False)
                self.assertNotIn('SECRET',out.read_text()+stdout.getvalue())
                if fail:
                    self.assertFalse(report['console_logged_out'])
                    self.assertNotIn('items',report)

    def test_digest_mode_offline_and_output_constraints(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(probe.main(['--print-source-digest']),0)
        self.assertEqual(out.getvalue().strip(),probe.source_digest(self.sources))
        self.state.assert_not_called()
        self.load.assert_not_called()
        self.console.assert_not_called()
        for path in (ROOT/'docs/wrong.json',ROOT/'var/wrong.txt',Path(__file__)):
            with self.assertRaises(ValueError): probe.validate_output(path)
        with tempfile.TemporaryDirectory() as directory:
            link = Path(directory)/'link'
            link.symlink_to(ROOT/'var',target_is_directory=True)
            with self.assertRaises(ValueError): probe.validate_output(link/'new.json')

    def test_final_publication_interruption_removes_partial_claims(self):
        def interrupted(result, *unused):
            result.update(images_match_reference=True, items=[{'idx': 5904}],
                          configuration_derivation={'state': 'configuration_derived'})
            raise TimeoutError('SECRET')
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)/'report.json'
            with patch.object(probe,'inspect',side_effect=interrupted), \
                    patch.object(probe,'validate_output',return_value=out), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(probe.main(self.args(out)),1)
            report = json.loads(out.read_text())
            self.assertEqual(report['status'],'failed')
            self.assertFalse(report['images_match_reference'])
            self.assertNotIn('items',report)
            self.assertNotIn('configuration_derivation',report)
            self.assertNotIn('SECRET',out.read_text())


class FakeSocket:
    def __init__(self,chunks): self.chunks,self.sent,self.closed = iter(chunks),[],False
    def settimeout(self,timeout): pass
    def connect(self,path): self.path = path
    def sendall(self,value): self.sent.append(value.decode())
    def recv(self,size):
        value = next(self.chunks,b'')
        if isinstance(value,Exception): raise value
        return value
    def close(self): self.closed = True


class AdapterTests(unittest.TestCase):
    def run_remote(self,chunks,operation='item_rows'):
        fake = FakeSocket(chunks)
        payload = dict(operation=operation,system_user='root',system_password='SECRET_SYS',
                       db_user='safe_user',db_password='SECRET_DB')
        with patch('socket.socket',return_value=fake), patch('time.sleep'), contextlib.redirect_stdout(io.StringIO()) as out:
            probe.remote_main(payload)
        self.assertTrue(fake.closed)
        self.assertEqual(payload,{})
        self.assertNotIn('SECRET',out.getvalue())
        return fake,json.loads(out.getvalue())

    def reply(self,rows=None,text=None,code=0):
        if text is None: text = '\r\n'.join('\t'.join(row) for row in (items() if rows is None else rows))+'\r\n'
        return ('echo command\r\nT228_BEGIN\r\n'+text+'\r\nT228_DONE:'+str(code)+'\r\n[root@test ~]# ').encode()

    def test_fixed_queries_login_logout_and_original_decimal_strings(self):
        for operation,rows in (('item_schema',schema('item')),('monster_schema',schema('monster')),
                               ('item_rows',items()),('monster_rows',monsters())):
            fake,result = self.run_remote([b'host login: ',b'Password:',b'[root@test ~]# ',
                                          self.reply(rows),b'host login: '],operation)
            self.assertEqual(result['tabular_rows'],rows)
            self.assertTrue(result['console_logged_out'])
            self.assertEqual(fake.sent[-1],'exit\n')
            # shlex quotes are intentional in metadata SQL.
            self.assertIn('mysql',fake.sent[3])
            self.assertNotIn('SECRET',fake.sent[3])
            self.assertIn('unset LRMM_T228_PASSWORD',fake.sent[3])
            if operation.endswith('_rows'): self.assertIn(probe.fixed_queries()[operation],fake.sent[3])

    def test_fixed_images_no_discovery(self):
        text = '\r\n'.join(probe.ZONE_SHA+'  '+p for p in probe.IMAGE_PATHS)
        fake,result = self.run_remote([b'[root@test ~]# ',self.reply(text=text),b'host login: '],'images')
        self.assertEqual(len(result['fingerprints']),3)
        for p in probe.IMAGE_PATHS: self.assertIn(p,fake.sent[1])
        self.assertNotIn('pidof',fake.sent[1])
        self.assertNotIn('mysql',fake.sent[1])

    def test_malformed_null_extra_missing_warning_and_failure_are_not_dropped(self):
        texts = ['','WARNING SECRET','\r\n'.join('\t'.join(row) for row in items())+'\r\n\r\n']
        for value in ('NULL','-1','+1','1.0',' 1','1x','SECRET'):
            rows = items()
            rows[0][2] = value
            texts.append('\r\n'.join('\t'.join(row) for row in rows))
        for rows in (items()[:-1],items()+items()[:1],[row[:-1] for row in items()]):
            texts.append('\r\n'.join('\t'.join(row) for row in rows))
        for text in texts:
            fake,result = self.run_remote([b'[root@test ~]# ',self.reply(text=text),b'host login: '])
            self.assertEqual(result['status'],'failed')
            self.assertTrue(result['console_logged_out'])
            self.assertNotIn('tabular_rows',result)
            self.assertEqual(fake.sent[-1],'exit\n')
        _,result = self.run_remote([b'[root@test ~]# ',self.reply(text='SECRET error',code=1),b'host login: '])
        self.assertEqual(result['status'],'failed')

    def test_unknown_prompts_never_blind_exit_or_send_later_credentials(self):
        for chunks in ([b'unknown',b''],[b'host login: ',b'unknown',b''],
                       [b'host login: ',b'Password:',b'denied',b''],[b'[root@test ~]# ',b'',b'']):
            fake,result = self.run_remote(chunks)
            self.assertNotIn('exit\n',fake.sent)
            self.assertFalse(result['console_logged_out'])
            self.assertEqual(result['status'],'failed')

    def test_read_failure_requires_confirmed_shell_for_cleanup_and_logout_failure_drops_rows(self):
        fake,result = self.run_remote([b'[root@test ~]# ',OSError('SECRET'),b'[root@test ~]# ',b'host login: '])
        self.assertEqual(fake.sent[-1],'exit\n')
        self.assertTrue(result['console_logged_out'])
        self.assertEqual(result['status'],'failed')
        _,result = self.run_remote([b'[root@test ~]# ',self.reply(),b''])
        self.assertFalse(result['console_logged_out'])
        self.assertNotIn('tabular_rows',result)

    def test_bounded_output_and_timeout_no_unknown_cleanup(self):
        fake,result = self.run_remote([b'[root@test ~]# ',b'X'*65537,b''])
        self.assertFalse(result['console_logged_out'])
        self.assertNotIn('exit\n',fake.sent)
        with patch('time.monotonic',side_effect=[0,9]):
            fake,result = self.run_remote([])
        self.assertFalse(result['console_logged_out'])
        self.assertNotIn('exit\n',fake.sent)

    def test_wrapper_finite_mode_stdin_secrets_compile_and_transport_bounds(self):
        credentials = dict(system_user='root',system_password='SECRET',db_user='user',db_password='SECRET')
        process = types.SimpleNamespace(returncode=0,stdout=json.dumps(responses()[0]))
        with patch.object(probe.subprocess,'run',return_value=process) as run:
            self.assertEqual(probe.run_console(credentials,'images'),responses()[0])
        self.assertEqual(run.call_args.args[0],['ssh','-o','BatchMode=yes','mini','python3','-'])
        self.assertNotIn('SECRET',str(run.call_args.args[0]))
        self.assertEqual(run.call_args.kwargs['timeout'],50)
        compile(run.call_args.kwargs['input'],'<mock remote>','exec')
        for operation in ('SELECT * FROM secret;', 'configuration', 's_hench'):
            with patch.object(probe.subprocess,'run') as run, self.assertRaises(ValueError):
                probe.run_console(credentials,operation)
            run.assert_not_called()
        for change in ({'system_user':'root\ncommand'},{'db_password':''},{'extra':'SECRET'},{'db_user':None}):
            with patch.object(probe.subprocess,'run') as run, self.assertRaises(ValueError):
                probe.run_console(dict(credentials,**change),'images')
            run.assert_not_called()
        for process in (types.SimpleNamespace(returncode=1,stdout='SECRET'),
                        types.SimpleNamespace(returncode=0,stdout='X'*65537)):
            with patch.object(probe.subprocess,'run',return_value=process), self.assertRaises(ValueError) as error:
                probe.run_console(credentials,'images')
            self.assertNotIn('SECRET',str(error.exception))


if __name__ == '__main__':
    unittest.main()
