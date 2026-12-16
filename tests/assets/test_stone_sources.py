"""Read-only verification of D088 material lookups. Does not execute the script."""
from hashlib import sha256
import os
import sys
import unittest

import _paths
from research_npc_dialog import Lua51Reader
sys.path.insert(0,str(_paths.ROOT/'research/s0/d'))
from scan import DIR, IMG, debug


def word(f,pc):
    w=f['code'][pc-1]
    return w&63,(w>>6)&255,w>>23,(w>>14)&511


def literal(f,pc):
    op,a,b,c=word(f,pc)
    if op not in (1,5,7):
        raise AssertionError('expected constant or global')
    return op,a,f['constants'][512*b+c]


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==IMG,'Set LRMM_QUEST_IMAGE to the S0-D reference')
class StoneSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=debug('cat '+DIR+'/quest556_巧夫博士.lua')
        if sha256(raw).hexdigest()!='6401ec5c2c8b4520d70f6723c217d9912a11465ba9b12400c43a0c8ce1304b8e':
            raise AssertionError('D088 changed')
        reader=Lua51Reader(raw)
        cls.root=reader.prototype()
        if reader.pos!=len(raw):
            raise AssertionError('trailing data')

    def compare(self,f,pc,op,limit,target):
        instruction,a,b,c=word(f,pc)
        self.assertEqual((instruction,a,b),(op,0,2))
        self.assertGreaterEqual(c,256)
        self.assertEqual(f['constants'][c-256],limit)
        jump=f['code'][pc]
        self.assertEqual((jump&63,pc+2+(jump>>14)-131071),(22,target))

    def test_dynamic_piece_table_and_lookup(self):
        top=self.root
        f=top['children'][0]
        self.assertEqual(f['upvalues'],['bigreq','pieces'])
        for i,color in enumerate('红灰蓝赭'):
            start=3+6*i
            row={}
            for pc in range(start,start+4):
                op,a,b,c=word(top,pc)
                self.assertEqual((op,a),(9,1))
                self.assertTrue(min(b,c)>=256)
                row[top['constants'][b-256]]=top['constants'][c-256]
            self.assertEqual(row,dict(name=color,qidx=189+i,sc=592+2*i,idx=8622+3*i))
            op,a,b,c=word(top,start+4)
            self.assertEqual((op,a,c),(9,0,1))
            self.assertGreaterEqual(b,256)
            self.assertEqual(top['constants'][b-256],21+i*10)
        for pc,name,field,extra in [(229,'GetItemCount','idx',0),(251,'EndQuest','qidx',None),
                                    (258,'AddItemCount','idx',-10),(327,'StartQuest','qidx',None)]:
            self.assertEqual(literal(f,pc),(5,2,name))
            self.assertEqual([word(f,pc+i) for i in range(1,5)],
                             [(0,3,0,0),(4,4,1,0),(4,5,0,0),(6,4,4,5)])
            op,a,b,c=word(f,pc+5)
            self.assertEqual((op,a,b),(6,4,4))
            self.assertGreaterEqual(c,256)
            self.assertEqual(f['constants'][c-256],field)
            if extra is not None:
                self.assertEqual(literal(f,pc+6),(1,5,extra))
            self.assertEqual(word(f,pc+6+int(extra is not None)),(28,2,3+int(extra is not None),2 if pc==229 else 1))
        self.compare(f,237,24,10,251)
        self.assertEqual([literal(f,i) for i in (266,268,269)],[(5,2,'AddItemCount'),(1,4,8617),(1,5,10)])

    def verify_inventory_check(self,f,pc,amount):
        # A comparison is not proof that all four costs can settle.
        self.compare(f,pc,23 if amount==1 else 24,0 if amount==1 else amount,153)

    def test_six_floors_use_four_distinct_inventory_costs(self):
        rewards=[(8617,100),(8618,50),(8618,100),(8619,50),(8619,100),(8620,100)]
        for index,amount in enumerate((1,10,1,10,20,40)):
            f=self.root['children'][index+1]
            self.assertEqual(literal(f,6),(5,2,'GetHeroLv'))
            self.assertEqual(literal(f,9),(7,2,'Lv'))
            self.assertEqual(literal(f,103),(5,2,'Lv'))
            self.compare(f,104,24,95+10*index,110)
            self.assertEqual(literal(f,110),(5,2,'GetRemainPocket'))
            self.compare(f,113,24,1,120)
            for pc,name in [(86,'StartQuest'),(153,'EndQuest')]:
                self.assertEqual(literal(f,pc),(5,2,name))
                self.assertEqual(literal(f,pc+2),(1,4,193+index))
                self.assertEqual(word(f,pc+3),(28,2,3,1))
            costs=[]
            for color in range(4):
                item=(8623 if index<2 else 8624)+3*color
                costs.append((item,-amount))
                pc=120+7*color
                self.assertEqual(literal(f,pc),(5,2,'GetItemCount'))
                self.assertEqual([literal(f,pc+i) for i in (2,3)],[(1,4,item),(1,5,0)])
                self.assertEqual(word(f,pc+4),(28,2,4,2))
                self.verify_inventory_check(f,pc+5,amount)
            self.assertEqual(word(f,151)[0],30)
            for n,(item,delta) in enumerate(costs+[rewards[index]]):
                pc=157+5*n
                self.assertEqual([literal(f,pc+i) for i in (0,2,3)],
                                 [(5,2,'AddItemCount'),(1,4,item),(1,5,delta)])
                self.assertEqual(word(f,pc+4),(28,2,4,1))
