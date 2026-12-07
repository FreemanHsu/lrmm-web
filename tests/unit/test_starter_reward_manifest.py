"""Synthetic configuration tests; no current rows, game or generated pets."""
import _paths
import copy
import hashlib
import json
import unittest

from starter_reward_manifest import derive_expected_manifest


def rows():
    items = [dict(idx=resource, type=0, maxCnt=999, duration=0, duration_type=0)
             for resource in (5904, 5905, 5906, 5907, 5908, 5909, 5910,
                              8115, 8326, 8423, 8593)]
    monsters = [dict(type=resource, start_base_level=7, restrict_type=0,
                     sp=62, sexratio=50, duration=0, duration_type=0)
                for resource in (208, 278, 327, 341)]
    return items, monsters


class StarterRewardManifestTests(unittest.TestCase):
    def test_exact_calls_and_totals_preserve_duplicate_attempts(self):
        manifest = derive_expected_manifest(*rows())
        self.assertEqual(manifest['state'], 'configuration_derived')
        self.assertEqual(manifest['configuration_status'], 'supported')
        self.assertEqual(manifest['unsupported_reasons'], [])
        self.assertEqual([(r['script_call'], r['resource'], r['requested_quantity'],
                           r['expected_quantity']) for r in manifest['item_calls']],
            [(5, 8326, 1, 1), (6, 8593, 99, 99), (7, 8115, 10, 10),
             (14, 5904, 1, 1), (15, 5905, 1, 1), (16, 5906, 1, 1),
             (17, 5907, 1, 1), (18, 5908, 1, 1), (19, 5908, 1, 1),
             (20, 5909, 1, 1), (21, 5909, 1, 1), (22, 5910, 1, 1)])
        self.assertEqual(manifest['item_totals'], [
            dict(resource=r, expected_quantity=q) for r, q in
            ((5904, 1), (5905, 1), (5906, 1), (5907, 1), (5908, 2),
             (5909, 2), (5910, 1), (8115, 10), (8326, 1), (8593, 99))])
        self.assertEqual([(r['script_call'], r['resource']) for r in manifest['pet_calls']],
                         [(8, 208), (9, 208), (10, 208), (11, 341), (12, 327), (13, 278)])

    def test_stack_capacity_is_per_whole_call_not_partial_or_per_piece(self):
        for resource, requested in ((8593, 99), (8115, 10)):
            for capacity, quantity, outcome in (
                    (0, 1, 'nonstackable_single'),
                    (1, 0, 'configuration_reject'),
                    (requested - 1, 0, 'configuration_reject'),
                    (requested, requested, 'stack_capacity_sufficient'),
                    (65535, requested, 'stack_capacity_sufficient')):
                with self.subTest(resource=resource, capacity=capacity):
                    items, monsters = rows()
                    next(row for row in items if row['idx'] == resource)['maxCnt'] = capacity
                    manifest = derive_expected_manifest(items, monsters)
                    call = next(row for row in manifest['item_calls'] if row['resource'] == resource)
                    self.assertEqual(call['expected_quantity'], quantity)
                    self.assertEqual(call['configuration_outcome'], outcome)
                    self.assertEqual(manifest['configuration_status'],
                                     'unsupported' if outcome == 'configuration_reject' else 'supported')
                    # A rejected early call does not erase later calls or pets.
                    self.assertEqual(manifest['item_calls'][-1]['expected_quantity'], 1)
                    self.assertEqual(len(manifest['pet_calls']), 6)

    def test_duplicate_nonstackable_or_capacity_one_still_totals_two(self):
        for capacity in (0, 1, 2):
            items, monsters = rows()
            for row in items:
                if row['idx'] in (5908, 5909):
                    row['maxCnt'] = capacity
                    row['type'] = 60
            manifest = derive_expected_manifest(items, monsters)
            for resource in (5908, 5909):
                calls = [r for r in manifest['item_calls'] if r['resource'] == resource]
                self.assertEqual([r['expected_quantity'] for r in calls], [1, 1])
                self.assertEqual([r['configuration']['type'] for r in calls], [60, 60])
                self.assertEqual(next(r['expected_quantity'] for r in manifest['item_totals']
                                      if r['resource'] == resource), 2)

    def test_negative_empty_baseline_is_separate_and_keeps_duration(self):
        items, monsters = rows()
        config = next(row for row in items if row['idx'] == 8423)
        config.update(type=60, maxCnt=0, duration=65535, duration_type=255)
        manifest = derive_expected_manifest(items, monsters)
        self.assertEqual(manifest['negative_item_call'], dict(
            script_call=4, resource=8423, requested_quantity=-999, baseline_quantity=0,
            expected_quantity=0, configuration_outcome='no_change',
            notification_expectation='no_85_required', configuration=config))
        self.assertNotIn(8423, [r['resource'] for r in manifest['item_totals']])

    def test_all_sp_masks_expand_only_bits_two_through_thirty_two(self):
        for sp in range(256):
            items, monsters = rows()
            monsters[0]['sp'] = sp
            call = derive_expected_manifest(items, monsters)['pet_calls'][0]
            expected = [number for bit, number in ((2, 1), (4, 2), (8, 3), (16, 4), (32, 5))
                        if sp & bit]
            self.assertEqual(call['candidate_values'], expected)
            self.assertEqual(call['candidate_count'], len(expected))
            self.assertEqual(call['configuration_status'], 'supported' if expected else 'unsupported')

    def test_empty_candidate_is_not_replaced_by_default_or_predicted_pet(self):
        items, monsters = rows()
        monsters[0]['sp'] = 193  # Only unrelated bits: 0x80|0x40|0x01.
        manifest = derive_expected_manifest(items, monsters)
        self.assertEqual(manifest['configuration_status'], 'unsupported')
        self.assertEqual(manifest['unsupported_reasons'], [
            dict(script_call=n, resource=208, reason='empty_candidate_set') for n in (8, 9, 10)])
        self.assertEqual(manifest['pet_calls'][0]['candidate_values'], [])
        self.assertEqual(manifest['pet_calls'][3]['configuration_status'], 'supported')

    def test_level_parameters_are_not_a_sampled_interval_or_lua_argument(self):
        for mask, maximum in ((0, 32), (1, 32), (16, 7), (255, 7)):
            items, monsters = rows()
            monsters[0].update(restrict_type=mask, duration=65535, duration_type=2, sexratio=255)
            pet = derive_expected_manifest(items, monsters)['pet_calls'][0]
            self.assertEqual(pet['lua_argument'], 1)
            self.assertEqual(pet['level_parameters'], dict(current_level_u16=7,
                maximum_level_u16=maximum, b_plus_25_untruncated=32,
                addition_overflow=False, restricted_to_base=bool(mask & 16)))
            self.assertEqual(pet['configuration'], monsters[0])

    def test_overflow_is_preserved_and_profile_reject_is_not_server_reject(self):
        for base in (0, 65510, 65511, 65535):
            for mask in (0, 16):
                with self.subTest(base=base, restrict=mask):
                    items, monsters = rows()
                    monsters[0].update(start_base_level=base, restrict_type=mask)
                    manifest = derive_expected_manifest(items, monsters)
                    pet = manifest['pet_calls'][0]
                    levels = pet['level_parameters']
                    self.assertEqual(levels['current_level_u16'], base)
                    self.assertEqual(levels['b_plus_25_untruncated'], base + 25)
                    self.assertEqual(levels['maximum_level_u16'],
                                     base if mask else (base + 25) % 65536)
                    self.assertEqual(levels['addition_overflow'], base > 65510)
                    self.assertEqual(pet['unsupported_reasons'],
                                     ['web_profile_intermediate_overflow'] if base > 65510 else [])
                    self.assertEqual(manifest['configuration_status'],
                                     'unsupported' if base > 65510 else 'supported')

    def test_strict_schema_and_containers(self):
        for table in (0, 1):
            for invalid in (None, {}, (), '', 1, True):
                args = list(rows())
                args[table] = invalid
                with self.subTest(table=table, invalid=invalid), self.assertRaises(ValueError):
                    derive_expected_manifest(*args)
            for bad_row in (None, [], (), 1):
                args = list(rows())
                args[table][0] = bad_row
                with self.assertRaises(ValueError):
                    derive_expected_manifest(*args)
            for field in rows()[table][0]:
                args = list(rows())
                del args[table][0][field]
                with self.assertRaises(ValueError):
                    derive_expected_manifest(*args)
            args = list(rows())
            args[table][0]['enabled'] = 1
            with self.assertRaises(ValueError):
                derive_expected_manifest(*args)

    def test_every_field_rejects_bool_noninteger_and_unsigned_overflow(self):
        maxima = ({'idx': 65535, 'type': 255, 'maxCnt': 65535, 'duration': 65535,
                   'duration_type': 255},
                  {'type': 65535, 'start_base_level': 65535, 'restrict_type': 255,
                   'sp': 255, 'sexratio': 255, 'duration': 65535, 'duration_type': 255})
        for table, fields in enumerate(maxima):
            for field, maximum in fields.items():
                for invalid in (True, False, None, 1.0, '1', -1, maximum + 1):
                    args = list(rows())
                    args[table][0][field] = invalid
                    before = copy.deepcopy(args)
                    with self.subTest(table=table, field=field, invalid=invalid):
                        with self.assertRaises(ValueError):
                            derive_expected_manifest(*args)
                        self.assertEqual(args, before)

    def test_id_sets_must_be_complete_unique_and_fixed(self):
        for table, identity in ((0, 'idx'), (1, 'type')):
            for alteration in ('missing', 'extra', 'duplicate', 'unknown'):
                args = list(rows())
                if alteration == 'missing':
                    args[table].pop()
                elif alteration == 'extra':
                    args[table].append(args[table][0].copy())
                elif alteration == 'duplicate':
                    args[table][1] = args[table][0].copy()
                else:
                    args[table][0][identity] = 1
                with self.subTest(table=table, alteration=alteration), self.assertRaises(ValueError):
                    derive_expected_manifest(*args)

    def test_order_independent_json_digest_covers_policies_limits_and_all_rows(self):
        items, monsters = rows()
        expected = derive_expected_manifest(items, monsters)
        reordered = [dict(reversed(list(row.items()))) for row in reversed(items)]
        self.assertEqual(derive_expected_manifest(reordered, monsters[2:] + monsters[:2]), expected)
        self.assertEqual(json.loads(json.dumps(expected)), expected)
        body = {key: value for key, value in expected.items() if key != 'digest'}
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()
        self.assertEqual(digest(body), expected['digest'])
        for section in ('policy', 'limits', 'evidence_limits'):
            changed = copy.deepcopy(body)
            del changed[section]
            self.assertNotEqual(digest(changed), expected['digest'])
        for table in (0, 1):
            for row_index in range(len(rows()[table])):
                args = list(rows())
                args[table][row_index]['duration'] = 1
                self.assertNotEqual(derive_expected_manifest(*args)['digest'], expected['digest'])

    def test_inputs_outputs_repeated_calls_and_instances_have_no_mutable_aliases(self):
        items, monsters = rows()
        before = copy.deepcopy((items, monsters))
        first = derive_expected_manifest(items, monsters)
        second = derive_expected_manifest(items, monsters)
        self.assertEqual((items, monsters), before)
        first['pet_calls'][0]['configuration']['duration'] = 9
        first['pet_calls'][0]['candidate_values'].clear()
        first['item_calls'][7]['configuration']['maxCnt'] = 0
        first['negative_item_call']['configuration']['duration'] = 9
        first['limits']['candidate_bits'].clear()
        self.assertEqual((items, monsters), before)
        self.assertEqual(first['pet_calls'][1]['configuration']['duration'], 0)
        self.assertEqual(first['pet_calls'][1]['candidate_values'], [1, 2, 3, 4, 5])
        self.assertEqual(first['item_calls'][8]['configuration']['maxCnt'], 999)
        self.assertEqual(derive_expected_manifest(items, monsters), second)
        items[0]['duration'] = 9
        monsters[0]['duration'] = 9
        self.assertEqual(second, derive_expected_manifest(*before))

    def test_output_makes_no_actual_record_random_or_success_claim(self):
        manifest = derive_expected_manifest(*rows())
        for pet in manifest['pet_calls']:
            self.assertEqual(set(pet), {'script_call', 'resource', 'lua_argument', 'configuration',
                'candidate_values', 'candidate_count', 'level_parameters',
                'configuration_status', 'unsupported_reasons'})
        self.assertNotIn('verified', manifest)
        self.assertIn('full_grant_and_persistence_not_observed', manifest['evidence_limits'])
        self.assertIn('runtime_loaded_configuration_not_observed', manifest['evidence_limits'])


if __name__ == '__main__':
    unittest.main()
