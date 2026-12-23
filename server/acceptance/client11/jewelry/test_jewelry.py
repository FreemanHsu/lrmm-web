import unittest
from copy import deepcopy
from .checks import offer_ok, equip, SPEC


def sample(kind,occupied):
    part,name,stat=SPEC[kind]
    raw=dict(id='new',slot=-1,kind=kind,qty=1,bound=True)
    incoming=dict(raw,name=name,slot=7)
    old=dict(raw,id='old',bound=False)
    before=dict(version=4,bag=[incoming],economy=dict(gear={part:old} if occupied else {},effective={stat:20}))
    after=dict(version=5,bag=[dict(old,name=name,slot=7)] if occupied else [],
               economy=dict(gear={part:raw},effective={stat:20 if occupied else 21}))
    return before,after


class Jewelry(unittest.TestCase):
    def test_offer(self):
        q=dict(kind=270,needs=[[5405,2]],fee=51,chance=100,code='',next=0,stats=[1,0,0,0,0,0])
        offer_ok(q,270)
        with self.assertRaises(AssertionError):
            offer_ok(dict(q,fee=50),270)

    def test_slots(self):
        for kind in SPEC:
            for occupied in [False,True]:
                self.assertEqual(equip(*sample(kind,occupied),'new'),'old' if occupied else None)

    def test_corruption(self):
        before,after=sample(290,True)
        for key,value in [('slot',6),('id','new'),('bound',True)]:
            bad=deepcopy(after)
            bad['bag'][0][key]=value
            with self.assertRaises(AssertionError):
                equip(before,bad,'new')
        after['economy']['effective']['aim']+=1
        with self.assertRaises(AssertionError):
            equip(before,after,'new')
