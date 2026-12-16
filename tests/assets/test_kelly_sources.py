"""Pinned D003 and original item definitions. Parse the local copy without executing Lua."""
import csv
from hashlib import sha256
import os
import sys
import unittest

import _paths
from research_npc_dialog import Lua51Reader
sys.path.insert(0,str(_paths.ROOT/'research/s0/d'))
from scan import DIR, IMG, debug
from test_stone_sources import literal, word

FAMILIES = ('龙','恶魔','兽','鸟','昆虫','植物','神秘','机械')
INGREDIENTS = ('龙之炎','暗之魔法书','独角兽之角','天使之翼','昆虫化石','生命之花','鬼魂的宝藏','钢铁之心')
LABELS = (('龙鳞','龙的宝玉'),('蝙蝠翅膀','恶魔的契约书'),('尖利的牙齿','猛兽的雕像'),
          ('风之羽','风的结晶'),('甘露','彩虹虫壳子'),('生命的树枝','生命的树叶'),
          ('魔法棒','混沌的结晶'),('红金属','机械生命的钥匙'))


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==IMG,'Set LRMM_QUEST_IMAGE to the S0-D reference')
class KellySources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = debug('cat '+DIR+'/quest20.lua')
        if sha256(raw).hexdigest()!='2d84b8817610e450fabf12d6eab3d67f22f94f7602000cdf8285440a66a7836c':
            raise AssertionError('Changed D003')
        reader = Lua51Reader(raw)
        cls.cart,cls.menu = reader.prototype()['children']
        if reader.pos!=len(raw):
            raise AssertionError('Trailing bytes')
        with (_paths.ROOT/'research/s0/c/item.csv').open(encoding='utf8') as stream:
            cls.items = {int(r['idx']):r['name'] for r in csv.DictReader(stream) if r['status']=='verified'}

    def test_guide_pages_have_no_cart_calls(self):
        f = self.menu
        self.assertEqual([literal(f,i)[2] for i in (39,40,41,42,43)],
                         ['你还想了解更多？',92,'是的，先生',93,'合成说明'])
        self.assertEqual([i for i in range(182,362) if word(f,i)[0]==28],[356])
        for req,start,end in [(92,187,209),(93,307,315),(102,317,327),(112,329,335),(113,337,343)]:
            self.assertEqual(literal(f,start),(5,2,'req'))
            op,a,b,c = word(f,start+1)
            self.assertEqual((op,a,b,f['constants'][c-256]),(23,0,2,req))
            self.assertEqual(word(f,end)[0],30)
        self.assertEqual([literal(f,i)[2] for i in (313,323,325)],[102,112,113])
        self.assertIn('米格瑞塔',literal(f,342)[2])
        self.assertEqual(literal(f,334)[2],'')
        self.assertEqual([word(f,i) for i in (346,349,353,356)],
                         [(24,0,382,2),(24,0,2,383),(4,4,0,0),(28,4,3,0)])
        self.assertEqual(f['constants'][126:128],[141,266])

    def test_cart_order_switch_and_award(self):
        f = self.cart
        self.assertEqual(f['constants'][:20],[
            'GetSwitchCount',893,0,'只能合成一次','QuestItemCart',108,3,1,249,266,
            'math','floor',2,4161,'mod',8017,195,8,'ItemOrderMatch','请放入必要的物品！'])
        self.assertEqual([literal(f,pc)[2] for pc in (1,10,43,61,64,69,74)],
                         ['GetSwitchCount','QuestItemCart','ItemOrderMatch','ClearCart','AddItemCount',
                          'AddSwitchCount','EndQuest'])
        self.assertEqual([i+1 for i,op in enumerate(f['code']) if op&63==28],
                         [4,15,23,29,34,40,49,63,68,73,77])
        for pc,expected in {
            3:(12,8,257,1),5:(24,0,258,6),12:(12,8,261,1),15:(28,6,5,1),
            16:(24,0,264,1),18:(24,0,1,265),22:(15,7,1,268),24:(12,3,269,6),
            30:(12,4,6,271),33:(15,7,1,268),35:(12,6,6,272),41:(14,7,7,273),
            42:(12,5,6,7),46:(0,9,3,0),48:(0,11,4,0),49:(28,6,6,2),
            51:(24,0,2,258),56:(23,0,2,258),66:(0,8,5,0),71:(12,8,280,1),
        }.items():
            self.assertEqual(word(f,pc),expected,pc)
        self.assertEqual([literal(f,pc)[2] for pc in (13,14,28,39,45,47,67,72,76)],
                         [3,1,2,2,3,0,1,1,170])
        self.assertEqual(f['constants'][24],785)

    def test_all_sixteen_pairs_and_swapped_names(self):
        f = self.menu
        mismatches = []
        for i,choice in enumerate((122,123,124,125,132,133,134,135)):
            self.assertEqual([literal(f,193+2*i+j)[2] for j in (0,1)], [choice,FAMILIES[i]+'系合成'])
            start = 211+12*i
            self.assertEqual(literal(f,start),(5,2,'req'))
            op,a,b,c = word(f,start+1)
            self.assertEqual((op,a,b,f['constants'][c-256]),(23,0,2,choice))
            self.assertEqual(word(f,start+10),(30,2,8,0))
            for tier in range(2):
                key = 142+2*i+tier
                label = LABELS[i][tier]
                self.assertEqual([literal(f,start+6+tier*2+j)[2] for j in (0,1)], [key,label])
                # Static candidate linkage only. There is no observed cart round-trip.
                code = key+108
                self.assertEqual(893+key,785+code)
                self.assertEqual(self.items[4161+code//2],INGREDIENTS[i])
                self.assertEqual(self.items[8017+code%2],('小玻璃瓶','大玻璃瓶')[tier])
                result = 195+code//2+8*(code%2)
                if self.items[result].split('(')[0]!=label:
                    mismatches.append((key,result))
        self.assertEqual(mismatches,[(154,326),(155,334),(156,327),(157,335)])
