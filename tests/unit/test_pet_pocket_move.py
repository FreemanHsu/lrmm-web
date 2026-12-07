"""Explicit synthetic owner packets; no live/runtime/config fixture access."""
import _paths
import copy
import json
import struct
import unittest

from pet_lifecycle import PetLifecycle
from pet_pocket_move import PetPocketMove
from research_pet_pocket_move import ARCHIVE, validate


def packet(slot=0, marker=7, variant=0, count=3, storage=1, hp=100):
    raw = bytearray(120)
    raw[:2] = bytes((storage, slot))
    struct.pack_into('<H', raw, 2, 543)
    raw[4:8] = b'pet\0'
    raw[29:32] = bytes((2, variant, marker))
    raw[37:61] = bytes(range(24))
    raw[61] = 19
    struct.pack_into('<14H', raw, 62, *([42] * 10 + [hp, 50, 100, 80]))
    raw[90:92] = bytes((4, 5))
    struct.pack_into('<2I', raw, 92, 10800, 1700000000)
    raw[100:102] = bytes((1, count))
    for offset, item, duration in ((102, 123, 0), (108, 456, 0xffffffff), (114, 789, 42)):
        struct.pack_into('<HI', raw, offset, item, duration)
    return b'\x67' + raw


class PetPocketMoveTests(unittest.TestCase):
    def setUp(self):
        self.life = PetLifecycle(7)
        self.life.apply(packet(), 7, 1)
        self.intent = PetPocketMove('move_1', 0, 19, self.life)

    def transition(self, body, seq=None):
        before = copy.copy(self.life)
        seq = self.life.snapshot()['last_sequence'] + 1 if seq is None else seq
        self.life.apply(body, 7, seq)
        return before, self.life, seq

    def observe(self, body, seq=None):
        before, after, seq = self.transition(body, seq)
        pre, post, public = before.snapshot(), after.snapshot(), self.intent.public()
        result = self.intent.observe(body, before, after, 7, seq)
        self.assertEqual(before.snapshot(), pre)
        self.assertEqual(after.snapshot(), post)
        self.assertEqual(self.intent.public(), public)
        return result

    def swap(self, source=0, target=19):
        self.life = PetLifecycle(7)
        self.life.apply(packet(source), 7, 1)
        self.life.apply(packet(target, marker=8), 7, 2)
        self.intent = PetPocketMove('swap', source, target, self.life)

    def test_move_exact_request_and_two_authoritative_records(self):
        old = self.life.snapshot()['records']['1:0']
        self.assertEqual(self.intent.payload, bytes.fromhex('83010013'))
        self.assertIsNone(self.observe(b'\x91\x00'))
        self.assertEqual(self.observe(packet(19)), 'confirmed')
        new = self.life.snapshot()['records']['1:19']
        self.assertEqual(self.intent._original[0], old)
        self.assertNotEqual(new['generation'], old['generation'])
        self.assertNotEqual(new['projection']['origin'], old['projection']['origin'])

    def test_public_and_payload_are_independent(self):
        public = self.intent.public()
        self.assertEqual(public, dict(kind='pet_pocket_move', request_id='move_1',
            source_slot=0, target_slot=19, source_generation=1, target_generation=None, epoch=7))
        public['source_generation'] = 999
        self.assertEqual(self.intent.public()['source_generation'], 1)
        self.assertIs(type(self.intent.payload), bytes)
        with self.assertRaises(AttributeError):
            self.intent.payload = b'bad'

    def test_swap_first_last_and_all_slot_pairs(self):
        for source in range(20):
            for target in range(20):
                if source == target:
                    continue
                self.swap(source, target)
                self.assertEqual(self.intent.payload, bytes((0x83, 1, source, target)))
                self.assertEqual(self.intent.public()['target_generation'], 2)
                self.assertIsNone(self.observe(packet(source, marker=8)))
                self.assertEqual(self.observe(packet(target)), 'confirmed')

    def test_all_move_slot_pairs(self):
        for source in range(20):
            for target in range(20):
                if source == target:
                    continue
                self.life = PetLifecycle(7)
                self.life.apply(packet(source), 7, 1)
                self.intent = PetPocketMove('all', source, target, self.life)
                self.assertIsNone(self.observe(bytes((0x91, source))))
                self.assertEqual(self.observe(packet(target)), 'confirmed')

    def test_full_pocket_swap_and_all_known_profiles(self):
        for variant in (0, 1):
            for count in range(4):
                for hp in (0, 100):
                    self.life = PetLifecycle(7)
                    for slot in range(20):
                        self.life.apply(packet(slot, slot, variant, count, hp=hp), 7, slot + 1)
                    self.intent = PetPocketMove('full', 19, 0, self.life)
                    self.assertIsNone(self.observe(packet(19, 0, variant, count, hp=hp)))
                    self.assertEqual(self.observe(packet(0, 19, variant, count, hp=hp)), 'confirmed')

    def test_same_slot_empty_source_retired_and_strict_types(self):
        class IntSubclass(int):
            pass
        for value in (True, False, 0.0, '0', None, [], {}, -1, 20, IntSubclass(0)):
            for source, target in ((value, 19), (0, value)):
                with self.assertRaises(ValueError):
                    PetPocketMove('bad', source, target, self.life)
        for source, target in ((0, 0), (19, 0)):
            with self.assertRaises(ValueError):
                PetPocketMove('bad', source, target, self.life)
        self.life.apply(packet(storage=0), 7, 2)
        self.life.apply(b'\x53\x00', 7, 3)
        with self.assertRaises(ValueError):
            PetPocketMove('retired', 0, 19, self.life)

    def test_request_id_and_actual_model_only(self):
        class Derived(PetLifecycle):
            pass
        for request in ('', 'x' * 81, 'a/b', 'a b', 'a\n', '中文', None, 1, True):
            with self.assertRaises(ValueError):
                PetPocketMove(request, 0, 19, self.life)
        for model in (None, {}, self.life.snapshot(), Derived(7)):
            with self.assertRaises(ValueError):
                PetPocketMove('bad', 0, 19, model)

    def test_derived_and_unknown_profiles_rejected_for_both_sides(self):
        for slot in (0, 19):
            for body in (packet(slot, variant=2), packet(slot, count=4)):
                self.setUp()
                self.life.apply(body, 7, 2)
                with self.assertRaises(ValueError):
                    PetPocketMove('profile', 0, 19, self.life)
            self.setUp()
            self.life.apply(packet(slot, variant=1), 7, 2)
            self.life.apply(bytes((0xa4, slot)), 7, 3)
            with self.assertRaises(ValueError):
                PetPocketMove('revived', 0, 19, self.life)
        self.life = PetLifecycle(7)
        self.life.apply(packet(storage=0), 7, 1)
        self.life.apply(b'\x53\x00', 7, 2)
        self.life.apply(struct.pack('<BBB3I', 0x8e, 0, 0, 0, 0, 0), 7, 3)
        with self.assertRaises(ValueError):
            PetPocketMove('converted', 0, 19, self.life)

    def test_indistinguishable_swap_and_time_only_difference_rejected(self):
        for offset in (None, *range(92, 100), *range(104, 108),
                       *range(110, 114), *range(116, 120)):
            self.setUp()
            body = bytearray(packet(19))
            if offset is not None:
                body[offset + 1] ^= 1
            self.life.apply(body, 7, 2)
            with self.assertRaises(ValueError):
                PetPocketMove('ambiguous', 0, 19, self.life)

    def test_single_packet_missing_reverse_and_duplicate_never_confirm(self):
        for swap in (False, True):
            for kind in ('missing', 'reverse', 'duplicate'):
                self.setUp()
                if swap:
                    self.swap()
                first = packet(0, marker=8) if swap else b'\x91\x00'
                if kind == 'reverse':
                    self.assertEqual(self.observe(packet(19)), 'conflict')
                else:
                    self.assertIsNone(self.observe(first))
                    if kind == 'duplicate':
                        self.assertEqual(self.observe(first), 'conflict')
                    else:
                        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
                self.assertIn(self.observe(packet(19)), ('conflict', 'unconfirmed'))

    def test_failed_enumeration_same_bytes_fresh_generations_never_confirm(self):
        for source, target in ((0, 19), (19, 0)):
            self.life = PetLifecycle(7)
            baseline = [packet(slot, storage=0) for slot in range(3)]
            baseline += [packet(slot, marker=8 if slot == target else 7)
                         for slot in range(20)]
            for seq, body in enumerate(baseline, 1):
                self.life.apply(body, 7, seq)
            self.intent = PetPocketMove('failed-enumeration', source, target, self.life)
            old_source = self.life.snapshot()['records'][f'1:{source}']
            self.assertIsNone(self.observe(packet(0, storage=0)))
            self.assertIsNone(self.observe(packet(1, storage=0)))
            self.assertIsNone(self.observe(packet(2, storage=0)))
            for slot in range(20):
                body = packet(slot, marker=8 if slot == target else 7)
                result = self.observe(body)
                self.assertNotEqual(result, 'confirmed')
            self.assertEqual(result, 'conflict')
            new_source = self.life.snapshot()['records'][f'1:{source}']
            self.assertEqual(new_source['projection'], old_source['projection'])
            self.assertNotEqual(new_source['generation'], old_source['generation'])
        self.setUp()
        self.assertEqual(self.observe(packet()), 'conflict')

    def test_each_nonaddress_byte_must_match_including_unknown_and_time(self):
        for swap in (False, True):
            for offset in range(2, 120):
                self.setUp()
                if swap:
                    self.swap()
                first = packet(0, marker=8) if swap else b'\x91\x00'
                self.assertIsNone(self.observe(first))
                altered = bytearray(packet(19))
                altered[offset + 1] ^= 1
                self.assertEqual(self.observe(altered), 'conflict')

    def test_wrong_swap_first_record_and_source_refresh_conflict(self):
        self.swap()
        self.assertEqual(self.observe(packet()), 'conflict')
        self.swap()
        self.assertEqual(self.observe(b'\x91\x00'), 'conflict')
        self.swap()
        self.assertIsNone(self.observe(packet(0, marker=8)))
        self.assertEqual(self.observe(packet(0, marker=8)), 'conflict')

    def test_target_reuse_and_control_changes_conflict(self):
        for body in (packet(19), b'\x91\x13', b'\x8f\x00\x00' + b'\0' * 12):
            self.setUp()
            self.assertEqual(self.observe(body), 'conflict')
        self.life = PetLifecycle(7)
        self.life.apply(packet(variant=1), 7, 1)
        self.intent = PetPocketMove('revive', 0, 19, self.life)
        self.assertEqual(self.observe(b'\xa4\x00'), 'conflict')

    def test_unrelated_events_and_receive_gaps_can_interleave(self):
        for body in (packet(1), packet(2, storage=0), b'\x90\x00', b'\x90\x13'):
            self.assertIsNone(self.observe(body))
        self.assertIsNone(self.observe(b'\x91\x00', 100))
        self.assertIsNone(self.observe(packet(18), 200))
        self.assertEqual(self.observe(packet(19), 300), 'confirmed')

    def test_hidden_lifecycle_changes_even_restored_positions_conflict(self):
        for hidden in ((packet(1), b'\x91\x01'), (packet(),), (b'\x91\x00', packet())):
            self.setUp()
            for body in hidden:
                self.transition(body)
            self.assertEqual(self.observe(b'\x90\x12'), 'conflict')

    def test_stale_epoch_and_sequence_ignore_before_validation(self):
        for epoch, seq in ((8, 999), (6, 999), (7, 1), (7, -1)):
            self.assertIsNone(self.intent.observe(None, None, None, epoch, seq))
        self.assertIsNone(self.observe(b'\x91\x00'))
        self.assertIsNone(self.intent.observe(None, None, None, 7, 2))
        self.assertEqual(self.observe(packet(19)), 'confirmed')

    def test_metadata_types_are_strict(self):
        for value in (True, False, 7.0, '7', None, [], {}):
            for epoch, seq in ((value, 1), (7, value), (99, value)):
                with self.assertRaises(ValueError):
                    self.intent.observe(None, None, None, epoch, seq)

    def test_invalid_models_and_mismatched_transition_are_atomic(self):
        before, after, seq = self.transition(b'\x91\x00')
        wrong = copy.copy(before)
        wrong.apply(b'\x90\x00', 7, seq)
        for pre, post, sequence in ((before, wrong, seq), (after, after, seq),
                (before, before, seq), (before.snapshot(), after, seq),
                (before, after.snapshot(), seq), (before, after, seq + 1)):
            with self.assertRaises(ValueError):
                self.intent.observe(b'\x91\x00', pre, post, 7, sequence)
        self.assertIsNone(self.intent.observe(b'\x91\x00', before, after, 7, seq))
        self.assertEqual(self.observe(packet(19)), 'confirmed')

    def test_old_revision_with_new_sequence_is_atomic(self):
        old = copy.copy(self.life)
        self.assertIsNone(self.observe(b'\x90\x12'))
        altered = copy.copy(old)
        altered.apply(b'\x91\x00', 7, 100)
        with self.assertRaises(ValueError):
            self.intent.observe(b'\x91\x00', old, altered, 7, 100)
        self.assertIsNone(self.observe(b'\x91\x00'))
        self.assertEqual(self.observe(packet(19)), 'confirmed')

    def test_malformed_or_mismatched_body_does_not_accumulate(self):
        before, after, seq = self.transition(b'\x91\x00')
        bad = [None, True, [], {}, '91', memoryview(b'\x91\x00'), b'\x90\x00']
        for valid in (b'\x91\x00', packet(19)):
            bad.extend(valid[:end] for end in range(len(valid)))
            bad.append(valid + b'\0')
        for body in bad:
            with self.assertRaises(ValueError):
                self.intent.observe(body, before, after, 7, seq)
        self.assertIsNone(self.intent.observe(b'\x91\x00', before, after, 7, seq))
        self.assertEqual(self.observe(packet(19)), 'confirmed')

    def test_timeout_disconnect_terminal_and_late_authority(self):
        for status in ('confirmed', 'conflict', 'unconfirmed'):
            self.setUp()
            if status == 'confirmed':
                self.observe(b'\x91\x00')
                self.observe(packet(19))
            elif status == 'conflict':
                self.observe(packet())
            else:
                self.observe(b'\x91\x00')
                state = self.life.snapshot()
                self.assertEqual(self.intent.finish_unconfirmed(), status)
                self.assertEqual(self.life.snapshot(), state)
            self.assertEqual(self.intent.observe(None, None, None, None, None), status)
            self.assertEqual(self.observe(packet(19)), status)
            self.assertEqual(self.intent.finish_unconfirmed(), status)

    def test_bytearray_is_not_retained(self):
        body = bytearray(b'\x91\x00')
        self.assertIsNone(self.observe(body))
        body[:] = b'xx'
        self.assertEqual(self.observe(packet(19)), 'confirmed')

    def test_archived_machine_evidence_and_corruption(self):
        archive = json.loads(ARCHIVE.read_text())
        validate(archive)
        archive['windows'][0]['hex'] = '00' + archive['windows'][0]['hex'][2:]
        with self.assertRaises(ValueError):
            validate(archive)


if __name__ == '__main__':
    unittest.main()
