"""T850 bounded offline probes; fake transport, no sockets/accounts/assets."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tests/unit'))
import _paths
import asyncio
import copy
import unittest
import test_stat_item_session as prior
from client import Connection, ProtocolError


class BoundaryProbes(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = prior.StatItemSessionTests.asyncSetUp
    asyncTearDown = prior.StatItemSessionTests.asyncTearDown
    prepare = prior.StatItemSessionTests.prepare
    use = prior.StatItemSessionTests.use
    stat = prior.StatItemSessionTests.stat
    reduce = prior.StatItemSessionTests.reduce
    update = prior.StatItemSessionTests.update

    async def test_actual_connection_write_then_drain_success(self):
        self.prepare(4368)
        case = self
        stages = []
        class Writer:
            def write(self, frame):
                stages.append(('write', case.b.stat_item_delay_state()['remaining_ms']['4368']))
                case.sent.append(frame)
            async def drain(self):
                case.clock_ms += 100
                stages.append(('drain', case.b.stat_item_delay_state()['remaining_ms']['4368']))
        connection = Connection(None, Writer(), 0, 'zone', lambda *a: None)
        async def send(payload, guard):
            self.assertEqual(self.b.stat_item_delay_state()['remaining_ms'], {})
            await connection.send(payload, wrapped=True, guard=guard)
        self.b.client.send_guarded = send
        self.assertEqual((await self.use())['status'], 'pending')
        self.assertEqual(stages, [('write', 316), ('drain', 216)])
        self.assertEqual(self.b.stat_item_delay_state()['remaining_ms']['4368'], 316)
        self.assertEqual(len(self.sent), 1)

    async def test_delay_rechecked_after_transport_queue(self):
        self.prepare(4368)
        gate = self.b._stat_delay_owner()[0]
        async def send(payload, guard):
            gate.record(4368, 315)  # Simulate a time-table change after acceptance.
            self.assertFalse(guard())
            raise ProtocolError('synthetic blocked guard')
        self.b.client.send_guarded = send
        self.assertEqual((await self.use())['status'], 'unconfirmed')
        self.assertFalse(self.sent)
        self.assertFalse(self.b.inventory_intent._stat_delay_recorded)
        self.assertEqual(gate.snapshot()['remaining_ms']['4368'], 316)

    async def test_cancel_after_possible_write_retains_unknown_and_delay(self):
        self.prepare(4368)
        gate = self.b._stat_delay_owner()[0]
        wrote = asyncio.Event()
        async def send(payload, guard):
            self.assertTrue(guard()); self.sent.append(payload); wrote.set()
            await asyncio.Event().wait()
        self.b.client.send_guarded = send
        pending = asyncio.create_task(self.use())
        await wrote.wait(); self.clock_ms += 80; pending.cancel()
        with self.assertRaises(asyncio.CancelledError): await pending
        self.assertEqual(gate.snapshot()['remaining_ms']['4368'], 316)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'unconfirmed')
        self.clock_ms += 316
        self.assertEqual(gate.snapshot()['remaining_ms'], {})
        self.assertIsNotNone(self.b.inventory_intent)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'unconfirmed')
        self.assertEqual(len(self.sent), 1)

    async def test_send_return_after_owner_replacement_only_extends_old_gate(self):
        self.prepare(4368)
        original = self.b._stat_delay_owner()[0]
        async def send(payload, guard):
            self.assertTrue(guard()); self.sent.append(payload); self.clock_ms += 100
            self.b.epoch += 1; self.b.entry_generation += 1
            self.b.client = copy.copy(self.b.client)
            self.b.client.character = {'name': 'other-owner', 'slot': 1}
            self.b.world = copy.deepcopy(self.b.world)
            self.b.world['player']['name'] = 'other-owner'
            self.b.inventory_intent = None; self.b.inventory_requests = {}
            self.b.world['inventory_operation'] = None
        self.b.client.send_guarded = send
        with self.assertRaises(ValueError): await self.use()
        self.assertEqual(original.snapshot()['remaining_ms']['4368'], 316)
        current = self.b.stat_item_delay_state()
        self.assertEqual(current['remaining_ms'], {})
        self.assertEqual(current['blocked_ms'], 967)
        self.assertIsNone(self.b.world['inventory_operation'])
        self.assertFalse(self.aborted)
        self.assertEqual(self.b.inventory_requests, {})

    async def test_owner_not_ready_cannot_start_cold_hold_and_refresh_is_read_only(self):
        self.prepare(4368); self.b._stat_delay_owners.clear(); self.clock_ms = 0
        self.b.world['map'] = 57  # Minimal packet fixture omits snapshot metadata.
        self.b.ready = False
        self.assertIsNone(self.b.stat_item_delay_state())
        self.clock_ms = 2000; self.b.ready = True
        self.assertEqual(self.b.state()['world']['consumable_delay_state']['blocked_ms'], 967)
        self.clock_ms = 2966
        with self.assertRaises(ValueError): await self.use()
        self.clock_ms = 2967; await self.use()
        gate = self.b._stat_delay_owner()[0]
        self.clock_ms += 50
        refreshed = copy.deepcopy(self.b.state())
        self.assertEqual(refreshed['world']['consumable_delay_state']['remaining_ms']['4368'], 266)
        self.b.ready = False; self.b.epoch += 1
        self.assertIsNone(self.b.stat_item_delay_state())
        self.clock_ms += 10; self.b.ready = True
        self.assertIs(self.b._stat_delay_owner()[0], gate)
        self.assertEqual(self.b.stat_item_delay_state()['remaining_ms']['4368'], 256)
        self.assertEqual(len(self.sent), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
