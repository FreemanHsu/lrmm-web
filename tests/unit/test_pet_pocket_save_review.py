"""T301 independent archive review. Every current SQL row here is SYNTHETIC.

No live service, SQL, helper execution, credentials, or runtime journal access.
These focused combination/boundary checks do not duplicate T299's byte matrix.
"""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import unittest

import pet_pocket_save_model as model


ROOT = Path(__file__).resolve().parents[2]
ARCHIVES = {
    'old': ('docs/evidence/t250-starter-reward-save-04.json',
            '5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e'),
    'move': ('docs/evidence/t292-pet-pocket-move-live-01/report.json',
             'bb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96'),
    'entry': ('docs/evidence/t296-pet-pocket-reentry-live-01/report.json',
              '72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e'),
}


class PocketSaveIndependentReview(unittest.TestCase):
    def setUp(self):
        raw = {k: (ROOT / p).read_bytes() for k, (p, _) in ARCHIVES.items()}
        for key, (_, digest) in ARCHIVES.items():
            self.assertEqual(hashlib.sha256(raw[key]).hexdigest(), digest)
        self.archives = {k: json.loads(v) for k, v in raw.items()}
        old = self.archives['old']
        self.public = copy.deepcopy(self.archives['entry']['reentry_public'])
        # Independent explicit transformation of the historical SQL fixture.
        # This is not a query result or evidence that new SQL was observed.
        records = copy.deepcopy(old['comparison']['stored'])
        source = next(r for r in records['u_hench_1'] if r['hench_order'] == 0)
        self.assertEqual(source['serial'], '7716366045677772801')
        source['hench_order'] = 19
        records['u_hero'][0]['now_zone_x'] = 107
        records['u_hero'][0]['now_zone_y'] = 108
        self.data = dict(old_sql_report_bytes=raw['old'], move_report_bytes=raw['move'],
            table_rows=[{'ordinal': 1, 'name': t} for t in model.TABLES],
            metadata=copy.deepcopy(old['metadata']),
            counts_before=copy.deepcopy(old['counts_before']),
            counts_after=copy.deepcopy(old['counts_after']),
            rows={t: [[model.MARKERS[t]] + ([1] if t == 'u_hero' else [])
                      + [int(r[c]) for c in model.COLUMNS[t]] for r in records[t]]
                  for t in model.TABLES})

    def put(self, data, table, column, value, row=0):
        data['rows'][table][row][(2 if table == 'u_hero' else 1)
                                + model.COLUMNS[table].index(column)] = value

    def compare(self, public=None, data=None):
        return model.compare_pocket_save(self.public if public is None else public,
                                        **(self.data if data is None else data))

    def test_archive_bridge_is_exact_and_result_keeps_limits(self):
        move = self.archives['move']
        before, after = copy.deepcopy(move['before_public']), copy.deepcopy(move['after_public'])
        source = before['pets'].pop('1:0')
        target = after['pets'].pop('1:19')
        self.assertEqual(before, after)
        self.assertEqual(bytes.fromhex(source['record_hex'])[:2], b'\x01\x00')
        self.assertEqual(bytes.fromhex(target['record_hex'])[:2], b'\x01\x13')
        self.assertEqual(bytes.fromhex(source['record_hex'])[2:], bytes.fromhex(target['record_hex'])[2:])
        self.assertEqual(self.public['player']['cell'], [107, 108])
        for key, pet in self.public['pets'].items():
            self.assertEqual(pet['record_hex'], move['after_public']['pets'][key]['record_hex'])
        result = self.compare()
        self.assertEqual(result['state'], 'compared_fields_match')
        self.assertEqual(result['differences'], [])
        self.assertEqual(result['persistence'], 'partial_field_observation')
        self.assertEqual(result['normalized_session_fields'],
                         ['epoch', 'player.entity_id', 'pets.*.generation'])
        self.assertFalse(result['historical_sources']['old_sql_is_new_observation'])
        self.assertFalse(result['permanent_pet_identity_inferred'])
        self.assertIn('current_owner_freshness_normal_close_and_action_trace_require_external_driver',
                      result['unknown'])
        self.assertTrue(all(p['interpretation'] == 'unresolved' for p in result['pet_observations']))

    def test_duplicate_addresses_rejected_even_when_counts_are_consistent(self):
        for table, changes in [('u_item', {'socket_type': 0, 'socket_num': 0}),
                               ('u_hench_1', {'position': 1, 'hench_order': 19})]:
            data = copy.deepcopy(self.data)
            # Add a valid-looking extra row and update both count snapshots.
            data['rows'][table].append(copy.deepcopy(data['rows'][table][0]))
            last = len(data['rows'][table]) - 1
            if table == 'u_hench_1':
                self.put(data, table, 'serial', 7716366045677772899, last)
            for key, value in changes.items():
                self.put(data, table, key, value, last)
            i = model.TABLES.index(table)
            data['counts_before'][i][1] += 1
            data['counts_after'][i][1] += 1
            with self.subTest(table=table), self.assertRaisesRegex(ValueError, 'Duplicate stored address'):
                self.compare(data=data)

    def test_legal_address_change_mismatches_but_outside_capacity_rejects(self):
        cases = [('u_item', 'socket_type', 2, 'socket_num', 14, 15),
                 ('u_item', 'socket_type', 0, 'socket_num', 79, 80),
                 ('u_hench_1', 'position', 0, 'hench_order', 2, 3),
                 ('u_hench_1', 'position', 1, 'hench_order', 18, 20)]
        for table, domain, storage, column, legal, illegal in cases:
            data = copy.deepcopy(self.data)
            self.put(data, table, domain, storage)
            self.put(data, table, column, legal)
            with self.subTest(table=table, storage=storage):
                self.assertEqual(self.compare(data=data)['state'], 'mismatch')
                self.put(data, table, column, illegal)
                with self.assertRaisesRegex(ValueError, 'Invalid .* address'):
                    self.compare(data=data)

    def test_unsigned_and_signed_bigint_preserve_exact_decimal(self):
        for unsigned, accepted, rejected in [(True, 2**64 - 1, 2**64),
                                              (False, 2**63 - 1, 2**63)]:
            data = copy.deepcopy(self.data)
            for meta in data['metadata']['u_item']:
                if meta['name'].startswith('u_item__serial__'):
                    meta['name'] = f'u_item__serial__bigint__{int(unsigned)}__0'
            self.put(data, 'u_item', 'serial', accepted)
            result = self.compare(data=data)
            self.assertEqual(result['state'], 'mismatch')
            self.assertIn(str(accepted), [r['serial'] for r in result['stored']['u_item']])
            self.put(data, 'u_item', 'serial', rejected)
            with self.subTest(unsigned=unsigned), self.assertRaises(ValueError):
                self.compare(data=data)

    def test_schema_and_owner_cross_grafts_cannot_match(self):
        cases = []
        data = copy.deepcopy(self.data)
        data['metadata']['u_item'][0]['name'] = 'u_hero__id_idx__int__1__0'
        cases.append(data)
        data = copy.deepcopy(self.data)
        data['metadata']['u_item'][1]['ordinal'] = data['metadata']['u_item'][0]['ordinal']
        cases.append(data)
        data = copy.deepcopy(self.data)
        data['table_rows'][1] = copy.deepcopy(data['table_rows'][0])
        cases.append(data)
        data = copy.deepcopy(self.data)
        self.put(data, 'u_hench_1', 'id_idx', 2)
        self.put(data, 'u_hench_1', 'hero_order', 2)
        cases.append(data)
        for i, data in enumerate(cases):
            with self.subTest(case=i), self.assertRaises(ValueError):
                self.compare(data=data)

    def test_synchronized_public_and_sql_item_duration_drift_still_mismatches(self):
        public = copy.deepcopy(self.public)
        public['inventory']['pocket']['0']['duration'] = 10799
        data = copy.deepcopy(self.data)
        item_slot = 1 + model.COLUMNS['u_item'].index('socket_num')
        item_row = next(i for i, row in enumerate(data['rows']['u_item']) if row[item_slot] == 0)
        self.put(data, 'u_item', 'duration', 10799, item_row)
        result = self.compare(public=public, data=data)
        self.assertEqual(result['state'], 'mismatch')
        paths = [d['path'] for d in result['differences']]
        self.assertIn('public.inventory.pocket.0.duration', paths)
        self.assertIn('sql.u_item.0:0.duration', paths)

    def test_raw_hash_repair_does_not_replace_packet_reparse(self):
        public = copy.deepcopy(self.public)
        row = public['pets']['1:19']
        raw = bytearray.fromhex(row['record_hex'])
        raw[35] += 1  # Alter actual level, leave visible level stale.
        encoded, digest = raw.hex(), hashlib.sha256(raw).hexdigest()
        row['record_hex'] = row['origin']['record_hex'] = encoded
        row['raw_hash'] = row['origin']['raw_hash'] = digest
        with self.assertRaisesRegex(ValueError, 'differs from actual complete record'):
            self.compare(public=public)

    def test_malformed_nested_public_never_claims_match(self):
        for replacement in [None, [], {'pocket': {}}, {'pocket': {'00': {}}, 'equipment': {}}]:
            public = copy.deepcopy(self.public)
            public['inventory'] = replacement
            with self.subTest(replacement=replacement):
                result = self.compare(public=public)
                self.assertEqual(result['state'], 'mismatch')
                self.assertTrue(result['differences'])
        public = copy.deepcopy(self.public)
        public['inventory'] = public  # Bounded recursion, never an unbounded traversal.
        with self.assertRaisesRegex(ValueError, 'exceeds bounds'):
            self.compare(public=public)


if __name__ == '__main__':
    unittest.main()
