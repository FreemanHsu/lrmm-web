"""T310 OFFLINE SYNTHETIC SQL/current vectors, never a new T308 report.

Successful T308 inputs are actual pinned archives. Socket/process/HTTP and
credentials are fenced; immutable repository evidence is the only input data.
"""
import _paths
from contextlib import ExitStack, nullcontext
import copy
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

import check_pet_pocket_swap_save as driver
import test_starter_reward_save_driver as old_tests
import test_pet_pocket_swap_save_model as vectors

EXPECTED = driver.expected_offline(22, 21)  # Offline test vector only.
CREDS = {k: 'SECRET_SENTINEL' for k in ('system_user', 'system_password', 'db_user', 'db_password')}


def fixture():
    public, data = vectors.fixture()
    save = driver.model
    schemas = [dict(ordinal=r['ordinal'], name=str(2620+i)+'__'+r['name'])
        for i,t in enumerate(save.TABLES) for r in data['metadata'][t]]
    values = [data['table_rows'], schemas, data['counts_before'],
              *[data['rows'][t] for t in save.TABLES], data['counts_after']]
    replies = [dict(read_only=True, console_logged_out=True, npc_columns=[], tabular_rows=[])
               for _ in values]
    for value,reply,(_,_,key) in zip(values,replies,driver.QUERY_PLAN):
        reply[key] = value
    evidence = {driver.PRIOR_SQL:data['prior_sql_report_bytes'], driver.SWAP:data['swap_report_bytes']}
    return evidence, public, replies


class SwapSaveDriverTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(socket, 'socket', side_effect=AssertionError('network')))
        self.stack.enter_context(patch.object(subprocess, 'Popen', side_effect=AssertionError('process')))
        self.stack.enter_context(patch.object(driver.previous.urllib.request, 'urlopen', side_effect=AssertionError('HTTP')))
        self.stack.enter_context(patch.object(driver.prior, 'load_credentials', side_effect=AssertionError('secret')))
        self.evidence, self.public, self.replies = fixture()

    def patches(self, replies=None, source=None, offline=None, guard=None):
        stack = ExitStack()
        self.addCleanup(stack.close)
        sources = {'synthetic': 'a'*64}
        mocks = {}
        for name, kwargs in (
            ('source_fingerprints', dict(return_value=sources) if source is None else dict(side_effect=source)),
            ('offline_state', dict(return_value=copy.deepcopy(EXPECTED)) if offline is None else dict(side_effect=offline)),
            ('load_credentials', dict(return_value=dict(CREDS))),
            ('run_console', dict(side_effect=self.replies if replies is None else replies))):
            mocks[name] = stack.enter_context(patch.object(driver,name,**kwargs))
        mocks['guard'] = guard or unittest.mock.Mock()
        return sources, mocks

    def inspect(self, sources, mocks, result=None):
        result = dict(console_logged_out=True, queries_dispatched=0) if result is None else result
        driver.inspect_save(result,sources,Path('/not-read'),EXPECTED,self.public,
                            self.evidence,mocks['guard'])
        return result

    def test_nine_queries_exact_order_twenty_offline_guards_clear_credentials(self):
        sources,mocks = self.patches()
        creds = mocks['load_credentials'].return_value
        result = self.inspect(sources,mocks)
        self.assertEqual([c.args[0]['query'] for c in mocks['run_console'].call_args_list],list(driver.QUERIES))
        self.assertEqual(len(driver.QUERIES),9)
        self.assertEqual(mocks['offline_state'].call_count,20)
        self.assertEqual(mocks['source_fingerprints'].call_count,40)
        self.assertEqual(mocks['guard'].call_count,20)
        self.assertEqual(creds,{})
        self.assertTrue(result['inspection_complete']); self.assertTrue(result['selected_fields_match'])
        self.assertEqual(result['comparison']['persistence'],'partial_field_observation')
        self.assertEqual(result['comparison']['stored']['u_hero'][0]['serial'],'7716319698333339649')
        self.assertIs(type(result['comparison']['stored']['u_hench_1'][0]['duration']),int)
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))

    def test_initial_source_offline_and_evidence_gates_before_credentials(self):
        for mode in ('source','offline','evidence'):
            with self.subTest(mode=mode):
                kwargs = dict(source=[{}]) if mode=='source' else dict(offline=[dict(EXPECTED,retry=1)]) if mode=='offline' else dict(guard=unittest.mock.Mock(side_effect=ValueError('changed')))
                sources,mocks = self.patches(**kwargs)
                with self.assertRaises(Exception): self.inspect(sources,mocks)
                mocks['load_credentials'].assert_not_called(); mocks['run_console'].assert_not_called()

    def test_every_pre_post_sample_stops_on_offline_or_source_drift(self):
        for sample in range(20):
            for mode in ('offline','source'):
                with self.subTest(sample=sample,mode=mode):
                    if mode=='offline':
                        states = [copy.deepcopy(EXPECTED) for _ in range(20)]
                        states[sample]['retry'] = 1
                        args = dict(offline=states)
                    else:
                        args = dict(source=[{'synthetic':'a'*64}]*(sample*2)+[{}])
                    sources,mocks = self.patches(**args)
                    result = {}
                    with self.assertRaises(Exception): self.inspect(sources,mocks,result)
                    self.assertNotIn('comparison',result)
                    self.assertLessEqual(mocks['run_console'].call_count,9)

    def test_schema_counts_null_width_bool_and_numeric_overflow_fail_closed(self):
        mutations = [(0,lambda r:r['npc_columns'].pop()),
            (1,lambda r:r['npc_columns'].pop()), (2,lambda r:r['tabular_rows'][0].__setitem__(1,2)),
            (3,lambda r:r['tabular_rows'][0].pop()),
            (3,lambda r:r['tabular_rows'][0].__setitem__(2,True)),
            (3,lambda r:r['tabular_rows'][0].__setitem__(4,2**64)),
            (4,lambda r:r['tabular_rows'][0].__setitem__(-1,None)),
            (8,lambda r:r['tabular_rows'][1].__setitem__(1,11))]
        for index,mutate in mutations:
            replies = copy.deepcopy(self.replies); mutate(replies[index])
            sources,mocks = self.patches(replies=replies); result={}
            with self.subTest(index=index), self.assertRaises(Exception): self.inspect(sources,mocks,result)
            self.assertNotIn('comparison',result)
            self.assertLessEqual(mocks['run_console'].call_count,9)

    def test_valid_32_64_bit_tamper_is_mismatch_not_false_match(self):
        save = driver.transport.model
        for table,column,value in [('u_hero','gold',2**32-1), ('u_hench_1','serial',2**64-1),
                                  ('u_hench_1','duration',2**32-1)]:
            replies = copy.deepcopy(self.replies)
            index = 3+list(save.TABLES).index(table)
            offset = 2 if table=='u_hero' else 1
            replies[index]['tabular_rows'][0][offset+save.COLUMNS[table].index(column)] = value
            sources,mocks = self.patches(replies=replies)
            result=self.inspect(sources,mocks)
            self.assertFalse(result['selected_fields_match'])
            self.assertEqual(result['comparison']['state'],'mismatch')
            if column=='serial': self.assertIn(str(2**64-1),json.dumps(result))

    def test_partial_failure_diagnostic_survives_post_guard_failure(self):
        failure = driver.transport.transport_failure('ssh_timeout')
        for broken_guard in (False,True):
            replies = self.replies[:3]+[failure]
            guard = unittest.mock.Mock(side_effect=[None]*8+[ValueError('post')] if broken_guard else None)
            sources,mocks = self.patches(replies=replies,guard=guard); result={}
            with self.assertRaises(Exception): self.inspect(sources,mocks,result)
            self.assertEqual(mocks['run_console'].call_count,4)
            self.assertEqual(result['console_diagnostic'],failure.diagnostic)
            self.assertFalse(result['console_logged_out']); self.assertNotIn('comparison',result)

    def test_transport_is_exact_shared_fixed_protocol(self):
        self.assertIs(driver.run_console,driver.transport.run_console)
        self.assertIs(driver.QUERY_PLAN,driver.transport.QUERY_PLAN)
        # Execute the unchanged REMOTE only with old harness fake socket/time.
        original = old_tests.RemoteOwnershipTests()
        for method in ('test_existing_shell_zero_query_zero_exit',
                       'test_owned_normal_console_logged_out_and_exact_integer_preserved',
                       'test_known_sql_error_normal_logout_then_failure',
                       'test_query_timeout_closes_without_blind_exit_or_retry',
                       'test_overflow_closes_transport_without_blind_logout_or_retry'):
            with self.subTest(method=method):
                getattr(original, method)()

    def test_raw_http_world_required_and_fixed_url_bounds(self):
        good = dict(copy.deepcopy(EXPECTED), world=None)
        for state in (good, EXPECTED, dict(good,world={}), dict(good,retry=1)):
            response = unittest.mock.MagicMock()
            response.__enter__.return_value = response
            response.status = 200
            response.geturl.return_value = driver.prior.STATE_URL
            response.read.return_value = json.dumps(state).encode()
            opener = unittest.mock.Mock()
            opener.open.return_value = response
            with patch.object(driver.previous.urllib.request,'build_opener',return_value=opener):
                if state is good:
                    self.assertEqual(driver.offline_state(),EXPECTED)
                    request = opener.open.call_args.args[0]
                    self.assertEqual(request.full_url,driver.prior.STATE_URL)
                    self.assertEqual(request.get_method(),'GET')
                    self.assertEqual(opener.open.call_args.kwargs,{'timeout':5})
                    response.read.assert_called_once_with(driver.transport.MAX_REPORT_BYTES+1)
                elif state.get('retry') == 1:
                    with self.assertRaises(Exception): driver.strict_offline(driver.offline_state(),EXPECTED)
                else:
                    with self.assertRaises(Exception): driver.offline_state()
        response.geturl.return_value = 'http://unrelated/'
        with patch.object(driver.previous.urllib.request,'build_opener',return_value=opener), self.assertRaises(Exception):
            driver.offline_state()

    def test_archived_swap_sources_use_historical_git_not_current_tools(self):
        report = json.loads(self.evidence[driver.SWAP])
        sources = copy.deepcopy(report['source_sha256_start'])
        sources.update(report['loaded_gateway_sha256'])
        sources['tests/browser/test_pet_pocket_swap_live.py'] = 'e' * 64
        with patch.object(driver.transport, 'git_fingerprints', return_value=report['tool_tracked_tree_sha256']), \
             patch.object(driver, 'gateway_fingerprints', return_value=report['loaded_gateway_sha256']):
            driver.historical_sources(report, driver.SWAP_COMMIT, sources,
                loaded_commit=driver.OLD_LOADED_COMMIT, current=True)
            for name in ('web/index.html', 'gateway/standalone.py'):
                changed = dict(sources, **{name:'f' * 64})
                with self.subTest(name=name), self.assertRaises(Exception):
                    driver.historical_sources(report, driver.SWAP_COMMIT, changed,
                        loaded_commit=driver.OLD_LOADED_COMMIT, current=True)
            for key in ('source_digest', 'commit_start'):
                altered = copy.deepcopy(report)
                altered[key] = '0' * len(altered[key])
                with self.subTest(key=key), self.assertRaises(Exception):
                    driver.historical_sources(altered, driver.SWAP_COMMIT, sources,
                        loaded_commit=driver.OLD_LOADED_COMMIT, current=True)

    def test_bounded_evidence_loader_checks_bytes_duplicate_keys_and_symlinks(self):
        # Generic bad JSON test payloads; none impersonates a T308 report.
        for raw, valid in ((b'{"offline_test":true}', True),
                           (b'{"x":1,"x":2}', False), (b'', False),
                           (b' ' * (driver.transport.MAX_REPORT_BYTES + 1), False)):
            fake = Mock()
            fake.open.return_value.__enter__ = Mock(return_value=io.BytesIO(raw))
            fake.open.return_value.__exit__ = Mock(return_value=False)
            with patch.object(driver, 'require_ready'), \
                 patch.object(driver, 'PINS', {'offline-test.json':driver.sha(raw)}), \
                 patch.object(driver.prior, 'no_symlink', return_value=fake):
                if valid:
                    self.assertEqual(driver.read_evidence(), {'offline-test.json':raw})
                else:
                    with self.assertRaises(Exception):
                        driver.read_evidence()
        with patch.object(driver, 'require_ready'), \
             patch.object(driver.prior, 'no_symlink', side_effect=ValueError('symlink')):
            with self.assertRaises(Exception):
                driver.read_evidence()

    def test_inspection_forwards_exact_public_and_actual_history_to_model(self):
        sources, mocks = self.patches()
        with patch.object(driver.model, 'compare_swap_save', wraps=driver.model.compare_swap_save) as compare:
            result = self.inspect(sources, mocks)
        self.assertIs(compare.call_args.args[0], self.public)
        self.assertIs(compare.call_args.kwargs['prior_sql_report_bytes'], self.evidence[driver.PRIOR_SQL])
        self.assertIs(compare.call_args.kwargs['swap_report_bytes'], self.evidence[driver.SWAP])
        self.assertEqual(result['comparison']['source_sql_serial'], '7716366045677772801')
        self.assertEqual(result['comparison']['target_sql_serial'], '7716366045677772804')
        self.assertEqual(result['comparison']['differences'], [])

    def actual_validation(self, evidence=None):
        evidence = driver.read_evidence() if evidence is None else evidence
        report = json.loads(evidence[driver.REENTRY])
        swap = json.loads(evidence[driver.SWAP])
        boot = json.loads(evidence[driver.FRESH_BOOT])
        baseline = json.loads((driver.ROOT / driver.REENTRY).read_bytes())
        baseline_swap = json.loads((driver.ROOT / driver.SWAP).read_bytes())
        baseline_boot = json.loads((driver.ROOT / driver.FRESH_BOOT).read_bytes())
        sources = copy.deepcopy(baseline['source_sha256_start'])
        sources.update(baseline['loaded_gateway_sha256'])
        sources.update({p:driver.sha((driver.ROOT / p).read_bytes()) for p in driver.OWN_SOURCES})
        sources.update(driver.PINS)
        live = driver.reentry_helpers()
        history = baseline['historical_tracked_tree_sha256']
        archived = {driver.SWAP_COMMIT:baseline_swap, driver.REENTRY_COMMIT:baseline}
        def git(commit, paths):
            if commit == 'c'*40:
                return dict(sources)
            if list(paths) == ['tools/observe_pet_swap_fresh_boot.py']:
                return {'tools/observe_pet_swap_fresh_boot.py':baseline_boot['source_sha256']}
            return copy.deepcopy(archived[commit]['tool_tracked_tree_sha256'])
        stack = ExitStack(); self.addCleanup(stack.close)
        stack.enter_context(patch.object(driver,'reentry_helpers',return_value=live))
        stack.enter_context(patch.object(driver.transport,'git_fingerprints',side_effect=git))
        stack.enter_context(patch.object(driver,'gateway_fingerprints',side_effect=lambda commit:
            copy.deepcopy(baseline_swap['loaded_gateway_sha256'] if commit == driver.OLD_LOADED_COMMIT
                          else baseline['loaded_gateway_sha256'])))
        stack.enter_context(patch.object(live,'historical_sources',return_value={p:v for p,v in history.items() if p not in driver.BRIDGE_PINS}))
        stack.enter_context(patch.object(live,'historical_retry_sources',return_value={p:history[p] for p in driver.BRIDGE_PINS}))
        stack.enter_context(patch.object(live.swap,'historical_save_sources',return_value=history[driver.PRIOR_SQL]))
        return evidence, sources, report

    def validate_actual(self, evidence=None, *, now=None, expected=None):
        evidence,sources,report=self.actual_validation(evidence)
        now = datetime.fromisoformat(report['finished_utc']) + timedelta(seconds=1) if now is None else now
        expected = driver.expected_offline(28,27) if expected is None else expected
        return driver.validate_evidence(evidence,sources,'c'*40,expected,driver.LOADED_COMMIT,now)

    def test_actual_successful_t308_fresh_report_entire_validator(self):
        current,report=self.validate_actual()
        self.assertEqual(current,report['reentry_public'])
        self.assertEqual(current['epoch'],27)
        self.assertEqual(report['closes'],[dict(epoch=27,complete=True,roles=['login','manager','zone'])])
        self.assertIsNone(report['reentry_context']['transport']['last_close'])
        self.assertEqual(report['start_mode'],'fresh_after_retry_close')
        self.assertFalse(report['current_starter_snapshot_available'])
        self.assertNotIn('owner',current); self.assertNotIn('barriers',current)

    def test_actual_report_freshness_and_final_epoch_do_not_follow_fixture_clock(self):
        evidence=driver.read_evidence(); report=json.loads(evidence[driver.REENTRY])
        end=datetime.fromisoformat(report['finished_utc'])
        for delta in (-0.000001,1800.000001):
            with self.subTest(delta=delta),self.assertRaises(Exception):
                self.validate_actual(now=end+timedelta(seconds=delta))
        self.validate_actual(now=end+timedelta(seconds=1800))
        with self.assertRaises(Exception):self.validate_actual(expected=driver.expected_offline(22,21))
        for path in driver.PINS:
            changed=dict(evidence);changed[path]+=b' '
            with self.subTest(path=path),self.assertRaises(Exception):self.validate_actual(evidence=changed)

    def test_actual_fresh_boot_semantics_reject_tampering_after_test_pin_override(self):
        evidence=driver.read_evidence()
        mutations=[lambda b:b.update(source_sha256='0'*64),lambda b:b.update(post_count=1),
            lambda b:b.update(loaded_gateway_commit=driver.OLD_LOADED_COMMIT),
            lambda b:b['state'].pop('world'),lambda b:b['state'].update(retry=3),
            lambda b:b['journal'].update(epoch_high_water=True),
            lambda b:b['journal'].update(operation_sha256='0'*64),
            lambda b:b['journal'].update(journal_sha256='0'*64),
            lambda b:b.update(observed_utc='2026-12-07T05:15:00+00:00')]
        for index,change in enumerate(mutations):
            altered=json.loads(evidence[driver.FRESH_BOOT]);change(altered)
            changed=dict(evidence);changed[driver.FRESH_BOOT]=json.dumps(altered).encode()
            pins=dict(driver.PINS);pins[driver.FRESH_BOOT]=driver.sha(changed[driver.FRESH_BOOT])
            with self.subTest(index=index),patch.object(driver,'PINS',pins), \
                 patch.object(driver,'FRESH_BOOT_SHA',pins[driver.FRESH_BOOT]),self.assertRaises(Exception):
                self.validate_actual(evidence=changed)

    def test_actual_public_synthetic_sql_main_success_failure_redaction_no_overwrite(self):
        # Real pinned public/reentry; all newly queried SQL and transport remain
        # explicit offline mocks. Temporary output is not real save evidence.
        evidence,sources,report=self.actual_validation()
        at=datetime.fromisoformat(report['finished_utc'])+timedelta(seconds=1)
        class Clock(datetime):
            @classmethod
            def now(cls,tz=None):return at
        for failure in (False,True):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory(prefix='t310-offline-',dir=driver.ROOT/'var') as folder:
                output=Path(folder)/'offline-synthetic-result.json'
                replies=self.replies[:3]+[driver.transport.transport_failure('ssh_timeout')] if failure else self.replies
                args=['--exclusive-root-lease','--loaded-source-attested','--read-only',
                    '--source-commit','c'*40,'--source-digest',driver.prior.source_digest(sources),
                    '--loaded-gateway-commit',driver.LOADED_COMMIT,'--setup-doc',str(Path(folder)/'not-read'),
                    '--expected-offline-epoch','28','--expected-close-epoch','27','--output',str(output)]
                with patch.object(driver,'source_fingerprints',return_value=sources), \
                     patch.object(driver,'offline_state',return_value=driver.expected_offline(28,27)) as state, \
                     patch.object(driver,'load_credentials',return_value=dict(CREDS)) as credentials, \
                     patch.object(driver,'run_console',side_effect=replies) as console, \
                     patch.object(driver,'datetime',Clock),patch.object(driver,'total_deadline',return_value=nullcontext()), \
                     patch('sys.stdout',new_callable=io.StringIO) as stdout:
                    self.assertEqual(driver.main(args),int(failure))
                    raw=output.read_text();result=json.loads(raw)
                    self.assertNotIn('SECRET_SENTINEL',raw+stdout.getvalue())
                    self.assertEqual(result['queries_dispatched'],4 if failure else 9)
                    self.assertEqual(state.call_count,9 if failure else 20)
                    self.assertEqual(credentials.return_value,{})
                    self.assertEqual(result['current_public'],report['reentry_public'])
                    self.assertEqual(result['evidence_sha256'],driver.PINS)
                    if failure:
                        self.assertTrue(result['root_action_required']);self.assertNotIn('comparison',result)
                    else:
                        self.assertTrue(result['selected_fields_match'])
                        self.assertEqual(result['comparison']['persistence'],'partial_field_observation')
                    console.reset_mock();credentials.reset_mock()
                    self.assertEqual(driver.main(args),1)
                    self.assertEqual(output.read_text(),raw)
                    console.assert_not_called();credentials.assert_not_called()

    def test_actual_report_semantic_mutations_fail_even_with_test_digest_override(self):
        evidence=driver.read_evidence()
        mutations=[lambda r:r.update(status='failed'),lambda r:r.update(synthetic_events=True),
            lambda r:r.update(start_mode='normal_closed'),lambda r:r.update(root_fresh_process_attested=False),
            lambda r:r.update(prior_close=dict(epoch=24,complete=True,roles=['login','manager'])),
            lambda r:r.update(historical_tracked_tree_sha256={}),
            lambda r:r['steps'][1]['characters'][1].update(slot=0),
            lambda r:r['steps'][1]['characters'][1].update(type=1),
            lambda r:r['steps'][1].update(retry=1),lambda r:r['closes'][0].update(complete=False),
            lambda r:r['requests'].append(dict(method='POST',path='/api/pets/move',stage='observe',body={})),
            lambda r:next(x for x in r['requests'] if x['method']=='POST' and x['path']=='/api/characters/select')['body'].update(slot=0),
            lambda r:r['responses'][-1].update(status=500),
            lambda r:r['reentry_context'].update(retry=1),
            lambda r:r['reentry_context']['transport'].update(last_close=dict(epoch=25,complete=True,roles=['login','manager','zone'])),
            lambda r:r['reentry_context']['packet_counts'].update(**{'zone:send:131':1}),
            lambda r:r['last_public']['player'].update(gold=1),
            lambda r:r['reentry_public']['inventory']['pocket']['0'].update(count=2),
            lambda r:r['original_receipt_before'].update(extra=True),
            lambda r:r.update(original_reward_operation_sha256='0'*64),
            lambda r:r.update(journal_sha256_before='0'*64),
            lambda r:r['source_sha256_end'].update(**{'gateway/standalone.py':'0'*64}),
            lambda r:r['actual_loaded_static_sha256'].update(**{'/':'0'*64}),
            lambda r:r.update(loaded_gateway_commit=driver.OLD_LOADED_COMMIT)]
        for index,change in enumerate(mutations):
            altered=json.loads(evidence[driver.REENTRY]);change(altered)
            changed=dict(evidence);changed[driver.REENTRY]=json.dumps(altered).encode()
            pins=dict(driver.PINS);pins[driver.REENTRY]=driver.sha(changed[driver.REENTRY])
            # Only a negative-test override; never saved as an archive or a
            # production pin, and actual_game_server is inherited unchanged.
            with self.subTest(index=index),patch.object(driver,'PINS',pins), \
                 patch.object(driver,'REENTRY_SHA',pins[driver.REENTRY]),self.assertRaises(Exception):
                self.validate_actual(evidence=changed)

    def bridge_fixture(self):
        live = driver.reentry_helpers()
        raws = {p:(driver.ROOT / p).read_bytes() for p in driver.BRIDGE_PINS}
        reports = live.pinned_retry_bridge(raws)
        swap = json.loads(self.evidence[driver.SWAP])
        return live, raws, reports, swap

    def fresh_fixture(self, epoch=29):
        # Synthetic STRUCTURE fragments only: no actual_game_server flag,
        # no successful T308 report and no new report pin or archive output.
        live, raws, bridges, swap = self.bridge_fixture()
        state = copy.deepcopy(bridges[driver.CLOSURE]['state'])
        state.update(mode='standalone', phase='offline', epoch=epoch, retry=0,
            connected=False, ready=False, world=None, map=None, characters=[],
            character_selection=None, creation_operation=None, creation_previous=None,
            creation_unavailable=False, packet_counts={}, latest=[], pending=None,
            transition=None, transitions=[], dialog=None, dropped_old_updates=0,
            transport=dict(last_close=None, manager_login_result=None, zone_port=None,
                           zone_connections=0, handoffs=[]))
        report = dict(expected_offline_epoch=epoch, recovery_revision='T314',
            start_mode='fresh_after_retry_close', fresh_start_attested=True,
            root_fresh_process_attested=True, retry_close_bridge_sha256=dict(driver.BRIDGE_PINS),
            prior_close=None, offline_preflight=live.base.fresh_start_preflight(state,epoch),
            steps=[dict(step='offline_before', **live.reentry.safe_state(state))],
            loaded_gateway_commit='d'*40, loaded_gateway_sha256={'gateway/example.py':'e'*64},
            journal_sha256_before='f'*64, started_utc='2026-12-07T06:00:01+00:00',
            finished_utc='2026-12-07T06:00:04+00:00')
        boot = dict(tool='T310 root fresh watermark', status='observed',
            observed_utc='2026-12-07T06:00:00+00:00', post_count=0,
            root_fresh_process_attested=True, loaded_gateway_commit=report['loaded_gateway_commit'],
            loaded_gateway_sha256=copy.deepcopy(report['loaded_gateway_sha256']), state=state,
            journal=dict(journal_sha256=report['journal_sha256_before'], epoch_high_water=epoch,
                         tombstone=live.base.REWARD_ID, operation_sha256=live.OPERATION_SHA))
        return report, boot, bridges, live

    def test_fixed_actual_failure_cancel_closure_bridge_semantics_and_history(self):
        live, raws, reports, swap = self.bridge_fixture()
        history = {p:{'offline_test':'a'*64} for p in driver.BRIDGE_PINS}
        with patch.object(live, 'historical_retry_sources', return_value=history) as frozen:
            checked, sources = driver.retry_bridge(raws,live,swap)
        self.assertEqual(checked,reports); self.assertEqual(sources,history)
        frozen.assert_called_once_with(reports)
        self.assertEqual(checked[driver.FAILURE]['status'],'failed')
        self.assertEqual(checked[driver.CANCEL]['status'],'failed')
        self.assertEqual(checked[driver.CLOSURE]['state']['retry'],3)
        self.assertEqual(checked[driver.CLOSURE]['state']['transport']['last_close']['roles'],['login','manager'])
        for path in driver.BRIDGE_PINS:
            bad = dict(raws); bad[path] += b' '
            with self.subTest(path=path), self.assertRaises(Exception):
                driver.retry_bridge(bad,live,swap)

    def test_bridge_full_history_chronology_identity_and_operation_required(self):
        live, raws, reports, swap = self.bridge_fixture()
        mutations = [(driver.FAILURE,lambda r:r.update(journal_sha256_before='0'*64)),
            (driver.FAILURE,lambda r:r.update(protected_full_public_row_sha256='0'*64)),
            (driver.FAILURE,lambda r:r['prior_after_public']['player'].update(gold=1)),
            (driver.CANCEL,lambda r:r.update(started_utc='2026-12-07T04:00:00+00:00')),
            (driver.CLOSURE,lambda r:r.update(observed_utc='2026-12-07T04:00:00+00:00'))]
        for path,mutation in mutations:
            altered=copy.deepcopy(reports);mutation(altered[path])
            # Test the additional bridge linkage in isolation. Actual pins above
            # remain unchanged, and no altered report is serialized or written.
            with self.subTest(path=path), patch.object(live,'pinned_retry_bridge',return_value=altered), \
                 patch.object(live,'historical_retry_sources',return_value={}), self.assertRaises(Exception):
                driver.retry_bridge(raws,live,swap)

    def test_fresh_structure_uses_actual_epoch_and_no_prior_close(self):
        for epoch in (26,29,101):
            report,boot,bridges,live=self.fresh_fixture(epoch)
            original=copy.deepcopy((report,boot))
            self.assertEqual(driver.fresh_preflight(report,boot,bridges,live),epoch)
            self.assertIsNone(report['prior_close'])
            self.assertIsNone(boot['state']['transport']['last_close'])
            self.assertEqual((report,boot),original)
            self.assertNotIn('actual_game_server',report)
            self.assertNotEqual(boot['journal']['journal_sha256'],bridges[driver.CLOSURE]['journal_after_sha256'])

    def test_fresh_flags_bridge_identity_and_current_source_must_agree(self):
        report,boot,bridges,live=self.fresh_fixture()
        mutations=[('recovery_revision','T308'),('start_mode','normal_closed'),
            ('fresh_start_attested',False),('root_fresh_process_attested',False),
            ('retry_close_bridge_sha256',{}),('prior_close',dict(epoch=24,complete=True,roles=['login','manager']))]
        for key,value in mutations:
            changed=copy.deepcopy(report);changed[key]=value
            with self.subTest(key=key),self.assertRaises(Exception):
                driver.fresh_preflight(changed,boot,bridges,live)
        for key,value in [('post_count',1),('post_count',False),('loaded_gateway_commit','a'*40),
                          ('loaded_gateway_sha256',{}),('root_fresh_process_attested',False)]:
            changed=copy.deepcopy(boot);changed[key]=value
            with self.subTest(key=key),self.assertRaises(Exception):
                driver.fresh_preflight(report,changed,bridges,live)

    def test_fresh_raw_state_empty_watermark_and_reward_digest_required(self):
        report,boot,bridges,live=self.fresh_fixture()
        mutations=[lambda b:b['state'].update(epoch=25),lambda b:b['state'].update(retry=3),
            lambda b:b['state'].pop('world'),lambda b:b['state'].update(world={}),
            lambda b:b['state']['transport'].update(last_close=dict(epoch=24,complete=True,roles=['login','manager'])),
            lambda b:b['state']['transport'].update(zone_connections=1),
            lambda b:b['state'].update(packet_counts={'zone:send:131':0}),
            lambda b:b['state'].update(creation_last_result=None),
            lambda b:b['journal'].update(epoch_high_water=28),lambda b:b['journal'].update(epoch_high_water=True),
            lambda b:b['journal'].update(tombstone='other'),lambda b:b['journal'].update(operation_sha256='0'*64),
            lambda b:b['journal'].update(journal_sha256='0'*64),lambda b:b['journal'].update(raw_journal={})]
        for index,mutation in enumerate(mutations):
            changed=copy.deepcopy(boot);mutation(changed)
            with self.subTest(index=index),self.assertRaises(Exception):
                driver.fresh_preflight(report,changed,bridges,live)
        for value in (1,False):
            changed=copy.deepcopy(report);changed['steps'][0]['retry']=value
            with self.subTest(retry=value),self.assertRaises(Exception):
                driver.fresh_preflight(changed,boot,bridges,live)
        changed=copy.deepcopy(report);changed['offline_preflight']['no_connection_evidence']=1
        with self.assertRaises(Exception):driver.fresh_preflight(changed,boot,bridges,live)

    def test_fresh_observation_time_strictly_follows_closure_before_reentry(self):
        report,boot,bridges,live=self.fresh_fixture()
        for value in ('2026-12-07T04:00:00+00:00','2026-12-07T06:00:02+00:00','2026-12-07T06:00:00'):
            changed=copy.deepcopy(boot);changed['observed_utc']=value
            with self.subTest(time=value),self.assertRaises(Exception):
                driver.fresh_preflight(report,changed,bridges,live)

    def test_historical_swap_gateway_and_static_are_independent_of_new_current(self):
        report=json.loads(self.evidence[driver.SWAP])
        sources=copy.deepcopy(report['source_sha256_start'])
        sources.update(report['loaded_gateway_sha256'])
        sources['gateway/standalone.py']='d'*64
        sources['web/index.html']='e'*64
        with patch.object(driver.transport,'git_fingerprints',return_value=report['tool_tracked_tree_sha256']), \
             patch.object(driver,'gateway_fingerprints',return_value=report['loaded_gateway_sha256']), \
             patch.object(driver.transport,'t251',side_effect=AssertionError('old gateway must not read current bytes')):
            driver.historical_sources(report,driver.SWAP_COMMIT,sources,
                                      loaded_commit=driver.OLD_LOADED_COMMIT,current=False)
            with self.assertRaises(Exception):
                driver.historical_sources(report,driver.SWAP_COMMIT,sources,
                                          loaded_commit='d'*40,current=False)
            with self.assertRaises(Exception):
                driver.historical_sources(report,driver.SWAP_COMMIT,sources,
                                          loaded_commit=driver.OLD_LOADED_COMMIT,current=True)

    def test_historical_gateway_inventory_reads_full_commit_without_current_files(self):
        with patch.object(driver.transport.subprocess,'run',return_value=Mock(stdout=b'gateway/a.py\ngateway/b.py\n')) as process, \
             patch.object(driver.transport,'git_fingerprints',return_value={'gateway/a.py':'a'*64,'gateway/b.py':'b'*64}) as git, \
             patch.object(Path,'open',side_effect=AssertionError('no current gateway read')):
            self.assertEqual(driver.gateway_fingerprints('c'*40),git.return_value)
            self.assertEqual(process.call_args.args[0],['git','ls-tree','-r','--name-only','c'*40,'--','gateway/'])
            git.assert_called_once_with('c'*40,['gateway/a.py','gateway/b.py'])
        for raw in (b'',b'gateway/a.py\ngateway/a.py\n',b'web/index.html\n'):
            with self.subTest(raw=raw),patch.object(driver.transport.subprocess,'run',return_value=Mock(stdout=raw)), \
                 patch.object(driver.transport,'git_fingerprints') as git,self.assertRaises(Exception):
                driver.gateway_fingerprints('c'*40)
            git.assert_not_called()

    def test_transport_get_deadline_are_exact_shared_objects(self):
        self.assertIs(driver.offline_state, driver.previous.offline_state)
        self.assertIs(driver.total_deadline, driver.transport.total_deadline)
        self.assertIs(driver.QUERIES, driver.transport.QUERIES)
        self.assertEqual(driver.prior.TOTAL_TIMEOUT_SECONDS, 180)
        self.assertEqual(driver.MAX_REPORT_AGE_SECONDS, 1800)
        self.assertEqual(driver.transport.MAX_CONSOLE_BYTES, 2 * 1024 * 1024)

    def test_freshness_every_boundary_and_no_retry(self):
        for sample in range(20):
            guard = Mock(side_effect=[None] * sample + [ValueError('freshness')])
            sources, mocks = self.patches(guard=guard)
            result = {}
            with self.subTest(sample=sample), self.assertRaises(Exception):
                self.inspect(sources, mocks, result)
            self.assertLessEqual(mocks['run_console'].call_count, 9)
            self.assertEqual(result.get('queries_dispatched', 0), mocks['run_console'].call_count)
            self.assertNotIn('comparison', result)
            if sample == 0:
                mocks['load_credentials'].assert_not_called()
            else:
                self.assertEqual(mocks['load_credentials'].return_value, {})

    def test_each_dispatch_consumed_before_throw_and_no_partial_result(self):
        for index in range(9):
            sources, mocks = self.patches()
            result = {}
            calls = []
            def console(payload):
                calls.append(payload['query'])
                self.assertEqual(result['queries_dispatched'], len(calls))
                if len(calls) == index + 1:
                    raise driver.transport.transport_failure('ssh_timeout')
                return self.replies[len(calls) - 1]
            mocks['run_console'].side_effect = console
            with self.subTest(index=index), self.assertRaises(Exception):
                self.inspect(sources, mocks, result)
            self.assertEqual(len(calls), index + 1)
            self.assertEqual(mocks['offline_state'].call_count, 1 + 2 * (index + 1))
            self.assertNotIn('comparison', result)
            self.assertEqual(mocks['load_credentials'].return_value, {})

    def test_schema_and_counts_gate_data_dispatch(self):
        for index in range(3):
            replies = copy.deepcopy(self.replies)
            replies[index][driver.QUERY_PLAN[index][2]] = []
            sources, mocks = self.patches(replies=replies)
            with self.subTest(index=index), self.assertRaises(Exception):
                self.inspect(sources, mocks)
            self.assertEqual(mocks['run_console'].call_count, index + 1)

    def test_freshness_exact_1800_seconds_and_future_refused(self):
        now = datetime(2026, 12, 7, tzinfo=timezone.utc)
        report = dict(started_utc=now.isoformat(), finished_utc=now.isoformat())
        for seconds in (0, 1800):
            driver.freshness(report, now + timedelta(seconds=seconds))
        for seconds in (-0.000001, 1800.000001):
            with self.subTest(seconds=seconds), self.assertRaises(Exception):
                driver.freshness(report, now + timedelta(seconds=seconds))

    def test_unfrozen_actual_reentry_refused_before_credentials_or_http(self):
        with patch.object(driver, 'REENTRY', None), \
             patch.object(driver, 'offline_state') as state, \
             patch.object(driver, 'load_credentials') as credentials, \
             patch.object(driver, 'run_console') as console:
            for method in (driver.require_ready, driver.read_evidence, driver.source_fingerprints):
                with self.subTest(method=method.__name__), self.assertRaises(Exception):
                    method()
            state.assert_not_called(); credentials.assert_not_called(); console.assert_not_called()

    def test_import_help_digest_and_rejected_cli_are_inert(self):
        spec = importlib.util.spec_from_file_location('t310_inert_probe', Path(driver.__file__))
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path, 'open', side_effect=AssertionError('import read')):
            spec.loader.exec_module(module)
        with patch.object(driver, 'load_credentials', side_effect=AssertionError('secret')), \
             patch.object(driver, 'offline_state', side_effect=AssertionError('HTTP')), \
             patch.object(driver, 'read_evidence', side_effect=AssertionError('evidence')), \
             patch('sys.stdout', new_callable=io.StringIO) as stdout:
            with self.assertRaises(SystemExit) as exc:
                driver.main(['--help'])
            self.assertEqual(exc.exception.code, 0)
            with patch.object(driver, 'source_fingerprints', return_value={'offline_mock':'a'*64}):
                self.assertEqual(driver.main(['--print-source-digest']), 0)
            for args in ([], ['--read-o'], ['--read-only','--read-only'],
                         ['--print-source-digest', '--read-only']):
                self.assertEqual(driver.main(args), 1)
            self.assertNotIn('SECRET_SENTINEL', stdout.getvalue())


if __name__ == '__main__':
    unittest.main()
