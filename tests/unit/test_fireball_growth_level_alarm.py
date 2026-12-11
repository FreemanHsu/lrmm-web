"""Synthetic added BA after a real historical replay; never fixes actual961 raw."""
from copy import deepcopy
import unittest
from test_fireball_growth_actual_replay import replay


class GrowthLevelAlarmTests(unittest.TestCase):
    def test_captured_presentation_leaves_complete_assets_unchanged(self):
        c = replay('t1647-first-slot2-growth', False)
        s = deepcopy(c.final); s['bridge_ms'] += 1
        s['packet_counts']['zone:receive:186'] = 1
        rows = [r for r in c.rows if r['received_ms'] <= c.final['bridge_ms']]
        rows.append(dict(epoch=s['epoch'], received_ms=s['bridge_ms'], data='ba031600'))
        proof = c.assets.check('complete', c.initial, s, None, rows, c.events)
        self.assertTrue(proof['full_assets_verified'])
        self.assertEqual(s['world'], c.final['world'])
        self.assertEqual(s['latest'], c.final['latest'])

    def test_captured_pet_presentation_has_no_asset_semantics(self):
        for slot in range(3):
            with self.subTest(slot=slot):
                c = replay('t1647-first-slot2-growth', False)
                s = deepcopy(c.final); s['bridge_ms'] += 1
                s['packet_counts']['zone:receive:186'] = 1
                rows = [r for r in c.rows if r['received_ms'] <= c.final['bridge_ms']]
                rows.append(dict(epoch=s['epoch'], received_ms=s['bridge_ms'],
                                 data=bytes((0xba, slot, 0xff, 0xff)).hex()))
                proof = c.assets.check('complete', c.initial, s, None, rows, c.events)
                self.assertTrue(proof['full_assets_verified'])
                self.assertEqual(s['world'], c.final['world'])
                self.assertEqual(s['latest'], c.final['latest'])

    def test_missing_duplicate_or_malformed_alarm_cannot_pass_raw_gate(self):
        c = replay('t1647-first-slot2-growth', False)
        for body, n in ((None, 1), ('ba031600', 0), ('ba03', 1), ('ba041600', 1), ('ba03160000', 1)):
            with self.subTest(body=body, count=n):
                s = deepcopy(c.final); s['bridge_ms'] += 1
                s['packet_counts']['zone:receive:186'] = n
                rows = [r for r in c.rows if r['received_ms'] <= c.final['bridge_ms']]
                if body: rows.append(dict(epoch=s['epoch'], received_ms=s['bridge_ms'], data=body))
                with self.assertRaises((AssertionError, ValueError)):
                    c.assets.check('complete', c.initial, s, None, rows, c.events)


if __name__ == '__main__': unittest.main()
