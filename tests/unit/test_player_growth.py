"""Synthetic T404 wire layouts; no real level-up or XP claim."""
import _paths
import struct
import unittest
from player_growth import player_growth_notice


class PlayerGrowthTests(unittest.TestCase):
    def test_u64_experience_stays_exact_decimal_string(self):
        for value in (0, 2**53+1, 2**64-1):
            self.assertEqual(player_growth_notice(struct.pack('<BBQ',0xb6,3,value)), {'experience':str(value)})

    def test_b8_distinct_layout_has_no_budget_or_current_experience(self):
        stats=list(range(14))
        result=player_growth_notice(struct.pack('<BBHHQQ14H',0xb8,3,200,65535,2**53+7,2**64-1,*stats))
        self.assertEqual(result,dict(level=200,free_points=65535,base_experience=str(2**53+7),
            next_experience=str(2**64-1),stats=stats,hp=10,max_hp=12))
        self.assertNotIn('budget',result);self.assertNotIn('experience',result)

    def test_own_record_truncation_and_extra_tail_are_rejected(self):
        for body in (struct.pack('<BBQ',0xb6,3,7),struct.pack('<BBHHQQ14H',0xb8,3,2,5,1,99,*range(14))):
            for n in range(len(body)):
                with self.assertRaises(ValueError):player_growth_notice(body[:n])
            with self.assertRaises(ValueError):player_growth_notice(body+b'\0')

    def test_pet_domain_never_projects_into_player(self):
        for op in (0xb6,0xb8):
            for actor in range(3):self.assertIsNone(player_growth_notice(bytes((op,actor))))
            for actor in (4,255):
                with self.assertRaises(ValueError):player_growth_notice(bytes((op,actor)))


if __name__=='__main__':unittest.main()
