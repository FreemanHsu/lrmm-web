"""Pure negative samples. No Playwright, server, environment or stored characters."""
import unittest

from tests.e2e.town import checks


def buy():
    desk = dict(action='desk', cid='1', target='merchant:90', branch='buy', revision=40, near=True)
    line = dict(slot=5, kind=4368, price='35', qty=1)
    order = dict(action='write', cid='1', operation='buy', speaker=desk['target'], npc=desk['target'],
                 revision=40, version=12, lines=[line], total=35, result='购买')
    paid = dict(version=12, reason='buy', balance_before=1000, bound_before=1000,
                delta=-35, bank_delta=0, bound_after=965)
    gained = dict(id='p', place='bag', kind=4368, qty=1, slot=7, bound=True)
    item = dict(item_id='p', prior=None, current_state=gained, version=12)
    row = dict(operations=[[12, '购买']], gp=[paid], items=[item], pets=[])
    return [desk, order], {'1': row, '2': dict(operations=[])}


class TownReceiptChecks(unittest.TestCase):
    def test_contact_owner_revision_branch_and_exit(self):
        events, ledger = buy()
        desk, order = events
        check = checks.verify_contacts
        self.assertEqual(check([desk, dict(desk, cid='2', revision=41), order], ledger), {'buy': 1})
        for change in [dict(branch='sell'), dict(target='shop'), dict(revision=41), dict(near=False)]:
            with self.subTest(change=change), self.assertRaises(AssertionError):
                check([dict(desk, **change), order], ledger)
        for extra in [dict(action='ended', cid='1'), order]:
            with self.assertRaises((AssertionError, KeyError)):
                check([desk, extra, order], ledger)

    def test_guide_is_not_a_station_or_home(self):
        route = [('journey', '057', '111', 131, 114), ('travel', '111', '057', 91, 110),
                 ('travel', '057', '091', 135, 130), ('travel', '091', '238', 93, 99)]
        trips = [dict(operation=op, destination=dst, version=i)
                 for i, (op, src, dst, x, y) in enumerate(route, 3)]
        rows = [dict(reason=op, origin=src, destination=dst, version=i, cell_x=x, cell_y=y,
                     prior={}, current_state={}, xp='0') for i, (op, src, dst, x, y) in enumerate(route, 3)]
        ledger = dict(gp=[dict(version=5, delta=-40)], items=[], pets=[], adventure=rows)
        checks.verify_route(ledger, trips, 'snow')
        for change in [dict(reason='set_home'), dict(reason='travel'), dict(cell_y=112),
                       dict(origin='091'), dict(version=4), dict(xp=1), dict(current_state={'a': 1})]:
            bad = [dict(rows[0], **change), *rows[1:]]
            with self.subTest(change=change), self.assertRaises(AssertionError):
                checks.verify_route(dict(ledger, adventure=bad), trips, 'snow')
        for change in [dict(gp=[]), dict(gp=ledger['gp'] + [dict(version=3, delta=-40)]),
                       dict(adventure=rows[1:]), dict(adventure=rows + [rows[0]]),
                       dict(items=[dict(version=3)]), dict(pets=[dict(version=3)])]:
            with self.subTest(change=change), self.assertRaises(AssertionError):
                checks.verify_route(dict(ledger, **change), trips, 'snow')

    def test_same_coin_different_shop_and_kind(self):
        self.assertEqual(checks.price('58', 5, 1330), checks.price('merchant:58', 5, 808))
        self.assertEqual(checks.price('57', 66, 4368), checks.price('merchant:90', 5, 4368))
        with self.assertRaises(AssertionError):
            checks.price('merchant:58', 5, 1330)
        with self.assertRaises(KeyError):
            checks.price('merchant:57', 66, 4368)
        for name, value in [('kind', 4376), ('qty', 2), ('bound', False), ('place', 'vault')]:
            events, ledger = buy()
            ledger['1']['items'][0]['current_state'][name] = value
            with self.subTest(name=name), self.assertRaises(AssertionError):
                checks.verify_contacts(events, ledger)

    def test_test_tube_whole_cart_even_when_one_line_fits(self):
        events, ledger = buy()
        for e in events:
            if e['action'] == 'desk':
                e['target'] = 'merchant:58'
            else:
                e.update(npc='merchant:58', speaker='merchant:58', total=125,
                         lines=[dict(slot=5, kind=808, qty=1, price='100'),
                                dict(slot=24, kind=5415, qty=1, price='25')])
        row = ledger['1']
        row['gp'][0].update(delta=-125, bound_before=875, bound_after=875)
        row['items'][0]['current_state'].update(kind=808, bound=False)
        row['items'].append(dict(item_id='t', version=12, prior=None, current_state=dict(
            id='t', place='bag', kind=5415, qty=1, slot=8)))
        self.assertEqual(checks.verify_contacts(events, ledger), {'buy': 1})
        row['gp'][0].update(bound_before=876, bound_after=751)
        for item in row['items']:
            item['current_state']['bound'] = True
        with self.assertRaises(AssertionError):
            checks.verify_contacts(events, ledger)

    def test_resale_returns_the_original_wallet_colour(self):
        old = dict(id='x', place='bag', kind=4376, slot=4, qty=2, bound=True)
        row = dict(items=[dict(version=9, item_id='x', prior=old, current_state=dict(old, qty=1))],
                   gp=[dict(version=9, reason='sell', delta=5, balance_before=50, bank_delta=0,
                            bound_before=30, bound_after=35)], pets=[])
        line = dict(slot=4, kind=4376, qty=1, price='5', id='x')
        order = dict(version=9, operation='sell', npc='merchant:33', total=5, lines=[line])
        checks.verify_market(row, order)
        with self.assertRaises(AssertionError):
            checks.verify_market(row, dict(order, npc='merchant:68'))
        row['gp'][0]['bound_after'] = 30
        with self.assertRaises(AssertionError):
            checks.verify_market(row, order)

    def test_whole_stack_keeps_its_identity(self):
        old = dict(id='s', kind=8593, qty=99, place='bag', slot=6, bound=True)
        row = dict(gp=[], pets=[], items=[dict(item_id='s', version=21, prior=old,
                                               current_state=dict(old, place='vault', slot=0))])
        e = dict(operation='deposit', version=21, amount=99, slot=0, item='s', kind=8593)
        checks.verify_storage(row, e)
        row['items'][0]['current_state']['id'] = 'different'
        with self.assertRaises(AssertionError):
            checks.verify_storage(row, e)

    def test_fee_and_specific_home_after_hostile_encounter(self):
        fee = dict(version=30, wallet_before=953, wallet_after=923, fee=30)
        gp = dict(version=30, reason='revival', balance_before=953, balance_after=923,
                  bound_before=953, bound_after=923)
        row = dict(kills=0, operations=[[30, '复活']], items=[], pets=[], gp=[gp])
        event = dict(version=30, origin='238', arrival=checks.SNOW, kind=384, before=953, after=923)
        checks.verify_revival(fee, row, event)
        with self.assertRaises(AssertionError):
            checks.verify_revival(fee, row, dict(event, arrival=checks.DEFAULT))
        with self.assertRaises(AssertionError):
            checks.verify_revival(dict(fee, fee=29), row, event)
        with self.assertRaises(AssertionError):
            checks.verify_revival(fee, dict(row, kills=1), event)
