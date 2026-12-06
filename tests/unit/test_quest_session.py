"""Fake-owner adapter checks only; no claim of StandaloneBridge integration."""
import _paths
import copy
import json
import unittest
from types import SimpleNamespace

from entry import map_entry
from quest_session import QuestSession
from test_quest_state import snapshot


class Owner(QuestSession):
    def __init__(self):
        self.epoch = 7
        self.entry_generation = 3
        self.client = SimpleNamespace(zone=object())
        self.world = {'player': {'nickname': 0}}
        self.phase = 'entering'
        self.ready = False
        self.skill_rx_seq = 1
        self.events = []
        self.seen = {0x66}
        self.init_quest_session()

    def emit(self, kind, **data):
        # Retain the actual event references to detect sharing with world.
        self.events.append({'type': kind, 'epoch': self.epoch, **data})

    def packet(self, wire):
        self.skill_rx_seq += 1
        handled = self.observe_quest(wire)
        if handled:
            self.seen.add(wire[0])
        return handled


class QuestSessionTests(unittest.TestCase):
    def setUp(self):
        self.owner = Owner()
        self.owner.reset_quest_entry()

    def test_init_and_reset_have_explicit_incomplete_baseline(self):
        fresh = Owner()
        self.assertIsNone(fresh.quest_context)
        self.assertFalse(fresh.packet(b'\x43\0\0'))
        self.assertEqual(fresh.events, [])
        self.assertEqual(self.owner.world['quests'], {})
        self.assertFalse(self.owner.world['quests_snapshot_complete'])
        self.assertEqual(self.owner.events, [
            {'type': 'quests_state', 'epoch': 7, 'quests': {}, 'complete': False},
            {'type': 'nickname', 'epoch': 7, 'nickname': 0}])

    def test_initial_empty_43_completes_before_ready(self):
        self.assertTrue(self.owner.packet(b'\x43\0\0'))
        self.assertTrue(self.owner.world['quests_snapshot_complete'])
        self.assertFalse(self.owner.ready)
        self.assertEqual(self.owner.events[-1]['quests'], {})

    def test_ready_without_43_does_not_imply_complete(self):
        self.owner.phase = 'online'
        self.owner.ready = True
        self.assertFalse(self.owner.world['quests_snapshot_complete'])

    def test_42_absolute_upsert_never_establishes_complete(self):
        for wire in (b'\x42\xff\xff\xff', b'\x42\xff\xff\0', b'\x42\xff\xff\0'):
            self.assertTrue(self.owner.packet(wire))
        self.assertEqual(self.owner.world['quests'], {'65535': 0})
        self.assertFalse(self.owner.world['quests_snapshot_complete'])
        self.assertEqual(self.owner.events[-1], self.owner.events[-2])

    def test_43_replaces_and_42_preserves_complete(self):
        self.owner.packet(b'\x42\xa1\0\x02')
        self.owner.packet(snapshot([(0, 255)]))
        self.assertEqual(self.owner.world['quests'], {'0': 255})
        self.owner.packet(b'\x42\xff\xff\xfe')
        self.assertEqual(self.owner.world['quests'], {'0': 255, '65535': 254})
        self.assertTrue(self.owner.events[-1]['complete'])
        self.owner.packet(b'\x43\0\0')
        self.assertEqual(self.owner.world['quests'], {})
        self.assertTrue(self.owner.world['quests_snapshot_complete'])

    def test_malformed_current_packets_leave_state_sequence_events_seen_unchanged(self):
        for complete in (False, True):
            if complete:
                self.owner.packet(snapshot([(161, 1)]))
            for wire in (b'\x43\x01\0', snapshot([(161, 1), (161, 2)]),
                         b'\x42\xa1\0', b'\x57\0', b'\x43\0\0\0'):
                before = copy.deepcopy((self.owner.world, self.owner.events, self.owner.seen))
                sequence = self.owner.quest_last_sequence
                with self.assertRaises(ValueError):
                    self.owner.packet(wire)
                self.assertEqual((self.owner.world, self.owner.events, self.owner.seen), before)
                self.assertEqual(self.owner.quest_last_sequence, sequence)

    def test_events_and_old_world_maps_are_detached(self):
        self.owner.packet(snapshot([(161, 1)]))
        event = self.owner.events[-1]
        prior = self.owner.world['quests']
        self.owner.packet(b'\x42\xa1\0\x02')
        self.assertEqual(prior, {'161': 1})
        self.assertEqual(event['quests'], {'161': 1})
        event['quests']['161'] = 255
        self.assertEqual(self.owner.world['quests'], {'161': 2})
        self.owner.world['quests']['0'] = 3
        self.assertNotIn('0', self.owner.events[-1]['quests'])

    def test_nickname_absolute_values_and_same_value_are_authoritative(self):
        for wire, value in ((b'\x57\xff\xff', 65535), (b'\x57\0\0', 0),
                            (b'\x57\0\0', 0), (b'\x57\x34\x12', 0x1234)):
            self.assertTrue(self.owner.packet(wire))
            self.assertEqual(self.owner.world['player']['nickname'], value)
            self.assertEqual(self.owner.events[-1],
                             {'type': 'nickname', 'epoch': 7, 'nickname': value})
        self.assertEqual(self.owner.world['quests'], {})
        self.assertFalse(self.owner.world['quests_snapshot_complete'])

    def test_each_context_coordinate_rejects_old_packets_without_new_world_mutation(self):
        for coordinate in ('epoch', 'client', 'world', 'zone', 'entry_generation'):
            with self.subTest(coordinate=coordinate):
                owner = Owner()
                owner.reset_quest_entry()
                owner.packet(snapshot([(161, 1)]))
                if coordinate == 'client':
                    owner.client = SimpleNamespace(zone=owner.client.zone)
                elif coordinate == 'world':
                    owner.world = copy.deepcopy(owner.world)
                elif coordinate == 'zone':
                    owner.client.zone = object()
                else:
                    setattr(owner, coordinate, getattr(owner, coordinate) + 1)
                before = copy.deepcopy((owner.world, owner.events, owner.seen))
                for wire in (b'\x43\0\0', b'\x42\xa1\0\x02', b'\x57\x01\0', b'\x43'):
                    self.assertFalse(owner.packet(wire))
                owner.invalidate_quest_context()
                self.assertEqual((owner.world, owner.events, owner.seen), before)

    def test_invalidation_latches_even_after_return_to_online(self):
        for phase in ('entering', 'transitioning', 'reconnecting', 'offline', 'failed'):
            with self.subTest(phase=phase):
                owner = Owner()
                owner.reset_quest_entry()
                owner.packet(snapshot([(161, 1)]))
                owner.phase = phase
                owner.invalidate_quest_context()
                self.assertFalse(owner.world['quests_snapshot_complete'])
                self.assertEqual(owner.events[-1]['quests'], {'161': 1})
                owner.phase = 'online'
                before = copy.deepcopy((owner.world, owner.events))
                self.assertFalse(owner.packet(b'\x43\0\0'))
                self.assertFalse(owner.packet(b'\x57\x01\0'))
                self.assertEqual((owner.world, owner.events), before)

    def test_fresh_entry_rebuilds_context_despite_unchanged_phase_string(self):
        for phase in ('offline', 'failed', 'entering', 'transitioning'):
            with self.subTest(phase=phase):
                owner = Owner()
                owner.phase = phase
                owner.reset_quest_entry()
                self.assertTrue(owner.packet(snapshot([(161, 1)])))
                # set_phase(non-online) must invalidate even if unchanged.
                owner.invalidate_quest_context()
                self.assertFalse(owner.packet(b'\x43\0\0'))
                self.assertFalse(owner.world['quests_snapshot_complete'])
                # Simulate a new fully parsed 66 without changing phase text.
                owner.world = {'player': {'nickname': 1}}
                owner.skill_rx_seq += 1
                owner.reset_quest_entry()
                self.assertEqual(owner.world['quests'], {})
                self.assertFalse(owner.world['quests_snapshot_complete'])
                self.assertTrue(owner.packet(b'\x43\0\0'))
                self.assertTrue(owner.world['quests_snapshot_complete'])

    def test_old_and_invalid_sequence_never_mutate(self):
        self.owner.packet(snapshot([(161, 1)]))
        sequence = self.owner.quest_last_sequence
        before = copy.deepcopy((self.owner.world, self.owner.events))
        for value in (sequence, sequence - 1):
            self.owner.skill_rx_seq = value
            self.assertFalse(self.owner.observe_quest(b'\x57\x01\0'))
            self.assertFalse(self.owner.observe_quest(b'\x43'))
        for value in (True, -1, 1.5, None):
            self.owner.skill_rx_seq = value
            with self.assertRaises(ValueError):
                self.owner.observe_quest(b'\x57\x01\0')
        self.assertEqual((self.owner.world, self.owner.events), before)
        self.assertEqual(self.owner.quest_last_sequence, sequence)

    def test_new_66_resets_quests_and_overwrites_title(self):
        self.owner.packet(snapshot([(161, 2)]))
        self.owner.packet(b'\x57\xff\xff')
        old = self.owner.world
        self.owner.invalidate_quest_context()
        self.owner.epoch += 1
        self.owner.entry_generation += 1
        self.owner.phase = 'transitioning'
        rows = json.loads((_paths.ROOT / 'tests/fixtures/entry-packets.json').read_text())
        wire = bytearray(next(bytes.fromhex(row['data']) for row in rows
                              if row['data'].startswith('66')))
        wire[111:113] = b'\x34\x12'  # Explicitly synthetic entry title.
        self.owner.world = map_entry(wire, 0)
        self.owner.skill_rx_seq += 1
        self.owner.reset_quest_entry()
        self.assertEqual(self.owner.world['player']['nickname'], 0x1234)
        self.assertEqual(self.owner.world['quests'], {})
        self.assertFalse(self.owner.world['quests_snapshot_complete'])
        self.assertTrue(self.owner.packet(b'\x43\0\0'))
        self.assertEqual(old['quests'], {'161': 2})
        self.assertEqual(old['player']['nickname'], 65535)

    def test_unhandled_packet_and_invalid_reset_are_atomic(self):
        self.owner.skill_rx_seq += 1
        sequence = self.owner.quest_last_sequence
        self.assertFalse(self.owner.observe_quest(b'\x44\0'))
        self.assertEqual(self.owner.quest_last_sequence, sequence)
        self.owner.world['player']['nickname'] = True
        before = copy.deepcopy((self.owner.world, self.owner.events))
        with self.assertRaises(ValueError):
            self.owner.reset_quest_entry()
        self.assertEqual((self.owner.world, self.owner.events), before)


if __name__ == '__main__':
    unittest.main()
