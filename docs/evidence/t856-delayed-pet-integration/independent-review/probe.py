"""T858: two bounded synthetic owner-switch probes, no sockets or credentials."""
import asyncio
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tests/unit'))
import test_delayed_pet_stat_session as fixture


class OwnerSwitchProbes(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.x = fixture.DelayedPetSessionTests()
        await self.x.asyncSetUp()

    async def asyncTearDown(self):
        await self.x.asyncTearDown()

    def switch_owner(self):
        x = self.x
        x.b.set_phase('reconnecting')  # Real invalidation, never an old ACK.
        x.b.epoch += 1
        x.b.world = deepcopy(x.b.world)
        x.b.world['player']['name'] = 'synthetic-new-owner'
        x.b.client.character = dict(x.b.client.character, name='synthetic-new-owner', slot=1)
        x.b.inventory_intent = None
        x.b.inventory_requests = {}
        x.b.world['inventory_operation'] = None
        x.b.ready = True  # Only owner-key/finally probe, not full re-entry validation.
        return x.b._stat_delay_owner()[0]

    async def test_delayed_pet_owner_switch_while_queued_has_no_write_or_reservation(self):
        x = self.x
        original_gate = x.b._stat_delay_owner()[0]
        lock = x.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(x.send(0, x.request(0)))
        try:
            for _ in range(40):
                if x.b.inventory_intent is not None:
                    break
                await asyncio.sleep(0)
            self.assertIsNotNone(x.b.inventory_intent)
            original = x.b.inventory_intent
            new_gate = self.switch_owner()
        finally:
            lock.release()
        with self.assertRaises(ValueError):
            await task
        self.assertEqual(x.frames, [])
        self.assertEqual(original.public()['status'], 'unconfirmed')
        self.assertEqual(original_gate.snapshot()['remaining_ms'], {})
        self.assertEqual(new_gate.snapshot()['remaining_ms'], {})
        self.assertIsNone(x.b.world['inventory_operation'])

    async def test_delayed_pet_finally_extends_original_owner_after_switch_and_drain_failure(self):
        x = self.x
        original_gate = x.b._stat_delay_owner()[0]
        captured = {}

        async def drain():
            captured['operation'] = x.b.inventory_intent
            self.assertEqual(original_gate.snapshot()['remaining_ms'], {'4376': 232})
            x.now += 100
            captured['gate'] = self.switch_owner()
            raise OSError('synthetic drain after owner replacement')

        x.drain_hook = drain
        with self.assertRaises(ValueError):
            await x.send(0, x.request(0))
        self.assertEqual(len(x.frames), 1)
        self.assertEqual(original_gate.snapshot()['remaining_ms'], {'4376': 232})
        self.assertEqual(captured['gate'].snapshot()['remaining_ms'], {})
        self.assertEqual(captured['operation'].public()['status'], 'unconfirmed')
        self.assertIsNone(x.b.world['inventory_operation'])
        self.assertFalse(x.aborted)


if __name__ == '__main__':
    unittest.main(verbosity=2)
