"""T121 offline plan tests. Future reports are IN-MEMORY FICTIONS, not live evidence.

Never call any main, browser, gateway, SQL, credentials, or report output path.
"""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'browser/test_inventory_transfer_merge_live.py'
spec = importlib.util.spec_from_file_location('merge_plan', SOURCE)
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)


def body():
    return dict(epoch=10, request_id='new-merge-fixture', source_slot=79, target_slot=18, count=1,
                expected_source=plan.item(79, 1), expected_target=plan.item(18, 985))


class MergePlanTests(unittest.TestCase):
    def authorize(self, row, stage='merge', bodies=None, completed=None, mode='merge'):
        return plan.authorized_transfer(row, stage, mode, 10, bodies or {}, completed or [], 't118-split-once')

    def test_exact_merge_once(self):
        self.assertTrue(self.authorize(body()))
        self.assertFalse(self.authorize(body(), bodies={'merge': body()}))
        for key, value in [('source_slot', 18), ('target_slot', 79), ('count', 2), ('count', True),
                           ('epoch', 9), ('epoch', True), ('request_id', 't118-split-once')]:
            row = body(); row[key] = value
            self.assertFalse(self.authorize(row), key)

    def test_only_full_ordinary_records(self):
        for key, value in [('duration', 1), ('count', 2), ('item', 806), ('option', True), ('extra', 0)]:
            row = body(); row['expected_source'][key] = value
            self.assertFalse(self.authorize(row), key)
        row = body(); row['expected_target'] = None
        self.assertFalse(self.authorize(row))

    def test_no_split_other_route_or_stage(self):
        row = body(); row.update(source_slot=18, target_slot=79, expected_source=plan.item(18, 986), expected_target=None)
        self.assertFalse(plan.validate_post(plan.TRANSFER, row))
        for path in ('/api/shop/buy-one', '/api/inventory/use-hp', '/api/move', '/api/fault', '/api/resync'):
            self.assertFalse(plan.validate_post(path, body()))
        for stage in ('split', 'recovery', 'cleanup', 'merge_cancel'):
            self.assertFalse(self.authorize(body(), stage))

    def test_cache_only_after_new_merge_confirmed(self):
        for completed in ([], ['split'], ['unconfirmed']):
            self.assertFalse(self.authorize(body(), 'merge_cache', {'merge': body()}, completed))
        self.assertTrue(self.authorize(body(), 'merge_cache', {'merge': body()}, ['merge']))
        row = body(); row['request_id'] = 'another'
        self.assertFalse(self.authorize(row, 'merge_cache', {'merge': body()}, ['merge']))

    def test_old_epoch_exact_minus_one(self):
        row = body(); row['epoch'] = 9
        self.assertTrue(self.authorize(row, 'merge_old_epoch', {'merge': body()}, ['merge']))
        for epoch in (8, 10, 11):
            row['epoch'] = epoch
            self.assertFalse(self.authorize(row, 'merge_old_epoch', {'merge': body()}, ['merge']))


class PrerequisiteTests(unittest.TestCase):
    def setUp(self):
        self.live = json.loads(plan.BASELINE_LIVE.read_text())
        self.sql = json.loads(plan.BASELINE_SAVE.read_text())
        baseline = next(s for s in reversed(self.live['steps']) if s.get('inventory'))
        def online(label, epoch, split):
            step = copy.deepcopy(baseline)
            step.update(step=label, epoch=epoch, operation=None)
            if split:
                step['inventory']['pocket']['18'] = plan.item(18, 985)
                step['inventory']['pocket']['79'] = plan.item(79, 1)
            step['assets'] = plan.assets(step)
            return step
        def offline(label, epoch):
            return dict(step=label, epoch=epoch, phase='offline', ready=False, connected=False, assets_available=False)
        pending = dict(kind='transfer', request_id='t118-split-once', mode='split', status='pending',
                       source_slot=18, target_slot=79, count=1, item=plan.item(18, 986), target_item=None)
        cut = dict(epoch=1, source_observed=True, target_observed=False, opcode=133, slot=18,
                   before=plan.item(18, 986), item=plan.item(18, 985), transfer_sends=1, operation=pending)
        sources = {'fixture/t113-live': plan.BASELINE_LIVE_SHA, 'fixture/t113-save': plan.save_check.BASELINE_SHA256}
        self.partial = dict(status='passed', actual_game_server=True, synthetic_events=False, ended_offline=True,
            source_hashes_stable=True, source_sha256_start=sources, source_sha256_end=copy.deepcopy(sources),
            http_gateway_offline_before=True, exclusive_root_lease_attested=True, boundary_failure=None,
            transfer_sends=1, final_layout='18x985_79x1_no_merge', cut=cut,
            prior_intent_evidence=dict(operation={**pending, 'status': 'unconfirmed'}, source_observed=True,
                target_observed=False, prior_session=True, original_epoch=1),
            packet83_audit=dict(total=1, send_epochs=[1], type=0, source_slot=18, target_slot=79, count=1),
            send_epochs=[1], zone_sends={'105': 3, '131': 1}, finished_utc='2026-12-07T01:00:00+00:00',
            steps=[online('before_split', 1, False), online('automatic_recovery_no_replay', 2, True),
                   offline('normal_logout_split', 3), online('normal_relogin_split_persisted', 4, True),
                   online('before_final_logout_actual_state', 4, True), offline('final_offline', 5)])
        self.partial_path = plan.ROOT / 'var/fiction-only-never-created/report.json'
        self.partial_sha = 'a' * 64
        assets = copy.deepcopy(self.sql['assets'])
        source = next(r for r in assets['items'] if (r['socket_type'], r['socket_num']) == (0, 18))
        assets['items'].append(dict(source, socket_num=79, count=1)); source['count'] = 985
        inputs = {str(self.partial_path): self.partial_sha, str(plan.BASELINE_SAVE): plan.save_check.BASELINE_SHA256}
        off = dict(phase='offline', connected=False, ready=False, epoch=15)
        self.saved = dict(status='passed', tool='T120', state='split', read_only=True, console_logged_out=True,
            source_sha256_start={'fixture/helper': 'b' * 64}, source_sha256_end={'fixture/helper': 'b' * 64},
            input_sha256_start=inputs, input_sha256_end=copy.deepcopy(inputs), assets=assets,
            observed_start_utc='2026-12-07T01:01:00+00:00', observed_end_utc='2026-12-07T01:02:00+00:00',
            offline_before=off, offline_before_assets=copy.deepcopy(off), offline_after=copy.deepcopy(off),
            queries=plan.save_check.DATA_QUERIES, schema_query=plan.save_check.schema_query(),
            schema=self.sql['schema'], schema_numeric_rows=self.sql['schema_numeric_rows'], schema_sha256=self.sql['schema_sha256'])
        self.saved['verification'] = plan.save_check.verify_assets(assets, plan.save_check.live_assets(self.partial), self.sql, 'split')

    def validate(self):
        return plan.validate_preconditions(self.live, self.sql, self.partial, self.saved, self.partial_path, self.partial_sha)

    def fails(self):
        with self.assertRaises((AssertionError, ValueError, KeyError, TypeError)):
            self.validate()

    def test_future_shape_only_passes_without_mutation(self):
        before = copy.deepcopy(self.partial)
        value = self.validate()
        self.assertEqual(value['old_intent']['operation']['status'], 'unconfirmed')
        self.assertEqual(value['inventory']['pocket']['18']['count'], 986)
        self.assertEqual(self.partial, before)

    def test_fixed_baseline_bytes_and_documents(self):
        self.assertEqual(plan.file_sha(plan.BASELINE_LIVE), plan.BASELINE_LIVE_SHA)
        self.assertEqual(plan.file_sha(plan.BASELINE_SAVE), plan.save_check.BASELINE_SHA256)
        self.sql['assets']['gold'] += 1
        self.fails()

    def test_partial_must_be_real_passed_stable_offline(self):
        for key, value in [('status', 'failed'), ('actual_game_server', 1), ('synthetic_events', True),
                           ('ended_offline', False), ('source_hashes_stable', False),
                           ('http_gateway_offline_before', False), ('exclusive_root_lease_attested', False),
                           ('boundary_failure', {}), ('transfer_sends', 2)]:
            original = self.partial[key]; self.partial[key] = value
            self.fails(); self.partial[key] = original

    def test_no_backfill_of_old_partial(self):
        self.partial['prior_intent_evidence']['operation']['status'] = 'confirmed'
        self.fails()

    def test_exact_source_only_boundary_and_one_send(self):
        for obj, key, value in [(self.partial['cut'], 'target_observed', True),
                                (self.partial['cut'], 'slot', 79),
                                (self.partial['packet83_audit'], 'total', 2),
                                (self.partial['zone_sends'], '157', 1)]:
            old = obj.get(key); obj[key] = value
            self.fails()
            if old is None: del obj[key]
            else: obj[key] = old

    def test_all_recovery_checkpoints_match(self):
        for index in (0, 1, 3, 4):
            step = self.partial['steps'][index]
            step['inventory']['pocket']['17']['duration'] = 1
            self.fails(); step['inventory']['pocket']['17']['duration'] = 0
        self.partial['steps'][3]['pets'][next(iter(self.partial['steps'][3]['pets']))]['resource'] += 1
        self.fails()

    def test_no_fallback_from_bad_last_checkpoint(self):
        del self.partial['steps'][-2]['gold']
        self.fails()

    def test_exact_partial_hash_binding_and_stability(self):
        self.partial_sha = 'c' * 64
        self.fails(); self.partial_sha = 'a' * 64
        self.saved['input_sha256_end'][str(self.partial_path)] = 'c' * 64
        self.fails()

    def test_t120_requires_split_readonly_console_and_offline(self):
        for key, value in [('tool', 'T098'), ('state', 'merged'), ('read_only', False),
                           ('console_logged_out', False), ('status', 'failed')]:
            old = self.saved[key]; self.saved[key] = value
            self.fails(); self.saved[key] = old
        self.saved['offline_after']['epoch'] += 1
        self.fails()

    def test_full_sql_identity_pets_gold_reconciled(self):
        for key in ('serial', 'opt', 'count'):
            obj = self.saved['assets']['items'][0]; old = obj[key]
            obj[key] = str(int(old) + 1) if key == 'serial' else old + 1
            self.fails(); obj[key] = old
        self.saved['assets']['pets'][0]['serial'] = '123'
        self.fails()

    def test_timing_schema_and_verification_required(self):
        old = self.saved['observed_start_utc']
        self.saved['observed_start_utc'] = '2026-12-06T00:00:00+00:00'
        self.fails(); self.saved['observed_start_utc'] = old
        self.saved['verification']['transaction_ack_proven'] = True
        self.fails()

    def test_selected_and_806_sql_duration_exact(self):
        for slot in (17, 18, 79):
            record = next(r for r in self.saved['assets']['items'] if (r['socket_type'], r['socket_num']) == (0, slot))
            record['duration'] = 1
            self.fails(); record['duration'] = 0


if __name__ == '__main__':
    unittest.main()
