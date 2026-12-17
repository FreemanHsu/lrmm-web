import unittest
from copy import deepcopy

from .checks import group_name, zone, project, followers, adjacent, check_frame, examine, scroll_check


class Walking(unittest.TestCase):
    def test_empty_group_names(self):
        for k in ('walking','walking2'):
            self.assertEqual(group_name(k),k)
        for k in ('shops','walking-3','walking0','walking/'):
            with self.assertRaises(ValueError):
                group_name(k)

    def test_atlas(self):
        home=zone('057')
        self.assertIn((179,84),home[1])
        self.assertNotIn((98,103),home[0]|home[1])
        for cell in ((89,110),(93,110),(96,110),(110,99),(86,107),(95,114),(89,115)):
            self.assertIn(cell,home[0])
        for x in range(85,116):
            self.assertIn((x+1,110),adjacent(home,(x,110)))
        self.assertNotIn((98,104),adjacent(home,(97,103)))
        self.assertIn((97,104),adjacent(home,(97,103)))
        self.assertIn((98,104),adjacent(home,(97,104)))
        self.assertEqual(followers(home,(91,110)),[(90,109),(90,111),(91,111)])
        self.assertEqual(followers(zone('003'),(24,182)),[(23,181),(23,183),(24,183)])

    def test_projection(self):
        a,b=(91,110),(92,110)
        x,y=project(a)
        frame=dict(path=[a,b],dt=62.5,pos=(x+16,y-8),offset=(0,0),camera=(x+16-640,y-8-410),
                   size=(1280,820),map='057',moving=True)
        stop=dict(frame,path=[b],dt=150,offset=(-16,8),pos=project(b),camera=(x+32-640,y-16-410),moving=False)
        terrain=zone('057')
        self.assertEqual(examine([frame,stop],terrain,a,b)['intermediate'],1)
        for change in (dict(path=[(97,103),(98,104)]),dict(camera=(0,0)),
                       dict(pos=(x+17,y-8)),dict(offset=(97,0))):
            with self.assertRaises(AssertionError):
                check_frame(dict(frame,**change),terrain)

    def test_scroll_join(self):
        item=dict(id='s',kind=431,bound=True,qty=1,slot=3)
        old=dict(epoch=1,entry_generation=4,world=dict(map='003',game=dict(bag=[item],version=8),
                 player=dict(id='1',gold='90')))
        new=dict(epoch=1,entry_generation=5,world=dict(map='057',game=dict(bag=[],version=9),
                 player=dict(id='1',gold='90',cell=[91,110],entry_layer=254),motion=dict(moving=False)))
        ack=dict(request_id='a',version=9,result='已返回马吉利塔',replayed=True)
        row=dict(ack,item_id='s',before=dict(item,place='bag'),after=None)
        scroll_check(old,new,ack,[row])
        for rows in ([],[row,row],[dict(row,item_id='x')],[dict(row,request_id='b')],
                     [dict(row,after=item)]):
            with self.assertRaises(AssertionError):
                scroll_check(old,new,ack,rows)
        unchanged=deepcopy(new)
        unchanged['world']['game']['bag']=[item]
        with self.assertRaises(AssertionError):
            scroll_check(old,unchanged,ack,[row])
