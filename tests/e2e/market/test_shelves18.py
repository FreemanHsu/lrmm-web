"""Exercise stage-specific shelf, order and storage checks without a server."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tests.e2e.market import shelves18 as shelves


def released():
    return dict(shelves=shelves.lines(shelves.COMMON),
                regional={zone: shelves.lines(rows, 62) for zone, rows in shelves.REGIONAL.items()})


def checked(market):
    with patch.object(Path, 'read_text', return_value=json.dumps(dict(catalog=dict(market=market)))):
        return shelves.publication('v010.json')


def order(bound):
    old = [dict(id='red', slot=1, kind=8344, qty=9, bound=True),
           dict(id='blue', slot=2, kind=8345, qty=10, bound=True),
           dict(id='drop', slot=4, kind=4368, qty=1)]
    game = dict(bag=old, auto=True, grants={}, version=30,
                economy=dict(vault=[], bound_gold=1000, bound_bank=0, bank='0', gear={}, medicine_ready={}))
    before = dict(game=game, player=dict(gold='1124' if bound else '1125'))
    after = deepcopy(before)
    after['game']['version'] += 1
    after['player']['gold'] = '999' if bound else '1000'
    if bound:
        after['game']['economy']['bound_gold'] = 875
        for v in after['game']['bag'][:2]:
            v['qty'] += 3
    else:
        after['game']['bag'].extend([dict(id='hp', slot=0, kind=8344, qty=3),
                                     dict(id='mp', slot=3, kind=8345, qty=3)])
    request = dict(action='buy', price='125', npc='57', quote='shop', contact_revision=5, asset_version=30,
                   request_id='order', lines=[dict(slot=0, qty=2, price='20'), dict(slot=1, qty=3, price='20'),
                                              dict(slot=3, qty=1, price='25')])
    return before, after, request, dict(request_id='order', version=31, replayed=True)


def move(whole, withdraw):
    _, bought, _, _ = order(not whole)
    before = deepcopy(bought)
    after = deepcopy(before)
    bag = after['game']['bag']
    if whole:
        item = bag.pop(3)
        stored = dict(item)
    else:
        item = bag[0]
        item['qty'] -= 3
        stored = dict(item, id='split', slot=0, qty=3)
    after['game']['economy']['vault'].append(stored)
    after['game']['version'] = 32
    if withdraw:
        before = deepcopy(after)
        stored['qty'] -= 1
        if whole:
            bag.append(dict(stored, id='taken', qty=1))
        else:
            item['qty'] += 1
        after['game']['version'] = 33
    request = dict(action='withdraw' if withdraw else 'deposit', target=stored['id'] if withdraw else item['id'],
                   amount=1 if withdraw else 3, request_id='move', quote='vault', npc='84',
                   asset_version=before['game']['version'], contact_revision=6)
    return before, after, request, dict(request_id='move', version=after['game']['version'])


class Shelves(unittest.TestCase):
    def test_all_five_regional_lists_start_after_the_legacy_shelf(self):
        market = released()
        self.assertEqual(checked(market), {'057': 17, '059': 4, '060': 4, '063': 4, '111': 3})
        for zone, additions in market['regional'].items():
            lines = market['shelves'] + additions
            offer = dict(map=zone, lines=lines, quote='reviewed', near=True)
            controls = [dict(v, maximum=1 if 806 <= v['kind'] <= 808 else 999) for v in lines]
            shelves.counter(zone, offer, controls)
            controls[-1]['price'] = '0'
            with self.assertRaises(AssertionError):
                shelves.counter(zone, offer, controls)

    def test_refuse_slot_price_and_location_drift(self):
        for mutate in (
            lambda m: m['shelves'][3].update(price='20'),
            lambda m: m['shelves'][12].update(kind=8370),
            lambda m: m['regional']['111'][0].update(slot=76),
            lambda m: m['regional']['060'].append(m['regional']['057'][4]),
            lambda m: m['regional']['059'].pop(),
            lambda m: m['regional'].pop('063'),
            lambda m: m['regional'].update({'067': []}),
        ):
            m = released()
            mutate(m)
            with self.assertRaises(AssertionError):
                checked(m)

    def test_exact_funding_boundary_and_duplicate_price(self):
        for bound in (True, False):
            self.assertIs(shelves.purchase(*order(bound)), bound)
        for mutate in (
            lambda a: a[1]['game']['bag'][2].update(qty=4),
            lambda a: a[1]['game']['bag'][3].update(bound=True),
            lambda a: a[1]['game']['bag'][3].update(slot=4),
            lambda a: a[2]['lines'][2].update(slot=0),
            lambda a: a[2]['lines'][0].update(price='25'),
            lambda a: a[2].update(price='124'),
            lambda a: a[3].update(replayed=False),
        ):
            args = order(False)
            mutate(args)
            with self.assertRaises(AssertionError):
                shelves.purchase(*args)

    def test_storage_move_preserves_source_binding_and_identity(self):
        for whole in (True, False):
            for withdraw in (True, False):
                args = move(whole, withdraw)
                shelves.storage(*args, withdraw=withdraw)
                args[1]['game']['economy']['vault'][0]['qty'] += 1
                with self.assertRaises(AssertionError):
                    shelves.storage(*args, withdraw=withdraw)
        args = move(True, False)
        args[1]['game']['economy']['vault'][0]['id'] = 'different'
        with self.assertRaises(AssertionError):
            shelves.storage(*args, withdraw=False)
