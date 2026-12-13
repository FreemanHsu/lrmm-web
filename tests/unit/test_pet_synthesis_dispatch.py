"""Production standalone/API/owner reducer with offline synthetic transport only."""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch
import test_pet_revive_dispatch as fixture
from test_storage_pet import raw
from pet_snapshot import PetSnapshot
from client import ProtocolError


class SynthesisDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.ReviveDispatchTests.asyncSetUp(self)
        b = self.b
        b.pet_snapshot = PetSnapshot()
        b.reset_owner_pet_entry()
        b.world['inventory']['equipment'] = {}
        for slot in (0, 1):
            record = bytearray.fromhex(raw(slot=slot));record[30] = 0
            await b.on_packet(b'\x67' + record, 110)
        await b.on_packet(b'\x68\0\0', 111)
        self.intent['request_id'] = 'synthesis-open'
        self.original_send = b.client.send_guarded

    asyncTearDown = fixture.ReviveDispatchTests.asyncTearDown

    async def open(self):
        await self.b.api_post('/api/pets/synthesis/open', self.intent)
        await self.b.on_packet(bytes.fromhex('9c070164'), 120)

    def query(self, request_id='query'):
        b = self.b
        return dict(epoch=b.epoch, request_id=request_id,
            expected_service=deepcopy(b.pet_synthesis_flow.service), main_slot=0, sub_slot=1,
            expected_main=deepcopy(b.world['pets']['1:0']), expected_sub=deepcopy(b.world['pets']['1:1']))

    async def close(self, request_id):
        return await self.b.api_post('/api/pets/synthesis/close',
                                    dict(epoch=self.b.epoch, request_id=request_id))

    async def test_060_synthesis_query(self):
        await self.check_query('060', 19)

    async def test_067_synthesis_query(self):
        await self.check_query('067', 21)

    async def test_actual_open_query_zero_no_assets_and_idempotence(self):
        await self.check_query('057', 28)

    async def check_query(self, map_id, resource):
        self.b.world['entities']['5:7']['resource'] = self.intent['expected_resource'] = resource
        if map_id != '057':
            with self.assertRaises(ValueError):
                await self.b.api_post('/api/pets/synthesis/open', self.intent)
        self.b.world['map'] = map_id
        b = self.b
        before = deepcopy((b.world['player'], b.world['inventory'], b.world['pets']))
        await self.open()
        service = deepcopy(b.pet_synthesis_flow.service)
        self.assertEqual(service['mode'], 1)
        self.assertIsNone(b.pet_revive_flow.service)
        self.assertIsNone(b.shop_session.catalog)
        self.assertIsNone(b.shop_sale_session['offer'])
        obj = self.query()
        self.assertEqual((await b.api_post('/api/pets/synthesis/query', obj))['status'], 'pending')
        await b.on_packet(bytes.fromhex('c20000000304'), 121)
        result = b.state()['pet_synthesis_service']['result']
        self.assertEqual(result, dict(request_id='query', main_slot=0, sub_slot=1,
            main_generation=obj['expected_main']['generation'], sub_generation=obj['expected_sub']['generation'],
            service_revision=service['revision'], effective_rate=0, skill_level=0, base_rate=0, min_loss=3, loss_span=4))
        sent = list(self.sent)
        self.assertEqual((await b.api_post('/api/pets/synthesis/query', obj))['status'], 'received')
        self.assertEqual((await b.api_post('/api/pets/synthesis/open', self.intent))['status'], 'received')
        self.assertEqual(self.sent, sent)
        self.assertEqual((b.world['player'], b.world['inventory'], b.world['pets']), before)
        self.assertEqual(sent[-2:], [bytes.fromhex('9b0701'), bytes.fromhex('c10700015050')])
        self.assertFalse(any(p[0] == 0xa0 for p in sent))
        self.assertFalse(b.state()['pet_synthesis_capabilities'][str(resource)]['read_only'])
        self.assertTrue(b.state()['pet_synthesis_capabilities'][str(resource)]['execute'])
        self.assertEqual(b.events[-1]['type'], 'pet_synthesis_service')

    async def test_close_pending_consumes_late_reply_without_reopening(self):
        await self.open()
        obj = self.query()
        await self.b.api_post('/api/pets/synthesis/query', obj)
        with self.assertRaises(ValueError): await self.close('synthesis-open')
        await self.close('query')
        with self.assertRaises(ValueError): self.b.check_shop_idle()
        await self.b.on_packet(bytes.fromhex('c2ff00000304'), 122)
        view = self.b.pet_synthesis_service_view()
        self.assertIsNone(view['service']);self.assertIsNone(view['result']);self.assertIsNone(view['pending'])
        self.assertEqual(self.b.pet_synthesis_flow.requests['query']['receipt']['status'], 'closed')
        self.b.check_shop_idle()

    async def test_prewrite_c2_cannot_satisfy_pending_and_guard_refreshes_floor(self):
        await self.open()
        async def send(body, guard):
            await self.b.on_packet(bytes.fromhex('c2ff00000304'), 123)
            self.assertIsNone(self.b.pet_synthesis_flow.result)
            await self.original_send(body, guard)
        self.b.client.send_guarded = send
        await self.b.api_post('/api/pets/synthesis/query', self.query())
        self.assertIsNotNone(self.b.pet_synthesis_flow.pending)
        await self.b.on_packet(bytes.fromhex('c20000000304'), 124)
        self.assertEqual(self.b.pet_synthesis_flow.result['effective_rate'], 0)

    async def test_wrong_service_mode_recovers(self):
        await self.b.api_post('/api/pets/synthesis/open', self.intent)
        with self.assertRaises(ValueError): await self.b.on_packet(bytes.fromhex('9c070064'), 123)
        self.assertTrue(self.b.pet_synthesis_flow.uncertain)
        self.assertTrue(self.aborted)
        self.assertIsNone(self.b.pet_synthesis_flow.service)

    async def test_source_replacement_invalidates_pending_and_late_reply(self):
        await self.open()
        await self.b.api_post('/api/pets/synthesis/query', self.query())
        record = bytearray.fromhex(raw(slot=0));record[30] = 0;record[29] ^= 1
        await self.b.on_packet(b'\x67' + record, 124)
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.pet_synthesis_flow.requests['query']['receipt']['status'], 'unconfirmed')
        await self.b.on_packet(bytes.fromhex('c26401030304'), 125)
        self.assertIsNone(self.b.pet_synthesis_flow.result)

    async def test_new_source_clears_received_result(self):
        await self.open()
        await self.b.api_post('/api/pets/synthesis/query', self.query())
        await self.b.on_packet(bytes.fromhex('c2ff00000304'), 125)
        self.assertEqual(self.b.pet_synthesis_flow.result['effective_rate'], 255)
        record = bytearray.fromhex(raw(slot=0));record[30] = 0;record[29] ^= 1
        await self.b.on_packet(b'\x67' + record, 126)
        self.assertIsNone(self.b.pet_synthesis_flow.result)
        self.assertFalse(self.aborted)

    async def test_reverse_shared_locks_and_forward_revive_lock(self):
        await self.open()
        await self.b.api_post('/api/pets/synthesis/query', self.query())
        for gate in (self.b.check_shop_idle, self.b._pet_summon_other_idle,
                     self.b._pet_revive_other_idle, self.b.check_storage_shared_idle,
                     self.b._starter_reward_other_idle):
            with self.assertRaises(ValueError): gate()
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/pets/revive/open', dict(self.intent, request_id='revive'))

    async def test_old_epoch_and_changed_expected_service_or_source_send_nothing(self):
        await self.open()
        obj = self.query(); sent = list(self.sent)
        for changed in (dict(obj, epoch=obj['epoch']-1), dict(obj, expected_service={}),
                        dict(obj, expected_main={}), dict(obj, sub_slot=0), dict(obj, main_slot=True)):
            with self.assertRaises(ValueError): await self.b.api_post('/api/pets/synthesis/query', changed)
        self.assertEqual(self.sent, sent)

    async def test_send_failure_and_received_reply_wins_over_drain_failure(self):
        await self.open()
        async def send(body, guard):
            await self.original_send(body, guard)
            await self.b.on_packet(bytes.fromhex('c20000000304'), 126)
            raise OSError('synthetic drain failure')
        self.b.client.send_guarded = send
        receipt = await self.b.api_post('/api/pets/synthesis/query', self.query())
        self.assertEqual(receipt['status'], 'received')
        self.assertFalse(self.aborted)

    async def test_guard_source_change_fails_without_send_and_recovers(self):
        await self.open()
        sent = list(self.sent)
        async def send(body, guard):
            self.b.world['pets']['1:0']['generation'] += 1
            if not guard(): raise ProtocolError('synthetic stale source')
            self.fail('stale source wrote')
        self.b.client.send_guarded = send
        receipt = await self.b.api_post('/api/pets/synthesis/query', self.query())
        self.assertEqual(receipt['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(self.sent, sent)

    async def test_timeout_own_zone_no_resend(self):
        await self.open()
        with patch('pet_synthesis_session.REPLY_TIMEOUT', 0):
            await self.b.api_post('/api/pets/synthesis/query', self.query())
            await asyncio.sleep(.01)
        self.assertTrue(self.aborted)
        self.assertTrue(self.b.pet_synthesis_flow.uncertain)
        self.assertEqual(self.sent.count(bytes.fromhex('c10700015050')), 1)

    async def test_npc_replacement_and_52_invalidate(self):
        await self.open()
        await self.b.on_packet(bytes.fromhex('520007'), 124)
        self.assertIsNone(self.b.pet_synthesis_flow.service)
        await self.b.api_post('/api/pets/synthesis/open', dict(self.intent, request_id='reopen'))
        await self.b.on_packet(bytes(self.npc), 125)
        self.assertTrue(self.aborted)
        self.assertTrue(self.b.pet_synthesis_flow.uncertain)

    async def test_wrong_npc_and_malformed_c2_do_not_create_results(self):
        await self.open()
        await self.b.api_post('/api/pets/synthesis/query', self.query())
        with self.assertRaises(ValueError): await self.b.on_packet(bytes.fromhex('c200000003'), 127)
        self.assertTrue(self.aborted)
        self.assertIsNone(self.b.pet_synthesis_flow.result)

    async def test_wrong_npc_open_reply_recovers(self):
        await self.b.api_post('/api/pets/synthesis/open', self.intent)
        with self.assertRaises(ValueError): await self.b.on_packet(bytes.fromhex('9c080164'), 128)
        self.assertTrue(self.aborted)
        self.assertIsNone(self.b.pet_synthesis_flow.service)

    async def test_pending_open_close_and_unsolicited_reply_cannot_reopen(self):
        await self.b.api_post('/api/pets/synthesis/open', self.intent)
        await self.close('synthesis-open')
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/pets/synthesis/open', dict(self.intent, request_id='second'))
        await self.b.on_packet(bytes.fromhex('9c070164'), 129)
        self.assertIsNone(self.b.pet_synthesis_flow.service)
        await self.b.on_packet(bytes.fromhex('c26401020304'), 130)
        self.assertIsNone(self.b.pet_synthesis_flow.result)
        self.assertTrue(any(e['type'] == 'pet_synthesis_ignored' for e in self.b.events))

    async def test_non_online_and_fresh_66_never_complete_old_query(self):
        await self.open()
        obj = self.query()
        await self.b.api_post('/api/pets/synthesis/query', obj)
        old_flow = self.b.pet_synthesis_flow
        self.b.set_phase('reconnecting')
        self.assertEqual(old_flow.requests['query']['receipt']['status'], 'unconfirmed')
        for packet in self.packets: await self.b.on_packet(packet, 131)
        self.assertIsNot(old_flow, self.b.pet_synthesis_flow)
        await self.b.on_packet(bytes.fromhex('c26401020304'), 132)
        self.assertIsNone(self.b.pet_synthesis_flow.result)
        self.assertIsNone(self.b.pet_synthesis_flow.service)
        self.assertFalse(self.b.pet_synthesis_flow.uncertain)
        with self.assertRaises(ValueError): await self.b.api_post('/api/pets/synthesis/query', obj)

    async def test_old_delayed_send_cannot_abort_replaced_client(self):
        await self.open()
        obj = self.query()
        old_client = self.b.client
        async def send(body, guard):
            self.b.client = object()
            raise OSError('synthetic old send error')
        old_client.send_guarded = send
        with self.assertRaises(ValueError): await self.b.api_post('/api/pets/synthesis/query', obj)
        self.assertFalse(self.aborted)
        self.b.client = old_client

    async def test_forward_gates_for_existing_movement_and_revive(self):
        b = self.b
        b.pending = {'synthetic': True}
        with self.assertRaises(ValueError): await b.api_post('/api/pets/synthesis/open', self.intent)
        b.pending = None
        await b.api_post('/api/pets/revive/open', dict(self.intent, request_id='revive'))
        sent = list(self.sent)
        with self.assertRaises(ValueError): await b.api_post('/api/pets/synthesis/open', self.intent)
        self.assertEqual(self.sent, sent)

    async def test_duplicate_intent_mismatch_and_unknown_fields_rejected(self):
        await self.open()
        obj = self.query()
        await self.b.api_post('/api/pets/synthesis/query', obj)
        sent = list(self.sent)
        for changed in (dict(obj, sub_slot=2), dict(obj, material=80)):
            with self.assertRaises(ValueError): await self.b.api_post('/api/pets/synthesis/query', changed)
        self.assertEqual(self.sent, sent)

    async def test_concurrent_service_pending_cannot_steal_9c(self):
        await self.b.api_post('/api/pets/synthesis/open', self.intent)
        self.b.shop_session.request('synthetic-conflict', 7, 90)
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            await self.b.on_packet(bytes.fromhex('9c070164'), 133)
        self.assertIsNone(self.b.pet_synthesis_flow.service)
        self.assertIsNone(self.b.shop_session.catalog)

    async def test_logout_pending_is_available(self):
        await self.open()
        await self.b.api_post('/api/pets/synthesis/query', self.query())
        await self.b.logout()
        self.assertEqual(self.b.phase, 'offline')
        self.assertIsNone(self.b.pet_synthesis_flow.pending)
        self.assertIsNone(self.b.pet_synthesis_flow.result)


if __name__ == '__main__': unittest.main()
