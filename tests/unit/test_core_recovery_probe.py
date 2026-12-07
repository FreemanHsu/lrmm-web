"""Offline verification of the opt-in probe's cut, using real gateway parsing."""
import _paths
import copy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import test_core_session

spec = importlib.util.spec_from_file_location('core_recovery_probe', _paths.ROOT / 'tests/browser/test_core_recovery.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class CoreRecoveryProbe(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_core_session.CoreSession.asyncSetUp(self)
        # Shared setup feeds the original 67 records through the dispatcher;
        # the probe must retain that same private client/world/zone context.
        state = self.b.__dict__
        self.output = patch.object(probe, 'OUT', Path(self.tmp.name).resolve())
        self.output.start()
        self.addCleanup(self.output.stop)
        self.b = probe.Probe()
        self.b.__dict__.update(state)
        self.assertTrue(self.b._owner_pet_current())
        self.assertEqual(set(self.b.owner_pets.snapshot()['records']),
                         set(self.b.world['pets']))
        self.b.intent = copy.deepcopy(self.obj)
        self.b.before_pickup_keys = set(self.b.world['pets'])
        self.b.armed = True
        self.b.pickup_sends = 1
        await self.b.api_post('/api/core/pickup', self.obj)

    async def asyncTearDown(self):
        await test_core_session.CoreSession.asyncTearDown(self)

    async def test_actual_67_application_is_saved_before_abort_and_87(self):
        with self.assertRaisesRegex(ConnectionResetError, 'before own 87'):
            await self.b.on_packet(self.wire, 123)
        self.assertTrue(self.aborted)
        self.assertFalse(self.b.armed)
        cut = json.loads((Path(self.tmp.name).resolve() / 'cut.json').read_text())
        self.assertEqual(cut['packet'], self.wire.hex())
        self.assertEqual(cut['operation']['status'], 'pending')
        self.assertEqual(cut['new_pet'], self.b.world['pets']['1:3'])
        current = self.b.owner_pets.snapshot()['records']['1:3']
        self.assertEqual(cut['new_pet']['generation'], current['generation'])
        self.assertEqual(cut['new_pet']['origin'], current['projection']['origin'])
        self.assertEqual(cut['new_pet']['origin']['record_hex'], self.wire[1:].hex())
        self.assertEqual(cut['new_pet']['provenance'], 'packet')
        self.assertFalse(cut['own_87_applied'])
        self.assertIn('4', self.b.world['drops'])
        self.assertEqual(self.sent, [b'\x81\x04\0'])

    async def test_existing_pet_update_is_not_a_cut(self):
        packet = b'\x67' + bytes.fromhex(self.b.world['pets']['1:0']['record_hex'])
        await self.b.on_packet(packet, 123)
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.aborted)

    async def test_ack_first_cannot_be_claimed_as_67_before_87(self):
        await self.b.on_packet(self.ack, 122)
        await self.b.on_packet(self.wire, 123)
        self.assertTrue(self.b.own_ack_applied)
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.aborted)
        self.assertEqual(self.b.world['inventory_operation']['status'], 'confirmed')

    async def test_wrong_epoch_cannot_cut_new_session(self):
        self.b.intent['epoch'] = 0
        await self.b.on_packet(self.wire, 123)
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.aborted)
