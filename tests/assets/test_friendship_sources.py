"""Pin the two independent quests and the visible read-only menu. No Lua execution."""
import os
import unittest

from test_arena_return_sources import IMG, fields, rows, script
from npc300_guidance import SOURCE_SHA256
from npc_policy import FRIENDSHIP_PAGES, capabilities


class Friendship(unittest.TestCase):
    def test_location_items_and_choices(self):
        npc, = [r for r in rows('d/npcs.tsv') if r['id']=='271']
        self.assertEqual((npc['zone'], npc['x'], npc['y'], npc['functions']),
                         ('111','154','106','D071.0.2'))
        self.assertEqual(capabilities()['271'], {'open':True,'choices':[2,3,12,34]})
        items = {int(r['idx']):r for r in rows('c/item.csv')}
        self.assertEqual([(items[i]['name'], items[i]['maxCnt'], items[i]['duration'])
                          for i in range(4361,4364)],
                         [('迷之碎片','999','0'), ('神秘碎片','999','0'), ('友谊的标记','0','1440')])

    @unittest.skipUnless(os.environ.get('LRMM_QUEST_IMAGE')==IMG, 'requires local S0-D')
    def test_exact_pages_and_branch_directions(self):
        root = script('quest54', SOURCE_SHA256)
        self.assertEqual(root['constants'], ['NPC_QUEST_300','NPC_QUEST_271'])
        guard, contact = root['children']
        k = contact['constants']
        ops = [None, *map(fields, contact['code'])]

        def constant(pc):
            op, _, b, c = ops[pc]
            self.assertEqual(op, 1)
            return k[b*512+c]

        def jump(pc):
            op, _, b, c = ops[pc]
            self.assertEqual(op, 22)
            return pc+1+b*512+c-131071

        for (step, title, options, allowed), (branch, start) in zip(
                FRIENDSHIP_PAGES, ((3,11),(3,24),(3,31),(43,45)), strict=True):
            self.assertEqual(ops[branch][:3], (23,0,2))
            self.assertEqual(k[ops[branch][3]-256], step)
            page = [len(options)+1,0,title]
            for i, text in options:
                page.extend((i,text))
            self.assertIn(allowed, [i for i,_ in options])
            self.assertEqual([constant(pc) for pc in range(start, start+len(page))], page)
            self.assertEqual(ops[start+len(page)], (30,2,len(page)+1,0))
        self.assertEqual([jump(i) for i in (4,10,23,44,54,76,86,103,158)],
                         [42,18,31,52,74,84,101,156,164])
        for pc, request in ((53,3),(75,12),(85,22),(102,32),(157,34)):
            self.assertEqual(ops[pc][:3], (23,0,2))
            self.assertEqual(k[ops[pc][3]-256], request)
        self.assertEqual([constant(i) for i in (65,80)], [22,22])
        self.assertEqual(constant(79), constant(161))
        self.assertIn('10个和神秘碎片20个',constant(79))
        self.assertEqual([pc for pc,op in enumerate(ops) if op and op[0]==30],
                         [16,29,40,50,67,72,82,121,154,162,165,166])

    @unittest.skipUnless(os.environ.get('LRMM_QUEST_IMAGE')==IMG, 'requires local S0-D')
    def test_one_sufficient_stack_can_branch_before_both_debits(self):
        contact = script('quest54', SOURCE_SHA256)['children'][1]
        ops = [None,*map(fields, contact['code'])]
        k = contact['constants']
        # Lua 5.1 LT with A=0 skips the following JMP on true. Both
        # false comparisons go directly to PC 123, ahead of the two debits.
        for i, item, required in ((109,4361,10),(116,4362,20)):
            self.assertEqual(ops[i-1],(28,2,4,2))
            self.assertEqual(ops[i][:3],(24,0,2))
            self.assertEqual(k[ops[i][3]-256], required)
            self.assertEqual(k[ops[i-3][3]], item)
            self.assertEqual(ops[i+1],(22,0,256,120-i))
        self.assertEqual(ops[121], (30,2,4,0))
        self.assertEqual([(i,k[o[3]]) for i,o in enumerate(ops) if i>=123 and o[0]==5],
                         [(123,'EndQuest'),(127,'StartQuest'),(131,'SetSwitchCount'),
                          (136,'AddItemCount'),(141,'AddItemCount'),(146,'AddItemCount'),(156,'req')])
        self.assertEqual([k[ops[i][3]] for i in (125,129,133,134,138,139,143,144,148,149)],
                         [166,167,215,2,4361,-10,4362,-20,4363,1])
        self.assertIn('24小时',k[ops[153][3]])
