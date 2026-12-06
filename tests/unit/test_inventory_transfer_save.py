"""T120 offline numeric fixtures only; never execute main, HTTP, console or credentials."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_inventory_transfer_save as check
sys.path.pop(0)


class TransferSaveTests(unittest.TestCase):
    def setUp(self):
        self.baseline = json.loads((ROOT / 'docs/evidence/t113-inventory-transfer-save.json').read_text())
        self.report = json.loads((ROOT / 'docs/evidence/t113-inventory-transfer-live/report.json').read_text())
        self.assets = copy.deepcopy(self.baseline['assets'])

    def split(self):
        source = next(r for r in self.assets['items'] if (r['socket_type'], r['socket_num']) == (0, 18))
        self.assets['items'].append(dict(source, socket_num=79, count=1))
        source['count'] = 985
        for step in self.report['steps']:
            if not step.get('assets'):
                continue
            inv = step['inventory']['pocket']
            inv['18']['count'] = 985
            inv['79'] = dict(inv['18'], slot=79, count=1)
            step['assets']['items'] = sorted([r for r in step['assets']['items'] if r[1:3] not in ([0, 18], [0, 79])]
                                               + [[3704, 0, 18, 985], [3704, 0, 79, 1]])

    def verify(self, state='merged'):
        return check.verify_assets(self.assets, check.live_assets(self.report), self.baseline, state)

    def final(self):
        return next(s for s in reversed(self.report['steps']) if s.get('assets'))

    def test_archived_merged_passes(self):
        self.assertEqual(self.verify()['item_records'], 31)

    def test_exact_split_with_copied_zero_serial_passes(self):
        self.split()
        self.assertEqual(self.verify('split')['item_records'], 32)
        self.assertEqual(self.assets['items'][-1]['serial'], '0')
        self.assertFalse(self.verify('split')['transaction_ack_proven'])

    def test_split_is_not_merged_and_merged_is_not_split(self):
        with self.assertRaises(ValueError): self.verify('split')
        self.split()
        with self.assertRaises(ValueError): self.verify('merged')

    def test_unknown_operation_is_not_promoted_to_ack(self):
        self.split()
        self.final()['operation'] = {'status': 'unknown', 'kind': 'transfer'}
        self.assertFalse(self.verify('split')['transaction_ack_proven'])

    def test_reject_live_authenticity_flags(self):
        for key, value in [('status', 'failed'), ('actual_game_server', 1), ('synthetic_events', 0), ('ended_offline', 1)]:
            with self.subTest(key=key):
                report = copy.deepcopy(self.report); report[key] = value
                with self.assertRaises(ValueError): check.live_assets(report)

    def test_no_fallback_from_incomplete_last_checkpoint(self):
        for key in ('assets', 'inventory', 'gold'):
            with self.subTest(key=key):
                report = copy.deepcopy(self.report)
                del report['steps'][-2][key]
                with self.assertRaises(ValueError): check.live_assets(report)

    def test_final_offline_and_real_online_required(self):
        for target, key, value in [(-1, 'connected', True), (-1, 'ready', 0), (-1, 'epoch', True),
                                    (-2, 'phase', 'offline'), (-2, 'assets_available', False)]:
            report = copy.deepcopy(self.report); report['steps'][target][key] = value
            with self.assertRaises(ValueError): check.live_assets(report)

    def test_final_inventory_complete_field_comparison(self):
        self.final()['inventory']['equipment']['1']['option_level'] -= 1
        with self.assertRaises(ValueError): self.verify()

    def test_live_projection_disagreement(self):
        self.final()['assets']['items'][0][3] += 1
        with self.assertRaises(ValueError): self.verify()

    def test_bool_is_never_numeric(self):
        for where in ('item', 'pet', 'gold', 'live', 'tuple'):
            with self.subTest(where=where):
                assets, report = copy.deepcopy(self.assets), copy.deepcopy(self.report)
                if where == 'item': assets['items'][0]['count'] = True
                if where == 'pet': assets['pets'][0]['position'] = False
                if where == 'gold': assets['gold'] = True
                if where == 'live': report['steps'][-2]['inventory']['pocket']['17']['count'] = True
                if where == 'tuple': report['steps'][-2]['assets']['pets'][0][0] = False
                with self.assertRaises(ValueError):
                    check.verify_assets(assets, check.live_assets(report), self.baseline, 'merged')

    def test_uint64_serial_preserved_exactly(self):
        rows = check.numeric_rows(self.assets)
        rows[0][3] = 2 ** 64 - 1
        parsed = check.parse_assets(rows, 'merged')
        self.assertEqual(parsed['items'][0]['serial'], '18446744073709551615')
        self.assertIn('18446744073709551615', json.dumps(parsed))
        rows[0][3] = 2 ** 64
        with self.assertRaises(ValueError): check.parse_assets(rows, 'merged')
        for bad in (float(7715482678274367492), True, '7715482678274367492'):
            rows[0][3] = bad
            with self.assertRaises(ValueError): check.parse_assets(rows, 'merged')

    def test_serial_string_format_and_identity(self):
        for bad in ('07715482678274367492', '7715482678274367493', 7715482678274367492, '1e19', '-1'):
            assets = copy.deepcopy(self.assets); assets['items'][0]['serial'] = bad
            with self.assertRaises(ValueError):
                check.verify_assets(assets, check.live_assets(self.report), self.baseline, 'merged')

    def test_split_serial_must_copy_source(self):
        self.split(); self.assets['items'][-1]['serial'] = '123'
        with self.assertRaises(ValueError): self.verify('split')

    def test_missing_extra_duplicate_and_unknown_rows(self):
        rows = check.numeric_rows(self.assets)
        cases = [rows[:-1], rows[1:], rows + [rows[0]], rows + [rows[-1]], rows + [[604, 1, 0, 0]], [[]]]
        duplicate = copy.deepcopy(rows); duplicate[1] = duplicate[0]; cases.append(duplicate)
        for bad in cases:
            with self.assertRaises(ValueError): check.parse_assets(bad, 'merged')

    def test_wrong_owner_rejected(self):
        for marker in (601, 602, 603):
            rows = check.numeric_rows(self.assets)
            next(r for r in rows if r[0] == marker)[1] = 2
            with self.assertRaises(ValueError): check.parse_assets(rows, 'merged')

    def test_stable_item_fields_and_slots_are_protected(self):
        for field in check.STABLE_FIELDS:
            assets = copy.deepcopy(self.assets)
            record = assets['items'][0]
            record[field] = str(int(record[field]) + 1) if field == 'serial' else record[field] + 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                check.verify_assets(assets, check.live_assets(self.report), self.baseline, 'merged')

    def test_selected_duration_and_806_protected(self):
        self.split()
        for slot in (17, 18, 79):
            assets = copy.deepcopy(self.assets)
            next(r for r in assets['items'] if (r['socket_type'], r['socket_num']) == (0, slot))['duration'] = 1
            with self.assertRaises(ValueError):
                check.verify_assets(assets, check.live_assets(self.report), self.baseline, 'split')
        self.assets['items'][0]['duration'] -= 1
        self.assertEqual(self.verify('split')['item_records'], 32)

    def test_pets_and_gold_and_extra_assets_protected(self):
        for mutate in (lambda a: a['pets'][0].update(serial='123'),
                       lambda a: a['pets'][0].update(hench_order=9),
                       lambda a: a['pets'][0].update(monster_type=1),
                       lambda a: a.update(gold=check.GOLD + 1),
                       lambda a: a['pets'].append(copy.deepcopy(a['pets'][0]))):
            assets = copy.deepcopy(self.assets); mutate(assets)
            with self.assertRaises(ValueError):
                check.verify_assets(assets, check.live_assets(self.report), self.baseline, 'merged')

    def test_fixed_baseline_cannot_be_substituted(self):
        for mutate in (lambda b: b.update(read_only=False), lambda b: b.update(console_logged_out=False),
                       lambda b: b['assets']['items'][0].update(serial='123'),
                       lambda b: b['assets'].update(gold=1),
                       lambda b: b['offline_after'].update(connected=True)):
            baseline = copy.deepcopy(self.baseline); mutate(baseline)
            with self.assertRaises(ValueError): check.validate_baseline(baseline)

    def test_offline_rejects_falsy_non_booleans(self):
        for key, bad in [('connected', 0), ('ready', None), ('epoch', True), ('phase', 'online')]:
            value = dict(phase='offline', connected=False, ready=False, epoch=15); value[key] = bad
            with self.assertRaises(ValueError): check.require_offline(value)

    def test_import_has_no_io(self):
        spec = importlib.util.spec_from_file_location('t120_inert_import', ROOT / 'tools/check_inventory_transfer_save.py')
        module = importlib.util.module_from_spec(spec)
        with patch('pathlib.Path.read_text', side_effect=AssertionError('file IO forbidden')), \
             patch('pathlib.Path.read_bytes', side_effect=AssertionError('file IO forbidden')), \
             patch('check_inventory_save.load_credentials', side_effect=AssertionError('credentials forbidden')), \
             patch('check_inventory_save.run_console', side_effect=AssertionError('console forbidden')), \
             patch('urllib.request.OpenerDirector.open', side_effect=AssertionError('network forbidden')):
            spec.loader.exec_module(module)
            self.assertEqual(module.GOLD, check.GOLD)


if __name__ == '__main__':
    unittest.main()
