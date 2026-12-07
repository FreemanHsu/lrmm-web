"""T370 OFFLINE synthetic SQL/HTTP/credentials; no successful T369 is invented."""
from contextlib import ExitStack, redirect_stdout
import copy
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import _paths
import check_pet_management_save as driver
import test_pet_management_save_model as vectors

EXPECTED=driver.expected_offline(44,43)  # Synthetic, never current state.
SOURCES={'offline_test':'a'*64}


def fixture():
    public,data=vectors.fixture()
    schemas=[dict(ordinal=r['ordinal'],name=str(2620+i)+'__'+r['name'])
        for i,t in enumerate(driver.model.TABLES) for r in data['metadata'][t]]
    values=[data['table_rows'],schemas,data['counts_before'],
            *[data['rows'][t] for t in driver.model.TABLES],data['counts_after']]
    replies=[dict(read_only=True,console_logged_out=True,npc_columns=[],tabular_rows=[]) for _ in values]
    for value,reply,(_,_,key) in zip(values,replies,driver.QUERY_PLAN):reply[key]=value
    evidence={driver.PRIOR_SQL:data['prior_sql_report_bytes'],driver.MANAGEMENT:data['management_report_bytes']}
    return public,evidence,replies


class ManagementSaveDriverTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(socket,'socket',side_effect=AssertionError('network')))
        self.stack.enter_context(patch.object(subprocess,'Popen',side_effect=AssertionError('process')))
        self.public,self.evidence,self.replies=fixture()

    def patches(self,replies=None,source=None,offline=None):
        values={}
        for name,kwargs in (
            ('source_fingerprints',dict(return_value=SOURCES) if source is None else dict(side_effect=source)),
            ('offline_state',dict(return_value=copy.deepcopy(EXPECTED)) if offline is None else dict(side_effect=offline)),
            ('load_credentials',dict(return_value={'db_password':'SECRET_SENTINEL'})),
            ('run_console',dict(side_effect=self.replies if replies is None else replies))):
            values[name]=self.stack.enter_context(patch.object(driver,name,**kwargs))
        values['guard']=Mock()
        return values

    def inspect(self,mocks,result=None):
        result={} if result is None else result
        driver.inspect_save(result,SOURCES,Path('/not-read'),EXPECTED,self.public,self.evidence,mocks['guard'])
        return result

    def test_fixed_nine_queries_twenty_samples_credentials_cleared(self):
        mocks=self.patches();creds=mocks['load_credentials'].return_value
        result=self.inspect(mocks)
        self.assertEqual([c.args[0]['query'] for c in mocks['run_console'].call_args_list],list(driver.QUERIES))
        self.assertEqual(len(driver.QUERIES),9)
        self.assertEqual(mocks['offline_state'].call_count,20)
        self.assertEqual(mocks['source_fingerprints'].call_count,40)
        self.assertEqual(mocks['guard'].call_count,20)
        self.assertEqual(creds,{})
        self.assertTrue(result['selected_fields_match'])
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))

    def test_gate_before_credentials_and_each_query_never_retried(self):
        for index in range(9):
            with self.subTest(index=index),ExitStack() as temporary:
                replies=self.replies[:index]+[driver.transport.transport_failure('ssh_timeout')]
                mocks=self.patches(replies);result={}
                with self.assertRaises(driver.transport.ConsoleFailure):self.inspect(mocks,result)
                self.assertEqual(mocks['run_console'].call_count,index+1)
                self.assertEqual(result['queries_dispatched'],index+1)
                self.assertFalse(result['console_logged_out'])
                self.assertNotIn('comparison',result)
                self.assertEqual(mocks['load_credentials'].return_value,{})
        mocks=self.patches(source=[{}])
        with self.assertRaises(Exception):self.inspect(mocks)
        mocks['load_credentials'].assert_not_called();mocks['run_console'].assert_not_called()

    def test_each_offline_sample_and_evidence_guard_fail_closed(self):
        for index in range(20):
            states=[copy.deepcopy(EXPECTED) for _ in range(20)];states[index]['retry']=1
            mocks=self.patches(offline=states);result={}
            with self.subTest(index=index),self.assertRaises(Exception):self.inspect(mocks,result)
            self.assertNotIn('comparison',result)
            self.assertLessEqual(mocks['run_console'].call_count,9)
        mocks=self.patches();mocks['guard'].side_effect=ValueError('changed')
        with self.assertRaises(Exception):self.inspect(mocks)
        mocks['load_credentials'].assert_not_called()

    def test_schema_gate_and_unmapped_selected_drift_still_block_match(self):
        replies=copy.deepcopy(self.replies);replies[1]['npc_columns'].pop()
        mocks=self.patches(replies);result={}
        with self.assertRaises(Exception):self.inspect(mocks,result)
        self.assertEqual(mocks['run_console'].call_count,2)
        self.assertNotIn('comparison',result)
        replies=copy.deepcopy(self.replies)
        ci=1+driver.model.COLUMNS['u_hench_1'].index('race_val')
        replies[5]['tabular_rows'][0][ci]+=1
        mocks=self.patches(replies);result=self.inspect(mocks)
        self.assertFalse(result['selected_fields_match'])
        self.assertEqual(result['comparison']['state'],'mismatch')

    def test_shared_transport_and_explicit_minimal_copy(self):
        self.assertIs(driver.QUERY_PLAN,driver.transport.QUERY_PLAN)
        self.assertIs(driver.run_console,driver.transport.run_console)
        self.assertIs(driver.load_credentials,driver.transport.load_credentials)
        import inspect
        original=inspect.getsource(driver.previous.inspect_save).replace(
            'model.compare_swap_save(current, prior_sql_report_bytes=evidence[PRIOR_SQL],\n            swap_report_bytes=evidence[SWAP]',
            'model.compare_management_save(current, prior_sql_report_bytes=evidence[PRIOR_SQL],\n            management_report_bytes=evidence[MANAGEMENT]')
        original=original.replace('rows=rows, counts_before=before, counts_after=after)',
            "rows=rows, counts_before=before, counts_after=after,\n            reentry_report_bytes=evidence.get('reentry'))")
        self.assertEqual(inspect.getsource(driver.inspect_save),original)

    def test_help_digest_and_missing_real_sha_are_offline(self):
        mocks=self.patches()
        for args in ([],['--exclusive-root-lease'],['--read-only','--read-only'],
                     ['--print-source-digest','--read-only']):
            with self.subTest(args=args),redirect_stdout(io.StringIO()):self.assertEqual(driver.main(args),1)
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(driver.main(['--print-source-digest']),0)
        self.assertEqual(output.getvalue().strip(),driver.prior.source_digest(SOURCES))
        with redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as error:
            driver.main(['--help'])
        self.assertEqual(error.exception.code,0)
        mocks['load_credentials'].assert_not_called();mocks['run_console'].assert_not_called()

    def test_report_bytes_pin_and_freshness_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory).resolve()/'synthetic.json';path.write_bytes(b'{"synthetic":true}')
            digest=driver.sha(path.read_bytes())
            self.assertEqual(driver.read_report(path,digest),path.read_bytes())
            for bad in ('0'*64,'not-a-sha'):
                with self.assertRaises(Exception):driver.read_report(path,bad)
            path.write_bytes(b'{"a":1,"a":2}')
            with self.assertRaises(Exception):driver.read_report(path,driver.sha(path.read_bytes()))
        now=datetime.now(timezone.utc)
        report={'started_utc':now.isoformat(),'finished_utc':now.isoformat()}
        driver.freshness(report,now+timedelta(seconds=1800))
        for delta in (-1,1800.000001):
            with self.assertRaises(Exception):driver.freshness(report,now+timedelta(seconds=delta))

    def test_main_synthetic_pipeline_redaction_and_no_output_overwrite(self):
        # Preflight is a mock: this is NOT a fabricated successful T369 report.
        mocks=self.patches()
        self.evidence['reentry']=b'{}'
        report={'commit_start':'b'*40,'loaded_gateway_sha256':{},
                'original_reward_operation_sha256':'c'*64}
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();(root/'var').mkdir()
            path=root/'var'/'result.json';setup=root/'setup';setup.write_text('unused')
            args=['--exclusive-root-lease','--loaded-source-attested','--read-only',
                '--source-digest',driver.prior.source_digest(SOURCES),'--source-commit','b'*40,
                '--loaded-gateway-commit','b'*40,'--reentry-report',str(Path(directory)/'not-real'),
                '--reentry-sha256','d'*64,'--expected-offline-epoch','44','--expected-close-epoch','43',
                '--setup-doc',str(setup),'--output',str(path)]
            with patch.object(driver.prior,'ROOT',root),\
                 patch.object(driver,'read_evidence',return_value=self.evidence),\
                 patch.object(driver,'validate_evidence',return_value=(self.public,report)),\
                 patch.object(driver,'freshness'),\
                 patch.object(driver.model,'failure_bridge_public',return_value={'synthetic_preflight_mock':True}),redirect_stdout(io.StringIO()) as output:
                self.assertEqual(driver.main(args),0)
                saved=path.read_bytes();self.assertNotIn(b'SECRET_SENTINEL',saved)
                self.assertTrue(json.loads(saved)['inspection_complete'])
                self.assertEqual(driver.main(args),1)
                self.assertEqual(path.read_bytes(),saved)
                self.assertEqual(mocks['run_console'].call_count,9)
                self.assertNotIn('SECRET_SENTINEL',output.getvalue())


class FixedFailureBridgeTests(unittest.TestCase):
    def setUp(self):
        self.evidence=driver.read_evidence(driver.ROOT/driver.REENTRY,driver.model.REENTRY_SHA256)
        self.live=driver.live_helpers()

    def test_actual_failed_archive_semantics_no_network_or_secret_access(self):
        before=copy.deepcopy(self.evidence)
        with patch('socket.socket',side_effect=AssertionError('network')), \
             patch.object(driver,'load_credentials',side_effect=AssertionError('secret')), \
             patch.object(driver,'run_console',side_effect=AssertionError('console')), \
             patch.object(self.live,'validate_report',side_effect=AssertionError('ordinary successful report')):
            current,report,bridge=driver.validate_failure_bridge(self.evidence,self.live)
        self.assertEqual(report['status'],'failed')
        self.assertEqual(current,report['last_public'])
        self.assertTrue(bridge['server_reentry_observation'])
        self.assertFalse(bridge['browser_reentry_completion'])
        self.assertFalse(bridge['full_720_bytes_equal'])
        self.assertEqual(bridge['other_record_bytes_equal'],716)
        self.assertEqual(self.evidence,before)

    def test_actual_archive_and_t373_reference_tampering_refused(self):
        for path in driver.PINS:
            evidence=copy.deepcopy(self.evidence);evidence[path]+=b'\n'
            with self.subTest(path=path),self.assertRaises(Exception):
                driver.validate_evidence(evidence,{},'0'*40,EXPECTED,'0'*40,datetime.now(timezone.utc))
        with self.assertRaises(Exception):
            driver.read_evidence(driver.ROOT/driver.REENTRY,'0'*64)

    def test_actual_failure_semantic_boundaries_even_behind_test_only_repin(self):
        edits=[lambda r:r.update(status='observed'),lambda r:r.update(failed_stage='logout'),
            lambda r:r['error'].update(lineno=74),lambda r:r.update(errors=['unexpected']),
            lambda r:r.update(synthetic_events=True),lambda r:r.update(ended_offline=False),
            lambda r:r.update(root_action_required=True),lambda r:r.update(cleanup_error={'type':'bad'}),
            lambda r:r['last_owned_observation'].update(ready=False),
            lambda r:r['last_owned_observation'].update(epoch=44),
            lambda r:r['last_owned_observation'].update(operation={}),
            lambda r:r['last_terminal_state'].update(retry=1),
            lambda r:r['last_terminal_state']['transport'].update(zone_connections=1),
            lambda r:r['last_terminal_state']['transport']['last_close'].update(complete=False),
            lambda r:r['closes'][0].update(epoch=41),lambda r:r.update(prior_close=None),
            lambda r:r['requests'].append(dict(method='POST',path='/api/pets/summon',stage='select')),
            lambda r:r['requests'][-1].update(stage='logout'),
            lambda r:r['responses'].append(dict(path='/api/logout',status=200,stage='cleanup')),
            lambda r:r.update(original_reward_operation_sha256_after='0'*64),
            lambda r:r.update(expected_uid=2),lambda r:r['last_public']['player'].update(gold=1)]
        for edit in edits:
            report=json.loads(self.evidence['reentry']);edit(report)
            raw=json.dumps(report).encode();evidence=dict(self.evidence,reentry=raw);evidence[driver.REENTRY]=raw
            # TEST ONLY: bypass document integrity to exercise deeper semantics.
            with patch.object(driver.model,'REENTRY_SHA256',driver.sha(raw)),self.assertRaises(Exception):
                driver.validate_failure_bridge(evidence,self.live)

    def test_actual_bridge_plus_synthetic_sql_full_driver_comparison(self):
        public,evidence,replies=fixture()
        public=json.loads(self.evidence['reentry'])['last_public']
        evidence['reentry']=self.evidence['reentry']
        result={}
        with patch.object(driver,'source_fingerprints',return_value=SOURCES), \
             patch.object(driver,'offline_state',return_value=copy.deepcopy(EXPECTED)), \
             patch.object(driver,'load_credentials',return_value={}), \
             patch.object(driver,'run_console',side_effect=replies):
            driver.inspect_save(result,SOURCES,Path('/not-read'),EXPECTED,public,evidence,lambda:None)
        self.assertTrue(result['selected_fields_match'])
        self.assertEqual(result['current_public'] if 'current_public' in result else public,public)
        self.assertEqual(result['comparison']['reentry_bridge']['original_status'],'failed')
        self.assertFalse(result['comparison']['reentry_bridge']['browser_reentry_completion'])
        self.assertEqual(json.loads(self.evidence['reentry'])['status'],'failed')


if __name__=='__main__':unittest.main()
