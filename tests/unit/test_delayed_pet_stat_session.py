"""Shared original item delay across owner/pets using the real Connection lock."""
import _paths
import asyncio
from copy import deepcopy
import unittest
from protocol import crypt
from pet_stat_session import capabilities
import test_pet_stat_session as prior


class DelayedPetSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await prior.PetStatSessionTests.asyncSetUp(self)
        self.now = 0
        self.b._stat_delay_owners.clear()
        self.b._stat_delay_clock = lambda: self.now
        self.b.stat_item_delay_state()
        self.now = 967
        self.item['item'] = 4376
        for slot in (18, 19):
            self.b.world['inventory']['pocket'][str(slot)] = dict(self.item, slot=slot)

    asyncTearDown = prior.PetStatSessionTests.asyncTearDown
    receive = prior.PetStatSessionTests.receive
    update = prior.PetStatSessionTests.update
    intent = prior.PetStatSessionTests.intent

    def request(self, actor, source=18, rid='first'):
        item = deepcopy(self.b.world['inventory']['pocket'][str(source)])
        obj = dict(epoch=self.b.epoch, request_id=rid, source_slot=source, expected=item)
        if actor != 3:
            pet = self.intent(actor)
            obj.update(target=pet['target'], expected_pet=pet['expected_pet'])
        return obj

    async def send(self, actor, obj):
        return await self.b.api_post('/api/inventory/use-stat' if actor == 3 else '/api/inventory/use-pet-stat', obj)

    async def confirm(self, actor, source=18):
        value = 70 if actor == 3 else self.b.world['pets'][f'0:{actor}']['stats'][13]
        await self.receive(bytes((0xbd, actor, 11)) + value.to_bytes(2, 'little'))
        item = self.b.world['inventory']['pocket'][str(source)]
        await self.receive(self.update(source, dict(item, count=item['count']-1)))
        self.assertEqual(self.b.world['inventory_operation']['status'], 'confirmed')

    async def test_owner_pet_and_other_pet_share_item_across_slots_strict_boundary(self):
        for first, second in ((3, 0), (0, 3), (0, 1)):
            if self.frames:
                await self.asyncTearDown(); await self.asyncSetUp()
            obj = self.request(first)
            await self.send(first, obj); await self.confirm(first)
            self.assertEqual((await self.send(first, obj))['status'], 'confirmed')
            self.assertEqual(len(self.frames), 1)
            later = self.request(second, 19, 'next')
            for time in (967, 1198):
                self.now = time
                with self.assertRaises(ValueError): await self.send(second, later)
                self.assertEqual(len(self.frames), 1)
            self.now = 1199
            self.assertEqual((await self.send(second, later))['status'], 'pending')
            frame = self.frames[-1]
            self.assertEqual(crypt(frame[3:], frame[2], self.b.client.zone.mix)[-3:], bytes((0x84, 19, second)))

    async def test_pet_write_lock_rechecks_gate_and_does_not_reserve_failed_write(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.send(0, self.request(0)))
        try:
            for _ in range(40):
                if self.b.inventory_intent is not None: break
                await asyncio.sleep(0)
            self.assertIsNotNone(self.b.inventory_intent)
            gate = self.b._stat_delay_owner()[0]
            gate.record(4376, 231)
        finally:
            lock.release()
        result = await task
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertFalse(self.frames)
        self.assertEqual(gate.snapshot()['remaining_ms'], {'4376': 232})

    async def test_pet_drain_failure_retains_gate_and_unknown_after_expiry(self):
        gate = self.b._stat_delay_owner()[0]
        async def failed():
            self.assertEqual(gate.snapshot()['remaining_ms'], {'4376': 232})
            self.now += 100
            raise OSError('synthetic drain after actual local writer')
        self.drain_hook = failed
        result = await self.send(0, self.request(0))
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(gate.snapshot()['remaining_ms'], {'4376': 232})
        self.now += 232
        self.assertEqual(gate.snapshot()['remaining_ms'], {})
        self.assertEqual(self.b.world['inventory_operation']['status'], 'unconfirmed')
        self.assertFalse(self.b.ready)

    async def test_pet_uses_shared_capacity_not_a_second_twenty_slot_table(self):
        gate = self.b._stat_delay_owner()[0]
        for item in range(10000, 10020): gate.record(item, 966)
        with self.assertRaises(ValueError): await self.send(0, self.request(0))
        self.assertFalse(self.frames)
        self.assertEqual(self.b.stat_item_delay_state()['capacity_remaining_ms'], 967)

    async def test_pet_gate_retained_same_owner_across_entry_without_ack(self):
        await self.send(0, self.request(0))
        gate = self.b._stat_delay_owner()[0]
        self.b.epoch += 1; self.b.entry_generation += 1
        self.assertIs(self.b._stat_delay_owner()[0], gate)
        self.assertEqual(self.b.stat_item_delay_state()['remaining_ms'], {'4376': 232})
        self.assertEqual(self.b.world['inventory_operation']['status'], 'pending')


if __name__ == '__main__': unittest.main()
