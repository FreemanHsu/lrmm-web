"""Root dispatcher checks; synthetic entry, no game transport or reward send."""
import _paths
import copy
import struct
import unittest
from unittest.mock import patch

import test_pet_entry_session as fixtures
from starter_reward_snapshot import normalize_snapshot


def entry():
    record = bytearray(106)
    record[:10] = b'1707120701'
    struct.pack_into('<H', record, 14, 130)
    record[16:18] = bytes((134, 157))
    return b'\x66' + struct.pack('<IH', 777, 9) + record + b'\0' * 7


class StarterSnapshotDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixtures.PetEntrySession.asyncSetUp(self)
        self.b.entry_generation = 3
        self.b.client.character = dict(slot=1, name='1707120701', type=0, pets=[])
        # Reuse the existing bounded synthetic map, never generated game assets.
        from pathlib import Path
        folder = Path(self.tmp.name) / 'web/maps/130'
        folder.mkdir()
        folder.joinpath('world.json').write_bytes(folder.parent.joinpath('111/world.json').read_bytes())

    async def asyncTearDown(self):
        await fixtures.PetEntrySession.asyncTearDown(self)

    async def enter(self, quest=True):
        packets = [entry(), b'\x68\0\0', b'\x4a\0', b'\x46\0\0', b'\x44\x0a' + bytes(20), b'\xce']
        if quest:
            packets.insert(4, b'\x43\0\0')
        for body in packets:
            await self.b.on_packet(body, 100)

    async def test_complete_baseline_and_proofs_precede_entry_ack(self):
        observed = []
        async def send(payload):
            if payload == b'\x69':
                observed.append(self.b.current_starter_baseline())
            self.sent.append(payload)
        self.b.client.send = send
        await self.enter()
        self.assertIsNone(self.b.starter_snapshot_error)
        self.assertTrue(self.b.ready)
        self.assertEqual(len(observed), 1)
        self.assertEqual(observed[0]['snapshot']['world']['map'], '130')
        self.assertEqual(self.sent, [b'\x69'])

    async def test_ready_without_43_remains_incomplete_until_current_43(self):
        await self.enter(quest=False)
        self.assertTrue(self.b.ready)
        self.assertIn('barrier.quests43', normalize_snapshot(self.b.current_starter_snapshot())['missing'])
        with self.assertRaises(ValueError):
            self.b.current_starter_baseline()
        await self.b.on_packet(b'\x43\0\0', 101)
        self.assertTrue(self.b.current_starter_baseline()['snapshot']['complete'])
        self.assertEqual(self.sent, [b'\x69'])

    async def test_observer_failure_latches_feature_only_and_next_entry_resets(self):
        real = self.b.observe_starter_snapshot_packet
        def fail(body):
            if body[0] == 0x68:
                raise ValueError('Synthetic observer failure')
            return real(body)
        with patch.object(self.b, 'observe_starter_snapshot_packet', fail):
            await self.enter()
        self.assertTrue(self.b.ready)
        self.assertEqual(self.b.world['inventory'], {'pocket': {}, 'equipment': {}})
        self.assertEqual(self.sent, [b'\x69'])
        self.assertEqual(self.b.starter_snapshot_error, 'entry_evidence_unavailable')
        with self.assertRaises(ValueError):
            self.b.current_starter_snapshot()
        self.assertEqual(sum(e['type'] == 'starter_snapshot_unavailable' for e in self.b.events), 1)
        await self.enter()
        self.assertIsNone(self.b.starter_snapshot_error)
        self.assertTrue(self.b.current_starter_baseline()['snapshot']['complete'])

    async def test_current_gold_title_and_inventory_deltas_preserve_evidence(self):
        await self.enter()
        await self.b.on_packet(b'\xbe' + struct.pack('<I', 123), 101)
        await self.b.on_packet(b'\x57\x01\0', 102)
        await self.b.on_packet(b'\x85\0\x01' + struct.pack('<HHBBIBB', 8593, 99, 0, 0, 0, 0, 0), 103)
        after = normalize_snapshot(self.b.current_starter_snapshot())
        self.assertTrue(after['complete'])
        self.assertEqual(after['world']['player']['gold'], 123)
        self.assertEqual(after['world']['player']['nickname'], 1)
        self.assertEqual(after['item_totals'], [{'resource': 8593, 'quantity': 99}])
        self.assertEqual(self.sent, [b'\x69'])

    async def test_phase_and_handoff_invalidate_before_replacement(self):
        await self.enter()
        old = copy.deepcopy(self.b.current_starter_snapshot())
        self.b.set_phase('reconnecting')
        with self.assertRaises(ValueError):
            self.b.current_starter_snapshot()
        await self.enter()
        self.assertGreater(self.b.epoch, old['epoch'])
        self.b.begin_transition(200)
        self.assertIsNone(self.b._starter_snapshot_context)
        self.assertIsNone(self.b.world)
        with self.assertRaises(ValueError):
            self.b.current_starter_snapshot()
