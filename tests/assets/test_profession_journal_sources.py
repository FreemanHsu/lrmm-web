"""Offline pinned profession scripts. Only parse constants, calls and comparisons."""
from hashlib import sha256
import os
import sys
import unittest

import _paths
from research_npc_dialog import Lua51Reader
sys.path.insert(0, str(_paths.ROOT/'research/s0/d'))
from scan import DIR, IMG, debug
from test_stone_sources import word, literal


PINS = (
    ('quest23_迪特专用任务', 'c03e7c9a955e48fd7699b48b472b7703e1de5c7372e5f6c0804b8431baf7704d'),
    ('quest24_简专用任务', '9b68b1c9301993ba8f1f6594ce26cc97bf76cfac6fe86e537c3cca6fd5bf037c'),
    ('quest25_芬利专用任务', '55f9b8dec241410b7792160151b85b48f132d80b3aa30230794832d09c97f9b4'),
    ('quest26_波伊专用任务', 'd7ad0d16abedf99e4380ef231cede6f08df6554776369d729026cba1a32ef991'),
)


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Set LRMM_QUEST_IMAGE to the S0-D reference')
class ProfessionSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scripts = []
        for name, pin in PINS:
            raw = debug('cat '+DIR+'/'+name+'.lua')
            if sha256(raw).hexdigest() != pin:
                raise AssertionError('Profession source changed')
            reader = Lua51Reader(raw)
            cls.scripts.append(reader.prototype()['children'])
            if reader.pos != len(raw):
                raise AssertionError('Trailing script bytes')

    def call(self, f, end, api, *args):
        start = end - 2 - len(args)
        self.assertEqual(literal(f, start), (5, 2, api))
        self.assertEqual(word(f, start+1), (0, 3, 0, 0))
        for offset, arg in enumerate(args):
            self.assertEqual(literal(f, start+2+offset), (1, 4+offset, arg))
        results = 2 if api.startswith('Get') else 1
        self.assertEqual(word(f, end), (28, 2, len(args)+2, results))

    def less(self, f, pc, flag, n, target):
        op, a, b, c = word(f, pc)
        self.assertEqual((op, a, b), (24, flag, 2))
        self.assertGreaterEqual(c, 256)
        self.assertEqual(f['constants'][c-256], n)
        jump = f['code'][pc]
        self.assertEqual((jump & 63, pc+2+(jump >> 14)-131071), (22, target))

    def test_initial_mentor_replies_return_before_quest_calls(self):
        greetings = ('他似乎是未来的。嗯？我能做些什么呢？',
                     '你有没有看到我们的少爷？我听说他是在这个城市，但我不能找到他。',
                     '她为什么不来呢？我担心她会遇到危险。',
                     '我真的很想念他。他为什么不来呢？')
        for role, (family, text) in enumerate(zip(self.scripts, greetings)):
            f = family[0]
            self.assertEqual(literal(f, 2), (5, 2, 'req'))
            self.assertEqual(word(f, 3), (23, 0, 2, 257))
            self.assertEqual(f['constants'][1], 1)
            self.call(f, 7, 'GetHeroType')
            op, a, b, c = word(f, 8)
            if role == 0:
                self.assertEqual((op, a, c, f['constants'][b-256]), (24, 0, 2, 0))
            else:
                self.assertEqual((op, a, b, f['constants'][c-256]), (23, 1, 2, role))
            j = f['code'][8]
            self.assertEqual((j & 63, 10+(j >> 14)-131071), (22, 15))
            self.assertEqual([literal(f, pc) for pc in (10,11,12)], [(1,2,1),(1,3,0),(1,4,text)])
            self.assertEqual(word(f, 13), (30,2,4,0))

    def test_log_and_pet_steps_are_distinct(self):
        f = self.scripts[0][0]
        for i in range(5):
            self.call(f, 280 if not i else 337+55*(i-1), 'StartQuest', 115+i)
            self.call(f, 66+38*i, 'GetHeroLv')
            self.less(f, 67+38*i, 1, 30+20*i, 77+38*i)
            self.call(f, 74+38*i, 'GetHench', 1, 488+i, 26+20*i)
            self.call(f, 312+55*i, 'AddHench', 488+i, -1)
            self.call(f, 333+55*i, 'EndQuest', 115+i)
            # The final award has no intervening StartQuest.
            self.call(f, (351,406,461,516,567)[i], 'AddHench', 489+i, 1)

    def test_same_cactus_prompt_different_effects(self):
        f, east, canyon, wild = self.scripts[1]
        self.call(f, 513, 'StartQuest', 122)
        self.call(f, 518, 'AddSwitchCount', 307, 1)
        self.call(f, 204, 'GetSwitchCount', 315)
        self.less(f, 205, 0, 1, 212)
        self.call(f, 231, 'AddItemCount', 4428, -1)
        self.call(f, 244, 'EndQuest', 122)
        for script in (east, canyon, wild):
            self.call(script, 8, 'GetSwitchCount', 307)
            self.assertEqual(literal(script, 20)[2], '我要收集点东西')
            calls=[pc for pc,w in enumerate(script['code'],1) if w & 63 == 28]
            self.assertEqual(calls, [8,30] if script is wild else [8])
        self.call(wild, 30, 'AddSwitchCount', 315, 1)

    def test_jane_pet_and_ring_costs(self):
        f = self.scripts[1][0]
        self.call(f, 765, 'AddItemCount', 4433, -1)
        self.call(f, 770, 'AddItemCount', 4429, -1)
        self.call(f, 789, 'AddHench', 537, -1)
        self.call(f, 794, 'AddHench', 538, 1)
        for pc, kind in [(344,281),(352,282)]:
            self.call(f, pc, 'GetHench', 1, kind, 80)
            self.less(f, pc+1, 0, 1, 360)
        self.call(f, 855, 'AddItemCount', 4430, -1)
        for pc, kind in [(874,538),(879,281),(884,282)]:
            self.call(f, pc, 'AddHench', kind, -1)
        self.call(f, 893, 'EndQuest', 124)
        self.call(f, 406, 'GetItemCount', 4434, 0)
        self.call(f, 623, 'AddItemCount', 4431, -1)
        self.call(f, 636, 'EndQuest', 125)

    def test_finn_one_seal_reward_five_seal_debit(self):
        f = self.scripts[2][0]
        for pc, item, delta in [(517,4445,-20),(522,4439,-1),(527,4440,1),
                                (645,4446,-10),(650,4440,-1),(655,4441,1),
                                (780,4447,-1),(785,4441,-1),(790,4442,1),
                                (918,4448,-1),(923,4442,-5)]:
            self.call(f, pc, 'AddItemCount', item, delta)
        self.call(f, 669, 'AddHench', 539, -1)
        self.call(f, 674, 'AddHench', 540, 1)
        self.call(f, 913, 'EndQuest', 131)
        self.call(f, 937, 'AddHench', 540, -1)

    def test_boy_wings_and_steel_not_sheet_quantities(self):
        f = self.scripts[3][0]
        self.call(f, 460, 'AddHench', 541, 1)
        self.call(f, 465, 'AddItemCount', 4412, -1)
        self.call(f, 515, 'GetItemCount', 4416, 0)
        self.less(f, 516, 0, 1, 523)
        for pc, item, n in [(562,4414,1),(567,4415,2),(572,4416,1)]:
            self.call(f, pc, 'AddItemCount', item, -n)
        self.call(f, 582, 'AddHench', 541, -1)
        self.call(f, 587, 'AddHench', 542, 1)
        self.call(f, 647, 'GetItemCount', 105, 0)
        self.less(f, 648, 1, 10, 657)
        self.call(f, 654, 'GetItemCount', 106, 0)
        self.less(f, 655, 0, 5, 662)
        self.call(f, 665, 'EndQuest', 136)
        self.call(f, 670, 'AddItemCount', 105, -10)
        self.call(f, 675, 'AddItemCount', 106, -10)
        self.call(f, 809, 'AddItemCount', 107, -1)
        self.call(f, 814, 'AddHench', 542, -1)
