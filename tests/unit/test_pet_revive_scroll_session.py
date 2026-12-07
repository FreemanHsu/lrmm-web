"""Offline real dispatcher/write-lock checks; all C3/A4/85 traffic is synthetic.

Historical sanitized entry/pet records are reused. No sockets, credentials,
server consumption, persistence inference, or NPC pricing is involved.
"""
import _paths
import asyncio
import copy
import json
import struct
import unittest
from unittest.mock import patch

import test_pet_summon_session as summon_fixture
from test_pet_revive_intent import historical_records
from test_pet_revive_scroll import update, be
from test_owner_pet_session import packet
from standalone import REQUIRED


class PetReviveScrollSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await summon_fixture.PetSummonSessionTests.asyncSetUp(self)
        self.aborted = False
        for body in historical_records():
            await self.b.on_packet(body, 101)
        await self.b.on_packet(be(0), 102)
        await self.b.on_packet(update(10), 103)
        self.frames.clear()
        self.sent = []
        original = self.b.client.send_guarded

        async def send(payload, guard):
            def record_guard():
                accepted = guard()
                if accepted:
                    self.sent.append(payload)
                return accepted
            return await original(payload, record_guard)

        self.b.client.send_guarded = send
        self.obj = dict(epoch=self.b.epoch, request_id='scroll', item_slot=2, pocket_slot=0,
                        expected_item=copy.deepcopy(self.b.world['inventory']['pocket']['2']),
                        expected_source=copy.deepcopy(self.b.world['pets']['1:0']), expected_gold=0)

    async def asyncTearDown(self):
        await summon_fixture.PetSummonSessionTests.asyncTearDown(self)

    async def revive(self, obj=None):
        return await self.b.api_post('/api/pets/revive/scroll', self.obj if obj is None else obj)

    def status(self):
        return self.b.pet_revive_scroll_operation_view()['status']

    async def confirmed(self, count=9, slot=0):
        await self.b.on_packet(bytes((0xa4, slot)), 104)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(update(count), 105)

    async def test_no_npc_no_gold_one_write_then_actual_a4_85_and_receipt(self):
        before = copy.deepcopy(self.b.world['pets'])
        self.assertIsNone(self.b.pet_revive_flow.service)
        self.assertEqual((await self.revive())['status'], 'pending')
        self.assertEqual(self.sent, [b'\xc3\x01\0\x02'])
        self.assertEqual(self.b.world['pets'], before)
        self.assertEqual(self.b.world['inventory']['pocket']['2']['count'], 10)
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual(self.b.world['inventory']['pocket']['2']['count'], 9)
        self.assertEqual(self.b.world['player']['gold'], 0)
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 0)
        self.assertEqual(self.b.world['pets']['1:0']['origin'], before['1:0']['origin'])
        self.assertEqual({k: v for k, v in self.b.world['pets'].items() if k != '1:0'},
                         {k: v for k, v in before.items() if k != '1:0'})
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertEqual(len(self.frames), 1)
        events = [e for e in self.b.events if e['type'] == 'pet_revive_scroll_operation']
        self.assertEqual([e['operation']['status'] for e in events], ['pending', 'confirmed'])
        self.assertEqual(self.b.state()['pet_revive_scroll_operation'], events[-1]['operation'])
        self.assertFalse(self.aborted)
        self.assertIsNone(self.b.pet_revive_operation_view())

    async def test_single_scroll_requires_actual_clear_slot(self):
        await self.b.on_packet(update(1), 104)
        self.obj['expected_item'] = copy.deepcopy(self.b.world['inventory']['pocket']['2'])
        await self.revive()
        await self.confirmed(count=0)
        self.assertEqual(self.status(), 'confirmed')
        self.assertNotIn('2', self.b.world['inventory']['pocket'])

    async def test_reverse_85_conflicts_preserves_asset_and_latches_late_a4(self):
        await self.revive()
        await self.b.on_packet(update(9), 104)
        self.assertEqual(self.status(), 'conflict')
        self.assertEqual(self.b.world['inventory']['pocket']['2']['count'], 9)
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 1)
        await self.b.on_packet(b'\xa4\0', 105)
        self.assertEqual(self.status(), 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_equal_balance_and_inventory_and_unrelated_pet_are_not_proof(self):
        await self.revive()
        await self.b.on_packet(be(0), 104)
        await self.b.on_packet(update(10), 105)
        await self.b.on_packet(packet(slot=18), 106)
        await self.b.on_packet(b'\x90\0', 107)
        self.assertEqual(self.status(), 'pending')
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')

    async def test_balance_change_conflicts_and_never_spends_or_refunds_gold(self):
        await self.revive()
        await self.b.on_packet(be(1), 104)
        self.assertEqual(self.status(), 'conflict')
        self.assertEqual(self.b.world['player']['gold'], 1)
        self.assertTrue(self.aborted)

    async def test_schema_complete_preimages_and_ordinary_item_only(self):
        changes = [{'epoch': True}, {'epoch': -1}, {'epoch': 2**53}, {'request_id': ''},
                   {'item_slot': True}, {'item_slot': 80}, {'pocket_slot': False}, {'pocket_slot': 20},
                   {'expected_gold': True}, {'expected_gold': 1}, {'expected_item': {}},
                   {'expected_source': {}}, {'extra': 1}]
        for key in ('generation', 'hp', 'projection_revision'):
            source = copy.deepcopy(self.obj['expected_source'])
            source[key] = float(source[key])
            changes.append({'expected_source': source})
        for key in self.obj:
            with self.subTest(missing=key), self.assertRaises(ValueError):
                await self.revive({k: v for k, v in self.obj.items() if k != key})
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.revive({**self.obj, **change})
        row = self.b.world['inventory']['pocket']['2']
        for field, value in (('count', 0), ('count', 1000), ('item', 3704), ('option', 1),
                             ('option_level', 1), ('duration', 1), ('synergy', 1), ('synergy_level', 1)):
            old = row[field]
            row[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                await self.revive({**self.obj, 'expected_item': copy.deepcopy(row)})
            row[field] = old
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b.pet_revive_scroll_requests, {})

    async def test_readiness_and_shared_economic_gates_reject_before_receipt(self):
        for owner, name, value in ((self.b, 'ready', False), (self.b, 'loaded', False),
                                  (self.b, 'pending', {}), (self.b, 'inventory_intent', object()),
                                  (self.b, 'pet_revive_payment_pending', {}),
                                  (self.b, 'pet_summon_pending', {'receipt': {'result': {'kind': 'pet_summon'}}}),
                                  (self.b.dialog_session, 'uncertain', True),
                                  (self.b.shop_session, 'uncertain', True),
                                  (self.b.pet_revive_flow, 'uncertain', True)):
            old = getattr(owner, name)
            setattr(owner, name, value)
            try:
                with self.subTest(name=name), self.assertRaises(ValueError):
                    await self.revive()
            finally:
                setattr(owner, name, old)
        for section in REQUIRED:
            self.b.seen.remove(section)
            with self.assertRaises(ValueError):
                await self.revive()
            self.b.seen.add(section)
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b.pet_revive_scroll_requests, {})
        await self.revive()
        with self.assertRaisesRegex(ValueError, '卷轴'):
            self.b.check_shop_idle()
        with self.assertRaises(ValueError):
            await self.revive({**self.obj, 'request_id': 'another'})
        self.assertEqual((await self.revive())['status'], 'pending')
        self.assertEqual(len(self.frames), 1)

    async def test_write_lock_rechecks_full_inventory_owner_role_and_shared_gate(self):
        for change in ('source', 'other_pet', 'public', 'item', 'other_item', 'gold', 'role',
                       'ready', 'busy', 'payment', 'npc', 'pets_complete', 'skills_complete'):
            h = PetReviveScrollSessionTests()
            await h.asyncSetUp()
            zone = h.b.client.zone
            await zone.lock.acquire()
            request = asyncio.create_task(h.revive())
            try:
                while h.b.pet_revive_scroll_pending is None:
                    await asyncio.sleep(0)
                operation = h.b.pet_revive_scroll_pending
                if change == 'source': await h.b.on_packet(historical_records()[0], 104)
                elif change == 'other_pet': await h.b.on_packet(packet(slot=18), 104)
                elif change == 'public': h.b.world['pets']['1:0']['hp'] -= 1
                elif change == 'item': h.b.world['inventory']['pocket']['2']['count'] -= 1
                elif change == 'other_item': h.b.world['inventory']['equipment'].clear()
                elif change == 'gold': h.b.world['player']['gold'] = 1
                elif change == 'role': h.b.world['player']['hp'] -= 1
                elif change == 'ready': h.b.ready = False
                elif change == 'busy': h.b.inventory_intent = object()
                elif change == 'payment': h.b.pet_revive_payment_pending = {'receipt': {'result': {'status': 'confirmed'}}}
                elif change == 'npc': h.b.pet_revive_flow.uncertain = True
                elif change == 'pets_complete': h.b.world['pets_snapshot_complete'] = False
                elif change == 'skills_complete': h.b.world['skills_snapshot_complete'] = False
                zone.lock.release()
                with self.subTest(change=change):
                    self.assertEqual((await request)['status'], 'unconfirmed')
                    self.assertFalse(operation['write_started'])
                    self.assertEqual(h.sent, [])
                    self.assertEqual(h.frames, [])
                    self.assertTrue(h.aborted)
            finally:
                h.b.pet_revive_payment_pending = None
                if zone.lock.locked(): zone.lock.release()
                if not request.done():
                    request.cancel()
                    await asyncio.gather(request, return_exceptions=True)
                await h.asyncTearDown()

    async def test_late_drain_failure_does_not_override_confirmation(self):
        async def drain():
            await self.confirmed()
            raise OSError('synthetic late drain')
        self.drain_hook = drain
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(self.timers, [])

    async def test_a4_partial_timeout_recovers_keeps_real_pet_and_no_resend(self):
        await self.revive()
        await self.b.on_packet(b'\xa4\0', 104)
        with patch('pet_revive_scroll_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 0)
        self.assertEqual(self.b.world['inventory']['pocket']['2']['count'], 10)
        self.assertTrue(self.aborted)
        await self.b.on_packet(update(9), 106)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_silence_send_timeout_and_cancel_are_unconfirmed(self):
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

    async def test_send_deadline_returns_receipt(self):
        async def drain():
            await asyncio.Future()
        self.drain_hook = drain
        with patch('pet_revive_scroll_session.SEND_TIMEOUT', .001):
            self.assertEqual((await self.revive())['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_f3_is_only_notice_and_silent_timeout_never_rejects(self):
        await self.revive()
        await self.b.on_packet(b'\xf3\x01\0\0', 104)
        self.assertEqual(self.status(), 'pending')
        with patch('pet_revive_scroll_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 1)
        self.assertEqual(self.b.world['inventory']['pocket']['2']['count'], 10)

    async def test_full68_applies_inventory_but_cannot_confirm(self):
        await self.revive()
        await self.b.on_packet(b'\xa4\0', 104)
        await self.b.on_packet(b'\x68\0\0', 105)
        self.assertIn(self.status(), ('conflict', 'unconfirmed'))
        self.assertEqual(self.b.world['inventory'], {'pocket': {}, 'equipment': {}})
        self.assertTrue(self.aborted)

    async def test_packet_boundary_detects_unobserved_inventory_role_or_gold(self):
        for field in ('inventory', 'role', 'gold'):
            h = PetReviveScrollSessionTests()
            await h.asyncSetUp()
            try:
                await h.revive()
                if field == 'inventory': h.b.world['inventory']['pocket']['2']['count'] = 9
                elif field == 'role': h.b.world['player']['hp'] -= 1
                else: h.b.world['player']['gold'] = 1
                await h.b.on_packet(b'\x01', 104)
                with self.subTest(field=field):
                    self.assertEqual(h.status(), 'unconfirmed')
                    self.assertTrue(h.aborted)
            finally:
                await h.asyncTearDown()

    async def test_stale_drain_never_publishes_or_aborts_replacement(self):
        for field in ('epoch', 'entry_generation', 'world', 'client', 'zone', 'owner_pet_context', 'flow'):
            h = PetReviveScrollSessionTests()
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

    async def test_256_receipts_changed_reuse_and_two_tab_history(self):
        await self.revive()
        await self.confirmed()
        with self.assertRaises(ValueError):
            await self.revive({**self.obj, 'expected_gold': 1})
        second = dict(self.obj, request_id='second', pocket_slot=1,
                      expected_source=copy.deepcopy(self.b.world['pets']['1:1']),
                      expected_item=copy.deepcopy(self.b.world['inventory']['pocket']['2']))
        await self.revive(second)
        receipts = self.b.state()['pet_revive_scroll_operations']
        self.assertEqual([r['status'] for r in receipts], ['confirmed', 'pending'])
        self.assertNotIn('expected_source', receipts[0])
        receipts[0]['status'] = 'conflict'
        self.assertEqual(self.b.pet_revive_scroll_operations_view()[0]['status'], 'confirmed')
        self.b.pet_revive_scroll_requests.update({str(i): {} for i in range(254)})
        with self.assertRaises(ValueError):
            await self.revive({**second, 'request_id': 'over-limit'})
        self.assertEqual((await self.revive())['status'], 'confirmed')
        self.assertEqual(len(self.frames), 2)

    async def test_new_entry_retains_same_character_history_without_lock(self):
        await self.revive()
        old_epoch = self.b.epoch
        self.b.begin_transition(200)
        last = copy.deepcopy(self.b.last_pet_revive_scroll_operation)
        self.assertEqual(last['status'], 'unconfirmed')
        self.assertIsNone(self.b.pet_revive_scroll_operation_view())
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        entry = next(bytes.fromhex(body) for body in fixture['entry_packets'] if body.startswith('66'))
        await self.b.on_packet(entry, 201)
        self.assertEqual(self.b.pet_revive_scroll_operation_view(), {**last, 'prior_session': True})
        self.assertEqual(last['epoch'], old_epoch)
        self.assertEqual(self.b.pet_revive_scroll_requests, {})
        self.assertIsNone(self.b.pet_revive_scroll_pending)
        self.aborted = False
        count = len(self.b.events)
        with patch('pet_revive_scroll_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(len(self.b.events), count)
        self.assertFalse(self.aborted)
        self.b.world['player']['name'] = 'synthetic-other-character'
        self.b.reset_pet_revive_entry()
        self.assertIsNone(self.b.pet_revive_scroll_operation_view())

    async def test_pet_replacement_recovers_but_remote_equipment_does_not(self):
        await self.revive()
        await self.b.on_packet(struct.pack('<BHHBB', 0x8b, 65535, 0, 1, 0), 104)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(historical_records()[0], 105)
        self.assertEqual(self.status(), 'conflict')
        self.assertTrue(self.aborted)

    async def test_owner_equipment_actual_update_recovers(self):
        equipment = self.b.world['inventory']['equipment']
        slot = int(next(iter(equipment)))
        player = self.b.world['player']
        await self.revive()
        await self.b.on_packet(struct.pack('<BHHBB', 0x8b, player['entity_id'],
                                          player['appearance'], slot, 0), 104)
        self.assertNotIn(str(slot), self.b.world['inventory']['equipment'])
        self.assertEqual(self.status(), 'conflict')
        self.assertTrue(self.aborted)

    async def test_actual_role_hp_change_while_pending_recovers(self):
        hp = self.b.world['player']['hp'] - 1
        await self.revive()
        await self.b.on_packet(struct.pack('<BBBH', 0xbd, 3, 10, hp), 104)
        self.assertEqual(self.b.world['player']['hp'], hp)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_owner6e_keeps_applied_pet_state_then_recovers_without_fake_a4(self):
        await self.b.on_packet(packet(storage=0, slot=2), 104)
        await self.revive()
        identity = (2 << 13) | self.b.world['player']['entity_id']
        await self.b.on_packet(struct.pack('<BHB7B', 0x6e, identity, 1, *([0] * 7)), 105)
        self.assertEqual(self.b.world['pets']['0:2']['hp'], 0)
        self.assertEqual(self.b.world['pets']['1:0']['variant'], 1)
        self.assertEqual(self.b.world['inventory']['pocket']['2']['count'], 10)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)


if __name__ == '__main__':
    unittest.main()
