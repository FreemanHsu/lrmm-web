"""T118 offline checks: actual Probe.on_packet/super projection, fake owned transport."""
import _paths
import asyncio
import copy
import importlib.util
import json
from pathlib import Path
import socket
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import bridge
import standalone
from inventory_transfer import InventoryTransfer

SPEC = importlib.util.spec_from_file_location('transfer_recovery',
    _paths.ROOT / 'tests/browser/test_inventory_transfer_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


def world():
    pocket = {str(i): probe.item(i, 1, 100+i) for i in range(20)}
    pocket['18'], pocket['17'] = probe.item(18, 986), probe.item(17, 1, 806)
    return dict(map='111', player=dict(name='arlen1707', hp=100, max_hp=100, status=0,
        gold=probe.GOLD, cell=[176, 116]),
        pets={str(i): dict(storage=1, slot=i, resource=400+i, name='synthetic',
            budget=0, sex=0, variant=0, record91=0, stats=[0]*14) for i in range(8)},
        inventory=dict(pocket=pocket, equipment={str(i): probe.item(i, 1, 200+i) for i in range(11)}),
        combat=dict(target=None), pickup_pending={}, entities={}, initial_sections={},
        pets_snapshot_complete=True, skills_snapshot_complete=True, inventory_operation=None)


def packed(row):
    return struct.pack('<HHBBIBB', *(row[k] for k in
        ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')))


def delta(row):
    return bytes([0x85, row['slot'], 1]) + packed(row)


def full68(inv):
    return b'\x68' + b''.join(bytes([len(inv[k])]) + b''.join(bytes([r['slot']])+packed(r)
        for r in inv[k].values()) for k in ('pocket', 'equipment'))


class FakeClient:
    def __init__(self, owner):
        self.owner, self.sends, self.aborts = owner, [], 0
        self.zone = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(abort=self.abort)))
        self.cancel = False

    def abort(self):
        self.aborts += 1

    async def send_guarded(self, payload, guard):
        if not guard():
            raise AssertionError('Stale synthetic send')
        if self.cancel == 'before':
            raise asyncio.CancelledError()
        self.sends.append(payload)
        self.owner.trace('send', 'zone', payload[0], len(payload))
        if self.cancel == 'after':
            raise asyncio.CancelledError()


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name).resolve()
        for module in (bridge, standalone):
            runtime = patch.object(module, 'RUNTIME', self.output)
            runtime.start()
            self.addCleanup(runtime.stop)
        self.network = patch.object(socket, 'socket', side_effect=AssertionError('Network forbidden'))
        self.network.start()
        self.addCleanup(self.network.stop)
        self.timers = []
        self.b = self.make_probe()

    async def asyncTearDown(self):
        for timer in self.timers:
            timer.close()

    def make_probe(self):
        b = probe.Probe(self.output)
        b.epoch, b.world, b.phase = 7, world(), 'online'
        b.client = FakeClient(b)
        b.ready = b.desired = b.loaded = True
        b.seen.add(0x68)
        b.task = self.timers.append
        return b

    async def start(self, b=None):
        b = b or self.b
        intent = dict(epoch=b.epoch, request_id='t118-split-once', source_slot=18, target_slot=79,
                      count=1, expected_source=probe.item(18, 986), expected_target=None)
        b.arm(intent)
        return await b.transfer_inventory(intent)

    async def test_real_super_applies_source_then_exception_discards_buffered_target(self):
        await self.start()
        b = self.b
        reached = []
        async def buffered_frames():
            await b.on_packet(delta(probe.item(18, 985)), 10)
            reached.append('target')
            await b.on_packet(delta(probe.item(79, 1)), 11)
        with self.assertRaisesRegex(ConnectionResetError, 'Controlled cut'):
            await buffered_frames()
        self.assertEqual(reached, [])
        self.assertEqual(b.world['inventory']['pocket']['18'], probe.item(18, 985))
        self.assertNotIn('79', b.world['inventory']['pocket'])
        self.assertEqual(b.bound_operation._observed, {18})
        self.assertEqual(b.cut['operation']['status'], 'pending')
        self.assertTrue(b.cut['source_observed'])
        self.assertFalse(b.cut['target_observed'])
        self.assertEqual(b.client.sends, [bytes.fromhex('8300124f0100')])
        self.assertEqual(b.client.aborts, 1)
        self.assertEqual(json.loads((self.output / 'cut.json').read_text()), b.cut)

    async def test_target_first_wrong_or_unchanged85_fail_after_real_projection(self):
        for row in (probe.item(79, 1), probe.item(18, 986), probe.item(18, 984), probe.item(19, 1, 119)):
            with self.subTest(row=row):
                b = self.make_probe()
                await self.start(b)
                with self.assertRaises(probe.BoundaryError):
                    await b.on_packet(delta(row), 10)
                self.assertEqual(b.world['inventory']['pocket'][str(row['slot'])], row)
                self.assertIsNone(b.cut)
                self.assertIsNotNone(b.boundary_failure)
                self.assertFalse(b.desired)
                self.assertEqual(b.transfer_sends, 1)

    async def test_full68_unchanged_partial_complete_never_create_cut(self):
        for shape in ('unchanged', 'partial', 'complete'):
            b = self.make_probe()
            await self.start(b)
            inv = copy.deepcopy(b.world['inventory'])
            if shape != 'unchanged':
                inv['pocket']['18'] = probe.item(18, 985)
            if shape == 'complete':
                inv['pocket']['79'] = probe.item(79, 1)
            with self.assertRaises(probe.BoundaryError):
                await b.on_packet(full68(inv), 10)
            self.assertEqual(b.world['inventory'], inv)
            self.assertIsNone(b.cut)
            self.assertFalse(b.desired)

    async def test_already_confirmed_cannot_be_relabelled_partial(self):
        await self.start()
        b = self.b
        b.armed = False
        await b.on_packet(delta(probe.item(79, 1)), 10)
        await b.on_packet(delta(probe.item(18, 985)), 11)
        self.assertEqual(b.inventory_requests[b.intent['request_id']]['status'], 'confirmed')
        b.armed = True
        with self.assertRaises(probe.BoundaryError):
            await b.on_packet(delta(probe.item(18, 985)), 12)
        self.assertIsNone(b.cut)

    async def test_context_and_same_operation_are_required_without_aborting_new_zone(self):
        for coordinate in ('epoch', 'client', 'world', 'zone', 'operation', 'request'):
            b = self.make_probe()
            await self.start(b)
            original = b.client
            replacement = None
            if coordinate == 'epoch':
                b.epoch += 1
            elif coordinate == 'client':
                replacement = b.client = FakeClient(b)
            elif coordinate == 'world':
                b.world = world()
            elif coordinate == 'zone':
                replacement = FakeClient(b)
                b.client.zone = replacement.zone
            elif coordinate == 'operation':
                b.inventory_intent = InventoryTransfer('other', 18, 79, 1, b.world['inventory']['pocket'])
            else:
                b.intent['request_id'] = 'different'
            with self.assertRaises(probe.BoundaryError):
                await b.on_packet(delta(probe.item(18, 985)), 10)
            self.assertIsNone(b.cut, coordinate)
            self.assertFalse(b.desired, coordinate)
            if coordinate in ('epoch', 'client', 'world', 'zone'):
                self.assertEqual(original.aborts, 0, coordinate)
            if replacement:
                self.assertEqual(replacement.aborts, 0, coordinate)

    async def test_cancelled_send_preserves_cancellation_and_never_retries(self):
        for boundary, sends in (('before', 0), ('after', 1)):
            b = self.make_probe()
            b.client.cancel = boundary
            with self.assertRaises(asyncio.CancelledError):
                await self.start(b)
            self.assertEqual(b.transfer_sends, sends)
            self.assertEqual(b.bound_operation._state, 'unconfirmed')
            self.assertFalse(b.desired)
            with self.assertRaises(AssertionError):
                await b.transfer_inventory(b.intent)
            self.assertEqual(len(b.client.sends), sends)
            self.assertIsNone(b.cut)

    async def test_partial_latches_unknown_new_snapshot_cannot_backfill_or_resend(self):
        b = self.b
        baseline = dict(inventory=copy.deepcopy(b.world['inventory']), pets=probe.pets(b.world))
        await self.start()
        with self.assertRaises(ConnectionResetError):
            await b.on_packet(delta(probe.item(18, 985)), 10)
        original = b.bound_operation
        b.set_phase('reconnecting')
        self.assertEqual(b.inventory_requests[b.intent['request_id']]['status'], 'unconfirmed')
        self.assertEqual(original._state, 'unconfirmed')
        self.assertTrue(b.prior_intent_evidence['prior_session'])
        b.epoch += 1
        b.client, b.world = FakeClient(b), world()
        b.inventory_intent, b.inventory_requests = None, {}
        inv = copy.deepcopy(b.world['inventory'])
        inv['pocket']['18'], inv['pocket']['79'] = probe.item(18, 985), probe.item(79, 1)
        await b.on_packet(full68(inv), 11)
        b.ready = b.loaded = True
        b.phase = 'online'
        probe.verify_recovered(b, baseline, 7)
        self.assertEqual(original._observed, {18})
        b.world['player']['name'] = 'another-character'
        with self.assertRaisesRegex(AssertionError, 'arlen1707'):
            probe.verify_recovered(b, baseline, 7)
        b.world['player']['name'] = 'arlen1707'
        self.assertEqual(b.client.sends, [])
        with self.assertRaises(AssertionError):
            await b.transfer_inventory(b.intent)
        self.assertEqual(b.transfer_sends, 1)
        # A new authoritative layout mismatch is a failure, never a compensation.
        b.world['inventory']['pocket']['79']['count'] = 2
        with self.assertRaises(AssertionError):
            probe.verify_recovered(b, baseline, 7)
        self.assertEqual(b.client.sends, [])

    async def test_baseline_exact_content_hash_link_and_fixed_assets(self):
        report = _paths.ROOT / 'docs/evidence/t113-inventory-transfer-live/report.json'
        saved = _paths.ROOT / 'docs/evidence/t113-inventory-transfer-save.json'
        baseline = probe.load_baseline(report, saved)
        self.assertEqual(baseline['inventory']['pocket']['18'], probe.item(18, 986))
        altered = json.loads(saved.read_text())
        altered['source_sha256_start'][probe.REPORT_KEY] = '0'*64
        altered['source_sha256_end'][probe.REPORT_KEY] = '0'*64
        path = self.output / 'wrong-link.json'
        path.write_text(json.dumps(altered))
        with self.assertRaisesRegex(AssertionError, 'fingerprint'):
            probe.load_baseline(report, path)


if __name__ == '__main__':
    unittest.main()
