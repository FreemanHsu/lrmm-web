"""Read-only expedition menu and destination checks. Never execute Lua or request travel."""
from hashlib import sha256
import os
import sys
import unittest

import _paths
from research_npc_dialog import Lua51Reader
sys.path.insert(0, str(_paths.ROOT/'research/s0/d'))
from scan import DIR, IMG, debug
from test_stone_sources import word, literal


def read_script(name, expected):
    data = debug('cat '+DIR+'/'+name+'.lua')
    if sha256(data).hexdigest() != expected:
        raise AssertionError('Wrong expedition script')
    reader = Lua51Reader(data)
    children = reader.prototype()['children']
    if reader.pos != len(data):
        raise AssertionError('Trailing bytes')
    return children


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Set LRMM_QUEST_IMAGE to the S0-D reference')
class Expeditions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.island, cls.town, cls.port, *cls.exits = read_script('quest56_流氓兔和圣诞人传送',
            'b33d1aa953fd1d66173cd295b77c96f09d60fafedcc85d01bf712fd7c516bfba')

    def request(self, f, pc, choice):
        self.assertEqual(literal(f, pc), (5, 2, 'req'))
        op, a, b, c = word(f, pc+1)
        self.assertEqual((op,a,b), (23,0,2))
        self.assertGreaterEqual(c, 256)
        self.assertEqual(f['constants'][c-256], choice)

    def call(self, f, pc, name, *args):
        start = pc-2-len(args)
        self.assertEqual(literal(f,start), (5,2,name))
        self.assertEqual(word(f,start+1), (0,3,0,0))
        for i, value in enumerate(args):
            self.assertEqual(literal(f,start+2+i), (1,4+i,value))
        self.assertEqual(word(f,pc), (28,2,2+len(args),2 if name.startswith('Get') else 1))

    def menu(self, f, pc, first, labels):
        self.request(f,pc,1)
        offset = pc+3
        self.assertEqual(literal(f,offset), (1,2,len(labels)+1))
        self.assertEqual(literal(f,offset+1), (1,3,0))
        self.assertIn(first,literal(f,offset+2)[2])
        for i,label in enumerate(labels):
            self.assertEqual(literal(f,offset+3+2*i), (1,5+2*i,i+2))
            self.assertEqual(literal(f,offset+4+2*i), (1,6+2*i,label))
        self.assertEqual(word(f,offset+3+len(labels)*2), (30,2,4+len(labels)*2,0))

    def test_island_destinations_do_not_use_the_rejection_text_as_minimum_level(self):
        f = self.island
        self.call(f,4,'GetHeroLv')
        self.menu(f,6,'圣诞人区域',('[无人岛1传送]','[无人岛2传送]',
                                   '[无人岛圣诞人区域1]','[无人岛圣诞人区域2]'))
        self.assertEqual([i+1 for i,v in enumerate(f['code']) if v&63==28],[4,35,63,91,114])
        for i,pc in enumerate((35,63,91,114)):
            self.request(f,pc-13,i+2)
            self.assertEqual(word(f,pc-9),(24,0,261,2))
            self.assertEqual(word(f,pc-6),(24,0,2,270))
            self.assertEqual([f['constants'][k] for k in (5,14)], [0,201])
            self.call(f,pc,'MoveZone',192+i,254)
        for pc,n in ((42,51),(70,101),(98,151)):
            self.assertIn(str(n)+'级',literal(f,pc)[2])

    def test_tickets_and_five_caps(self):
        f = self.town
        self.assertEqual((f['code'], f['constants']), (self.port['code'], self.port['constants']))
        caps = (60,80,100,120,175)
        self.menu(f,2,'必须携带',['流氓兔探险(LV.1~%d级)区'%n for n in caps])
        calls = []
        for i,zone in enumerate((1,4,5,7,8)):
            base = 47*i
            self.request(f,20+base,2+i)
            for pc,item in ((27,1411),(34,8583)):
                self.call(f,pc+base,'GetItemCount',item,0)
                self.assertEqual(word(f,pc+base+1),(24,0,2,257))
                jump = f['code'][pc+base+1]
                self.assertEqual((jump&63,pc+base+3+(jump>>14)-131071),(22,44+base))
            self.call(f,46+base,'GetHeroLv')
            op,a,b,c = word(f,47+base)
            self.assertEqual((op,a,c,f['constants'][b-256]), (24,0,2,caps[i]))
            self.call(f,51+base,'GetHeroLv')
            self.call(f,65+base,'MoveZone',zone,254)
            calls.extend(base+p for p in (27,34,46,51,65))
        self.assertEqual([i+1 for i,v in enumerate(f['code']) if v&63==28], calls)

    def test_return_menus_are_not_the_island_exits(self):
        self.assertEqual(len(self.exits),5)
        for f in self.exits:
            for i,zone in enumerate((57,59,63)):
                self.request(f,16+9*i,2+i)
                self.call(f,23+9*i,'MoveZone',zone,254)
        self.assertIn('\0',literal(self.exits[0],7)[2])

    def test_attendant_is_a_dungeon_transfer_not_a_daily_reward(self):
        entry,exit_ = read_script('quest208_地牢管理员--OK',
            '57381d45b5f5f20c2035c591c1071b5873cf4c7e29a7b644f39525f384dd0524')
        self.menu(entry,2,'地城-龙之屋',('是的','不去'))
        self.request(entry,14,2)
        self.request(entry,26,12)
        self.call(entry,33,'MoveZone',150,101)
        self.call(exit_,19,'MoveZone',60,254)
        for f,pc in ((entry,33),(exit_,19)):
            self.assertEqual([i+1 for i,v in enumerate(f['code']) if v&63==28],[pc])

@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Set LRMM_QUEST_IMAGE to the S0-D reference')
class Kambu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.functions = read_script('quest57_坎布探险队',
            '6d49168468d2ebb725417c2cc334843a216b183a39119d4e54a18d0585645269')

    def test_first_question_checks_inventory_without_consumption_or_travel(self):
        self.assertEqual(len(self.functions),8)
        for f in self.functions[:3]:
            self.assertEqual([literal(f,i) for i in (2,3,6)],[(1,3,1412),(1,4,8584),(5,4,'GetHeroLv')])
            self.assertEqual([i for i in range(1,31) if word(f,i)[0]==28],[8,16])
            self.assertEqual(word(f,10),(36,4,0,0))
            self.assertEqual(word(f,11),(0,0,2,0))
            self.assertEqual(word(f,12),(23,0,3,260))
            self.assertEqual(f['constants'][4],1)
            self.assertEqual(word(f,14),(0,5,4,0))
            self.assertEqual(word(f,17),(26,5,0,0))
            self.assertEqual(word(f,18),(22,0,256,6))  # missing ticket -> PC 26
            self.assertIn('你携带了[坎布地盘入场卷]',literal(f,21)[2])
            self.assertEqual(literal(f,22),(1,8,2))
            self.assertEqual(word(f,24),(30,5,6,0))
            self.assertIn('你没有携带[坎布地盘入场卷]',literal(f,28)[2])
            self.assertEqual(word(f,29),(30,5,4,0))
            child, = f['children']
            self.assertEqual(child['constants'],[1,0,'GetItemCount'])
            self.assertEqual([i+1 for i,w in enumerate(child['code']) if w&63==28],[14])
            self.assertEqual(literal(child,9),(5,6,'GetItemCount'))
            self.assertEqual(literal(child,13),(1,9,0))
            self.assertEqual(word(child,14),(28,6,4,2))

    def test_later_level_checks_and_return_maps_are_static_only(self):
        for f in self.functions[:3]:
            self.assertEqual([i+1 for i,w in enumerate(f['code']) if w&63==28],
                             [8,16,60,87,114,141,168])
            for i,(low,high) in enumerate([(51,100),(101,140)]+[(141,200)]*3):
                pc = 48+i*27
                self.assertEqual(literal(f,36+2*i),(1,8+2*i,i+3))
                self.assertEqual(word(f,pc)[:3],(23,0,3))
                self.assertEqual(f['constants'][word(f,pc)[3]-256],i+3)
                self.assertEqual(word(f,pc+3),(24,0,f['constants'].index(low-1)+256,5))
                self.assertEqual(word(f,pc+6),(24,0,5,f['constants'].index(high+1)+256))
                self.assertEqual(literal(f,pc+8),(5,5,'MoveZone'))
                self.assertEqual(literal(f,pc+10),(1,7,9+i))
                self.assertEqual(literal(f,pc+11),(1,8,254))
        for f in self.functions[3:]:
            self.assertEqual([i+1 for i,w in enumerate(f['code']) if w&63==28],[23,32,41])
            for pc,zone in zip((23,32,41),(57,59,63)):
                self.assertEqual(literal(f,pc-4),(5,2,'MoveZone'))
                self.assertEqual(literal(f,pc-2),(1,4,zone))
                self.assertEqual(literal(f,pc-1),(1,5,254))
