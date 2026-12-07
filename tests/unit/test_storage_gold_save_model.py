"""T518 synthetic rows only; no new actual report or T517 execution evidence."""
import _paths
import copy
import json
import unittest

import storage_gold_save_model as m
import storage_stack_save_model as prior
from test_storage_stack_save_model import U64, synthetic_data, sync_counts


def planned_data():
    value = synthetic_data()
    value['items'] = []
    value['store'][0][0] = 4199999900
    value['hero'][0][3] = 9100
    value['bag'][0][4] = 10
    sync_counts(value)
    return value


class GoldSaveModelTests(unittest.TestCase):
    def test_exact_existing_fixed_plan_and_validators_reused(self):
        self.assertIs(m.QUERY_PLAN, prior.QUERY_PLAN)
        self.assertIs(m.QUERIES, prior.QUERIES)
        self.assertEqual(len(m.QUERY_PLAN), 11)
        for field in ('validate_tables', 'validate_metadata', 'identity', 'counts', 'selected_records'):
            self.assertIs(getattr(m, field), getattr(prior, field))
        self.assertEqual((m.NAME, m.SLOT), ('1707120702', 2))
        self.assertEqual(m.TARGET, "BINARY name=BINARY '1707120702' AND hero_order=2 AND hero_type=0")
        queries = dict(m.QUERY_PLAN)
        self.assertNotIn('8115', queries['items'])
        self.assertNotIn('hero_order', queries['items'].split(m.ACCOUNT)[-1])
        self.assertIn('(item_idx=8115 OR (socket_type=0 AND socket_num=2))', queries['bag'])

    def test_planned_state_matches_without_claiming_actual_execution(self):
        data = planned_data(); before = copy.deepcopy(data)
        result = m.compare(data)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertTrue(all(result['checks'].values()))
        self.assertEqual(result['total_gold'], 4200009000)
        self.assertEqual(result['items'], [])
        self.assertEqual(result['counts'], dict(store=1, items=0, bag=1))
        self.assertEqual(result['character']['serial'], str(U64))
        self.assertEqual(result['selected_inventory'][0]['serial'], str(U64-1))
        self.assertEqual(result['persistence'], 'partial_field_observation')
        self.assertTrue(result['limits']['planned_post_withdraw_state'])
        for key, value in result['limits'].items():
            if key.endswith('_verified'):
                self.assertIs(value, False, key)
        self.assertNotIn('id_idx', json.dumps(result))
        result['selected_inventory'][0]['count'] = 999
        result['character']['gold'] = 0
        self.assertEqual(data, before)

    def test_old_balances_or_split_stack_cannot_pass(self):
        data = planned_data()
        data['store'][0][0], data['hero'][0][3] = 4200000000, 9000
        result = m.compare(data)
        self.assertEqual(result['state'], 'mismatch')
        self.assertTrue(result['checks']['total_gold'])
        self.assertFalse(result['checks']['role_gp'])
        self.assertFalse(result['checks']['stored_gold'])
        data = synthetic_data()
        data['store'][0][0], data['hero'][0][3] = 4199999900, 9100
        result = m.compare(data)
        self.assertEqual(result['state'], 'mismatch')
        self.assertFalse(result['checks']['empty_item_warehouse'])
        self.assertFalse(result['checks']['selected_bag_8115'])

    def test_valid_wrong_values_retained_as_mismatch(self):
        for field, column, value in (
            ('store', 0, 4199999899), ('store', 1, 4), ('hero', 3, 9101),
            ('bag', 1, 5904), ('bag', 2, 2), ('bag', 3, 3), ('bag', 4, 9),
            ('bag', 5, 1), ('bag', 6, 1), ('bag', 7, 1), ('bag', 8, 1), ('bag', 9, 1)):
            data = planned_data(); data[field][0][column] = value
            with self.subTest(field=field, column=column):
                self.assertEqual(m.compare(data)['state'], 'mismatch')
        data = planned_data(); data['bag'] = []; sync_counts(data)
        self.assertEqual(m.compare(data)['state'], 'mismatch')

    def test_all_sixty_shared_warehouse_rows_remain_visible(self):
        data = planned_data()
        data['items'] = [[0, 5904, slot, 1, 2, 3, 4, 0, slot, 5, 6] for slot in reversed(range(60))]
        sync_counts(data)
        result = m.compare(data)
        self.assertEqual(result['state'], 'mismatch')
        self.assertEqual([r['slot'] for r in result['items']], list(range(60)))
        self.assertTrue(all(r['item'] == 5904 and r['serial'] == '0' for r in result['items']))
        self.assertEqual(result['items'][0]['duration'], 4)
        self.assertEqual(result['items'][-1]['last_check_time']['unix_seconds'], 59)

    def test_additional_selected_bag_record_is_not_filtered(self):
        for kind, slot in ((0, 5), (2, 1)):
            data = planned_data()
            data['bag'].append([0, 8115, kind, slot, 1, 0, 0, 0, 0, 0]); sync_counts(data)
            result = m.compare(data)
            self.assertEqual(result['state'], 'mismatch')
            self.assertEqual(len(result['selected_inventory']), 2)

    def test_zero_and_repeated_item_serials_valid_but_extra_assets_mismatch(self):
        for serial in (0, U64):
            data = planned_data(); data['bag'][0][0] = serial
            self.assertEqual(m.compare(data)['state'], 'compared_fields_match')
            data['items'] = [[serial, 8115, 0, 2, 0, 0, 0, 1, -1, 0, 0]]
            data['bag'].append([serial, 8115, 0, 4, 1, 0, 0, 0, 0, 0]); sync_counts(data)
            result = m.compare(data)
            self.assertEqual(result['state'], 'mismatch')
            self.assertEqual(result['diagnostics']['cross_domain_duplicate_serials'], [str(serial)])
            self.assertEqual([r['serial'] for r in result['selected_inventory']], [str(serial)] * 2)

    def test_duplicate_container_addresses_raise(self):
        for field in ('items', 'bag'):
            data = planned_data()
            data['items'] = [[0, 8115, 0, 2, 0, 0, 0, 1, -1, 0, 0]]
            extra = data[field][0].copy(); extra[0] = 123
            data[field].append(extra); sync_counts(data)
            with self.subTest(field=field), self.assertRaises(ValueError): m.compare(data)

    def test_role_identity_stays_positive_unique_and_unchanged(self):
        for field, row, column, value in (
            ('identity_before', 0, 5, 0), ('identity_after', 0, 5, U64-1),
            ('identity_before', 0, 1, 2), ('identity_before', 0, 2, 2),
            ('identity_before', 0, 3, 1), ('identity_before', 0, 4, 2),
            ('identity_before', 0, 6, 1), ('identity_after', 0, 7, 1),
            ('hero', 0, 0, 0), ('hero', 0, 0, U64-1), ('hero', 0, 1, 0), ('hero', 0, 2, 1),
            ('counts_after', 1, 1, 1), ('counts_before', 0, 0, 4752)):
            data = planned_data(); data[field][row][column] = value
            with self.subTest(field=field, column=column, value=value), self.assertRaises(ValueError):
                m.compare(data)

    def test_missing_extra_incomplete_or_report_frames_raise(self):
        for field in planned_data():
            data = planned_data(); del data[field]
            with self.subTest(missing=field), self.assertRaises(ValueError): m.compare(data)
            data = planned_data()
            data[field] = dict(result_frame='complete', row_count=len(data[field]), rows=data[field])
            with self.subTest(envelope=field), self.assertRaises(ValueError): m.compare(data)
        data = planned_data(); data['unexpected'] = []
        with self.assertRaises(ValueError): m.compare(data)
        for field in ('store', 'hero', 'bag', 'identity_before', 'counts_after', 'role_schema'):
            data = planned_data(); data[field].pop()
            with self.subTest(incomplete=field), self.assertRaises(ValueError): m.compare(data)

    def test_row_shapes_and_strict_numeric_fields_raise(self):
        for field, rows in synthetic_data().items():
            for row_number, row in enumerate(rows):
                for column in range(len(row)):
                    for bad in (None, True, '1', 2**64):
                        data = synthetic_data(); data[field][row_number][column] = bad
                        with self.subTest(field=field, row=row_number, column=column, bad=bad), self.assertRaises(ValueError):
                            m.compare(data)
            for wide in (False, True):
                data = synthetic_data()
                if wide: data[field][0].append(0)
                else: data[field][0].pop()
                with self.subTest(field=field, wide=wide), self.assertRaises(ValueError): m.compare(data)

    def test_negative_and_overflow_item_fields_raise(self):
        for field, column, value in (
            ('items', 0, -1), ('bag', 0, -1), ('items', 1, 2**16), ('items', 2, 60),
            ('items', 3, 0), ('items', 4, 256), ('items', 6, 2**32),
            ('bag', 3, 80), ('bag', 4, 2**16), ('bag', 2, 1),
            ('hero', 3, -1), ('hero', 3, 2**32), ('store', 0, -1), ('store', 1, 6)):
            data = synthetic_data(); data[field][0][column] = value
            with self.subTest(field=field, column=column, value=value), self.assertRaises(ValueError):
                m.compare(data)

    def test_schema_and_count_bounds_raise(self):
        for field, tag, column, value in (('storage_schema', 202, 3, 0),
            ('storage_schema', 104, 2, 4), ('role_schema', 304, 2, 4),
            ('role_schema', 305, 2, 4), ('role_schema', 301, 1, 2)):
            data = planned_data(); next(r for r in data[field] if r[0] == tag)[column] = value
            with self.subTest(field=field, tag=tag), self.assertRaises(ValueError): m.compare(data)
        for field in ('items', 'bag'):
            data = synthetic_data(); data[field] *= 61 if field == 'items' else 3; sync_counts(data)
            with self.subTest(field=field), self.assertRaises(ValueError): m.compare(data)
        data = planned_data(); data['items'] = synthetic_data()['items']
        with self.assertRaises(ValueError): m.compare(data)

    def test_timestamps_are_observed_not_pinned(self):
        for null, seconds in ((1, -1), (0, 0), (0, 2**32-1)):
            data = planned_data(); data['store'][0][2:] = [null, seconds]
            result = m.compare(data)
            self.assertEqual(result['state'], 'compared_fields_match')
            self.assertEqual(result['store']['last_store_time'],
                             dict(is_null=bool(null), unix_seconds=None if null else seconds))
        for pair in ((1, 0), (0, -1), (2, 1), (0, 2**32)):
            data = planned_data(); data['store'][0][2:] = pair
            with self.subTest(pair=pair), self.assertRaises(ValueError): m.compare(data)


if __name__ == '__main__':
    unittest.main()
