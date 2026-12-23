"""Offline regression of party accounting. No server or browser launch."""
from copy import deepcopy
from pathlib import Path
import unittest

from server.acceptance.client11.party.main import (
    ROOT, verify_departure, check_deal, check_public, guard, shards, wallet,
)


def snapshot():
    w = dict(player=dict(id='1', gold='1018', experience='20', cell=[91, 110]),
             game=dict(version=11, bag=[dict(kind=376, qty=2)], grants={'quest:401': True},
                       quests={'states': {'401': 2}}, points=3, economy=dict(bound_gold=1000, gear={}),
                       pets=dict(list=[dict(id='pet', level=2)], pity={})), entities={})
    return dict(world=w, receipts=[])


class Accounting(unittest.TestCase):
    def setUp(self):
        self.before = snapshot()
        self.after = deepcopy(self.before)
        self.after['world']['player']['gold'] = '1016'
        self.after['world']['game']['version'] = 12
        self.after['receipts'] = [dict(result='交易完成 abc', request_id='op', version=12, character_id='1')]

    def check(self):
        check_deal(self.before, self.after, -2, 'op', 'abc')

    def test_dynamic_departure(self):
        trace = dict(same=True,closed=False,states=[True,False])
        verify_departure('A',trace)
        verify_departure('C',dict(trace,states=[False]))
        for key, changes in [('B',dict(closed=True)), ('A',dict(same=False)),
                             ('A',dict(states=[False])), ('C',dict(states=[False,True,False]))]:
            with self.assertRaises(AssertionError):
                verify_departure(key,dict(trace,**changes))

    def test_good(self):
        self.check()
        self.assertEqual(self.before, snapshot())
        self.assertEqual(wallet(dict(hero={'gold': '1018'}, bound=1000)), 18)
        self.assertEqual(shards(self.before['world']['game']), 2)

    def test_wrong_receipt(self):
        for field in ('request_id', 'character_id', 'version', 'result'):
            with self.subTest(field=field):
                row = self.after['receipts'][0]
                old = row[field]
                row[field] = 'wrong'
                with self.assertRaises((AssertionError, ValueError)):
                    self.check()
                row[field] = old

    def test_double(self):
        self.after['receipts'] *= 2
        with self.assertRaises(ValueError):
            self.check()

    def test_asset_changes(self):
        g = self.after['world']['game']
        for data, field in ((g, 'version'), (g['quests'], 'states'), (g, 'bag'), (g, 'grants'),
                            (g['pets'], 'list'), (g['economy'], 'bound_gold'),
                            (self.after['world']['player'], 'cell')):
            with self.subTest(field=field):
                old = data[field]
                data[field] = None
                with self.assertRaises(AssertionError):
                    self.check()
                data[field] = old

    def test_observer(self):
        check_public(self.after)
        self.after['receipts'][0]['character_id'] = '2'
        with self.assertRaises(AssertionError):
            check_public(self.after)
        self.after['receipts'] = []
        self.after['world']['entities']['2'] = dict(gold=300)
        with self.assertRaises(AssertionError):
            check_public(self.after)

    def test_root_and_archive_rejected_before_file_access(self):
        for other in (ROOT, Path('/Users/jun/Repos/lrmm-web/var/merged-20261217/main-package'),
                      Path('/Users/jun/Documents/lrmm/c11lab/other')):
            with self.assertRaises(AssertionError):
                guard(other, '')


if __name__ == '__main__':
    unittest.main()
