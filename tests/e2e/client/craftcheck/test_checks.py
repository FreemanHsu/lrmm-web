from copy import deepcopy
import unittest

from .checks import group,offer,outcome


def state(n):
    quote=dict(main='x',sub='y',allowed=True,bound=True,kind=53,misses=n,level=30,bonus=1,
               prior_bound=n>0,guaranteed=n==2,cost=100,chance=100 if n==2 else 80)
    pets=dict(previews=[quote],mix_skill=0,dex={},list=[dict(id=k,slot=i) for i,k in enumerate('xyz')])
    gold=25000-n*100
    game=dict(version=7+n,pets=pets,auto=False,bag=[],economy=dict(bound_gold=gold))
    return dict(epoch=1,entry_generation=2,world=dict(game=game,player=dict(gold=str(gold))))


class Cases(unittest.TestCase):
    def test_dedicated(self):
        for name in ('high1','high7','high8','high9','high01','high10/','perf'):
            with self.assertRaises(AssertionError):
                group(name)
        self.assertEqual(group('high10'),'high10')

    def test_failures(self):
        for n in range(2):
            ack=dict(replayed=True,version=8+n,result='合成失败')
            self.assertIsNone(outcome(state(n),state(n+1),ack,'x','y',n))
            for key,value in (('replayed',False),('version',9+n)):
                with self.assertRaises(AssertionError):
                    outcome(state(n),state(n+1),dict(ack,**{key:value}),'x','y',n)

    def test_unchanged_parents(self):
        bad=state(1)
        bad['world']['game']['pets']['list'][0]['id']='new'
        with self.assertRaises(AssertionError):
            outcome(state(0),bad,dict(replayed=True,version=8,result='合成失败'),'x','y',0)

    def test_protection(self):
        a,b=state(2),state(3)
        after=b['world']['game']['pets']
        after.update(mix_skill=1,list=[dict(id='z',slot=2),dict(id='new',slot=0,kind=53,
            place='pocket',level=30,bonus=1,bound=True,hp=100,max_hp=100,mp=80,max_mp=80)])
        ack=dict(replayed=True,version=10,result='合成成功')
        self.assertEqual(outcome(a,b,ack,'x','y',2),'new')
        after['list'][1]['bound']=False
        with self.assertRaises(AssertionError):
            outcome(a,b,ack,'x','y',2)
        old=deepcopy(a['world']['game'])
        old['pets']['previews'][0]['chance']=80
        with self.assertRaises(AssertionError):
            offer(old,'x','y',2)
