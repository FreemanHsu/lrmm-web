"""Historical sanitized 67 inputs; all fees/balances/BE/A4 are synthetic offline.

No real revive, price quote, payment, deployment or persistence is exercised.
"""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from pet_lifecycle import PetLifecycle
from pet_revive_intent import PetReviveIntent


FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures/t287-pet-pocket-move/starter-records.json'


def historical_records():
    raw = FIXTURE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != 'b265c024de3b66c9ea844c9e6926876bbaf90fc04ccb71a48566e8ae368a60b9':
        raise AssertionError('Historical fixture changed')
    return [b'\x67' + bytes.fromhex(record) for record in json.loads(raw)['records']]


def synthetic_record(slot=0, variant=1, hp=None, count=0, storage=1):
    """Explicit offline variations of the historical record, never live facts."""
    body = bytearray(historical_records()[0])
    body[1:3] = bytes((storage, slot))
    body[31], body[102] = variant, count
    if hp is not None:
        struct.pack_into('<H', body, 83, hp)
    return bytes(body)


def be(value):
    return struct.pack('<BI', 0xbe, value)


class PetReviveIntentTests(unittest.TestCase):
    def setUp(self):
        self.life = PetLifecycle(7)
        for seq, body in enumerate(historical_records(), 1):
            self.life.apply(body, 7, seq)
        self.sequence = 6
        self.gold = 5000
        self.service = dict(service='pet_revive', npc=3, mode=0, tax_ratio_raw=100,
                            resource=28, request_id='open_1', revision=1)
        self.intent = self.prepare()

    def prepare(self, **overrides):
        args = dict(request_id='revive_1', pocket_slot=0, lifecycle=self.life,
                    expected_source=self.life.snapshot()['records'].get('1:0'),
                    service=self.service, expected_service=copy.deepcopy(self.service),
                    fee=1024, gold=self.gold, sequence=self.sequence)
        args.update(overrides)
        return PetReviveIntent(**args)

    def observe(self, body, *, sequence=None, supplied_before_gold=None):
        before = copy.copy(self.life)
        old_gold = self.gold
        self.sequence = self.sequence + 1 if sequence is None else sequence
        if body[0] == 0xbe:
            self.gold = struct.unpack('<I', body[1:])[0]
        else:
            self.life.apply(body, 7, self.sequence)
        pre, post = before.snapshot(), self.life.snapshot()
        public = self.intent.public()
        result = self.intent.observe(body, before, self.life, 7, self.sequence,
                                     gold_before=old_gold if supplied_before_gold is None else supplied_before_gold,
                                     gold_after=self.gold)
        self.assertEqual(before.snapshot(), pre)
        self.assertEqual(self.life.snapshot(), post)
        self.assertEqual(self.intent.public(), public)
        return result

    def test_historical_full_hp_variant1_be_then_a4_preserves_remaining_assets(self):
        initial = self.life.snapshot()
        old = initial['records']['1:0']
        self.assertEqual(old['projection']['view']['variant'], 1)
        self.assertEqual(old['projection']['view']['hp'], 136)
        self.assertEqual(old['projection']['view']['hp'], old['projection']['view']['max_hp'])
        with patch('pet_view.pet_entry', side_effect=AssertionError('invented raw 67')):
            self.assertIsNone(self.observe(be(3976)))
            self.assertEqual(self.life.snapshot(), initial)
            self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')
        current = self.life.snapshot()['records']
        self.assertEqual(current['1:0']['generation'], old['generation'])
        self.assertEqual(current['1:0']['projection']['origin'], old['projection']['origin'])
        self.assertEqual(current['1:0']['projection']['view']['variant'], 0)
        self.assertEqual(current['1:0']['projection']['view']['stats'][10:14], [136, 37, 136, 37])
        self.assertEqual({k: v for k, v in current.items() if k != '1:0'},
                         {k: v for k, v in initial['records'].items() if k != '1:0'})
        self.assertEqual(self.gold, 3976)
        self.assertNotIn('gold_after', self.intent.public())

    def test_each_historical_source_is_eligible_without_hp_zero_rule(self):
        for slot in range(6):
            record = self.life.snapshot()['records'][f'1:{slot}']
            intent = self.prepare(pocket_slot=slot, expected_source=record)
            self.assertEqual(intent.payload, bytes((0x9f, 3, 100, slot)))

    def test_public_and_payload_are_frozen_independent_values(self):
        expected = dict(kind='pet_revive', request_id='revive_1', pocket_slot=0,
                        source_generation=1, epoch=7, npc=3, resource=28,
                        tax_ratio_raw=100, service_request_id='open_1', service_revision=1,
                        fee=1024, gold_before=5000)
        self.assertEqual(self.intent.public(), expected)
        self.intent.public().clear()
        self.service.update(npc=63, tax_ratio_raw=255, resource=16, revision=2)
        self.assertEqual(self.intent.public(), expected)
        self.assertEqual(self.intent.payload, b'\x9f\x03\x64\x00')
        with self.assertRaises(AttributeError):
            self.intent.payload = b'bad'

    def test_all_wire_ranges_and_strict_bool_types(self):
        for field, limit in (('npc', 63), ('tax_ratio_raw', 255)):
            for value in range(limit + 1):
                service = {**self.service, field: value}
                intent = self.prepare(service=service, expected_service=service)
                self.assertEqual(intent.payload, bytes((0x9f, service['npc'], service['tax_ratio_raw'], 0)))
        for slot in range(20):
            life = PetLifecycle(7)
            life.apply(synthetic_record(slot), 7, 1)
            intent = self.prepare(pocket_slot=slot, lifecycle=life,
                                  expected_source=life.snapshot()['records'][f'1:{slot}'])
            self.assertEqual(intent.payload[-1], slot)
        for field, limit in (('npc', 63), ('tax_ratio_raw', 255), ('mode', 0),
                             ('resource', 65535), ('revision', 2 ** 53 - 1)):
            for value in (True, False, '0', 0.0, None, -1, limit + 1):
                service = {**self.service, field: value}
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.prepare(service=service, expected_service=service)
        for value in (True, False, '0', 0.0, None, -1, 20):
            with self.assertRaises(ValueError):
                self.prepare(pocket_slot=value)

    def test_strict_fee_gold_sequence_and_request_identity(self):
        for field, limit in (('fee', 0xffffffff), ('gold', 0xffffffff), ('sequence', 2 ** 53 - 1)):
            for value in (True, False, '0', 0.0, None, -1, limit + 1):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.prepare(**{field: value})
        for value in ('', 'a/b', 'a b', '中文', 'a\n', 'a' * 81, None, True):
            with self.assertRaises(ValueError):
                self.prepare(request_id=value)
        for kwargs in (dict(fee=5001), dict(sequence=5), dict(lifecycle={}),
                       dict(expected_source={}), dict(expected_source=None)):
            with self.assertRaises(ValueError):
                self.prepare(**kwargs)
        self.assertEqual(self.prepare(fee=0xffffffff, gold=0xffffffff).public()['fee'], 0xffffffff)

    def test_complete_source_preimage_not_only_generation_or_hash(self):
        original = self.life.snapshot()['records']['1:0']
        changes = [lambda x: x.update(generation=True),
                   lambda x: x.update(generation=2),
                   lambda x: x['projection']['view'].update(variant=True),
                   lambda x: x['projection']['view'].update(hp=135),
                   lambda x: x['projection']['view']['stats'].__setitem__(0, 999),
                   lambda x: x['projection']['origin'].update(raw_hash='0' * 64),
                   lambda x: x['projection'].pop('origin'),
                   lambda x: x.update(extra=1)]
        for change in changes:
            expected = copy.deepcopy(original)
            change(expected)
            with self.assertRaises(ValueError):
                self.prepare(expected_source=expected)

    def test_service_full_binding_npc_tax_resource_revision_and_open_id(self):
        for field, value in (('npc', 4), ('tax_ratio_raw', 99), ('resource', 16),
                             ('revision', 2), ('request_id', 'open_2'), ('mode', 1),
                             ('service', 'shop')):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.prepare(expected_service={**self.service, field: value})
        for field in self.service:
            expected = dict(self.service)
            del expected[field]
            with self.assertRaises(ValueError):
                self.prepare(expected_service=expected)
        with self.assertRaises(ValueError):
            self.prepare(expected_service={**self.service, 'verified': True})

    def test_variant_profile_empty_retired_and_incomplete_derived_source_rejected(self):
        for variant in (0, 2, 255):
            self.life.apply(synthetic_record(variant=variant), 7, 7)
            with self.assertRaises(ValueError):
                self.prepare(sequence=7)
            self.setUp()
        self.life.apply(synthetic_record(storage=0), 7, 7)
        self.life.apply(b'\x53\0', 7, 8)
        with self.assertRaises(ValueError):
            self.prepare(sequence=8)
        self.life.apply(b'\x91\0', 7, 9)
        self.life.apply(struct.pack('<BBB3I', 0x8e, 0, 0, 0, 0, 0), 7, 10)
        self.assertFalse(self.life.snapshot()['records']['1:0']['projection']['stats_current'])
        with self.assertRaises(ValueError):
            self.prepare(sequence=10)
        self.life.apply(b'\x91\0', 7, 11)
        with self.assertRaises(ValueError):
            self.prepare(sequence=11)

    def test_hp_zero_and_positive_with_each_supported_equipment_count(self):
        for hp in (0, 1, 136):
            for count in range(4):
                self.setUp()
                self.life.apply(synthetic_record(hp=hp, count=count), 7, 7)
                self.sequence = 7
                self.intent = self.prepare()
                self.assertIsNone(self.observe(be(3976)))
                self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')
        for count in (4, 255):
            self.setUp()
            self.life.apply(synthetic_record(count=count), 7, 7)
            with self.assertRaises(ValueError):
                self.prepare(sequence=7)

    def test_missing_gold_a4_reordering_is_conflict_not_rejection(self):
        self.assertEqual(self.observe(b'\xa4\0'), 'conflict')
        self.assertEqual(self.observe(be(3976)), 'conflict')
        self.setUp()
        self.assertIsNone(self.observe(be(5000)))
        self.assertEqual(self.observe(b'\xa4\0'), 'conflict')

    def test_each_partial_silence_and_late_result_remains_unconfirmed(self):
        for partial in (False, True):
            self.setUp()
            if partial:
                self.assertIsNone(self.observe(be(3976)))
            self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
            self.assertEqual(self.observe(be(3976)), 'unconfirmed')
            self.assertEqual(self.observe(b'\xa4\0'), 'unconfirmed')
            self.assertEqual(self.life.snapshot()['records']['1:0']['projection']['view']['variant'], 0)

    def test_unchanged_and_repeated_be_follow_absolute_balance_semantics(self):
        self.assertIsNone(self.observe(be(5000)))
        self.assertIsNone(self.observe(be(5000)))
        self.assertIsNone(self.observe(be(3976)))
        self.assertIsNone(self.observe(be(3976)))
        self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')
        self.setUp()
        self.assertIsNone(self.observe(be(3976)))
        self.assertEqual(self.observe(be(5000)), 'conflict')
        self.assertEqual(self.observe(b'\xa4\0'), 'conflict')

    def test_zero_fee_requires_actual_be_then_a4(self):
        self.intent = self.prepare(fee=0, gold=0)
        self.gold = 0
        self.assertEqual(self.observe(b'\xa4\0'), 'conflict')
        self.setUp()
        self.intent = self.prepare(fee=0, gold=0)
        self.gold = 0
        self.assertIsNone(self.observe(be(0)))
        self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')

    def test_unexpected_gold_and_hidden_baseline_change_conflict(self):
        for value in (0, 3975, 3977, 5001, 0xffffffff):
            self.setUp()
            self.assertEqual(self.observe(be(value)), 'conflict')
        self.setUp()
        self.assertEqual(self.observe(be(3976), supplied_before_gold=4999), 'conflict')
        self.setUp()
        self.gold = 4999  # Unobserved balance mutation cannot repair attribution.
        self.assertEqual(self.observe(be(3976)), 'conflict')

    def test_source_replacement_removal_and_wrong_revived_pet_conflict(self):
        for debit in (False, True):
            for body in (historical_records()[0], b'\x91\0', b'\xa4\x01'):
                self.setUp()
                if debit:
                    self.observe(be(3976))
                self.assertEqual(self.observe(body), 'conflict')
        self.setUp()
        self.assertIsNone(self.observe(be(3976)))
        self.assertEqual(self.observe(historical_records()[0]), 'conflict')
        self.assertEqual(self.observe(b'\xa4\0'), 'conflict')

    def test_unobserved_revision_gap_cannot_be_repaired_by_be_or_a4(self):
        for body in (be(3976), b'\xa4\0'):
            self.setUp()
            self.observe(be(3976))
            self.sequence += 1
            self.life.apply(historical_records()[1], 7, self.sequence)
            self.assertEqual(self.observe(body), 'conflict')

    def test_other_observed_lifecycle_events_preserve_source_and_receive_gaps(self):
        self.assertIsNone(self.observe(historical_records()[1], sequence=10))
        self.assertIsNone(self.observe(be(3976), sequence=100))
        self.assertIsNone(self.observe(b'\x90\x05', sequence=200))
        self.assertEqual(self.observe(b'\xa4\0', sequence=300), 'confirmed')

    def test_old_epoch_and_replayed_receive_sequence_ignored_before_parsing(self):
        for epoch, sequence in ((6, 7), (8, 7), (7, 5), (7, 6)):
            self.assertIsNone(self.intent.observe(None, None, None, epoch, sequence,
                                                  gold_before=None, gold_after=None))
        self.assertIsNone(self.observe(be(3976)))
        self.assertIsNone(self.intent.observe(None, None, None, 7, 7,
                                              gold_before=None, gold_after=None))
        self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')

    def test_fresh_duplicate_a4_obeys_existing_lifecycle_failure_not_a_fake_ack(self):
        self.observe(be(3976))
        self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')
        before = self.life.snapshot()
        with self.assertRaises(ValueError):
            self.life.apply(b'\xa4\0', 7, 9)
        self.assertEqual(self.life.snapshot(), before)
        self.assertEqual(self.intent.finish_unconfirmed(), 'confirmed')
        self.assertEqual(self.intent.observe(None, None, None, None, None,
                                             gold_before=None, gold_after=None), 'confirmed')

    def test_malformed_fresh_be_and_spoofed_transition_are_atomic(self):
        before = copy.copy(self.life)
        for body in (None, b'', b'\xbe', b'\xbe\0\0\0', b'\xbe\0\0\0\0\0',
                     [0xbe, 0, 0, 0, 0], memoryview(be(3976))):
            with self.assertRaises(ValueError):
                self.intent.observe(body, before, self.life, 7, 7,
                                    gold_before=5000, gold_after=3976)
        with self.assertRaises(ValueError):
            self.intent.observe(be(3976), before, self.life, 7, 7,
                                gold_before=5000, gold_after=3975)
        self.assertIsNone(self.observe(be(3976)))
        before = copy.copy(self.life)
        after = copy.copy(self.life)
        after.apply(b'\xa4\x01', 7, 8)
        with self.assertRaises(ValueError):
            self.intent.observe(b'\xa4\0', before, after, 7, 8,
                                gold_before=3976, gold_after=3976)
        self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')

    def test_strict_observation_types_and_non_be_gold_changes(self):
        values = dict(epoch=7, sequence=7, gold_before=5000, gold_after=3976)
        for field in values:
            for value in (True, False, '7', 7.0, None, -1):
                args = {**values, field: value}
                with self.assertRaises(ValueError):
                    self.intent.observe(be(3976), self.life, self.life, **args)
        before = copy.copy(self.life)
        self.life.apply(b'\x90\x05', 7, 7)
        self.assertEqual(self.intent.observe(b'\x90\x05', before, self.life, 7, 7,
                                             gold_before=5000, gold_after=3976), 'conflict')

    def test_be_cannot_smuggle_a_lifecycle_change_or_snapshot_dictionary(self):
        changed = copy.copy(self.life)
        changed.apply(b'\xa4\0', 7, 7)
        for before, after in ((self.life, changed), (self.life.snapshot(), self.life),
                              (self.life, self.life.snapshot())):
            with self.assertRaises(ValueError):
                self.intent.observe(be(3976), before, after, 7, 8,
                                    gold_before=5000, gold_after=3976)
        self.assertIsNone(self.observe(be(3976)))
        self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')

    def test_wrong_lifecycle_epoch_sequence_and_unapplied_a4_are_atomic(self):
        foreign = PetLifecycle(8)
        foreign.apply(historical_records()[0], 8, 1)
        with self.assertRaises(ValueError):
            self.intent.observe(be(3976), foreign, foreign, 7, 7,
                                gold_before=5000, gold_after=3976)
        self.assertIsNone(self.observe(be(3976)))
        before = copy.copy(self.life)
        after = copy.copy(self.life)
        after.apply(b'\xa4\0', 7, 8)
        for supplied_after, sequence in ((before, 8), (after, 9)):
            with self.assertRaises(ValueError):
                self.intent.observe(b'\xa4\0', before, supplied_after, 7, sequence,
                                    gold_before=3976, gold_after=3976)
        self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')

    def test_90_notice_cannot_be_reinterpreted_as_revive_rejection(self):
        self.assertIsNone(self.observe(b'\x90\0'))
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')

    def test_zero_and_max_u32_balances_are_observations_not_local_refunds(self):
        for fee, gold, result in ((5000, 5000, 0), (0, 0xffffffff, 0xffffffff),
                                   (0xffffffff, 0xffffffff, 0)):
            self.setUp()
            self.gold = gold
            self.intent = self.prepare(fee=fee)
            self.assertIsNone(self.observe(be(result)))
            self.assertEqual(self.observe(b'\xa4\0'), 'confirmed')
            self.assertEqual(self.gold, result)


if __name__ == '__main__':
    unittest.main()
