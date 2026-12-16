"""Offline production dispatcher tests. Quotes/BE/A4 are synthetic only.

Reuses historical sanitized 67s and the real Connection write lock. No sockets,
credentials, live price provider, game server, or persistence claim.
"""
import _paths
import asyncio
import copy
import json
import struct
import unittest
from unittest.mock import patch

from standalone import StandaloneBridge, REQUIRED
from pet_revive_payment_session import PetRevivePaymentSession
import test_pet_summon_session as summon_fixture
from test_pet_revive_intent import historical_records, be
from test_owner_pet_session import packet


class SyntheticQuoteBridge(StandaloneBridge):
    def _pet_revive_quote(self, level, tax):
        return {'fee': 1024, 'price_profile': 'synthetic-offline-only'}


class PetRevivePaymentTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await summon_fixture.PetSummonSessionTests.asyncSetUp(self)
        self.b.__class__ = SyntheticQuoteBridge
        self.aborted = False
        for body in historical_records():
            await self.b.on_packet(body, 101)
        await self.b.on_packet(be(5000), 102)
        self.b.world['map'] = '057'
        cell = self.b.latest[0]['cell']
        self.b.world['entities']['5:7'] = dict(kind=5, id=7, resource=28, cell=list(cell))
        await self.b.api_post('/api/pets/revive/open', dict(
            epoch=self.b.epoch, request_id='read', npc_key='5:7', expected_resource=28))
        await self.b.on_packet(b'\x9c\x07\0\x64', 103)
        for timer in self.timers:
            timer.close()
        self.timers.clear()
        self.frames.clear()
        self.sent = []
        original = self.b.client.send_guarded
        async def send(payload, guard):
            # Capture only the actual accepted write, not a rejected attempt.
            def record_guard():
                result = guard()
                if result:
                    self.sent.append(payload)
                return result
            return await original(payload, record_guard)
        self.b.client.send_guarded = send
        self.obj = dict(epoch=self.b.epoch, request_id='revive', pocket_slot=0,
                        expected_source=copy.deepcopy(self.b.world['pets']['1:0']),
                        expected_service=copy.deepcopy(self.b.pet_revive_flow.service),
                        expected_fee=1024, expected_gold=5000)

    async def asyncTearDown(self):
        await summon_fixture.PetSummonSessionTests.asyncTearDown(self)

    async def revive(self, obj=None):
        return await self.b.api_post('/api/pets/revive/one', self.obj if obj is None else obj)

    def status(self):
        return self.b.pet_revive_operation['status']

    async def confirmed(self):
        await self.b.on_packet(be(3976), 104)
        await self.b.on_packet(b'\xa4\0', 105)

    async def test_quotes_full_historical_candidates_and_default_provider_closed(self):
        state = self.b.state()['pet_revive_service']
        self.assertEqual(set(state), {'service', 'pending', 'uncertain', 'quotes', 'bulk_quote'})
        self.assertEqual(len(state['quotes']), 6)
        quote = state['quotes'][0]
        self.assertEqual(quote, dict(pocket_slot=0, source_generation=self.obj['expected_source']['generation'],
                                    level=16, fee=1024, price_profile='synthetic-offline-only', affordable=True))
        self.b._pet_revive_quote = lambda level, tax: PetRevivePaymentSession._pet_revive_quote(self.b, level, tax)
        self.assertEqual(self.b.state()['pet_revive_service']['quotes'], [])
        self.assertIsNotNone(self.b.state()['pet_revive_service']['service'])
        with self.assertRaises(ValueError):
            await self.revive()
        self.assertEqual(self.frames, [])

    async def test_production_provider_quotes_current_levels_tax_and_balance(self):
        self.b._pet_revive_quote = lambda level, tax: StandaloneBridge._pet_revive_quote(self.b, level, tax)
        state = self.b.state()
        caps = state['pet_revive_capabilities']['28']
        self.assertIs(caps['read_only'], False)
        self.assertIs(caps['single_revive'], True)
        rows = state['pet_revive_service']['quotes']
        self.assertEqual(len(rows), 6)
        for row in rows:
            base = {16: 1024, 35: 7247, 38: 8901}[row['level']]
            self.assertEqual(row['fee'], base)
            self.assertEqual(row['affordable'], base <= 5000)
            self.assertEqual(row['price_profile'], 't343-original-libm-levels-16-35-38-tax-u8-v1')
        await self.b.on_packet(be(0), 104)
        rows = self.b.state()['pet_revive_service']['quotes']
        self.assertTrue(all(row['affordable'] is False for row in rows))
        obj = copy.deepcopy(self.obj)
        obj['expected_gold'] = 0
        with self.assertRaises(ValueError):
            await self.revive(obj)
        self.assertEqual(self.sent, [])
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b._pet_revive_quote(17, 100)['fee'], 1191)
        self.assertIsNone(self.b._pet_revive_quote(17, 101))
        self.assertIsNone(self.b._pet_revive_quote(36, 100))
        self.assertEqual(self.b._pet_revive_quote(16, 125)['fee'], 1280)

    async def test_tax100_extension_requires_exact_current_debit_and_pet(self):
        self.b.__class__ = StandaloneBridge
        body = bytearray(historical_records()[0])
        struct.pack_into('<H', body, 36, 17)
        await self.b.on_packet(bytes(body), 104)
        state = self.b.state()['pet_revive_service']
        self.assertEqual(state['quotes'][0]['fee'], 1191)
        self.assertIsNone(state['bulk_quote'])  # maximum across 256 taxes is not proved
        self.obj.update(expected_source=copy.deepcopy(self.b.world['pets']['1:0']))
        with self.assertRaises(ValueError):
            await self.revive()
        self.assertEqual(self.sent, [])
        self.obj.update(expected_fee=1191)
        self.assertEqual((await self.revive())['status'], 'pending')
        await self.b.on_packet(be(3809), 105)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(b'\xa4\0', 106)
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertEqual(self.sent, [b'\x9f\x07\x64\0'])

    async def test_level_one_single_quote_requires_exact_gold_and_slot19(self):
        self.b.__class__ = StandaloneBridge
        body = bytearray(historical_records()[0])
        body[2] = 19
        struct.pack_into('<H', body, 3, 488)
        struct.pack_into('<H', body, 36, 1)
        await self.b.on_packet(bytes(body), 104)
        view = self.b.state()['pet_revive_service']
        price, = [r for r in view['quotes'] if r['pocket_slot'] == 19]
        self.assertEqual((price['level'], price['fee']), (1, 1))
        self.assertIsNone(view['bulk_quote'])
        self.obj.update(pocket_slot=19, expected_source=copy.deepcopy(self.b.world['pets']['1:19']))
        for fee in (True, 0, 2, 1024):
            with self.assertRaises(ValueError):
                await self.revive(dict(self.obj, expected_fee=fee))
        self.assertFalse(self.sent)
        self.obj.update(expected_fee=1)
        self.assertEqual((await self.revive())['status'], 'pending')
        await self.b.on_packet(be(4999), 105)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(b'\xa4\x13', 106)
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertEqual(self.sent, [b'\x9f\x07\x64\x13'])

    async def test_disagreeing_level36_accepts_neither_integer(self):
        self.b.__class__ = StandaloneBridge
        body = bytearray(historical_records()[0])
        struct.pack_into('<H', body, 36, 36)
        await self.b.on_packet(bytes(body), 104)
        await self.b.on_packet(be(10000), 105)
        state = self.b.state()['pet_revive_service']
        self.assertNotIn(0, [q['pocket_slot'] for q in state['quotes']])
        self.assertIsNone(state['bulk_quote'])
        for fee in (7775, 7776):
            with self.assertRaises(ValueError):
                await self.revive(dict(self.obj, expected_gold=10000, expected_fee=fee,
                                       expected_source=copy.deepcopy(self.b.world['pets']['1:0'])))
        self.assertEqual(self.sent, [])

    async def test_quote_recomputes_gold_pets_and_deduplicates_sse(self):
        await self.b.on_packet(be(100), 104)
        events = [e for e in self.b.events if e['type'] == 'pet_revive_service']
        self.assertTrue(all(not q['affordable'] for q in events[-1]['state']['quotes']))
        count = len(events)
        await self.b.on_packet(be(100), 105)
        self.assertEqual(len([e for e in self.b.events if e['type'] == 'pet_revive_service']), count)
        await self.b.on_packet(b'\x91\0', 106)
        self.assertNotIn(0, [q['pocket_slot'] for q in self.b.state()['pet_revive_service']['quotes']])

    async def test_malformed_provider_or_incomplete_state_never_enables_price(self):
        for value in (None, {}, {'fee': True, 'price_profile': 'x'}, {'fee': -1, 'price_profile': 'x'},
                      {'fee': 2**32, 'price_profile': 'x'}, {'fee': 0, 'price_profile': ''},
                      {'fee': 0, 'price_profile': ' '}, {'fee': 1, 'price_profile': 'x', 'trusted': True}):
            self.b._pet_revive_quote = lambda level, tax: value
            self.assertEqual(self.b.state()['pet_revive_service']['quotes'], [])
            with self.assertRaises(ValueError):
                await self.revive()
        del self.b._pet_revive_quote
        self.b.world['pets']['1:0']['hp'] -= 1
        self.assertEqual(self.b.state()['pet_revive_service']['quotes'], [])
        self.assertEqual(self.frames, [])

    async def test_exact_one_write_authoritative_be_then_a4_and_idempotent_receipt(self):
        before = copy.deepcopy(self.b.world['pets'])
        self.assertEqual((await self.revive())['status'], 'pending')
        self.assertEqual(self.sent, [b'\x9f\x07\x64\0'])
        self.assertEqual(self.b.state()['pet_revive_service']['quotes'], [])
        await self.b.on_packet(be(5000), 104)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(be(3976), 105)
        await self.b.on_packet(be(3976), 106)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(b'\xa4\0', 107)
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual(self.b.world['player']['gold'], 3976)
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 0)
        self.assertEqual(self.b.world['pets']['1:0']['origin'], before['1:0']['origin'])
        self.assertEqual({k: v for k, v in self.b.world['pets'].items() if k != '1:0'},
                         {k: v for k, v in before.items() if k != '1:0'})
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)
        operation_events = [e for e in self.b.events if e['type'] == 'pet_revive_operation']
        self.assertEqual([e['operation']['status'] for e in operation_events], ['pending', 'confirmed'])
        self.assertEqual(self.b.state()['pet_revive_operation'], operation_events[-1]['operation'])
        self.assertFalse(self.aborted)

    async def test_zero_fee_still_requires_received_be_and_a4(self):
        self.b._pet_revive_quote = lambda level, tax: dict(fee=0, price_profile='synthetic-zero')
        await self.revive({**self.obj, 'expected_fee': 0})
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(be(5000), 104)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(b'\xa4\0', 105)
        self.assertEqual(self.status(), 'confirmed')

    async def test_a4_without_be_conflicts_but_real_pet_still_updates(self):
        await self.revive()
        await self.b.on_packet(b'\xa4\0', 104)
        self.assertEqual(self.status(), 'conflict')
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 0)
        self.assertEqual(self.b.world['player']['gold'], 5000)
        self.assertTrue(self.aborted)

    async def test_unexpected_be_conflicts_without_refund_or_resend(self):
        await self.revive()
        await self.b.on_packet(be(3975), 104)
        self.assertEqual(self.status(), 'conflict')
        self.assertEqual(self.b.world['player']['gold'], 3975)
        self.assertEqual(len(self.frames), 1)
        self.assertTrue(self.aborted)

    async def test_same_source_bytes_new_generation_conflicts(self):
        await self.revive()
        await self.b.on_packet(historical_records()[0], 104)
        self.assertEqual(self.status(), 'conflict')
        self.assertGreater(self.b.world['pets']['1:0']['generation'], self.obj['expected_source']['generation'])
        self.assertTrue(self.aborted)

    async def test_unrelated_owner_events_are_observed_and_notice_is_not_rejection(self):
        await self.revive()
        await self.b.on_packet(b'\x90\0', 104)
        await self.b.on_packet(packet(slot=18), 105)
        self.assertEqual(self.status(), 'pending')
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')

    async def test_close_after_send_keeps_reservation_and_accepts_real_result(self):
        await self.revive()
        await self.b.api_post('/api/pets/revive/close', {'epoch': self.b.epoch, 'request_id': 'read'})
        self.assertIsNone(self.b.pet_revive_flow.service)
        with self.assertRaisesRegex(ValueError, '复活'):
            self.b.check_shop_idle()
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual(len(self.frames), 1)
        self.assertFalse(self.aborted)

    async def test_schema_strict_and_fee_is_recalculated_not_client_selected(self):
        for change in ({'epoch': True}, {'epoch': -1}, {'epoch': 2**53}, {'request_id': ''},
                       {'pocket_slot': False}, {'pocket_slot': 20}, {'expected_fee': 0},
                       {'expected_fee': True}, {'expected_fee': 1024.0}, {'expected_gold': 4999},
                       {'expected_source': {}}, {'expected_service': {}}, {'extra': 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.revive({**self.obj, **change})
        for key in self.obj:
            with self.assertRaises(ValueError):
                await self.revive({k: v for k, v in self.obj.items() if k != key})
        for key in ('generation', 'hp', 'projection_revision'):
            source = {**self.obj['expected_source'], key: float(self.obj['expected_source'][key])}
            with self.assertRaises(ValueError):
                await self.revive({**self.obj, 'expected_source': source})
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b.pet_revive_payment_requests, {})

    async def test_pending_blocks_all_shared_actions_including_service_reads(self):
        # Same synthetic 6A fixture as FireballSessionTests; derive the
        # required identity through the real dispatcher before arming busy.
        await self.b.on_packet(struct.pack('<BHHBBB H5xHHB', 0x6a,
            (4 << 13) | (27 << 3), (89 << 5) | 5, 0,
            *self.b.latest[0]['cell'], 5, 100, 100, 0), 101)
        target = self.b.world['entities']['4:27']
        attack = dict(target='4:27', expected_target={k: target[k]
                      for k in ('resource', 'entry_generation')})
        await self.revive()
        for path, body in [('/api/move', {'targets': [[10, 10]]}), ('/api/attack', attack), ('/api/stop', {}),
                           ('/api/pickup', {}), ('/api/core/pickup', {}), ('/api/inventory/move', {}),
                           ('/api/inventory/use-hp', {}), ('/api/npc/open', {}), ('/api/npc/select', {}),
                           ('/api/resync', {}),
                           ('/api/pets/revive/open', dict(request_id='other', npc_key='5:7', expected_resource=28)),
                           ('/api/shop/open', dict(request_id='shop', npc_key='5:7', expected_resource=66)),
                           ('/api/skill/self-heal', dict(request_id='heal', expected={'skill': 6, 'level': 5}))]:
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, '复活'):
                await self.b.api_post(path, {'epoch': self.b.epoch, **body})
        # Summon/recall/pocket move and reward share this exact common gate;
        # their schema validation can precede it without sending anything.
        with self.assertRaisesRegex(ValueError, '复活'):
            self.b._pet_summon_other_idle()
        with self.assertRaisesRegex(ValueError, '复活'):
            self.b._starter_reward_other_idle()
        self.assertEqual(len(self.frames), 1)

    async def test_reverse_busy_and_complete_barriers_reject_before_reservation(self):
        for owner, name, value in [(self.b, 'inventory_intent', object()), (self.b, 'skill_intent', object()),
                                  (self.b, 'shop_purchase_intent', object()), (self.b, 'pending', {}),
                                  (self.b.dialog_session, 'pending', {}), (self.b.dialog_session, 'uncertain', True),
                                  (self.b.shop_session, 'pending', {}), (self.b.shop_session, 'uncertain', True),
                                  (self.b, 'ready', False), (self.b, 'loaded', False)]:
            old = getattr(owner, name)
            setattr(owner, name, value)
            with self.subTest(name=name), self.assertRaises(ValueError):
                await self.revive()
            setattr(owner, name, old)
        for section in REQUIRED:
            self.b.seen.remove(section)
            with self.assertRaises(ValueError):
                await self.revive()
            self.b.seen.add(section)
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b.pet_revive_payment_requests, {})

    async def test_write_lock_rechecks_full_snapshot_service_quote_gold_npc_and_readiness(self):
        changes = ('source', 'other_pet', 'public_row', 'service', 'close', 'fee', 'profile',
                   'gold', 'entity', 'position', 'ready', 'busy', 'snapshot', 'motion')
        for change in changes:
            h = PetRevivePaymentTests()
            await h.asyncSetUp()
            zone = h.b.client.zone
            await zone.lock.acquire()
            request = asyncio.create_task(h.revive())
            try:
                while h.b.pet_revive_payment_pending is None:
                    await asyncio.sleep(0)
                operation = h.b.pet_revive_payment_pending
                if change == 'source':
                    await h.b.on_packet(historical_records()[0], 104)
                elif change == 'other_pet':
                    await h.b.on_packet(packet(slot=18), 104)
                elif change == 'public_row': h.b.world['pets']['1:0']['hp'] -= 1
                elif change == 'service': h.b.pet_revive_flow.service['tax_ratio_raw'] = 101
                elif change == 'close': h.b.pet_revive_flow.close()
                elif change == 'fee': h.b._pet_revive_quote = lambda level, tax: dict(fee=1, price_profile='synthetic-offline-only')
                elif change == 'profile': h.b._pet_revive_quote = lambda level, tax: dict(fee=1024, price_profile='changed')
                elif change == 'gold': h.b.world['player']['gold'] -= 1
                elif change == 'entity': h.b.world['entities']['5:7'] = copy.deepcopy(h.b.world['entities']['5:7'])
                elif change == 'position': h.b.world['entities']['5:7']['cell'][0] += 1
                elif change == 'ready': h.b.ready = False
                elif change == 'busy': h.b.inventory_intent = object()
                elif change == 'snapshot': h.b.world['pets_snapshot_complete'] = False
                elif change == 'motion': h.b.motion_proof = False
                zone.lock.release()
                with self.subTest(change=change):
                    self.assertEqual((await request)['status'], 'unconfirmed')
                    self.assertFalse(operation['write_started'])
                    self.assertEqual(h.sent, [])
                    self.assertEqual(h.frames, [])
                    self.assertTrue(h.aborted)
            finally:
                if zone.lock.locked(): zone.lock.release()
                if not request.done():
                    request.cancel()
                    await asyncio.gather(request, return_exceptions=True)
                await h.asyncTearDown()

    async def test_late_drain_error_preserves_confirmation(self):
        async def drain():
            await self.confirmed()
            raise OSError('synthetic late drain')
        self.drain_hook = drain
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertEqual(self.timers, [])
        self.assertFalse(self.aborted)

    async def test_partial_timeout_seals_unconfirmed_and_keeps_real_balance(self):
        await self.revive()
        await self.b.on_packet(be(3976), 104)
        with patch('pet_revive_payment_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertEqual(self.b.world['player']['gold'], 3976)
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 1)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_send_timeout_and_cancellation_seal_receipt(self):
        entered = asyncio.Event()
        async def drain():
            entered.set()
            await asyncio.Future()
        self.drain_hook = drain
        request = asyncio.create_task(self.revive())
        await entered.wait()
        request.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await request
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_full68_keeps_real_inventory_then_recovers(self):
        await self.revive()
        await self.b.on_packet(b'\x68\0\0', 104)
        self.assertEqual(self.b.world['inventory']['pocket'], {})
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertFalse(self.b.world['pets_snapshot_complete'])
        self.assertTrue(self.aborted)

    async def test_npc_invalidation_after_local_close_still_recovers_payment(self):
        await self.revive()
        self.b.pet_revive_flow.close()
        self.b.invalidate_pet_revive_npc('5:7')
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_non_be_balance_change_cannot_be_hidden_by_next_packet(self):
        await self.revive()
        self.b.world['player']['gold'] = 3976  # Explicit bad-adapter synthetic input.
        await self.b.on_packet(b'\x01', 104)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_transition_seals_old_epoch_and_old_timer_never_aborts_replacement(self):
        await self.revive()
        old_epoch = self.b.epoch
        old = self.b.pet_revive_payment_requests['revive']
        self.b.begin_transition(200)
        self.assertEqual(old['result']['status'], 'unconfirmed')
        self.assertIsNone(self.b.state()['pet_revive_operation'])
        self.aborted = False
        count = len(self.b.events)
        with patch('pet_revive_payment_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(len(self.b.events), count)
        self.assertFalse(self.aborted)
        for event in self.b.events:
            if event['type'] == 'pet_revive_operation':
                self.assertEqual(event['epoch'], old_epoch)
                self.assertEqual(event['operation']['epoch'], old_epoch)

    async def test_stale_context_drain_returns_terminal_without_new_world_event_or_abort(self):
        for field in ('epoch', 'entry_generation', 'world', 'client', 'zone', 'owner_pet_context', 'flow'):
            h = PetRevivePaymentTests()
            await h.asyncSetUp()
            try:
                entered, release = asyncio.Event(), asyncio.Event()
                async def drain():
                    entered.set()
                    await release.wait()
                    raise OSError('old drain')
                h.drain_hook = drain
                request = asyncio.create_task(h.revive())
                await entered.wait()
                if field == 'flow': h.b.pet_revive_flow = copy.deepcopy(h.b.pet_revive_flow)
                else: summon_fixture.PetSummonSessionTests.replace_context(h, field)
                state, count = copy.deepcopy(h.b.world), len(h.b.events)
                release.set()
                with self.subTest(field=field):
                    self.assertEqual((await request)['status'], 'unconfirmed')
                    self.assertEqual(h.b.world, state)
                    self.assertEqual(len(h.b.events), count)
                    self.assertFalse(h.aborted)
                    self.assertEqual(len(h.frames), 1)
            finally:
                await h.asyncTearDown()

    async def test_256_receipts_not_evicted_and_changed_reuse_rejected(self):
        await self.revive()
        await self.confirmed()
        with self.assertRaises(ValueError):
            await self.revive({**self.obj, 'expected_fee': 0})
        self.b.pet_revive_payment_requests.update({str(i): {} for i in range(255)})
        with self.assertRaises(ValueError):
            await self.revive({**self.obj, 'request_id': 'next'})
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_actual_new_entry_preserves_only_same_character_terminal_history(self):
        await self.revive()
        old_epoch = self.b.epoch
        self.b.begin_transition(200)
        last = copy.deepcopy(self.b.last_pet_revive_operation)
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        entry = next(bytes.fromhex(body) for body in fixture['entry_packets'] if body.startswith('66'))
        await self.b.on_packet(entry, 201)
        operation = self.b.state()['pet_revive_operation']
        self.assertEqual(operation, {**last, 'prior_session': True})
        self.assertEqual(operation['status'], 'unconfirmed')
        self.assertEqual(operation['epoch'], old_epoch)
        self.assertEqual(self.b.pet_revive_payment_requests, {})
        self.aborted = False
        before = copy.deepcopy(self.b.state()['pet_revive_operation'])
        with patch('pet_revive_payment_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(self.b.state()['pet_revive_operation'], before)
        self.assertEqual(self.b.last_pet_revive_operation, last)
        self.assertFalse(self.aborted)
        self.b.world['player']['name'] = 'synthetic-other-character'
        self.b.reset_pet_revive_entry()
        self.assertIsNone(self.b.state()['pet_revive_operation'])
        self.assertEqual(self.b.last_pet_revive_operation, last)
        self.assertEqual(self.sent, [b'\x9f\x07\x64\0'])

    async def test_snapshot_recovers_earlier_receipt_after_another_tab_starts(self):
        await self.revive()
        await self.confirmed()
        obj = copy.deepcopy(self.obj)
        obj.update(request_id='another-tab', pocket_slot=1,
                   expected_source=copy.deepcopy(self.b.world['pets']['1:1']),
                   expected_gold=3976)
        await self.revive(obj)
        view = self.b.state()
        receipts = view['pet_revive_operations']
        self.assertEqual([(r['request_id'], r['status']) for r in receipts],
                         [('revive', 'confirmed'), ('another-tab', 'pending')])
        self.assertEqual(view['pet_revive_operation']['request_id'], 'another-tab')
        self.assertNotIn('intent', receipts[0])
        self.assertNotIn('expected_source', receipts[0])
        self.assertEqual(set(receipts[0]), set(view['pet_revive_operation']))
        receipts[0]['status'] = 'conflict'
        self.assertEqual(self.b.pet_revive_operations_view()[0]['status'], 'confirmed')
        await self.b.on_packet(be(2952), 106)
        await self.b.on_packet(b'\xa4\1', 107)
        self.assertEqual([r['status'] for r in self.b.pet_revive_operations_view()],
                         ['confirmed', 'confirmed'])
        self.b.epoch += 1
        self.assertEqual(self.b.pet_revive_operations_view(), [])
        self.b.reset_pet_revive_entry()
        self.assertEqual(self.b.pet_revive_payment_requests, {})
        self.assertEqual(self.b.pet_revive_operations_view(), [])

    async def test_owner6e_applies_then_unconfirmed_without_replaying_unsupported_event(self):
        await self.b.on_packet(packet(storage=0, slot=2), 104)
        await self.revive()
        identity = (2 << 13) | self.b.world['player']['entity_id']
        await self.b.on_packet(struct.pack('<BHB7B', 0x6e, identity, 1, *([0] * 7)), 105)
        self.assertEqual(self.b.world['pets']['0:2']['hp'], 0)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_send_deadline_returns_unconfirmed_receipt_after_write(self):
        async def drain():
            await asyncio.Future()
        self.drain_hook = drain
        with patch('pet_revive_payment_session.SEND_TIMEOUT', .001):
            result = await self.revive()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.last_pet_revive_operation, result)

    async def test_range16_is_inclusive_and_greater_distance_has_no_quote_or_write(self):
        entity = self.b.world['entities']['5:7']
        self.b.latest[0]['cell'] = [entity['cell'][0] - 16, entity['cell'][1]]
        self.b.latest[0]['target'] = list(self.b.latest[0]['cell'])
        self.assertEqual(len(self.b.state()['pet_revive_service']['quotes']), 6)
        self.b.latest[0]['cell'][0] -= 1
        self.b.latest[0]['target'] = list(self.b.latest[0]['cell'])
        self.assertEqual(self.b.state()['pet_revive_service']['quotes'], [])
        with self.assertRaises(ValueError):
            await self.revive()
        self.assertEqual(self.frames, [])

    async def test_actual_npc_removal_preserves_entity_update_then_recovers(self):
        await self.revive()
        await self.b.on_packet(struct.pack('<BH', 0x6d, (5 << 13) | (7 << 3)), 104)
        self.assertNotIn('5:7', self.b.world['entities'])
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_service_replacement_before_a4_cannot_confirm_but_assets_still_apply(self):
        await self.revive()
        await self.b.on_packet(be(3976), 104)
        self.b.pet_revive_flow.service['revision'] += 1
        await self.b.on_packet(b'\xa4\0', 105)
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 0)
        self.assertEqual(self.b.world['player']['gold'], 3976)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)


if __name__ == '__main__':
    unittest.main()
