"""Offline, synthetic 9C bytes -> pure codec -> catalog lifecycle tests."""
import _paths
from copy import deepcopy
import unittest
from unittest.mock import patch

from shop import shop_catalog
from shop_catalog_session import ShopCatalogSession


PACKET = bytes.fromhex(
    '9c17006403'
    '02780e000088130000'
    'ffffffffffffffff80'
    '00780e000000000000')


def reply():
    return shop_catalog(PACKET)


class IntegerSubclass(int):
    pass


class ShopCatalogSessionTests(unittest.TestCase):
    def setUp(self):
        self.session = ShopCatalogSession()

    def state(self):
        return deepcopy(vars(self.session))

    def opened(self):
        self.session.request('open', 23, 90)
        return self.session.receive(reply(), 90)

    def test_initial_and_pending_contract(self):
        self.assertEqual(self.session.view(),
                         {'catalog': None, 'pending': None, 'uncertain': False})
        self.assertEqual(self.session.requests, {})
        self.assertEqual(self.session.revision, 0)
        result, send = self.session.request('A-z_09', 63, 65535)
        self.assertIs(send, True)
        self.assertEqual(result, {'request_id': 'A-z_09', 'npc': 63,
                                 'resource': 65535, 'mode': 0, 'status': 'pending'})
        self.assertEqual(self.session.pending, {**result, 'closed': False})
        self.assertIsNot(self.session.pending, self.session.requests['A-z_09'])

    def test_literal_wire_catalog_preserves_raw_values_and_identity(self):
        terminal = self.opened()
        self.assertEqual(terminal['status'], 'received')
        self.assertEqual(self.session.catalog, {
            'npc': 23, 'mode': 0, 'tax_ratio': 100, 'resource': 90,
            'request_id': 'open', 'revision': 1, 'items': [
                {'slot': 0, 'kind': 2, 'resource': 3704, 'base_price': 5000},
                {'slot': 1, 'kind': 255, 'resource': 4294967295,
                 'base_price': 2164260863},
                {'slot': 2, 'kind': 0, 'resource': 3704, 'base_price': 0},
            ]})
        self.assertIsNone(self.session.pending)
        self.assertFalse(self.session.uncertain)

    def test_empty_and_one_hundred_row_catalogs(self):
        for packet, count, npc in (
                (bytes.fromhex('9c00000000'), 0, 0),
                (bytes.fromhex('9c3f00ff64') + bytes.fromhex('ffffffffffffffffff') * 100,
                 100, 63)):
            with self.subTest(count=count):
                session = ShopCatalogSession()
                session.request('read', npc, 1)
                result = session.receive(shop_catalog(packet), 1)
                self.assertEqual(result['status'], 'received')
                self.assertEqual(session.catalog['items'], [
                    {'slot': i, 'kind': 255, 'resource': 4294967295,
                     'base_price': 4294967295} for i in range(count)])

    def test_unknown_kinds_are_data_never_economic_confirmation(self):
        for kind in range(256):
            session = ShopCatalogSession()
            session.request('read', 0, 1)
            parsed = shop_catalog(bytes.fromhex('9c00000001') + bytes((kind,))
                                  + bytes.fromhex('0000008000000000'))
            result = session.receive(parsed, 1)
            self.assertEqual(result['status'], 'received')
            self.assertEqual(session.catalog['items'][0],
                             {'slot': 0, 'kind': kind, 'resource': 2147483648,
                              'base_price': 0})

    def test_request_ids_ascii_and_exact_length(self):
        for value in ('', 'a' * 81, 'é', '中', 'a b', 'a\n', '/', '.',
                      None, True, 1, [], b'id'):
            before = self.state()
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.session.request(value, 0, 1)
            self.assertEqual(self.state(), before)
        for value in ('x', 'a' * 80, '-_AZaz09'):
            self.assertTrue(ShopCatalogSession().request(value, 0, 1)[1])

    def test_request_fields_require_builtin_int_and_valid_bounds(self):
        for field in ('npc', 'resource'):
            invalid = [True, False, 1.0, '1', None, [], {}, IntegerSubclass(1), -1]
            invalid += [64, 65535] if field == 'npc' else [0, 65536]
            for value in invalid:
                args = {'request_id': 'bad', 'npc': 23, 'resource': 90, field: value}
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.session.request(**args)
                self.assertEqual(self.state(), vars(ShopCatalogSession()))

    def test_dedup_pending_received_and_while_different_request_pending(self):
        pending, _ = self.session.request('open', 23, 90)
        self.assertEqual(self.session.request('open', 23, 90), (pending, False))
        terminal = self.session.receive(reply(), 90)
        self.assertEqual(self.session.request('open', 23, 90), (terminal, False))
        self.session.request('next', 23, 90)
        before = self.state()
        self.assertEqual(self.session.request('open', 23, 90), (terminal, False))
        self.assertEqual(self.state(), before)

    def test_reused_id_different_identity_rejected_in_every_state(self):
        self.session.request('open', 23, 90)
        for finish in (lambda: None, lambda: self.session.receive(reply(), 90)):
            finish()
            for npc, resource in ((24, 90), (23, 91)):
                before = self.state()
                with self.subTest(npc=npc, resource=resource), self.assertRaises(ValueError):
                    self.session.request('open', npc, resource)
                self.assertEqual(self.state(), before)

    def test_single_pending_blocks_new_id_without_reserving_it(self):
        self.session.request('open', 23, 90)
        before = self.state()
        with self.assertRaises(ValueError):
            self.session.request('new', 24, 91)
        self.assertEqual(self.state(), before)

    def test_wrong_identity_and_unsolicited_reply_leave_all_state_unchanged(self):
        before = self.state()
        self.assertIsNone(self.session.receive(reply(), 90))
        self.assertEqual(self.state(), before)
        self.session.request('open', 23, 90)
        wrong_npc = shop_catalog(bytes.fromhex('9c18006400'))
        for parsed, resource in ((wrong_npc, 90), (reply(), 91),
                                 (reply(), None), (reply(), 90.0),
                                 (reply(), IntegerSubclass(90)), (reply(), True)):
            before = self.state()
            self.assertIsNone(self.session.receive(parsed, resource))
            self.assertEqual(self.state(), before)

    def test_close_pending_retains_lock_and_late_reply_stays_closed(self):
        self.session.request('open', 23, 90)
        self.assertIsNone(self.session.close())
        self.assertEqual(self.session.revision, 1)
        self.assertTrue(self.session.pending['closed'])
        self.assertEqual(self.session.requests['open']['status'], 'pending')
        with self.assertRaises(ValueError):
            self.session.request('next', 23, 90)
        result = self.session.receive(reply(), 90)
        self.assertEqual(result['status'], 'closed')
        self.assertEqual(self.session.revision, 2)
        self.assertEqual(self.session.view(),
                         {'catalog': None, 'pending': None, 'uncertain': False})
        self.assertEqual(self.session.request('open', 23, 90), (result, False))
        self.assertTrue(self.session.request('next', 23, 90)[1])

    def test_close_received_then_explicit_new_read_replaces_whole_catalog(self):
        terminal = self.opened()
        self.session.close()
        self.assertEqual(self.session.revision, 2)
        self.assertIsNone(self.session.catalog)
        self.assertEqual(self.session.request('open', 23, 90), (terminal, False))
        self.assertIsNone(self.session.catalog)
        self.session.request('next', 23, 90)
        self.session.receive(shop_catalog(bytes.fromhex('9c17000100')), 90)
        self.assertEqual(self.session.catalog, {'npc': 23, 'resource': 90, 'mode': 0,
            'tax_ratio': 1, 'items': [], 'request_id': 'next', 'revision': 3})

    def test_new_read_clears_previous_catalog_until_reply(self):
        self.opened()
        self.session.request('next', 0, 65535)
        self.assertIsNone(self.session.catalog)
        self.session.receive(shop_catalog(bytes.fromhex('9c0000ff00')), 65535)
        self.assertEqual(self.session.catalog['revision'], 2)
        self.assertEqual(self.session.catalog['resource'], 65535)

    def test_stale_timeout_and_duplicate_reply_cannot_change_terminal_state(self):
        terminal = self.opened()
        before = self.state()
        self.assertIsNone(self.session.receive(reply(), 90))
        self.assertIsNone(self.session.expire('open'))
        self.assertEqual(self.state(), before)
        self.session.request('next', 23, 90)
        before = self.state()
        self.assertIsNone(self.session.expire('open'))
        self.assertIsNone(self.session.expire('missing'))
        self.assertEqual(self.state(), before)
        self.assertEqual(self.session.requests['open'], terminal)

    def test_expiry_latches_uncertain_and_late_reply_never_restores_success(self):
        for closed in (False, True):
            with self.subTest(closed=closed):
                self.session = ShopCatalogSession()
                self.session.request('open', 23, 90)
                if closed:
                    self.session.close()
                terminal = self.session.expire('open')
                self.assertEqual(terminal['status'], 'unconfirmed')
                self.assertEqual(self.session.view(),
                                 {'catalog': None, 'pending': None, 'uncertain': True})
                before = self.state()
                self.assertIsNone(self.session.receive(reply(), 90))
                self.assertIsNone(self.session.expire('open'))
                self.assertEqual(self.state(), before)
                self.session.close()
                with self.assertRaises(ValueError):
                    self.session.request('next', 23, 90)
                self.assertEqual(self.session.request('open', 23, 90), (terminal, False))
                self.assertTrue(ShopCatalogSession().request('next', 23, 90)[1])

    def test_strict_256_id_limit_no_eviction_and_existing_id_still_cached(self):
        for index in range(256):
            self.session.request(str(index), 23, 90)
            self.session.receive(reply(), 90)
        self.session.close()
        before = self.state()
        with self.assertRaises(ValueError):
            self.session.request('overflow', 23, 90)
        self.assertEqual(self.state(), before)
        self.assertEqual(len(self.session.requests), 256)
        self.assertEqual(self.session.request('0', 23, 90),
                         (self.session.requests['0'], False))
        self.assertIsNone(self.session.catalog)

    def test_input_results_views_and_history_do_not_alias(self):
        pending, _ = self.session.request('open', 23, 90)
        pending['status'] = 'changed'
        retry, _ = self.session.request('open', 23, 90)
        retry['npc'] = 0
        view = self.session.view()
        view['pending']['closed'] = True
        self.assertFalse(self.session.pending['closed'])
        parsed = reply()
        original = deepcopy(parsed)
        terminal = self.session.receive(parsed, 90)
        terminal['status'] = 'changed'
        parsed['items'][0]['resource'] = 0
        parsed['items'].clear()
        view = self.session.view()
        self.assertEqual(set(view), {'catalog', 'pending', 'uncertain'})
        view['catalog']['items'][0]['base_price'] = 0
        view['catalog']['items'].append({})
        self.assertEqual(self.session.catalog['items'], original['items'])
        self.assertEqual(self.session.requests['open']['status'], 'received')
        self.session.request('next', 23, 90)
        expired = self.session.expire('next')
        expired['status'] = 'changed'
        self.assertEqual(self.session.requests['next']['status'], 'unconfirmed')

    def test_malformed_catalog_schema_rejected_atomically(self):
        self.session.request('open', 23, 90)
        invalid = [None, [], PACKET, {}, {**reply(), 'extra': 1}]
        for key in reply():
            missing = reply()
            del missing[key]
            invalid.append(missing)
        for value in (None, (), {}, 'rows', [None], [{}], reply()['items'] * 34):
            invalid.append({**reply(), 'items': value})
        for change in ({'extra': 1}, {'slot': 1}):
            parsed = reply()
            parsed['items'][0].update(change)
            invalid.append(parsed)
        for field in reply()['items'][0]:
            parsed = reply()
            del parsed['items'][0][field]
            invalid.append(parsed)
        for parsed in invalid:
            before = self.state()
            with self.subTest(parsed=parsed), self.assertRaises(ValueError):
                self.session.receive(parsed, 90)
            self.assertEqual(self.state(), before)

    def test_catalog_integer_fields_reject_coercion_and_out_of_range(self):
        self.session.request('open', 23, 90)
        for field, maximum, row in (('npc', 63, False), ('mode', 0, False),
                                   ('tax_ratio', 255, False), ('slot', 0, True),
                                   ('kind', 255, True), ('resource', 0xffffffff, True),
                                   ('base_price', 0xffffffff, True)):
            for value in (True, False, 0.0, '0', None, IntegerSubclass(0), -1, maximum + 1):
                parsed = reply()
                target = parsed['items'][0] if row else parsed
                target[field] = value
                before = self.state()
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.session.receive(parsed, 90)
                self.assertEqual(self.state(), before)

    def test_invalid_expiry_id_does_not_touch_pending(self):
        self.session.request('open', 23, 90)
        for request_id in (None, True, [], 'a\n', ''):
            before = self.state()
            with self.assertRaises(ValueError):
                self.session.expire(request_id)
            self.assertEqual(self.state(), before)

    def test_flow_does_not_encode_a_catalog_request_or_purchase(self):
        with patch('shop.shop_catalog_request') as encode_read, \
                patch('shop.buy_one_request') as encode_buy:
            self.opened()
            self.session.close()
            self.session.request('next', 23, 90)
            self.session.expire('next')
            self.session.view()
        encode_read.assert_not_called()
        encode_buy.assert_not_called()


if __name__ == '__main__':
    unittest.main()
