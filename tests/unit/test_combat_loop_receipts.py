"""Replay non-auth RX excerpts from T1798. No network or clock dependencies."""
import unittest

import _paths
from fireball_intent import Fireball
from fireball_profiles import profile
from gameplay import attack_event
from skill_cast import fireball_damage_alarm


class CombatLoopReceipts(unittest.TestCase):
    def test_two_hits_are_from_different_members(self):
        # 1076, including a counterattack before F1 and the final pet strike.
        owner, counter, pet = [
            attack_event(bytes.fromhex(packet), 22) for packet in (
                '7ba4700101000000', '7ca4801660010c000100', '7ba410012e001a00')
        ]
        self.assertEqual((owner['source'], owner['target'], owner['damage']),
                         ('3:22', '4:164', 1))
        self.assertEqual((counter['source'], counter['target']), ('4:164', '3:22'))
        self.assertEqual((pet['source'], pet['target'], pet['damage'], pet['extra']),
                         ('0:22', '4:164', 46, 26))

    def test_rank_one_debit_and_alarm_precede_pet_damage(self):
        for key, generation, hp, alarm, strike, damage in (
            ('4:170', 6, 29, '99aa700108001700', '7baa100134000800', 52),  # 1099
            ('4:175', 7, 55, '99af700108001700', '7baf10013c001e00', 60),  # 1109
        ):
            target = dict(key=key, resource=197, entry_generation=generation)
            cast = Fireball('replay', target, 15, 0, profile=profile(1))
            debit = bytes.fromhex('bd030b0000')
            self.assertIsNone(cast.observe_owner_stats({debit[2]: int.from_bytes(debit[3:], 'little')}, 1))
            parsed = fireball_damage_alarm(bytes.fromhex(alarm), 1)
            self.assertEqual(cast.observe_alarm(parsed, 2), 'confirmed')
            proof = cast.public()
            self.assertEqual(proof['damage'], 23)
            self.assertFalse(proof['death_observed'])
            pet = attack_event(bytes.fromhex(strike), 22)
            self.assertEqual((pet['target'], pet['damage']), (key, damage))
            self.assertTrue(0 < hp - proof['damage'] <= pet['damage'])
            cast.observe_alarm(parsed, 2)
            self.assertEqual(cast.public(), proof)

    def test_unsuccessful_rank_one_has_no_damage(self):
        # 1101, result zero must not become a successful zero-damage spell.
        parsed = fireball_damage_alarm(bytes.fromhex('99b0700008000000'), 1)
        cast = Fireball('replay', dict(key='4:176', resource=197, entry_generation=7),
                        15, 0, profile=profile(1))
        self.assertNotIn('damage', parsed)
        self.assertEqual(cast.observe_alarm(parsed, 1), 'rejected')
        self.assertEqual(cast.public()['raw_result'], 0)
        self.assertNotIn('damage', cast.public())
        self.assertFalse(cast.public()['mp_observed'])
