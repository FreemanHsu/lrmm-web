"""Real archived944 completion to a new bounded ledger; no new server operation."""
from copy import deepcopy
import unittest
from test_fireball_growth_actual_replay import replay
from fireball_growth_assets import GrowthAssets
from fireball_growth_motion_ledger import MotionLedger
from fireball_growth_once import fresh_scope

class Wounded023GrowthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = replay('t1718-second-map023-growth', False, map_id='023',
                          wounded023_growth=True, cycle_index=0)

    def test_actual_complete177_can_seed_next_proved_checkpoint(self):
        c = self.case
        saved = deepcopy(c.final)
        motion = MotionLedger.from_checkpoint(c.motion, c.final, c.rows, c.events)
        assets = GrowthAssets.from_checkpoint(c.assets, c.final, c.rows, c.events,
                                             motion_check=motion.check)
        proof = assets.check('fresh', c.final, c.final, None, c.rows, c.events)
        self.assertTrue(proof['full_assets_verified'] and proof['motion']['full_motion_verified'])
        self.assertTrue(assets.wounded023_growth)
        self.assertEqual(assets.initial['world']['pets']['1:1']['hp'], 177)
        self.assertEqual(c.final, saved)
        self.assertEqual(assets._checkpoint_start_ms, c.initial['bridge_ms'])

    def test_default_full_health_scope_still_stops_actual177(self):
        c = replay('t1718-second-map023-growth', False, map_id='023', cycle_index=0)
        with self.assertRaises(AssertionError):
            GrowthAssets.from_checkpoint(c.assets, c.final, c.rows, c.events,
                                         motion_check=c.motion.check)
        with self.assertRaises(AssertionError):
            fresh_scope(c.final, map_id='023', checkpoint=True)

    def test_current_health_floor_mp_and_mode_stay_closed(self):
        s = self.case.final
        self.assertIs(fresh_scope(s, map_id='023', checkpoint=True,
                                  wounded023_growth=True), s)
        for hp in (0, 91, True, 177.0):
            bad = deepcopy(s)
            bad['world']['pets']['1:1']['hp'] = hp
            bad['world']['pets']['1:1']['stats'][10] = hp
            with self.subTest(hp=hp), self.assertRaises(AssertionError):
                fresh_scope(bad, map_id='023', wounded023_growth=True)
        bad = deepcopy(s)
        bad['world']['pets']['1:1']['stats'][11] -= 1
        with self.assertRaises(AssertionError):
            fresh_scope(bad, map_id='023', wounded023_growth=True)
        for opts in ({'map_id':'003'}, {'prepared_active':True}, {'recall_only':True}):
            options = dict(map_id='023', wounded023_growth=True)
            options.update(opts)
            with self.subTest(opts=opts), self.assertRaises(AssertionError):
                fresh_scope(s, **options)

if __name__ == '__main__':
    unittest.main()
