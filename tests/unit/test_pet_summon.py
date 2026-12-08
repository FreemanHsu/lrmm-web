"""Synthetic offline evidence through actual codecs/models; no live operations."""
import _paths
import copy
import json
import struct
import unittest
from unittest.mock import patch

from pet_lifecycle import PetLifecycle
from pet_summon import PetSummon


def packet(storage=1, slot=0, *, variant=0, hp=100, equipment_slots=3):
    record = bytearray(120)
    record[:2] = bytes((storage, slot))
    struct.pack_into('<H', record, 2, 543)
    record[4:8] = b'pet\0'
    record[30] = variant
    struct.pack_into('<14H', record, 62, *([100] * 10 + [hp, 50, 200, 100]))
    record[100:102] = bytes((231, equipment_slots))
    return b'\x67' + record


def conversion(pocket=0, active=0, durations=(0, 0xffffffff, 42)):
    return struct.pack('<BBB3I', 0x8f, pocket, active, *durations)


def stats(active=0, value=200, synergy=255):
    return struct.pack('<BB14HB', 0xbc, active, *([value] * 14), synergy)


def delta(active=0, index=10, value=42):
    return struct.pack('<BBBH', 0xbd, active, index, value)


class PetSummonTests(unittest.TestCase):
    def setUp(self):
        self.lifecycle = PetLifecycle(7)
        self.lifecycle.apply(packet(), 7, 1)
        self.intent = PetSummon('summon_1', 0, 0, self.lifecycle)

    def transition(self, body, sequence=None, lifecycle=None):
        lifecycle = self.lifecycle if lifecycle is None else lifecycle
        pre = copy.copy(lifecycle)
        sequence = (pre.snapshot()['last_sequence'] + 1
                    if sequence is None else sequence)
        lifecycle.apply(body, 7, sequence)
        return pre, lifecycle, sequence

    def observe(self, body):
        before, after, sequence = self.transition(body)
        pre, post, public = before.snapshot(), after.snapshot(), self.intent.public()
        result = self.intent.observe(body, before, after, 7, sequence)
        self.assertEqual(before.snapshot(), pre)
        self.assertEqual(after.snapshot(), post)
        self.assertEqual(self.intent.public(), public)
        return result

    def test_public_payload_and_input_are_independent(self):
        initial = self.lifecycle.snapshot()
        self.assertEqual(self.intent.public(), {
            'kind': 'pet_summon', 'request_id': 'summon_1', 'pocket_slot': 0,
            'active_slot': 0, 'source_generation': 1, 'epoch': 7})
        self.assertEqual(self.intent.payload, b'\x8d\x00\x00')
        self.assertIs(type(self.intent.payload), bytes)
        with self.assertRaises(AttributeError):
            self.intent.payload = b'bad'
        self.intent.public().clear()
        initial['records']['1:0']['projection']['origin'].clear()
        self.assertEqual(self.intent.public()['source_generation'], 1)
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_all_twenty_pocket_and_three_active_slots_in_full_pocket(self):
        for pocket in range(20):
            for active in range(3):
                with self.subTest(pocket=pocket, active=active):
                    self.lifecycle = PetLifecycle(7)
                    for slot in range(20):
                        self.lifecycle.apply(packet(1, slot), 7, slot + 1)
                    for slot in set(range(3)) - {active}:
                        self.lifecycle.apply(packet(0, slot), 7,
                                             self.lifecycle.snapshot()['last_sequence'] + 1)
                    self.intent = PetSummon('boundaries', pocket, active, self.lifecycle)
                    self.assertEqual(self.intent.payload, bytes((0x8d, pocket, active)))
                    self.assertIsNone(self.observe(conversion(pocket, active)))
                    self.assertEqual(self.observe(stats(active)), 'confirmed')
                    self.assertEqual(len(self.lifecycle.snapshot()['records']), 22)

    def test_constructor_rejects_strict_slots_request_ids_and_nonmodels(self):
        class IntegerSubclass(int):
            pass
        class LifecycleSubclass(PetLifecycle):
            pass
        for value in (True, False, 0.0, '0', None, [], {}, IntegerSubclass(0), -1, 20):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    PetSummon('valid', value, 0, self.lifecycle)
        for value in (True, False, 0.0, '0', None, [], {}, IntegerSubclass(0), -1, 3):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    PetSummon('valid', 0, value, self.lifecycle)
        for value in ('', 'x' * 81, 'a/b', 'a b', 'a\n', '中文', None, 1, True):
            with self.assertRaises(ValueError):
                PetSummon(value, 0, 0, self.lifecycle)
        for value in (None, {}, self.lifecycle.snapshot(), LifecycleSubclass(7)):
            with self.assertRaises(ValueError):
                PetSummon('valid', 0, 0, value)

    def test_empty_source_full_active_and_any_retired_block_constructor(self):
        with self.assertRaises(ValueError):
            PetSummon('empty', 0, 0, PetLifecycle(7))
        for slot in range(3):
            self.lifecycle.apply(packet(0, slot), 7, slot + 2)
        for slot in range(3):
            with self.assertRaises(ValueError):
                PetSummon('full', 0, slot, self.lifecycle)
        for slot in range(3):
            self.lifecycle.apply(bytes((0x53, slot)), 7, slot + 5)
        for slot in range(3):
            with self.assertRaises(ValueError):
                PetSummon('retired', 0, slot, self.lifecycle)
        other_retired = PetLifecycle(7)
        other_retired.apply(packet(), 7, 1)
        other_retired.apply(packet(0, 2), 7, 2)
        other_retired.apply(b'\x53\x02', 7, 3)
        with self.assertRaises(ValueError):
            PetSummon('other_retired', 0, 0, other_retired)

    def test_only_bounded_source_profile_is_allowed(self):
        for kwargs in ([{'variant': n} for n in (1, 2, 255)]
                       + [{'equipment_slots': n} for n in (4, 255)]):
            life = PetLifecycle(7)
            life.apply(packet(**kwargs), 7, 1)
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                PetSummon('profile', 0, 0, life)

    def test_actual_synthesis_pet_zero_hp_requires_both_synthetic_success_packets(self):
        # Original real269 record; subsequent 8F/BC are offline constructed events.
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/synthesis-269-success.json').read_text())
        self.lifecycle = PetLifecycle(7)
        self.lifecycle.apply(bytes.fromhex(fixture['result_packets'][2]), 7, 1)
        before = self.lifecycle.snapshot()
        self.assertEqual(before['records']['1:0']['projection']['view']['hp'], 0)
        self.intent = PetSummon('new_pet', 0, 0, self.lifecycle)
        self.assertEqual(self.lifecycle.snapshot(), before)
        self.assertEqual(self.intent.payload, b'\x8d\x00\x00')
        self.assertIsNone(self.observe(struct.pack('<BBBI', 0x8f, 0, 0, 0)))
        view = self.lifecycle.snapshot()['records']['0:0']['projection']['view']
        self.assertEqual(view['hp'], 0)  # Never heal optimistically.
        body = struct.pack('<BB14HB', 0xbc, 0, *view['stats'], view['synergy'])
        self.assertEqual(self.observe(body), 'confirmed')
        self.assertEqual(self.lifecycle.snapshot()['records']['0:0']['projection']['view']['hp'], 0)

    def test_8f_alone_is_partial_and_bc_same_values_confirms(self):
        origin = self.lifecycle.snapshot()['records']['1:0']['projection']['origin']
        with patch('pet_view.pet_entry', side_effect=AssertionError('fake 67')):
            self.assertIsNone(self.observe(conversion()))
            active = self.lifecycle.snapshot()['records']['0:0']
            self.assertFalse(active['projection']['stats_current'])
            self.assertEqual(active['projection']['origin'], origin)
            values = active['projection']['view']['stats']
            body = struct.pack('<BB14HB', 0xbc, 0, *values, 231)
            self.assertEqual(self.observe(body), 'confirmed')

    def test_bc_before_8f_and_other_pet_updates_never_confirm(self):
        self.assertIsNone(self.observe(packet(0, 1)))
        self.assertIsNone(self.observe(stats(1)))
        self.assertIsNone(self.observe(delta(1)))
        self.assertIsNone(self.observe(conversion()))
        self.assertIsNone(self.observe(stats(1)))
        self.assertIsNone(self.observe(delta(1)))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_all_fourteen_bd_deltas_cannot_replace_full_bc(self):
        self.assertIsNone(self.observe(conversion()))
        for index in range(14):
            self.assertIsNone(self.observe(delta(index=index)))
        self.assertFalse(self.lifecycle.snapshot()['records']['0:0']['projection']['stats_current'])
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
        self.assertEqual(self.observe(stats()), 'unconfirmed')
        self.assertTrue(self.lifecycle.snapshot()['records']['0:0']['projection']['stats_current'])

    def test_unrelated_packets_can_interleave_both_stages(self):
        for body in (packet(1, 19), packet(0, 2), stats(2), b'\x90\x13', b'\x91\x12'):
            self.assertIsNone(self.observe(body))
        self.assertIsNone(self.observe(conversion(19, 1)))
        self.assertIsNone(self.observe(conversion()))
        for body in (stats(1), b'\x53\x02', stats(2),
                     struct.pack('<BBB3I', 0x8e, 2, 18, 1, 2, 3), packet(1, 18)):
            self.assertIsNone(self.observe(body))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_wrong_pocket_90_is_ignored_and_matching_90_rejects(self):
        self.assertIsNone(self.observe(b'\x90\x01'))
        self.assertEqual(self.observe(b'\x90\x00'), 'rejected')
        self.assertEqual(self.observe(conversion()), 'rejected')
        self.assertEqual(self.observe(stats()), 'rejected')
        self.assertIn('0:0', self.lifecycle.snapshot()['records'])

    def test_90_after_8f_conflicts_but_wrong_pocket_stays_pending(self):
        self.assertIsNone(self.observe(conversion()))
        self.assertIsNone(self.observe(b'\x90\x01'))
        self.assertEqual(self.observe(b'\x90\x00'), 'conflict')
        self.assertEqual(self.observe(stats()), 'conflict')

    def test_source_replacement_same_exact_origin_is_a_conflict(self):
        old = self.lifecycle.snapshot()['records']['1:0']
        self.assertEqual(self.observe(packet()), 'conflict')
        new = self.lifecycle.snapshot()['records']['1:0']
        self.assertEqual(old['projection']['origin'], new['projection']['origin'])
        self.assertNotEqual(old['generation'], new['generation'])
        self.assertEqual(self.observe(conversion()), 'conflict')

    def test_wrong_8f_slots_conflict_when_they_consume_source_or_target(self):
        for source, target in ((0, 1), (1, 0)):
            with self.subTest(source=source, target=target):
                self.setUp()
                self.assertIsNone(self.observe(packet(1, 1)))
                self.assertEqual(self.observe(conversion(source, target)), 'conflict')

    def test_target_removal_and_reuse_cannot_complete_prior_summon(self):
        self.assertIsNone(self.observe(conversion()))
        old = self.lifecycle.snapshot()['records']['0:0']
        self.assertEqual(self.observe(b'\x53\x00'), 'conflict')
        self.assertEqual(self.observe(packet(0, 0)), 'conflict')
        self.assertNotEqual(old['generation'], self.lifecycle.snapshot()['records']['0:0']['generation'])
        self.assertEqual(self.observe(stats()), 'conflict')

    def test_source_removal_or_new_target_67_before_8f_conflicts(self):
        for body in (b'\x91\x00', packet(0, 0)):
            self.setUp()
            self.assertEqual(self.observe(body), 'conflict')

    def test_unobserved_replacement_before_8f_or_90_is_not_old_source(self):
        for body in (conversion(), b'\x90\x00'):
            self.setUp()
            self.lifecycle.apply(packet(), 7, 2)
            self.assertEqual(self.observe(body), 'conflict')

    def test_unobserved_target_generation_or_projection_change_conflicts(self):
        for body in (packet(0, 0), delta(value=123)):
            self.setUp()
            self.assertIsNone(self.observe(conversion()))
            self.lifecycle.apply(body, 7, 3)
            self.assertEqual(self.observe(stats()), 'conflict')

    def test_full_bc_cannot_complete_an_unobserved_8f(self):
        self.lifecycle.apply(conversion(), 7, 2)
        self.assertEqual(self.observe(stats()), 'conflict')

    def test_reusing_original_pocket_while_partial_is_a_conflict(self):
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(packet()), 'conflict')
        self.assertEqual(self.observe(stats()), 'conflict')

    def test_partial_timeout_keeps_actual_conversion_without_local_rollback(self):
        self.assertIsNone(self.observe(conversion()))
        actual = self.lifecycle.snapshot()
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
        self.assertEqual(self.lifecycle.snapshot(), actual)
        self.assertNotIn('1:0', actual['records'])
        self.assertFalse(actual['records']['0:0']['projection']['stats_current'])
        self.assertEqual(self.observe(stats()), 'unconfirmed')

    def test_terminal_intent_does_not_complete_in_a_new_epoch(self):
        self.assertIsNone(self.observe(conversion()))
        self.intent.finish_unconfirmed()
        fresh = PetLifecycle(8)
        fresh.apply(packet(0, 0), 8, 1)
        before = copy.copy(fresh)
        fresh.apply(stats(), 8, 2)
        self.assertEqual(self.intent.observe(stats(), before, fresh, 8, 2), 'unconfirmed')

    def test_valid_packet_for_a_different_atomic_transition_is_rejected(self):
        # Both after models have the same revision/sequence, but only one is
        # the actual result of the supplied 8F. A shape/currentness test fails.
        before = copy.copy(self.lifecycle)
        other = copy.copy(before)
        other.apply(packet(0, 0), 7, 2)
        with self.assertRaises(ValueError):
            self.intent.observe(conversion(), before, other, 7, 2)
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_unobserved_unrelated_packets_and_sequence_gaps_are_allowed(self):
        self.lifecycle.apply(packet(0, 2), 7, 50)
        self.assertIsNone(self.observe(conversion()))
        self.lifecycle.apply(stats(2), 7, 60)
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_stale_events_ignore_bad_body_and_models_without_consuming_evidence(self):
        for epoch, sequence in ((6, 999), (8, 999), (7, 0), (7, 1)):
            self.assertIsNone(self.intent.observe(None, None, None, epoch, sequence))
        before, after, seq = self.transition(conversion())
        self.assertIsNone(self.intent.observe(conversion(), before, after, 7, seq))
        for sequence in (-5, 1, 2):
            self.assertIsNone(self.intent.observe(None, None, None, 7, sequence))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_strict_context_metadata_even_for_stale_events(self):
        class IntegerSubclass(int):
            pass
        for value in (True, False, 7.0, '7', None, [], {}, IntegerSubclass(7)):
            for epoch, seq in ((value, 1), (7, value), (99, value)):
                with self.subTest(epoch=epoch, sequence=seq), self.assertRaises(ValueError):
                    self.intent.observe(None, None, None, epoch, seq)
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_wrong_before_after_epoch_sequence_or_revision_is_atomic(self):
        before, after, sequence = self.transition(conversion())
        later = copy.copy(after)
        later.apply(b'\x90\x01', 7, 3)
        other_epoch = PetLifecycle(8)
        other_epoch.apply(packet(), 8, 1)
        pairs = ((before.snapshot(), after, 2), (before, after.snapshot(), 2),
                 (before, before, 2), (after, after, 2), (before, after, 3),
                 (other_epoch, after, 2), (before, other_epoch, 2),
                 (before, later, 3), (None, after, 2))
        for pre, post, seq in pairs:
            with self.subTest(sequence=seq), self.assertRaises(ValueError):
                self.intent.observe(conversion(), pre, post, 7, seq)
        self.assertIsNone(self.intent.observe(conversion(), before, after, 7, sequence))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_mismatched_event_transition_never_accumulates_partial_evidence(self):
        before, after, seq = self.transition(conversion())
        for body in (conversion(durations=(1, 2, 3)), b'\x90\x00', packet(0, 0),
                     conversion(active=1), conversion(pocket=1)):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.intent.observe(body, before, after, 7, seq)
        self.assertIsNone(self.intent.observe(conversion(), before, after, 7, seq))
        pre, post, seq = self.transition(stats())
        for body in (stats(value=201), stats(synergy=254), delta(value=200)):
            with self.assertRaises(ValueError):
                self.intent.observe(body, pre, post, 7, seq)
        self.assertEqual(self.intent.observe(stats(), pre, post, 7, seq), 'confirmed')

    def test_before_after_pair_with_hidden_unrelated_mutation_is_invalid(self):
        before = copy.copy(self.lifecycle)
        wrong = copy.copy(before)
        wrong.apply(packet(1, 19), 7, 2)
        wrong.apply(conversion(), 7, 3)
        with self.assertRaises(ValueError):
            self.intent.observe(conversion(), before, wrong, 7, 3)
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_old_lifecycle_version_cannot_be_used_with_new_receive_sequence(self):
        old = copy.copy(self.lifecycle)
        self.assertIsNone(self.observe(b'\x90\x01'))
        forged_after = copy.copy(old)
        forged_after.apply(conversion(), 7, 100)
        with self.assertRaises(ValueError):
            self.intent.observe(conversion(), old, forged_after, 7, 100)
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_malformed_packets_fail_atomically_and_valid_same_sequence_still_works(self):
        before, after, seq = self.transition(conversion())
        valid = (packet(), conversion(), stats(), delta(), b'\x53\x00',
                 b'\x90\x00', b'\x91\x00')
        invalid = [None, True, 1, '8f', [], {}, memoryview(conversion()),
                   b'\x8d\x00\x00', b'\x6e', b'\x83\x01\x00\x01',
                   conversion(active=3), conversion(pocket=20),
                   stats(active=3), delta(index=14)]
        for body in valid:
            invalid.extend(body[:end] for end in range(len(body)))
            invalid.append(body + b'\0')
        for body in invalid:
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.intent.observe(body, before, after, 7, seq)
        self.assertIsNone(self.intent.observe(conversion(), before, after, 7, seq))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_each_terminal_latches_before_any_validation_and_finish(self):
        for status in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            self.setUp()
            if status == 'confirmed':
                self.observe(conversion())
                self.assertEqual(self.observe(stats()), status)
            elif status == 'rejected':
                self.assertEqual(self.observe(b'\x90\x00'), status)
            elif status == 'conflict':
                self.assertEqual(self.observe(b'\x91\x00'), status)
            else:
                self.assertEqual(self.intent.finish_unconfirmed(), status)
            self.assertEqual(self.intent.observe(None, None, None, None, None), status)
            self.assertEqual(self.intent.observe(b'bad', {}, {}, True, []), status)
            self.assertEqual(self.intent.finish_unconfirmed(), status)

    def test_bytearray_body_cannot_change_captured_evidence(self):
        body = bytearray(conversion())
        self.assertIsNone(self.observe(body))
        body[:] = bytes(len(body))
        self.assertEqual(self.observe(stats()), 'confirmed')

    def test_negative_strict_integer_epoch_and_sequence_follow_lifecycle(self):
        life = PetLifecycle(-7)
        life.apply(packet(), -7, -100)
        intent = PetSummon('negative', 0, 0, life)
        pre = copy.copy(life)
        life.apply(conversion(), -7, -99)
        self.assertIsNone(intent.observe(conversion(), pre, life, -7, -99))
        pre = copy.copy(life)
        life.apply(stats(), -7, -98)
        self.assertEqual(intent.observe(stats(), pre, life, -7, -98), 'confirmed')


if __name__ == '__main__':
    unittest.main()
