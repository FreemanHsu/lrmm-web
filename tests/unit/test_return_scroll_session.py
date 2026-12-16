"""Synthetic host with real production GameClient/Connection write locking.

No sockets, configuration, cache, credentials, standalone API or live server.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from client import Connection, GameClient
from return_scroll_session import ReturnScrollSession
from test_return_scroll import item


class Writer:
    def __init__(self):
        self.frames = []
        self.aborted = False
        self.transport = self
        self.drain_hook = None

    def write(self, frame):
        self.frames.append(frame)

    async def drain(self):
        if self.drain_hook:
            await self.drain_hook()

    def abort(self):
        self.aborted = True


class Client(GameClient):
    def __init__(self):
        self._closed = False
        self.zone = Connection(None, Writer(), 0, 'zone', lambda *a: None)
        self.character = {'name': 'Owner', 'type': 0}
        self.attempts = []
        self.entered = asyncio.Event()

    async def send_guarded(self, payload, guard):
        self.attempts.append(payload)
        self.entered.set()
        await super().send_guarded(payload, guard)


def world(count=99, name='Owner', map_id='114'):
    return {'map': map_id, 'player': {'name': name, 'entity_id': 12, 'cell': [3, 4],
            'hp': 40, 'max_hp': 100, 'status': 0}, 'combat': {'target': None},
            'inventory': {'pocket': {'1': item(count)} if count else {}, 'equipment': {}},
            'pets_snapshot_complete': True, 'skills_snapshot_complete': True,
            'pet_roster_revision': 2, 'pickup_pending': {}, 'pets': {}}


def delta(count=98, slot=1):
    return (bytes([0x85, slot, 1])+struct.pack('<HHBBIBB', 8593, count, 0, 0, 0, 0, 0)
            if count else bytes([0x85, slot, 0]))


class Owner(ReturnScrollSession):
    def __init__(self, count=99):
        self.epoch, self.entry_generation, self.skill_rx_seq = 7, 3, 20
        self.client = Client()
        self.world = world(count)
        self.ready = self.loaded = True
        self.phase = 'online'
        self.pending = self.inventory_intent = self.skill_intent = None
        self.asset_busy = False
        self.request_lock = asyncio.Lock()
        self.dialog_session = SimpleNamespace(pending=None, uncertain=False)
        self.events, self.tasks = [], []
        self.seen = {0x68}
        self.motion_proof, self.motion_attack_tainted = True, False
        # Player.cell is the entry location; latest is a later stationary move.
        self.latest = {0: {'cell': [8, 9], 'target': [8, 9], 'position_valid': True}}
        self.owner_pet_context = self._return_scroll_context()
        self.init_return_scroll()

    def _owner_pet_current(self):
        return self._return_scroll_current(self.owner_pet_context)

    def check_skill_idle(self):
        if self.skill_intent is not None:
            raise ValueError('skill busy')

    def check_shop_idle(self):
        self.check_return_scroll_idle()  # Root's shared-gate integration.
        if self.asset_busy:
            raise ValueError('asset busy')

    def emit(self, kind, **data):
        self.events.append({'type': kind, 'epoch': self.epoch, **deepcopy(data)})

    def task(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.append(task)
        return task

    def set_phase(self, phase, **data):
        self.return_scroll_phase(phase)
        self.phase = phase
        if phase != 'online':
            self.ready = False
            self.entry_generation += 1
            self.owner_pet_context = None

    def packet(self, body):
        self.skill_rx_seq += 1
        return self.observe_return_scroll_packet(body)

    def transition(self, body=b'\xb0'):
        self.packet(body)
        self.return_scroll_transition(body[0])
        if self.phase != 'transitioning':
            self.epoch += 1
            self.world = None
            self.loaded = False
            self.seen = set()
            self.set_phase('transitioning')

    def entry(self, count=98, name='Owner', map_id='114'):
        self.world = world(count, name, map_id)
        self.world['pets_snapshot_complete'] = self.world['skills_snapshot_complete'] = False
        self.return_scroll_entry()
        self.owner_pet_context = self._return_scroll_context()

    def complete(self):
        self.ready = self.loaded = True
        self.phase = 'online'
        self.seen.add(0x68)
        self.world['pets_snapshot_complete'] = self.world['skills_snapshot_complete'] = True
        self.return_scroll_ready()

    def relogin(self, name='Owner', replacement=True):
        self.set_phase('reconnecting')
        self.epoch += 1
        if replacement:
            self.client = Client()
        self.entry(name=name)
        self.complete()


class ReturnScrollSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.owners = []
        self.fresh()

    def fresh(self, count=99):
        self.b = Owner(count)
        self.owners.append(self.b)
        self.obj = dict(epoch=7, request_id='scroll-1', source_slot=1, expected=item(count))

    async def asyncTearDown(self):
        tasks = [task for b in self.owners for task in b.tasks]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def submit(self, **changes):
        return await self.b.use_return_scroll(self.obj | changes)

    async def queued(self):
        client = self.b.client
        await client.zone.lock.acquire()
        task = asyncio.create_task(self.submit())
        await client.entered.wait()
        return client, client.zone.lock, task

    def result(self):
        return self.b.return_scroll_operation_view()

    async def test_preview_capability_cancel_zero_write_and_full_schema(self):
        for _ in range(3):
            cap = self.b.return_scroll_capability_view()
            self.assertIsNone(self.result())
        cap['profiles'][0]['item'] = 1
        self.assertEqual(self.b.return_scroll_capability_view()['profiles'][0]['item'], 8593)
        self.assertFalse(self.b.client.attempts)
        invalid = [None, {}, self.obj | {'destination': '057'}]
        invalid += [self.obj | {key: value} for key, values in (
            ('epoch', [True, 7.0, 6, 2**53]), ('request_id', ['', True, 'a b']),
            ('source_slot', [True, 1.0, -1, 80]),
            ('expected', [item(0), item(1000), item() | {'option': True}])) for value in values]
        for obj in invalid:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                await self.b.use_return_scroll(obj)
        self.assertFalse(self.b.client.attempts)

    async def test_single_write_pending_receipt_clone_shared_gate_and_dedupe(self):
        before = deepcopy(self.b.world)
        a, b = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(a, b)
        self.assertEqual(a['from'], dict(map='114', cell=[8, 9]))
        self.assertEqual(self.b.client.attempts, [b'\x84\x01\x03'])
        self.assertEqual(len(self.b.client.zone.writer.frames), 1)
        self.assertEqual(self.b.world, before)
        self.assertIsNone(self.b.inventory_intent)
        a['item']['count'] = 1
        self.assertEqual(self.result()['item']['count'], 99)
        with self.assertRaises(ValueError): self.b.check_shop_idle()
        with self.assertRaises(ValueError): await self.submit(request_id='second')
        with self.assertRaises(ValueError): await self.submit(expected=item(98))

    async def test_normal_b0_then85_worldless_then_complete_entry(self):
        for count in (1, 99):
            self.fresh(count)
            await self.submit()
            self.b.transition()
            self.assertEqual(self.result()['status'], 'transitioning')
            self.assertTrue(self.b.packet(delta(count-1)))
            self.assertIsNone(self.b.world)
            self.assertEqual(self.result()['consumption_evidence'], 'source85')
            self.b.entry(count-1)
            self.b.return_scroll_ready()
            self.assertEqual(self.result()['status'], 'transitioning')
            self.b.complete()
            self.assertEqual(self.result()['status'], 'confirmed')
            self.assertEqual(self.result()['consumption_evidence'], 'source85_and_entry_inventory')
            self.assertEqual(self.result()['epoch'], 7)
            self.assertEqual((await self.submit())['status'], 'confirmed')
            self.b.check_shop_idle()

    async def test_85_before_b0_and_dropped85_normal_entry_are_separate_evidence(self):
        for source in (True, False):
            self.fresh()
            await self.submit()
            if source:
                self.b.packet(delta())
                self.assertEqual(self.result()['status'], 'pending')
            self.b.transition(); self.b.entry(map_id='057'); self.b.complete()
            self.assertEqual(self.result()['status'], 'confirmed')
            self.assertEqual(self.result()['observed']['source85'], source)
            self.assertEqual(self.result()['consumption_evidence'],
                             'source85_and_entry_inventory' if source else 'normal_entry_inventory')
            # A late old85 cannot add evidence or overwrite the new pocket.
            before = deepcopy(self.b.world)
            self.assertFalse(self.b.packet(delta(97)))
            self.assertEqual(self.b.world, before)

    async def test_b1_handoff_without85_does_not_wait_for_old_socket(self):
        await self.submit(); self.b.transition()
        old = self.b.client.zone
        self.b.transition(b'\xb1\x01'+bytes(11))
        self.b.client.zone = Client().zone
        self.assertFalse(self.b.packet(delta()))
        self.b.entry(map_id='057'); self.b.complete()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['consumption_evidence'], 'normal_entry_inventory')
        self.assertFalse(old.writer.aborted)

    async def test_reconnect_never_acks_old_receipt_even_same_client_or_same_character(self):
        for replacement in (False, True):
            for observed in ('source', 'transition', 'both'):
                self.fresh(); await self.submit()
                if observed in ('source', 'both'): self.b.packet(delta())
                if observed in ('transition', 'both'): self.b.transition()
                old = self.b.client
                self.b.relogin(replacement=replacement)
                result = self.result()
                self.assertEqual(result['status'], 'unconfirmed')
                self.assertTrue(result['prior_session'])
                self.assertFalse(result['observed']['entry_inventory'])
                self.assertIsNone(result['to'])
                self.b.check_shop_idle()
                with self.assertRaises(ValueError): await self.submit(epoch=self.b.epoch, expected=item(98))
                self.assertEqual(old.attempts, [b'\x84\x01\x03'])
                self.b.relogin('Other')
                self.assertIsNone(self.result())

    async def test_invalid_b0_b1_duplicates_unrelated_entry_and_zone_are_unconfirmed(self):
        changes = [lambda b: b.transition(b'\xb0\0'),
                   lambda b: b.transition(b'\xb1\x01'+bytes(11)),
                   lambda b: (b.transition(), b.transition()),
                   lambda b: (b.transition(), setattr(b.client, 'zone', Client().zone)),
                   lambda b: (b.transition(), setattr(b, 'client', Client())),
                   lambda b: (b.transition(), setattr(b, 'entry_generation', 3)),
                   lambda b: (b.transition(), b.entry()),
                   lambda b: None]
        for change in changes:
            with self.subTest(change=change):
                self.fresh(); await self.submit(); change(self.b)
                self.b.entry(); self.b.complete()
                self.assertEqual(self.result()['status'], 'unconfirmed')
                self.assertFalse(self.result()['observed']['entry_inventory'])

    async def test_different_character_and_wrong_source_poststate_never_succeed(self):
        await self.submit(); self.b.transition(); self.b.entry(name='Other'); self.b.complete()
        self.assertIsNone(self.result())
        self.assertEqual(self.b._return_scroll_pending['use'].status, 'unconfirmed')
        self.fresh(); await self.submit(); self.b.transition(); self.b.entry(count=99); self.b.complete()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.b.client.zone.writer.aborted)

    async def test_wrong_slot_malformed_packet_rx_floor_and_mode2(self):
        await self.submit()
        before = self.result()
        for body in (b'', bytearray(delta()), delta(slot=2), b'\xcc', b'\xf3\0'):
            self.assertFalse(self.b.packet(body))
            self.assertEqual(self.result(), before)
        with self.assertRaises(ValueError): self.b.packet(delta()[:-1])
        self.assertEqual(self.result(), before)
        self.b._return_scroll_pending['rx_floor'] = self.b.skill_rx_seq
        self.assertFalse(self.b.observe_return_scroll_packet(delta()))
        self.b.packet(b'\x85\x01\x02')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.result()['observed']['source85'])

    async def test_unchanged_source85_is_conflict_not_success_or_refund(self):
        await self.submit()
        self.b.packet(delta(99))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.b.client.zone.writer.aborted)
        self.assertEqual(self.b.world['inventory']['pocket']['1']['count'], 99)

    async def test_prewrite85_has_no_evidence_and_prewrite_b0_cancels_write(self):
        for transition in (False, True):
            self.fresh()
            client, lock, task = await self.queued()
            self.assertFalse(self.b.packet(delta()))
            self.assertFalse(self.result()['observed']['source85'])
            if transition:
                self.b.transition(); self.b.entry(); self.b.complete()
            lock.release()
            result = await task
            self.assertEqual(result['status'], 'unconfirmed' if transition else 'pending')
            self.assertEqual(len(client.zone.writer.frames), 0 if transition else 1)
            self.assertFalse(result['observed']['source85'])

    async def test_stale_stationary_proof_prevents_scroll_consumption(self):
        for field, value in [('position_requires_resync', True),
                             ('position_requires_resync', 0), ('position_valid', 1),
                             ('motion_revision', True), ('motion_revision', -1), ('motion_revision', None)]:
            with self.subTest(field=field, value=value):
                self.fresh()
                self.b.latest[0][field] = value
                with self.assertRaises(ValueError):
                    await self.submit()
                self.assertFalse(self.b.client.attempts)
                self.assertIsNone(self.result())

    async def test_new_owner_motion_while_waiting_for_writer_needs_new_scroll_preview(self):
        for invalidate in ('tainted', 'revision', 'replacement'):
            with self.subTest(invalidate=invalidate):
                self.fresh()
                self.b.latest[0].update(position_requires_resync=False, motion_revision=2)
                client, lock, task = await self.queued()
                if invalidate == 'tainted':
                    self.b.latest[0]['position_requires_resync'] = True
                elif invalidate == 'revision':
                    self.b.latest[0]['motion_revision'] += 1
                else:
                    self.b.latest[0] = dict(self.b.latest[0])
                lock.release()
                self.assertEqual((await task)['status'], 'unconfirmed')
                self.assertFalse(client.zone.writer.frames)
                self.assertEqual(self.b.world['inventory']['pocket']['1'], item(99))

    async def test_write_lock_revalidates_context_source_life_roster_and_shared_actions(self):
        changes = [lambda b: setattr(b, 'epoch', 8),
            lambda b: setattr(b, 'entry_generation', 4),
            lambda b: setattr(b, 'world', deepcopy(b.world)),
            lambda b: setattr(b, 'client', Client()),
            lambda b: setattr(b.client, 'zone', Client().zone),
            lambda b: b.world['inventory']['pocket']['1'].update(count=98),
            lambda b: b.world['inventory']['pocket']['1'].update(option=True),
            lambda b: b.world['player'].update(name='Other'),
            lambda b: b.world['player'].update(hp=0),
            lambda b: b.world.update(pets_snapshot_complete=False),
            lambda b: b.world.update(skills_snapshot_complete=False),
            lambda b: b.world['pets'].update({'0:0': {'generation': 3, 'resource': 208}}),
            lambda b: setattr(b, 'owner_pet_context', tuple(list(b.owner_pet_context))),
            lambda b: setattr(b, 'pending', object()),
            lambda b: setattr(b, 'inventory_intent', object()),
            lambda b: setattr(b, 'skill_intent', object()),
            lambda b: setattr(b, 'asset_busy', True),
            lambda b: setattr(b.dialog_session, 'uncertain', True),
            lambda b: b.world['combat'].update(target='4:1'),
            lambda b: b.latest[0].update(cell=[9, 9], target=[9, 9]),
            lambda b: b.latest[0].update(position_valid=False),
            lambda b: setattr(b, 'motion_attack_tainted', True),
            lambda b: b.seen.clear(), lambda b: setattr(b, 'loaded', False)]
        for change in changes:
            with self.subTest(change=change):
                self.fresh()
                client, lock, task = await self.queued()
                writer = client.zone.writer
                change(self.b); lock.release()
                self.assertEqual((await task)['status'], 'unconfirmed')
                self.assertFalse(writer.frames)
                if self.b.client is not client:
                    self.assertFalse(self.b.client.zone.writer.aborted)
                if self.b.client.zone.writer is not writer:
                    self.assertFalse(self.b.client.zone.writer.aborted)

    async def test_natural_pet_stats_and_roster_revision_do_not_block_safe_write(self):
        self.b.world['pets'] = {'0:0': dict(generation=1, resource=208, storage=0,
            slot=0, variant=0, hp=40, stats=[0]*14)}
        client, lock, task = await self.queued()
        self.b.world['pets']['0:0'].update(hp=41, stats=[1]*14, projection_revision=2)
        self.b.world['pet_roster_revision'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'pending')
        self.assertEqual(len(client.zone.writer.frames), 1)

    async def test_known_incomplete_or_busy_preconditions_reject_before_reservation(self):
        changes = [lambda b: setattr(b, 'ready', False),
            lambda b: b.latest[0].update(target=[9, 9]),
            lambda b: b.world['player'].update(hp=True),
            lambda b: b.world['player'].update(status=1),
            lambda b: b.world['pickup_pending'].update(x=True),
            lambda b: setattr(b.dialog_session, 'pending', object()),
            lambda b: setattr(b, 'asset_busy', True)]
        for change in changes:
            self.fresh(); change(self.b)
            with self.assertRaises(ValueError): await self.submit()
            self.assertFalse(self.b.client.attempts)
            self.assertIsNone(self.result())

    async def test_request_lock_rechecks_epoch_before_any_write(self):
        await self.b.request_lock.acquire()
        task = asyncio.create_task(self.submit())
        await asyncio.sleep(0)
        self.b.epoch += 1; self.b.request_lock.release()
        with self.assertRaises(ValueError): await task
        self.assertFalse(self.b.client.attempts)

    async def test_reply_timeout_single_evidence_recovers_without_resend(self):
        for evidence in ('source', 'transition'):
            self.fresh(); await self.submit()
            if evidence == 'source': self.b.packet(delta())
            else: self.b.transition()
            with patch('return_scroll_session.REPLY_TIMEOUT', 0):
                await self.b._return_scroll_expire(self.b._return_scroll_pending)
            use = self.b._return_scroll_pending['use']
            self.assertEqual(use.status, 'unconfirmed')
            self.assertTrue(self.b.client.zone.writer.aborted)
            self.assertEqual(self.b.client.attempts, [b'\x84\x01\x03'])

    async def test_hanging_drain_and_queued_cancellation_never_repeat_write(self):
        async def hang():
            await asyncio.Event().wait()
        self.b.client.zone.writer.drain_hook = hang
        with patch('return_scroll_session.SEND_TIMEOUT', .01):
            result = await self.submit()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(len(self.b.client.zone.writer.frames), 1)
        self.assertTrue(self.b.client.zone.writer.aborted)
        self.fresh()
        client, lock, task = await self.queued()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        lock.release()
        self.assertFalse(client.zone.writer.frames)
        self.assertEqual(self.b._return_scroll_pending['use'].status, 'unconfirmed')

    async def test_late_send_failure_does_not_touch_replacement_or_downgrade_success(self):
        for replacement in (False, True):
            self.fresh()
            old = self.b.client
            async def drain():
                if replacement:
                    self.b.relogin()
                else:
                    self.b.transition(); self.b.entry(); self.b.complete()
                raise OSError('old drain')
            old.zone.writer.drain_hook = drain
            result = await self.submit()
            self.assertEqual(result['status'], 'unconfirmed' if replacement else 'confirmed')
            self.assertEqual(result['epoch'], 7)
            self.assertFalse(self.b.client.zone.writer.aborted)
            self.assertFalse(self.b.tasks)

    async def test_old_timer_cannot_touch_new_request(self):
        await self.submit()
        old = self.b._return_scroll_pending
        self.b.transition(); self.b.entry(); self.b.complete()
        self.b.latest[0].update(cell=[3, 4], target=[3, 4])
        await self.submit(epoch=8, request_id='scroll-2', expected=item(98))
        new = self.b._return_scroll_pending
        with patch('return_scroll_session.REPLY_TIMEOUT', 0):
            await self.b._return_scroll_expire(old)
        self.assertIs(self.b._return_scroll_pending, new)
        self.assertEqual(new['use'].status, 'pending')
        self.assertFalse(self.b.client.zone.writer.aborted)


if __name__ == '__main__':
    unittest.main()
