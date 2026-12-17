import unittest
from .checks import roster, transfer, vitals, materials, moved


class Checks(unittest.TestCase):
    a=dict(id='a',place='pocket',slot=0,kind=2,xp=82,hp=82,mp=25,level=70,
           max_hp=90,max_mp=34,role='伙伴',affinity='火',next_xp=98,bound=True)
    b=dict(a,id='b',slot=1,xp=81)

    def test_swap(self):
        ends=[dict(self.b,slot=0),dict(self.a,slot=1)]
        self.assertEqual(transfer([self.a,self.b],ends,'a','pocket',1),'b')
        for key,value in [('xp',82),('hp',0),('bound',False),('id','c'),('slot',2)]:
            with self.subTest(key=key),self.assertRaises(AssertionError):
                transfer([self.a,self.b],[dict(ends[0],**{key:value}),ends[1]],'a','pocket',1)

    def test_empty(self):
        self.assertIsNone(transfer([self.a,self.b],[dict(self.a,place='vault'),self.b],'a','vault',0))
        for wrong in (dict(self.b,slot=0),dict(self.b,id='a')):
            with self.assertRaises(AssertionError):
                roster([self.a,wrong])

    def test_card(self):
        text='实际 Lv.70 · 经验 82/98\n有效 Lv.70 · HP 82/90　MP 25/34\n伙伴 · 火 · 成长 0%'
        card=['宠1 黑球球 Lv.70','HP 82 / 90','MP 25 / 34','实际 Lv.70 82 / 98']
        v=dict(self.a,place='team')
        vitals(v,text,card)
        vitals(self.a,text,None)
        for k in ('hp','mp','level','xp','next_xp','max_hp','max_mp','effective_level','iv','slot'):
            with self.subTest(key=k),self.assertRaises(AssertionError):
                vitals(dict(v,**{k:3}),text,card)
        with self.assertRaises(AssertionError):
            vitals(self.a,text,card)

    def test_cost(self):
        for step in (0,1):
            preview=dict(fee=(102,12)[step],next=step,code='',chance=100,kind=201,
                         needs=([[5407,2],[376,1]],[[5407,1]])[step],stats=[7+step,1,0,0,0,0])
            materials(preview,step)
            for k,v in [('fee',10),('chance',99),('kind',202),('stats',[8]),('needs',[])]:
                with self.assertRaises(AssertionError):
                    materials(dict(preview,**{k:v}),step)

    def test_deposit(self):
        item=dict(kind=201,id='token',bound=True,upgrade=1,qty=1,slot=6)
        start=dict(version=3,bag=[item],economy=dict(vault=[],gear={}))
        def stored(**kw):
            return dict(version=4,bag=[],economy=dict(vault=[dict(item,slot=0,**kw)],gear={}))
        self.assertEqual(moved(start,stored(),item,'bag','vault'),dict(item,slot=0))
        for end in (stored(bound=False),stored(upgrade=0),dict(stored(),bag=[item]),dict(stored(),version=5)):
            with self.assertRaises(AssertionError):
                moved(start,end,item,'bag','vault')
