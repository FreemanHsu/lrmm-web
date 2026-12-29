"""Small deterministic counterexamples for the six-city browser accounting."""
import unittest

from tests.e2e.town import rounds_audit as audit


class CircuitTests(unittest.TestCase):
    def test_every_buy_page_once_even_for_catalog_or_denial(self):
        grids, outcomes = [], []
        for city, shops in audit.SHOPS.items():
            for i, (slots, quoted) in shops.items():
                grids.append(dict(action='grid', npc=f'merchant:{i}', length=slots,
                                  paid=quoted, local=audit.LOCAL.get(i, 0)))
                outcomes.append(dict(action='counter outcome', **audit.outcome(i)))
        audit.verify_shelves(grids + outcomes)
        self.assertEqual(len(grids), 28)
        self.assertEqual(sum(v[2]*v[3] for v in audit.BUY.values()), 678)
        self.assertEqual(sum(audit.SELL[k] for k in audit.RESALE.values()), 92)
        for bad in (grids[:-1], [grids[1], *grids[1:]], [dict(grids[0], paid=2), *grids[1:]]):
            with self.assertRaises(AssertionError):
                audit.verify_shelves(bad + outcomes)
        with self.assertRaises(AssertionError):
            audit.verify_shelves(grids + [dict(outcomes[0], decision='paid'), *outcomes[1:]])

    def test_exact_original_slot_despite_a_duplicate_kind(self):
        # Both #58 slots 12 and 41 carry 4366 at 7 GP. Only 41 was selected.
        order = dict(operation='buy', version=9, npc='merchant:58', speaker='merchant:58',
                     total=84, lines=[dict(slot=41, kind=4366, price='7', qty=12)])
        new = dict(id='p', slot=6, place='bag', kind=4366, bound=True, qty=12)
        movement = dict(version=9, item_id='p', prior=None, current_state=new)
        payment = dict(version=9, reason='buy', bank_delta=0, balance_before=500,
                       balance_after=416, delta=-84, bound_before=500, bound_after=416)
        row = dict(gp=[payment], items=[movement])
        self.assertEqual(audit.market_row(row, order, 58), -84)
        for line in (dict(slot=12), dict(qty=11), dict(kind=4368), dict(price='8')):
            with self.assertRaises(AssertionError):
                audit.market_row(row, dict(order, lines=[dict(order['lines'][0], **line)]), 58)
        for bad in (dict(gp=[dict(payment, bound_after=417)]),
                    dict(items=[dict(movement, current_state=dict(new, qty=11))]),
                    dict(items=[movement, movement])):
            with self.assertRaises((AssertionError, ValueError)):
                audit.market_row(dict(row, **bad), order, 58)

    def test_sell_uses_same_instance_and_bound_wallet(self):
        order = dict(operation='sell', version=11, npc='merchant:53', speaker='merchant:53',
                     total=1, lines=[dict(id='p', slot=6, kind=4366, price='1', qty=1)])
        old = dict(id='p', slot=6, place='bag', kind=4366, bound=True, qty=3)
        movement = dict(version=11, item_id='p', prior=old, current_state=dict(old, qty=2))
        payment = dict(version=11, reason='sell', bank_delta=0, balance_before=500,
                       balance_after=501, delta=1, bound_before=500, bound_after=501)
        row = dict(gp=[payment], items=[movement])
        self.assertEqual(audit.market_row(row, order, 53), 1)
        for change in (dict(item_id='other'), dict(prior=dict(old, bound=False)),
                       dict(current_state=None), dict(current_state=dict(old, qty=2, id='new'))):
            with self.assertRaises(AssertionError):
                audit.market_row(dict(row, items=[dict(movement, **change)]), order, 53)
        with self.assertRaises(AssertionError):
            audit.market_row(dict(row, gp=[dict(payment, bound_after=500)]), order, 53)

    def test_stale_seller_even_at_same_stand(self):
        desk = dict(action='desk', cid='1', target='merchant:12', branch='sell', near=True, revision=2)
        op = dict(action='write', operation='sell', cid='1', speaker='merchant:12', revision=2,
                  npc='merchant:12', version=12, result='done')
        row = dict(id='1', operations=[[12, 'done']])
        self.assertEqual(audit.service_orders([desk, op], row), [op])
        for bad in (dict(near=False), dict(branch='buy'), dict(target='merchant:30'),
                    dict(revision=1), dict(cid='2')):
            with self.assertRaises(AssertionError):
                audit.service_orders([dict(desk, **bad), op], row)
        end = dict(action='ended', cid='1', seq=3, revision=2)
        for extra in (end, op, dict(desk, revision=3, target='merchant:30')):
            with self.assertRaises(AssertionError):
                audit.service_orders([desk, extra, op], row)

    def test_saved_home_is_distinct_from_arrival_station(self):
        used, orders, entries = [], [], []
        for version, (op, target, src, dst, cell) in enumerate(audit.TRANSIT, 1):
            orders.append(dict(operation=op, speaker=target, version=version, destination=dst))
            entries.append(dict(version=version, origin=src, destination=dst, reason=op,
                                cell_x=cell[0], cell_y=cell[1], xp=0, prior={}, current_state={}))
        for j, (who, z) in enumerate(audit.HOME_ORDER):
            v = 20+j*3
            orders.append(dict(operation='set_home', version=v, speaker=f'home:{who}', destination=z))
            used.append(dict(action='consumed', kind=8593, item='scroll', prior=99-j, version=v+1))
            used.append(dict(action='home reached', by=who, version=v+1, where=audit.HOMES[z], home=audit.HOMES[z]))
            if j == 2:
                used.append(dict(action='consumed', kind=431, prior=1, item='town', version=v+2))
        row = dict(state={'home':'060'}, map='060', cell=[87, 127], entry_layer=254, adventure=entries)
        audit.verify_transit(row, orders, used)
        changed = [dict(entries[0], cell_y=112), *entries[1:]]
        for mutation in (dict(adventure=changed), dict(state={'home':'057'}), dict(entry_layer=253)):
            with self.assertRaises(AssertionError):
                audit.verify_transit(dict(row, **mutation), orders, used)
        with self.assertRaises(AssertionError):
            audit.verify_transit(row, orders, [dict(used[0], item='fake'), *used[1:]])
