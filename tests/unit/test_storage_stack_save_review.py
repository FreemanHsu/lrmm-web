"""Offline pinned evidence review; no actual console, credentials or registry."""
import _paths
import copy
import io
import json
from pathlib import Path
import socket
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import review_storage_stack_save as r
import review_storage_gold_save as gold


class ReviewTests(unittest.TestCase):
    def test_archived_inventories_are_independent_of_current_driver_imports(self):
        for driver, archived in ((r.original, r.T507_SOURCES), (gold.driver, gold.T520_SOURCES)):
            self.assertIn('gateway/remote_presence.py', driver.SOURCE_NAMES)
            self.assertNotIn('gateway/remote_presence.py', archived)
        report = r.read_original()
        sources = report['source_sha256_start']
        sources['gateway/remote_presence.py'] = sources.pop('gateway/entry.py')
        self.assertEqual(len(sources), 35)
        with self.assertRaisesRegex(ValueError, 'Exact original source35'):
            r.verify_historical_sources(report)
        result = gold.review(gold.ROOT / 'docs/evidence/t520-gold-save-01.json')
        self.assertEqual(result['source_count'], 38)
        self.assertTrue(result['source_git_verified'])
        self.assertFalse(result['source_current_verified'])

    def test_actual_failed_report_replays_without_changing_original_or_serials(self):
        original=r.read_original();before=copy.deepcopy(original)
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')), \
             patch.object(r.original.prior,'load_credentials',side_effect=AssertionError('credentials forbidden')), \
             patch.object(r.original,'persistent_epoch',side_effect=AssertionError('registry forbidden')), \
             patch.object(r.original,'run_console',side_effect=AssertionError('console forbidden')):
            result=r.review()
        self.assertEqual(original,before)
        self.assertEqual(r.read_original(),before)
        self.assertEqual(result['status'],'selected_fields_reviewed_offline')
        self.assertEqual(result['original_status'],'failed')
        self.assertFalse(result['original_inspection_complete']);self.assertFalse(result['original_report_modified'])
        self.assertTrue(result['original_normal_console_logout_verified'])
        self.assertEqual(result['original_complete_query_count'],11)
        self.assertEqual(result['historical_source_verification']['source_file_count'],35)
        self.assertTrue(result['selected_fields_match']);self.assertEqual(result['new_sql_queries'],0)
        compared=result['comparison']
        self.assertEqual(compared['state'],'compared_fields_match')
        self.assertEqual(compared['items'][0]['serial'],'0')
        self.assertEqual(compared['selected_inventory'][0]['serial'],'0')
        self.assertEqual(compared['diagnostics']['cross_domain_duplicate_serials'],['0'])
        self.assertEqual(compared['items'][0]['count'],2)
        self.assertEqual(compared['selected_inventory'][0]['count'],8)
        self.assertEqual(compared['store']['last_store_time'],dict(is_null=False,unix_seconds=1796665079))
        self.assertEqual(compared['items'][0]['last_check_time'],dict(is_null=False,unix_seconds=1796664486))
        self.assertFalse(compared['limits']['transaction_atomicity_verified'])
        self.assertFalse(compared['limits']['crash_durability_verified'])
        self.assertFalse(compared['limits']['pet_storage_sql_verified'])
        self.assertNotIn('"id_idx":',json.dumps(result))

    def test_only_known_serial_columns_accept_canonical_u64_decimal_strings(self):
        report=r.read_original()
        for step,column in r.SERIAL_COLUMNS.items():
            for good in ('0',str(2**64-1)):
                value=copy.deepcopy(report);value['step_observations'][step]['rows'][0][column]=good
                self.assertEqual(r.decode_observations(value)[step][0][column],int(good))
            for bad in (-1,0,True,False,None,'-1','+1','01',' 1','1 ','1.0','1e1',str(2**64),'1'*100):
                value=copy.deepcopy(report);value['step_observations'][step]['rows'][0][column]=bad
                with self.subTest(step=step,bad=bad),self.assertRaises(ValueError):r.decode_observations(value)
        for bad in ('8',True,False,2**64,-2**63-1,8.0):
            value=copy.deepcopy(report);value['step_observations']['bag']['rows'][0][4]=bad
            with self.subTest(nonserial=bad),self.assertRaises(ValueError):r.decode_observations(value)

    def test_missing_malformed_and_noncomplete_result_frames_refused(self):
        mutations=[lambda v:v['step_observations'].pop('items'),
            lambda v:v['step_observations'].update(extra={}),
            lambda v:v['step_observations']['items'].update(result_frame='missing_done'),
            lambda v:v['step_observations']['items'].update(row_count=True),
            lambda v:v['step_observations']['items'].update(row_count=2),
            lambda v:v['step_observations']['items'].update(rows=None),
            lambda v:v['step_observations']['items']['rows'][0].append(0),
            lambda v:v['step_observations']['items']['rows'][0].pop()]
        for index,mutate in enumerate(mutations):
            value=r.read_original();mutate(value)
            with self.subTest(index=index),self.assertRaises(ValueError):r.decode_observations(value)

    def test_original_failure_and_complete_normal_logout_must_remain_explicit(self):
        mutations=[lambda v:v.update(status='passed'),lambda v:v.update(inspection_complete=True),
            lambda v:v.update(console_logged_out=False),lambda v:v.update(root_action_required=True),
            lambda v:v.update(console_completed_steps=10),lambda v:v.update(console_sessions_started=2),
            lambda v:v.update(retries=True),lambda v:v.update(game_actions=True),
            lambda v:v['console_diagnostic'].update(console_logged_out=False),
            lambda v:v['console_diagnostic'].update(last_prompt='shell'),
            lambda v:v['console_diagnostic'].update(query_exit_code=1),
            lambda v:v['console_diagnostic'].update(sql_error_code=1064),
            lambda v:v['console_diagnostic'].update(code='console_timeout')]
        for index,mutate in enumerate(mutations):
            value=r.read_original();mutate(value)
            with self.subTest(index=index),self.assertRaises(ValueError):r.validate_envelope(value)

    def test_source_query_baseline_and_local_guard_drift_refused(self):
        mutations=[lambda v:v.update(source_commit='a'*40),lambda v:v.update(source_digest='0'*64),
            lambda v:v['query_sha256'].__setitem__(0,'0'*64),
            lambda v:v.update(baseline_report_sha256='0'*64),
            lambda v:v['fixed_target'].update(slot=1),
            lambda v:v['offline_evidence'].update(epoch=127),
            lambda v:v['registry_before'].update(sha256='0'*64),
            lambda v:v['local_guard_samples'].pop(),
            lambda v:v['local_guard_samples'][-1].update(epoch_high_water=127)]
        for index,mutate in enumerate(mutations):
            value=r.read_original();mutate(value)
            with self.subTest(index=index),self.assertRaises(ValueError):r.validate_envelope(value)
        value=r.read_original();value['source_sha256_start'].pop(next(iter(value['source_sha256_start'])))
        with self.assertRaises(ValueError):r.verify_historical_sources(value)
        value=r.read_original()
        with patch.object(r.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=b'different committed bytes')):
            with self.assertRaises(ValueError):r.verify_historical_sources(value)

    def test_duplicate_addresses_and_invalid_item_values_rejected_after_decode(self):
        for field,slotcol in (('items',2),('bag',3)):
            value=r.read_original();rows=value['step_observations'][field]['rows'];rows.append(rows[0].copy())
            value['step_observations'][field]['row_count']=2
            marker=4752 if field=='items' else 4753
            for key in ('counts_before','counts_after'):
                next(v for v in value['step_observations'][key]['rows'] if v[0]==marker)[1]=2
            decoded=r.decode_observations(value)
            with self.assertRaises(ValueError):r.model.compare(decoded)
            rows[1][slotcol]=4
            compared=r.model.compare(r.decode_observations(value))
            self.assertEqual(compared['state'],'mismatch')  # Repeated serial allowed; extra asset not hidden.
            self.assertEqual(len(compared['items' if field=='items' else 'selected_inventory']),2)
        for field,column,bad in [('items',3,-1),('bag',4,None),('items',4,256),('hero',0,'0')]:
            value=r.read_original();value['step_observations'][field]['rows'][0][column]=bad
            with self.subTest(field=field,bad=bad),self.assertRaises(ValueError):r.model.compare(r.decode_observations(value))

    def test_reader_rejects_wrong_fixed_report_digest(self):
        with patch.object(r.original,'read_json',return_value=({},'0'*64)):
            with self.assertRaises(ValueError):r.read_original()
        # The strict underlying bounded reader rejects altered bytes before parsing.
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder).resolve()/'synthetic.json';path.write_bytes(b'{}')
            with self.assertRaises(ValueError):r.original.read_json(path,100,r.REPORT_SHA)

    def test_help_and_refused_arbitrary_input_are_inert(self):
        with patch.object(r,'review') as review,patch('sys.stdout',new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as e:r.main(['--help'])
            self.assertEqual(e.exception.code,0)
            for args in ([],['--input','other.json'],['--output','a.json','--output','b.json'],['--query','SELECT 1']):
                self.assertEqual(r.main(args),1)
            review.assert_not_called()

    def test_independent_output_is_fresh_and_does_not_claim_original_success(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder).resolve()/'review.json'
            result=dict(status='selected_fields_reviewed_offline',selected_fields_match=True,
                        original_status='failed',new_sql_queries=0)
            with patch.object(r.original.prior,'validate_output',return_value=path), \
                 patch.object(r,'review',return_value=result),patch('sys.stdout',new_callable=io.StringIO):
                self.assertEqual(r.main(['--output',str(path)]),0)
                saved=path.read_bytes();self.assertEqual(json.loads(saved),result)
                self.assertEqual(r.main(['--output',str(path)]),1)
                self.assertEqual(path.read_bytes(),saved)


if __name__=='__main__':unittest.main()
