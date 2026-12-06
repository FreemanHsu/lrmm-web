"""T141 synthetic offline state sequences; no captured/live acceptance claim."""
import _paths
import unittest
from unittest.mock import patch

from pet_lifecycle import PetLifecycle
from pet_view import PetView
from test_pet_lifecycle import conversion, delta, packet, stats


class IntegerSubclass(int):
    pass


BAD_INTEGERS = (True, False, 1.0, '1', None, [], {}, IntegerSubclass(1))


class PetStateProjectionTests(unittest.TestCase):
    def test_every_u8_state_changes_only_explicit_fields(self):
        source = PetView.from_packet(packet(0, 2))
        before = source.public()
        with patch('pet_view.pet_entry', side_effect=AssertionError('forged 67')):
            for status in range(256):
                with self.subTest(status=status):
                    expected = source.public()
                    expected['view']['status'] = status
                    expected['view']['variant'] = status
                    if status == 1:
                        expected['view']['hp'] = 0
                        expected['view']['stats'][10] = 0
                    expected.update(revision=1, provenance='state')
                    derived = source.updated_state(status)
                    self.assertIsNot(derived, source)
                    self.assertEqual(derived.public(), expected)
                    self.assertEqual(source.public(), before)

    def test_state_requires_active_strict_u8_and_rejects_atomically(self):
        for storage in (0, 1):
            source = PetView.from_packet(packet(storage, 0))
            before = source.public()
            invalid = BAD_INTEGERS + (-1, 256, 65535)
            if storage == 1:
                invalid += (0, 1, 255)
            for status in invalid:
                with self.subTest(storage=storage, status=status):
                    with self.assertRaises(ValueError):
                        source.updated_state(status)
                    self.assertEqual(source.public(), before)

    def test_recovery_state_does_not_invent_hp_or_full_stats(self):
        active = PetView.from_packet(packet()).converted(0, 0, [1, 2, 3])
        dead = active.updated_state(1)
        before = dead.public()
        for status in (0, 2, 255):
            recovered = dead.updated_state(status).public()
            self.assertEqual(recovered['view']['status'], status)
            self.assertEqual(recovered['view']['hp'], 0)
            self.assertEqual(recovered['view']['stats'][10], 0)
            self.assertFalse(recovered['stats_current'])
            self.assertEqual(recovered['revision'], 3)
            self.assertEqual(dead.public(), before)

    def test_state_input_and_public_snapshots_never_alias(self):
        body = bytearray(packet(0, 0))
        source = PetView.from_packet(body)
        before = source.public()
        dead = source.updated_state(1)
        expected = dead.public()
        body[:] = bytes(len(body))
        exposed = dead.public()
        exposed['origin'].clear()
        exposed['view']['stats'].clear()
        exposed['view']['equipment_items'].clear()
        exposed['view']['equipment_durations'].clear()
        exposed['view']['status'] = 0
        self.assertEqual(dead.public(), expected)
        self.assertEqual(source.public(), before)


class PetStateLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.lifecycle = PetLifecycle(7)
        for slot in range(3):
            self.lifecycle.apply(packet(0, slot), 7, slot + 1)

    def record(self, key='0:0'):
        return self.lifecycle.snapshot()['records'][key]

    def assert_rejected(self, active_slot=0, status=1, epoch=7, sequence=4):
        before = self.lifecycle.snapshot()
        with self.assertRaises(ValueError):
            self.lifecycle.observe_state(active_slot, status, epoch, sequence)
        self.assertEqual(self.lifecycle.snapshot(), before)

    def test_state_advances_revision_and_sequence_without_generation_allocation(self):
        before = self.lifecycle.snapshot()
        self.assertIsNone(self.lifecycle.observe_state(1, 1, 7, 4))
        after = self.lifecycle.snapshot()
        expected = before['records']['0:1']['projection']
        expected['view']['status'] = 1
        expected['view']['variant'] = 1
        expected['view']['hp'] = 0
        expected['view']['stats'][10] = 0
        expected.update(revision=1, provenance='state')
        self.assertEqual(after['records']['0:1']['projection'], expected)
        self.assertEqual(after['records']['0:1']['generation'],
                         before['records']['0:1']['generation'])
        for key in ('0:0', '0:2'):
            self.assertEqual(after['records'][key], before['records'][key])
        self.assertEqual(after['retired'], before['retired'])
        self.assertEqual(after['next_generation'], before['next_generation'])
        self.assertEqual((after['revision'], after['last_sequence']), (4, 4))
        self.lifecycle.observe_state(1, 1, 7, 5)
        self.assertEqual(self.record('0:1')['projection']['revision'], 2)
        self.assertEqual(self.lifecycle.snapshot()['revision'], 5)
        self.assertEqual(self.lifecycle.snapshot()['next_generation'], 4)

    def test_context_and_sequence_are_strict_even_when_other_context_is_stale(self):
        for bad in BAD_INTEGERS:
            for epoch, sequence in ((bad, 4), (7, bad), (99, bad)):
                with self.subTest(epoch=epoch, sequence=sequence):
                    self.assert_rejected(epoch=epoch, sequence=sequence)
        negative = PetLifecycle(-5)
        negative.apply(packet(0, 0), -5, -100)
        negative.observe_state(0, 1, -5, -99)
        self.assertEqual(negative.snapshot()['last_sequence'], -99)

    def test_stale_context_ignores_even_invalid_state_without_mutation(self):
        before = self.lifecycle.snapshot()
        for epoch, sequence in ((6, 4), (8, 4), (7, 3), (7, 2), (7, -1)):
            for slot, status in ((0, 1), (None, None), (3, 256), (False, True)):
                self.assertIsNone(self.lifecycle.observe_state(slot, status, epoch, sequence))
                self.assertEqual(self.lifecycle.snapshot(), before)
        self.lifecycle.observe_state(0, 1, 7, 4)
        dead = self.lifecycle.snapshot()
        self.lifecycle.apply(delta(value=999), 7, 4)
        self.assertEqual(self.lifecycle.snapshot(), dead)

    def test_invalid_slot_and_status_are_atomic_and_do_not_consume_sequence(self):
        for slot in BAD_INTEGERS + (-1, 3, 255):
            with self.subTest(slot=slot):
                self.assert_rejected(active_slot=slot)
        for status in BAD_INTEGERS + (-1, 256, 65535):
            with self.subTest(status=status):
                self.assert_rejected(status=status)
        self.lifecycle.observe_state(0, 255, 7, 4)
        self.assertEqual(self.record()['projection']['view']['status'], 255)
        self.assertEqual(self.lifecycle.snapshot()['last_sequence'], 4)

    def test_unknown_pocket_and_retired_are_not_state_sources(self):
        self.lifecycle = PetLifecycle(7)
        self.assert_rejected()
        self.lifecycle.apply(packet(1, 0), 7, 1)
        self.assert_rejected()
        self.lifecycle.apply(packet(0, 0), 7, 2)
        self.lifecycle.observe_state(0, 1, 7, 3)
        self.lifecycle.apply(b'\x53\x00', 7, 4)
        self.assert_rejected(sequence=5)
        self.assertEqual(self.lifecycle.snapshot()['retired']['0']['projection']['view']['status'], 1)

    def test_other_pet_and_pocket_updates_preserve_dead_projection(self):
        self.lifecycle.observe_state(0, 1, 7, 4)
        dead = self.record()
        self.lifecycle.apply(delta(1, 10, 432), 7, 5)
        self.assertEqual(self.record(), dead)
        self.lifecycle.apply(stats(2), 7, 6)
        self.assertEqual(self.record(), dead)
        self.lifecycle.apply(packet(1, 19), 7, 7)
        self.lifecycle.apply(b'\x91\x13', 7, 8)
        self.assertEqual(self.record(), dead)
        self.assertEqual(dead['projection']['view']['hp'], 0)
        self.assertEqual(dead['projection']['view']['stats'][10], 0)
        self.assertEqual(dead['projection']['view']['status'], 1)

    def test_bc_bd_and_cross_storage_keep_status_but_new_67_clears_it(self):
        self.lifecycle.observe_state(0, 1, 7, 4)
        original = self.record()
        self.lifecycle.apply(stats(0), 7, 5)
        self.assertEqual(self.record()['projection']['view']['status'], 1)
        self.assertEqual(self.record()['projection']['view']['hp'], 210)
        self.lifecycle.apply(delta(0, 10, 456), 7, 6)
        self.assertEqual(self.record()['projection']['view']['status'], 1)
        self.assertEqual(self.record()['projection']['view']['stats'][10], 456)
        self.lifecycle.observe_state(0, 0, 7, 7)
        self.assertEqual(self.record()['projection']['view']['hp'], 456)
        self.assertEqual(self.record()['generation'], original['generation'])
        self.lifecycle.apply(b'\x53\x00', 7, 8)
        self.lifecycle.apply(delta(0, 12, 789), 7, 9)
        self.lifecycle.apply(conversion(0x8e, 0, 19), 7, 10)
        recalled = self.record('1:19')
        self.lifecycle.apply(conversion(0x8f, 0, 19), 7, 11)
        for record in (recalled, self.record()):
            projection = record['projection']
            self.assertEqual(projection['origin'], original['projection']['origin'])
            self.assertEqual(projection['view']['status'], 0)
            self.assertEqual((projection['view']['hp'], projection['view']['max_hp']), (456, 789))
            self.assertGreater(record['generation'], original['generation'])
            self.assertFalse(projection['stats_current'])
        old_generation = self.record()['generation']
        self.lifecycle.apply(packet(0, 0), 7, 12)
        replacement = self.record()
        self.assertGreater(replacement['generation'], old_generation)
        self.assertEqual(replacement['projection'], PetView.from_packet(packet(0, 0)).public())
        self.assertNotIn('status', replacement['projection']['view'])

    def test_snapshot_independence_and_new_67_after_retirement(self):
        self.lifecycle.observe_state(2, 1, 7, 4)
        self.lifecycle.apply(b'\x53\x02', 7, 5)
        before = self.lifecycle.snapshot()
        exposed = self.lifecycle.snapshot()
        exposed['retired']['2']['projection']['view']['status'] = 0
        exposed['retired']['2']['projection']['view']['stats'][10] = 999
        exposed['records']['0:0']['projection']['origin'].clear()
        self.assertEqual(self.lifecycle.snapshot(), before)
        self.lifecycle.apply(packet(0, 2), 7, 6)
        self.assertEqual(self.lifecycle.snapshot()['retired'], {})
        replacement = self.record('0:2')
        self.assertGreater(replacement['generation'], before['retired']['2']['generation'])
        self.assertNotIn('status', replacement['projection']['view'])
        self.assertEqual(replacement['projection']['view']['hp'], 110)

    def test_dead_state_survives_recall_until_new_pocket_67(self):
        self.lifecycle.observe_state(0, 1, 7, 4)
        dead = self.record()
        self.lifecycle.apply(b'\x53\x00', 7, 5)
        self.lifecycle.apply(conversion(0x8e, 0, 19), 7, 6)
        recalled = self.record('1:19')
        self.assertEqual(recalled['projection']['view']['status'], 1)
        self.assertEqual(recalled['projection']['view']['hp'], 0)
        self.assertEqual(recalled['projection']['view']['stats'][10], 0)
        self.assertEqual(recalled['projection']['origin'], dead['projection']['origin'])
        self.lifecycle.apply(packet(1, 19), 7, 7)
        replacement = self.record('1:19')
        self.assertGreater(replacement['generation'], recalled['generation'])
        self.assertNotIn('status', replacement['projection']['view'])
        self.assertEqual(replacement['projection'], PetView.from_packet(packet(1, 19)).public())


if __name__ == '__main__':
    unittest.main()
