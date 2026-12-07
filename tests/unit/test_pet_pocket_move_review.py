"""T291 independent, bounded offline review; synthetic records, mock transport.

Reuse only setup/helpers, not the T287/T289 test suites. Temporary fixture
state is isolated below var/t291-*; no live gateway, SQL or credentials.
"""
import _paths
import asyncio
import copy
import tempfile
import unittest
from unittest.mock import patch

import test_pet_pocket_move_session as fixture
from test_owner_pet_session import conversion, packet

TEMPORARY_DIRECTORY = tempfile.TemporaryDirectory


class PocketMoveReview(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        (_paths.ROOT / 'var').mkdir(parents=True, exist_ok=True)
        self.temp_patch = patch('test_standalone.tempfile.TemporaryDirectory',
                                lambda: TEMPORARY_DIRECTORY(prefix='t291-', dir=_paths.ROOT / 'var'))
        self.temp_patch.start()
        await fixture.PetPocketMoveSessionTests.asyncSetUp(self)

    async def asyncTearDown(self):
        try:
            await fixture.PetPocketMoveSessionTests.asyncTearDown(self)
        finally:
            self.temp_patch.stop()

    move = fixture.PetPocketMoveSessionTests.move
    status = fixture.PetPocketMoveSessionTests.status
    expire = fixture.PetPocketMoveSessionTests.expire

    async def test_api_rejects_swaps_distinguished_only_by_each_time_field(self):
        for offset in (92, 96, 104, 110, 116):
            target = bytearray(fixture.at_slot(self.source_body, 0))
            target[offset + 1] ^= 1
            await self.b.on_packet(target, 101)
            obj = dict(self.obj, expected_target=copy.deepcopy(self.b.world['pets']['1:0']))
            with self.subTest(record_offset=offset), self.assertRaises(ValueError):
                await self.move(obj)
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b.pet_summon_requests, {})

    async def test_origin_is_not_current_after_recall_until_complete_67(self):
        await self.b.on_packet(packet(storage=0, slot=2), 101)
        await self.b.on_packet(b'\x53\x02', 102)
        await self.b.on_packet(conversion(0x8e, pocket=0), 103)
        derived = copy.deepcopy(self.b.world['pets']['1:0'])
        self.assertEqual(derived['origin']['storage'], 0)
        self.assertEqual(derived['storage'], 1)
        for obj in (dict(self.obj, expected_target=derived),
                    dict(self.obj, source_slot=0, target_slot=1, expected_source=derived)):
            with self.assertRaises(ValueError):
                await self.move(obj)
        self.assertEqual(self.frames, [])
        await self.b.on_packet(packet(slot=0, marker=23), 104)
        obj = dict(self.obj, source_slot=0, target_slot=1,
                   expected_source=copy.deepcopy(self.b.world['pets']['1:0']))
        self.assertEqual((await self.move(obj))['status'], 'pending')

    async def test_write_lock_rechecks_target_world_rows_and_hidden_lifecycle(self):
        for change in ('target', 'source_row', 'target_row', 'unrelated_row', 'hidden_cycle'):
            h = PocketMoveReview()
            await h.asyncSetUp()
            zone = h.b.client.zone
            await zone.lock.acquire()
            task = asyncio.create_task(h.move())
            try:
                for _ in range(100):
                    if h.b.pet_summon_pending is not None:
                        break
                    await asyncio.sleep(0)
                self.assertIsNotNone(h.b.pet_summon_pending)
                if change == 'target':
                    await h.b.on_packet(packet(slot=0, marker=17), 101)
                elif change == 'hidden_cycle':
                    for body in (packet(slot=5), b'\x91\x05'):
                        h.b.skill_rx_seq += 1
                        h.b.owner_pets.apply(body, h.b.epoch, h.b.skill_rx_seq)
                elif change == 'source_row':
                    h.b.world['pets']['1:19']['hp'] -= 1
                else:
                    h.b.world['pets']['1:0' if change == 'target_row' else '1:5'] = {}
                zone.lock.release()
                with self.subTest(change=change):
                    self.assertEqual((await task)['status'], 'unconfirmed')
                    self.assertEqual(h.frames, [])
                    self.assertTrue(h.aborted)
            finally:
                if zone.lock.locked():
                    zone.lock.release()
                if not task.done():
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                await h.asyncTearDown()

    async def test_real_owner_hook_accounts_for_unrelated_packets_between_stages(self):
        await self.move()
        await self.b.on_packet(b'\x91\x13', 101)
        await self.b.on_packet(packet(slot=7), 102)
        await self.b.on_packet(b'\x90\x12', 103)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(fixture.at_slot(self.source_body, 0), 104)
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_missing_update_between_stages_cannot_be_repaired(self):
        await self.move()
        await self.b.on_packet(b'\x91\x13', 101)
        for body in (packet(slot=5), b'\x91\x05'):
            self.b.skill_rx_seq += 1
            self.b.owner_pets.apply(body, self.b.epoch, self.b.skill_rx_seq)
        await self.b.on_packet(fixture.at_slot(self.source_body, 0), 102)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertIn('1:0', self.b.world['pets'])
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_late_send_error_after_dual_evidence_keeps_confirmation(self):
        async def drain():
            await self.b.on_packet(b'\x91\x13', 101)
            await self.b.on_packet(fixture.at_slot(self.source_body, 0), 102)
            raise OSError('synthetic drain failure')
        self.drain_hook = drain
        self.assertEqual((await self.move())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(self.timers, [])
        self.assertEqual(len(self.frames), 1)

    async def test_old_callbacks_do_not_touch_replacement_context(self):
        for coordinate in ('epoch', 'world', 'zone', 'entry_generation', 'owner_pet_context'):
            for ending in ('error', 'timer'):
                h = PocketMoveReview()
                await h.asyncSetUp()
                release, entered = asyncio.Event(), asyncio.Event()
                request = None
                try:
                    async def drain():
                        entered.set()
                        await release.wait()
                        raise OSError('old drain')
                    if ending == 'error':
                        h.drain_hook = drain
                        request = asyncio.create_task(h.move())
                        await entered.wait()
                    else:
                        await h.move()
                    old = h.b.pet_summon_pending
                    fixture.fixture.PetSummonSessionTests.replace_context(h, coordinate)
                    world, events = copy.deepcopy(h.b.world), list(h.b.events)
                    if ending == 'timer':
                        await h.expire()
                    else:
                        release.set()
                        await request
                    with self.subTest(coordinate=coordinate, ending=ending):
                        self.assertEqual(old['receipt']['result']['status'], 'unconfirmed')
                        self.assertEqual(h.b.world, world)
                        self.assertEqual(list(h.b.events), events)
                        self.assertFalse(h.aborted)
                        self.assertEqual(len(h.frames), 1)
                finally:
                    release.set()
                    if request is not None and not request.done():
                        request.cancel()
                        await asyncio.gather(request, return_exceptions=True)
                    await h.asyncTearDown()

    async def test_recall_and_move_share_id_space_and_pending_reservation(self):
        await self.b.on_packet(packet(storage=0, slot=2), 101)
        recall = dict(epoch=self.b.epoch, request_id='pocket-move', active_slot=2,
                      expected_source=copy.deepcopy(self.b.world['pets']['0:2']))
        await self.b.api_post('/api/pets/recall', recall)
        for obj in (self.obj, dict(self.obj, request_id='different')):
            with self.assertRaises(ValueError):
                await self.move(obj)
        self.assertEqual(len(self.frames), 1)

    async def test_partial_timeout_and_late_packets_never_confirm_or_resend(self):
        await self.move()
        await self.b.on_packet(b'\x91\x13', 101)
        await self.expire()
        await self.b.on_packet(fixture.at_slot(self.source_body, 0), 102)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertNotIn('1:0', self.b.world['pets'])
        with self.assertRaises(ValueError):
            await self.move()
        self.assertEqual(len(self.frames), 1)


if __name__ == '__main__':
    unittest.main()
