"""Offline sale adapter with real Connection lock and owner/inventory reducers.

The small harness documents the root dispatcher integration explicitly; it
never patches SaleIntent, fabricates receipts, connects, or reads live prices.
"""
import _paths
import asyncio
from copy import deepcopy
import json
import struct
import unittest
from unittest.mock import patch

from equipment import equipment_event
from shop_sale_session import ShopSaleSession
from standalone import StandaloneBridge, REQUIRED
import test_standalone
import test_pet_summon_session as fixture
from test_owner_pet_session import packet
from test_shop_sale import row, delta, full, be


class SaleBridge(StandaloneBridge):
    def _shop_sale_profile(self, item):
        return (dict(item=item, base_price=550 if item < 5908 else 825,
                     max_count=0, duration=0, duration_type=0, restrict_type=2,
                     price_profile='synthetic-current-profile') if 5904 <= item <= 5910 else None)



class SaleSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', SaleBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.b.world['map'] = '057'
        self.b.world['entities']['5:3'] = dict(kind=5, id=3, resource=90,
                                             cell=list(self.b.latest[0]['cell']))
        await self.b.on_packet(delta(3, row()), 101)
        await self.b.on_packet(be(1000), 102)
        self.frames.clear()
        self.aborted = False
        self.sent = []
        original = self.b.client.send_guarded

        async def send(payload, guard):
            def recorded():
                accepted = guard()
                if accepted:
                    self.sent.append(payload)
                return accepted
            return await original(payload, recorded)
        self.b.client.send_guarded = send
        self.open_obj = dict(epoch=self.b.epoch, request_id='service', npc_key='5:3', expected_resource=90)
        self.obj = None

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def test_production_http_route_state_and_mode_isolation(self):
        result = await self.b.api_post('/api/shop/sell/open', self.open_obj)
        self.assertEqual(result['status'], 'pending')
        # An actual mode-zero reply must not be parsed as the five-byte offer.
        await self.b.on_packet(b'\x9c\x03\x00\x00\x00', 103)
        self.assertIsNotNone(self.b.state()['shop_sale_session']['pending'])
        await self.b.on_packet(b'\x9c\x03\x01\x02\x32', 104)
        state = self.b.state()
        self.assertEqual(state['shop_sale_session']['offer']['quotes'][0]['revenue'], 275)
        self.assertIsNone(state['shop_sale_operation'])
        self.assertEqual(state['shop_sale_operations'], [])
        self.assertEqual(await self.b.api_post('/api/shop/sell/close',
            dict(epoch=self.b.epoch, request_id='service')), {'closed': True})
        self.assertIsNone(self.b.state()['shop_sale_session']['offer'])

    async def opened(self):
        await self.b.open_shop_sale(self.open_obj)
        await self.b.on_packet(b'\x9c\x03\x01\x02\x32', 103)
        offer = self.b.shop_sale_session_view()['offer']
        self.obj = dict(epoch=self.b.epoch, request_id='sale', npc_key='5:3', expected_resource=90,
                        service_request_id='service', revision=offer['revision'], item_slot=3,
                        expected_item=deepcopy(self.b.world['inventory']['pocket']['3']),
                        expected_gold=1000, expected_quote=deepcopy(offer['quotes'][0]))
        return offer

    async def sell(self, changes=None):
        return await self.b.sell_shop_item(self.obj | (changes or {}))

    def status(self):
        return self.b.shop_sale_operation_view()['status']

    async def confirmed(self):
        await self.b.on_packet(delta(3), 104)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(be(1275), 105)

    async def test_one_write_actual_dual_evidence_complete_receipt_and_deepcopy(self):
        offer = await self.opened()
        self.assertEqual(offer['quotes'][-1]['revenue'], 412)
        before = deepcopy(self.b.world['inventory'])
        result = await self.sell()
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(self.sent, [b'\x9b\x03\x01', b'\x9e\x03\x01\x03\x01\x00'])
        self.assertEqual(self.b.world['inventory'], before)
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')
        self.assertIsNone(self.b.shop_sale_pending)
        self.assertEqual((await self.sell())['status'], 'confirmed')
        result = self.b.shop_sale_operation_view()
        self.assertTrue(result['inventory_observed'] and result['gold_received'])
        self.assertEqual(result['npc_key'], '5:3')
        self.assertEqual(result['service_revision'], offer['revision'])
        self.assertEqual(len(self.b.shop_sale_operations_view()), 1)
        result['status'] = 'pending'
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual(len(self.frames), 2)
        self.assertFalse(self.aborted)

    async def test_default_none_untrusted_and_restricted_profiles_never_quote_or_sell(self):
        await self.opened()
        for profile in (None, {}, dict(item=5904, base_price=550, max_count=0, duration=0,
                        duration_type=0, restrict_type=3, price_profile='synthetic')):
            with patch.object(self.b, '_shop_sale_profile', return_value=profile):
                self.assertEqual(self.b._sale_quotes(self.b.shop_sale_session['offer']), [])
                self.assertEqual(self.b.shop_sale_session_view()['offer']['quotes'], [])
                with self.assertRaises(ValueError):
                    await self.sell()
        self.assertIsNone(ShopSaleSession._shop_sale_profile(self.b, 5904))
        self.assertEqual(len(self.frames), 1)

    async def test_strict_fields_source_quote_service_and_same_request(self):
        await self.opened()
        for change in ({'epoch': True}, {'item_slot': True}, {'expected_gold': True},
                       {'revision': True}, {'expected_resource': True}, {'extra': 1},
                       {'service_request_id': 'old'}, {'request_id': ''}, {'expected_quote': {}},
                       {'expected_item': {}}, {'npc_key': '5:64'}, {'expected_gold': 1001}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.sell(change)
        for key in self.obj['expected_quote']:
            q = deepcopy(self.obj['expected_quote'])
            q[key] = float(q[key])
            with self.subTest(key=key), self.assertRaises(ValueError):
                await self.sell({'expected_quote': q})
        for name in ('count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            record = self.b.world['inventory']['pocket']['3']
            old = record[name]
            record[name] = 2 if name == 'count' else 1
            with self.assertRaises(ValueError):
                await self.sell({'expected_item': deepcopy(record)})
            record[name] = old
        await self.sell()
        self.assertEqual((await self.sell())['status'], 'pending')
        with self.assertRaises(ValueError):
            await self.sell({'expected_gold': 0})
        self.assertEqual(len(self.frames), 2)

    async def test_close_pending_consumes_old_reply_without_display_then_normal_reopen(self):
        await self.b.open_shop_sale(self.open_obj)
        await self.b.close_shop_sale({k: self.open_obj[k] for k in ('epoch', 'request_id')})
        self.assertTrue(self.b.shop_sale_session_view()['pending']['closed'])
        with self.assertRaises(ValueError):
            await self.b.open_shop_sale(self.open_obj | {'request_id': 'new'})
        await self.b.on_packet(b'\x9c\x03\x01\x02\x32', 103)
        self.assertIsNone(self.b.shop_sale_session['pending'])
        self.assertIsNone(self.b.shop_sale_session['offer'])
        self.assertEqual((await self.b.open_shop_sale(self.open_obj))['status'], 'closed')
        await self.b.open_shop_sale(self.open_obj | {'request_id': 'new'})
        await self.b.on_packet(b'\x9c\x03\x01\x02\x32', 104)
        self.assertEqual(self.b.shop_sale_session['offer']['request_id'], 'new')
        with self.assertRaises(ValueError):
            await self.b.close_shop_sale({'epoch': self.b.epoch, 'request_id': 'service'})
        self.assertEqual(len(self.frames), 2)

    async def test_close_economic_pending_does_not_cancel_or_unlock(self):
        await self.opened()
        await self.sell()
        await self.b.close_shop_sale({'epoch': self.b.epoch, 'request_id': 'service'})
        with self.assertRaises(ValueError):
            self.b.check_shop_idle()
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')
        self.assertIsNone(self.b.shop_sale_session['offer'])

    async def test_unknown_and_wrong_mode_npc_offers_cannot_open_service(self):
        self.b.skill_rx_seq += 1
        self.assertIsNone(self.b.receive_shop_sale_offer(b'\x9c\x03\x01\x02\x32'))
        await self.b.open_shop_sale(self.open_obj)
        floor = self.b.skill_rx_seq
        self.assertIsNone(self.b.receive_shop_sale_offer(b'\x9c\x03\x01\x02\x32'))
        self.b.skill_rx_seq += 1
        self.assertIsNone(self.b.receive_shop_sale_offer(b'\x9c\x04\x01\x02\x32'))
        with self.assertRaises(ValueError):
            self.b.receive_shop_sale_offer(b'\x9c\x03\x00\x02\x32')
        self.assertEqual(self.b._sale_open['rx_floor'], floor)
        self.assertIsNotNone(self.b.shop_sale_session['pending'])

    async def test_open_timeout_no_resend_and_buy_catalog_handoff(self):
        self.b.shop_session.catalog = {'request_id': 'old-buy'}
        await self.b.open_shop_sale(self.open_obj)
        self.assertIsNone(self.b.shop_session.catalog)
        self.assertTrue(any(e['type'] == 'shop_session' for e in self.b.events))
        with patch('shop_sale_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertTrue(self.b.shop_sale_session['uncertain'])
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)
        self.b.skill_rx_seq += 1
        self.assertIsNone(self.b.receive_shop_sale_offer(b'\x9c\x03\x01\x02\x32'))

    async def test_partial_and_same_gold_timeout_preserve_real_assets(self):
        await self.opened()
        await self.sell()
        await self.b.on_packet(be(1000), 104)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(delta(3), 105)
        with patch('shop_sale_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertNotIn('3', self.b.world['inventory']['pocket'])
        self.assertEqual(self.b.world['player']['gold'], 1000)
        await self.b.on_packet(be(1275), 106)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertEqual(len(self.frames), 2)

    async def test_be_before_source_conflicts_and_no_refund(self):
        await self.opened()
        await self.sell()
        await self.b.on_packet(be(1275), 104)
        self.assertEqual(self.status(), 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['player']['gold'], 1275)
        self.assertIn('3', self.b.world['inventory']['pocket'])

    async def test_actual_other_pet_inventory_equipment_and_full68_conflict_or_unconfirmed(self):
        for kind in ('pet', 'inventory', 'equipment', 'full'):
            h = SaleSessionTests()
            await h.asyncSetUp()
            try:
                await h.opened()
                await h.sell()
                if kind == 'pet': body = packet(slot=18)
                elif kind == 'inventory': body = delta(7, row(7))
                elif kind == 'equipment':
                    p = h.b.world['player']
                    slot = int(next(iter(h.b.world['inventory']['equipment'])))
                    body = struct.pack('<BHHBB', 0x8b, p['entity_id'], p['appearance'], slot, 0)
                else: body = full(h.b.world['inventory'])
                await h.b.on_packet(body, 104)
                with self.subTest(kind=kind):
                    self.assertEqual(h.status(), 'unconfirmed' if kind == 'full' else 'conflict')
                    self.assertTrue(h.aborted)
            finally:
                await h.asyncTearDown()

    async def test_remote_equipment_and_notices_are_not_owner_receipts(self):
        await self.opened()
        await self.sell()
        await self.b.on_packet(struct.pack('<BHHBB', 0x8b, 65535, 0, 1, 0), 104)
        await self.b.on_packet(b'\xf3\x01\0\0', 105)
        self.assertEqual(self.status(), 'pending')
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')

    async def test_service_close_notice_requires_recovery(self):
        await self.opened()
        await self.sell()
        await self.b.on_packet(b'\x52\0\x03', 104)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_guard_revalidates_after_real_lock_wait(self):
        for kind in ('source', 'other_item', 'pet', 'owner', 'gold', 'role', 'service', 'profile',
                     'busy', 'npc', 'position', 'ready'):
            h = SaleSessionTests()
            await h.asyncSetUp()
            await h.opened()
            zone = h.b.client.zone
            await zone.lock.acquire()
            request = asyncio.create_task(h.sell())
            try:
                while h.b.shop_sale_pending is None:
                    await asyncio.sleep(0)
                op = h.b.shop_sale_pending
                if kind == 'source': h.b.world['inventory']['pocket']['3']['count'] = 2
                elif kind == 'other_item': h.b.world['inventory']['equipment'].clear()
                elif kind == 'pet': await h.b.on_packet(packet(slot=18), 104)
                elif kind == 'owner': h.b.owner_pet_context = tuple(list(h.b.owner_pet_context))
                elif kind == 'gold': h.b.world['player']['gold'] = 1
                elif kind == 'role': h.b.world['player']['hp'] -= 1
                elif kind == 'service': h.b.shop_sale_session['offer']['revision'] += 1
                elif kind == 'profile': h.b._shop_sale_profile = lambda item: None
                elif kind == 'busy': h.b.inventory_intent = object()
                elif kind == 'npc': h.b.world['entities']['5:3']['resource'] = 91
                elif kind == 'position': h.b.latest[0]['target'] = [1, 1]
                else: h.b.ready = False
                zone.lock.release()
                result = await request
                with self.subTest(kind=kind):
                    self.assertEqual(result['status'], 'unconfirmed')
                    self.assertFalse(op['write_started'])
                    self.assertEqual(len(h.frames), 1)
                    self.assertEqual(h.aborted, kind != 'owner')
            finally:
                if zone.lock.locked(): zone.lock.release()
                if not request.done():
                    request.cancel()
                    await asyncio.gather(request, return_exceptions=True)
                await h.asyncTearDown()

    async def test_actual_write_guard_refreshes_receive_floor(self):
        await self.opened()
        zone = self.b.client.zone
        await zone.lock.acquire()
        request = asyncio.create_task(self.sell())
        while self.b.shop_sale_pending is None:
            await asyncio.sleep(0)
        self.b.skill_rx_seq += 100
        floor = self.b.skill_rx_seq
        zone.lock.release()
        await request
        self.assertEqual(self.b.shop_sale_pending['pure']._sequence, floor)
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')

    async def test_late_drain_error_does_not_overwrite_confirmed(self):
        await self.opened()
        async def drain():
            await self.confirmed()
            raise OSError('synthetic late drain')
        self.drain_hook = drain
        self.assertEqual((await self.sell())['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_old_callback_never_mutates_replacement_entry(self):
        for field in ('epoch', 'entry_generation', 'world', 'client', 'zone', 'owner_pet_context'):
            h = SaleSessionTests()
            await h.asyncSetUp()
            try:
                await h.opened()
                entered, release = asyncio.Event(), asyncio.Event()
                async def drain():
                    entered.set()
                    await release.wait()
                    raise OSError('old drain')
                h.drain_hook = drain
                task = asyncio.create_task(h.sell())
                await entered.wait()
                fixture.PetSummonSessionTests.replace_context(h, field)
                state, events = deepcopy(h.b.world), len(h.b.events)
                release.set()
                with self.subTest(field=field):
                    self.assertEqual((await task)['status'], 'unconfirmed')
                    self.assertEqual(h.b.world, state)
                    self.assertEqual(len(h.b.events), events)
                    self.assertFalse(h.aborted)
            finally:
                await h.asyncTearDown()

    async def test_readiness_shared_locks_and_receipt_limit(self):
        await self.opened()
        for owner, name, value in ((self.b, 'ready', False), (self.b, 'loaded', False),
                (self.b, 'pending', {}), (self.b, 'inventory_intent', object()),
                (self.b, 'pet_revive_payment_pending', {}), (self.b.dialog_session, 'uncertain', True),
                (self.b.shop_session, 'uncertain', True), (self.b, 'shop_purchase_intent', object())):
            old = getattr(owner, name)
            setattr(owner, name, value)
            try:
                with self.subTest(name=name), self.assertRaises(ValueError):
                    await self.sell()
            finally:
                setattr(owner, name, old)
        for section in REQUIRED:
            self.b.seen.remove(section)
            with self.assertRaises(ValueError):
                await self.sell()
            self.b.seen.add(section)
        self.assertEqual(self.b.shop_sale_requests, {})
        await self.sell()
        with self.assertRaises(ValueError): self.b.check_shop_idle()
        self.b.shop_sale_requests.update({str(i): {} for i in range(255)})
        with self.assertRaises(ValueError): await self.sell({'request_id': 'limit'})
        self.assertEqual((await self.sell())['status'], 'pending')

    async def test_explicit_phase_invalidation_leaves_terminal_current_receipt(self):
        await self.opened()
        await self.sell()
        assets = deepcopy(self.b.world['inventory'])
        self.b.set_phase('reconnecting')
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertEqual(self.b.shop_sale_operations_view()[0]['status'], 'unconfirmed')
        self.assertEqual(self.b.world['inventory'], assets)
        self.assertIsNone(self.b.shop_sale_session_view()['offer'])
        self.assertTrue(self.b.shop_sale_session_view()['uncertain'])

    async def test_completed_sale_offer_handoff_and_existing_mode_zero_purchase(self):
        await self.opened()
        self.b.close_shop_sale_for_handoff()
        self.assertIsNone(self.b.shop_sale_session_view()['offer'])
        self.b.world['map'] = '111'
        self.b.world['entities']['5:3']['resource'] = 66
        self.b.shop_session.request('buy-catalog', 3, 66)
        await self.b.on_packet(b'\x9c\x03\x00\x64\x01' + struct.pack('<BII', 2, 806, 100), 104)
        obj = dict(epoch=self.b.epoch, request_id='buy', npc_key='5:3', expected_resource=66,
                   revision=self.b.shop_session.catalog['revision'], slot=0,
                   expected=dict(kind=2, resource=806, base_price=100, tax_ratio=100, quantity=1, total=100))
        self.assertEqual((await self.b.buy_shop_item(obj))['status'], 'pending')
        with self.assertRaises(ValueError): self.b.close_shop_sale_for_handoff()
        # This fixture occupies 0..4; original AddMyPocketItem selects first empty5.
        await self.b.on_packet(delta(5, row(5, 806)), 105)
        await self.b.on_packet(be(900), 106)
        self.assertEqual(self.b.world['shop_operation']['status'], 'confirmed')
        self.assertIsNone(self.b.shop_sale_operation_view())
        self.assertEqual(self.sent[-1], bytes.fromhex('9d036401000100'))

    async def test_no_shared_service_handoff_while_buy_catalog_pending(self):
        self.b.shop_session.request('buy', 3, 90)
        with self.assertRaises(ValueError): await self.b.open_shop_sale(self.open_obj)
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b.shop_session.pending['request_id'], 'buy')

    async def test_send_timeout_and_cancellation_keep_unknown_lock(self):
        for cancel in (False, True):
            h = SaleSessionTests()
            await h.asyncSetUp()
            try:
                await h.opened()
                entered = asyncio.Event()
                async def drain():
                    entered.set()
                    await asyncio.Future()
                h.drain_hook = drain
                if cancel:
                    task = asyncio.create_task(h.sell())
                    await entered.wait()
                    task.cancel()
                    with self.assertRaises(asyncio.CancelledError): await task
                else:
                    with patch('shop_sale_session.SEND_TIMEOUT', .001):
                        self.assertEqual((await h.sell())['status'], 'unconfirmed')
                self.assertEqual(h.status(), 'unconfirmed')
                self.assertTrue(h.aborted)
                self.assertEqual(len(h.frames), 2)
                with self.assertRaises(ValueError): h.b.check_shop_idle()
            finally:
                await h.asyncTearDown()

    async def test_unobserved_state_change_and_departure_detected_at_packet_boundary(self):
        for kind in ('inventory', 'gold', 'role', 'position'):
            h = SaleSessionTests()
            await h.asyncSetUp()
            try:
                await h.opened()
                await h.sell()
                if kind == 'inventory': h.b.world['inventory']['pocket']['3']['count'] = 2
                elif kind == 'gold': h.b.world['player']['gold'] += 1
                elif kind == 'role': h.b.world['player']['hp'] -= 1
                else: h.b.latest[0]['target'] = [0, 0]
                await h.b.on_packet(b'\x01', 104)
                with self.subTest(kind=kind):
                    self.assertEqual(h.status(), 'conflict')
                    self.assertTrue(h.aborted)
            finally:
                await h.asyncTearDown()

    async def test_open_real_write_lock_rechecks_npc_and_owner(self):
        for kind in ('npc', 'owner'):
            h = SaleSessionTests()
            await h.asyncSetUp()
            zone = h.b.client.zone
            await zone.lock.acquire()
            task = asyncio.create_task(h.b.open_shop_sale(h.open_obj))
            try:
                while h.b.shop_sale_session['pending'] is None: await asyncio.sleep(0)
                if kind == 'npc': h.b.world['entities']['5:3']['resource'] = 91
                else: h.b.owner_pet_context = tuple(list(h.b.owner_pet_context))
                zone.lock.release()
                self.assertEqual((await task)['status'], 'unconfirmed')
                self.assertEqual(h.frames, [])
                self.assertEqual(h.aborted, kind != 'owner')
            finally:
                if zone.lock.locked(): zone.lock.release()
                if not task.done():
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                await h.asyncTearDown()

    async def test_same_character_prior_history_new_entry_clears_locks(self):
        await self.opened()
        await self.sell()
        self.b.begin_transition(200)
        last = deepcopy(self.b.last_shop_sale_operation)
        self.assertEqual(last['status'], 'unconfirmed')
        fixture_data = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        entry = next(bytes.fromhex(b) for b in fixture_data['entry_packets'] if b.startswith('66'))
        await self.b.on_packet(entry, 201)
        self.assertEqual(self.b.shop_sale_operation_view(), last | {'prior_session': True})
        self.assertEqual(self.b.shop_sale_requests, {})
        self.assertFalse(self.b.shop_sale_session['uncertain'])
        self.assertIsNone(self.b.shop_sale_pending)
        self.aborted = False
        count = len(self.b.events)
        with patch('shop_sale_session.REPLY_TIMEOUT', 0):
            for timer in self.timers:
                await timer
        self.timers.clear()
        self.assertEqual(len(self.b.events), count)
        self.assertFalse(self.aborted)
        self.b.world['player']['name'] = 'another-character'
        self.b.reset_shop_purchase_entry()
        self.assertIsNone(self.b.shop_sale_operation_view())


if __name__ == '__main__':
    unittest.main()
