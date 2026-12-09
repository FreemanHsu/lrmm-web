"""Offline C7 adapter with real lifecycle, dispatcher and Connection locks.

Synthetic verified prices and historical sanitized pocket records only. The
pure model is a separate T1111 delivery; no fake model is installed here.
Root owns the final Scroll/All MRO and API/state wiring integration.
"""
import _paths
import asyncio
import copy
import json
import unittest
from unittest.mock import patch

from standalone import StandaloneBridge
from pet_revive_all_session import PetReviveAllSession
import test_standalone
import test_pet_revive_payment_session as payment_fixture
import test_pet_summon_session as summon_fixture
from test_pet_revive_intent import historical_records, be
from test_owner_pet_session import packet


class BulkBridge(StandaloneBridge, PetReviveAllSession):
    # Test-only insertion yields Scroll -> All -> Payment without editing the
    # shared product MRO. The new API is called directly on this real bridge.
    def _pet_revive_quote(self, level, tax):
        return dict(fee=100 + tax, price_profile='synthetic-bulk-only')


class PetReviveAllSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', BulkBridge), \
                patch.object(payment_fixture, 'SyntheticQuoteBridge', BulkBridge):
            await payment_fixture.PetRevivePaymentTests.asyncSetUp(self)
        await self.b.on_packet(be(50000), 104)
        self.one = dict(self.obj, expected_fee=200, expected_gold=50000)
        self.obj = self.intent()

    async def asyncTearDown(self):
        await payment_fixture.PetRevivePaymentTests.asyncTearDown(self)

    def intent(self, request_id='bulk'):
        quote = self.b.pet_revive_service_view()['bulk_quote']
        return dict(epoch=self.b.epoch, request_id=request_id,
                    expected_service=copy.deepcopy(self.b.pet_revive_flow.service),
                    expected_pockets=[copy.deepcopy(self.b.world['pets'].get(f'1:{i}')) for i in range(20)],
                    expected_quotes=copy.deepcopy(quote['targets']), expected_gold=quote['gold_before'],
                    maximum_total_fee=quote['maximum_total_fee'])

    async def revive(self, obj=None):
        return await self.b.revive_all_pets(self.obj if obj is None else obj)

    def status(self):
        return self.b.pet_revive_all_operation_view()['status']

    async def confirm_targets(self, slots=None):
        slots = [row['pocket_slot'] for row in self.obj['expected_quotes']] if slots is None else slots
        for slot in slots:
            await self.b.on_packet(be(self.b.world['player']['gold'] - 200), 110)
            await self.b.on_packet(bytes([0xa4, slot]), 111)

    async def test_complete_quotes_bound_budget_and_local_price_reuse(self):
        quote = self.b.pet_revive_service_view()['bulk_quote']
        self.assertEqual([r['pocket_slot'] for r in quote['targets']], list(range(6)))
        self.assertEqual((quote['quoted_total'], quote['maximum_total_fee']), (1200, 2130))
        self.assertIs(quote['affordable'], True)
        calls = []
        def provider(level, tax):
            calls.append((level, tax))
            return dict(fee=tax, price_profile='fresh')
        self.b._pet_revive_quote = provider
        _, changed = self.b._pet_revive_all_candidates()
        self.assertEqual(len(calls), 256 * len({r['level'] for r in quote['targets']}))
        self.assertEqual(changed['quoted_total'], 600)
        await self.b.on_packet(be(1529), 105)
        self.assertFalse(self.b.pet_revive_service_view()['bulk_quote']['affordable'])
        self.assertEqual(self.frames, [])

    async def test_unsupported_candidate_cannot_be_skipped_or_break_query(self):
        original = self.b._pet_revive_quote
        level = self.obj['expected_quotes'][1]['level']
        self.b._pet_revive_quote = lambda current, tax: None if current == level else original(current, tax)
        state = self.b.pet_revive_service_view()
        self.assertIsNotNone(state['service'])
        self.assertIsNone(state['bulk_quote'])
        self.assertLess(len(state['quotes']), 6)
        with self.assertRaises(ValueError):
            await self.revive()
        self.assertEqual(self.frames, [])

    async def test_malformed_maximum_profile_and_u32_sum_disable_bulk_only(self):
        values = [None, {'fee': True, 'price_profile': 'x'}, {'fee': 1.0, 'price_profile': 'x'},
                  {'fee': 2**32, 'price_profile': 'x'}, {'fee': 1, 'price_profile': ''},
                  {'fee': 1, 'price_profile': 'x', 'extra': True},
                  {'fee': 1, 'price_profile': 'changed'}, {'fee': 0xffffffff, 'price_profile': 'x'}]
        for value in values:
            self.b._pet_revive_quote = lambda level, tax: value if tax == 255 else dict(fee=200, price_profile='x')
            with self.subTest(value=value):
                self.assertIsNone(self.b.pet_revive_service_view()['bulk_quote'])
                self.assertIsNotNone(self.b.pet_revive_service_view()['service'])
        self.assertEqual(self.frames, [])

    async def test_mixed_level_profiles_cannot_publish_an_unsubmittable_quote(self):
        self.b._pet_revive_quote = lambda level, tax: dict(fee=200, price_profile=f'level-{level}')
        state = self.b.pet_revive_service_view()
        self.assertIsNone(state['bulk_quote'])
        self.assertEqual(len(state['quotes']), 6)
        with self.assertRaises(ValueError):
            await self.revive()
        self.assertEqual(self.frames, [])

    async def test_schema_full20_and_fee_are_exact_preimages(self):
        for change in ({'epoch': True}, {'request_id': ''}, {'extra': 1}, {'expected_pockets': []},
                       {'expected_quotes': self.obj['expected_quotes'][:-1]},
                       {'maximum_total_fee': 2131}, {'maximum_total_fee': 2130.0},
                       {'expected_gold': False}, {'expected_service': {}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.revive({**self.obj, **change})
        for key in self.obj:
            with self.assertRaises(ValueError):
                await self.revive({k: v for k, v in self.obj.items() if k != key})
        for slot in (0, 18, 19):
            obj = copy.deepcopy(self.obj)
            obj['expected_pockets'][slot] = None if obj['expected_pockets'][slot] else {}
            with self.assertRaises(ValueError):
                await self.revive(obj)
        obj = copy.deepcopy(self.obj)
        obj['expected_pockets'][0]['generation'] = float(obj['expected_pockets'][0]['generation'])
        with self.assertRaises(ValueError):
            await self.revive(obj)
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b.pet_revive_all_requests, {})

    async def test_write_pairs_progress_sse_deepcopy_and_cached_terminal(self):
        result = await self.revive()
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(self.sent, [b'\xc7\x07\x64'])
        self.assertEqual(self.b.pet_revive_service_view()['quotes'], [])
        self.assertIsNone(self.b.pet_revive_service_view()['bulk_quote'])
        await self.confirm_targets([0])
        progress = self.b.pet_revive_all_operation_view()
        self.assertEqual(progress['targets'][0]['status'], 'confirmed')
        self.assertEqual(progress['confirmed_total_fee'], 200)
        self.assertTrue(progress['partial_observed'])
        self.assertEqual(progress['status'], 'pending')
        progress['targets'][0]['status'] = 'conflict'
        self.assertEqual(self.b.pet_revive_all_operations_view()[0]['targets'][0]['status'], 'confirmed')
        await self.confirm_targets(list(range(1, 6)))
        self.assertEqual(self.status(), 'confirmed')
        self.assertIsNone(self.b.pet_revive_all_pending)
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)
        events = [e['operation'] for e in self.b.events if e['type'] == 'pet_revive_all_operation']
        self.assertEqual(events[-1]['status'], 'confirmed')
        self.assertTrue(any(e['pending_gold'] is not None for e in events))
        self.assertFalse(self.aborted)

    async def test_nonprefix_partial_timeout_preserves_actual_progress(self):
        await self.revive()
        await self.confirm_targets([2, 5])
        await self.b.on_packet(be(self.b.world['player']['gold'] - 200), 112)
        with patch('pet_revive_all_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        result = self.b.pet_revive_all_operation_view()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual([r['pocket_slot'] for r in result['targets'] if r['status'] == 'confirmed'], [2, 5])
        self.assertEqual(result['confirmed_total_fee'], 400)
        self.assertIsNotNone(result['pending_gold'])
        self.assertEqual(self.b.world['player']['gold'], 49400)
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_actual_mismatched_fee_a4_retained_conflict(self):
        await self.revive()
        await self.b.on_packet(be(49799), 110)
        await self.b.on_packet(b'\xa4\0', 111)
        row = self.b.pet_revive_all_operation_view()['targets'][0]
        self.assertEqual((self.status(), row['status'], row['fee'], row['observed_debit']),
                         ('conflict', 'conflict', 200, 201))
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 0)
        self.assertTrue(self.aborted)

    async def test_close_keeps_lock_and_result_no_overall_notice_rejection(self):
        await self.revive()
        await self.b.api_post('/api/pets/revive/close', dict(epoch=self.b.epoch, request_id='read'))
        self.assertIsNone(self.b.pet_revive_flow.service)
        with self.assertRaises(ValueError):
            self.b.check_shop_idle()
        await self.b.on_packet(b'\xf3\x09\0\0', 110)
        self.assertEqual(self.status(), 'pending')
        await self.confirm_targets()
        self.assertEqual(self.status(), 'confirmed')

    async def test_one_all_and_shared_actions_are_mutually_exclusive(self):
        await self.revive()
        with self.assertRaises(ValueError):
            await self.b.revive_one_pet(self.one)
        for method in (self.b.check_shop_idle, self.b._pet_summon_other_idle, self.b._starter_reward_other_idle):
            with self.assertRaises(ValueError):
                method()
        self.assertEqual(self.sent, [b'\xc7\x07\x64'])

    async def test_one_pending_blocks_bulk_then_cross_kind_id_stays_reserved(self):
        await self.b.revive_one_pet({**self.one, 'request_id': 'bulk'})
        with self.assertRaises(ValueError):
            await self.revive({**self.obj, 'request_id': 'new'})
        await self.b.on_packet(be(49800), 110)
        await self.b.on_packet(b'\xa4\0', 111)
        with self.assertRaisesRegex(ValueError, '编号'):
            await self.revive(self.intent('bulk'))
        self.assertEqual(self.sent, [b'\x9f\x07\x64\0'])

    async def test_queued_full_source_service_price_balance_identity_guards(self):
        for change in ('source', 'alive', 'empty', 'public', 'service', 'close', 'max_fee',
                       'profile', 'gold', 'entity', 'position', 'ready', 'busy', 'motion', 'scroll'):
            h = PetReviveAllSessionTests()
            await h.asyncSetUp()
            zone = h.b.client.zone
            await zone.lock.acquire()
            request = asyncio.create_task(h.revive())
            try:
                while h.b.pet_revive_all_pending is None:
                    await asyncio.sleep(0)
                operation = h.b.pet_revive_all_pending
                if change == 'source': await h.b.on_packet(historical_records()[0], 110)
                elif change == 'alive': await h.b.on_packet(packet(slot=19), 110)
                elif change == 'empty': await h.b.on_packet(packet(slot=18), 110)
                elif change == 'public': h.b.world['pets']['1:0']['hp'] -= 1
                elif change == 'service': h.b.pet_revive_flow.service['revision'] += 1
                elif change == 'close': h.b.pet_revive_flow.close()
                elif change == 'max_fee': h.b._pet_revive_quote = lambda level, tax: dict(fee=356 if tax == 255 else 100 + tax, price_profile='synthetic-bulk-only')
                elif change == 'profile': h.b._pet_revive_quote = lambda level, tax: dict(fee=100 + tax, price_profile='changed')
                elif change == 'gold': h.b.world['player']['gold'] -= 1
                elif change == 'entity': h.b.world['entities']['5:7'] = copy.deepcopy(h.b.world['entities']['5:7'])
                elif change == 'position': h.b.world['entities']['5:7']['cell'][0] += 1
                elif change == 'ready': h.b.ready = False
                elif change == 'busy': h.b.inventory_intent = object()
                elif change == 'motion': h.b.motion_proof = False
                elif change == 'scroll': h.b.pet_revive_scroll_pending = object()
                if change == 'scroll':
                    # Keep the real scroll phase hook from treating our gate-only
                    # sentinel as an actual registered scroll operation.
                    original_recover = h.b._recover_pet_revive_payment
                    def recover(op):
                        h.b.pet_revive_scroll_pending = None
                        original_recover(op)
                    h.b._recover_pet_revive_payment = recover
                zone.lock.release()
                with self.subTest(change=change):
                    self.assertEqual((await request)['status'], 'unconfirmed')
                    self.assertFalse(operation['write_started'])
                    self.assertEqual(h.frames, [])
                    self.assertTrue(h.aborted)
            finally:
                if zone.lock.locked(): zone.lock.release()
                if not request.done():
                    request.cancel()
                    await asyncio.gather(request, return_exceptions=True)
                await h.asyncTearDown()

    async def test_request_lock_queued_bulk_claims_id_before_one(self):
        await self.b.request_lock.acquire()
        bulk = asyncio.create_task(self.revive())
        one = asyncio.create_task(self.b.revive_one_pet({**self.one, 'request_id': 'bulk'}))
        await asyncio.sleep(0)
        async def drain():
            await self.confirm_targets()
        self.drain_hook = drain
        self.b.request_lock.release()
        self.assertEqual((await bulk)['status'], 'confirmed')
        with self.assertRaisesRegex(ValueError, '编号'):
            await one
        self.assertEqual(self.sent, [b'\xc7\x07\x64'])

    async def test_request_lock_queued_last_capacity_and_self_reserved_one_guard(self):
        self.b.pet_revive_payment_requests.update({f'old{i}': {} for i in range(255)})
        await self.b.request_lock.acquire()
        bulk = asyncio.create_task(self.revive())
        one = asyncio.create_task(self.b.revive_one_pet(self.one))
        await asyncio.sleep(0)
        async def drain():
            await self.confirm_targets()
        self.drain_hook = drain
        self.b.request_lock.release()
        self.assertEqual((await bulk)['status'], 'confirmed')
        with self.assertRaisesRegex(ValueError, '上限'):
            await one
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)

        h = PetReviveAllSessionTests()
        await h.asyncSetUp()
        try:
            h.b.pet_revive_all_requests.update({f'old{i}': {} for i in range(255)})
            await h.b.client.zone.lock.acquire()
            request = asyncio.create_task(h.b.revive_one_pet(h.one))
            while h.b.pet_revive_payment_pending is None:
                await asyncio.sleep(0)
            self.assertEqual(len(h.b.pet_revive_all_requests) + len(h.b.pet_revive_payment_requests), 256)
            h.b.client.zone.lock.release()
            self.assertEqual((await request)['status'], 'pending')
            self.assertEqual(h.sent, [b'\x9f\x07\x64\0'])
        finally:
            await h.asyncTearDown()

    async def test_late_drain_error_does_not_erase_terminal(self):
        async def drain():
            await self.confirm_targets()
            raise OSError('synthetic late failure')
        self.drain_hook = drain
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(self.timers, [])

    async def test_cancellation_unknown_no_retry(self):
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
        self.assertEqual(len(self.frames), 1)
        self.assertTrue(self.aborted)

    async def test_replacement_context_never_mutated_or_aborted_by_old_drain(self):
        for field in ('epoch', 'entry_generation', 'world', 'client', 'zone', 'owner_pet_context', 'flow'):
            h = PetReviveAllSessionTests()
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
            finally:
                await h.asyncTearDown()

    async def test_entry_history_only_same_character_and_no_snapshot_ack(self):
        await self.revive()
        await self.confirm_targets([0])
        old_epoch = self.b.epoch
        self.b.begin_transition(200)
        last = copy.deepcopy(self.b.last_pet_revive_all_operation)
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        entry = next(bytes.fromhex(body) for body in fixture['entry_packets'] if body.startswith('66'))
        await self.b.on_packet(entry, 201)
        self.assertEqual(self.b.pet_revive_all_operation_view(), {**last, 'prior_session': True})
        self.assertEqual(last['epoch'], old_epoch)
        self.assertEqual(last['status'], 'unconfirmed')
        self.assertEqual(self.b.pet_revive_all_requests, {})
        self.aborted = False
        with patch('pet_revive_all_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertFalse(self.aborted)
        self.assertEqual(self.b.last_pet_revive_all_operation, last)
        self.b.world['player']['name'] = 'synthetic-other'
        self.b.reset_pet_revive_entry()
        self.assertIsNone(self.b.pet_revive_all_operation_view())

    async def test_npc_invalidation_and_unrouted_asset_changes_recover(self):
        await self.revive()
        self.b.pet_revive_flow.close()
        self.b.invalidate_pet_revive_npc('5:7')
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_matching_52_invalidates_without_inventing_bulk_rejection(self):
        await self.revive()
        await self.b.on_packet(b'\x52\0\x07', 110)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_direct_new66_archives_removed_pending_after_owner_reset(self):
        await self.revive()
        await self.confirm_targets([0])
        old = self.b.pet_revive_all_pending
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        entry = next(bytes.fromhex(body) for body in fixture['entry_packets'] if body.startswith('66'))
        await self.b.on_packet(entry, 201)
        result = self.b.pet_revive_all_operation_view()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertTrue(result['prior_session'])
        self.assertEqual(result['targets'][0]['status'], 'confirmed')
        self.assertEqual(old['receipt']['result']['status'], 'unconfirmed')
        self.assertIsNone(self.b.pet_revive_all_pending)
        self.assertEqual(self.b.pet_revive_all_requests, {})
        self.aborted = False
        count = len(self.b.events)
        with patch('pet_revive_all_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(self.b.pet_revive_all_operation_view(), result)
        self.assertEqual(len(self.b.events), count)
        self.assertFalse(self.aborted)

    async def test_owner_then_scroll_reset_keeps_unknown_history_without_old_publish(self):
        await self.revive()
        await self.confirm_targets([0])
        old = self.b.pet_revive_all_pending
        self.b.reset_owner_pet_entry()
        count = len([e for e in self.b.events if e['type'] == 'pet_revive_all_operation'])
        self.b.reset_pet_revive_entry()
        result = self.b.pet_revive_all_operation_view()
        self.assertIsNotNone(result)
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertTrue(result['prior_session'])
        self.assertEqual(result['targets'][0]['status'], 'confirmed')
        self.assertEqual(old['receipt']['result']['status'], 'unconfirmed')
        self.assertEqual(len([e for e in self.b.events if e['type'] == 'pet_revive_all_operation']), count)

    async def test_unrouted_balance_change_stops_at_next_packet_boundary(self):
        await self.revive()
        self.b.world['player']['gold'] -= 1
        await self.b.on_packet(b'\x01', 110)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)


if __name__ == '__main__':
    unittest.main()
