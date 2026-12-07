"""T505 synthetic rows only: these tests are not SQL or T503 evidence."""
import _paths
import copy
import json
import unittest

import storage_save_model as prior
import storage_stack_save_model as m

U64 = 2**64 - 1


def synthetic_metadata(tables):
    result = []
    for table in tables:
        for index, column in enumerate(prior.COLUMNS[table], 1):
            dtype = ('bigint' if column == 'serial' else 'datetime'
                     if column in ('last_store_time', 'last_check_time') else 'varchar'
                     if column == 'name' else 'int')
            result.append([prior.TABLE_TAGS[table]*100+index, index,
                           prior.TYPES.index(dtype)+1, int(dtype not in ('datetime', 'varchar')), 1])
    return result


def synthetic_data():
    identity = [[4750, 1, 1, 0, 1, U64, 2, 0]]
    counts = [[4751, 1], [4752, 1], [4753, 1]]
    return dict(
        tables=[[tag, 1] for tag in prior.TABLE_TAGS.values()],
        storage_schema=synthetic_metadata(('u_store', 'u_store_item')),
        role_schema=synthetic_metadata(('u_hero', 'u_item')),
        identity_before=copy.deepcopy(identity), identity_after=copy.deepcopy(identity),
        counts_before=copy.deepcopy(counts), counts_after=copy.deepcopy(counts),
        store=[[4200000000, 5, 0, 1234567890]],
        items=[[U64-2, 8115, 0, 2, 0, 0, 0, 1, -1, 0, 0]],
        hero=[[U64, 2, 0, 9000]], bag=[[U64-1, 8115, 0, 2, 8, 0, 0, 0, 0, 0]])


def sync_counts(value):
    for key in ('counts_before', 'counts_after'):
        value[key] = [[4751, len(value['store'])], [4752, len(value['items'])], [4753, len(value['bag'])]]


class StackSaveModelTests(unittest.TestCase):
    def test_fixed_plan_only_changes_three_target_filters(self):
        self.assertEqual((m.NAME, m.SLOT, m.TARGET, m.ACCOUNT, m.OWNER),
                         (prior.NAME, prior.SLOT, prior.TARGET, prior.ACCOUNT, prior.OWNER))
        self.assertEqual(len(m.QUERY_PLAN), 11)
        self.assertEqual(tuple(name for name, _ in m.QUERY_PLAN), tuple(name for name, _ in prior.QUERY_PLAN))
        self.assertEqual(m.QUERIES, tuple(sql for _, sql in m.QUERY_PLAN))
        for (name, sql), (_, old) in zip(m.QUERY_PLAN, prior.QUERY_PLAN):
            with self.subTest(step=name):
                self.assertTrue(sql.startswith('SELECT '))
                self.assertTrue(sql.endswith(';'))
                self.assertEqual(sql.count(';'), 1)
                self.assertNotRegex(sql, r'\b(INSERT|UPDATE|DELETE|REPLACE|INTO|SLEEP|BENCHMARK)\b')
                expected = old.replace(prior.BAG_FILTER, m.BAG_FILTER) if name in (
                    'bag', 'counts_before', 'counts_after') else old
                self.assertEqual(sql, expected)
        plan = dict(m.QUERY_PLAN)
        for name, limit in (('tables', 5), ('storage_schema', 16), ('role_schema', 19),
                            ('store', 2), ('items', 61), ('hero', 2), ('bag', 3)):
            self.assertTrue(plan[name].endswith(f'LIMIT {limit};'))
        self.assertIn('(item_idx=8115 OR (socket_type=0 AND socket_num=2))', plan['bag'])
        self.assertIn(' LIMIT 2) fixed_identity;', plan['identity_before'])
        self.assertNotIn('8115', plan['items'])
        self.assertNotIn('hero_order', plan['items'].split(m.ACCOUNT)[-1])
        self.assertEqual(plan['counts_before'].count('COUNT(*)'), 3)

    def test_expected_state_retains_u64_without_mutating_prior_or_input(self):
        value = synthetic_data(); before = copy.deepcopy(value)
        result = m.compare(value)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertTrue(all(result['checks'].values()))
        self.assertEqual(result['diagnostics']['cross_domain_duplicate_serials'], [])
        self.assertFalse(result['limits']['split_stack_serial_rule_verified'])
        self.assertEqual(result['character']['serial'], str(U64))
        self.assertEqual(result['items'][0]['serial'], str(U64-2))
        self.assertEqual(result['selected_inventory'][0]['serial'], str(U64-1))
        self.assertEqual(result['counts'], dict(store=1, items=1, bag=1))
        self.assertTrue(result['limits']['planned_post_deposit_state'])
        for key in ('execution_or_t503_success_verified', 'normal_logout_verified',
                    'pet_storage_sql_verified', 'crash_durability_verified', 'save_queue_barrier_verified'):
            self.assertFalse(result['limits'][key])
        self.assertNotIn('id_idx', json.dumps(result))
        self.assertEqual(value, before)
        result['items'][0]['count'] = 999
        self.assertEqual(value, before)
        self.assertEqual(prior.ORDINARY['item'], 5904)
        self.assertEqual(prior.CATALOG['item_capacity'], 40)

    def test_conserved_total_does_not_excuse_wrong_distribution_or_slots(self):
        for stored, bag, slot_in_store, slot_in_bag in ((3, 7, 0, 2), (8, 2, 0, 2),
                                                       (2, 8, 1, 2), (2, 8, 0, 3)):
            value = synthetic_data()
            value['items'][0][2:4] = [slot_in_store, stored]
            value['bag'][0][3:5] = [slot_in_bag, bag]
            with self.subTest(stored=stored, bag=bag, slots=(slot_in_store, slot_in_bag)):
                self.assertEqual(m.compare(value)['state'], 'mismatch')

    def test_all_attributes_and_identity_fields_are_compared_per_record(self):
        for field, columns in (('items', (1, 3, 4, 5, 6, 9, 10)),
                               ('bag', (1, 2, 4, 5, 6, 7, 8, 9))):
            for column in columns:
                value = synthetic_data(); value[field][0][column] += 1 if column != 2 else 2
                with self.subTest(field=field, column=column):
                    self.assertEqual(m.compare(value)['state'], 'mismatch')

    def test_extra_storage_item_is_retained_and_mismatches(self):
        for item in (8115, 5904):
            value = synthetic_data()
            value['items'].append([4, item, 5, 1, 2, 3, 4, 0, 0, 5, 6]); sync_counts(value)
            result = m.compare(value)
            self.assertEqual(result['state'], 'mismatch')
            self.assertEqual(len(result['items']), 2)
            self.assertEqual(result['items'][1]['item'], item)
            self.assertEqual(result['items'][1]['duration'], 4)
        value = synthetic_data(); value['items'] *= 61; sync_counts(value)
        with self.assertRaises(ValueError): m.compare(value)

    def test_extra_bag_target_in_either_domain_is_not_hidden(self):
        for socket_type, slot in ((0, 4), (2, 1)):
            value = synthetic_data()
            value['bag'].append([4, 8115, socket_type, slot, 1, 0, 0, 0, 0, 0]); sync_counts(value)
            result = m.compare(value)
            self.assertEqual(result['state'], 'mismatch')
            self.assertEqual(result['selected_inventory'][1]['socket_type'], socket_type)
        value = synthetic_data(); value['bag'] *= 3; sync_counts(value)
        with self.assertRaises(ValueError): m.compare(value)

    def test_duplicate_addresses_rejected_independent_of_serial(self):
        for field, column in (('items', 2), ('bag', 3)):
            value = synthetic_data()
            extra = value[field][0].copy(); extra[0] = 4; extra[2 if field == 'items' else 3] = 4
            extra[column] = value[field][0][column]
            value[field].append(extra); sync_counts(value)
            with self.subTest(field=field, column=column), self.assertRaises(ValueError): m.compare(value)

    def test_cross_domain_serial_overlap_is_observation_per_t113_t120(self):
        value = synthetic_data(); value['items'][0][0] = value['bag'][0][0]
        before = copy.deepcopy(value); result = m.compare(value)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertTrue(all(result['checks'].values()))
        self.assertEqual(result['diagnostics']['cross_domain_duplicate_serials'], [str(U64-1)])
        self.assertFalse(result['diagnostics']['serial_overlap_requires_explanation'])
        self.assertTrue(result['diagnostics']['item_serial_zero_or_repeated_allowed'])
        self.assertEqual(result['items'][0]['serial'], result['selected_inventory'][0]['serial'])
        self.assertEqual(value, before)
        value['bag'][0][4] = 9
        self.assertEqual(m.compare(value)['state'], 'mismatch')

    def test_zero_and_repeated_item_serials_preserved_with_unique_addresses(self):
        for serial in (0, U64):
            value = synthetic_data()
            value['items'][0][0] = value['bag'][0][0] = serial
            result = m.compare(value)
            self.assertEqual(result['state'], 'compared_fields_match')
            self.assertEqual(result['items'][0]['serial'], str(serial))
            self.assertEqual(result['selected_inventory'][0]['serial'], str(serial))
            self.assertEqual(result['diagnostics']['cross_domain_duplicate_serials'], [str(serial)])
            for field in ('items', 'bag'):
                extra = value[field][0].copy(); extra[2 if field == 'items' else 3] = 4
                value[field].append(extra); sync_counts(value)
            result = m.compare(value)
            self.assertEqual(result['state'], 'mismatch')  # Extra assets remain visible, not silently accepted.
            self.assertEqual([v['serial'] for v in result['items']], [str(serial)]*2)
            self.assertEqual([v['serial'] for v in result['selected_inventory']], [str(serial)]*2)
        for key, index in (('identity_before', 5), ('identity_after', 5), ('hero', 0)):
            value = synthetic_data(); value[key][0][index] = 0
            with self.assertRaises(ValueError): m.compare(value)
        with self.assertRaises(ValueError): prior.item(0, 8115, 0, 2, 0, 0, 0, 0, 0)

    def test_numeric_null_bool_string_overwidth_and_bad_row_shapes_rejected(self):
        for field in ('identity_before', 'identity_after', 'counts_before', 'counts_after',
                      'store', 'items', 'hero', 'bag'):
            for row_index, row in enumerate(synthetic_data()[field]):
                for index in range(len(row)):
                    for bad in (None, True, '1', 2**64):
                        value = synthetic_data(); value[field][row_index][index] = bad
                        with self.subTest(field=field, row=row_index, index=index, bad=bad), self.assertRaises(ValueError):
                            m.compare(value)
            for change in ('short', 'wide', 'extra'):
                value = synthetic_data()
                if change == 'short': value[field][0].pop()
                elif change == 'wide': value[field][0].append(0)
                else: value[field].append(value[field][0].copy())
                with self.subTest(field=field, change=change), self.assertRaises(ValueError): m.compare(value)

    def test_integer_bounds_are_not_merely_mismatches(self):
        for field, column, bad in (('items', 0, -1), ('items', 1, 2**16), ('items', 2, 60),
                                  ('items', 3, 0), ('items', 3, 2**16), ('items', 4, 256),
                                  ('items', 6, 2**32), ('bag', 3, 80), ('bag', 2, 1),
                                  ('store', 0, 2**32), ('store', 1, 6), ('hero', 3, -1)):
            value = synthetic_data(); value[field][0][column] = bad
            with self.subTest(field=field, column=column, bad=bad), self.assertRaises(ValueError): m.compare(value)
        value = synthetic_data(); value['bag'][0][2:4] = [2, 15]
        with self.assertRaises(ValueError): m.compare(value)

    def test_timestamp_null_zero_and_unsigned_max_are_observations_only(self):
        for field, start, output, key in (('store', 2, 'store', 'last_store_time'),
                                         ('items', 7, 'items', 'last_check_time')):
            for null, seconds in ((1, -1), (0, 0), (0, 2**32-1)):
                value = synthetic_data(); value[field][0][start:start+2] = [null, seconds]
                result = m.compare(value)
                record = result[output] if output == 'store' else result[output][0]
                self.assertEqual(record[key], dict(is_null=bool(null), unix_seconds=None if null else seconds))
                self.assertEqual(result['state'], 'compared_fields_match')
                self.assertTrue(result['limits']['timestamps_observed_not_compared'])
            for pair in ((1, 0), (0, -1), (2, 1), (0, 2**32)):
                value = synthetic_data(); value[field][0][start:start+2] = pair
                with self.subTest(field=field, pair=pair), self.assertRaises(ValueError): m.compare(value)

    def test_economic_state_and_missing_rows_mismatch(self):
        for field, column, bad in (('store', 0, 4199999999), ('store', 1, 4), ('hero', 3, 8999)):
            value = synthetic_data(); value[field][0][column] = bad
            self.assertEqual(m.compare(value)['state'], 'mismatch')
        for field in ('items', 'bag'):
            value = synthetic_data(); value[field] = []; sync_counts(value)
            self.assertEqual(m.compare(value)['state'], 'mismatch')

    def test_before_after_identity_counts_and_row_counts_must_agree(self):
        for field, row, column, bad in (('identity_after', 0, 5, U64-3),
                                      ('identity_before', 0, 1, 2), ('identity_before', 0, 2, 2),
                                      ('identity_before', 0, 3, 1), ('hero', 0, 0, U64-3),
                                      ('hero', 0, 1, 1), ('counts_after', 1, 1, 2)):
            value = synthetic_data(); value[field][row][column] = bad
            with self.subTest(field=field, column=column), self.assertRaises(ValueError): m.compare(value)
        for field in ('items', 'bag', 'store', 'hero'):
            value = synthetic_data(); value[field] = []
            with self.subTest(field=field), self.assertRaises(ValueError): m.compare(value)

    def test_schema_is_required_and_uses_t475_validators(self):
        self.assertIs(m.validate_tables, prior.validate_tables)
        self.assertIs(m.validate_metadata, prior.validate_metadata)
        self.assertIs(m.identity, prior.identity); self.assertIs(m.counts, prior.counts)
        for field in ('tables', 'storage_schema', 'role_schema'):
            value = synthetic_data(); value[field].pop()
            with self.subTest(field=field), self.assertRaises(ValueError): m.compare(value)
        for field, tag, column, bad in (('storage_schema', 202, 3, 0),
                                        ('storage_schema', 104, 2, 4),
                                        ('role_schema', 304, 2, 4)):
            value = synthetic_data(); next(r for r in value[field] if r[0] == tag)[column] = bad
            with self.subTest(field=field, tag=tag), self.assertRaises(ValueError): m.compare(value)
        for change in ('extra', 'missing'):
            value = synthetic_data()
            if change == 'extra': value['unexpected'] = []
            else: del value['identity_after']
            with self.assertRaises(ValueError): m.compare(value)

    def test_parser_preserves_all_sixty_storage_rows_and_numeric_order(self):
        value = synthetic_data()
        value['items'] = [[i+1, 5904, i, 1, 0, 0, 0, 0, i, 0, 0] for i in reversed(range(60))]
        sync_counts(value)
        result = m.compare(value)
        self.assertEqual(result['state'], 'mismatch')
        self.assertEqual([record['slot'] for record in result['items']], list(range(60)))
        self.assertEqual(result['counts']['items'], 60)


if __name__ == '__main__':
    unittest.main()
