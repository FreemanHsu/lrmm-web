"""Only static files, pure synthetic request sequences and screen fixtures."""
import re
import unittest

from .catalog import COUNTS, SCREENS, PATTERNS, rows, observe
from .main import Fence, GAME, contracts, SCAN


class ScopeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = {r['id']:r for r in rows()}

    def test_mapping(self):
        self.assertEqual(len(self.items), sum(COUNTS.values()))
        self.assertEqual(len(PATTERNS),75)
        self.assertEqual({k for k,r in self.items.items() if r['policy']=='取消'}, {'I70','L02','W25'})
        self.assertEqual({s for row in self.items.values() for s in row['screens']},set(SCREENS))
        self.assertIn('pet',self.items['K14']['screens'])
        self.assertIn('memberAgain',self.items['I89']['screens'])
        self.assertTrue(contracts(head=True))
        for row in self.items.values():
            self.assertTrue(row['static_scope'] and row['check'])
            self.assertFalse(re.search(row['pattern'], ''))

    def test_detect_entry_hints_without_verdict(self):
        snap = dict(controls=[dict(id='',action='',label='公会仓库',state=s)
                              for s in ['enabled','hidden','disabled']],
                    lines=['公会仓库暂不开放','启用公会仓库','创建公会'],hints=[0])
        snaps = dict.fromkeys(SCREENS,snap)
        observed = observe(self.items['I89'],snaps)
        for item in observed['observations']:
            self.assertEqual(item['matches'],dict(enabled=[0],hidden=[1],disabled=[2]))
            self.assertEqual(item['hints'],[0])
            self.assertEqual(item['copy'],[0,1])
        for row in self.items.values():
            self.assertNotIn('verdict',observe(row,snaps))
        self.assertNotIn('.value',SCAN)
        self.assertNotIn('innerHTML',SCAN)

    def test_fence(self):
        for key in 'AB':
            f = Fence(key)
            self.assertTrue(f.permit('login',{}))
            self.assertFalse(f.permit('login',{}))
            self.assertTrue(f.permit('characters/templates',{}))
            self.assertTrue(f.permit('characters/create',{}))
            self.assertFalse(f.permit('characters/select',{'character_id':'other'}))
            f.expected['characters/select'] = {'character_id':key}
            self.assertTrue(f.permit('characters/select',{'character_id':key}))
            for path in ('social','game','guild','party','trade','move','characters/cancel','guild/create'):
                self.assertFalse(f.permit(path,{'action':'disband'}))
            self.assertTrue(f.permit('social/view',{}))
            if key == 'A':
                self.assertFalse(f.permit('game',dict(action='grant',target='other')))
                for action in GAME[:-1]:
                    op,target = action.split(':')
                    self.assertTrue(f.permit('game',dict(action=op,target=target)))
                f.expected['game/pet_team'] = {'target':'pet'}
                self.assertFalse(f.permit('game',dict(action='pet_team',target='stale')))
                self.assertTrue(f.permit('game',dict(action='pet_team',target='pet')))
                self.assertTrue(f.permit('guild',dict(action='create')))
                f.expected['guild/approve'] = {'target':'B','key':'ours'}
                self.assertFalse(f.permit('guild',dict(action='approve',target='C',key='ours')))
                self.assertTrue(f.permit('guild',dict(action='approve',target='B',key='ours')))
                self.assertTrue(f.permit('party',dict(action='create')))
                f.expected['party/invite'] = {'target':'B'}
                self.assertTrue(f.permit('party',dict(action='invite',target='B')))
            else:
                f.expected['guild/apply'] = {'key':'ours'}
                self.assertFalse(f.permit('guild',dict(action='apply',key='other')))
                self.assertTrue(f.permit('guild',dict(action='apply',key='ours')))
                f.expected['party/accept'] = {'key':'ours'}
                self.assertTrue(f.permit('party',dict(action='accept',key='ours')))
            for action in ('logout','login','characters/select','logout'):
                self.assertTrue(f.permit(action,{'character_id':key}))
            self.assertFalse(f.queue)
            self.assertFalse(f.permit('logout',{}))
