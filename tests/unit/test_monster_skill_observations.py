"""Offline partial monster observations; host matching is an explicit boundary."""
import _paths
import copy
import unittest

from monster_skill_observations import MonsterSkillObservations
from skill_effects import skill_effects
from test_monster_stun_intent import TARGET, intent
from test_monster_stun_codec import alarm


def state(**changes):
    return MonsterSkillObservations(**({'epoch': 7, 'target': TARGET} | changes))


def end(**changes):
    return skill_effects(bytes.fromhex('4504160001010404')) | changes


class MonsterSkillObservationTests(unittest.TestCase):
    def test_four_nine_independent_end_and_strict_skill_levels(self):
        obj = state()
        obj.observe_success(6, 1)
        obj.observe_success(5, 2, skill=9)
        self.assertEqual(obj.public()['active_skills'], [4, 9])
        obj.observe_end(end(effects=[{'skill': 9, 'effect': 4}]), 3)
        self.assertEqual(obj.public()['active_skills'], [4])
        self.assertEqual(obj.public()['ended_skills'], [9])
        obj.observe_end(end(effects=[{'skill': 4, 'effect': 6}]), 4)
        self.assertEqual(obj.public()['active_skills'], [])
        self.assertEqual(obj.public()['ended_skills'], [4, 9])
        saved = obj.public()
        for skill, level in ((9, 6), (9, 0), (9, True), (True, 1), (15, 1), (9.0, 1)):
            with self.assertRaises(ValueError): obj.observe_success(level, 5, skill=skill)
            self.assertEqual(obj.public(), saved)
        self.assertEqual(obj.observe_success(1, 3, skill=9), saved)
        self.assertFalse(saved['complete'])

    def test_unknown_initial_success_and_ended_never_complete(self):
        obj = state()
        self.assertEqual(obj.public(), {'epoch': 7, 'target': TARGET, 'complete': False,
            'active_skills': [], 'ended_skills': [], 'sequence': 0})
        self.assertEqual(obj.observe_success(6, 11)['active_skills'], [4])
        self.assertEqual(obj.observe_end(end(), 12), {'epoch': 7, 'target': TARGET,
            'complete': False, 'active_skills': [], 'ended_skills': [4], 'sequence': 12})
        self.assertEqual(obj.observe_success(6, 13)['ended_skills'], [])
        self.assertFalse(obj.public()['complete'])
        # A received end proves that skill ended even when its start was unseen.
        obj = state()
        self.assertEqual(obj.observe_end(end(), 1)['ended_skills'], [4])
        self.assertFalse(obj.public()['complete'])

    def test_end_uses_skill_not_effect_slot(self):
        obj = state()
        obj.observe_success(6, 1)
        for seq, event in enumerate((end(effects=[{'skill': 11, 'effect': 4}]),
                                     end(effects=[{'skill': 8, 'effect': 4}]),
                                     end(effects=[]), end(kind=3), end(entity=23)), 2):
            self.assertEqual(obj.observe_end(event, seq)['active_skills'], [4])
        self.assertEqual(obj.observe_end(end(effects=[{'skill': 4, 'effect': 0},
                                                      {'skill': 11, 'effect': 4}]), 7)
                         ['active_skills'], [])
        self.assertEqual(obj.public()['ended_skills'], [4])

    def test_duplicate_rows_and_old_watermark_are_idempotent(self):
        obj = state()
        obj.observe_success(6, 10)
        obj.observe_success(6, 11)
        event = end(effects=[{'skill': 4, 'effect': 4}] * 2)
        obj.observe_end(event, 12)
        obj.observe_end(event, 13)
        saved = obj.public()
        for seq in (0, 11, 12, 13):
            self.assertEqual(obj.observe_success(6, seq), saved)
            self.assertEqual(obj.observe_success(None, seq), saved)
            self.assertEqual(obj.observe_end(None, seq), saved)
        self.assertEqual(saved['ended_skills'], [4])

    def test_unrelated_valid_45_advances_watermark(self):
        for event in (end(kind=3), end(entity=23), end(effects=[]),
                      end(effects=[{'skill': 11, 'effect': 4}])):
            obj = state()
            obj.observe_end(event, 10)
            self.assertEqual(obj.observe_success(6, 9)['active_skills'], [])
            self.assertEqual(obj.public()['sequence'], 10)

    def test_unknown_action_never_starts_and_fails_atomically(self):
        for action in (0, 2, 255):
            obj = state()
            saved = obj.public()
            with self.assertRaises(ValueError):
                obj.observe_end(end(action=action), 1)
            self.assertEqual(obj.public(), saved)
            self.assertEqual(obj.observe_success(6, 1)['active_skills'], [4])
            with self.assertRaises(ValueError):
                obj.observe_end(end(action=action), 2)
            self.assertEqual(obj.public()['active_skills'], [4])
            self.assertEqual(obj.public()['sequence'], 1)

    def test_fresh_malformed_atomic_including_final_row(self):
        invalid = [None, [], {}, end(extra=1), end(kind=True), end(entity=65536),
                   end(action=-1), end(effects=()), end(effects=[{'skill': 4}]),
                   end(effects=[{'skill': 4, 'effect': 4}, {'skill': True, 'effect': 4}]),
                   end(effects=[{'skill': 4, 'effect': 256}]),
                   end(effects=[{'skill': 4, 'effect': 4}] * 256)]
        for event in invalid:
            obj = state()
            obj.observe_success(6, 1)
            saved = obj.public()
            with self.assertRaises(ValueError):
                obj.observe_end(event, 2)
            self.assertEqual(obj.public(), saved)
            self.assertEqual(obj.observe_end(end(), 2)['ended_skills'], [4])
        for level in (0, 7, True, 6.0, None):
            obj = state()
            with self.assertRaises(ValueError):
                obj.observe_success(level, 1)
            self.assertEqual(obj.public(), state().public())
        for seq in (-1, True, 1.0, None):
            for call in (lambda: state().observe_success(6, seq),
                         lambda: state().observe_end(end(), seq)):
                with self.assertRaises(ValueError):
                    call()

    def test_invalidate_keeps_watermark_and_new_generation_starts_unknown(self):
        for active in (True, False):
            obj = state()
            obj.observe_success(6, 10)
            if not active:
                obj.observe_end(end(), 11)
            saved_sequence = obj.public()['sequence']
            self.assertEqual(obj.invalidate(), {'epoch': 7, 'target': TARGET,
                'complete': False, 'active_skills': [], 'ended_skills': [],
                'sequence': saved_sequence})
            self.assertEqual(obj.observe_success(6, 10)['active_skills'], [])
        # Host constructs a new model and does not route old-context packets;
        # 45/99 have no generation, so the model cannot infer mislabeled input.
        replacement = state(target=TARGET | {'entry_generation': 4})
        reconnect = state(epoch=8)
        for obj in (replacement, reconnect):
            self.assertEqual(obj.public()['active_skills'], [])
            self.assertEqual(obj.public()['ended_skills'], [])
            self.assertFalse(obj.public()['complete'])

    def test_state_projection_independent_of_receipt_confirmation(self):
        use, obj = intent(), state()
        use.observe_alarm(alarm(), 11)
        obj.observe_success(6, 11)
        self.assertTrue(use.public()['success_observed'])
        self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(obj.public()['active_skills'], [4])
        obj.observe_end(end(), 12)
        self.assertEqual(use.public()['status'], 'pending')
        use.finish('unconfirmed')
        obj.invalidate()
        self.assertEqual(use.public()['status'], 'unconfirmed')

    def test_constructor_and_public_input_isolation(self):
        for epoch in (-1, True, 7.0, '7', None):
            with self.assertRaises(ValueError):
                state(epoch=epoch)
        bad_targets = [None, [], {}, TARGET | {'extra': 1}]
        for key, bad in {'key': ('4:01', '4:1024', '3:22', '4:１', '4:1\n'),
                         'resource': (0, 65536, True),
                         'entry_generation': (0, 2 ** 53, True)}.items():
            bad_targets.extend(TARGET | {key: value} for value in bad)
        for target in bad_targets:
            with self.assertRaises(ValueError):
                state(target=target)
        target = copy.deepcopy(TARGET)
        obj = state(target=target)
        target['key'] = '4:23'
        event = end()
        original = copy.deepcopy(event)
        result = obj.observe_end(event, 1)
        self.assertEqual(event, original)
        result['target']['resource'] = 1
        result['ended_skills'].append(11)
        result['complete'] = True
        self.assertEqual(obj.public()['target'], TARGET)
        self.assertEqual(obj.public()['ended_skills'], [4])
        self.assertFalse(obj.public()['complete'])


if __name__ == '__main__':
    unittest.main()
