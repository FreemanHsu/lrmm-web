"""Synthetic invariants only. No service or browser."""
from copy import deepcopy
import unittest
from server.acceptance.client11.workshop.main import chance, mix_partner, validate_moved


class Rules(unittest.TestCase):
    def test_mix_partner(self):
        reward = dict(kind=85, place='team', bound=True)
        caught = dict(kind=85, place='pocket')
        invalid = [dict(kind=85, place='vault'), dict(kind=2, place='team')]
        self.assertIs(mix_partner(invalid + [reward]), reward)
        self.assertIs(mix_partner([reward, caught]), caught)
        with self.assertRaisesRegex(AssertionError, 'no accessible 85'):
            mix_partner(invalid)

    def test_base_chance(self):
        self.assertEqual([chance(i,0) for i in range(10)], [100,100,100,85,75,65,55,40,30,20])

    def test_guarantee(self):
        self.assertEqual([chance(9,n) for n in range(5)], [20,30,40,50,100])
        self.assertEqual([chance(7,n) for n in range(5)], [40,50,60,70,100])
        for args in ((6,1),(9,5),(10,0),(-1,0),(7,-1)):
            with self.assertRaises(AssertionError):
                chance(*args)


class Settlement(unittest.TestCase):
    def setUp(self):
        self.hat = dict(id='x',kind=230,upgrade=10,qty=1,slot=12)
        self.pet = dict(id='y',kind=232,level=5,place='pocket',iv=3,slot=4)
        self.before = {k:dict(hero=dict(gold=gp), bound=0, bag=[], pets=[], version=1,
                              grants={}, points=1, quests={}, pity={}, gear={})
                       for k,gp in (('A','20'), ('B','0'))}
        self.after = deepcopy(self.before)
        self.before['A']['bag']=[self.hat]
        self.before['A']['pets']=[self.pet]
        self.after['B']['bag']=[dict(self.hat,slot=0)]
        self.after['B']['pets']=[dict(self.pet,slot=0)]
        for k,gp in (('A','17'), ('B','3')):
            self.after[k].update(version=2,hero=dict(gold=gp))

    def check(self):
        validate_moved(self.before,self.after,self.hat,self.pet)

    def test_move(self):
        self.check()

    def test_inconsistent(self):
        for category,field,value in (('bag','id','new'),('bag','upgrade',9),('pets','xp',1),
                                     ('pets','iv',4),('pets','bound',True)):
            with self.subTest(category=category,field=field):
                original=deepcopy(self.after)
                self.after['B'][category][0][field]=value
                with self.assertRaises((ValueError,AssertionError)):
                    self.check()
                self.after=original

    def test_duplication(self):
        self.after['A']['pets']=[self.pet]
        with self.assertRaises(AssertionError):
            self.check()

    def test_second_credit(self):
        self.after['B']['hero']['gold']='6'
        with self.assertRaises(AssertionError):
            self.check()


if __name__=='__main__':
    unittest.main()
