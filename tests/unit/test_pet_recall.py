"""Explicit synthetic offline recall vectors; no live/runtime fixture access."""
import _paths
import copy
import struct
import unittest
from unittest.mock import patch

from pet_lifecycle import PetLifecycle
from pet_recall import PetRecall


def packet(storage=0, slot=0, variant=0, equipment_slots=3, hp=100,
           value=100, synergy=1, durations=(80, 70, 60)):
    record = bytearray(120)
    record[:2] = bytes((storage, slot))
    struct.pack_into('<H', record, 2, 543)
    record[4:8] = b'pet\0'
    record[29:31] = bytes((2, variant))
    struct.pack_into('<3H', record, 31, 10, 20, 38)
    record[37:61] = bytes(range(24))
    record[61] = 7
    struct.pack_into('<14H', record, 62, *([value] * 10 + [hp, 50, 200, 100]))
    record[90:92] = bytes((4, 5))
    struct.pack_into('<2I', record, 92, 10800, 1700000000)
    record[100:102] = bytes((synergy, equipment_slots))
    for offset, item, duration in zip((102, 108, 114), (123, 456, 789), durations):
        struct.pack_into('<HI', record, offset, item, duration)
    return b'\x67' + record


def conversion(active=0, pocket=0, durations=(0, 0xffffffff, 42)):
    return struct.pack('<BBB3I', 0x8e, active, pocket, *durations)


def stats(active=0, value=321, hp=12, synergy=0):
    return struct.pack('<BB14HB', 0xbc, active,
                       *([value] * 10 + [hp, 50, 200, 100]), synergy)


def final_packet(pocket=0, variant=0, hp=100, value=100, synergy=1):
    # A separate synthetic server reply, not a production record constructor.
    body = bytearray(packet(1, pocket, variant=variant, hp=hp, value=value,
                            synergy=synergy, durations=(0, 0xffffffff, 42)))
    body[62] = 29  # pocket/base budget differs from battle budget
    struct.pack_into('<2I', body, 93, 10797, 1700000003)
    return bytes(body)


class PetRecallTests(unittest.TestCase):
    def setUp(self):
        self.life = PetLifecycle(7)
        self.life.apply(packet(), 7, 1)
        self.intent = PetRecall('recall_1', 0, self.life)

    def transition(self, body, sequence=None):
        before = copy.copy(self.life)
        sequence = self.life.snapshot()['last_sequence'] + 1 if sequence is None else sequence
        self.life.apply(body, 7, sequence)
        return before, self.life, sequence

    def observe(self, body, sequence=None):
        before, after, seq = self.transition(body, sequence)
        pre, post, public = before.snapshot(), after.snapshot(), self.intent.public()
        result = self.intent.observe(body, before, after, 7, seq)
        self.assertEqual(before.snapshot(), pre)
        self.assertEqual(after.snapshot(), post)
        self.assertEqual(self.intent.public(), public)
        return result

    def convert(self):
        self.assertIsNone(self.observe(b'\x53\x00'))
        self.assertIsNone(self.observe(conversion()))

    def test_normal_chain_latest_stats_durations_and_new_record(self):
        old = self.life.snapshot()['records']['0:0']['projection']['origin']
        self.assertIsNone(self.observe(stats()))
        with patch('pet_view.pet_entry', side_effect=AssertionError('fabricated 67')):
            self.convert()
        self.assertEqual(self.observe(final_packet(value=321, hp=12, synergy=0)), 'confirmed')
        target = self.life.snapshot()['records']['1:0']['projection']
        self.assertNotEqual(target['origin'], old)
        self.assertEqual(target['view']['equipment_items'], [123, 456, 789])
        self.assertEqual(target['view']['equipment_durations'], [0, 0xffffffff, 42])
        self.assertTrue(target['stats_current'])

    def test_public_immutable_payload_and_independent_output(self):
        self.assertEqual(self.intent.payload, b'\x8c\x00')
        self.assertIs(type(self.intent.payload), bytes)
        with self.assertRaises(AttributeError):
            self.intent.payload = b'bad'
        expected = {'kind': 'pet_recall', 'request_id': 'recall_1',
                    'active_slot': 0, 'pocket_slot': 0, 'source_generation': 1, 'epoch': 7}
        self.assertEqual(self.intent.public(), expected)
        self.intent.public().clear()
        self.life.snapshot()['records'].clear()
        self.assertEqual(self.intent.public(), expected)
        self.convert()
        self.assertEqual(self.observe(final_packet()), 'confirmed')

    def test_all_first_empty_slots_and_active_slots(self):
        for target in range(20):
            for active in range(3):
                with self.subTest(target=target, active=active):
                    self.life = PetLifecycle(7)
                    self.life.apply(packet(0, active), 7, 1)
                    for slot in range(20):
                        if slot != target:
                            self.life.apply(packet(1, slot), 7, slot + 2)
                    self.intent = PetRecall('first_empty', active, self.life)
                    self.assertEqual(self.intent.public()['pocket_slot'], target)
                    self.assertEqual(self.intent.payload, bytes((0x8c, active)))
                    self.assertIsNone(self.observe(bytes((0x53, active))))
                    self.assertIsNone(self.observe(conversion(active, target)))
                    self.assertEqual(self.observe(final_packet(target)), 'confirmed')

    def test_dead_source_is_supported_without_alive_gate(self):
        for variant, hp in ((0, 0), (1, 0), (1, 100)):
            self.life = PetLifecycle(7)
            self.life.apply(packet(variant=variant, hp=hp), 7, 1)
            self.intent = PetRecall('dead', 0, self.life)
            self.convert()
            self.assertEqual(self.observe(final_packet(variant=variant, hp=hp)), 'confirmed')

    def test_all_open_counts_recall_fixed_three_durations_and_reject_changed_count(self):
        for count in range(4):
            for changed in (False, True):
                with self.subTest(count=count, changed=changed):
                    self.life = PetLifecycle(7)
                    self.life.apply(packet(equipment_slots=count), 7, 1)
                    self.intent = PetRecall('all-counts', 0, self.life)
                    self.convert()
                    projected = self.life.snapshot()['records']['1:0']['projection']['view']
                    self.assertEqual(projected['equipment_slots'], count)
                    self.assertEqual(projected['equipment_durations'], [0, 0xffffffff, 42])
                    frame = bytearray(final_packet())
                    frame[102] = (count + 1) % 4 if changed else count
                    self.assertEqual(self.observe(frame), 'conflict' if changed else 'confirmed')

    def test_strict_constructor_profile_and_model_boundaries(self):
        class IntSubclass(int):
            pass
        class LifeSubclass(PetLifecycle):
            pass
        for value in (True, False, 0.0, '0', None, [], {}, IntSubclass(0), -1, 3):
            with self.subTest(value=value), self.assertRaises(ValueError):
                PetRecall('valid', value, self.life)
        for value in ('', 'x' * 81, 'a/b', 'a b', 'a\n', '中文', None, 1, True):
            with self.assertRaises(ValueError):
                PetRecall(value, 0, self.life)
        for value in (None, {}, self.life.snapshot(), LifeSubclass(7)):
            with self.assertRaises(ValueError):
                PetRecall('valid', 0, value)
        for kwargs in ([{'variant': n} for n in (2, 255)]
                       + [{'equipment_slots': n} for n in (4, 255)]):
            life = PetLifecycle(7)
            life.apply(packet(**kwargs), 7, 1)
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                PetRecall('profile', 0, life)

    def test_empty_source_full_pocket_and_any_retired_rejected(self):
        with self.assertRaises(ValueError):
            PetRecall('empty', 0, PetLifecycle(7))
        for slot in range(20):
            self.life.apply(packet(1, slot), 7, slot + 2)
        with self.assertRaises(ValueError):
            PetRecall('full', 0, self.life)
        self.setUp()
        self.life.apply(packet(0, 1), 7, 2)
        self.life.apply(b'\x53\x01', 7, 3)
        with self.assertRaises(ValueError):
            PetRecall('retired', 0, self.life)

    def test_missing_each_stage_does_not_confirm(self):
        self.assertEqual(self.observe(final_packet()), 'conflict')
        self.setUp()
        self.assertIsNone(self.observe(b'\x53\x00'))
        self.assertEqual(self.observe(final_packet()), 'conflict')
        self.setUp()
        self.convert()
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
        self.assertEqual(self.observe(final_packet()), 'unconfirmed')
        self.setUp()
        self.assertIsNone(self.observe(b'\x53\x00'))
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')

    def test_reordered_and_duplicate_controls_do_not_accumulate(self):
        before = self.life.snapshot()
        with self.assertRaises(ValueError):
            self.life.apply(conversion(), 7, 2)
        self.assertEqual(self.life.snapshot(), before)
        self.assertIsNone(self.observe(b'\x53\x00'))
        self.assertEqual(self.observe(b'\x53\x00'), 'conflict')
        self.assertEqual(self.observe(conversion()), 'conflict')
        self.assertEqual(self.observe(final_packet()), 'conflict')
        self.setUp()
        self.convert()
        with self.assertRaises(ValueError):
            self.life.apply(conversion(), 7, 4)
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')

    def test_wrong_empty_destination_conflicts(self):
        self.assertIsNone(self.observe(b'\x53\x00'))
        self.assertEqual(self.observe(conversion(pocket=19)), 'conflict')
        self.assertEqual(self.observe(final_packet(19)), 'conflict')

    def test_source_replacement_before_and_after_conversion(self):
        for stage in ('active', 'removed', 'converted'):
            self.setUp()
            if stage != 'active':
                self.observe(b'\x53\x00')
            if stage == 'converted':
                self.observe(conversion())
            with self.subTest(stage=stage):
                self.assertEqual(self.observe(packet()), 'conflict')

    def test_target_insert_remove_reuse_cannot_repair_intent(self):
        for stage in ('active', 'removed', 'converted'):
            self.setUp()
            if stage != 'active':
                self.observe(b'\x53\x00')
            if stage == 'converted':
                self.observe(conversion())
                self.assertEqual(self.observe(b'\x91\x00'), 'conflict')
            else:
                self.assertEqual(self.observe(final_packet()), 'conflict')
                self.observe(b'\x91\x00')
            self.assertEqual(self.observe(final_packet()), 'conflict')

    def test_earlier_pocket_removal_invalidates_first_empty_choice(self):
        self.life.apply(packet(1, 0), 7, 2)
        self.intent = PetRecall('prefix', 0, self.life)
        self.assertEqual(self.intent.public()['pocket_slot'], 1)
        self.assertEqual(self.observe(b'\x91\x00'), 'conflict')

    def test_each_compared_wire_byte_detects_inserted_different_record(self):
        # Include lossy UTF/name bytes, every unexposed base byte, all stats,
        # item IDs, durations and synergy; address is tested separately.
        offsets = list(range(2, 61)) + list(range(62, 92)) + list(range(100, 120))
        for offset in offsets:
            with self.subTest(offset=offset):
                self.setUp()
                self.convert()
                body = bytearray(final_packet())
                body[offset + 1] ^= 1
                self.assertEqual(self.observe(body), 'conflict')

    def test_only_budget_and_own_time_are_uncompared_refresh_fields(self):
        for offset in (61, *range(92, 100)):
            with self.subTest(offset=offset):
                self.setUp()
                self.convert()
                body = bytearray(final_packet())
                body[offset + 1] ^= 255
                self.assertEqual(self.observe(body), 'confirmed')

    def test_latest_bc_and_bd_cannot_be_replaced_by_original_stats(self):
        self.assertIsNone(self.observe(stats()))
        self.convert()
        self.assertEqual(self.observe(final_packet()), 'conflict')
        self.setUp()
        self.assertIsNone(self.observe(struct.pack('<BBBH', 0xbd, 0, 10, 0)))
        self.convert()
        self.assertEqual(self.observe(final_packet(hp=0)), 'confirmed')

    def test_current_state_alias_from_actual_lifecycle_is_compared(self):
        self.life.observe_state(0, 1, 7, 2)
        self.intent = PetRecall('state', 0, self.life)
        self.convert()
        self.assertEqual(self.observe(final_packet(variant=1, hp=0)), 'confirmed')

    def test_source_can_be_real_conversion_projection_with_pocket_origin(self):
        self.life = PetLifecycle(7)
        self.life.apply(packet(1, 9), 7, 1)
        self.life.apply(struct.pack('<BBB3I', 0x8f, 9, 0, 1, 2, 3), 7, 2)
        self.life.apply(stats(), 7, 3)
        self.intent = PetRecall('derived', 0, self.life)
        self.convert()
        self.assertEqual(self.observe(final_packet(value=321, hp=12, synergy=0)), 'confirmed')

    def test_retired_stats_are_retained_without_reusing_origin_stats(self):
        self.assertIsNone(self.observe(b'\x53\x00'))
        self.assertIsNone(self.observe(stats()))
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(final_packet(value=321, hp=12, synergy=0)), 'confirmed')

    def test_same_decoded_name_is_insufficient_when_raw_name_differs(self):
        self.life = PetLifecycle(7)
        source = bytearray(packet())
        source[5:7] = b'\xff\0'
        self.life.apply(source, 7, 1)
        self.intent = PetRecall('name', 0, self.life)
        self.convert()
        final = bytearray(final_packet())
        final[5:7] = b'\xfe\0'
        # Both malformed single bytes decode as the same replacement glyph.
        old_name = self.life.snapshot()['records']['1:0']['projection']['view']['name']
        self.assertEqual(self.observe(final), 'conflict')
        self.assertEqual(self.life.snapshot()['records']['1:0']['projection']['view']['name'], old_name)

    def test_unrelated_events_and_receive_sequence_gaps_can_interleave(self):
        for body in (packet(0, 2), stats(2), packet(1, 19), b'\x90\x00'):
            self.assertIsNone(self.observe(body))
        self.assertIsNone(self.observe(b'\x53\x00', 100))
        self.assertIsNone(self.observe(stats(2)))
        self.assertIsNone(self.observe(conversion(), 200))
        self.assertIsNone(self.observe(packet(1, 18)))
        self.assertEqual(self.observe(final_packet(), 300), 'confirmed')

    def test_hidden_lifecycle_events_conflict_even_after_slots_look_restored(self):
        for hidden in ((packet(1, 0), b'\x91\x00'), (packet(),),
                       (b'\x53\x00', conversion()), (packet(1, 19),)):
            self.setUp()
            for body in hidden:
                self.transition(body)
            self.assertEqual(self.observe(b'\x90\x13'), 'conflict')

    def test_stale_epoch_sequence_ignored_before_parsing(self):
        for epoch, seq in ((6, 999), (8, 999), (7, -1), (7, 1)):
            self.assertIsNone(self.intent.observe(None, None, None, epoch, seq))
        pre, post, seq = self.transition(b'\x53\x00')
        self.assertIsNone(self.intent.observe(b'\x53\x00', pre, post, 7, seq))
        self.assertIsNone(self.intent.observe(None, None, None, 7, seq))
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(final_packet()), 'confirmed')

    def test_old_revision_with_new_sequence_rejected_atomically(self):
        old = copy.copy(self.life)
        self.assertIsNone(self.observe(b'\x90\x13'))
        altered = copy.copy(old)
        altered.apply(b'\x53\x00', 7, 100)
        with self.assertRaises(ValueError):
            self.intent.observe(b'\x53\x00', old, altered, 7, 100)
        self.convert()
        self.assertEqual(self.observe(final_packet()), 'confirmed')

    def test_wrong_transition_models_cannot_substitute_for_actual_apply(self):
        pre, post, seq = self.transition(b'\x53\x00')
        wrong = copy.copy(pre)
        wrong.apply(b'\x90\x13', 7, seq)
        other_epoch = PetLifecycle(8)
        other_epoch.apply(packet(), 8, 1)
        for before, after, sequence in ((pre, wrong, seq), (post, post, seq),
                (pre, pre, seq), (pre.snapshot(), post, seq), (pre, post.snapshot(), seq),
                (other_epoch, post, seq), (pre, other_epoch, seq), (pre, post, 3)):
            with self.assertRaises(ValueError):
                self.intent.observe(b'\x53\x00', before, after, 7, sequence)
        self.assertIsNone(self.intent.observe(b'\x53\x00', pre, post, 7, seq))
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(final_packet()), 'confirmed')

    def test_mismatched_payload_and_malformed_packets_are_atomic(self):
        self.assertIsNone(self.observe(b'\x53\x00'))
        pre, post, seq = self.transition(conversion())
        bad = [None, True, '8e', [], {}, memoryview(conversion()),
               conversion(pocket=1), conversion(durations=(1, 2, 3)), b'\x53\x00',
               b'\x8c\x00', b'\x6b', conversion(active=3), conversion(pocket=20)]
        for valid in (conversion(), final_packet(), b'\x53\x00', stats()):
            bad.extend(valid[:end] for end in range(len(valid)))
            bad.append(valid + b'\0')
        for body in bad:
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.intent.observe(body, pre, post, 7, seq)
        self.assertIsNone(self.intent.observe(conversion(), pre, post, 7, seq))
        self.assertEqual(self.observe(final_packet()), 'confirmed')

    def test_strict_metadata_and_terminal_latching(self):
        for value in (True, False, 7.0, '7', None, [], {}):
            for epoch, seq in ((value, 1), (7, value), (99, value)):
                with self.assertRaises(ValueError):
                    self.intent.observe(None, None, None, epoch, seq)
        for status in ('confirmed', 'conflict', 'unconfirmed'):
            self.setUp()
            if status == 'confirmed':
                self.convert()
                self.assertEqual(self.observe(final_packet()), status)
            elif status == 'conflict':
                self.assertEqual(self.observe(packet()), status)
            else:
                self.assertEqual(self.intent.finish_unconfirmed(), status)
            self.assertEqual(self.intent.observe(None, None, None, None, None), status)
            self.assertEqual(self.intent.finish_unconfirmed(), status)

    def test_partial_timeout_no_rollback_and_new_epoch_no_completion(self):
        self.convert()
        actual = self.life.snapshot()
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
        self.assertEqual(self.life.snapshot(), actual)
        self.assertNotIn('0:0', actual['records'])
        self.assertFalse(actual['records']['1:0']['projection']['stats_current'])
        life = PetLifecycle(8)
        life.apply(packet(), 8, 1)
        before = copy.copy(life)
        life.apply(final_packet(), 8, 2)
        self.assertEqual(self.intent.observe(final_packet(), before, life, 8, 2), 'unconfirmed')

    def test_bytearray_input_does_not_remain_shared(self):
        body = bytearray(b'\x53\x00')
        self.assertIsNone(self.observe(body))
        body[:] = b'xx'
        self.assertIsNone(self.observe(conversion()))
        self.assertEqual(self.observe(final_packet()), 'confirmed')


if __name__ == '__main__':
    unittest.main()
