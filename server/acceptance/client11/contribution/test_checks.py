import unittest
from .checks import PLAN, treatment, eligibility, separation, verify
from ..walking.checks import zone


class TestContribution(unittest.TestCase):
    def test_distances(self):
        ground,gates=zone('094')
        self.assertIn((59,52),gates)
        for x in (58,59,60):
            for delta in (16,17):
                self.assertTrue(all((u,63) in ground for u in range(59,x+delta+1)))
                self.assertEqual(separation((x,62),(x+delta,63)),delta)
        self.assertTrue(eligibility('inside',5,distance=16))
        self.assertFalse(eligibility('outside',6,distance=17))
        self.assertRaises(AssertionError,eligibility,'outside',6,distance=16)

    def test_windows(self):
        self.assertFalse(eligibility('expired',17))
        self.assertTrue(eligibility('heal',17,5))
        self.assertRaises(AssertionError,eligibility,'heal',8,3)
        self.assertRaises(AssertionError,eligibility,'heal',17,10)
        self.assertFalse(eligibility('full',None))
        for case in (*PLAN['travel'],'leave'):
            self.assertFalse(eligibility(case,5))
            self.assertRaises(AssertionError,eligibility,case,11)

    def test_chorus(self):
        row=dict(party='q',mp=100,hp=80,cap=100,cell=[1,2],peer_cell=[1,2],target='',
                 peer=50,peer_cap=100,pets={k:[12,12] for k in 'abc'})
        new=dict(row,hp=100,mp=90)
        self.assertEqual(treatment('heal',row,new,'生命合唱 · 自身 +20 HP'),20)
        full=dict(row,hp=100)
        msg='生命合唱 · 自身 +0 HP'
        self.assertEqual(treatment('full',full,new,msg),0)
        self.assertRaises(AssertionError,treatment,'full',full,dict(new,peer=70),msg)
        self.assertRaises(AssertionError,treatment,'heal',row,new,msg)

    def test_solo_distribution(self):
        ids=['1','2']
        def actor(items,xp):
            return dict(experience=str(xp),wallet='100',picks=0,kills=0,gp=[],
                        state=dict(bag=items,pets=[dict(id=k,xp=0,place='team') for k in 'abc']))
        opening={k:actor([],0) for k in ids}
        winner=actor([dict(kind=k,qty=1) for k in (6301,8633)],9)
        winner.update(wallet='254',picks=2,kills=1,gp=[dict(version=4,delta=154)])
        for v in winner['state']['pets']:
            v['xp']=1
        closing=dict(opening)
        closing['1']=winner
        share=dict(character_id=1,version=4,settled_at=12,species=1911,kill_id='k',members=['1'],
                   team_id='p',team_version=3,mode='round',base_gp=154,base_xp=12,share_cursor=0,
                   forfeit_gp=0,forfeit_xp=0,pet_xp=dict(a=1,b=1,c=1),hero_xp=9,gp=154)
        death=dict(id='k',killer='1',version=4,picks=2,unclaimed=0,shares=[share],
                   drops=[dict(id=k,owner='1',picked_by='1',on_ground=False,picked_kill='k',
                               zone='094',kind=k,picked_kind=k,qty=1,picked_qty=1,picked_at=13,expires=19)
                          for k in (6301,8633)])
        args=(death,ids,dict(id='p',version=3),False,opening,closing,[(0,100)]*2,[(9,254),(0,100)],12)
        self.assertFalse(verify(*args)[1]['eligible'])
        death['drops'][0]['picked_by']='2'
        self.assertRaises(AssertionError,verify,*args)
        death['drops'][0]['picked_by']='1'
        share['members'].append('2')
        self.assertRaises(AssertionError,verify,*args)
