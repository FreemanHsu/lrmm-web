"""Only original skill11 success indicators and by-skill ends, no live claim."""
import _paths
import unittest
from area_stun_observations import AreaStunObservations
from skill_effects import skill_effects

TARGET = dict(key='4:22', resource=419, entry_generation=2)

def state(): return AreaStunObservations(7, TARGET)
def end(**fields): return skill_effects(bytes.fromhex('4504160001010b04')) | fields

class AreaStunObservationTests(unittest.TestCase):
    def test_success_is_report_only_and_resistance_does_not_end_prior_report(self):
        s = state()
        self.assertFalse(s.public()['reported_success'])
        self.assertFalse(s.public()['end_observed'])
        s.observe_report(1, 10)
        result = s.observe_report(14, 11)
        self.assertTrue(result['reported_success'])
        self.assertFalse(result['complete'])
        self.assertFalse(result['end_observed'])
        self.assertNotIn('active_skills', result)
        self.assertNotIn('duration_ms', result)
        self.assertNotIn('expires_at', result)

    def test_only_same_monster_skill11_end_and_never_effect4_alias(self):
        s = state(); s.observe_report(1, 1)
        for seq, e in enumerate((end(kind=3), end(entity=23), end(effects=[]),
                               end(effects=[dict(skill=4, effect=4)])), 2):
            self.assertTrue(s.observe_end(e, seq)['reported_success'])
        result = s.observe_end(end(), 6)
        self.assertFalse(result['reported_success']); self.assertTrue(result['end_observed'])
        self.assertFalse(result['complete'])
        self.assertTrue(state().observe_end(end(), 1)['end_observed'])

    def test_original_clears_by_skill_not_effect_slot_and_fresh_report_is_not_full_state(self):
        s = state(); s.observe_report(1, 1)
        self.assertTrue(s.observe_end(end(effects=[dict(skill=11,effect=0)]), 2)['end_observed'])
        result = s.observe_report(1, 3)
        self.assertTrue(result['reported_success']); self.assertFalse(result['end_observed'])
        self.assertFalse(result['complete'])

    def test_stale_or_duplicate_cannot_restore_and_invalid_fresh_is_atomic(self):
        s=state(); s.observe_report(1, 10); s.observe_end(end(), 11); saved=s.public()
        for seq in (0,10,11):
            self.assertEqual(s.observe_report(None, seq), saved)
            self.assertEqual(s.observe_end(None, seq), saved)
        for value in (True, 0, 2, 15, '1', None):
            with self.assertRaises(ValueError):s.observe_report(value, 12)
            self.assertEqual(s.public(), saved)
        for event in (end(action=0), end(action=2), end(effects=[dict(skill=True,effect=4)])):
            with self.assertRaises(ValueError):s.observe_end(event, 12)
            self.assertEqual(s.public(), saved)
        for seq in (True,-1,1.5):
            with self.assertRaises(ValueError):s.observe_report(1,seq)

    def test_snapshot_ownership_generation_and_invalidation(self):
        target=dict(TARGET);s=AreaStunObservations(7,target);target['entry_generation']=99
        s.observe_report(1,7);result=s.public();result['target']['resource']=1
        self.assertEqual(s.public()['target'],TARGET)
        self.assertFalse(AreaStunObservations(8,{**TARGET,'entry_generation':3}).public()['reported_success'])
        s.invalidate();self.assertFalse(s.public()['reported_success']);self.assertFalse(s.public()['end_observed'])
        self.assertEqual(s.public()['sequence'],7);s.observe_report(1,6);self.assertFalse(s.public()['reported_success'])
        for bad in ({**TARGET,'key':'4:8192'},{**TARGET,'key':'4:0102'},{**TARGET,'entry_generation':0}):
            with self.assertRaises(ValueError):AreaStunObservations(7,bad)

if __name__=='__main__':unittest.main()
