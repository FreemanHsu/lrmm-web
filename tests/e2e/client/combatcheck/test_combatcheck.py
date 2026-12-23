import unittest

from .checks import check_heal, public, stat, automatic, hit, effect, group_name


class Check(unittest.TestCase):
    def test_visibility(self):
        peer=dict(hp=70,max_hp=100,pets=[])
        w=dict(map='003',entities={'1':peer})
        self.assertEqual(public(dict(world=w),'1')['hp'],70)
        with self.assertRaises(AssertionError):
            public(dict(world=dict(w,entities={'1':dict(peer,mp=35)})),'1')

    def test_healing(self):
        a=dict(map='003',hp=60,limit=100,pet={'a':[41,50]})
        actor=dict(a,mp=30,target='',rest=False,cast='')
        b=dict(a,hp=80,pet={'a':[50,50]})
        after=dict(actor,hp=80,pet=b['pet'],mp=20,message='生命合唱 · 自身 +20 HP · 宠1 +9 HP')
        self.assertEqual(check_heal(actor,after,'chorus',a,b,'a'),(20,9))
        with self.assertRaises(AssertionError):
            check_heal(actor,after,'chorus',a,a,'a')
        healed=dict(actor,hp=90,mp=24,message='治疗术 · 自身 +30 HP')
        self.assertEqual(check_heal(actor,healed,'heal',a,dict(a,hp=90)),(30,0))
        with self.assertRaises(AssertionError):
            check_heal(actor,dict(healed,message='治疗术 · 自身 +0 HP'),'heal',a,dict(a,hp=90))

    def test_potion_priority(self):
        cmd=dict(request_id='x',mode='auto',action='use',target='big',asset_version=9)
        ack=dict(request_id='x',version=10,result='恢复 61 HP')
        before=dict(v=9,map='006',target='mob',hp=39,limit=100,stock={'big':[4338,1],'small':[8344,2]},rest=False)
        after=dict(before,v=10,hp=100,stock={'small':[8344,2]})
        self.assertEqual(automatic(cmd,ack,before,after),'4338')
        with self.assertRaises(AssertionError):
            automatic(dict(cmd,target='small'),ack,before,after)
        with self.assertRaises(AssertionError):
            automatic(cmd,ack,dict(before,hp=40),after)

    def test_bite(self):
        cmd=dict(request_id='x',mode='auto',action='cast',target='mob',other='pet',key='bite',asset_version=9)
        before=dict(v=9,map='003',target='mob',mp=12,pet_mp={'pet':10},rest=False)
        after=dict(before,v=10,cast='bite',pet_mp={'pet':6})
        ack=dict(request_id='x',version=10)
        self.assertEqual(automatic(cmd,ack,before,after),'bite')
        with self.assertRaises(AssertionError):
            automatic(cmd,ack,before,dict(after,mp=8))

    def test_hit(self):
        self.assertEqual(effect('正在施放火球术，消耗 15 MP'),'unknown')
        self.assertEqual(hit('火球术 · 黑球球受到暴击 -18',54,36,36),'hit')
        self.assertEqual(hit('黑球球抵挡了火球术',54,54,54),'resisted')
        self.assertEqual(hit('火球术落空，黑球球闪避',54,54,54),'miss')
        with self.assertRaises(AssertionError):
            hit('黑球球抵挡了火球术',54,52,52)
        with self.assertRaises(AssertionError):
            hit('火球术 · 黑球球 -18',54,36,37)

    def test_stat(self):
        def snap(v,n,k):
            return dict(world=dict(player=dict(stats=dict(luck=k)),game=dict(version=v,points=n,
                             economy=dict(effective=dict(luck=k)))))
        ack=dict(version=4,replayed=True,result='属性提升 1 点')
        stat(snap(3,2,5),snap(4,1,6),'luck',ack)
        with self.assertRaises(AssertionError):
            stat(snap(3,2,5),snap(4,0,6),'luck',ack)
        self.assertEqual(group_name('combatcheck2'),'combatcheck2')
        with self.assertRaises(ValueError):
            group_name('combatcheck/2')
