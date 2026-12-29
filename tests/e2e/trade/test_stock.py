"""Offline checks for the S7-D rabbit hunt and exact vault transfers."""
from copy import deepcopy
import unittest

from tests.e2e.trade import stock


def transfer():
    item = dict(id='red', kind=4367, qty=2, slot=4, name='一般药水')
    bound = dict(id='starter', kind=8344, qty=10, slot=0, bound=True)
    game = dict(version=20, auto=True, bag=[bound, item], grants={}, pets=dict(list=[]),
                economy=dict(vault=[], bank='0', bound_gold=1000, bound_bank=0, gear={}, medicine_ready={}))
    before = dict(game=game, player=dict(gold='1028'))
    after = deepcopy(before)
    after['game']['version'] += 1
    after['game']['bag'].pop()
    after['game']['economy']['vault'] = [dict(id='red', kind=4367, qty=2, slot=0)]
    request = dict(action='deposit', target='red', amount=2, request_id='order', asset_version=20,
                   contact_revision=2, npc='84', quote='valid')
    return before, after, item, request, dict(request_id='order', version=21)


def evidence(has_drops=True):
    ids = ['1', '2', '3']
    moves = [stock.deposited(*transfer())] if has_drops else []
    items = []
    if has_drops:
        one = dict(id='red', kind=4367, qty=1, slot=4, place='bag')
        two = dict(one, qty=2)
        stored = dict(two, slot=0, place='vault')
        items = [dict(item_id='red', version=v, prior=x, current_state=y)
                 for v, x, y in ((11, None, one), (12, one, two), (21, two, stored))]
    pets = [dict(pet_id='rabbit', version=13, prior=None, current_state=dict(kind=85))]
    rows = {key: dict(kills=n, picks=0, state=dict(vault=[])) for key, n in zip(ids, (2, 2, 0))}
    rows['1'].update(picks=3 if moves else 1, items=items, pets=pets, gp=[],
                     state=dict(vault=[m['item'] for m in moves]))
    deaths = [dict(id=i, killer=k, shares=[dict(members=[k], species=s)], drops=[], picks=0)
              for i, (k, s) in enumerate([('1', 85), ('1', 85), ('2', 149), ('2', 201)])]
    for index, kind, version in [(0, 4367, 11), (1, 4367, 12), (1, 100085, 13)]:
        if kind == 4367 and not has_drops:
            continue
        deaths[index]['picks'] += 1
        deaths[index]['drops'].append(dict(id=str(version), kind=kind, qty=1, zone='003', owner='1',
            picked_by='1', picked_kind=kind, picked_qty=1, picked_kill=index, picked_version=version,
            on_ground=False, picked_at=5, expires=6))
    deaths[2]['drops'].append(dict(id='b', kind=4375, qty=1, owner='2', zone='003', picked_by=None))
    return ids, dict(kills=2, stored=moves), ['rabbit'], rows, deaths


class RabbitStock(unittest.TestCase):
    def test_only_new_free_stacks_move(self):
        before, _, item, *_ = transfer()
        game = before['game']
        self.assertEqual(stock.wild_stacks(game, 2, auto=True), [item])
        for kind in (8344, 8345, 431, 4368):
            item['kind'] = kind
            with self.assertRaises(AssertionError):
                stock.wild_stacks(game, 2, auto=True)
        item['kind'] = 4375
        game['auto'] = False
        with self.assertRaises(AssertionError):
            stock.wild_stacks(game, 2, auto=False)

    def test_deposit_requires_exact_uncharged_move(self):
        self.assertEqual(stock.deposited(*transfer())['version'], 21)
        for mutate in (
            lambda x: x[1]['player'].update(gold='1027'),
            lambda x: x[1]['game']['economy'].update(bound_gold=999),
            lambda x: x[1]['game']['bag'][0].update(qty=9),
            lambda x: x[1]['game']['economy']['vault'][0].update(qty=1),
            lambda x: x[1]['game']['economy']['vault'][0].update(id='replacement'),
            lambda x: x[3].update(target='starter'),
            lambda x: x[4].update(version=22),
        ):
            args = transfer()
            mutate(args)
            with self.assertRaises(AssertionError):
                stock.deposited(*args)

    def test_no_extra_drop_and_repeated_pickups_both_reconcile(self):
        stock.verify_stock(*evidence(False))
        stock.verify_stock(*evidence())

    def test_drop_or_asset_mismatch_cannot_pass(self):
        for mutate in (
            lambda rows, deaths: deaths[0]['drops'][0].update(picked_by='2'),
            lambda rows, deaths: deaths[1]['drops'][0].update(picked_version=11),
            lambda rows, deaths: deaths[1]['drops'][0].update(picked_at=6),
            lambda rows, deaths: deaths[2]['drops'][0].update(picked_by='2'),
            lambda rows, deaths: rows['1']['items'][-1].update(version=19),
            lambda rows, deaths: rows['1']['items'][0]['current_state'].update(qty=2),
            lambda rows, deaths: rows['1']['gp'].append(dict(version=21)),
            lambda rows, deaths: rows['1']['pets'][0].update(version=15),
        ):
            args = evidence()
            mutate(*args[-2:])
            with self.assertRaises(AssertionError):
                stock.verify_stock(*args)
