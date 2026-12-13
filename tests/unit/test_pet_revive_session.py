"""Offline read-adapter boundaries; fake sockets never contact a game server."""
import _paths
import asyncio
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from client import ProtocolError
from dialogs import DialogSession
from pet_revive_session import PetReviveSession, POLICY, REQUIRED, pet_revive_capabilities
from pet_snapshot import PetSnapshot
from shop_session import ShopSession


class FakeClient:
    def __init__(self):
        self.sent, self.aborts = [], 0
        self.before = self.after = None
        self.zone = SimpleNamespace(writer=SimpleNamespace(
            transport=SimpleNamespace(abort=self.abort)))

    def abort(self):
        self.aborts += 1

    async def send_guarded(self, payload, guard):
        if self.before:
            await self.before()
        if not guard():
            raise ProtocolError('Synthetic stale write')
        self.sent.append(payload)
        if self.after:
            await self.after()


class Harness(PetReviveSession, ShopSession):
    def __init__(self):
        self.epoch, self.entry_generation, self.skill_rx_seq = 4, 6, 100
        self.client = FakeClient()
        self.world = {'map': '057', 'entities': {
            '5:7': {'kind': 5, 'id': 7, 'resource': 28, 'cell': [30, 30]}},
            'player': {'hp': 10, 'max_hp': 20, 'status': 0},
            'combat': {'target': None}, 'pickup_pending': {},
            'pets_snapshot_complete': True, 'skills_snapshot_complete': True,
            'pets': {}, 'inventory': {'pocket': {}, 'equipment': {}}}
        self.ready = self.loaded = True
        self.phase = 'online'
        self.pet_snapshot = PetSnapshot()
        self.pet_snapshot.finish()
        self.owner_current = True
        self.seen = set(REQUIRED)
        self.pending = self.inventory_intent = self.skill_intent = None
        self.pet_summon_pending = self.shop_purchase_intent = None
        self.dialog_session = DialogSession()
        self.request_lock = asyncio.Lock()
        self.width = self.height = 64
        self.flags = bytearray(64 * 64)
        self.latest = {0: {'cell': [28, 30], 'target': [28, 30]}}
        self.motion_proof, self.motion_attack_tainted = True, False
        self.events, self.timers = [], []
        self.init_shop_session()
        self.reset_shop_entry()
        self.init_pet_revive_session()
        self.reset_pet_revive_entry()

    def emit(self, kind, **data):
        self.events.append({'type': kind, **data})

    def _owner_pet_current(self):
        return self.owner_current

    def check_skill_idle(self):
        if self.skill_intent is not None:
            raise ValueError('skill pending')

    def check_pet_summon_idle(self):
        if self.pet_summon_pending is not None:
            raise ValueError('summon pending')

    def check_shop_purchase_idle(self):
        if self.shop_purchase_intent is not None:
            raise ValueError('purchase pending')

    def check_shop_idle(self):
        super().check_shop_idle()
        self.check_pet_summon_idle()
        self.check_pet_revive_idle()

    def set_phase(self, phase, **data):
        self.phase = phase
        if phase != 'online':
            self.invalidate_pet_revive_phase()
            self.ready = False
            self.entry_generation += 1

    def task(self, coroutine):
        self.timers.append(coroutine)

    def cleanup(self):
        for timer in self.timers:
            timer.close()

    def request(self, request_id='read', **changes):
        return {'epoch': self.epoch, 'request_id': request_id,
                'npc_key': '5:7', 'expected_resource': 28, **changes}

    async def open(self, request_id='read', **changes):
        return await self.pet_revive_action('/api/pets/revive/open', self.request(request_id, **changes))

    async def close(self, request_id='read'):
        return await self.pet_revive_action('/api/pets/revive/close',
                                          {'epoch': self.epoch, 'request_id': request_id})

    def receive(self, body=b'\x9c\x07\x00\x89'):
        self.skill_rx_seq += 1
        return self.observe_pet_revive_service(body, 123)


class ReviveTransportTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        h = Harness()
        self.addCleanup(h.cleanup)
        return h

    async def expire(self, h):
        async def immediate(seconds):
            self.assertEqual(seconds, 3)
        with patch('pet_revive_session.asyncio.sleep', immediate):
            await h.timers.pop(0)

    async def test_only_verified_resources_and_original_names_readonly(self):
        self.assertEqual(set(POLICY), {16, 17, 19, 21, 28})
        caps = pet_revive_capabilities()
        self.assertEqual([caps[str(i)]['name'] for i in (16, 17, 28)],
                         ['合成助手', '合成助手', '恢复宠物'])
        for resource in POLICY:
            h = self.make()
            h.world['map'] = {19: '060', 21: '067'}.get(resource, '057')
            self.assertEqual(caps[str(resource)]['map'], h.world['map'])
            h.world['entities']['5:7']['resource'] = resource
            before = deepcopy(h.world)
            async def receive():
                self.assertTrue(h.request_lock.locked())
                self.assertEqual(h.events[-1]['result']['status'], 'pending')
                h.receive()
            h.client.after = receive
            result = await h.open(expected_resource=resource)
            self.assertEqual(result['status'], 'received')
            self.assertEqual(h.client.sent, [b'\x9b\x07\x00'])
            self.assertEqual(h.world, before)
            service = h.pet_revive_flow.view()['service']
            self.assertEqual(service['tax_ratio_raw'], 137)
            self.assertNotIn('items', service)
            self.assertNotIn('quote', service)
            self.assertEqual(h.timers, [])
        caps['28']['name'] = 'changed'
        self.assertEqual(pet_revive_capabilities()['28']['name'], '恢复宠物')
        with self.assertRaises(TypeError):
            POLICY[28]['mode'] = 1

    async def test_close_pending_keeps_common_lock_and_late_reply_hidden(self):
        h = self.make()
        await h.open()
        await h.close()
        for gate in (h.check_shop_idle, h.check_pet_revive_idle):
            with self.assertRaises(ValueError):
                gate()
        with self.assertRaises(ValueError):
            await h.open('next')
        h.receive()
        self.assertIsNone(h.pet_revive_flow.service)
        self.assertEqual(h.pet_revive_flow.requests['read']['status'], 'closed')
        h.check_shop_idle()
        await self.expire(h)
        self.assertEqual(h.client.aborts, 0)
        self.assertEqual(h.client.sent, [b'\x9b\x07\x00'])

    async def test_duplicate_receipt_precedes_new_gates_and_never_reopens(self):
        h = self.make()
        await h.open()
        h.receive()
        await h.close()
        h.world['entities'].clear()
        h.inventory_intent = object()
        h.ready = False
        self.assertEqual((await h.open())['status'], 'received')
        self.assertIsNone(h.pet_revive_flow.service)
        with self.assertRaises(ValueError):
            await h.open(expected_resource=16)
        self.assertEqual(len(h.client.sent), 1)

    async def test_old_close_and_old_timer_cannot_affect_new_request(self):
        h = self.make()
        await h.open('a')
        h.receive()
        await h.open('b')
        with self.assertRaises(ValueError):
            await h.close('a')
        await self.expire(h)
        self.assertEqual(h.pet_revive_flow.pending['request_id'], 'b')
        self.assertFalse(h.pet_revive_flow.pending['closed'])
        self.assertEqual(h.client.aborts, 0)

    async def test_shared_locks_reject_without_receipt_or_send(self):
        mutations = (
            lambda h: setattr(h, 'pending', {}),
            lambda h: h.world['combat'].update(target='0:1'),
            lambda h: setattr(h, 'inventory_intent', object()),
            lambda h: h.world['pickup_pending'].update(waiting=True),
            lambda h: setattr(h.dialog_session, 'pending', {}),
            lambda h: setattr(h.dialog_session, 'uncertain', True),
            lambda h: setattr(h.shop_session, 'pending', {}),
            lambda h: setattr(h.shop_session, 'uncertain', True),
            lambda h: setattr(h, 'shop_purchase_intent', object()),
            lambda h: setattr(h, 'skill_intent', object()),
            lambda h: setattr(h, 'pet_summon_pending', object()),
        )
        for mutate in mutations:
            h = self.make()
            mutate(h)
            with self.assertRaises(ValueError):
                await h.open()
            self.assertEqual(h.pet_revive_flow.requests, {})
            self.assertEqual(h.client.sent, [])

    def mutations(self):
        return (
            lambda h: setattr(h, 'ready', False),
            lambda h: setattr(h, 'loaded', False),
            lambda h: setattr(h, 'phase', 'reconnecting'),
            lambda h: setattr(h, 'owner_current', False),
            lambda h: setattr(h.pet_snapshot, 'complete', False),
            lambda h: h.world.update(pets_snapshot_complete=False),
            lambda h: h.world.update(skills_snapshot_complete=False),
            lambda h: h.seen.discard(0x68),
            lambda h: h.world['player'].update(hp=0),
            lambda h: h.world['player'].update(hp=True),
            lambda h: h.world['player'].update(max_hp=0),
            lambda h: h.world['player'].update(status=1),
            lambda h: h.world.update(map='111'),
            lambda h: h.world['entities']['5:7'].update(resource=1348),
            lambda h: h.world['entities']['5:7'].update(kind=True),
            lambda h: h.world['entities']['5:7'].update(id=True),
            lambda h: h.world['entities']['5:7'].update(cell=[True, 30]),
            lambda h: h.world['entities']['5:7'].update(cell=[64, 30]),
            lambda h: h.world['entities']['5:7'].update(cell=[50, 30]),
            lambda h: setattr(h, 'motion_proof', False),
            lambda h: setattr(h, 'motion_attack_tainted', True),
            lambda h: h.latest[0].update(target=[1, 1]),
        )

    async def test_complete_barrier_life_policy_and_authoritative_range(self):
        for mutate in self.mutations():
            h = self.make()
            mutate(h)
            with self.assertRaises(ValueError):
                await h.open()
            self.assertEqual(h.client.sent, [])
        h = self.make()
        h.latest[0].update(cell=[14, 30], target=[14, 30])
        await h.open()  # Inclusive native 16-cell boundary.
        self.assertEqual(len(h.client.sent), 1)

    async def test_guard_rechecks_all_conditions_after_transport_wait(self):
        mutations = self.mutations() + (
            lambda h: h.world['entities'].__setitem__('5:7', deepcopy(h.world['entities']['5:7'])),
            lambda h: h.world['entities']['5:7'].update(cell=[31, 30]),
            lambda h: setattr(h, 'pet_summon_pending', object()),
            lambda h: setattr(h, 'inventory_intent', object()),
            lambda h: setattr(h, 'skill_intent', object()),
        )
        for mutate in mutations:
            h = self.make()
            async def before():
                mutate(h)
            h.client.before = before
            result = await h.open()
            self.assertEqual(result['status'], 'unconfirmed')
            self.assertEqual(h.client.sent, [])
            self.assertEqual(h.client.aborts, 1)

    async def test_timeout_latches_and_late_reply_cannot_reopen(self):
        h = self.make()
        await h.open()
        await self.expire(h)
        self.assertEqual(h.pet_revive_flow.requests['read']['status'], 'unconfirmed')
        self.assertTrue(h.pet_revive_flow.uncertain)
        h.receive()
        self.assertIsNone(h.pet_revive_flow.service)
        self.assertEqual(h.client.aborts, 1)
        with self.assertRaises(ValueError):
            await h.open('next')

    async def test_received_reply_wins_over_late_send_error(self):
        for error in (OSError('late'), TimeoutError('late'), ProtocolError('late')):
            h = self.make()
            async def after():
                h.receive()
                raise error
            h.client.after = after
            self.assertEqual((await h.open())['status'], 'received')
            self.assertEqual(h.client.aborts, 0)
            self.assertFalse(h.pet_revive_flow.uncertain)

    async def test_cancel_recovers_pending_but_preserves_received(self):
        for received in (False, True):
            h = self.make()
            async def after():
                if received:
                    h.receive()
                raise asyncio.CancelledError()
            h.client.after = after
            with self.assertRaises(asyncio.CancelledError):
                await h.open()
            self.assertEqual(h.client.aborts, 0 if received else 1)
            self.assertEqual(h.pet_revive_flow.requests['read']['status'],
                             'received' if received else 'unconfirmed')

    async def test_old_context_send_error_and_timer_do_not_abort_replacement(self):
        for field in ('epoch', 'client', 'world', 'zone', 'generation', 'flow'):
            h = self.make()
            old_client = h.client
            async def replace():
                if field == 'epoch': h.epoch += 1
                if field == 'client': h.client = FakeClient()
                if field == 'world': h.world = deepcopy(h.world)
                if field == 'zone': h.client.zone = FakeClient().zone
                if field == 'generation': h.entry_generation += 1
                h.reset_pet_revive_entry()
                raise OSError('old send')
            h.client.after = replace
            with self.assertRaises(ValueError):
                await h.open()
            self.assertEqual(old_client.aborts, 0)
            self.assertEqual(h.client.aborts, 0)
            self.assertIsNone(h.pet_revive_flow.pending)
            self.assertFalse(h.pet_revive_flow.uncertain)
        h = self.make()
        await h.open()
        h.entry_generation += 1
        h.reset_pet_revive_entry()
        await h.open('new')
        await self.expire(h)
        self.assertEqual(h.pet_revive_flow.pending['request_id'], 'new')
        self.assertEqual(h.client.aborts, 0)

    async def test_receive_identity_reuse_and_invalid_packets_recover(self):
        for mutate in (
            lambda h: h.world['entities'].__setitem__('5:7', deepcopy(h.world['entities']['5:7'])),
            lambda h: h.world['entities']['5:7'].update(resource=17),
            lambda h: h.world['entities']['5:7'].update(cell=[31, 30]),
            lambda h: h.world['entities'].clear(),
        ):
            h = self.make()
            await h.open()
            mutate(h)
            with self.assertRaises(ValueError):
                h.receive()
            self.assertEqual(h.client.aborts, 1)
            self.assertIsNone(h.pet_revive_flow.service)
        for packet in (b'\x9c\x07\x00\x64\x00', b'\x9c\x07\x01\x64', b'\x9c', b'\x9c\x40\x00\x64'):
            h = self.make()
            await h.open()
            with self.assertRaises(ValueError):
                h.receive(packet)
            self.assertEqual(h.client.aborts, 1)

    async def test_generation_changes_before_write_never_abort_or_return_pending(self):
        h = self.make()
        async def before():
            h.entry_generation += 1
        h.client.before = before
        with self.assertRaises(ValueError):
            await h.open()
        self.assertEqual(h.client.sent, [])
        self.assertEqual(h.client.aborts, 0)

    async def test_send_deadline_recovers_without_resend(self):
        h = self.make()
        async def timeout(coroutine, seconds):
            self.assertEqual(seconds, 3)
            coroutine.close()
            raise TimeoutError('synthetic transport wait')
        with patch('pet_revive_session.asyncio.wait_for', timeout):
            result = await h.open()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(h.client.sent, [])
        self.assertEqual(h.client.aborts, 1)
        self.assertTrue(h.pet_revive_flow.uncertain)

    async def test_phase_latch_discards_old_input_before_parsing(self):
        h = self.make()
        await h.open()
        h.invalidate_pet_revive_phase()
        h.observe_pet_revive_service(b'bad', 9)
        self.assertTrue(h.pet_revive_flow.uncertain)
        self.assertIsNone(h.pet_revive_flow.service)
        self.assertEqual(h.pet_revive_flow.requests['read']['status'], 'unconfirmed')

    async def test_receive_floor_blocks_prewrite_and_nonadvancing_input_only(self):
        h = self.make()
        async def before():
            h.receive()
            self.assertIsNone(h.pet_revive_flow.service)
        h.client.before = before
        await h.open()
        h.observe_pet_revive_service(b'\x9c\x07\x00\x64', 2)
        self.assertIsNotNone(h.pet_revive_flow.pending)
        h.receive(b'\x9c\x08\x00\x64')
        self.assertIsNotNone(h.pet_revive_flow.pending)
        h.receive()
        self.assertEqual(h.pet_revive_flow.requests['read']['status'], 'received')
        # Explicit T226 limit: the wire has no request ID. A matching delayed
        # duplicate received AFTER the next write cannot be distinguished.
        h.client.before = None
        await h.open('next')
        h.receive()
        self.assertEqual(h.pet_revive_flow.requests['next']['status'], 'received')

    async def test_npc_invalidation_closes_received_and_recovers_pending(self):
        for received in (False, True):
            h = self.make()
            await h.open()
            if received: h.receive()
            h.invalidate_pet_revive_npc('5:8')
            self.assertIsNotNone(h.pet_revive_flow.pending or h.pet_revive_flow.service)
            h.invalidate_pet_revive_npc('5:7')
            self.assertIsNone(h.pet_revive_flow.service)
            self.assertEqual(h.client.aborts, 0 if received else 1)

    async def test_old_epoch_and_strict_http_shapes(self):
        bad = (
            {'epoch': True}, {'epoch': 3}, {'epoch': 4.0},
            {'request_id': ''}, {'request_id': True}, {'request_id': 'x' * 81},
            {'request_id': 'a/b'}, {'npc_key': '5:07'}, {'npc_key': '5:64'},
            {'npc_key': '4:7'}, {'npc_key': 7}, {'expected_resource': True},
            {'expected_resource': 28.0}, {'expected_resource': 0},
            {'expected_resource': 65536}, {'tax_ratio_raw': 100},
        )
        h = self.make()
        for change in bad:
            with self.assertRaises(ValueError):
                await h.pet_revive_action('/api/pets/revive/open', h.request(**change))
        for path, obj in (
            ('/api/pets/revive/confirm', h.request()),
            ('/api/pets/revive/open', []),
            ('/api/pets/revive/open', {'epoch': 4, 'request_id': 'a'}),
            ('/api/pets/revive/close', h.request()),
        ):
            with self.assertRaises(ValueError):
                await h.pet_revive_action(path, obj)
        self.assertEqual(h.client.sent, [])
        self.assertEqual(h.pet_revive_flow.requests, {})

    async def test_sse_and_return_are_deep_copies(self):
        h = self.make()
        result = await h.open()
        result['status'] = 'changed'
        h.events[-1]['state']['pending']['resource'] = 999
        h.events[-1]['result']['npc'] = 63
        self.assertEqual(h.pet_revive_flow.pending['resource'], 28)
        self.assertEqual(h.pet_revive_flow.requests['read']['status'], 'pending')
        h.receive()
        h.events[-1]['state']['service']['tax_ratio_raw'] = 0
        self.assertEqual(h.pet_revive_flow.service['tax_ratio_raw'], 137)


if __name__ == '__main__':
    unittest.main()
