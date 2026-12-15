"""D110 first-page control flow and menu boundary. Never execute the Lua."""
import os
import unittest

from test_arena_return_sources import IMG, fields, rows, script
from npc_policy import capabilities, FIELD_READS
from build_npc_assets import VERIFIED

SHA = 'f38b79554c404d9f01950c04a72fd1cf77cfd055571d462e0a2d92bce6abea7c'


class PriestGreeting(unittest.TestCase):
    def test_location_and_permissions(self):
        row, = [r for r in rows('d/npcs.tsv') if r['id']=='215']
        self.assertEqual((row['header'],row['functions'],row['name']), ('215','D110.0.1','蓝祭祀'))
        self.assertEqual((row['zone'].zfill(3),int(row['x']),int(row['y'])),FIELD_READS[215])
        self.assertEqual(capabilities()['215'],dict(open=True,choices=[]))
        self.assertEqual(VERIFIED[215]['menu_type'],51)
        self.assertEqual(VERIFIED[215]['sprite'],48)
        self.assertEqual(VERIFIED[215]['files']['data/script/N0215.sct'],
                         'fd633f30755e4727af689e6cbf3c7921324da589fd4787f6620808a4434c3aa8')
        for ext in ('ina','an'):
            path = 'data/sprite/np048.'+ext
            self.assertEqual(VERIFIED[215]['files'][path],VERIFIED[260]['files'][path])
        calls = [r for r in rows('d/calls.tsv') if r['function']=='D110.0.1']
        first = {name:min(int(pc) for r in calls if r['api']==name
                          for pc in r['positions'].split(','))
                 for name in ('StartQuest','AddSwitchCount','AddHench','SetRandom')}
        self.assertEqual(first,{'StartQuest':346,'AddSwitchCount':352,'AddHench':391,'SetRandom':396})
        q, = [r for r in rows('d/quests.tsv') if r['id']=='109']
        self.assertIn('等级30',q['title'])

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==IMG,'Requires pinned S0-D snapshot')
    def test_only_greeting_before_five_level_choices(self):
        info, = [r for r in rows('d/scripts.tsv') if r['id']=='D110']
        self.assertEqual(info['sha256'],SHA)
        top = script(info['source'].split('/')[-1][:-4], SHA)
        self.assertEqual(top['constants'],['NPC_QUEST_215'])
        self.assertEqual(list(map(fields, top['code'])),[(36,0,0,0),(7,0,0,0),(30,0,1,0)])
        f, = top['children']
        ops = [None,*map(fields,f['code'])]
        c = f['constants']
        self.assertEqual(c[:2],['req',1])
        self.assertEqual(ops[1:5],[(7,1,0,0),(5,2,0,0),(23,0,2,257),(22,0,256,14)])
        self.assertEqual(ops[5:18],[(1,i,0,k) for i,k in
                                   enumerate([2,3,4,5,6,7,8,9,10,11,12,2,13],2)])
        self.assertEqual(ops[18],(30,2,14,0))
        self.assertEqual([c[ops[i][3]] for i in range(5,18) if i!=7],
                         [6,0,2,'20级以上',3,'50级以上',4,'70级以上',5,'90级以上',6,'100级以上'])
        # The first branch checks 20. Do not infer eligibility from the journal title.
        self.assertEqual((ops[40],ops[42],ops[43],c[18],c[19]),
                         ((5,2,0,18),(28,2,2,2),(24,0,2,275),'GetHeroLv',20))
        self.assertEqual([c[i] for i in (58,64,65,66,67,68)],
                         [100,106,'StartQuest',8,'AddSwitchCount',920])
        self.assertEqual((ops[345],ops[346],ops[350],ops[352]),
                         ((12,4,4,322),(28,2,3,1),(12,4,4,324),(28,2,4,1)))
