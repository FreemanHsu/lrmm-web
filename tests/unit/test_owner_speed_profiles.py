"""Offline exact original/configuration checks and owner28 double-slot gate."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'gateway'))
from owner_speed_profiles import (OwnerSpeedProfile, blocked_effect_slots,
    classify_configuration, effect_slot_available, original_profile)
from skill_effects import (SelfSkillEffects, apply_skill_effect_snapshot,
    reduce_skill_effects)


DATA_KEYS = ('skill_index', 'level', 'consumedMp', 'maxTargetDistance',
             'targetRange', 'requireSP', 'continuityTime', 'coolTime')
PROPERTY = dict(skillIndex=28, targetClass='t1111110', pkTargetClass='t1111110',
    targetRangeClass=0, positiveEffect=2, effectIndex=13, effectingStat=0,
    maxLevel=3, upgradeType=3, rquireUpdateType=0, learningGold=10000, learningSP=0)
DATA_ROWS = ((28, 1, 50, 8, 0, 18, 240000, 15000),
             (28, 2, 60, 8, 0, 39, 360000, 20000),
             (28, 3, 70, 8, 0, 63, 480000, 25000))


class OwnerSpeedProfileTests(unittest.TestCase):
    def snapshot(self, rows=(), absent=()):
        return dict(epoch=594, kind=3, entity=37, complete=True,
                    effects=list(rows), known_absent=list(absent))

    def classify(self, cfg, **counts):
        return classify_configuration(**cfg,
            **dict(dict(data_count=1, property_count=1), **counts))

    def test_three_exact_profiles_and_seven_session_fields(self):
        for row in DATA_ROWS:
            level, cost, sp, duration, cooldown = row[1], row[2], row[5], row[6], row[7]
            with self.subTest(level=level):
                profile = original_profile(28, level)
                self.assertIs(type(profile), OwnerSpeedProfile)
                self.assertEqual(profile.configuration(), dict(
                    skill_data=dict(zip(DATA_KEYS, row)), skill_property=PROPERTY))
                self.assertEqual(profile.session_parameters(), dict(skill=28,
                    level=level, target='self', mp_cost=cost, effect=13,
                    cooldown_ms=cooldown, duration_ms=duration))
                self.assertEqual(profile.required_sp, sp)
                self.assertEqual(self.classify(profile.configuration()), profile)
                self.assertEqual(profile.blocked_effect_slots, (12, 13))

    def test_profiles_frozen_and_return_values_independent(self):
        profile = original_profile(28, 3)
        self.assertIs(type(blocked_effect_slots), tuple)
        self.assertEqual(blocked_effect_slots, (12, 13))
        for key, value in (('level', 2), ('effect', 12), ('blocked_effect_slots', (13,))):
            with self.assertRaises(FrozenInstanceError):
                setattr(profile, key, value)
        cfg, params = profile.configuration(), profile.session_parameters()
        cfg['skill_data']['consumedMp'] = 1
        cfg['skill_property']['positiveEffect'] = 1
        params['target'] = 'monster'
        self.assertEqual(profile.configuration()['skill_data']['consumedMp'], 70)
        self.assertEqual(profile.configuration()['skill_property']['positiveEffect'], 2)
        self.assertEqual(profile.session_parameters()['target'], 'self')

    def test_unknown_ids_levels_and_python_type_aliases(self):
        for skill in range(256):
            if skill != 28:
                self.assertIsNone(original_profile(skill, 1))
        for bad in (True, False, 28.0, '28', None, [], {}, -1, 256):
            self.assertIsNone(original_profile(bad, 1))
        for bad in (True, False, 1.0, 3.0, '1', None, [], {}, -1, 0, 4, 255):
            self.assertIsNone(original_profile(28, bad))

    def test_every_field_rejects_drift_missing_extra_and_bad_type(self):
        for level in (1, 2, 3):
            profile = original_profile(28, level)
            for section, fields in profile.configuration().items():
                for key, value in fields.items():
                    bad_values = ((value + 1, True, False, float(value), str(value), None)
                        if type(value) is int else ('t1111111', '', True, 0, None))
                    for bad in bad_values:
                        cfg = profile.configuration()
                        cfg[section][key] = bad
                        with self.subTest(level=level, section=section, key=key, bad=bad):
                            self.assertIsNone(self.classify(cfg))
                    cfg = profile.configuration()
                    del cfg[section][key]
                    self.assertIsNone(self.classify(cfg))
                cfg = profile.configuration()
                cfg[section]['extra'] = 0
                self.assertIsNone(self.classify(cfg))
                for bad in (None, [], (), 1, 'row'):
                    cfg = profile.configuration()
                    cfg[section] = bad
                    self.assertIsNone(self.classify(cfg))

    def test_counts_require_independent_unique_integer_rows(self):
        for level in (1, 2, 3):
            cfg = original_profile(28, level).configuration()
            for field in ('data_count', 'property_count'):
                for bad in (0, 2, 3, -1, True, False, 1.0, '1', None):
                    self.assertIsNone(self.classify(cfg, **{field: bad}))

    def test_original_bytes_and_archived_current_configuration(self):
        source_path = ROOT / 'docs/evidence/t959-owner-speed-contract/source.json'
        current_path = ROOT / 'docs/evidence/t961-speed-configuration/profiles.json'
        self.assertEqual(hashlib.sha256(source_path.read_bytes()).hexdigest(),
            '3e4d947069ea9e366dd2a56ed72ff457a5497c5f733b09e0069c33371fcc3ac0')
        self.assertEqual(hashlib.sha256(current_path.read_bytes()).hexdigest(),
            '5e69c34a2573b74f4d7895e7950dc46946e3bba7dd458540b004e4721dcb2083')
        source = json.loads(source_path.read_text())
        current = json.loads(current_path.read_text())
        original_property = next(p['property'] for p in source['preselection']
                                 if p['property']['skillIndex'] == 28)
        # The display name was not queried in T961; do not claim it was checked.
        self.assertEqual({k: v for k, v in original_property.items() if k != 'name'}, PROPERTY)
        self.assertEqual(len(source['skill28_data']), 3)
        self.assertEqual(len(current['rows']), 3)
        self.assertEqual(current['rows'], source['deployment_query']['expected'])
        for original, observed, expected in zip(source['skill28_data'], current['rows'], DATA_ROWS):
            raw = bytes.fromhex(original['source']['hex'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), original['source']['sha256'])
            self.assertEqual(struct.unpack('<6BHII', raw)[1:], expected)
            cfg = original_profile(28, expected[1]).configuration()
            self.assertEqual(original['data'], cfg['skill_data'])
            # Independently reconstruct all 25 query fields from the profile.
            prop = cfg['skill_property']
            query_row = [cfg['skill_data'][k] for k in DATA_KEYS] + [
                prop['skillIndex'], prop['targetRangeClass'], prop['positiveEffect'],
                prop['effectIndex'], prop['effectingStat'], prop['maxLevel'],
                len(prop['targetClass']), int(prop['targetClass'] == 't1111110'),
                len(prop['pkTargetClass']), int(prop['pkTargetClass'] == 't1111110'),
                1, 1, prop['rquireUpdateType'], prop['learningGold'], prop['learningSP'],
                prop['upgradeType'], 3]
            self.assertEqual(query_row, observed)

    def test_any_skill_in_either_blocked_slot_rejects(self):
        for level in (1, 2, 3):
            profile = original_profile(28, level)
            self.assertTrue(effect_slot_available(profile, self.snapshot()))
            for slot in (12, 13):
                for skill in range(256):
                    self.assertFalse(effect_slot_available(profile,
                        self.snapshot([dict(skill=skill, effect=slot)])))
            self.assertFalse(effect_slot_available(profile, self.snapshot([
                dict(skill=255, effect=12), dict(skill=0, effect=13)])))
            self.assertTrue(effect_slot_available(profile, self.snapshot([
                dict(skill=28, effect=0), dict(skill=28, effect=255)], (12, 13))))

    def test_complete_snapshot_and_server_deltas_preserve_gate(self):
        profile = original_profile(28, 3)
        state = SelfSkillEffects(epoch=594, entity=37)
        end = dict(kind=3, entity=37, action=1,
                   effects=[dict(skill=27, effect=12), dict(skill=28, effect=13)])
        state = reduce_skill_effects(state, end, epoch=594)
        self.assertFalse(effect_slot_available(profile, state.public()))
        state = apply_skill_effect_snapshot(state, b'\x00', epoch=594, entity=37)
        self.assertTrue(effect_slot_available(profile, state.public()))
        for slot in (12, 13):
            state = reduce_skill_effects(state, dict(kind=3, entity=37, action=0,
                effects=[dict(skill=255, effect=slot)]), epoch=594)
            self.assertFalse(effect_slot_available(profile, state.public()))
            state = reduce_skill_effects(state, end, epoch=594)
            self.assertTrue(effect_slot_available(profile, state.public()))

    def test_malformed_complete_snapshot_rejects(self):
        profile = original_profile(28, 3)
        invalid = [None, [], {}, dict(complete=True, effects=[])]
        for key in self.snapshot():
            state = self.snapshot()
            del state[key]
            invalid.append(state)
        state = self.snapshot()
        state['extra'] = 1
        invalid.append(state)
        for field, values in {
            'epoch': (-1, True, 1.0, None, '594'),
            'kind': (0, 4, True, 3.0, None),
            'entity': (-1, 65536, True, 37.0, None),
            'complete': (False, 1, 'true', None),
            'effects': (None, {}, (), [None], [dict(skill=1)],
                [dict(skill=1, effect=1, extra=0)], [dict(skill=1, effect=1)] * 2,
                [dict(skill=1, effect=1), dict(skill=2, effect=1)]),
            'known_absent': (None, {}, (), [1, 1], [-1], [256], [True], [1.0]),
        }.items():
            for value in values:
                state = self.snapshot()
                state[field] = value
                invalid.append(state)
        for key in ('skill', 'effect'):
            for value in (-1, 256, True, 1.0, '1', None):
                row = dict(skill=1, effect=1)
                row[key] = value
                invalid.append(self.snapshot([row]))
        invalid.append(self.snapshot([dict(skill=1, effect=1)], [1]))
        for state in invalid:
            with self.subTest(state=state):
                before = deepcopy(state)
                self.assertFalse(effect_slot_available(profile, state))
                self.assertEqual(state, before)

    def test_forged_profiles_and_old_family_are_rejected(self):
        from skill_family_profiles import original_profile as old_profile
        profile = original_profile(28, 3)
        invalid = [None, {}, profile.session_parameters(), old_profile(1, 1)]
        for field, value in vars(profile).items():
            invalid.extend([replace(profile, **{field: float(value)}),
                            replace(profile, **{field: True}),
                            replace(profile, **{field: value + 1})])
        for candidate in invalid:
            self.assertFalse(effect_slot_available(candidate, self.snapshot()))
        self.assertIsNone(old_profile(28, 3))
        from self_effect_profiles import profile as old_verified_profile
        self.assertIsNone(old_verified_profile(28, 3))


if __name__ == '__main__':
    unittest.main()
