"""Pinned S0-D pet exchange. Inspect Lua 5.1 instructions, never execute them."""
import hashlib
import os
import re
import unittest

from test_arena_return_sources import IMG, fields, rows, script
from npc_policy import SPECIAL_READS, capabilities
from scan import debug

PINS = {
    742: ('D106', '7247f51bd45445ab1d15aeaf24eb8ae5a02d50bd6f843fcd6b8fdf19daf23dc7'),
    981: ('D107', '3c88740fbeab911e5fae5753fee336571aba784bb9842373c93d69949d422f96'),
}


class PetExchange(unittest.TestCase):
    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Requires the pinned S0-D snapshot')
    def test_sky_labels_do_not_grant_a_third_exchange(self):
        index, = [r for r in rows('d/scripts.tsv') if r['id']=='D087']
        raw = debug('cat '+index['source'][5:])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '477db89f57204b5b713fbe97de1d31b540bbd8623739a0f4c72c056ccc32f1e9')
        functions = raw.decode('gb18030').split('function NPC_QUEST_')
        actors = {int(r['id']):r for r in rows('d/npcs.tsv')}
        for i,(rid,x,y,label) in enumerate(((1154,167,83,'兑换系统'),(1155,168,173,'宠物兑换A')),1):
            row = actors[rid]
            self.assertEqual((row['name'],row['zone'],int(row['x']),int(row['y']),row['functions']),
                             (label,'104',x,y,f'D087.{i}'))
            self.assertNotIn(str(rid),capabilities())
            body = functions[i]
            self.assertTrue(body.startswith(f'{rid}(cnum,reqNumber)'))
            self.assertEqual(re.findall(r'\b([A-Za-z_]\w*)\(',body),['SetRandom'])
            self.assertEqual(body.count('return '),6)
            self.assertEqual(body.count('return 1, 0, "'),6)

    def test_locations_and_effects(self):
        actors = {int(r['id']): r for r in rows('d/npcs.tsv')}
        calls = rows('d/calls.tsv')
        for rid, (source, _) in PINS.items():
            row = actors[rid]
            self.assertEqual((row['functions'], int(row['header']), row['status']),
                             (source+'.0.1', rid, 'verified'))
            self.assertEqual((row['zone'].zfill(3),int(row['x']),int(row['y'])),SPECIAL_READS[rid])
            self.assertEqual(capabilities()[str(rid)], dict(open=True,choices=[]))
            effects = [r for r in calls if r['function']==row['functions']
                       and r['api'] in ('AddHench','AddMoney','MoveZone')]
            self.assertEqual({r['api'] for r in effects}, {'AddHench','AddMoney','MoveZone'})
            self.assertEqual(min(int(r['positions'].split(',')[0]) for r in effects),
                             304 if rid==742 else 632)

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == IMG, 'Requires the pinned S0-D snapshot')
    def test_greeting_returns_before_any_exchange(self):
        sources = {r['id']:r for r in rows('d/scripts.tsv')}
        for rid, (source,digest) in PINS.items():
            with self.subTest(resource=rid):
                self.assertEqual(sources[source]['sha256'],digest)
                top = script(sources[source]['source'].split('/')[-1][:-4],digest)
                self.assertEqual(top['constants'],[f'NPC_QUEST_{rid}'])
                self.assertEqual(list(map(fields, top['code'])),[(36,0,0,0),(7,0,0,0),(30,0,1,0)])
                f, = top['children']
                constants = f['constants']
                high,low,reg = (240,250,38) if rid==742 else (530,540,86)
                ops = [None,*map(fields,f['code'][:low])]  # one-based PC

                def value(pc):
                    _,_,b,c = ops[pc]
                    return constants[512*b+c]

                def locations(op):
                    return [i for i in range(1,low+1) if ops[i][0]==op]

                # Closure definitions are not calls. All calls here read the hero.
                self.assertEqual(locations(29),[])
                self.assertEqual(locations(28),[4,8,12,16,218 if rid==742 else 507])
                self.assertEqual([value(i) for i in locations(5)],
                                 ['GetHeroName','GetHeroType','GetMoney','GetHeroLv','GetHeroLv','Lv'])
                self.assertEqual([value(i) for i in locations(7)],['money','Lv','Penqian','JzPenqian'])
                self.assertEqual(locations(30),[high,low])
                self.assertEqual(locations(22),[215 if rid==742 else 504,high-20,high+1])
                # Request 1, then 149 < GetHeroLv. D107 loads large constants into registers.
                if rid==742:
                    self.assertEqual(ops[214],(23,0,3,394))
                    self.assertEqual(ops[219],(24,0,395,38))
                    self.assertEqual(constants[138:140],[1,149])
                else:
                    self.assertEqual(ops[502:504],[(1,86,0,330),(23,0,3,86)])
                    self.assertEqual(ops[508:510],[(1,87,0,331),(24,0,87,86)])
                    self.assertEqual(constants[330:332],[1,149])
                self.assertEqual(ops[high-20],(22,0,256,20))  # jump to high+2
                self.assertEqual(ops[high],(30,reg,20,0))
                self.assertEqual([value(i) for i in range(high-19,high-17)],[9,0])
                self.assertEqual([value(i) for i in range(high-16,high,2)],
                    [2,3,4,5,6,7,9,8] if rid==742 else [1000,1002,1003,1001,1004,1005,1006,1007])
                self.assertEqual([value(low-8),value(low-7)],[1,0])
                self.assertIn('原级宠物兑换' if rid==742 else '宠物升降兑换',value(low-6))
                self.assertIn('150级以上',value(low-2))
                self.assertEqual(ops[low],(30,reg,4,0))
