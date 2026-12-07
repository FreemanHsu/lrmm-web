"""T532 synthetic rows only: no SQL execution or live-save claim."""
import _paths
import copy
import json
import unittest

import storage_pet_save_model as m
import storage_save_model as storage

U64 = 2**64 - 1


def metadata(tables):
    result = []
    for table in tables:
        for i, column in enumerate(m.COLUMNS[table], 1):
            dtype = ('bigint' if column == 'serial' else 'varchar' if column == 'name'
                     else 'int' if column == 'id_idx' else 'smallint' if column == 'monster_type'
                     else 'tinyint')
            result.append([m.TABLE_TAGS[table] * 100 + i, i, m.TYPES.index(dtype) + 1,
                           int(column != 'name'), 0])
    return result


def summary(slot, resource):
    return dict(slot=slot, resource=resource, name='', name_hex='', name_text_valid=True,
                level=35, sex=0, raw52=0, raw53=0, raw54=0, variant=1)


def sync_counts(data):
    data['counts_before'] = [[5321, len(data['pocket'])], [5322, len(data['stored'])]]
    data['counts_after'] = copy.deepcopy(data['counts_before'])


def fixture(stored=False):
    identity = [[4750, 1, 1, 0, 1, U64, 2, 0, 1]]
    data = dict(tables=[[1, 1], [2, 1], [3, 1]], role_schema=metadata(('u_hero',)),
        pet_schema=metadata(('u_hench_1', 'u_store_hench_1')),
        identity_before=copy.deepcopy(identity), identity_after=identity,
        pocket=[[U64-i-1, 1, i, resource] for i, resource in enumerate((208, 208, 208, 327, 341, 278))],
        stored=[])
    if stored:
        pet = data['pocket'].pop()
        data['stored'] = [[pet[0], 0, pet[3]]]
    sync_counts(data)
    public = dict(player=dict(name=m.NAME, type=0), pets_snapshot_complete=True,
        pets={f'{p}:{s}': dict(storage=p, slot=s, resource=r) for _, p, s, r in data['pocket']})
    state = dict(complete=True, invalid_reason=None, catalog=dict(unowned=0,
        pet_capacity=60, item_capacity=60, stored_gold=4199999900, items={},
        pets={str(s): summary(s, r) for _, s, r in data['stored']}))
    return data, public, state


class PetSaveModelTests(unittest.TestCase):
    def test_fixed_plan_schema_identity_gate_order_and_no_old_constant_mutation(self):
        self.assertEqual((m.NAME, m.SLOT, m.TARGET, m.ACCOUNT),
                         (storage.NAME, storage.SLOT, storage.TARGET, storage.ACCOUNT))
        self.assertEqual([name for name, _ in m.QUERY_PLAN], ['tables', 'role_schema',
            'pet_schema', 'identity_before', 'counts_before', 'pocket', 'stored',
            'counts_after', 'identity_after'])
        self.assertIn('MIN(MOD(id_idx,10)=1)', m.IDENTITY_QUERY)
        self.assertNotIn('u_hench', m.IDENTITY_QUERY)
        self.assertEqual(m.POCKET_QUERY.split(' WHERE ', 1)[1],
            m.OWNER + ' AND hero_order=2 ORDER BY position,hench_order,serial LIMIT 24;')
        self.assertEqual(m.STORED_QUERY.split(' WHERE ', 1)[1],
            m.OWNER + ' ORDER BY hench_order,serial LIMIT 61;')
        self.assertEqual(m.QUERIES, tuple(sql for _, sql in m.QUERY_PLAN))
        self.assertEqual(set(storage.COLUMNS), {'u_store', 'u_store_item', 'u_hero', 'u_item'})
        self.assertIn('name', m.COLUMNS['u_hero'])
        self.assertNotIn('hero_order', m.COLUMNS['u_store_hench_1'])
        self.assertTrue(all(sql.startswith('SELECT ') for sql in m.QUERIES))

    def test_actual_layouts_match_without_pinning_future_result_or_serials(self):
        for stored in (False, True):
            args = fixture(stored); original = copy.deepcopy(args)
            result = m.compare(*args)
            self.assertTrue(result['selected_fields_match'])
            self.assertEqual(result['state'], 'compared_fields_match')
            self.assertEqual(result['character']['serial'], str(U64))
            self.assertEqual(result['pocket'][0]['serial'], str(U64-1))
            self.assertNotIn('id_idx', json.dumps(result))
            self.assertTrue(result['limitations']['serials_observed_not_pinned'])
            self.assertTrue(all(v is False for k, v in result['limitations'].items() if k.endswith('_verified')))
            self.assertEqual(args, original)
            args[0]['pocket'][0][0] = 1
            self.assertTrue(m.compare(*args)['selected_fields_match'])
            result['pocket'][0]['resource'] = 999
            self.assertEqual(args[1], original[1])

    def test_full_physical_layouts_and_empty_layout_are_supported(self):
        for full in (False, True):
            data, public, state = fixture()
            data['pocket'] = [[100+p*20+s, p, s, 208] for p in (0, 1)
                              for s in range(3 if p == 0 else 20)] if full else []
            data['stored'] = [[1000+s, s, 278] for s in range(60)] if full else []
            sync_counts(data)
            public['pets'] = {f'{p}:{s}': dict(storage=p, slot=s, resource=r)
                              for _, p, s, r in reversed(data['pocket'])}
            state['catalog']['pets'] = {str(s): summary(s, r) for _, s, r in reversed(data['stored'])}
            self.assertTrue(m.compare(data, public, state)['selected_fields_match'])

    def test_valid_changed_resource_or_layout_is_preserved_as_mismatch(self):
        for group, index, value in (('pocket', 3, 999), ('pocket', 2, 19),
                                     ('stored', 2, 999), ('stored', 1, 59)):
            args = fixture(True); args[0][group][0][index] = value
            with self.subTest(group=group, index=index):
                result = m.compare(*args)
                self.assertFalse(result['selected_fields_match'])
                self.assertEqual(result['state'], 'mismatch')
                self.assertFalse(result['checks'][group + '_layout_resources'])

    def test_wrong_role_owner_shard_and_changed_counts_raise(self):
        for group, index, value in (
            ('identity_before', 1, 0), ('identity_before', 1, 2), ('identity_before', 2, 2),
            ('identity_before', 3, 1), ('identity_before', 4, 2), ('identity_before', 5, 0),
            ('identity_before', 6, 1), ('identity_before', 7, 1), ('identity_before', 8, 0),
            ('identity_after', 8, 0), ('identity_after', 5, U64-1), ('counts_after', 1, 4)):
            args = fixture(True); args[0][group][0][index] = value
            with self.subTest(group=group, index=index), self.assertRaises(ValueError): m.compare(*args)

    def test_duplicate_pet_serial_within_or_across_containers_and_address_raise(self):
        for group, index, value in (('pocket', 0, U64-2), ('pocket', 2, 1), ('stored', 0, U64-1)):
            args = fixture(True); args[0][group][0][index] = value
            with self.subTest(group=group, index=index), self.assertRaises(ValueError): m.compare(*args)
        for column in (0, 1):
            args = fixture(True); row = args[0]['stored'][0].copy()
            row[1-column] += 1
            args[0]['stored'].append(row); sync_counts(args[0])
            with self.subTest(stored_duplicate=column), self.assertRaises(ValueError): m.compare(*args)

    def test_partial_extra_count_overflow_and_null_numeric_frames_raise(self):
        for field in fixture(True)[0]:
            args = fixture(True); del args[0][field]
            with self.subTest(missing=field), self.assertRaises(ValueError): m.compare(*args)
            args = fixture(True); args[0][field].pop()
            with self.subTest(partial=field), self.assertRaises(ValueError): m.compare(*args)
            for bad in (None, True, '1', -1, 2**64):
                args = fixture(True); args[0][field][0][0] = bad
                with self.subTest(field=field, bad=bad), self.assertRaises(ValueError): m.compare(*args)
        args = fixture(); args[0]['extra'] = []
        with self.assertRaises(ValueError): m.compare(*args)
        for field, limit in (('pocket', 24), ('stored', 61)):
            args = fixture(True); args[0][field] *= limit; sync_counts(args[0])
            with self.subTest(overflow=field), self.assertRaises(ValueError): m.compare(*args)
        for group, column, value in (('pocket', 0, 0), ('pocket', 1, 2), ('pocket', 2, 20),
            ('pocket', 3, 0), ('pocket', 3, 65536), ('stored', 1, 60), ('stored', 2, 0)):
            args = fixture(True); args[0][group][0][column] = value
            with self.subTest(group=group, column=column), self.assertRaises(ValueError): m.compare(*args)

    def test_schema_type_serial_unsigned_ordinal_and_observed_width_raise(self):
        for field, tag, column, value in (('role_schema', 105, 2, 4),
            ('role_schema', 104, 3, 0), ('pet_schema', 203, 2, 4), ('pet_schema', 203, 3, 0),
            ('pet_schema', 206, 2, 8), ('pet_schema', 201, 1, 2), ('pet_schema', 201, 4, 2),
            ('pet_schema', 204, 2, 0), ('pet_schema', 206, 2, 1)):
            args = fixture(True); next(r for r in args[0][field] if r[0] == tag)[column] = value
            with self.subTest(field=field, tag=tag, column=column), self.assertRaises(ValueError): m.compare(*args)

    def test_public_completeness_identity_key_and_address_guards(self):
        for field, bad in (('pets_snapshot_complete', False), ('pets_snapshot_complete', 1), ('pets', [])):
            args = fixture(); args[1][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError): m.compare(*args)
        for field, bad in (('name', '1707120701'), ('type', False), ('type', 1)):
            args = fixture(); args[1]['player'][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError): m.compare(*args)
        for field, bad in (('storage', 2), ('slot', 20), ('slot', True), ('resource', 0), ('resource', '208')):
            args = fixture(); args[1]['pets']['1:0'][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError): m.compare(*args)
        args = fixture(); args[1]['pets']['1:00'] = args[1]['pets'].pop('1:0')
        with self.assertRaises(ValueError): m.compare(*args)

    def test_catalog_complete_owned_full_summary_and_resource_guards(self):
        for key, bad in (('complete', False), ('complete', 1), ('invalid_reason', 'pet_update')):
            args = fixture(True); args[2][key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError): m.compare(*args)
        for key, bad in (('unowned', 1), ('unowned', False), ('pet_capacity', 61),
                         ('item_capacity', None), ('stored_gold', -1), ('items', [])):
            args = fixture(True); args[2]['catalog'][key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError): m.compare(*args)
        for key, bad in (('slot', 1), ('resource', 0), ('resource', True), ('raw54', 65536),
                         ('name', 'other'), ('name_hex', '00'), ('name_text_valid', 1)):
            args = fixture(True); args[2]['catalog']['pets']['0'][key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError): m.compare(*args)
        args = fixture(True); del args[2]['catalog']['pets']['0']['raw53']
        with self.assertRaises(ValueError): m.compare(*args)
        args = fixture(True); args[2]['catalog']['items'] = {'0': dict(slot=0, item=8115, count=1)}
        self.assertTrue(m.compare(*args)['selected_fields_match'])
        args[2]['catalog']['items']['0']['count'] = None
        with self.assertRaises(ValueError): m.compare(*args)


if __name__ == '__main__':
    unittest.main()
