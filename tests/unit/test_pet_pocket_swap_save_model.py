"""T309 OFFLINE SYNTHETIC SQL / SYNTHETIC later-session test vectors.

The public records and historical selected SQL are actual pinned T304/T300
archives. Only three session fields and expected SQL orders are adjusted for
offline tests. Nothing here observes a new login, database or saved swap.
"""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest import mock

import pet_pocket_swap_save_model as model
import starter_reward_save_model as save
from pet_view import PetView

ROOT = Path(__file__).resolve().parents[2]
PRIOR_PATH = ROOT / 'docs/evidence/t300-pet-pocket-save-01.json'
SWAP_PATH = ROOT / 'docs/evidence/t304-pet-pocket-swap-live-01/report.json'


def fixture():
    """Actual archived records + explicitly SYNTHETIC current session/SQL."""
    prior_bytes, swap_bytes = PRIOR_PATH.read_bytes(), SWAP_PATH.read_bytes()
    prior, swap = json.loads(prior_bytes), json.loads(swap_bytes)
    public = copy.deepcopy(swap['after_public'])
    public['epoch'] = 21  # Synthetic later session; no real T308 observation.
    public['player']['entity_id'] = 23
    for i, pet in enumerate(public['pets'].values(), 1):
        pet['generation'] = i
    stored = copy.deepcopy(prior['comparison']['stored'])
    for pet in stored['u_hench_1']:
        if pet['hench_order'] == 19:
            pet['hench_order'] = 3
        elif pet['hench_order'] == 3:
            pet['hench_order'] = 19
    rows = {t: [[save.MARKERS[t]] + ([1] if t == 'u_hero' else [])
                + [int(r[c]) for c in save.COLUMNS[t]] for r in stored[t]] for t in save.TABLES}
    return public, dict(prior_sql_report_bytes=prior_bytes, swap_report_bytes=swap_bytes,
        table_rows=[dict(ordinal=1, name=t) for t in save.TABLES], metadata=prior['metadata'],
        rows=rows, counts_before=prior['counts_before'], counts_after=prior['counts_after'])


def change(data, table, column, value, index=0):
    offset = 2 if table == 'u_hero' else 1
    data['rows'][table][index][offset + save.COLUMNS[table].index(column)] = value


def repacket(public, address, raw):
    parsed = PetView.from_packet(b'\x67' + bytes(raw)).public()
    public['pets'][address] = dict(parsed['view'],
        generation=public['pets'][address]['generation'], origin=parsed['origin'],
        projection_revision=parsed['revision'], provenance=parsed['provenance'],
        stats_current=parsed['stats_current'], record_hex=bytes(raw).hex(),
        raw_hash=parsed['origin']['raw_hash'])


class SwapSaveTests(unittest.TestCase):
    def assert_not_match(self, public, data):
        try:
            result = model.compare_swap_save(public, **data)
        except ValueError:
            return
        self.assertEqual(result['state'], 'mismatch')
        self.assertEqual(result['persistence'], 'partial_field_observation')
        self.assertTrue(result['differences'])

    def test_real_archive_pins_with_synthetic_sql_match_only_partial_fields(self):
        public, data = fixture()
        for field, pin in [('prior_sql_report_bytes', model.PRIOR_SQL_SHA256),
                           ('swap_report_bytes', model.SWAP_SHA256)]:
            self.assertEqual(hashlib.sha256(data[field]).hexdigest(), pin)
        result = model.compare_swap_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertEqual(result['persistence'], 'partial_field_observation')
        self.assertEqual(result['differences'], [])
        self.assertFalse(result['historical_sources']['prior_sql_is_new_observation'])
        self.assertFalse(result['permanent_pet_identity_inferred'])
        self.assertEqual(result['source_sql_serial'], '7716366045677772801')
        self.assertEqual(result['target_sql_serial'], '7716366045677772804')
        self.assertIn('save_queue_atomicity_and_crash_durability', result['unknown'])
        self.assertEqual(result['normalized_session_fields'],
                         ['epoch', 'player.entity_id', 'pets.*.generation'])
        prior = json.loads(data['prior_sql_report_bytes'])['comparison']['stored']
        changed = []
        for table in save.TABLES:
            self.assertEqual(len(result['stored'][table]), len(prior[table]))
            for old, new in zip(prior[table], result['stored'][table]):
                for column in save.COLUMNS[table]:
                    if old[column] != new[column]:
                        changed.append((table, new['serial'], column, old[column], new[column]))
                    if 'serial' in column or column == 'exp':
                        self.assertIs(type(new[column]), str)
        self.assertEqual(changed, [
            ('u_hench_1', '7716366045677772801', 'hench_order', 19, 3),
            ('u_hench_1', '7716366045677772804', 'hench_order', 3, 19)])
        self.assertEqual([len(x['public_record_hex']) for x in result['pet_observations']], [240] * 6)

    def test_every_selected_value_and_reader_marker_is_checked(self):
        public, data = fixture()
        mutations = 0
        for table in save.TABLES:
            for ri, row in enumerate(data['rows'][table]):
                for ci in range(len(row)):
                    with self.subTest(table=table, row=ri, column=ci):
                        altered = copy.deepcopy(data)
                        altered['rows'][table][ri][ci] += 1
                        self.assert_not_match(public, altered)
                        mutations += 1
        self.assertEqual(mutations, 13 + 12 * 13 + 6 * 33)

    def test_unswapped_single_sided_and_missing_half_sql_are_not_success(self):
        public, data = fixture()
        for source, target in [(19, 3), (3, 3), (19, 19), (0, 19), (3, 0)]:
            with self.subTest(source=source, target=target):
                altered = copy.deepcopy(data)
                change(altered, 'u_hench_1', 'hench_order', source, 0)
                change(altered, 'u_hench_1', 'hench_order', target, 3)
                self.assert_not_match(public, altered)
        for index in (0, 3):
            altered = copy.deepcopy(data)
            altered['rows']['u_hench_1'].pop(index)
            altered['counts_before'][2][1] = altered['counts_after'][2][1] = 5
            self.assert_not_match(public, altered)

    def test_two_records_relabelled_by_serial_or_resource_do_not_pass(self):
        public, data = fixture()
        for indices, columns in [((0, 3), ['serial']), ((0, 1), ['serial']),
                                 ((0, 3), ['monster_type']),
                                 ((0, 3), [c for c in save.PET_COLUMNS
                                          if c not in ('serial', 'hench_order')])]:
            with self.subTest(indices=indices, columns=columns):
                altered = copy.deepcopy(data)
                a, b = (altered['rows']['u_hench_1'][i] for i in indices)
                for column in columns:
                    ci = 1 + save.PET_COLUMNS.index(column)
                    a[ci], b[ci] = b[ci], a[ci]
                self.assert_not_match(public, altered)

    def test_all_six_complete_120_byte_records_are_compared(self):
        public, data = fixture()
        for address in public['pets']:
            for offset in range(120):
                with self.subTest(address=address, offset=offset):
                    altered = copy.deepcopy(public)
                    raw = bytearray.fromhex(altered['pets'][address]['record_hex'])
                    raw[offset] ^= 1
                    try:
                        repacket(altered, address, raw)
                    except (ValueError, UnicodeError):
                        continue
                    self.assert_not_match(altered, data)

    def test_current_cannot_be_pre_swap_or_same_epoch_archive(self):
        public, data = fixture()
        swap = json.loads(data['swap_report_bytes'])
        with self.assertRaisesRegex(ValueError, 'later passive'):
            model.compare_swap_save(swap['after_public'], **data)
        before = copy.deepcopy(swap['before_public'])
        before['epoch'] = 21
        self.assert_not_match(before, data)

    def test_only_session_fields_normalize_coordinates_never_follow_current(self):
        public, data = fixture()
        for field, value in [('cell', [108, 108]), ('gold', 1), ('hp', 15),
                             ('nickname', 2), ('name', 'other'), ('type', True)]:
            with self.subTest(field=field):
                altered, changed = copy.deepcopy(public), copy.deepcopy(data)
                altered['player'][field] = value
                if field == 'cell':
                    change(changed, 'u_hero', 'now_zone_x', 108)
                result = model.compare_swap_save(altered, **changed)
                self.assertEqual(result['state'], 'mismatch')
                self.assertTrue(any(d['path'].startswith('public.player.') for d in result['differences']))
                if field == 'cell':
                    self.assertTrue(any(d['path'].endswith('now_zone_x') for d in result['differences']))

    def test_epoch_completeness_and_invented_private_fields_rejected(self):
        public, data = fixture()
        for field, value in [('epoch', 19), ('epoch', 17), ('epoch', 0), ('epoch', True),
            ('epoch', 21.0), ('pets_snapshot_complete', False),
            ('skills_snapshot_complete', 1), ('quests_snapshot_complete', False),
            ('owner', {}), ('barriers', {}), ('current_starter_snapshot', {})]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                altered = copy.deepcopy(public)
                altered[field] = value
                model.compare_swap_save(altered, **data)

    def test_pet_complete_packet_and_redundant_projection_must_agree(self):
        public, data = fixture()
        for field, value in [('generation', True), ('generation', 0), ('generation', 1),
            ('provenance', 'conversion'), ('projection_revision', 1), ('stats_current', 1),
            ('raw_hash', '0' * 64), ('slot', 0), ('extra', 0),
            ('record_hex', '00' * 119), ('record_hex', '00' * 121),
            ('record_hex', public['pets']['1:3']['record_hex'].upper())]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                altered = copy.deepcopy(public)
                altered['pets']['1:19'][field] = value
                model.compare_swap_save(altered, **data)
        for address in ('1:3', '1:19'):
            altered = copy.deepcopy(public)
            altered['pets'].pop(address)
            with self.assertRaises(ValueError):
                model.compare_swap_save(altered, **data)

    def test_non_pet_assets_and_unknown_nested_fields_remain_exact(self):
        public, data = fixture()
        for field, value in [('map', '058'), ('skill_points', 1), ('skills', [{}]),
                             ('quests', {'1': 1}), ('inventory', None)]:
            altered = copy.deepcopy(public)
            altered[field] = value
            self.assert_not_match(altered, data)
        for operation in ('value', 'extra', 'missing'):
            altered = copy.deepcopy(public)
            item = altered['inventory']['pocket']['0']
            if operation == 'value':
                item['count'] += 1
            elif operation == 'extra':
                item['unknown'] = 0
            else:
                del item['duration']
            self.assert_not_match(altered, data)

    def test_strict_numeric_types_bounds_and_decimal_precision(self):
        public, data = fixture()
        for table, column in [('u_hench_1', 'serial'), ('u_hench_1', 'exp'),
                              ('u_hero', 'serial'), ('u_item', 'duration')]:
            for value in (True, 1.0, '1', -1, None, 2**64):
                with self.subTest(table=table, column=column, value=value):
                    altered = copy.deepcopy(data)
                    change(altered, table, column, value)
                    with self.assertRaises(ValueError):
                        model.compare_swap_save(public, **altered)
        altered = copy.deepcopy(data)
        change(altered, 'u_hench_1', 'serial', 7716366045677772807)
        result = model.compare_swap_save(public, **altered)
        self.assertEqual(result['state'], 'mismatch')
        self.assertIn('7716366045677772807', [p['serial'] for p in result['stored']['u_hench_1']])

    def test_schema_unknown_columns_wrong_types_and_observed_width_rejected(self):
        public, data = fixture()
        for name in ('u_hench_1__serial__int__1__0', 'u_hench_1__extra__bigint__1__0',
                     'u_item__serial__bigint__1__0', 'u_hench_1__serial__float__1__0'):
            altered = copy.deepcopy(data)
            entry = next(r for r in altered['metadata']['u_hench_1']
                         if r['name'].split('__')[1] == 'serial')
            entry['name'] = name
            with self.subTest(name=name), self.assertRaises(ValueError):
                model.compare_swap_save(public, **altered)
        altered = copy.deepcopy(data)
        entry = next(r for r in altered['metadata']['u_hench_1']
                     if r['name'].split('__')[1] == 'monster_type')
        entry['name'] = 'u_hench_1__monster_type__tinyint__0__0'
        with self.assertRaises(ValueError):
            model.compare_swap_save(public, **altered)

    def test_table_row_and_metadata_shapes_rejected(self):
        public, data = fixture()
        cases = []
        for key in ('table_rows', 'metadata', 'rows'):
            altered = copy.deepcopy(data)
            altered[key] = {} if key == 'table_rows' else []
            cases.append(altered)
        for key in ('metadata', 'rows'):
            altered = copy.deepcopy(data)
            altered[key]['unknown_table'] = []
            cases.append(altered)
        for key in ('metadata', 'rows'):
            altered = copy.deepcopy(data)
            if key == 'metadata':
                altered[key]['u_hench_1'][0]['extra'] = 1
            else:
                altered[key]['u_hench_1'][0].append(0)
            cases.append(altered)
        for ordinal in (0, True):
            altered = copy.deepcopy(data)
            altered['table_rows'][0]['ordinal'] = ordinal
            cases.append(altered)
        for i, altered in enumerate(cases):
            with self.subTest(case=i), self.assertRaises(ValueError):
                model.compare_swap_save(public, **altered)

    def test_counts_null_transport_duplicate_serial_and_address_rejected(self):
        public, data = fixture()
        cases = []
        altered = copy.deepcopy(data)
        altered['counts_after'][2][1] -= 1
        cases.append(altered)
        altered = copy.deepcopy(data)
        altered['rows']['u_item'].pop()
        cases.append(altered)
        altered = copy.deepcopy(data)
        altered['counts_before'][2][1] = altered['counts_after'][2][1] = 24
        cases.append(altered)
        altered = copy.deepcopy(data)
        altered['counts_before'][2][1] = True
        cases.append(altered)
        for column, value in [('serial', 7716366045677772802), ('serial', 0),
                               ('hench_order', 1), ('position', 2), ('id_idx', 2),
                               ('hero_order', 2), ('duration', None)]:
            altered = copy.deepcopy(data)
            change(altered, 'u_hench_1', column, value)
            cases.append(altered)
        for i, altered in enumerate(cases):
            with self.subTest(case=i), self.assertRaises(ValueError):
                model.compare_swap_save(public, **altered)

    def test_new_quest_skill_rows_are_not_hidden_by_matching_counts(self):
        public, data = fixture()
        for table, values in [('u_hero_quest', [1, 1, 10, 0]),
                              ('u_HeroSkill', [1, 1, 1, 1, 0])]:
            altered = copy.deepcopy(data)
            altered['rows'][table] = [[save.MARKERS[table]] + values]
            i = save.TABLES.index(table)
            altered['counts_before'][i][1] = altered['counts_after'][i][1] = 1
            self.assert_not_match(public, altered)

    def test_duration_values_remain_unresolved_and_must_not_drift(self):
        public, data = fixture()
        change(data, 'u_hench_1', 'duration', 1)
        change(data, 'u_item', 'duration', 10799)
        result = model.compare_swap_save(public, **data)
        self.assertEqual(result['state'], 'mismatch')
        self.assertTrue(any(d['path'].endswith('duration') for d in result['differences']))
        self.assertTrue(all(x['interpretation'] == 'unresolved' for x in result['pet_observations']))

    def test_exact_historical_bytes_required_and_substitution_rejected(self):
        public, data = fixture()
        for field in ('prior_sql_report_bytes', 'swap_report_bytes'):
            for value in (data[field] + b'\n', json.loads(data[field]), bytearray(data[field]),
                          b'', b' ' * (4 * 1024 * 1024 + 1)):
                altered = dict(data, **{field: value})
                with self.subTest(field=field, kind=type(value)), self.assertRaises(ValueError):
                    model.compare_swap_save(public, **altered)

    def test_historical_semantic_guards_independent_of_hash_pin(self):
        # TEST ONLY: repin altered archives to exercise semantic guards behind
        # the immutable production pins; these are not replacement evidence.
        public, data = fixture()
        for case in ('prior_public', 'prior_sql', 'prior_count', 'before_asset',
                     'after_asset', 'source_bytes', 'target_bytes', 'generation', 'epoch'):
            field = 'prior_sql_report_bytes' if case.startswith('prior') else 'swap_report_bytes'
            pin = 'PRIOR_SQL_SHA256' if case.startswith('prior') else 'SWAP_SHA256'
            report = json.loads(data[field])
            if case == 'prior_public':
                report['current_public']['player']['cell'][0] += 1
            elif case == 'prior_sql':
                report['comparison']['stored']['u_hench_1'][0]['hp'] += 1
            elif case == 'prior_count':
                report['counts_after'][2][1] -= 1
            elif case in ('before_asset', 'after_asset'):
                report[case.split('_')[0] + '_public']['player']['gold'] += 1
            elif case in ('source_bytes', 'target_bytes'):
                address = '1:19' if case == 'source_bytes' else '1:3'
                raw = bytearray.fromhex(report['after_public']['pets'][address]['record_hex'])
                raw[92] ^= 1
                repacket(report['after_public'], address, raw)
            elif case == 'generation':
                report['after_public']['pets']['1:19']['generation'] = 9
            else:
                report['after_public']['epoch'] = 20
            raw = json.dumps(report).encode('utf-8')
            altered = dict(data, **{field: raw})
            with self.subTest(case=case), mock.patch.object(model, pin, hashlib.sha256(raw).hexdigest()):
                with self.assertRaises(ValueError):
                    model.compare_swap_save(public, **altered)

    def test_reordered_sql_rows_and_independent_output_without_input_mutation(self):
        public, data = fixture()
        for group in data['rows'].values():
            group.reverse()
        for group in data['metadata'].values():
            group.reverse()
        data['table_rows'].reverse()
        before = copy.deepcopy((public, data))
        result = model.compare_swap_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        result['stored']['u_hench_1'][0]['serial'] = 'changed'
        result['pet_observations'][0]['public_duration_raw'][0] = 0
        self.assertEqual((public, data), before)

    def test_pure_call_has_no_io_executor_or_old_snapshot_normalization(self):
        public, data = fixture()
        with mock.patch('builtins.open', side_effect=AssertionError('I/O')), \
             mock.patch('pathlib.Path.open', side_effect=AssertionError('I/O')), \
             mock.patch('socket.socket', side_effect=AssertionError('network')), \
             mock.patch('subprocess.Popen', side_effect=AssertionError('process')), \
             mock.patch.object(save, 'compare_save', side_effect=AssertionError('old snapshot')), \
             mock.patch.object(save, 'normalize_snapshot', side_effect=AssertionError('invented snapshot')):
            self.assertEqual(model.compare_swap_save(public, **data)['state'], 'compared_fields_match')
        for name in ('TABLES', 'COLUMNS', 'CAPACITIES', 'MARKERS', 'TABLE_QUERY',
                     'METADATA_QUERIES', 'METADATA_GROUP_QUERY', 'COUNT_QUERY', 'DATA_QUERIES',
                     'validate_tables', 'validate_metadata', 'validate_counts', 'validate_rows',
                     'split_metadata_group'):
            self.assertIs(getattr(model, name), getattr(save, name))


if __name__ == '__main__':
    unittest.main()
