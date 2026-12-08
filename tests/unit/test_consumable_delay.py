"""T847 synthetic time/capacity checks; no economic or Windows emulation."""
import _paths
import copy
import unittest
from unittest.mock import patch

from consumable_delay import ConsumableDelayGate
from delayed_consumable_profiles import delayed_consumable_profiles


class Clock:
    def __init__(self, now=1000):
        self.now = now
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return self.now


class ConsumableDelayTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.gate = ConsumableDelayGate(clock_ms=self.clock)

    def test_all_profile_delays_have_strict_integer_boundaries(self):
        for profile in delayed_consumable_profiles():
            clock = Clock(0)
            gate = ConsumableDelayGate(clock)
            item, delay = profile['item'], profile['client_delay_ms']
            gate.record(item, delay)
            self.assertEqual(gate.remaining_ms(item), delay + 1)
            for elapsed in (delay - 1, delay, delay + 1):
                clock.now = elapsed
                with self.subTest(item=item, elapsed=elapsed):
                    self.assertEqual(gate.allows(item), elapsed > delay)
                    self.assertEqual(gate.remaining_ms(item), max(0, delay - elapsed + 1))

    def test_same_item_across_slots_and_different_items(self):
        sources = [{'slot': 2, 'item': 164}, {'slot': 79, 'item': 164},
                   {'slot': 3, 'item': 165}, {'slot': 4, 'item': 167}]
        self.gate.record(sources[0]['item'], 252)
        self.assertFalse(self.gate.allows(sources[1]['item']))
        self.assertTrue(self.gate.allows(sources[2]['item']))
        self.assertTrue(self.gate.allows(sources[3]['item']))
        self.assertEqual(self.gate.remaining_ms(165), 0)

    def test_twenty_distinct_ids_capacity_and_first_release(self):
        for item in range(1, 21):
            self.gate.record(item, 105 if item == 1 else 966)
        self.assertFalse(self.gate.allows(21))
        self.assertEqual(self.gate.remaining_ms(21), 0)
        self.assertEqual(self.gate.snapshot()['capacity_remaining_ms'], 106)
        before = self.gate.snapshot()
        with self.assertRaises(ValueError):
            self.gate.record(21, 10)
        self.assertEqual(self.gate.snapshot(), before)
        # Sending-return extension of an existing ID still works at capacity.
        self.gate.record(20, 966)
        self.clock.now = 1105
        self.assertFalse(self.gate.allows(21))
        self.assertEqual(self.gate.snapshot()['capacity_remaining_ms'], 1)
        self.clock.now = 1106
        self.assertTrue(self.gate.allows(21))
        self.assertEqual(self.gate.snapshot()['capacity_remaining_ms'], 0)
        self.gate.record(21, 100)
        self.assertEqual(len(self.gate.snapshot()['remaining_ms']), 20)

    def test_send_return_only_extends_existing_reservation(self):
        self.gate.record(164, 252)
        self.clock.now += 100
        self.gate.record(164, 0)
        self.assertEqual(self.gate.remaining_ms(164), 153)
        self.gate.record(164, 252)
        self.assertEqual(self.gate.remaining_ms(164), 253)
        self.assertEqual(len(self.gate.snapshot()['remaining_ms']), 1)
        self.clock.now += 253
        self.gate.record(164, 252)
        self.assertEqual(self.gate.remaining_ms(164), 253)

    def test_zero_and_fractional_milliseconds(self):
        self.gate.record(164, 0)
        self.assertFalse(self.gate.allows(164))
        self.assertEqual(self.gate.remaining_ms(164), 1)
        self.clock.now += .25
        self.assertTrue(self.gate.allows(164))
        self.gate.record(164, 105)
        self.clock.now += 104.75
        self.assertEqual(self.gate.remaining_ms(164), 1)
        self.clock.now += .25
        self.assertFalse(self.gate.allows(164))
        self.clock.now += .25
        self.assertTrue(self.gate.allows(164))

    def test_monotonic_clock_continues_past_u32_without_wrapping(self):
        self.clock.now = 2**32 - 2
        self.gate.record(164, 252)
        self.clock.now += 252
        self.assertFalse(self.gate.allows(164))
        self.clock.now += 1
        self.assertTrue(self.gate.allows(164))

    def test_invalid_or_backward_clock_does_not_discard_entries(self):
        self.gate.record(164, 252)
        before = self.gate.snapshot()
        for bad in (999, -1, float('nan'), float('inf'), -float('inf'),
                    True, '1000', None, [], {}):
            self.clock.now = bad
            with self.subTest(clock=bad), self.assertRaises(ValueError):
                self.gate.snapshot()
            self.clock.now = 1000
            self.assertEqual(self.gate.snapshot(), before)
        self.clock.now = 1253
        self.assertTrue(self.gate.allows(164))
        self.clock.now = 1252
        with self.assertRaises(ValueError):
            self.gate.allows(164)

    def test_invalid_parameters_do_not_read_clock_or_change_state(self):
        self.gate.record(164, 252)
        before = self.gate.snapshot()
        calls = self.clock.calls
        for item in (0, -1, 65536, True, 164.0, '164', None, {}, []):
            for operation in (self.gate.allows, self.gate.remaining_ms,
                              lambda item: self.gate.record(item, 252)):
                with self.subTest(item=item), self.assertRaises(ValueError):
                    operation(item)
        for delay in (-1, 967, True, 252.0, '252', None, {}, [], float('nan')):
            with self.subTest(delay=delay), self.assertRaises(ValueError):
                self.gate.record(164, delay)
        self.assertEqual(self.clock.calls, calls)
        self.assertEqual(self.gate.snapshot(), before)
        for clock in (0, True, {}, 'clock'):
            with self.assertRaises(ValueError):
                ConsumableDelayGate(clock)

    def test_snapshot_copy_and_time_never_change_asset_state(self):
        assets = {'inventory': {'3': {'item': 164, 'count': 2}},
                  'hp': 5, 'max_hp': 10, 'status': 'unconfirmed'}
        original = copy.deepcopy(assets)
        self.gate.record(assets['inventory']['3']['item'], 252)
        snapshot = self.gate.snapshot()
        snapshot['remaining_ms']['164'] = 0
        snapshot['capacity_remaining_ms'] = 900
        self.assertEqual(self.gate.remaining_ms(164), 253)
        self.clock.now += 253
        self.assertTrue(self.gate.allows(164))
        self.assertEqual(self.gate.snapshot(), {'remaining_ms': {}, 'capacity_remaining_ms': 0})
        self.assertEqual(assets, original)

    def test_simultaneous_expiry_releases_capacity(self):
        for item in range(1, 21):
            self.gate.record(item, 105)
        self.clock.now += 106
        self.assertEqual(self.gate.snapshot(), {'remaining_ms': {}, 'capacity_remaining_ms': 0})

    def test_large_finite_clocks_do_not_round_delay_away(self):
        for value in (1e100, 10**400):
            clock = Clock(value)
            gate = ConsumableDelayGate(clock)
            gate.record(164, 252)
            self.assertEqual(gate.remaining_ms(164), 253)
            self.assertFalse(gate.allows(164))

    def test_default_clock_uses_monotonic_integer_milliseconds(self):
        with patch('consumable_delay.time.monotonic_ns', return_value=1_000_000_000):
            gate = ConsumableDelayGate()
            gate.record(164, 252)
            self.assertEqual(gate.remaining_ms(164), 253)
        with patch('consumable_delay.time.monotonic_ns', return_value=1_253_000_000):
            self.assertTrue(gate.allows(164))


if __name__ == '__main__':
    unittest.main()
