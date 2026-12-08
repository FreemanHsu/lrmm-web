"""T808 offline 311 quote/evidence and production session dispatch.

The local trusted-provider fixture does not approve production access or stock.
"""
import _paths
import copy
import struct
import unittest
from unittest.mock import patch

import test_shop_purchase_session as old
from shop_purchase import OrdinaryPurchase, purchase_quote
from shop_purchase_profile import ordinary_purchase_profile


def profile(item=311):
    return dict(profile_id='TEST-ONLY-zero-311', item=item, max_count=999,
                generation='ordinary-zero-v1', expected_new_fields=dict(
                    option=0, option_level=0, duration=0, synergy=0, synergy_level=0))


def record(slot=0, count=3, item=311):
    return dict(slot=slot, item=item, count=count, **profile()['expected_new_fields'])


def intent(**changes):
    return OrdinaryPurchase(**(dict(request_id='zero', pocket={}, gold=0, rx_seq=10,
                                    profile=profile(), quantity=3, unit_price=0) | changes))


class ZeroPriceEvidence(unittest.TestCase):
    def test_quote_zero_balance_finite_max_and_positive_current_price(self):
        quote = purchase_quote(profile(), 999, 0, 0)
        self.assertEqual((quote['total_price'], quote['affordable_max']), (0, 999))
        self.assertEqual(purchase_quote(profile(), 3, 7, 21)['total_price'], 21)
        for args in [(profile(3704), 1, 0, 0), (profile(), 1000, 0, 0),
                     (profile(), 0, 0, 0), (profile(), True, 0, 0),
                     (profile(), 1, False, 0), (profile(), 1, -1, 0),
                     (profile(), 1, 0, None), (profile(), 3, 7, 20)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                purchase_quote(*args)

    def test_same_balance_is_only_evidence_after_real_event_both_orders(self):
        for gold in (0, 1234):
            for gold_first in (True, False):
                op = intent(gold=gold)
                self.assertFalse(op.public()['gold_observed'])
                events = [lambda: op.observe_gold(gold, 11),
                          lambda: op.observe_inventory({'0': record()}, 0, 12)]
                if not gold_first:
                    events.reverse()
                self.assertIsNone(events[0]())
                self.assertEqual(op.public()['status'], 'pending')
                self.assertEqual(events[1](), 'confirmed')

    def test_single_unchanged_gold_receipt_and_duplicate_never_confirm(self):
        op = intent()
        self.assertIsNone(op.observe_gold(0, 10))
        self.assertFalse(op.public()['gold_received'])
        for seq in (11, 12):
            self.assertIsNone(op.observe_gold(0, seq))
        self.assertTrue(op.public()['gold_received'])
        self.assertTrue(op.public()['gold_observed'])
        self.assertEqual(op.finish('unconfirmed'), 'unconfirmed')
        self.assertEqual(op.observe_inventory({'0': record()}, 0, 13), 'unconfirmed')

    def test_inventory_without_gold_or_old_gold_cannot_confirm(self):
        op = intent()
        self.assertIsNone(op.observe_inventory({'0': record()}, 0, 11))
        self.assertIsNone(op.observe_gold(0, 10))
        self.assertFalse(op.public()['gold_received'])
        self.assertEqual(op.finish('unconfirmed'), 'unconfirmed')
        self.assertEqual(op.observe_gold(0, 12), 'unconfirmed')

    def test_wrong_balance_partial_quantity_and_nonordinary_fields_conflict(self):
        self.assertEqual(intent().observe_gold(1, 11), 'conflict')
        for changed in (record(count=2), record(slot=1), record() | {'option': 1}):
            op = intent()
            op.observe_gold(0, 11)
            self.assertEqual(op.observe_inventory({str(changed['slot']): changed}, changed['slot'], 12), 'conflict')

    def test_first_fitting_stack_or_first_empty_never_split(self):
        pocket = {'0': record(0, 998), '4': record(4, 996), '7': record(7, 2)}
        op = intent(pocket=pocket)
        after = copy.deepcopy(pocket)
        after['4']['count'] = 999
        op.observe_gold(0, 11)
        self.assertEqual(op.observe_inventory(after, 4, 12), 'confirmed')
        pocket = {'0': record(0, 998), '2': record(2, 998)}
        op = intent(pocket=pocket)
        op.observe_gold(0, 11)
        self.assertEqual(op.observe_inventory(pocket | {'1': record(1)}, 1, 12), 'confirmed')

    def test_positive_price_still_requires_debit(self):
        op = intent(gold=21, unit_price=7)
        op.observe_inventory({'0': record()}, 0, 11)
        self.assertIsNone(op.observe_gold(21, 12))
        self.assertFalse(op.public()['gold_observed'])
        self.assertEqual(op.observe_gold(0, 13), 'confirmed')


class ZeroPriceSession(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await old.ShopPurchaseIntegration.asyncSetUp(self)
        self.b.world['player']['gold'] = 0
        self.b.shop_session.catalog['items'] = [dict(slot=0, kind=2, resource=311, base_price=0)]
        self.obj['expected'] = dict(kind=2, resource=311, base_price=0, tax_ratio=100,
                                    quantity=3, total=0, profile_id=profile()['profile_id'])
        self.provider = patch('shop_purchase_session.ordinary_purchase_profile',
                              side_effect=lambda item: profile() if item == 311 else ordinary_purchase_profile(item))
        self.provider.start()

    async def asyncTearDown(self):
        self.provider.stop()
        await old.ShopPurchaseIntegration.asyncTearDown(self)

    async def buy(self, obj=None):
        return await self.b.api_post('/api/shop/buy', obj or self.obj)

    async def item(self, count=3, slot=0):
        await self.b.on_packet(bytes([0x85, slot, 1]) + struct.pack('<HHBBIBB', 311, count, 0, 0, 0, 0, 0), 101)

    async def gold(self, value=0):
        await self.b.on_packet(struct.pack('<BI', 0xbe, value), 102)

    def operation(self):
        return self.b.world['shop_operation']

    async def test_zero_balance_wire_double_evidence_and_duplicate_id(self):
        self.assertEqual((await self.buy())['status'], 'pending')
        self.assertEqual(self.sent, [bytes.fromhex('9d076401000300')])
        self.assertFalse(self.operation()['gold_received'])
        await self.item()
        self.assertEqual(self.operation()['status'], 'pending')
        await self.gold()
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertEqual((await self.buy())['status'], 'confirmed')
        with self.assertRaises(ValueError):
            await self.buy(dict(self.obj, expected=dict(self.obj['expected'], quantity=4)))
        self.assertEqual(len(self.sent), 1)

    async def test_reverse_actual_receipts_and_999_quantity(self):
        self.obj['expected']['quantity'] = 999
        await self.buy()
        self.assertEqual(self.sent, [bytes.fromhex('9d07640100e703')])
        await self.gold()
        self.assertEqual(self.operation()['status'], 'pending')
        await self.item(999)
        self.assertEqual(self.operation()['status'], 'confirmed')

    async def test_only_same_value_be_can_be_failure_and_expires(self):
        await self.buy()
        await self.gold()
        self.assertEqual(self.operation()['status'], 'pending')
        with patch('shop_purchase_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.sent), 1)

    async def test_inventory_only_recovery_does_not_borrow_new_epoch_be(self):
        await self.buy()
        await self.item()
        self.b.set_phase('reconnecting')
        self.b.epoch += 1
        self.b.world = copy.deepcopy(self.b.world)
        self.b.reset_shop_entry()
        self.b.reset_shop_purchase_entry()
        await self.gold()
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertTrue(self.operation()['prior_session'])
        self.assertFalse(self.operation()['gold_received'])
        self.assertEqual(len(self.sent), 1)

    async def test_full_snapshot_after_be_cannot_complete_purchase(self):
        await self.buy()
        await self.gold()
        await self.b.on_packet(b'\x68\0\0', 103)
        await self.item()
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_wrong_gold_conflicts_and_keeps_authoritative_balance(self):
        await self.buy()
        await self.gold(1)
        self.assertEqual(self.operation()['status'], 'conflict')
        self.assertEqual(self.b.world['player']['gold'], 1)
        self.assertTrue(self.aborted)

    async def test_unknown_profile_bad_quantity_missing_gold_and_full_bag_do_not_send(self):
        with patch('shop_purchase_session.ordinary_purchase_profile', return_value=None):
            with self.assertRaises(ValueError):
                await self.buy()
        for qty in (0, 1000, True):
            with self.assertRaises(ValueError):
                await self.buy(dict(self.obj, expected=dict(self.obj['expected'], quantity=qty)))
        self.b.gold_context = None
        with self.assertRaises(ValueError):
            await self.buy()
        self.b.gold_context = (self.b.epoch, self.b.client, self.b.world)
        self.b.world['inventory']['pocket'] = {str(i): record(i, 1) for i in range(80)}
        with self.assertRaisesRegex(ValueError, '至少一个空背包槽'):
            await self.buy()
        self.assertEqual(self.sent, [])

    async def test_live_positive_catalog_quote_is_preserved(self):
        self.b.world['player']['gold'] = 21
        self.b.shop_session.catalog['items'][0]['base_price'] = 7
        with self.assertRaises(ValueError):
            await self.buy()
        self.obj['expected'].update(base_price=7, total=21)
        self.assertEqual((await self.buy())['total_price'], 21)
        await self.item()
        await self.gold(21)
        self.assertEqual(self.operation()['status'], 'pending')
        await self.gold(0)
        self.assertEqual(self.operation()['status'], 'confirmed')


if __name__ == '__main__':
    unittest.main()
