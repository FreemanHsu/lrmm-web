"""Synthetic checks only. No browser, account, database or HTTP connection."""
import ast
from copy import deepcopy
from pathlib import Path
import unittest

from . import run
from .contracts import ROOT, contracts, controls


class Boundaries(unittest.TestCase):
    def test_server_contracts(self):
        sources = contracts(head=True)
        self.assertEqual(len(sources), 12)
        with self.assertRaises(AssertionError):
            contracts()  # the historical route allowlist rejects /api/npc
        self.assertTrue(all(k.startswith('server/internal/') and len(v)==64 for k,v in sources.items()))

    def test_controls(self):
        controls(['创建角色', '返回选角', '查看位置', '取消行程', '公告', '取消移动', '新手宠物已领',
                  '穿腰带', '卸腰带', '购买', '出售', '任务簿', '交付任务', '申请加入', '普通攻击'])
        for name in ('删除角色','合服改名','PK','pvp','攻击玩家','申请攻城同盟','公会仓库',
                     'marketplace','摆摊','出售宠物','装备槽扩充','宠物共鸣','quest-cancel','放弃任务'):
            with self.subTest(name=name), self.assertRaises(AssertionError):
                controls(['创建角色', name])

    def test_relogin(self):
        player = dict(id='hero', gold='860', map='057', cell=[91,110])
        pet = dict(id='p',gear=dict(id='b',kind=1330))
        game = dict(pets=dict(list=[pet]),bag=[],quests=dict(states={'401':1}),version=9)
        s = dict(ready=True, world=dict(player=player,game=game),receipts=[dict(request_id='r')])
        def check(value):
            return run.confirmed(value, 'hero','p','b','r')
        self.assertEqual(check(s),9)
        for edit in (lambda d: d['receipts'].clear(),
                     lambda d: d['receipts'].append(dict(request_id='r')),
                     lambda d: d['world']['player'].update(gold='820'),
                     lambda d: d['world']['game']['bag'].append(dict(kind=1330)),
                     lambda d: d['world']['game']['quests']['states'].update({'401':0}),
                     lambda d: d['world']['game']['pets']['list'][0]['gear'].update(id='other')):
            broken = deepcopy(s)
            edit(broken)
            with self.assertRaises(AssertionError):
                check(broken)

    def test_ordinary_commands(self):
        self.assertEqual(run.API,'http://[::1]:18974/api/')
        tree = ast.parse(Path(run.__file__).read_text())
        for node in ast.walk(tree):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                self.assertNotIn(node.func.attr, {'post','fetch','dispatch_event','query','execute','fulfill'})
                self.assertNotIn('force', [k.arg for k in node.keywords])
        self.assertEqual(run.VIEWS,{1280:720,1366:768,1440:900,1920:1080})

    def test_travel_contract(self):
        src = (ROOT/'web/src/gameplay/adventure.js').read_text()
        cancel = src.split(' cancelTravel(){',1)[1].split(' depart(){',1)[0]
        self.assertIn("this.to.value=''",cancel)
        self.assertIn('if(this.game.net.gameOp?.id)return',cancel)
        self.assertNotIn('.game(',cancel)
        self.assertIn("button('travel-cancel','取消行程'",src)
        self.assertIn("new Option('请选择目的地','')",src)
        self.assertIn("const contact=this.game.npcs.authorized('travel','travel');",src)
        self.assertIn("el('travel-submit').disabled=busy||!contact||!travel?.near||!this.to.value",src)
        depart = src.split(' depart(){',1)[1].split(' submit(){',1)[0]
        self.assertIn('if(this.game.net.gameOp?.id)return',depart)
        guard = "if(!this.game.npcs.authorized('travel','travel')||!station?.near||!station.destinations?.some(d=>d.map===target))return"
        self.assertIn(guard, depart)
        self.assertLess(depart.index(guard), depart.index("this.game.net.game('travel',"))


if __name__ == '__main__':
    unittest.main()
