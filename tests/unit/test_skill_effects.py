"""Offline synthetic 45/66 effects, isolation and archived native evidence."""
import _paths
import copy
from dataclasses import FrozenInstanceError
import hashlib
import json
from pathlib import Path
import struct
import unittest

from skill_effects import (SelfSkillEffects, skill_effects, skill_effect_snapshot,
                          reset_skill_effect_state, reduce_skill_effects,
                          apply_skill_effect_snapshot)


def packet(rows=(), kind=3, entity=22, action=0):
    return struct.pack('<BBHBB', 0x45, kind, entity, action, len(rows)) + bytes(
        value for row in rows for value in row)


def tail(rows=()):
    return bytes([len(rows)]) + bytes(value for row in rows for value in row)


class SkillEffectCodecTests(unittest.TestCase):
    def test_literal_start_end_and_defined_fields(self):
        for action in (0, 1):
            raw = bytes.fromhex('4503160000010101')
            raw = raw[:4] + bytes([action]) + raw[5:]
            self.assertEqual(skill_effects(raw), {'kind': 3, 'entity': 22,
                'action': action, 'effects': [{'skill': 1, 'effect': 1}]})
            self.assertEqual(skill_effects(bytearray(raw)), skill_effects(raw))

    def test_full_u8_fields_and_u16_entity_preserved_without_guessing_ranges(self):
        for value in range(256):
            decoded = skill_effects(packet([(value, value)], kind=value,
                                           entity=65535, action=value))
            self.assertEqual(decoded, {'kind': value, 'entity': 65535,
                'action': value, 'effects': [{'skill': value, 'effect': value}]})

    def test_count_boundary_empty_and_repeated_rows_preserved(self):
        for count in (0, 1, 16, 17, 32, 255):
            rows = [(1, 1)] * count
            self.assertEqual(skill_effects(packet(rows))['effects'],
                             [{'skill': 1, 'effect': 1}] * count)

    def test_every_truncation_extra_bytes_bad_opcode_and_types(self):
        good = packet([(1, 1), (31, 255)])
        bad = [good[:i] for i in range(len(good))]
        bad += [good + b'\0', b'\x44' + good[1:], good[:5] + b'\x01' + good[6:]]
        bad += [None, '', 8, True, list(good), memoryview(good)]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                skill_effects(value)

    def test_complete_entry_tail_has_its_own_16_record_bound(self):
        self.assertEqual(skill_effect_snapshot(b'\0'), [])
        self.assertEqual(skill_effect_snapshot(tail([(0, 0), (255, 255)])),
                         [{'skill': 0, 'effect': 0}, {'skill': 255, 'effect': 255}])
        self.assertEqual(len(skill_effect_snapshot(tail([(1, 255)] * 16))), 16)
        for bad in (tail([(1, 1)] * 17), b'', b'\x01', b'\x01\x01',
                    b'\0\0', None, [], tail([(1, 1)]) + b'\0'):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                skill_effect_snapshot(bad)


class SkillEffectStateTests(unittest.TestCase):
    def setUp(self):
        self.state = reset_skill_effect_state(7, 22)

    def apply(self, state, rows=(), action=0, **kwargs):
        return reduce_skill_effects(state, skill_effects(packet(rows, action=action, **kwargs)), epoch=7)

    def test_reset_unknown_is_distinct_from_complete_empty_snapshot(self):
        self.assertEqual(self.state.public(), {'epoch': 7, 'kind': 3, 'entity': 22,
            'complete': False, 'effects': [], 'known_absent': []})
        known = apply_skill_effect_snapshot(self.state, b'\0', epoch=7, entity=22)
        self.assertTrue(known.complete)
        self.assertFalse(reset_skill_effect_state(8, 22).complete)
        self.assertFalse(self.apply(self.state).complete)

    def test_start_replace_same_effect_and_wire_order_last_wins(self):
        first = self.apply(self.state, [(1, 3), (2, 4)])
        second = self.apply(first, [(3, 3), (4, 3), (1, 5)])
        self.assertEqual(first.active, ((3, 1), (4, 2)))
        self.assertEqual(second.active, ((3, 4), (4, 2), (5, 1)))
        self.assertFalse(second.complete)
        self.assertEqual(self.apply(second, [(4, 3)]), second)

    def test_end_deletes_effect_even_when_skill_differs(self):
        new_skill = self.apply(self.state, [(2, 1)])
        ended = self.apply(new_skill, [(1, 1)], action=1)
        self.assertEqual(ended.active, ())
        self.assertEqual(ended.known_absent, (1,))
        self.assertFalse(ended.complete)
        self.assertEqual(self.apply(ended, [(1, 1), (3, 1)], action=1), ended)
        restarted = self.apply(ended, [(5, 1)])
        self.assertEqual(restarted.active, ((1, 5),))
        self.assertEqual(restarted.known_absent, ())

    def test_effect_zero_delta_is_ignored_but_entry_preserves_it(self):
        self.assertEqual(self.apply(self.state, [(1, 0)]), self.state)
        self.assertEqual(self.apply(self.state, [(1, 0)], action=1), self.state)
        known = apply_skill_effect_snapshot(self.state, tail([(1, 0)]), epoch=7, entity=22)
        self.assertEqual(known.active, ((0, 1),))
        self.assertEqual(self.apply(known, [(1, 0)], action=1), known)

    def test_owner_and_epoch_isolation_including_reused_entity(self):
        current = self.apply(self.state, [(1, 1)])
        for kind in (0, 1, 2, 4, 255):
            self.assertIs(self.apply(current, [(1, 1)], action=1, kind=kind), current)
        self.assertIs(self.apply(current, [(1, 1)], action=1, entity=23), current)
        event = skill_effects(packet([(1, 1)], action=1))
        for epoch in (6, 8):
            self.assertIs(reduce_skill_effects(current, event, epoch=epoch), current)
        reset = reset_skill_effect_state(8, 22)
        self.assertIs(reduce_skill_effects(reset, skill_effects(packet([(1, 1)])), epoch=7), reset)
        owner = reset_skill_effect_state(8, 23)
        self.assertIs(reduce_skill_effects(owner, skill_effects(packet([(1, 1)])), epoch=8), owner)

    def test_unknown_action_raises_and_does_not_end_current_effect(self):
        current = self.apply(self.state, [(1, 1)])
        for action in range(2, 256):
            with self.assertRaises(ValueError):
                self.apply(current, [(1, 1)], action=action)
        self.assertEqual(current.active, ((1, 1),))
        self.assertIs(self.apply(current, [(1, 1)], action=255, kind=4), current)

    def test_malformed_final_row_is_atomic(self):
        current = self.apply(self.state, [(1, 1)])
        good = skill_effects(packet([(2, 2), (3, 3)]))
        for bad_row in ({'skill': 256, 'effect': 3}, {'skill': 3, 'effect': -1},
                        {'skill': True, 'effect': 1}, {'skill': 1}, None):
            bad = copy.deepcopy(good)
            bad['effects'][-1] = bad_row
            with self.assertRaises(ValueError):
                reduce_skill_effects(current, bad, epoch=7)
        self.assertEqual(current.active, ((1, 1),))

    def test_no_input_or_public_result_aliases_and_state_frozen(self):
        event = skill_effects(packet([(1, 1)]))
        before = copy.deepcopy(event)
        current = reduce_skill_effects(self.state, event, epoch=7)
        self.assertEqual(event, before)
        event['effects'][0]['skill'] = 2
        public = current.public()
        public['effects'][0]['effect'] = 3
        public['known_absent'].append(4)
        self.assertEqual(current.active, ((1, 1),))
        self.assertEqual(current.known_absent, ())
        with self.assertRaises(FrozenInstanceError):
            current.complete = True

    def test_snapshot_replaces_all_and_last_duplicate_wins(self):
        current = self.apply(self.state, [(1, 1), (2, 2)])
        current = self.apply(current, [(3, 3)], action=1)
        restored = apply_skill_effect_snapshot(current, tail([(31, 255), (5, 5), (6, 5)]), epoch=7, entity=22)
        self.assertEqual(restored.active, ((5, 6), (255, 31)))
        self.assertEqual(restored.known_absent, ())
        self.assertTrue(restored.complete)
        self.assertTrue(self.apply(restored, [(6, 5)], action=1).complete)
        self.assertEqual(apply_skill_effect_snapshot(restored, b'\0', epoch=7, entity=22).active, ())

    def test_snapshot_wrong_context_ignored_and_invalid_current_tail_atomic(self):
        current = self.apply(self.state, [(1, 1)])
        for epoch, entity in ((6, 22), (8, 22), (7, 23)):
            self.assertIs(apply_skill_effect_snapshot(current, b'\0', epoch=epoch, entity=entity), current)
        for bad in (b'\x02\x01\x01', b'\0\0', tail([(1, 1)] * 17)):
            with self.assertRaises(ValueError):
                apply_skill_effect_snapshot(current, bad, epoch=7, entity=22)
        self.assertEqual(current.active, ((1, 1),))
        self.assertFalse(current.complete)

    def test_context_type_validation_and_nonprotocol_fields_rejected(self):
        for epoch, entity in ((True, 22), (-1, 22), ('7', 22), (7, True), (7, -1), (7, 65536)):
            with self.assertRaises(ValueError):
                reset_skill_effect_state(epoch, entity)
        event = skill_effects(packet())
        event['duration'] = 3000
        with self.assertRaises(ValueError):
            reduce_skill_effects(self.state, event, epoch=7)
        for state in (None, {}, []):
            with self.assertRaises(ValueError):
                reduce_skill_effects(state, skill_effects(packet()), epoch=7)
        with self.assertRaises(ValueError):
            SelfSkillEffects(7, 22, ((1, 1),), (1,))


class ArchivedEvidenceTests(unittest.TestCase):
    def test_archived_original_windows_and_synthetic_decodes(self):
        root = Path(__file__).resolve().parents[2]
        evidence = json.loads((root / 'docs/evidence/t441-skill-effects.json').read_text())
        self.assertEqual(set(evidence['source_sha256']), {'client', 'server'})
        for anchor in evidence['anchors']:
            raw = bytes.fromhex(anchor['hex'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), anchor['sha256'])
            self.assertEqual(int(anchor['end_va'], 16) - int(anchor['va'], 16), len(raw))
            self.assertTrue(anchor['decoded_instructions'])
        for vector in evidence['synthetic_vectors']:
            decoder = skill_effects if vector['codec'] == '45' else skill_effect_snapshot
            self.assertEqual(decoder(bytes.fromhex(vector['hex'])), vector['decoded'])


if __name__ == '__main__':
    unittest.main()
