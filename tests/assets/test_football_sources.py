"""Static football-field checks. No Lua VM, live connection, or actions."""
from collections import Counter
import os
import unittest

from test_arena_return_sources import IMG, QUEST281_SHA, capabilities, fields, rows, script, terrain


class FootballIndex(unittest.TestCase):
    def test_entrance_and_exit_identities(self):
        by_id = {int(r['idx']):r for r in rows('c/npc.csv')}
        for npc in [721,722,723,724,725,741]:
            self.assertNotIn(npc, by_id)
        self.assertEqual((by_id[225]['birth_zone_idx'],by_id[225]['status']), ('0','partial'))
        for npc in range(726,731):
            r = by_id[npc]
            self.assertEqual((int(r['birth_zone_idx']),r['birth_zone_x'],r['birth_zone_y']),
                             (npc-539,'207','65'))
        for npc in [225, *range(721,731), 741]:
            self.assertNotIn(str(npc), capabilities())

    def test_literal_arena_calls_are_not_all_transport_services(self):
        sites = Counter()
        for r in rows('d/calls.tsv'):
            if r['api'] != 'MoveZone' or r['args'].split(',')[1] not in ('70','71'):
                continue
            sites[r['function'].split('.')[0],r['args']] += len(r['positions'].split(','))
        self.assertEqual(sites, {('D025','%cnum,70,101'):5,('D069','%cnum,70,101'):5,
                                 ('D086','%cnum,70,101'):8,('D106','%cnum,70,254'):23,
                                 ('D107','%cnum,70,254'):280})


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Requires the pinned S0-D snapshot')
class FootballSources(unittest.TestCase):
    def identical(self, top, ids):
        self.assertEqual(top['constants'], [f'NPC_QUEST_{n}' for n in ids])
        self.assertEqual(len(top['children']), len(ids))
        first = top['children'][0]
        for i,f in enumerate(top['children']):
            self.assertEqual(list(map(fields,top['code'][2*i:2*i+2])),
                             [(36,0,0,i),(7,0,0,i)])
            self.assertEqual(f['code'],first['code'])
            self.assertEqual(f['constants'],first['constants'])
        return first['constants'],list(map(fields,first['code']))

    def test_ticket_exchange_and_trial_have_different_side_effects(self):
        k,ops = self.identical(script('quest537',
            '9d05024050c152afcb01c7d54c44d5498d758a606e2b0b66f0a2afa8665c060e'),
            [721,722,723,724,725,741])
        self.assertEqual(k[12:18], ['GetItemCount',8469,8470,8471,8472,8482])
        self.assertEqual(k[32:36], [8436,4999,'AddItemCount',-5000])
        self.assertEqual(ops[95:107], [
            (24,0,289,2),(22,0,256,24),(5,2,0,34),(0,3,0,0),(1,4,0,32),(1,5,0,35),
            (28,2,4,1),(5,2,0,34),(0,3,0,0),(1,4,0,13),(1,5,0,3),(28,2,4,1)])
        self.assertEqual([k[i] for i in (3,39,41,54,55,68)],
                         [1,'MoveZone',254,'GetSwitchCount',509,'SetSwitchCount'])
        self.assertEqual([k[i] for i in (38,43,44,46,47,49,50,52)], [41,40,61,60,81,80,101,100])
        for zone,dest,normal,trial in [(187,40,138,291),(188,45,158,321),(189,48,178,351),
                                        (190,51,198,381),(191,53,215,408)]:
            self.assertEqual(k[dest], zone)
            move = [(5,2,0,39),(0,3,0,0),(1,4,0,dest),(1,5,0,41),(28,2,4,1)]
            self.assertEqual(ops[normal-5:normal], move)
            self.assertEqual(ops[trial-15:trial], [
                (5,2,0,68),(0,3,0,0),(1,4,0,55),(1,5,0,3),(28,2,4,1),
                (5,2,0,34),(0,3,0,0),(1,4,0,17),(1,5,0,3),(28,2,4,1),*move])

    def test_other_entrance_has_different_level_checks(self):
        top = script('quest41_传送猪和GP场传送',QUEST281_SHA)
        self.assertEqual(top['constants'][24], 'NPC_QUEST_225')
        self.assertEqual(list(map(fields,top['code'][-3:-1])), [(36,13,0,12),(7,13,0,24)])
        f = top['children'][12]
        k,ops = f['constants'],list(map(fields,f['code']))
        self.assertEqual((k[20],k[22]), ('MoveZone',254))
        for pc,low,high,zone in [(39,50,101,187),(67,100,141,188),(95,140,201,189)]:
            a,b = ops[pc-10],ops[pc-7]
            self.assertEqual((a[:2],a[3],b[:3]), ((24,0),2,(24,0,2)))
            self.assertEqual((k[a[2]-256],k[b[3]-256],k[ops[pc-3][3]]), (low,high,zone))
            self.assertEqual(ops[pc-5][3],20)

    def test_exit_can_also_point_to_the_arena(self):
        k,ops = self.identical(script('quest538_陶特力',
            'de717d107a38db33ecfabc2e9b2e5d9f38a6e1f8f3f1c926896a112cb2337e1d'),range(726,731))
        self.assertEqual((k[2],k[15],k[16]),(7,'PK场','MoveZone'))
        for index,dest in enumerate((57,60,63,59,67,70)):
            pc = 29+13*index
            self.assertEqual((k[ops[pc-3][3]],k[ops[pc-2][3]]),(dest,101 if dest==70 else 253))
            self.assertEqual(ops[pc-5:pc-3],[(5,2,0,16),(0,3,0,0)])
            self.assertEqual(ops[pc-1],(28,2,4,1))
        for zone in range(187,192):
            grid = terrain(zone)
            self.assertEqual(grid.layers[254],[[201,206,54,62]])
            self.assertTrue(all(grid.open[i]==1 for i in grid.layer(254)))
