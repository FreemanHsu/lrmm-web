"""T299 offline tests: archived old SQL/public evidence plus SYNTHETIC new SQL.

No test in this file is a new real database/save observation. The unchanged
T250-04 archive is historical SQL; changing its slot/cell builds test vectors.
"""
import _paths
import copy
import hashlib
import json
from pathlib import Path
from unittest import mock
import unittest

import pet_pocket_save_model as model
import starter_reward_save_model as save
from pet_view import PetView

ROOT = Path(__file__).resolve().parents[2]
OLD_PATH = ROOT / 'docs/evidence/t250-starter-reward-save-04.json'
MOVE_PATH = ROOT / 'docs/evidence/t292-pet-pocket-move-live-01/report.json'


def fixture():
    old_bytes, move_bytes = OLD_PATH.read_bytes(), MOVE_PATH.read_bytes()
    old, move = json.loads(old_bytes), json.loads(move_bytes)
    public = copy.deepcopy(move['after_public'])
    public['epoch'] = 17  # Synthetic later entry, NOT a new observation.
    public['player']['entity_id'] = 23
    for i, pet in enumerate(public['pets'].values(), 1):
        pet['generation'] = i
    stored = copy.deepcopy(old['comparison']['stored'])
    stored['u_hero'][0].update(now_zone_x=107, now_zone_y=108)
    for pet in stored['u_hench_1']:
        if pet['hench_order'] == 0:
            pet['hench_order'] = 19
    rows = {t: [[save.MARKERS[t]] + ([1] if t == 'u_hero' else [])
                + [int(r[c]) for c in save.COLUMNS[t]] for r in stored[t]] for t in save.TABLES}
    return public, dict(old_sql_report_bytes=old_bytes, move_report_bytes=move_bytes,
        table_rows=[dict(ordinal=1, name=t) for t in save.TABLES], metadata=old['metadata'],
        rows=rows, counts_before=old['counts_before'], counts_after=old['counts_after'])


def change(data, table, column, value, index=0):
    offset = 2 if table == 'u_hero' else 1
    data['rows'][table][index][offset + save.COLUMNS[table].index(column)] = value


def repacket(public, address, raw):
    parsed = PetView.from_packet(b'\x67' + bytes(raw)).public()
    generation = public['pets'][address]['generation']
    public['pets'][address] = dict(parsed['view'], generation=generation,
        origin=parsed['origin'], projection_revision=parsed['revision'],
        provenance=parsed['provenance'], stats_current=parsed['stats_current'],
        record_hex=bytes(raw).hex(), raw_hash=parsed['origin']['raw_hash'])


class PocketSaveTests(unittest.TestCase):
    def test_historical_pins_and_synthetic_new_rows_match_only_partial_fields(self):
        public, data = fixture()
        result = model.compare_pocket_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertEqual(result['persistence'], 'partial_field_observation')
        self.assertFalse(result['historical_sources']['old_sql_is_new_observation'])
        self.assertFalse(result['permanent_pet_identity_inferred'])
        self.assertIn('save_queue_atomicity_and_crash_durability', result['unknown'])
        self.assertEqual(result['source_sql_serial'], '7716366045677772801')
        self.assertEqual(len(result['pet_observations']), 6)
        self.assertEqual([len(x['public_record_hex']) for x in result['pet_observations']], [240] * 6)
        for table, records in result['stored'].items():
            for row in records:
                for column, value in row.items():
                    if 'serial' in column or column == 'exp':
                        self.assertIs(type(value), str)

    def test_archived_real_t296_public_with_synthetic_sql_is_not_new_sql_evidence(self):
        raw = (ROOT / 'docs/evidence/t296-pet-pocket-reentry-live-01/report.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
            '72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e')
        report = json.loads(raw)
        _, data = fixture()
        result = model.compare_pocket_save(report['reentry_public'], **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertEqual(result['persistence'], 'partial_field_observation')

    def test_each_selected_sql_value_is_checked_not_only_wire_mapped_fields(self):
        public, data = fixture()
        mutations = 0
        for table in save.TABLES:
            for row_index, row in enumerate(data['rows'][table]):
                for column_index in range(1, len(row)):
                    with self.subTest(table=table, row=row_index, column=column_index):
                        altered = copy.deepcopy(data)
                        altered['rows'][table][row_index][column_index] += 1
                        try:
                            result = model.compare_pocket_save(public, **altered)
                        except ValueError:
                            pass  # Owner/type/address violations are hard rejections.
                        else:
                            self.assertEqual(result['state'], 'mismatch')
                            self.assertTrue(result['differences'])
                        mutations += 1
        self.assertEqual(mutations, 12 + 12 * 12 + 6 * 32)

    def test_all_118_non_address_pet_bytes_reject_even_self_consistent_projection(self):
        public, data = fixture()
        for offset in range(2, 120):
            with self.subTest(offset=offset):
                altered = copy.deepcopy(public)
                raw = bytearray.fromhex(altered['pets']['1:19']['record_hex'])
                raw[offset] ^= 1
                try:
                    repacket(altered, '1:19', raw)
                    result = model.compare_pocket_save(altered, **data)
                except (ValueError, UnicodeError):
                    pass
                else:
                    self.assertEqual(result['state'], 'mismatch')

    def test_only_three_session_fields_normalize_cell_and_assets_stay_exact(self):
        public, data = fixture()
        for name, value in (('cell', [108, 108]), ('gold', 1), ('hp', 15),
                            ('nickname', 2), ('name', 'other'), ('type', True)):
            with self.subTest(field=name):
                altered = copy.deepcopy(public)
                altered['player'][name] = value
                if name == 'cell':
                    changed = copy.deepcopy(data)
                    change(changed, 'u_hero', 'now_zone_x', 108)
                else:
                    changed = data
                result = model.compare_pocket_save(altered, **changed)
                self.assertEqual(result['state'], 'mismatch')
                self.assertTrue(any(d['path'].startswith('public.player.') for d in result['differences']))

    def test_stale_or_missing_public_completeness_rejected(self):
        public, data = fixture()
        for field, value in [('epoch', 15), ('epoch', True), ('epoch', 0),
            ('pets_snapshot_complete', False), ('skills_snapshot_complete', 1),
            ('quests_snapshot_complete', False)]:
            with self.subTest(field=field, value=value):
                altered = copy.deepcopy(public)
                altered[field] = value
                with self.assertRaises(ValueError):
                    model.compare_pocket_save(altered, **data)
        for field in ('owner', 'barriers', 'unexpected'):
            altered = dict(public, **{field: {}})
            with self.assertRaises(ValueError):
                model.compare_pocket_save(altered, **data)

    def test_pet_redundancy_and_packet_metadata_are_not_ignored(self):
        public, data = fixture()
        for field, value in [('generation', True), ('provenance', 'conversion'),
            ('projection_revision', 1), ('stats_current', 1), ('raw_hash', '0' * 64),
            ('slot', 0), ('extra', 0)]:
            with self.subTest(field=field):
                altered = copy.deepcopy(public)
                altered['pets']['1:19'][field] = value
                with self.assertRaises(ValueError):
                    model.compare_pocket_save(altered, **data)
        altered = copy.deepcopy(public)
        altered['pets']['1:19']['generation'] = altered['pets']['1:1']['generation']
        with self.assertRaises(ValueError):
            model.compare_pocket_save(altered, **data)

    def test_internal_serial_does_not_follow_another_same_resource_pet(self):
        public, data = fixture()
        column = 1 + save.PET_COLUMNS.index('serial')
        rows = data['rows']['u_hench_1']
        rows[0][column], rows[1][column] = rows[1][column], rows[0][column]
        result = model.compare_pocket_save(public, **data)
        self.assertEqual(result['state'], 'mismatch')
        self.assertTrue(any(d['path'].endswith('hench_order') for d in result['differences']))

    def test_duration_drift_never_explained_away_as_elapsed_time(self):
        public, data = fixture()
        change(data, 'u_item', 'duration', 10799, index=2)
        change(data, 'u_hench_1', 'duration', 2964576977)
        result = model.compare_pocket_save(public, **data)
        self.assertEqual(result['state'], 'mismatch')
        self.assertTrue(any(d['path'].endswith('duration') for d in result['differences']))
        self.assertTrue(all(x['interpretation'] == 'unresolved' for x in result['pet_observations']))

    def test_new_metadata_counts_nulls_and_64_bit_values_are_validated(self):
        public, data = fixture()
        cases = []
        for value in (True, float(save.SERIAL), str(save.SERIAL), -1, 2**64, None):
            altered = copy.deepcopy(data)
            change(altered, 'u_hero', 'serial', value)
            cases.append(altered)
        altered = copy.deepcopy(data)
        altered['counts_after'][2][1] -= 1
        cases.append(altered)
        altered = copy.deepcopy(data)
        altered['rows']['u_item'].pop()
        cases.append(altered)
        altered = copy.deepcopy(data)
        altered['metadata']['u_hero'][2]['name'] = 'u_hero__serial__int__1__0'
        cases.append(altered)
        altered = copy.deepcopy(data)
        altered['table_rows'][0]['ordinal'] = 0
        cases.append(altered)
        for i, altered in enumerate(cases):
            with self.subTest(case=i), self.assertRaises(ValueError):
                model.compare_pocket_save(public, **altered)

    def test_nonempty_quests_skills_and_extra_public_fields_fail_closed(self):
        public, data = fixture()
        for table, values in [('u_hero_quest', [1, 1, 10, 0]),
                              ('u_HeroSkill', [1, 1, 1, 1, 0])]:
            altered = copy.deepcopy(data)
            altered['rows'][table] = [[save.MARKERS[table]] + values]
            i = save.TABLES.index(table)
            altered['counts_before'][i][1] = altered['counts_after'][i][1] = 1
            self.assertEqual(model.compare_pocket_save(public, **altered)['state'], 'mismatch')
        altered = copy.deepcopy(public)
        altered['inventory']['pocket']['0']['unknown'] = 1
        self.assertEqual(model.compare_pocket_save(altered, **data)['state'], 'mismatch')

    def test_historical_report_substitution_is_rejected(self):
        public, data = fixture()
        for field in ('old_sql_report_bytes', 'move_report_bytes'):
            altered = dict(data)
            altered[field] += b'\n'
            with self.assertRaisesRegex(ValueError, 'SHA'):
                model.compare_pocket_save(public, **altered)
        altered = dict(data, old_sql_report_bytes=json.loads(data['old_sql_report_bytes']))
        with self.assertRaises(ValueError):
            model.compare_pocket_save(public, **altered)

    def test_reordered_rows_work_and_output_does_not_alias_inputs(self):
        public, data = fixture()
        before = copy.deepcopy((public, data))
        for group in data['rows'].values():
            group.reverse()
        result = model.compare_pocket_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        result['stored']['u_hench_1'][0]['serial'] = 'changed'
        result['pet_observations'][0]['public_duration_raw'][0] = 0
        self.assertEqual(public, before[0])
        for group in data['rows'].values():
            group.reverse()
        self.assertEqual(data, before[1])

    def test_pure_call_no_io_and_no_old_snapshot_comparison(self):
        public, data = fixture()
        with mock.patch('builtins.open', side_effect=AssertionError('I/O')), \
             mock.patch('pathlib.Path.open', side_effect=AssertionError('I/O')), \
             mock.patch('socket.socket', side_effect=AssertionError('network')), \
             mock.patch('subprocess.Popen', side_effect=AssertionError('process')), \
             mock.patch.object(save, 'compare_save', side_effect=AssertionError('old snapshot')), \
             mock.patch.object(save, 'normalize_snapshot', side_effect=AssertionError('invented snapshot')):
            result = model.compare_pocket_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertIs(model.DATA_QUERIES, save.DATA_QUERIES)
        self.assertIs(model.METADATA_QUERIES, save.METADATA_QUERIES)
        self.assertIs(model.validate_rows, save.validate_rows)


if __name__ == '__main__':
    unittest.main()
