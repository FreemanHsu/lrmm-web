"""T250 synthetic reports/SQL and mocked transports, never real connections."""
import _paths
from contextlib import ExitStack, nullcontext
import copy
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import itertools
import json
import re
import shlex
from pathlib import Path
import socket
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_starter_reward_save as driver
from starter_reward_journal import StarterRewardJournal
from starter_reward_snapshot import canonical_baseline
import test_starter_reward_snapshot as vectors
import test_starter_reward_journal as journal_vectors
import test_starter_reward_save_model as sql_vectors

SOURCES = {'gateway/standalone.py': 'a' * 64, 'web/index.html': 'b' * 64,
           'tests/browser/test_starter_reward_live.py': 'c' * 64}
COMMIT = 'c' * 40
NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)
CREDENTIALS = {k: 'SECRET_SENTINEL' for k in ('system_user', 'system_password', 'db_user', 'db_password')}


class DriverTests(unittest.TestCase):
    def evidence(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name).resolve() / 'synthetic-journal.json'
        live = driver.t248()
        journal = StarterRewardJournal(path)
        journal.prepare(journal_vectors.request('once'), canonical_baseline(vectors.snapshot()), vectors.manifest())
        journal.mark_may_have_sent('once', 50)
        journal.seal_source('once', 'entry_changed')
        journal.record_postcondition('once', vectors.destination(), 'destination_entry')
        destination_receipt = journal.get('once')
        journal.advance_epoch(12)
        initial_envelope = json.loads(path.read_bytes())
        journal.record_postcondition('once', vectors.destination(epoch=13, generation=1), 'reentry')
        reentry_receipt = journal.get('once')
        journal.advance_epoch(14)
        final_envelope = json.loads(path.read_bytes())
        def public(epoch):
            return live.public_snapshot(dict(epoch=epoch, ready=True, phase='online', retry=0,
                world=vectors.destination(epoch=epoch)['world']))
        operation = live.journal_evidence(json.loads(path.read_bytes()), 'once', reentry_receipt,
            public(13), intent=reentry_receipt['intent'], destination_receipt=destination_receipt,
            destination_public=public(11))
        states = [driver.expected_offline(12, 10, 2), driver.expected_offline(14, 13)]
        report = dict(tool='T248', status='passed', first_grant=True, actual_game_server=True,
            synthetic_events=False, ended_offline=True, source_hashes_stable=True, assets_stable=True,
            errors=[], exclusive_root_lease_attested=True, loaded_source_attested_by_root=True,
            fixed_target=driver.prior.FIXED_TARGET, commit_start=COMMIT, commit_end=COMMIT,
            source_sha256_start=SOURCES, source_sha256_end=SOURCES, source_digest=live.digest(SOURCES),
            assets={'/index.html': SOURCES['web/index.html']}, started_utc=(NOW-timedelta(minutes=2)).isoformat(),
            finished_utc=(NOW-timedelta(minutes=1)).isoformat(), journal_sha256='d'*64,
            requests=[dict(method='POST', path=p, stage='synthetic') for p in driver.POST_PATHS],
            reward_intent=reentry_receipt['intent'], journal_evidence=operation,
            destination_receipt=destination_receipt, destination_public=public(11),
            reentry_receipt=reentry_receipt, reentry_public=public(13),
            _initial_envelope=initial_envelope, _final_envelope=final_envelope,
            closes=[s['transport']['last_close'] for s in states],
            steps=[dict(s, step='normal_closed_cycle_'+str(i)) for i,s in enumerate(states)])
        live.hashes = lambda: copy.deepcopy(SOURCES)
        return report, live

    def validate(self, report, live):
        with patch.object(driver, 't248', return_value=live):
            return driver.validate_evidence(report, SOURCES, COMMIT, driver.expected_offline(14,13), NOW)

    def test_pinned_report_replays_full_both_stage_evidence_no_live_journal(self):
        report, live = self.evidence()
        with patch.object(Path, 'open', side_effect=AssertionError('no live journal read')):
            snapshot = self.validate(report, live)
        self.assertEqual(set(snapshot), set(driver.SNAPSHOT_KEYS))
        self.assertEqual(snapshot['epoch'], 13)
        self.assertTrue(driver.model.normalize_snapshot(snapshot)['complete'])

    def test_report_refuses_stale_failed_synthetic_source_close_and_evidence_drift(self):
        report, live = self.evidence()
        mutations = [
            lambda r:r.update(status='failed'), lambda r:r.update(synthetic_events=True),
            lambda r:r.update(ended_offline=False), lambda r:r.update(first_grant=False),
            lambda r:r.update(finished_utc=(NOW-timedelta(hours=1)).isoformat()),
            lambda r:r.update(finished_utc=(NOW+timedelta(seconds=1)).isoformat()),
            lambda r:r.update(commit_end='e'*40), lambda r:r.update(source_sha256_end={}),
            lambda r:r['closes'][1].update(epoch=12), lambda r:r['closes'][0].update(complete=False),
            lambda r:r['steps'][-1].update(retry=1), lambda r:r['steps'][-1].update(step='failure_closed'),
            lambda r:r['requests'].append(dict(method='POST',path='/api/login')),
            lambda r:r['reward_intent'].update(revision=99),
            lambda r:r['reentry_public']['player'].update(gold=1),
            lambda r:r['destination_receipt']['source'].update(observation_count=123),
            lambda r:r['journal_evidence']['postcondition']['reentry']['snapshot']['barriers']['pets'].update(complete=False),
        ]
        for i, mutate in enumerate(mutations):
            changed = copy.deepcopy(report); mutate(changed)
            with self.subTest(i=i), self.assertRaises(Exception):self.validate(changed, live)

    def recovery(self):
        report, live = self.evidence()
        observe = driver.t251()
        initial = report.pop('_initial_envelope')
        final = report.pop('_final_envelope')
        observed_receipt = report.pop('reentry_receipt')
        public = report.pop('reentry_public')
        operation = report.pop('journal_evidence')
        report.pop('journal_sha256')
        report.update(status='failed', failed_stage='logout',
            error={'type':'HarnessFailure','message':'Matching complete owned close required'},
            cleanup_error={'type':'HarnessFailure','message':'Owned epoch/retry changed'},
            root_action_required=True, ended_offline=False, closes=[], steps=[],
            commit_start=driver.RECOVERY_COMMIT, commit_end=driver.RECOVERY_COMMIT,
            started_utc=(NOW-timedelta(hours=2)).isoformat(),
            finished_utc=(NOW-timedelta(hours=1)).isoformat())
        def trace(paths, stages, cycle=None):
            rows=[dict(method='POST',path=p,stage=s) for p,s in zip(paths,stages)]
            rows.insert(0,dict(method='GET',path='/api/events',stage='login'))
            if cycle is not None:
                for row in rows:row['cycle']=cycle
            replies=[dict(path=p,stage=s,status=200) for p,s in zip(paths,stages)]
            replies.insert(0,dict(path='/api/events',stage='login',status=200))
            return rows,replies
        report['requests'],report['responses']=trace(driver.POST_PATHS[:5],['login','select','open','submit','logout'],0)
        current=dict(SOURCES, **{'tests/browser/test_starter_reward_live.py':'e'*64,
                               driver.RECOVERY_NEW_SOURCE:'f'*64})
        live.hashes=lambda:copy.deepcopy(current)
        observe.hashes=lambda:copy.deepcopy(current)
        observe.loaded_gateway_sources=lambda commit:{'gateway/standalone.py':SOURCES['gateway/standalone.py']}
        earlier=observe.prior_evidence(report,'once')
        _,comparison=observe.journal_evidence(final,earlier,initial['operations'][0],observed_receipt,public)
        before,after=driver.expected_offline(12,10,2),driver.expected_offline(14,13)
        observation=dict(tool='T251', status='observed', first_grant=False, observation_only=True,
            actual_game_server=True, synthetic_events=False, ended_offline=True,
            source_hashes_stable=True, assets_stable=True, errors=[],
            exclusive_root_lease_attested=True, loaded_source_attested_by_root=True,
            fixed_target=driver.prior.FIXED_TARGET, prior_report_sha256='1'*64,
            request_id='once', reward_intent=earlier['intent'], prior_receipts=earlier['receipts'],
            prior_may_have_sent_proven=True, prior_reentry_present=False,
            source_sha256_start=current, source_sha256_end=current, source_digest=live.digest(current),
            commit_start=COMMIT, commit_end=COMMIT, assets=report['assets'],
            loaded_gateway_commit=driver.RECOVERY_COMMIT,
            loaded_gateway_sha256=observe.loaded_gateway_sources(driver.RECOVERY_COMMIT),
            started_utc=(NOW-timedelta(minutes=2)).isoformat(), finished_utc=(NOW-timedelta(minutes=1)).isoformat(),
            prior_journal_sha256='2'*64, journal_sha256='3'*64,
            prior_journal_evidence=initial['operations'][0], journal_evidence=operation,
            prior_journal_metadata=observe.journal_metadata(initial), final_journal_metadata=observe.journal_metadata(final),
            observed_receipt=observed_receipt, reentry_receipt=observed_receipt, current_public=public,
            current_public_comparison=comparison, current_public_matches_stored_snapshot=True,
            stored_reentry_state='visible_targets_match', expected_offline_epoch=12,
            prior_close_attestation=dict(offline_epoch=12,connection_epoch=10,zone_connections=2,close=before['transport']['last_close']),
            closes=[after['transport']['last_close']], steps=[dict(before,step='offline_before',world_empty=True),
                dict(step='protected_actual02',epoch=13,retry=0),dict(after,step='normally_closed',world_empty=True)])
        observation['requests'],observation['responses']=trace(driver.POST_PATHS[5:],['login','select','logout'])
        return report,observation,live,observe,current

    def validate_recovery(self, values):
        report,observation,live,observe,current=values
        def committed(commit,paths):
            source=SOURCES if commit==driver.RECOVERY_COMMIT else current
            return {p:source[p] for p in paths}
        with patch.object(driver,'t248',return_value=live),patch.object(driver,'t251',return_value=observe), \
             patch.object(driver,'git_fingerprints',side_effect=committed), \
             patch.object(Path,'open',side_effect=AssertionError('no live journal or report open')), \
             patch.object(subprocess,'run',side_effect=AssertionError('no external process')):
            return driver.validate_recovery_evidence(report,observation,'1'*64,current,COMMIT,
                driver.expected_offline(14,13),NOW)

    def test_dual_report_old_failure_current_new_reentry_separate_source_builds(self):
        values=self.recovery()
        snapshot=self.validate_recovery(values)
        self.assertEqual(snapshot['epoch'],13)
        self.assertTrue(driver.model.normalize_snapshot(snapshot)['complete'])
        self.assertNotEqual(values[0]['commit_start'],values[1]['commit_start'])
        self.assertEqual(values[0]['commit_start'],values[1]['loaded_gateway_commit'])

    def test_observation_commit_independent_driver_freeze_without_observer_drift(self):
        report,observation,live,observe,current=self.recovery()
        observer_commit='ade53071c847508c14a75339bac6ad1a17cf616b'
        observation.update(commit_start=observer_commit,commit_end=observer_commit,
            source_sha256_start=copy.deepcopy(current),source_sha256_end=copy.deepcopy(current))
        driver_sources=dict(current, **{'tools/check_starter_reward_save.py':'8'*64})
        commits={driver.RECOVERY_COMMIT:SOURCES,observer_commit:copy.deepcopy(current),COMMIT:driver_sources}
        def frozen(commit,paths):return {p:commits[commit][p] for p in paths}
        def check():
            with patch.object(driver,'t248',return_value=live),patch.object(driver,'t251',return_value=observe), \
                 patch.object(driver,'git_fingerprints',side_effect=frozen) as git:
                result=driver.validate_recovery_evidence(report,observation,'1'*64,driver_sources,
                    COMMIT,driver.expected_offline(14,13),NOW)
                self.assertEqual([call.args[0] for call in git.call_args_list],
                                 [driver.RECOVERY_COMMIT,observer_commit,COMMIT])
                return result
        self.assertEqual(check()['epoch'],13)
        # Current observer and new commit agree, but old observed bytes do not.
        current['tests/browser/test_starter_reward_live.py']='9'*64
        driver_sources.update(current)
        with self.assertRaisesRegex(ValueError,'Current observer sources differ'):check()
        current['tests/browser/test_starter_reward_live.py']='e'*64
        driver_sources.update(current)
        commits[observer_commit]['tests/browser/test_starter_reward_live.py']='7'*64
        with self.assertRaisesRegex(ValueError,'Report committed source'):check()
        commits[observer_commit]['tests/browser/test_starter_reward_live.py']='e'*64
        commits[COMMIT]=dict(driver_sources, **{'tools/check_starter_reward_save.py':'0'*64})
        with self.assertRaisesRegex(ValueError,'Current tools differ'):check()
        observation.update(commit_start='HEAD',commit_end='HEAD')
        with self.assertRaises(Exception):check()

    def test_recovery_rejects_any_other_failure_or_post_sequence(self):
        values=self.recovery()
        mutations=[
            lambda r,o:r.update(failed_stage='submit'), lambda r,o:r.update(error={'type':'TimeoutError'}),
            lambda r,o:r.update(cleanup_error=None), lambda r,o:r.update(ended_offline=True),
            lambda r,o:r.update(reentry_public=o['current_public']),
            lambda r,o:r['requests'].append(dict(method='POST',path='/api/logout',stage='cleanup',cycle=0)),
            lambda r,o:r['requests'][-1].update(cycle=1),
            lambda r,o:r['responses'][-1].update(status=500),
            lambda r,o:o['requests'].append(dict(method='POST',path='/api/inventory/use-hp',stage='observe')),
            lambda r,o:o['requests'][-1].update(stage='cleanup'),
            lambda r,o:o['requests'][0].update(method='PUT'),
            lambda r,o:o['responses'][-1].update(stage='select'),
            lambda r,o:o.update(status='failed'), lambda r,o:o.update(prior_reentry_present=True),
            lambda r,o:o.update(prior_report_sha256='9'*64),
        ]
        for index,mutate in enumerate(mutations):
            r,o=copy.deepcopy(values[:2]);mutate(r,o)
            with self.subTest(index=index),self.assertRaises(Exception):self.validate_recovery((r,o,*values[2:]))

    def test_recovery_rejects_journal_identity_stage_receipt_and_close_tampering(self):
        values=self.recovery()
        mutations=[
            lambda r,o:o['prior_journal_metadata'].update(tombstone='another'),
            lambda r,o:o['final_journal_metadata'].update(epoch_high_water=15),
            lambda r,o:o['prior_journal_metadata'].update(epoch_high_water=11),
            lambda r,o:o['prior_journal_evidence']['source'].update(reason='restart'),
            lambda r,o:r['destination_receipt'].update(operation_revision=99),
            lambda r,o:r['destination_receipt'].update(journal_revision=9999),
            lambda r,o:o['journal_evidence']['request'].update(menu_revision=99),
            lambda r,o:o['journal_evidence']['postcondition']['destination_entry']['snapshot']['world']['player'].update(gold=1),
            lambda r,o:o['journal_evidence']['postcondition']['reentry']['snapshot']['barriers']['pets'].update(complete=False),
            lambda r,o:o['observed_receipt'].update(prior_session=True),
            lambda r,o:o['current_public']['player'].update(gold=1),
            lambda r,o:o['current_public_comparison'].update(current_barriers_inferred=True),
            lambda r,o:o['prior_close_attestation']['close'].update(epoch=11),
            lambda r,o:o['prior_close_attestation']['close'].update(roles=['login','manager','zone']),
            lambda r,o:o['closes'][0].update(complete=False),
            lambda r,o:o['steps'][0].update(retry=1),
            lambda r,o:o['steps'][-1].update(epoch=15),
            lambda r,o:o['steps'][0].update(world_empty=False),
            lambda r,o:o.update(journal_sha256=o['prior_journal_sha256']),
            lambda r,o:o.update(stored_reentry_state='mismatch'),
        ]
        for index,mutate in enumerate(mutations):
            r,o=copy.deepcopy(values[:2]);mutate(r,o)
            with self.subTest(index=index),self.assertRaises(Exception):self.validate_recovery((r,o,*values[2:]))

    def test_recovery_rejects_provenance_inventory_and_chronology_drift(self):
        values=self.recovery()
        mutations=[
            lambda r,o:r.update(commit_start='8'*40,commit_end='8'*40),
            lambda r,o:r['source_sha256_start'].pop('web/index.html'),
            lambda r,o:o.update(loaded_gateway_commit=COMMIT),
            lambda r,o:o['loaded_gateway_sha256'].update({'gateway/standalone.py':'9'*64}),
            lambda r,o:o.update(source_digest='9'*64),
            lambda r,o:o.update(commit_end='9'*40),
            lambda r,o:o.update(started_utc=(NOW-timedelta(hours=3)).isoformat()),
            lambda r,o:o.update(finished_utc=(NOW-timedelta(hours=1)).isoformat()),
            lambda r,o:o.update(finished_utc=(NOW+timedelta(seconds=1)).isoformat()),
            lambda r,o:o.update(finished_utc='2026-12-07T00:00:00'),
            lambda r,o:o['assets'].update({'/index.html':'9'*64}),
        ]
        for index,mutate in enumerate(mutations):
            r,o=copy.deepcopy(values[:2]);mutate(r,o)
            with self.subTest(index=index),self.assertRaises(Exception):self.validate_recovery((r,o,*values[2:]))

    def test_offline_connection_identity_allows_exact_two_zone_transfer_only(self):
        state=driver.expected_offline(12,10,2)
        self.assertEqual(driver.strict_offline(state,state),state)
        for key,value in [('epoch',11),('retry',True),('connected',True),('world',{})]:
            changed=copy.deepcopy(state);changed[key]=value
            with self.subTest(key=key),self.assertRaises(Exception):driver.strict_offline(changed,state)
        for args in [(12,11,2),(12,10,1),(12,10,True),(12,9,3)]:
            with self.subTest(args=args),self.assertRaises(ValueError):driver.expected_offline(*args)

    def test_report_bytes_hash_duplicate_keys_size_and_symlink_bound(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve(); (root/'var').mkdir()
        path = root/'var/report.json'; path.write_text('{"status":"synthetic"}')
        with patch.object(driver,'ROOT',root):
            self.assertEqual(driver.read_report(path,driver.sha(path.read_bytes())), {'status':'synthetic'})
            with self.assertRaises(ValueError):driver.read_report(path,'0'*64)
            path.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError):driver.read_report(path,driver.sha(path.read_bytes()))
            path.write_text(' ' * (driver.MAX_REPORT_BYTES + 1))
            with self.assertRaises(ValueError):driver.read_report(path,driver.sha(path.read_bytes()))
            link=root/'var/link.json';link.symlink_to(path)
            with self.assertRaises(ValueError):driver.read_report(link,'0'*64)

    def inspect(self, mutate_reply=None, mutate_state=None, mutate_sources=None):
        snapshot, data = sql_vectors.fixture()
        next(v for v in snapshot['world']['inventory']['pocket'].values() if v['item']==8326)['duration']=10800
        index=next(i for i,r in enumerate(data['rows']['u_item']) if r[1+driver.model.ITEM_COLUMNS.index('item_idx')]==8326)
        sql_vectors.set_field(data,'u_item','duration',10800,index)
        expected = driver.expected_offline(14,13)
        credentials = dict(CREDENTIALS)
        replies = [dict(npc_columns=data['table_rows'],tabular_rows=[])]
        replies += [dict(npc_columns=sql_vectors.grouped_metadata(data),tabular_rows=[])]
        replies += [dict(npc_columns=[],tabular_rows=data['counts_before'])]
        replies += [dict(npc_columns=[],tabular_rows=data['rows'][t]) for t in driver.model.TABLES]
        replies += [dict(npc_columns=[],tabular_rows=data['counts_after'])]
        replies = [dict(r,read_only=True,console_logged_out=True) for r in replies]
        if mutate_reply:mutate_reply(replies)
        result = dict(console_logged_out=False, selected_fields_match=False, inspection_complete=False)
        with ExitStack() as stack:
            sources_mock=stack.enter_context(patch.object(driver,'source_fingerprints',side_effect=mutate_sources or (lambda:SOURCES)))
            stack.enter_context(patch.object(driver,'offline_state',side_effect=mutate_state or (lambda:copy.deepcopy(expected))))
            credential_mock=stack.enter_context(patch.object(driver,'load_credentials',return_value=credentials))
            query_mock=stack.enter_context(patch.object(driver,'run_console',side_effect=replies))
            guard=stack.enter_context(patch.object(driver,'read_report'))
            try:
                driver.inspect_save(result,SOURCES,Path('/synthetic-private-doc'),expected,snapshot,guard)
                self.assertEqual(guard.call_count,20)
                self.assertEqual(sources_mock.call_count,40)
            except Exception as exc:
                return result,query_mock,credential_mock,credentials,exc
        return result,query_mock,credential_mock,credentials,None

    def test_nine_fixed_queries_guarded_both_sides_preserve_numeric_model_observations(self):
        result, queries, loader, credentials, error=self.inspect()
        self.assertIsNone(error)
        self.assertEqual([c.args[0]['query'] for c in queries.call_args_list],list(driver.QUERIES))
        self.assertEqual(len(result['offline_samples']),20)
        self.assertEqual(result['queries_dispatched'],9)
        self.assertEqual([step for step,_,_ in driver.QUERY_PLAN],
            ['tables','schemas','counts_before','data_u_hero','data_u_item',
             'data_u_hench_1','data_u_hero_quest','data_u_HeroSkill','counts_after'])
        self.assertTrue(result['selected_fields_match'])
        self.assertEqual(result['comparison']['stored']['u_hero'][0]['serial'],str(driver.model.SERIAL))
        self.assertEqual(result['comparison']['stored']['u_item'][0]['serial'],str(2**63+1))
        self.assertEqual(result['comparison']['persistence'],'partial_field_observation')
        self.assertIn('other_item_and_pet_duration_units_and_elapsed_time',result['comparison']['unknown'])
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))
        self.assertEqual(credentials,{})
        loader.assert_called_once()

    def test_all_twenty_offline_samples_stop_at_exact_budget(self):
        for sample_index in range(20):
            for changed in ('epoch','retry','connected'):
                calls=[0]
                def state():
                    value=driver.expected_offline(14,13)
                    if calls[0]==sample_index:
                        value[changed]=True if changed=='connected' else value[changed]+1
                    calls[0]+=1
                    return value
                with self.subTest(sample=sample_index,changed=changed):
                    result,queries,loader,credentials,error=self.inspect(mutate_state=state)
                    self.assertIsNotNone(error)
                    self.assertEqual(queries.call_count,min(sample_index//2,9))
                    if sample_index:self.assertEqual(credentials,{})
                    else:loader.assert_not_called()
                    self.assertNotIn('comparison',result)

    def test_each_query_failure_logout_or_read_only_stops_without_partial_results(self):
        for index in range(9):
            for failure in ('exception','logout','read_only'):
                def mutate(replies):
                    if failure=='exception':replies[index]=driver.transport_failure('ssh_timeout')
                    else:replies[index]['console_logged_out' if failure=='logout' else 'read_only']=False
                with self.subTest(index=index,failure=failure):
                    result,queries,_,credentials,error=self.inspect(mutate)
                    self.assertIsNotNone(error)
                    self.assertEqual(queries.call_count,index+1)
                    self.assertEqual(len(result['offline_samples']),2*(index+1)+1)
                    self.assertEqual(credentials,{})
                    for key in ('metadata','counts_before','counts_after','comparison'):
                        self.assertNotIn(key,result)

    def test_metadata_count_parse_and_logout_failures_stop_without_retry(self):
        cases = [
            (lambda r:r[0].update(npc_columns=[]),1),
            (lambda r:r[1]['npc_columns'][0].update(name='wrong'),2),
            (lambda r:r[2]['tabular_rows'][0].__setitem__(1,2),3),
            (lambda r:r[3].update(tabular_rows=[]),4),
            (lambda r:r[4]['tabular_rows'][0].__setitem__(2,None),5),
            (lambda r:r[0].update(console_logged_out=False),1),
            (lambda r:r[0].update(read_only=False),1),
            (lambda r:r[0].update(npc_columns=[{}]*1867),1),
            (lambda r:r[8]['tabular_rows'][1].__setitem__(1,0),9),
        ]
        for mutation,count in cases:
            with self.subTest(count=count):
                result,queries,_,credentials,error=self.inspect(mutation)
                self.assertIsNotNone(error);self.assertEqual(queries.call_count,count)
                self.assertFalse(result['selected_fields_match']);self.assertNotIn('comparison',result)
                self.assertEqual(credentials,{})

    def test_offline_or_source_drift_before_or_after_query_fails_closed(self):
        for changed in ('epoch','retry','connected','close','source'):
            calls=[0]
            def state():
                calls[0]+=1; value=driver.expected_offline(14,13)
                if calls[0]>=3:
                    if changed=='epoch':value['epoch']=16
                    if changed=='retry':value['retry']=1
                    if changed=='connected':value['connected']=True
                    if changed=='close':value['transport']['last_close']['roles']=['login']
                return value
            def source():
                return {} if changed=='source' and calls[0]>=3 else SOURCES
            with self.subTest(changed=changed):
                result,queries,_,credentials,error=self.inspect(mutate_state=state,mutate_sources=source)
                self.assertIsNotNone(error);self.assertEqual(queries.call_count,1)
                self.assertNotIn('comparison',result);self.assertEqual(credentials,{})

    def test_initial_offline_failure_never_loads_credentials(self):
        _,queries,loader,_,error=self.inspect(mutate_state=lambda:{})
        self.assertIsNotNone(error);queries.assert_not_called();loader.assert_not_called()

    def test_query_timeout_post_guard_still_runs_credentials_clear_no_retry(self):
        def timeout(replies):replies[0]=TimeoutError('SECRET_SENTINEL')
        result,queries,_,credentials,error=self.inspect(timeout)
        self.assertIsInstance(error,TimeoutError)
        self.assertEqual(queries.call_count,1)
        self.assertEqual(len(result['offline_samples']),3)
        self.assertEqual(credentials,{})
        self.assertFalse(result['console_logged_out'])
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))

    def test_post_attempt_guard_failure_does_not_erase_console_cause(self):
        diagnostic=driver.transport_failure('ssh_timeout').diagnostic
        def failure(replies):replies[0]=driver.ConsoleFailure(diagnostic)
        states=iter([driver.expected_offline(14,13),driver.expected_offline(14,13),{}])
        result,queries,_,credentials,error=self.inspect(failure,mutate_state=lambda:next(states))
        self.assertIsNotNone(error)
        self.assertEqual(result['console_diagnostic'],diagnostic)
        self.assertFalse(result['console_logged_out'])
        self.assertEqual(queries.call_count,1);self.assertEqual(credentials,{})

    def test_mismatch_preserves_actual_fields_and_unknown_without_success(self):
        def changed(replies):
            index=driver.model.HERO_COLUMNS.index('now_zone_x')+2
            replies[3]['tabular_rows'][0][index]+=1
        result,queries,_,credentials,error=self.inspect(changed)
        self.assertIsNone(error);self.assertEqual(queries.call_count,9)
        self.assertEqual(result['status'],'selected_fields_observed')
        self.assertFalse(result['selected_fields_match'])
        self.assertEqual(result['comparison']['state'],'mismatch')
        self.assertEqual(result['comparison']['stored']['u_hero'][0]['now_zone_x'],91)
        self.assertTrue(result['comparison']['unknown']);self.assertEqual(credentials,{})

    def test_main_sanitizes_timeout_retains_failure_and_refuses_overwrite(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        root=Path(folder.name).resolve();out=root/'var/result.json'
        args=['--exclusive-root-lease','--loaded-source-attested','--read-only',
              '--source-digest',driver.prior.source_digest(SOURCES),'--source-commit',COMMIT,
              '--reward-report-sha256','d'*64,'--setup-doc',str(root/'private.doc'),
              '--reward-report',str(root/'var/input.json'),'--output',str(out),
              '--expected-offline-epoch','14','--expected-close-epoch','13']
        report=dict(journal_sha256='d'*64,journal_evidence={'postcondition':{'reentry':{'snapshot':{'digest':'e'*64}}}})
        output=io.StringIO()
        with patch.object(driver.prior,'ROOT',root),patch.object(driver,'source_fingerprints',return_value=SOURCES), \
             patch.object(driver,'read_report',return_value=report), \
             patch.object(driver,'validate_evidence',return_value={}), \
             patch.object(driver,'total_deadline',return_value=nullcontext()) as deadline, \
             patch.object(driver,'inspect_save',side_effect=subprocess.TimeoutExpired('SECRET_SENTINEL',50)), \
             patch.object(driver,'load_credentials',side_effect=AssertionError('forbidden')), \
             patch.object(driver,'offline_state',side_effect=AssertionError('forbidden')), \
             patch.object(subprocess,'run',side_effect=AssertionError('forbidden')),patch('sys.stdout',output):
            self.assertEqual(driver.main(args),1)
            saved=json.loads(out.read_bytes())
            self.assertEqual(saved['status'],'failed');self.assertTrue(saved['root_action_required'])
            self.assertFalse(saved['selected_fields_match']);self.assertNotIn('comparison',saved)
            self.assertNotIn('SECRET_SENTINEL',out.read_text()+output.getvalue())
            deadline.assert_called_once()
            original=out.read_bytes()
            self.assertEqual(driver.main(args),1)
            self.assertEqual(out.read_bytes(),original)

    def test_main_fourth_query_failure_archives_safe_diagnostic_and_logout_state(self):
        _,data=sql_vectors.fixture()
        normal=[dict(read_only=True,console_logged_out=True,npc_columns=rows,tabular_rows=[])
                for rows in [data['table_rows'], sql_vectors.grouped_metadata(data)]]
        normal.append(dict(read_only=True,console_logged_out=True,npc_columns=[],
                           tabular_rows=data['counts_before']))
        for code,logged_out in [('query_failed',True),('console_timeout',False)]:
            with self.subTest(code=code),tempfile.TemporaryDirectory() as folder:
                root=Path(folder).resolve();out=root/'var/result.json'
                report=dict(finished_utc=datetime.now(timezone.utc).isoformat(),journal_sha256='d'*64,
                    journal_evidence={'postcondition':{'reentry':{'snapshot':{'digest':'e'*64}}}})
                diagnostic=dict(stage='query_result' if logged_out else 'query',code=code,
                    console_logged_in=True,console_logged_out=logged_out,received_bytes=500,
                    console_echo_disabled=True,console_echo_restored=True,query_command_sent=True,
                    last_prompt='login' if logged_out else 'other',query_done=logged_out,
                    query_exit_code=1 if logged_out else None,sql_error_code=1146 if logged_out else None)
                responses=normal+[dict(read_only=True,console_logged_out=logged_out,diagnostic=diagnostic)]
                credentials=dict(CREDENTIALS)
                args=['--exclusive-root-lease','--loaded-source-attested','--read-only',
                    '--source-digest',driver.prior.source_digest(SOURCES),'--source-commit',COMMIT,
                    '--reward-report-sha256','d'*64,'--setup-doc',str(root/'private.doc'),
                    '--reward-report',str(root/'var/input.json'),'--output',str(out),
                    '--expected-offline-epoch','14','--expected-close-epoch','13']
                with patch.object(driver.prior,'ROOT',root), \
                     patch.object(driver,'source_fingerprints',return_value=SOURCES), \
                     patch.object(driver,'read_report',return_value=report) as reports, \
                     patch.object(driver,'validate_evidence',return_value={}), \
                     patch.object(driver,'total_deadline',return_value=nullcontext()), \
                     patch.object(driver,'load_credentials',return_value=credentials), \
                     patch.object(driver,'offline_state',side_effect=lambda:driver.expected_offline(14,13)), \
                     patch.object(subprocess,'run',side_effect=[SimpleNamespace(returncode=0,stdout=json.dumps(r))
                          for r in responses]) as ssh,patch('sys.stdout',io.StringIO()) as output:
                    self.assertEqual(driver.main(args),1)
                saved=json.loads(out.read_bytes())
                self.assertEqual(saved['status'],'failed')
                self.assertEqual(saved['query_step'],'data_u_hero')
                self.assertEqual(saved['console_diagnostic'],diagnostic)
                self.assertEqual(saved['console_logged_out'],logged_out)
                self.assertEqual(saved['root_action_required'],not logged_out)
                self.assertEqual(saved['queries_dispatched'],4)
                self.assertEqual(saved['maximum_queries'],9)
                self.assertEqual(saved['query_sha256'],[driver.sha(sql.encode()) for sql in driver.QUERIES])
                self.assertEqual(len(saved['offline_samples']),9)
                self.assertEqual(ssh.call_count,4);self.assertEqual(reports.call_count,10)
                self.assertEqual(credentials,{})
                self.assertNotIn('SECRET_SENTINEL',out.read_text()+output.getvalue())
                self.assertNotIn('comparison',saved)

    def test_failure_diagnostic_is_strict_and_never_archives_remote_text(self):
        diagnostic=driver.transport_failure('ssh_timeout').diagnostic
        changes=[dict(diagnostic,raw='SECRET_SENTINEL'),dict(diagnostic,code='SECRET_SENTINEL'),
                 dict(diagnostic,received_bytes=True),dict(diagnostic,sql_error_code='1146 SECRET_SENTINEL'),
                 dict(diagnostic,query_exit_code=1),dict(diagnostic,stage=['query']),
                 dict(diagnostic,console_echo_disabled=1),
                 dict(diagnostic,console_echo_restored=True)]
        for changed in changes:
            reply=dict(read_only=True,console_logged_out=False,diagnostic=changed)
            with self.subTest(changed=changed),patch.object(subprocess,'run',
                    return_value=SimpleNamespace(returncode=0,stdout=json.dumps(reply))):
                with self.assertRaises(driver.ConsoleFailure) as caught:
                    driver.run_console(dict(CREDENTIALS,query=driver.QUERIES[0]))
                self.assertEqual(caught.exception.diagnostic['code'],'invalid_reply')
                self.assertNotIn('SECRET_SENTINEL',json.dumps(caught.exception.diagnostic))
        with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('SECRET_SENTINEL',50)):
            with self.assertRaises(driver.ConsoleFailure) as caught:
                driver.run_console(dict(CREDENTIALS,query=driver.QUERIES[0]))
            self.assertEqual(caught.exception.diagnostic['code'],'ssh_timeout')
            self.assertTrue(caught.exception.diagnostic['query_command_sent'])

    def test_help_digest_and_missing_optins_have_no_external_effects(self):
        with patch.object(driver,'source_fingerprints',return_value=SOURCES), \
             patch.object(driver,'load_credentials',side_effect=AssertionError('credentials forbidden')), \
             patch.object(driver,'offline_state',side_effect=AssertionError('network forbidden')), \
             patch.object(driver,'read_report',side_effect=AssertionError('report forbidden')), \
             patch.object(subprocess,'run',side_effect=AssertionError('process forbidden')), \
             patch('sys.stdout',io.StringIO()):
            self.assertEqual(driver.main([]),1)
            self.assertEqual(driver.main(['--read-only']),1)
            self.assertEqual(driver.main(['--print-source-digest','--read-only']),1)
            self.assertEqual(driver.main(['--observation-report','var/observe.json']),1)
            self.assertEqual(driver.main(['--observation-report-sha256','1'*64]),1)
            self.assertEqual(driver.main(['--print-source-digest']),0)
            with self.assertRaises(SystemExit) as stopped:driver.main(['--help'])
            self.assertEqual(stopped.exception.code,0)

    def test_recovery_main_rechecks_both_pinned_reports_and_preserves_loaded_build(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        root=Path(folder.name).resolve();out=root/'var/result.json'
        report,observation,*_=self.recovery()
        observation['finished_utc']=datetime.now(timezone.utc).isoformat()
        args=['--exclusive-root-lease','--loaded-source-attested','--read-only',
            '--source-digest',driver.prior.source_digest(SOURCES),'--source-commit',COMMIT,
            '--reward-report-sha256','1'*64,'--observation-report-sha256','4'*64,
            '--setup-doc',str(root/'private.doc'),'--reward-report',str(root/'var/reward.json'),
            '--observation-report',str(root/'var/observe.json'),'--output',str(out),
            '--expected-offline-epoch','14','--expected-close-epoch','13']
        def read(path,digest):return report if digest=='1'*64 else observation
        def inspect(result,sources,setup,expected,snapshot,guard):
            guard();guard()
            result.update(status='selected_fields_observed',inspection_complete=True,selected_fields_match=True)
        with patch.object(driver.prior,'ROOT',root),patch.object(driver,'source_fingerprints',return_value=SOURCES), \
             patch.object(driver,'read_report',side_effect=read) as reader, \
             patch.object(driver,'validate_recovery_evidence',return_value={}) as validator, \
             patch.object(driver,'validate_evidence',side_effect=AssertionError('normal mode forbidden')), \
             patch.object(driver,'total_deadline',return_value=nullcontext()), \
             patch.object(driver,'inspect_save',side_effect=inspect), \
             patch.object(driver,'load_credentials',side_effect=AssertionError('credentials forbidden')), \
             patch.object(driver,'offline_state',side_effect=AssertionError('network forbidden')),patch('sys.stdout',io.StringIO()):
            self.assertEqual(driver.main(args),0)
        self.assertEqual([call.args[1] for call in reader.call_args_list],['1'*64,'4'*64]*3)
        validator.assert_called_once()
        saved=json.loads(out.read_bytes())
        self.assertEqual(saved['evidence_mode'],'T248_logout_T251_new_reentry')
        self.assertEqual(saved['loaded_gateway_commit'],driver.RECOVERY_COMMIT)
        self.assertEqual(saved['source_commit_attested'],COMMIT)
        self.assertEqual(saved['observation_report_sha256'],'4'*64)
        self.assertEqual(saved['journal_sha256_attested'],observation['journal_sha256'])

    def test_git_source_verification_only_local_fixed_objects_and_generated_web(self):
        replies=[SimpleNamespace(stdout=b'gateway/a.py\ntools/a.py\n'),
                 SimpleNamespace(stdout=b'gateway bytes'),SimpleNamespace(stdout=b'tool bytes')]
        with patch.object(subprocess,'run',side_effect=replies) as process:
            actual=driver.git_fingerprints(COMMIT,['gateway/a.py','tools/a.py','web/generated.png'])
        self.assertEqual(actual,{'gateway/a.py':driver.sha(b'gateway bytes'),'tools/a.py':driver.sha(b'tool bytes')})
        self.assertEqual([c.args[0][:2] for c in process.call_args_list],[['git','ls-tree'],['git','show'],['git','show']])
        with patch.object(subprocess,'run',return_value=SimpleNamespace(stdout=b'')):
            with self.assertRaises(ValueError):driver.git_fingerprints(COMMIT,['tools/untracked.py'])
        with patch.object(subprocess,'run',side_effect=AssertionError('process forbidden')):
            for commit,paths in [('HEAD',['gateway/a.py']),(COMMIT,['../private'])]:
                with self.assertRaises(ValueError):driver.git_fingerprints(commit,paths)

    def test_import_is_inert_without_credentials_process_network_or_report_reads(self):
        spec=importlib.util.spec_from_file_location('t250_inert_import',driver.__file__)
        module=importlib.util.module_from_spec(spec)
        with patch.object(subprocess,'run',side_effect=AssertionError('process forbidden')), \
             patch.object(subprocess,'check_output',side_effect=AssertionError('process forbidden')), \
             patch.object(socket,'socket',side_effect=AssertionError('network forbidden')), \
             patch.object(Path,'read_bytes',side_effect=AssertionError('report read forbidden')), \
             patch.object(driver.prior,'load_credentials',side_effect=AssertionError('credentials forbidden')):
            spec.loader.exec_module(module)
        self.assertEqual(len(module.QUERY_PLAN),9)

    def test_console_adapter_fixed_query_credentials_stdin_only_and_redacted_errors(self):
        payload=dict(CREDENTIALS,query=driver.QUERIES[0])
        completed=SimpleNamespace(returncode=0,stdout='{}')
        with patch.object(subprocess,'run',return_value=completed) as run:
            self.assertEqual(driver.run_console(payload),{})
            argv=run.call_args.args[0]
            self.assertNotIn('SECRET_SENTINEL',json.dumps(argv))
            self.assertIn('SECRET_SENTINEL',run.call_args.kwargs['input'])
            self.assertEqual(run.call_args.kwargs['timeout'],50)
            for sql in ('SELECT 1;',driver.QUERIES[0]+' SELECT 2;', 'DELETE FROM gamedata.u_hero;'):
                with self.assertRaises(ValueError):driver.run_console(dict(payload,query=sql))
            self.assertEqual(run.call_count,1)
        with patch.object(subprocess,'run',return_value=SimpleNamespace(returncode=1,stdout='SECRET_SENTINEL')):
            with self.assertRaises(driver.ConsoleFailure) as caught:driver.run_console(payload)
            self.assertNotIn('SECRET_SENTINEL',str(caught.exception))


class FakeSocket:
    """Offline shell protocol model: no subprocess, terminal or SQL execution."""
    prompt=b'[root@test ~]# '
    def __init__(self, existing=False, overflow=False, sql_error=False, timeout=False,
                 setup_failure=None, setup_mode='wrong_marker', ready_failure=None,
                 restore_failure=False, tty_failure=False, split=False):
        self.sent=[];self.pending=[];self.closed=False
        self.existing=existing;self.overflow=overflow;self.sql_error=sql_error
        self.timeout=timeout;self.setup_failure=setup_failure;self.setup_mode=setup_mode
        self.ready_failure=ready_failure;self.restore_failure=restore_failure
        self.tty_failure=tty_failure;self.split=split
        self.values={};self.fragments=[];self.setup_count=0;self.events=[]
        self.ready_received=False;self.restore_received=False;self.queries=[]
        self.awaiting_password=False
    def settimeout(self,value):pass
    def connect(self,path):self.path=path
    def queue(self,data):
        self.pending.extend([bytes([byte]) for byte in data] if self.split else [data])
    def sendall(self,data):
        assert not self.pending, 'next send before prior marker/prompt consumed'
        text=data.decode().rstrip('\n');self.sent.append(text)
        if len(self.sent)==1:self.queue(self.prompt if self.existing else b'login: ')
        elif len(self.sent)==2:self.queue(b'Password: ')
        elif len(self.sent)==3:self.queue(self.prompt)
        elif text.startswith(('LRMM_Q=', 'LRMM_U=')):
            assignment, suffix=text.split(' && printf ',1)
            variable,literal=assignment.split('=',1)
            prefix='"$'+variable+'"'
            append=literal.startswith(prefix)
            if append:literal=literal[len(prefix):]
            fragment=shlex.split(literal)[0]
            self.fragments.append(fragment)
            self.values[variable]=(self.values.get(variable,'') if append else '')+fragment
            marker='LRMM_SETUP:'+str(self.setup_count)
            assert shlex.split(suffix)==['\\n'+marker+'\\n']
            self.events.append(marker)
            bad=self.setup_count==self.setup_failure
            self.setup_count+=1
            echo=text.encode()+b'\r\n'
            if bad:
                if self.setup_mode=='wrong_marker':self.queue(echo+b'LRMM_SETUP:999\r\n'+self.prompt)
                elif self.setup_mode=='no_prompt':self.queue(echo+marker.encode()+b'\r\n')
                elif self.setup_mode=='unknown_prompt':self.queue(echo+marker.encode()+b'\r\ncontinuation> ')
                elif self.setup_mode=='echo_only':self.queue(echo+self.prompt)
                elif self.setup_mode=='trailing_data':self.queue(echo+marker.encode()+b'\r\n'+self.prompt+b'\nunknown')
            else:self.queue(echo+marker.encode()+b'\r\n'+self.prompt)
        elif text.startswith('LRMM_TTY='):
            self.events.append('TTY_SAVED')
            self.queue((b'LRMM_TTY_SAVED\r\n' if not self.tty_failure else b'')+self.prompt)
        elif text.startswith('stty -echo'):
            self.events.append('READ_COMMAND');self.awaiting_password=True
            if self.ready_failure=='echo_only':self.queue(text.encode()+b'\r\n')
            elif self.ready_failure=='set_first':self.queue(b'LRMM_CREDENTIAL_SET\r\n'+self.prompt)
            elif self.ready_failure=='prompt_after':self.queue(b'LRMM_CREDENTIAL_READY\r\n'+self.prompt)
            elif self.ready_failure=='missing':pass
            else:self.queue(b'\r\nLRMM_CREDENTIAL_READY\r\n')
        elif self.awaiting_password:
            assert self.ready_received, 'password sent before READY received'
            self.awaiting_password=False;self.events.append('PASSWORD')
            if not self.restore_failure:self.queue(b'\r\nLRMM_CREDENTIAL_SET\r\n'+self.prompt)
        elif text.startswith('mysql -u'):
            assert self.restore_received, 'query sent before TTY restore confirmed'
            self.events.append('QUERY');self.queries.append(self.values['LRMM_Q'])
            if self.timeout:pass
            elif self.overflow:self.pending.extend([b'x'*16384]*129)
            else:self.queue((b'ERROR 1146 (42S02): SECRET_SENTINEL command echo\n' if self.sql_error else b'')+b'2470\t1\t7716319698333339649\nLRMM_QUERY_DONE:'+ (b'1' if self.sql_error else b'0')+b'\n'+self.prompt)
        elif text=='exit':self.events.append('EXIT');self.queue(b'login: ')
        else:raise AssertionError('unexpected synthetic input')
    def recv(self,size):
        if self.pending:
            chunk=self.pending.pop(0)
            if not self.pending:
                if self.awaiting_password and not self.ready_failure:self.ready_received=True
                if self.events and self.events[-1]=='PASSWORD' and not self.restore_failure:self.restore_received=True
            return chunk
        raise socket.timeout()
    def close(self):self.closed=True


class RemoteOwnershipTests(unittest.TestCase):
    def execute(self, fake, query=None, db_user=None):
        output=io.StringIO()
        payload=dict(CREDENTIALS,query=query or driver.QUERIES[0])
        if db_user is not None:payload['db_user']=db_user
        with patch.object(socket,'socket',return_value=fake), \
             patch('time.monotonic',side_effect=itertools.count(0,.001)), \
             patch('time.sleep',side_effect=AssertionError('no fixed sleeps')),patch('sys.stdout',output):
            exec(driver.REMOTE.replace('PAYLOAD',repr(payload),1),{})
        return json.loads(output.getvalue())

    def test_all_fixed_queries_reassemble_exactly_in_short_confirmed_commands(self):
        self.assertEqual(len(driver.QUERY_PLAN),9)
        for name,sql,_ in driver.QUERY_PLAN:
            with self.subTest(query=name):
                fake=FakeSocket(split=True)
                result=self.execute(fake,sql)
                self.assertTrue(result['console_logged_out'])
                self.assertEqual(fake.queries,[sql])
                self.assertEqual(fake.values['LRMM_Q'],sql)
                self.assertTrue(all(len(f)<=48 for f in fake.fragments))
                commands=[x for x in fake.sent[3:] if x!=CREDENTIALS['db_password']]
                self.assertTrue(all(len((x+'\n').encode())<=192 for x in commands))
                final=next(x for x in commands if x.startswith('mysql '))
                self.assertNotIn(sql,final)
                self.assertIn('-e "$LRMM_Q"',final)
                self.assertEqual(fake.events,
                    ['LRMM_SETUP:'+str(i) for i in range(fake.setup_count)]+
                    ['TTY_SAVED','READ_COMMAND','PASSWORD','QUERY','EXIT'])

    def test_shell_quote_expansion_and_unicode_still_obey_command_byte_cap(self):
        username="'\"$()`\\;界"*100
        fake=FakeSocket();result=self.execute(fake,db_user=username)
        self.assertTrue(result['console_logged_out'])
        self.assertEqual(fake.values['LRMM_U'],username)
        self.assertTrue(all(len((x+'\n').encode())<=192 for x in fake.sent[3:]))
        self.assertTrue(all(len(f)<=48 for f in fake.fragments))

    def test_fragment_failure_never_resends_or_sends_password_query_or_exit(self):
        sql=driver.model.METADATA_GROUP_QUERY
        for mode in ('wrong_marker','no_prompt','unknown_prompt','echo_only','trailing_data'):
            with self.subTest(mode=mode):
                fake=FakeSocket(setup_failure=3,setup_mode=mode)
                result=self.execute(fake,sql)
                diagnostic=driver.checked_diagnostic(result['diagnostic'])
                self.assertEqual(diagnostic['stage'],'sql_setup')
                self.assertEqual(diagnostic['code'],'console_timeout')
                self.assertFalse(diagnostic['query_command_sent'])
                self.assertEqual(fake.setup_count,4)
                self.assertEqual(len(set(fake.sent[3:])),4)
                self.assertEqual(fake.queries,[])
                self.assertNotIn('PASSWORD',fake.events)
                self.assertNotIn('exit',fake.sent);self.assertTrue(fake.closed)

    def test_no_password_without_independent_ready_and_no_sql_without_restore(self):
        for failure in ('missing','echo_only','set_first','prompt_after'):
            with self.subTest(failure=failure):
                fake=FakeSocket(ready_failure=failure)
                result=self.execute(fake)
                self.assertEqual(result['diagnostic']['stage'],'credential_ready')
                self.assertFalse(result['diagnostic']['console_echo_disabled'])
                self.assertFalse(result['diagnostic']['query_command_sent'])
                self.assertNotIn('PASSWORD',fake.events)
                self.assertEqual(fake.queries,[]);self.assertNotIn('exit',fake.sent)
        fake=FakeSocket(restore_failure=True);result=self.execute(fake)
        self.assertTrue(result['diagnostic']['console_echo_disabled'])
        self.assertFalse(result['diagnostic']['console_echo_restored'])
        self.assertFalse(result['diagnostic']['query_command_sent'])
        self.assertEqual(fake.events.count('PASSWORD'),1)
        self.assertEqual(fake.queries,[]);self.assertNotIn('exit',fake.sent)

    def test_tty_save_failure_stops_before_echo_password_and_sql(self):
        fake=FakeSocket(tty_failure=True);result=self.execute(fake)
        self.assertEqual(result['diagnostic']['stage'],'sql_setup')
        self.assertFalse(result['diagnostic']['console_echo_disabled'])
        self.assertFalse(result['diagnostic']['query_command_sent'])
        self.assertNotIn('READ_COMMAND',fake.events)
        self.assertNotIn('PASSWORD',fake.events)
        self.assertEqual(fake.queries,[]);self.assertNotIn('exit',fake.sent)

    def test_sql_send_error_consumes_dispatch_without_retry_or_blind_exit(self):
        fake=FakeSocket();original=fake.sendall
        def send(data):
            if data.startswith(b'mysql '):
                fake.sent.append(data.decode().rstrip('\n'))
                raise OSError('SECRET_SENTINEL')
            original(data)
        with patch.object(fake,'sendall',side_effect=send):result=self.execute(fake)
        self.assertTrue(result['diagnostic']['query_command_sent'])
        self.assertTrue(result['diagnostic']['console_echo_restored'])
        self.assertEqual(result['diagnostic']['code'],'transport_error')
        self.assertEqual(sum(x.startswith('mysql ') for x in fake.sent),1)
        self.assertNotIn('exit',fake.sent)
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))

    def test_existing_shell_zero_query_zero_exit(self):
        fake=FakeSocket(existing=True)
        result=self.execute(fake)
        self.assertEqual(result['diagnostic']['code'],'existing_console_refused')
        self.assertFalse(result['diagnostic']['console_logged_in'])
        self.assertEqual(fake.sent,['']);self.assertTrue(fake.closed)

    def test_owned_normal_console_logged_out_and_exact_integer_preserved(self):
        fake=FakeSocket();result=self.execute(fake)
        self.assertTrue(result['console_logged_out']);self.assertTrue(result['read_only'])
        self.assertEqual(result['tabular_rows'][0][-1],7716319698333339649)
        self.assertEqual(fake.sent[-1],'exit');self.assertTrue(fake.closed)
        self.assertEqual(sum('mysql -u' in s for s in fake.sent),1)

    def test_overflow_closes_transport_without_blind_logout_or_retry(self):
        fake=FakeSocket(overflow=True)
        result=self.execute(fake)
        self.assertEqual(result['diagnostic']['code'],'console_limit')
        self.assertGreater(result['diagnostic']['received_bytes'],driver.MAX_CONSOLE_BYTES)
        self.assertLessEqual(result['diagnostic']['received_bytes'],driver.MAX_CONSOLE_BYTES+16384)
        self.assertFalse(result['console_logged_out'])
        self.assertNotIn('exit',fake.sent);self.assertTrue(fake.closed)
        self.assertEqual(sum('mysql -u' in s for s in fake.sent),1)

    def test_known_sql_error_normal_logout_then_failure(self):
        fake=FakeSocket(sql_error=True)
        result=self.execute(fake)
        self.assertEqual(result['diagnostic']['code'],'query_failed')
        self.assertEqual(result['diagnostic']['sql_error_code'],1146)
        self.assertEqual(result['diagnostic']['query_exit_code'],1)
        self.assertTrue(result['diagnostic']['query_done'])
        self.assertTrue(result['console_logged_out'])
        self.assertEqual(result['diagnostic']['last_prompt'],'login')
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))
        self.assertEqual(fake.sent[-1],'exit');self.assertTrue(fake.closed)

    def test_unknown_python_error_is_fixed_internal_without_exception_text(self):
        fake=FakeSocket()
        with patch.object(fake,'recv',side_effect=RuntimeError('SECRET_SENTINEL')):
            result=self.execute(fake)
        self.assertEqual(result['diagnostic']['code'],'internal')
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))
        self.assertEqual(fake.sent,['']);self.assertTrue(fake.closed)

    def test_query_timeout_closes_without_blind_exit_or_retry(self):
        fake=FakeSocket(timeout=True)
        result=self.execute(fake)
        self.assertEqual(result['diagnostic']['code'],'console_timeout')
        self.assertEqual(result['diagnostic']['stage'],'query')
        self.assertFalse(result['console_logged_out'])
        self.assertNotIn('exit',fake.sent);self.assertTrue(fake.closed)
        self.assertEqual(sum('mysql -u' in s for s in fake.sent),1)


if __name__=='__main__':unittest.main()
