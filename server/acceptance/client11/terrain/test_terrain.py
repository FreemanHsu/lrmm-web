import math
import unittest
from .checks import group_name, markers, objects, project, zone


def frame(seq,x,dx):
    u,v=project((x,110))
    u+=dx
    return dict(map='057',cell=[x,110],pos=[u,v],offset=[dx,0],dt=32,seq=seq,
                size=[560,280],native=True,moving=seq!=5,label=f'坐标：({x}, 110)',
                rect=[2*(math.trunc(u*278/16384)-3),2*(math.trunc(v*139/8192)+65),14,14],
                rgb=[0,255,0,255])


def series():
    return [frame(3,98,64),frame(4,105,-18),frame(5,100,0)]


def cycle():
    return [dict(map=m,atlas=m,samples=[dict(dt=100*i,
            objects=[dict(id=k,layer=l,atlas=m,speed=1,step=i if k else 0)
                     for k,l in enumerate([2,0,1])]) for i in range(16)])
            for m in ('057','003','057')]


class TestTerrain(unittest.TestCase):
    def test_group(self):
        self.assertEqual(group_name('terrain2'),'terrain2')
        for g in ['desktop','terrain0','terrain/','terrain\n']:
            with self.assertRaises(ValueError):
                group_name(g)

    def test_release(self):
        ground,gates=zone('057')
        self.assertTrue({(89,110),(93,110),(96,110),(178,84),(177,84)}<=ground)
        self.assertIn((179,84),gates)
        self.assertNotIn((98,103),ground|gates)

    def test_turn(self):
        self.assertEqual(markers(series(),3,4,5,(100,110))['correction_frames'],1)

    def test_stale(self):
        for key,value in [('rgb',[0,0,0,255]),('native',False),('rect',series()[0]['rect']),
                          ('label','(98, 110)'),('seq',3)]:
            rows=series()
            rows[1][key]=value
            with self.assertRaises(AssertionError):
                markers(rows,3,4,5,(100,110))

    def test_layers(self):
        self.assertEqual(objects(cycle())[1]['changed'],[1,2])

    def test_wrong_map_or_order(self):
        for key,value in [('atlas','057'),('layer',1)]:
            visits=cycle()
            visits[1]['samples'][0]['objects'][0][key]=value
            with self.assertRaises(AssertionError):
                objects(visits)
