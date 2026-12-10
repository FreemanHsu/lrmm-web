"""Synthetic offline notifications, real dispatcher and current PetLifecycle.

No packet in this file is a recovered T1593 payload. No sockets or credentials.
"""
import _paths
import asyncio
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import standalone
from battle_feedback import decode_battle_feedback
from pet_lifecycle import PetLifecycle
from pet_snapshot import PetSnapshot
from test_pet_lifecycle import packet


class DecodeBattleFeedbackTests(unittest.TestCase):
    def test_exact_shapes_and_unsigned_results(self):
        for slot in range(3):
            self.assertEqual(decode_battle_feedback(bytes((0x92, slot))),
                             {'kind': 'pet_level_limit', 'active_slot': slot})
        for a, b in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 255)):
            self.assertEqual(decode_battle_feedback(bytearray((0x5f, a, b))),
                             {'kind': 'drop_sound', 'item_result': a, 'core_result': b})

    def test_bad_lengths_slots_types_and_unknown_opcode_rejected(self):
        for body in (b'', b'\x92', b'\x92\x03', b'\x92\xff', b'\x92\x00\x00',
                     b'\x5f', b'\x5f\x01', b'\x5f\x01\x01\x00', b'\x91\x00',
                     None, True, 146, '9200', [146, False], [95, 1, 1],
                     memoryview(b'\x92\x00')):
            with self.subTest(body=repr(body)), self.assertRaises(ValueError):
                decode_battle_feedback(body)


class BattleFeedbackDispatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runtime = Path(self.tmp.name)
        self.runtime_patch = patch.object(standalone, 'RUNTIME', self.runtime)
        self.runtime_patch.start()
        # No Bridge constructor (which creates shared runtime/token). Actual emit
        # and on_packet methods run with an isolated event log and no transport.
        self.b = object.__new__(standalone.StandaloneBridge)
        b = self.b
        b.log = self.runtime / 'events.ndjson'
        b.events = []; b.listeners = set(); b.serial = 0
        b.epoch = 7; b.entry_generation = 4; b.skill_rx_seq = 10
        b.capture_packets = True; b.phase = 'online'; b.ready = True
        b.client = SimpleNamespace(zone=object())
        b.world = {'player': {'entity_id': 22, 'gold': 1234},
                   'inventory': [], 'drops': {}, 'combat': {'events': []}}
        b.owner_pet_context = (b.epoch, b.client, b.world, b.client.zone, b.entry_generation)
        b.owner_pets = PetLifecycle(b.epoch)
        b.owner_pets.apply(packet(storage=0, slot=0), b.epoch, 1)
        b.pet_snapshot = PetSnapshot(); b.pet_snapshot.finish()
        self.scroll_seen = []
        b.observe_return_scroll_packet = self.scroll_seen.append

    def tearDown(self):
        self.runtime_patch.stop(); self.tmp.cleanup()

    def dispatch(self, body, t=123.5):
        asyncio.run(self.b.on_packet(body, t))

    def raw(self):
        path = self.runtime / 'transition-packets.ndjson'
        return [] if not path.exists() else [json.loads(x) for x in path.read_text().splitlines()]

    def feedbacks(self):
        return [e for e in self.b.events if e['type'] == 'battle_feedback']

    def test_current_pet_notice_is_bound_without_mutating_assets(self):
        before = copy.deepcopy(self.b.world), self.b.owner_pets.snapshot()
        self.dispatch(b'\x92\x00')
        e, = self.feedbacks()
        self.assertEqual(e['epoch'], 7); self.assertEqual(e['entry_generation'], 4)
        self.assertEqual(e['received_ms'], 123.5)
        self.assertIn('bridge_ms', e)
        self.assertEqual(e['feedback'], {'kind': 'pet_level_limit', 'active_slot': 0,
                                        'resource': 543, 'generation': 1, 'name': 'pet'})
        self.assertEqual(self.raw(), [{'epoch': 7, 'received_ms': 123.5, 'data': '9200'}])
        self.assertEqual((self.b.world, self.b.owner_pets.snapshot()), before)
        self.assertEqual(self.b.skill_rx_seq, 11)
        self.assertEqual(self.scroll_seen, [b'\x92\x00'])

    def test_drop_sound_keeps_non_one_values_and_creates_no_drop(self):
        before = copy.deepcopy(self.b.world), self.b.owner_pets.snapshot()
        for body in (b'\x5f\x01\x00', b'\x5f\x02\xff'):
            self.dispatch(body)
        self.assertEqual([e['feedback'] for e in self.feedbacks()], [
            {'kind': 'drop_sound', 'item_result': 1, 'core_result': 0},
            {'kind': 'drop_sound', 'item_result': 2, 'core_result': 255}])
        self.assertEqual([x['data'] for x in self.raw()], ['5f0100', '5f02ff'])
        self.assertEqual((self.b.world, self.b.owner_pets.snapshot()), before)

    def test_malformed_is_safe_diagnostic_only_and_does_not_throw(self):
        before = copy.deepcopy(self.b.world), self.b.owner_pets.snapshot()
        for body in (b'\x92\x03', b'\x92\x00private-synthetic', b'\x5f\x01', b'\x5f\x01\x01private-synthetic'):
            self.dispatch(body)
            event = self.b.events[-1]
            self.assertEqual(set(event), {'id', 'type', 'bridge_ms', 'epoch', 'opcode', 'bytes'})
            self.assertEqual(event['type'], 'battle_feedback_ignored')
            self.assertEqual((event['opcode'], event['bytes']), (body[0], len(body)))
        self.assertEqual(self.raw(), []); self.assertEqual(self.feedbacks(), [])
        self.assertNotIn('private-synthetic', self.b.log.read_text())
        self.assertEqual((self.b.world, self.b.owner_pets.snapshot()), before)

    def test_unowned_stale_or_incomplete_context_captures_without_notification(self):
        saved = self.b.owner_pet_context
        mutations = [lambda: setattr(self.b, 'owner_pet_context', None),
                     lambda: setattr(self.b, 'entry_generation', 5),
                     lambda: setattr(self.b, 'client', SimpleNamespace(zone=object())),
                     lambda: setattr(self.b, 'ready', False),
                     lambda: setattr(self.b, 'phase', 'transitioning'),
                     lambda: setattr(self.b.pet_snapshot, 'complete', False)]
        for mutate in mutations:
            self.b.owner_pet_context = saved; self.b.entry_generation = 4
            self.b.client = saved[1]; self.b.ready = True; self.b.phase = 'online'
            self.b.pet_snapshot.complete = True
            mutate(); self.dispatch(b'\x92\x00'); self.dispatch(b'\x5f\x01\x01')
        self.assertEqual(self.feedbacks(), [])
        self.assertEqual(len(self.raw()), 12)

    def test_absent_slot_suppressed_and_replacement_gets_new_generation(self):
        self.dispatch(b'\x92\x02')
        self.assertEqual(self.feedbacks(), [])
        self.dispatch(b'\x92\x00')
        old = copy.deepcopy(self.feedbacks()[0])
        self.b.owner_pets.apply(packet(storage=0, slot=0, marker=2), 7, 20)
        self.dispatch(b'\x92\x00')
        self.assertEqual([x['feedback']['generation'] for x in self.feedbacks()], [1, 2])
        self.assertEqual(self.feedbacks()[0], old)
        self.assertEqual(len(self.raw()), 3)

    def test_capture_off_does_not_disable_valid_notification(self):
        self.b.capture_packets = False
        self.dispatch(b'\x5f\x01\x01')
        self.assertEqual(len(self.feedbacks()), 1)
        self.assertEqual(self.raw(), [])


if __name__ == '__main__':
    unittest.main()
