"""T113 pure plan/privacy checks. Never invoke main, browser, HTTP, SQL or credentials."""
import copy
import importlib.util
import hashlib
import json
from pathlib import Path
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'browser/test_inventory_transfer_live.py'
spec = importlib.util.spec_from_file_location('transfer_live_plan', SOURCE)
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)  # Inert import; Playwright is imported only in main.


def body(mode='split'):
    src, dst = (18, 79) if mode == 'split' else (79, 18)
    return dict(epoch=7, request_id='reviewed-test', source_slot=src, target_slot=dst, count=1,
                expected_source=plan.item(src, 986 if mode == 'split' else 1),
                expected_target=None if mode == 'split' else plan.item(18, 985))


class TransferLivePlanTests(unittest.TestCase):
    def test_only_exact_two_shapes(self):
        for mode in ('split', 'merge'):
            self.assertTrue(plan.validate_post(plan.TRANSFER, body(mode)))
        for key, value in [('count', 2), ('count', True), ('source_slot', True), ('target_slot', 78),
                           ('epoch', True), ('request_id', 'bad/id')]:
            row = body(); row[key] = value
            self.assertFalse(plan.validate_post(plan.TRANSFER, row))

    def test_exact_fields_and_ordinary_records(self):
        for mutate in (lambda b: b.update(extra=1), lambda b: b['expected_source'].update(extra=1),
                       lambda b: b['expected_source'].update(duration=1),
                       lambda b: b['expected_source'].update(count=985),
                       lambda b: b['expected_source'].update(option=True),
                       lambda b: b.update(expected_target=plan.item(79, 1))):
            row = body(); mutate(row)
            self.assertFalse(plan.validate_post(plan.TRANSFER, row))

    def test_other_routes_and_credentials_denied(self):
        for path in ('/api/shop/buy-one', '/api/inventory/move', '/api/inventory/use-hp', '/api/fault', '/api/move', '/api/resync'):
            self.assertFalse(plan.validate_post(path, body()))
        self.assertTrue(plan.validate_post('/api/logout', {}))
        self.assertFalse(plan.validate_post('/api/login', {'password': 'never-allowed'}))

    def test_split_is_single_new_intent(self):
        self.assertTrue(plan.authorized_transfer(body(), 'split', 'split', 7, {}, []))
        self.assertFalse(plan.authorized_transfer(body(), 'split', 'split', 7, {'split': body()}, []))
        self.assertFalse(plan.authorized_transfer(body(), 'split', 'split', 8, {}, []))

    def test_merge_requires_confirmed_split_and_correct_direction(self):
        self.assertFalse(plan.authorized_transfer(body('merge'), 'merge', 'merge', 7, {}, []))
        self.assertTrue(plan.authorized_transfer(body('merge'), 'merge', 'merge', 7, {'split': body()}, ['split']))
        self.assertFalse(plan.authorized_transfer(body(), 'merge', 'merge', 7, {}, ['split']))

    def test_unknown_is_never_cached_or_compensated(self):
        for stage in ('split_cache', 'split_old_epoch', 'merge', 'cleanup'):
            self.assertFalse(plan.authorized_transfer(body(), stage, 'split', 7, {'split': body()}, []))

    def test_cache_requires_exact_confirmed_body(self):
        self.assertTrue(plan.authorized_transfer(body(), 'split_cache', 'split', 7, {'split': body()}, ['split']))
        altered = body(); altered['request_id'] = 'other'
        self.assertFalse(plan.authorized_transfer(altered, 'split_cache', 'split', 7, {'split': body()}, ['split']))

    def test_old_epoch_probe_only_exact_minus_one(self):
        old = body(); old['epoch'] -= 1
        self.assertTrue(plan.authorized_transfer(old, 'split_old_epoch', 'split', 7, {'split': body()}, ['split']))
        self.assertFalse(plan.authorized_transfer(body(), 'split_old_epoch', 'split', 7, {'split': body()}, ['split']))
        self.assertFalse(plan.authorized_transfer(old, 'split', None, 7, {}, []))

    def test_safe_projection_omits_opaque_data(self):
        row = plan.item(18, 986) | {'token': 'never-save', 'payload_hex': 'never-save'}
        op = {'kind': 'transfer', 'item': row, 'target_item': None, 'token': 'never-save'}
        self.assertEqual(plan.safe_operation(op), {'kind': 'transfer', 'item': plan.item(18, 986), 'target_item': None})
        self.assertEqual(plan.safe_error(RuntimeError('secret')), {'type': 'RuntimeError'})

    def test_inventory_comparison_preserves_identity_and_amount(self):
        old = {'pocket': {'18': plan.item(18, 986)}, 'equipment': {}}
        ticking = copy.deepcopy(old); ticking['pocket']['18']['duration'] = 3
        self.assertEqual(plan.stable_inventory(old), plan.stable_inventory(ticking))
        ticking['pocket']['18']['option'] = 1
        self.assertNotEqual(plan.stable_inventory(old), plan.stable_inventory(ticking))
        self.assertEqual(old['pocket']['18']['duration'], 0)


class PurchaseBaselineTests(unittest.TestCase):
    def setUp(self):
        self.history = json.loads((plan.ROOT / 'docs/evidence/t063-selfheal-live.json').read_text())
        self.purchase = json.loads((plan.ROOT / plan.PURCHASE_REPORT).read_text())
        self.sql = json.loads((plan.ROOT / plan.SQL_AFTER_REPORT).read_text())
        self.sha = hashlib.sha256((plan.ROOT / plan.PURCHASE_REPORT).read_bytes()).hexdigest()

    def validate(self):
        return plan.validate_baseline(self.history, self.purchase, self.sql, self.sha)

    def test_actual_archived_evidence_reconciles(self):
        result = self.validate()
        self.assertEqual(len(result['assets']['items']), 31)
        self.assertEqual(len(result['assets']['pets']), 8)
        self.assertEqual(result['gold'], 4172224835)
        self.assertEqual(result['inventory']['pocket']['17'], plan.purchased_item())
        self.assertEqual(result['inventory']['pocket']['18'], plan.item(18, 986))

    def test_purchase_flags_rejected(self):
        for key, bad in [('status', 'failed'), ('actual_game_server', False), ('synthetic_events', True),
                         ('ended_offline', False), ('source_hashes_stable', False), ('one_new_purchase_only', False)]:
            with self.subTest(key=key):
                old = self.purchase[key]; self.purchase[key] = bad
                with self.assertRaises(AssertionError): self.validate()
                self.purchase[key] = old

    def test_normal_logout_and_relogin_required(self):
        self.purchase['steps'][-1]['connected'] = True
        with self.assertRaises(AssertionError): self.validate()
        self.purchase['steps'][-1]['connected'] = False
        next(s for s in reversed(self.purchase['steps']) if s.get('assets'))['step'] = 'recovered_snapshot'
        with self.assertRaises(AssertionError): self.validate()

    def test_sql_after_flags_rejected(self):
        for key, bad in [('status', 'failed'), ('mode', 'before'), ('read_only', False), ('console_logged_out', False)]:
            with self.subTest(key=key):
                old = self.sql[key]; self.sql[key] = bad
                with self.assertRaises(AssertionError): self.validate()
                self.sql[key] = old
        self.sql['offline_after']['ready'] = True
        with self.assertRaises(AssertionError): self.validate()

    def test_sql_source_requires_exact_purchase_bytes_and_stability(self):
        self.sha = '0' * 64
        with self.assertRaises(AssertionError): self.validate()
        self.sha = self.sql['source_sha256_start'][plan.SQL_PURCHASE_SOURCE]
        self.sql['source_sha256_end'][plan.SQL_PURCHASE_SOURCE] = 'f' * 64
        with self.assertRaises(AssertionError): self.validate()

    def test_sql_full_projection_rejects_changed_old_item_fields(self):
        self.sql['assets']['items'][0]['opt'] += 1
        with self.assertRaises(AssertionError): self.validate()

    def test_purchased_item_is_protected_in_full(self):
        last = next(s for s in reversed(self.purchase['steps']) if s.get('assets'))
        last['inventory']['pocket']['17']['duration'] = 1
        with self.assertRaises(AssertionError): self.validate()
        last['inventory']['pocket']['17']['duration'] = 0
        next(r for r in self.sql['assets']['items'] if r['item_idx'] == 806)['count'] = 2
        with self.assertRaises(AssertionError): self.validate()

    def test_old30_pets_gold_and_extra_assets_cannot_be_ignored(self):
        for target, key, bad in [(self.sql['assets'], 'gold', 4172224935),
                                 (self.sql['verification'], 'protected_item_serials', 29),
                                 (self.sql['verification'], 'protected_pet_serials', 7)]:
            old = target[key]; target[key] = bad
            with self.assertRaises(AssertionError): self.validate()
            target[key] = old
        self.sql['assets']['items'].append(copy.deepcopy(self.sql['assets']['items'][0]))
        with self.assertRaises(AssertionError): self.validate()
        self.sql['assets']['items'].pop()
        self.sql['assets']['pets'][0]['monster_type'] += 1
        with self.assertRaises(AssertionError): self.validate()


if __name__ == '__main__':
    unittest.main()
