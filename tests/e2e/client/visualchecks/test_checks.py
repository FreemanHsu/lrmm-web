"""No browser, fixture, lab, database or game imports."""
import unittest

from . import checks as c


class TestChecks(unittest.TestCase):
    def test_name(self):
        self.assertEqual(c.group_name('visualchecks1'),'visualchecks1')
        for s in ('visualchecks','visualchecks0','winpc2','visualchecks1/2'):
            with self.assertRaises(ValueError):
                c.group_name(s)

    def test_sound(self):
        rows=[dict(id='cast1',v=7,result='正在施放火球术，消耗 15 MP'),
              dict(id='tick-1',v=8,result='火球术 · 黑球 -17'),
              dict(id='tick-2',v=9,result='治疗术 · 自身 +7 HP'),
              dict(id='tick-3',v=10,result='黑球抵挡了火球术')]
        self.assertEqual(c.cues(rows,1,0),[8])
        for pair in ((0,0),(2,0),(1,1)):
            with self.assertRaises(AssertionError):
                c.cues(rows,*pair)
        with self.assertRaises(AssertionError):
            c.cues(rows+rows,2,0)

    def test_ring(self):
        idle=dict(rings=[],casting='',status='',v=3)
        lit=dict(rings=[26.42],casting='fireball',status='施法中 · 火球术',v=2)
        frames=[lit,dict(lit,rings=[21]),idle]
        self.assertEqual(c.rings(frames,[idle],'fireball'),dict(frames=2,radii=2,versions=[2]))
        for a,b in ((frames,frames),([lit],[idle]),([dict(lit,casting=''),idle],[idle])):
            with self.assertRaises(AssertionError):
                c.rings(a,b,'fireball')

    def test_atlas(self):
        pack=dict(atlas='appearance/A.png',tile_width=10,tile_height=20,anchor=[5,18],
                  atlas_columns=3,clips=[
                      dict(action=0,direction=1,steps=[dict(tile=0),dict(tile=1)]),
                      dict(action=2,direction=2,steps=[dict(tile=1),dict(tile=4)])])
        hero=dict(path='/appearance/A.png',w=10,h=20,dw=10,dh=20,sx=10,sy=20,x=5,y=12,alpha=1)
        frame=dict(visible=True,map='003',peer='monster',target='',seq=3,images=[hero])
        poses=c.portrait([frame],pack,True)
        self.assertEqual(poses[0]['foot'],[10,30])
        self.assertEqual(c.unique(poses,2,'monster'),[(2,4)])
        self.assertFalse(c.unique(c.portrait([frame],pack,False),2,'monster'))
        # Shared tiles are ambiguous even with matching target IDs.
        self.assertFalse(c.unique(c.portrait([dict(frame,images=[dict(hero,sy=0)])],pack,True),2,'monster'))
        for bad in (dict(frame,visible=False),dict(frame,images=[]),
                    dict(frame,images=[dict(hero,sx=9)])):
            with self.assertRaises((AssertionError,ValueError)):
                c.portrait([bad],pack,True)
