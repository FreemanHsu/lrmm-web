import unittest
from .checks import outcome, picked, reconcile, sql


def state(misses,version=4,n=0):
    pets=[dict(id=str(i),kind=5,slot=i,place='pocket',hp=0,mp=0) for i in range(n)]
    return dict(auto=False,version=version,bag=[],pets=dict(list=pets,pity={'5':misses} if misses else {},
        dex=dict(pets=[dict(kind=5,core_rate=40,core_pity=25)] if n else [])))


class Check(unittest.TestCase):
    def test_miss(self):
        self.assertIsNone(outcome(state(4),dict(game=state(5,5),drops=[])))
        for wrong in (0,4,6):
            with self.assertRaises(AssertionError):
                outcome(state(4),dict(game=state(wrong,5),drops=[]))
        with self.assertRaises(AssertionError):
            outcome(state(24),dict(game=state(25,5),drops=[]))

    def test_exclusive(self):
        d=dict(kind=100005,mine=True,locked=False,qty=1,protected=200,expires=200)
        self.assertEqual(outcome(state(24),dict(game=state(0,5),drops=[d])),d)
        for changes in (dict(protected=100),dict(qty=2),dict(mine=False),dict(locked=True)):
            with self.assertRaises(AssertionError):
                outcome(state(24),dict(game=state(0,5),drops=[dict(d,**changes)]))

    def test_new_and_repeat(self):
        for i in (0,1):
            self.assertEqual(picked(state(0,4,i),state(0,5,i+1))['slot'],i)
        for changes in (dict(slot=2),dict(id='0'),dict(hp=1),dict(bound=True)):
            after=state(0,5,2)
            after['pets']['list'][1].update(changes)
            with self.assertRaises(AssertionError):
                picked(state(0,4,1),after)

    def test_full(self):
        with self.assertRaises(AssertionError):
            picked(state(0,4,20),state(0,5,21))

    def test_ledger(self):
        sample=dict(attempt=1,after=0,drop='d')
        r=dict(kill='k',team='g',members=['4'],species=5,drop='d',progress=None,duration=120000,
               exclusive=True,zone='003',picked=None,egg=None)
        reconcile([sample],[r],'4','g')
        for wrong in (dict(picked='4'),dict(progress=[0,1]),dict(members=['4','5']),dict(duration=119000)):
            with self.assertRaises(AssertionError):
                reconcile([sample],[dict(r,**wrong)],'4','g')
        reconcile([dict(sample,egg='pet',request='req')],[dict(r,picked='4',egg='pet',request='req')],'4','g')

    def test_scope(self):
        self.assertIn('k.character_id=4 ',sql('4'))
        with self.assertRaises(AssertionError):
            sql('4 OR true')
