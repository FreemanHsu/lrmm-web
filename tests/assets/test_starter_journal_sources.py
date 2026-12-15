"""Check the starter exit script and the separate saved quest completion count."""
import os
import unittest

from original_program import code
from test_arena_return_sources import IMG, fields, rows, script


class StarterJournal(unittest.TestCase):
    def test_current_quest_index_and_items(self):
        quests = {int(r['id']): r for r in rows('d/quests.tsv')}
        items = {r['idx']: r['name'] for r in rows('c/item.csv')}
        self.assertEqual((items['259'], items['8423']), ('新手皮甲', '变异猪的獠牙'))
        for quest, pc in [(161, 22), (162, 26), (163, 30)]:
            row = quests[quest]
            self.assertEqual((row['status'], row['start'], row['end']),
                             ('partial', '', f'D065.0.1@{pc}'))
        npc, = [r for r in rows('d/npcs.tsv') if r['id'] == '383']
        self.assertEqual((npc['functions'], npc['zone']), ('D065.0.1', '130'))

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Requires original S0-D scripts')
    def test_three_end_calls_then_debit_no_kill_test(self):
        digest = '0c7798617daed15bc46063c96d64b811096370b86390b1ff9eb41986b68bb33b'
        info, = [r for r in rows('d/scripts.tsv') if r['id'] == 'D065']
        self.assertEqual(info['sha256'], digest)
        root = script(info['source'].split('/')[-1][:-4], digest)
        self.assertEqual(root['constants'], ['NPC_QUEST_383'])
        function, = root['children']
        k, ops = function['constants'], [None, *map(fields, function['code'])]
        self.assertEqual((k[2], k[4]), ('req', 2))
        self.assertEqual(ops[16:19], [(5, 2, 0, 2), (23, 0, 2, 260), (22, 0, 256, 120)])
        self.assertEqual(k[8:15], ['EndQuest', 161, 162, 163, 'AddItemCount', 8423, -999])
        for index, pc in enumerate((19, 23, 27)):
            self.assertEqual(ops[pc:pc+4], [(5, 2, 0, 8), (0, 3, 0, 0),
                                           (1, 4, 0, index+9), (28, 2, 3, 1)])
        self.assertEqual(ops[31:36], [(5, 2, 0, 12), (0, 3, 0, 0), (1, 4, 0, 13),
                                     (1, 5, 0, 14), (28, 2, 4, 1)])

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Requires original S0-B zone')
    def test_end_count_increases_on_endquest_and_is_not_sent_as_progress(self):
        zone = code('zs1')
        insert, = [r for r in rows('b/sql.tsv') if r['program'] == 'zs1'
                   and r['logical'] == 'gamedata.u_QuestLog' and r['verb'] == 'INSERT']
        self.assertEqual(insert['file_offset'], '0xe26e4')
        self.assertEqual(insert['field_tokens'].split(',')[-3:], ['start_time','end_time','end_count'])
        self.assertIn('MakeUQuestLogQuery(', zone[0x808314d])
        self.assertIn('CQuest::EndQuest(', zone[0x809ca08])
        self.assertIn('SendQuestLogRefreshPacket(', zone[0x8072c46])
        for pc, op in {
            0x806a109:'movzwl 0xc(%edx), %eax', 0x806a10d:'movl %eax, 0x20(%esp)',
            0x806a12a:'movl $0x812a6e4, 0x4(%esp)',
            0x8072bf7:'cmpb $0x1, 0x16(%edx)', 0x8072bfb:'je 0x8072c10',
            0x8072c10:'leal 0x14(%edx), %esi', 0x8072c13:'movb $0x2, 0x2(%esi)',
            0x8072c26:'movzwl 0xc(%esi), %eax', 0x8072c2a:'cmpw $0xfde7, %ax',
            0x8072c2e:'ja 0x8072c37', 0x8072c30:'addl $0x1, %eax',
            0x8072c33:'movw %ax, 0xc(%esi)',
        }.items():
            self.assertEqual(zone[pc].split(' <')[0].split(' #')[0], op, hex(pc))
        self.assertIn('$0x3,', zone[0x8072061])
