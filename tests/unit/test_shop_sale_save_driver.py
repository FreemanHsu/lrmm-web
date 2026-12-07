"""T383 OFFLINE synthetic reports/SQL/credentials; never real sale evidence."""
from contextlib import ExitStack, redirect_stdout
import copy
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import _paths
import check_shop_sale_save as driver
import test_shop_sale_save_model as vectors
import test_shop_sale_live_driver as live_vectors

EXPECTED = driver.expected_offline(46,45)  # Synthetic; not current server state.
SOURCES = {'offline_test':'a'*64}


def fixture():
    before,after,data = vectors.fixture()
    schemas = [dict(ordinal=r['ordinal'],name=str(2620+i)+'__'+r['name'])
        for i,t in enumerate(driver.model.TABLES) for r in data['metadata'][t]]
    values = [data['table_rows'],schemas,data['counts_before'],
        *[data['rows'][t] for t in driver.model.TABLES],data['counts_after']]
    replies = [dict(read_only=True,console_logged_out=True,npc_columns=[],tabular_rows=[]) for _ in values]
    for value,reply,(_,_,key) in zip(values,replies,driver.QUERY_PLAN): reply[key] = value
    return dict(before=before,after=after), {driver.PRIOR_SQL:data['prior_sql_report_bytes']}, replies


def report_fixture():
    # Build a clearly synthetic unit input in memory. No file in evidence/var
    # is created and no report claims made outside this test.
    before_state, state = live_vectors.online(), live_vectors.confirmed()
    before_state['epoch'] = state['epoch'] = 45
    state['shop_sale_operation']['epoch'] = 45
    state['shop_sale_operations'][0]['epoch'] = 45
    before = driver.live.current_assets(before_state,45)
    after = driver.live.current_assets(state,45)
    opened = live_vectors.opened(); opened['epoch']=45
    body = live_vectors.sale_body(); body['epoch']=45
    service = copy.deepcopy(live_vectors.SERVICE)
    first = driver.live.audit(opened,opened=True,complete=True)
    confirmation = driver.live.confirmation(state,before,body,service,first)
    counts = confirmation['packet_counts_after']
    terminal = dict(copy.deepcopy(EXPECTED),world=None,character_selection=None,pending=None,packet_counts=counts)
    terminal['transport'].update(zone_connections=0,handoffs=[])
    open_body = dict(epoch=45,request_id=service['request_id'],npc_key='5:7',expected_resource=90)
    paths = ['/api/login','/api/characters/select',driver.live.OPEN,driver.live.SELL,'/api/logout']
    stages = ['login','select','open','sell','logout']
    bodies = [{'select_character':True},dict(epoch=45,selection_id=1,slot=1,name='1707120701'),open_body,body,{}]
    report = dict(tool='T379',status='observed',synthetic_events=False,errors=[],
        fixed_target=driver.prior.FIXED_TARGET,expected_uid=1,gateway_owner_cwd=str(driver.ROOT),gateway_owner_pid=123,
        original_reward_operation_sha256=driver.live.OPERATION_SHA,original_reward_operation_sha256_after=driver.live.OPERATION_SHA,
        before_public=before,after_public=after,last_public=copy.deepcopy(after),expected_offline_epoch=44,
        owned_close_identity=dict(connection_epoch=45,last_public_epoch=45,zone_connections=1),
        closes=[dict(epoch=45,complete=True,roles=['login','manager','zone'])],last_terminal_state=terminal,
        requests=[dict(method='POST',path=p,stage=s,body=b) for p,s,b in zip(paths,stages,bodies)] +
            [dict(method='GET',path='/api/events',stage='select')],
        responses=[dict(path=p,stage=s,status=200) for p,s in zip(paths,stages)] + [dict(path='/api/events',status=200)],
        target_npc=copy.deepcopy(live_vectors.NPC),service_offer=service,
        intents={driver.live.OPEN:open_body,driver.live.SELL:body},confirmation=confirmation,
        refresh_confirmation=copy.deepcopy(confirmation),counts_before=first,
        last_owned_observation=dict(epoch=45,phase='online',ready=True,public={k:v for k,v in after.items() if k!='epoch'},
            operation=None,scroll_operation=None,packet_counts=counts),
        last_sale_observation=dict(epoch=45,phase='online',ready=True,shop_sale_operation=confirmation['receipt'],
            shop_sale_operations=[confirmation['receipt']],packet_counts=counts),
        original_receipt_before={'unit_test_only':True},original_receipt_last={'unit_test_only':True})
    for key in ('actual_game_server','sale_confirmed','cancel_zero_post','refresh_zero_action','other_assets_unchanged',
        'source_hashes_stable','assets_stable','ended_offline','original_reward_unchanged','uid_is_root_attestation',
        'exclusive_root_lease_attested','loaded_source_attested_by_root','process_identity_is_root_attestation'):
        report[key]=True
    return report, driver.live.digest(confirmation['receipt'])


class SaleSaveDriverTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack(); self.addCleanup(self.stack.close)
        for name in ('socket.socket','socket.create_connection','subprocess.Popen','urllib.request.urlopen'):
            self.stack.enter_context(patch(name,side_effect=AssertionError('real IO forbidden')))
        self.current,self.evidence,self.replies=fixture()

    def patches(self,replies=None,states=None):
        values={}
        for name,kwargs in (
            ('source_fingerprints',dict(return_value=SOURCES)),
            ('offline_state',dict(return_value=copy.deepcopy(EXPECTED)) if states is None else dict(side_effect=states)),
            ('load_credentials',dict(return_value={'db_password':'SECRET_SENTINEL'})),
            ('run_console',dict(side_effect=self.replies if replies is None else replies))):
            values[name]=self.stack.enter_context(patch.object(driver,name,**kwargs))
        values['guard']=Mock();return values

    def inspect(self,mocks,result=None):
        result={} if result is None else result
        driver.inspect_save(result,SOURCES,Path('/not-read'),EXPECTED,self.current,self.evidence,mocks['guard'])
        return result

    def test_nine_queries_twenty_offline_samples_no_secret_output(self):
        mocks=self.patches(); result=self.inspect(mocks)
        self.assertIs(driver.QUERY_PLAN,driver.transport.QUERY_PLAN)
        self.assertIs(driver.run_console,mocks['run_console'])
        self.assertEqual([c.args[0]['query'] for c in mocks['run_console'].call_args_list],list(driver.QUERIES))
        self.assertEqual(len(driver.QUERIES),9)
        self.assertEqual(mocks['offline_state'].call_count,20)
        self.assertEqual(mocks['source_fingerprints'].call_count,40)
        self.assertEqual(mocks['guard'].call_count,20)
        self.assertEqual(mocks['load_credentials'].return_value,{})
        self.assertTrue(result['selected_fields_match'])
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))

    def test_console_failure_each_step_never_retries_and_clears_credentials(self):
        for index in range(9):
            mocks=self.patches(self.replies[:index]+[driver.transport.transport_failure('ssh_timeout')]);result={}
            with self.subTest(step=index),self.assertRaises(driver.transport.ConsoleFailure): self.inspect(mocks,result)
            self.assertEqual(mocks['run_console'].call_count,index+1)
            self.assertEqual(result['queries_dispatched'],index+1)
            self.assertFalse(result['console_logged_out'])
            self.assertNotIn('comparison',result)
            self.assertEqual(mocks['load_credentials'].return_value,{})

    def test_every_offline_sample_and_evidence_guard_fail_closed(self):
        for index in range(20):
            states=[copy.deepcopy(EXPECTED) for _ in range(20)];states[index]['retry']=1
            mocks=self.patches(states=states);result={}
            with self.subTest(sample=index),self.assertRaises(Exception): self.inspect(mocks,result)
            self.assertNotIn('comparison',result)
        mocks=self.patches();mocks['guard'].side_effect=ValueError('evidence changed')
        with self.assertRaises(Exception):self.inspect(mocks)
        mocks['load_credentials'].assert_not_called();mocks['run_console'].assert_not_called()

    def test_schema_counts_and_selected_drift(self):
        replies=copy.deepcopy(self.replies);replies[1]['npc_columns'].pop()
        mocks=self.patches(replies)
        with self.assertRaises(Exception):self.inspect(mocks)
        self.assertEqual(mocks['run_console'].call_count,2)
        replies=copy.deepcopy(self.replies)
        replies[5]['tabular_rows'][0][1+driver.model.COLUMNS['u_hench_1'].index('race_val')]+=1
        mocks=self.patches(replies);self.assertFalse(self.inspect(mocks)['selected_fields_match'])

    def test_synthetic_report_operation_and_normal_close_binding(self):
        report,op=report_fixture()
        result=driver.validate_sale_report(report,EXPECTED,op)
        self.assertEqual(result['after'],report['after_public'])
        for mutate in (lambda r:r.update(status='planned'),lambda r:r.update(sale_confirmed=False),
            lambda r:r.update(ended_offline=False),lambda r:r.update(synthetic_events=True),
            lambda r:r.update(cleanup_error={'type':'bad'}),lambda r:r.update(expected_uid=2),
            lambda r:r['last_terminal_state'].update(retry=1),lambda r:r['closes'][0].update(complete=False),
            lambda r:r['confirmation']['receipt'].update(status='pending'),
            lambda r:r['confirmation']['packet_counts_after'].update({'zone:send:158':2}),
            lambda r:r['last_sale_observation'].update(shop_sale_operations=[]),
            lambda r:r['requests'].append(dict(method='POST',path=driver.live.SELL,stage='sell',body={})),
            lambda r:r['responses'][3].update(status=500),lambda r:r['after_public']['player'].update(gold=0)):
            changed=copy.deepcopy(report);mutate(changed)
            with self.subTest(mutation=mutate),self.assertRaises(Exception):driver.validate_sale_report(changed,EXPECTED,op)
        with self.assertRaises(Exception):driver.validate_sale_report(report,EXPECTED,'0'*64)
        with self.assertRaises(Exception):driver.validate_sale_report(report,driver.expected_offline(47,46),op)

    def test_preflight_inputs_required_no_credentials(self):
        mocks=self.patches()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(driver.main([]),1)
            self.assertEqual(driver.main(['--read-only','--read-only']),1)
        mocks['load_credentials'].assert_not_called();mocks['run_console'].assert_not_called()

    def test_main_mock_preflight_output_exclusive_and_redacted(self):
        mocks=self.patches(); report,op=report_fixture()
        report.update(commit_start='b'*40,loaded_gateway_sha256={})
        self.evidence['sale']=b'{}'
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();(root/'var').mkdir()
            setup=root/'setup';setup.write_text('unused');output=root/'var'/'test.json'
            args=['--exclusive-root-lease','--loaded-source-attested','--read-only',
                '--source-digest',driver.prior.source_digest(SOURCES),'--source-commit','b'*40,
                '--loaded-gateway-commit','c'*40,'--sale-report',str(root/'not-real'),
                '--sale-sha256','d'*64,'--sale-operation-sha256',op,
                '--expected-offline-epoch','46','--expected-close-epoch','45',
                '--setup-doc',str(setup),'--output',str(output)]
            with patch.object(driver.prior,'ROOT',root),patch.object(driver,'read_evidence',return_value=self.evidence), \
                 patch.object(driver,'validate_evidence',return_value=(self.current,report)), \
                 patch.object(driver,'freshness'),redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(driver.main(args),0)
                saved=output.read_bytes();self.assertNotIn(b'SECRET_SENTINEL',saved)
                self.assertTrue(json.loads(saved)['inspection_complete'])
                self.assertFalse(json.loads(saved)['browser_reentry_verified'])
                self.assertEqual(driver.main(args),1);self.assertEqual(output.read_bytes(),saved)
                self.assertEqual(mocks['run_console'].call_count,9)
                self.assertNotIn('SECRET_SENTINEL',stdout.getvalue())


if __name__ == '__main__':unittest.main()
