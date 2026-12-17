import unittest
from .main import check


def pair(action):
    pet=dict(id='x',hp=30,mp=10,max_hp=30,max_mp=10,effective_hp=30,effective_mp=10,
             effective_max_hp=30,effective_max_mp=10,level=1,slot=0,place='team')
    prior=pet.copy()
    attr=action if action in ('hp','mp') else 'hp'
    prior[attr]=prior['effective_'+attr]=0 if action in ('revive','scroll') else 1
    price=30 if action=='revive' else 0
    kind=dict(hp=8344,mp=8345,scroll=434).get(action)
    item=dict(kind=kind,id='a',qty=1,bound=True)
    if action in ('revive','scroll'):
        pet['bound']=True
    a=dict(version=1,pets=[prior],hero=dict(gold='40'),bound=40,bag=[item] if kind else [])
    b=dict(version=2,pets=[pet],hero=dict(gold=str(40-price)),bound=40-price,bag=[])
    return a,b


class Check(unittest.TestCase):
    def test_recovery(self):
        for action in ('mp','hp','revive','scroll'):
            a,b=pair(action)
            check(a,b,'x',action)
            b['version']+=1
            with self.assertRaises(AssertionError):
                check(a,b,'x',action)

    def test_paid(self):
        a,b=pair('revive')
        for bad in (dict(bound=40),dict(hero=dict(gold='40')),dict(pets=[dict(b['pets'][0],bound=False)])):
            with self.assertRaises(AssertionError):
                check(a,dict(b,**bad),'x','revive')

    def test_scroll(self):
        a,b=pair('scroll')
        a['bag'][0]['qty']=2
        with self.assertRaises(AssertionError):
            check(a,b,'x','scroll')

    def test_wrong_bar(self):
        a,b=pair('mp')
        b['pets'][0]['effective_mp']=1
        with self.assertRaises(AssertionError):
            check(a,b,'x','mp')
