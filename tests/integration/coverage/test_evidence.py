"""Offline ledger checks only. No database, browser, or credentials."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import verify


class SettlementChecks(unittest.TestCase):
    def setUp(self):
        self.ids = ['101','102','103']
        self.before = [(10,30),(12,40),(13,55)]
        self.after = [(100,50),(102,60),(13,55)]
        shares = [dict(character_id=cid, kill_id='k', species=1911, settled_at=2000,
                       base_xp=160, base_gp=40, team_version=2, team_id='party', mode='round',
                       members=['101','102'], hero_xp=90, gp=20, forfeit_gp=0,
                       pet_xp=dict.fromkeys('abc',287)) for cid in (101,102)]
        item = dict(id='rare',owner='101',kind=6301,qty=1,picked_by='101',picked_qty=1,
                    picked_kind=6301,picked_kill='k',expires=10000,picked_at=2100,on_ground=False)
        self.data = dict(id='k',killer='102',shares=shares,picks=1,unclaimed=0,drops=[item])

    def check(self, row):
        return verify(row,1911,self.ids,self.before,self.after,set(self.ids[:2]),'party',6301)

    def test_protected_pickup(self):
        self.assertEqual(self.check(self.data),'101')
        for key,value in [('owner','103'),('picked_by','103'),('picked_at',10000),('picked_kill','other')]:
            d = copy.deepcopy(self.data)
            d['drops'][0][key] = value
            with self.assertRaises(AssertionError):
                self.check(d)

    def test_training_never_reduces_share(self):
        for share in self.data['shares']:
            share.update(species=1, pet_xp=dict.fromkeys('abc',10))
        def check():
            verify(self.data,1,self.ids,self.before,self.after,set(self.ids[:2]),'party')
        check()
        self.data['shares'][0]['pet_xp']['a'] -= 1
        with self.assertRaises(AssertionError):
            check()

    def test_reward_and_identity(self):
        for key,value in [('gp',19),('hero_xp',91),('pet_xp',{}),('team_id','other'),('members',['101','103'])]:
            d = copy.deepcopy(self.data)
            d['shares'][0][key] = value
            with self.assertRaises(AssertionError):
                self.check(d)
        self.after[2] = (14,55)
        with self.assertRaises(AssertionError):
            self.check(self.data)


if __name__=='__main__':
    unittest.main()
