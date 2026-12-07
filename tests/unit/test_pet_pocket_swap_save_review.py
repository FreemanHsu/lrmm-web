"""T311 independent OFFLINE review: archived public + SYNTHETIC SQL/session.

No database, private snapshot, new wire observation, or actual reentry.
"""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest import mock

import pet_pocket_swap_save_model as model


ROOT = Path(__file__).resolve().parents[2]
PAIR = {'7716366045677772801': (19, 3), '7716366045677772804': (3, 19)}


def fixture():
    prior_bytes = (ROOT / 'docs/evidence/t300-pet-pocket-save-01.json').read_bytes()
    swap_bytes = (ROOT / 'docs/evidence/t304-pet-pocket-swap-live-01/report.json').read_bytes()
    prior, swap = json.loads(prior_bytes), json.loads(swap_bytes)
    public = copy.deepcopy(swap['after_public'])
    public['epoch'] = 21  # Synthetic, never an observed T308 entry.
    public['player']['entity_id'] = 8191
    for i, address in enumerate(sorted(public['pets']), 30):
        public['pets'][address]['generation'] = i
    rows = {}
    for table in model.TABLES:
        rows[table] = []
        for old in prior['comparison']['stored'][table]:
            row = copy.deepcopy(old)
            if table == 'u_hench_1' and row['serial'] in PAIR:
                before, after = PAIR[row['serial']]
                assert row['position'] == 1 and row['hench_order'] == before
                row['hench_order'] = after
            rows[table].append([model.MARKERS[table]] + ([1] if table == 'u_hero' else [])
                               + [int(row[c]) for c in model.COLUMNS[table]])
    return public, dict(prior_sql_report_bytes=prior_bytes, swap_report_bytes=swap_bytes,
        table_rows=[{'ordinal': 1, 'name': t} for t in model.TABLES],
        metadata=prior['metadata'], rows=rows,
        counts_before=prior['counts_before'], counts_after=prior['counts_after'])


def cell(data, serial, column, value):
    columns = model.COLUMNS['u_hench_1']
    row = next(r for r in data['rows']['u_hench_1'] if r[1 + columns.index('serial')] == serial)
    row[1 + columns.index(column)] = value


class SwapSaveReviewTests(unittest.TestCase):
    def mismatch(self, public, data):
        result = model.compare_swap_save(public, **data)
        self.assertEqual(result['state'], 'mismatch')
        self.assertEqual(result['persistence'], 'partial_field_observation')
        self.assertTrue(result['differences'])
        return result

    def test_independent_exact_pair_and_347_selected_values(self):
        public, data = fixture()
        result = model.compare_swap_save(public, **data)
        self.assertEqual(result['state'], 'compared_fields_match')
        prior = json.loads(data['prior_sql_report_bytes'])['comparison']['stored']
        changes, count = [], 0
        for table in model.TABLES:
            self.assertEqual(len(prior[table]), len(result['stored'][table]))
            for old, new in zip(prior[table], result['stored'][table]):
                for column in model.COLUMNS[table]:
                    count += 1
                    if old[column] != new[column]:
                        changes.append((table, old['serial'], column, old[column], new[column]))
        self.assertEqual(count, 347)  # 367 transport cells include 20 markers/name-match.
        self.assertEqual(changes, [('u_hench_1', s, 'hench_order', *orders)
                                   for s, orders in PAIR.items()])
        self.assertEqual(result['normalized_session_fields'],
                         ['epoch', 'player.entity_id', 'pets.*.generation'])
        self.assertFalse(result['permanent_pet_identity_inferred'])
        self.assertFalse(result['historical_sources']['prior_sql_is_new_observation'])
        self.assertTrue(all(o['interpretation'] == 'unresolved' for o in result['pet_observations']))

    def test_public_wrong_nested_shapes_fail_without_mapping_crashes(self):
        public, data = fixture()
        for path in [('inventory',), ('inventory', 'pocket'), ('inventory', 'equipment'),
                     ('inventory', 'pocket', '0'), ('player', 'stats'), ('skills',), ('quests',)]:
            for value in (None, [], {}, True, 0, '0'):
                altered = copy.deepcopy(public)
                parent = altered
                for key in path[:-1]:
                    parent = parent[key]
                if parent[path[-1]] == value and type(parent[path[-1]]) is type(value):
                    continue
                parent[path[-1]] = value
                with self.subTest(path=path, value=value):
                    self.mismatch(altered, data)
        for key in ('player', 'pets'):
            for value in (None, [], True, 0, '0'):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    model.compare_swap_save(dict(public, **{key: value}), **data)

    def test_native_sql_structure_types_rejected(self):
        public, data = fixture()
        for field in ('table_rows', 'metadata', 'rows', 'counts_before', 'counts_after'):
            for value in (None, False, 0, '0', (), set()):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    model.compare_swap_save(public, **dict(data, **{field: value}))
        for field in ('rows', 'metadata'):
            for value in (None, {}, (), '0'):
                altered = copy.deepcopy(data)
                altered[field]['u_hench_1'] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    model.compare_swap_save(public, **altered)

    def test_valid_unique_addresses_do_not_hide_partial_or_wrong_pair(self):
        public, data = fixture()
        for a, b in ((3, 0), (0, 19), (19, 0), (0, 3), (2, 19)):
            altered = copy.deepcopy(data)
            cell(altered, 7716366045677772801, 'hench_order', a)
            cell(altered, 7716366045677772804, 'hench_order', b)
            if a == 2:
                cell(altered, 7716366045677772803, 'hench_order', 3)
            with self.subTest(a=a, b=b):
                self.mismatch(public, altered)
        altered = copy.deepcopy(data)
        cell(altered, 7716366045677772801, 'position', 0)
        cell(altered, 7716366045677772801, 'hench_order', 0)
        self.mismatch(public, altered)

    def test_sql_serial_signed_unsigned_maxima_keep_exact_precision(self):
        public, data = fixture()
        for unsigned, maximum in ((False, 2**63 - 1), (True, 2**64 - 1)):
            altered = copy.deepcopy(data)
            entry = next(r for r in altered['metadata']['u_hench_1']
                         if r['name'].split('__')[1] == 'serial')
            entry['name'] = f'u_hench_1__serial__bigint__{int(unsigned)}__0'
            cell(altered, 7716366045677772801, 'serial', maximum)
            result = self.mismatch(public, altered)
            self.assertIn(str(maximum), [p['serial'] for p in result['stored']['u_hench_1']])
            cell(altered, maximum, 'serial', maximum + 1)
            with self.assertRaises(ValueError):
                model.compare_swap_save(public, **altered)

    def test_no_extra_unknown_or_identity_field_is_normalized(self):
        public, data = fixture()
        for path in [('inventory',), ('inventory', 'pocket', '0'), ('player', 'guild')]:
            altered = copy.deepcopy(public)
            parent = altered
            for key in path:
                parent = parent[key]
            parent['unmapped_extra'] = None
            self.mismatch(altered, data)
        for extra in ('sql_serial', 'owner', 'barriers'):
            altered = copy.deepcopy(public)
            altered['pets']['1:3'][extra] = '7716366045677772801'
            with self.assertRaises(ValueError):
                model.compare_swap_save(altered, **data)

    def test_historical_normalized_rows_are_not_permissively_coerced(self):
        public, data = fixture()
        # TEST ONLY repinning reaches the semantic layer; no substituted archive
        # can pass unmodified production pins. Valid decimal output is canonical.
        for value in (7716366045677772801, 7716366045677772801.0, True, None,
                      '+7716366045677772801', '07716366045677772801'):
            report = json.loads(data['prior_sql_report_bytes'])
            report['comparison']['stored']['u_hench_1'][0]['serial'] = value
            raw = json.dumps(report).encode()
            altered = dict(data, prior_sql_report_bytes=raw)
            with self.subTest(value=value), self.assertRaises(ValueError):
                model.compare_swap_save(public, **altered)
            if value is not None:
                with mock.patch.object(model, 'PRIOR_SQL_SHA256', hashlib.sha256(raw).hexdigest()):
                    with self.subTest(repin=value), self.assertRaises(ValueError):
                        model.compare_swap_save(public, **altered)

    def test_only_three_session_fields_change_with_bounded_native_json(self):
        public, data = fixture()
        public['epoch'] = 2**53 - 1
        for i, address in enumerate(sorted(public['pets'])):
            public['pets'][address]['generation'] = 2**53 - 1 - i
        self.assertEqual(model.compare_swap_save(public, **data)['state'], 'compared_fields_match')
        for field, value in (('epoch', 2**53), ('epoch', 20.0), ('inventory', ())):
            with self.subTest(field=field), self.assertRaises(ValueError):
                model.compare_swap_save(dict(public, **{field: value}), **data)
        altered = copy.deepcopy(public)
        altered['player']['stats'][0] = True
        self.mismatch(altered, data)


if __name__ == '__main__':
    unittest.main()
