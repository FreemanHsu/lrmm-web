"""T289 real Standalone/Connection with synthetic owner records and writer.

No network, account, cache, SQL, or actual pet movement. Uses the existing
entry fixture to exercise owner barriers and the shared operation reservation.
"""
import _paths
import asyncio
import copy
import unittest
from unittest.mock import patch

import test_pet_summon_session as fixture
from test_owner_pet_session import packet


def at_slot(body, slot):
    result = bytearray(body)
    result[2] = slot
    return bytes(result)


class PetPocketMoveSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.summon_obj = self.obj
        self.source_body = packet(slot=19)
        self.obj = dict(epoch=self.b.epoch, request_id='pocket-move',
                        source_slot=19, target_slot=0,
                        expected_source=copy.deepcopy(self.b.world['pets']['1:19']),
                        expected_target=None)

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def move(self, obj=None):
        return await self.b.api_post('/api/pets/move', self.obj if obj is None else obj)

    def status(self):
        return self.b.world['pet_operation']['status']

    async def expire(self):
        with patch('pet_summon_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)

    async def test_empty_move_requires_both_received_stages_and_id_replay(self):
        sent = []
        original = self.b.client.send_guarded
        async def send(body, guard):
            sent.append(body)
            await original(body, guard)
        self.b.client.send_guarded = send
        result = await self.move()
        self.assertEqual(result['kind'], 'pet_pocket_move')
        self.assertIsNone(result['target_generation'])
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(sent, [b'\x83\x01\x13\x00'])
        self.assertEqual(len(self.frames), 1)
        self.assertIn('1:19', self.b.world['pets'])
        result['status'] = 'tampered'
        self.assertEqual((await self.move())['status'], 'pending')
        await self.b.on_packet(b'\x91\x13', 101)
        self.assertEqual(self.status(), 'pending')
        self.assertNotIn('1:19', self.b.world['pets'])
        await self.b.on_packet(at_slot(self.source_body, 0), 102)
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual((await self.move())['status'], 'confirmed')
        self.assertEqual(self.b.world['pets']['1:0']['record_hex'], at_slot(self.source_body, 0)[1:].hex())
        self.assertEqual(len(self.frames), 1)
        self.assertEqual([e['operation']['status'] for e in self.b.events if e['type']=='pet_operation'], ['pending', 'confirmed'])
        await self.expire()
        self.assertFalse(self.aborted)

    async def test_occupied_target_swaps_whole_distinct_records(self):
        target = packet(slot=0, marker=17)
        await self.b.on_packet(target, 101)
        self.obj['expected_target'] = copy.deepcopy(self.b.world['pets']['1:0'])
        result = await self.move()
        self.assertEqual(result['target_generation'], self.obj['expected_target']['generation'])
        await self.b.on_packet(at_slot(target, 19), 102)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(at_slot(self.source_body, 0), 103)
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual(self.b.world['pets']['1:19']['record_hex'], at_slot(target, 19)[1:].hex())
        self.assertEqual(len(self.frames), 1)

    async def test_strict_schema_and_source_target_full_confirmation(self):
        changes = [{'source_slot':True}, {'source_slot':19.0}, {'source_slot':20},
                   {'target_slot':False}, {'target_slot':-1}, {'target_slot':19},
                   {'epoch':True}, {'epoch':2**53}, {'request_id':''},
                   {'request_id':'bad id'}, {'expected_source':{}},
                   {'expected_target':{}}, {'expected_target':False}, {'extra':0}]
        for field in ('slot', 'generation', 'projection_revision'):
            source = copy.deepcopy(self.obj['expected_source'])
            source[field] = float(source[field])
            changes.append({'expected_source':source})
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.move(dict(self.obj, **change))
        for key in self.obj:
            with self.subTest(missing=key), self.assertRaises(ValueError):
                await self.move({k:v for k,v in self.obj.items() if k!=key})
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b.pet_summon_requests, {})

    async def test_same_id_different_kind_and_reverse_shared_lock(self):
        await self.move()
        for obj in (dict(self.obj, target_slot=1), dict(self.summon_obj, request_id='pocket-move')):
            with self.assertRaises(ValueError):
                if 'source_slot' in obj:
                    await self.move(obj)
                else:
                    await self.b.api_post('/api/pets/summon', obj)
        with self.assertRaises(ValueError):
            await self.b.api_post('/api/pets/summon', self.summon_obj)
        self.assertEqual(len(self.frames), 1)

    async def test_write_guard_detects_hidden_same_byte_source_generation_change(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.move())
        try:
            for _ in range(100):
                if self.b.pet_summon_pending is not None:
                    break
                await asyncio.sleep(0)
            self.assertIsNotNone(self.b.pet_summon_pending)
            await self.b.on_packet(self.source_body, 101)
        finally:
            lock.release()
        result = await task
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_failure_enumeration_is_not_a_success_or_explicit_rejection(self):
        await self.move()
        await self.b.on_packet(self.source_body, 101)
        self.assertEqual(self.status(), 'conflict')
        self.assertIn('1:19', self.b.world['pets'])
        self.assertNotIn('1:0', self.b.world['pets'])
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_timeout_closes_own_transport_without_resend(self):
        await self.move()
        await self.expire()
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)
        # Recovery has invalidated the entry. An old ID cannot bypass that
        # context gate, although its original receipt retains uncertainty.
        self.assertEqual(self.b.pet_summon_requests['pocket-move']['result']['status'], 'unconfirmed')
        with self.assertRaises(ValueError):
            await self.move()
        self.assertEqual(len(self.frames), 1)

    async def test_missing_owner_observation_never_fills_gap_from_later_record(self):
        await self.move()
        # Actual lifecycle update deliberately bypasses its normal owner hook.
        self.b.owner_pets.apply(packet(slot=7), self.b.epoch, self.b.skill_rx_seq+1)
        self.b.skill_rx_seq += 1
        await self.b.on_packet(b'\x91\x13', 101)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)


if __name__ == '__main__':
    unittest.main()
