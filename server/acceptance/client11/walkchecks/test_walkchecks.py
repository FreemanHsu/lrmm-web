import unittest

from .checks import group_name, animation, visits, movement, trend


class WalkChecks(unittest.TestCase):
    def test_group(self):
        self.assertEqual(group_name('walkchecks1'),'walkchecks1')
        for v in ['high1','walkchecks0','walkchecks1/','walkchecks']:
            with self.assertRaises(ValueError):
                group_name(v)

    def test_two_cycles(self):
        def series(steps):
            return [dict(map='057',at=i*3000,objects=[
                dict(id=3,src=[1,1,2,2],action=0,step=k,speed=10,texture=0,hash=i)])
                    for i,k in enumerate(steps)]
        self.assertEqual(animation(series([1,2,1,2,1]),'057')['repeated'],[3])
        for steps in ([1,1,1,1,1],[1,2,1,2,3],[1,2,1,1,1]):
            self.assertEqual(animation(series(steps),'057')['repeated'],[])
        with self.assertRaises(AssertionError):
            animation(series([1,2,1]),'057')

    def test_maps(self):
        rows=[dict(map=m,atlas=m,wrong=0,draws=5) for m in ('057','003','057','003','057')]
        visits(rows)
        rows[-1]['wrong']=1
        with self.assertRaises(AssertionError):
            visits(rows)

    def test_order(self):
        cmd=dict(action='pet_move',target='x',x=2,y=3,input_seq=4)
        movement(cmd,dict(input_seq=4),'x',(2,3),200)
        movement(cmd,dict(code='BLOCKED',committed=False),'x',(2,3),422)
        for k,v in [('action','move'),('target','other'),('x',1),('input_seq',8)]:
            with self.assertRaises(AssertionError):
                movement(dict(cmd,**{k:v}),dict(input_seq=4),'x',(2,3),200)

    def test_recovery(self):
        rows=[dict(uid='a',hp=10+i,mp=20,max_mp=20,max_hp=30,rest=True,
                   target='',level=2,place='team',t=i*5) for i in range(7)]
        result=trend(rows,'rest')
        self.assertTrue(result['hp']['depleted'])
        self.assertEqual(result['hp']['end'],16)
        self.assertFalse(result['mp']['depleted'])
        for k,v in [('place','pocket'),('target','x'),('level',3),('rest',False),('t',28)]:
            with self.assertRaises(AssertionError):
                trend(rows[:-1]+[dict(rows[-1],**{k:v})],'rest')
