import unittest
from .checks import elapsed, group_name, quality, shelf


class Limits(unittest.TestCase):
    def test_group(self):
        for g in ('limits','limits2','high18','high19'):
            self.assertEqual(group_name(g),g)
        for g in ('high14','limits0','high18/','limits\n'):
            with self.assertRaises(ValueError):
                group_name(g)

    def test_clock(self):
        q=dict(npc='8111',quote='5000.secret',expires=5000)
        cmd=dict(npc='8111',quote=q['quote'],action='buy',lines=[dict(slot=0,qty=47,price='20')],price='940')
        self.assertEqual(elapsed(5000,1000,5800,cmd,q)['released_after'],800)
        for a,b in [(5001,5800),(1000,5000),(1000,12100)]:
            with self.assertRaises(AssertionError):
                elapsed(5000,a,b,cmd,q)
        with self.assertRaises(AssertionError):
            elapsed(5000,1000,5800,dict(cmd,quote='5000.other'),q)

    def test_workshop(self):
        q=dict(npc='57',quote='5000.t',expires=5000,version=20)
        cmd=dict(npc='57',quote=q['quote'],action='craft',price='102',target='201',confirm=True,asset_version=20)
        elapsed(5000,1000,5800,cmd,q)
        for wrong in (dict(confirm=False),dict(asset_version=19),dict(target='230'),dict(price='103')):
            with self.assertRaises(AssertionError):
                elapsed(5000,1000,5800,dict(cmd,**wrong),q)

    def test_qualities(self):
        rows={str(i):dict(quality=i%5+1) for i in range(310)}
        q=dict(items=rows,craft=rows)
        opts=[(k,'Lv.1 · '+['普通','优秀','稀有','史诗','传说'][int(k)%5]) for k in rows]
        quality(q,opts)
        with self.assertRaises(AssertionError):
            quality(q,opts[:-1])
        rows['11']['quality']=1
        with self.assertRaises(AssertionError):
            quality(q,opts)

    def test_shop(self):
        lines=[dict(slot=i,kind=k,price=str(n)) for i,(k,n) in enumerate(
            [(8344,20),(8345,20),(431,30),(8344,25)]+[(100,20)]*58)]
        q=dict(map='111',near=True,npc='8111',cell=[133,114],lines=lines)
        ui=[[v['slot'],v['kind'],v['price']] for v in lines]
        shelf('111',q,ui)
        with self.assertRaises(AssertionError):
            shelf('111',dict(q,npc='57'),ui)
        ui[3][2]='20'
        with self.assertRaises(AssertionError):
            shelf('111',q,ui)
