"""Offline passive equipment integration; all 67/8A/8B/BC frames are synthetic.

Only the initial 66 and inventory 68 are archived server observations. No
equipment request, network connection, live process or real asset is used.
"""
import _paths
import asyncio
import copy
import json
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import bridge
import standalone
from equipment import equipment_event
from gameplay import inventory_entry
from test_equipment import ITEM, equip_frame, unequip_frame, record
from test_pet_lifecycle import packet as pet_packet, stats as pet_stats


def stats_frame(stats=None, free_points=0xabcd, budget=17, kind=3):
    stats = list(range(101, 115)) if stats is None else stats
    return bytes((0xbc, kind)) + struct.pack('<15HB', *stats, free_points, budget)


def visible_player(actor=7):
    # Synthetic 6A with six empty appearance slots, guild and effect fields.
    return struct.pack('<BHHB2BH', 0x6a, (3 << 13) | (actor << 3), 5, 0, 11, 12, 1) + bytes(5) + b'remote\0' + bytes(55)


class EquipmentSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runtime = Path(self.tmp.name).resolve()
        for module in (bridge, standalone):
            p = patch.object(module, 'RUNTIME', self.runtime)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)
        self.b = standalone.StandaloneBridge()
        self.b.epoch = 5
        self.sent = []
        async def send(payload):
            self.sent.append(payload)
        self.b.client = SimpleNamespace(send=send, characters=[], character={'pets': []}, zone=object())
        transition = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        self.entry = next(bytes.fromhex(p) for p in transition['entry_packets'] if p.startswith('66'))
        history = json.loads((_paths.ROOT / 'tests/fixtures/gameplay-fixture.json').read_text())
        self.inventory = next(bytes.fromhex(p['data']) for p in history if p['data'].startswith('68'))
        await self.b.on_packet(self.entry, 100)
        await self.b.on_packet(self.inventory, 101)
        self.actor = self.b.world['player']['entity_id']
        self.initial = copy.deepcopy(self.b.world)
        self.b.events.clear()

    async def asyncTearDown(self):
        for task in list(self.b.tasks):
            task.cancel()
        await asyncio.gather(*self.b.tasks, return_exceptions=True)
        self.assertEqual(self.sent, [], 'Passive packets must send nothing, including 88/89')

    def events(self, kind):
        return [event for event in self.b.events if event['type'] == kind]

    async def test_own_replaces_full_record_and_appearance_without_pocket_or_intent(self):
        marker = object()
        self.b.inventory_intent = marker
        self.b.world['inventory_operation'] = {'status': 'pending'}
        body = equip_frame(self.actor, slot=3, appearance=0xffff)
        await self.b.on_packet(body, 102)
        expected = copy.deepcopy(self.initial['inventory'])
        expected['equipment']['3'] = {'slot': 3, **ITEM}
        self.assertEqual(self.b.world['inventory'], expected)
        self.assertEqual(self.b.world['player']['appearance'], 0xffff)
        self.assertEqual(self.b.world['player']['stats'], self.initial['player']['stats'])
        self.assertIs(self.b.inventory_intent, marker)
        self.assertEqual(self.b.world['inventory_operation'], {'status': 'pending'})
        event = self.events('equipment_delta')[0]
        self.assertEqual({k: event[k] for k in equipment_event(body)}, equipment_event(body))
        self.assertEqual((event['scope'], event['key'], event['epoch'], event['received_ms']), ('own', None, 5, 102))
        self.b.world['inventory']['equipment']['3']['count'] = 0
        self.assertEqual(event['item']['count'], ITEM['count'])
        self.assertFalse(self.events('inventory_operation'))

    async def test_expiry_and_unknown_reason_remove_without_returning_to_pocket(self):
        for reason in (2, 255, 0):
            await self.b.on_packet(unequip_frame(self.actor, slot=1, reason=reason, appearance=0), 102)
            self.assertNotIn('1', self.b.world['inventory']['equipment'])
            self.assertEqual(self.b.world['inventory']['pocket'], self.initial['inventory']['pocket'])
            self.assertEqual(self.b.world['player']['appearance'], 0)
            self.assertEqual(self.events('equipment_delta')[-1]['reason'], reason)
        self.assertFalse(self.events('inventory_operation'))

    async def test_duplicate_updates_and_structural_slots_are_idempotent(self):
        for slot in (0, 14):
            frame = equip_frame(self.actor, slot=slot)
            await self.b.on_packet(frame, 102)
            before = copy.deepcopy(self.b.world)
            await self.b.on_packet(frame, 103)
            self.assertEqual(self.b.world, before)
            frame = unequip_frame(self.actor, slot=slot)
            await self.b.on_packet(frame, 104)
            before = copy.deepcopy(self.b.world)
            await self.b.on_packet(frame, 105)
            self.assertEqual(self.b.world, before)
        self.assertEqual(len(self.events('equipment_delta')), 8)
        self.assertFalse(self.b.ready)

    async def test_known_remote_only_patches_partial_observation_and_preserves_motion(self):
        await self.b.on_packet(visible_player(), 102)
        remote = self.b.world['entities']['3:7']
        remote.update(target=[13, 14], deadline=1234)
        before = copy.deepcopy(remote)
        await self.b.on_packet(equip_frame(7, appearance=9), 103)
        public = {'slot': 1, 'item': ITEM['item']}
        self.assertEqual(remote, {**before, 'appearance': 9, 'equipment_observed': {'1': public}})
        event = self.events('equipment_delta')[-1]
        self.assertEqual((event['scope'], event['key']), ('remote', '3:7'))
        self.assertEqual(self.b.world['inventory'], self.initial['inventory'])
        self.assertEqual(self.b.world['player'], self.initial['player'])
        await self.b.on_packet(unequip_frame(7, reason=2, appearance=0), 104)
        self.assertEqual(remote['equipment_observed'], {})
        self.assertEqual(remote['appearance'], 0)
        self.assertEqual(event['item'], public)
        self.assertFalse({'count', 'option', 'duration', 'synergy'} & event['item'].keys())
        self.assertNotIn('reason', self.events('equipment_delta')[-1])

    async def test_unknown_kind_and_packed_alias_do_not_create_or_modify_actors(self):
        self.b.world['player']['entity_id'] = 0x123
        self.b.world['entities'] = {'3:291': {'kind': 3, 'id': 291}, '4:7': {'kind': 4, 'id': 7}, '3:8': {'kind': 5, 'id': 8}}
        before = copy.deepcopy(self.b.world)
        for actor in (7, 8, 999, 0xe123, 0x6123):
            for frame in (equip_frame(actor), unequip_frame(actor)):
                await self.b.on_packet(frame, 102)
                self.assertEqual(self.b.world, before)
        self.assertFalse(self.events('equipment_delta'))
        for event in self.events('equipment_ignored'):
            self.assertEqual(event['reason'], 'unknown_actor')
            self.assertFalse({'item', 'data', 'record', 'appearance'} & event.keys())

    async def test_high_actor_exact_identity_is_supported_without_masking(self):
        self.b.world['player']['entity_id'] = 0xe123
        await self.b.on_packet(equip_frame(0xe123), 102)
        self.assertEqual(self.events('equipment_delta')[-1]['scope'], 'own')
        self.b.world['entities']['3:65535'] = {'kind': 3, 'id': 65535}
        await self.b.on_packet(equip_frame(65535), 103)
        self.assertEqual(self.events('equipment_delta')[-1]['key'], '3:65535')

    async def test_removed_and_reentered_remote_does_not_inherit_observed_equipment(self):
        await self.b.on_packet(visible_player(), 102)
        await self.b.on_packet(equip_frame(7), 103)
        await self.b.on_packet(b'\x6d' + struct.pack('<H', (3 << 13) | (7 << 3)), 104)
        await self.b.on_packet(equip_frame(7), 105)
        self.assertNotIn('3:7', self.b.world['entities'])
        await self.b.on_packet(visible_player(), 106)
        self.assertEqual(self.b.world['entities']['3:7']['equipment_observed'], {})
        await self.b.on_packet(equip_frame(7), 107)
        await self.b.on_packet(visible_player(), 108)
        self.assertEqual(self.b.world['entities']['3:7']['equipment_observed'], {})

    async def test_complete_stats_preserve_hp_observer_speed_and_event_copy(self):
        observed = []
        self.b.observe_item_hp = observed.append
        original = copy.deepcopy(self.b.world['inventory'])
        for _ in range(2):
            await self.b.on_packet(stats_frame(), 102)
        player = self.b.world['player']
        self.assertEqual(player['stats'], list(range(101, 115)))
        self.assertEqual((player['hp'], player['max_hp'], player['free_points'], player['budget']), (111, 113, 0xabcd, 17))
        self.assertEqual(self.b.latest[0]['budget'], 17)
        self.assertEqual(observed, [111, 111])
        self.assertEqual(len(self.events('speed')), 2)
        self.assertEqual(len(self.events('vitals')), 4)
        event = self.events('player_stats')[0]
        self.assertEqual((event['actor_kind'], event['free_points'], event['budget'], event['hp'], event['max_hp'], event['epoch']), (3, 0xabcd, 17, 111, 113, 5))
        player['stats'][0] = 999
        self.assertEqual(event['stats'][0], 101)
        self.assertEqual(self.b.world['inventory'], original)

    async def test_unknown_bc_kinds_never_use_character_layout(self):
        before = copy.deepcopy(self.b.world)
        for kind in (4, 9, 30, 255):
            for body in (bytes((0xbc, kind)), stats_frame(kind=kind), stats_frame(kind=kind) + b'\0'):
                await self.b.on_packet(body, 102)
        self.assertEqual(self.b.world, before)
        self.assertFalse(self.events('player_stats'))

    async def test_pocket_bc_rejects_character_layout_atomically(self):
        # T1129 now owns BC10..29, with the original exact31B pet layout.
        # Truncated or character-shaped packets cannot become player stats.
        before = copy.deepcopy(self.b.world)
        owner = self.b.owner_pets.snapshot()
        for kind in (10, 29):
            for body in (bytes((0xbc, kind)), stats_frame(kind=kind), stats_frame(kind=kind) + b'\0'):
                with self.assertRaises(ValueError):
                    await self.b.on_packet(body, 102)
                self.assertEqual(self.b.world, before)
                self.assertEqual(self.b.owner_pets.snapshot(), owner)
        self.assertFalse(self.events('player_stats'))

    async def test_pet_bc_uses_exact_pet_layout_and_preserves_character_and_motion(self):
        for active in range(3):
            await self.b.on_packet(pet_packet(storage=0, slot=active), 102)
        before_player = copy.deepcopy(self.b.world['player'])
        before_motion = copy.deepcopy(self.b.latest)
        before_pets = copy.deepcopy(self.b.world['pets'])
        self.b.events.clear()
        for active in range(3):
            body = pet_stats(active=active, synergy=255 - active)
            self.assertEqual(len(body), 31)
            await self.b.on_packet(body, 103)
            row = self.b.world['pets'][f'0:{active}']
            original = before_pets[f'0:{active}']
            self.assertEqual(row['stats'], list(range(200, 214)))
            self.assertEqual((row['hp'], row['max_hp'], row['synergy']),
                             (210, 212, 255 - active))
            self.assertEqual(row['generation'], original['generation'])
            self.assertEqual(row['origin'], original['origin'])
            self.assertEqual(row['record_hex'], original['record_hex'])
            self.assertEqual(row['projection_revision'], original['projection_revision'] + 1)
            self.assertEqual(row['provenance'], 'stats')
            self.assertTrue(row['stats_current'])
        self.assertEqual(self.b.world['player'], before_player)
        self.assertEqual(self.b.latest, before_motion)
        self.assertEqual(len(self.events('owner_pets')), 3)
        self.assertFalse(self.events('player_stats'))
        self.assertFalse(self.events('speed'))
        self.assertFalse(self.events('vitals'))

    async def test_malformed_pet_bc_and_character_layout_reject_atomically(self):
        for active in range(3):
            await self.b.on_packet(pet_packet(storage=0, slot=active), 102)
        for active in range(3):
            valid = pet_stats(active=active)
            bodies = [valid[:length] for length in range(2, len(valid))]
            bodies += [valid + b'\0', stats_frame(kind=active)]
            for body in bodies:
                before = copy.deepcopy((self.b.world, self.b.latest, self.b.events,
                                        self.b.owner_pets.snapshot()))
                with self.subTest(body=body.hex()), self.assertRaises(ValueError):
                    await self.b.on_packet(body, 103)
                self.assertEqual((self.b.world, self.b.latest, self.b.events,
                                  self.b.owner_pets.snapshot()), before)

    async def test_pet_bc_without_known_pet_rejects_instead_of_using_character_layout(self):
        before = copy.deepcopy((self.b.world, self.b.latest, self.b.events,
                                self.b.owner_pets.snapshot()))
        for active in range(3):
            with self.subTest(active=active), self.assertRaises(ValueError):
                await self.b.on_packet(pet_stats(active=active), 102)
            self.assertEqual((self.b.world, self.b.latest, self.b.events,
                              self.b.owner_pets.snapshot()), before)

    async def test_absent_world_and_pre_inventory_deltas_cannot_complete_entry(self):
        self.b.begin_transition(102)
        for body in (equip_frame(self.actor), unequip_frame(self.actor), stats_frame()):
            await self.b.on_packet(body, 103)
        self.assertIsNone(self.b.world)
        self.assertEqual(self.b.latest, {})
        self.assertFalse(self.events('equipment_delta'))
        self.assertFalse(self.events('player_stats'))
        await self.b.on_packet(self.entry, 104)
        await self.b.on_packet(equip_frame(self.actor), 105)
        self.assertFalse(self.b.ready)
        self.assertFalse(self.b.loaded)
        self.assertFalse(self.b.pet_snapshot.complete)
        self.assertFalse(self.b.world['pets_snapshot_complete'])
        self.assertEqual(self.b.world['inventory']['pocket'], {})

    async def test_malformed_equipment_and_character_stats_never_partially_write(self):
        frames = [equip_frame(self.actor), unequip_frame(self.actor), stats_frame()]
        bad = [frame[:size] for frame in frames for size in range(1, len(frame))]
        bad += [frame + b'\0' for frame in frames]
        bad += [equip_frame(self.actor, slot=15), unequip_frame(self.actor, slot=15)]
        for body in bad:
            before = copy.deepcopy(self.b.world), copy.deepcopy(self.b.latest), list(self.b.events)
            with self.subTest(body=body.hex()), self.assertRaises(ValueError):
                await self.b.on_packet(body, 102)
            self.assertEqual((self.b.world, self.b.latest, self.b.events), before)

    async def test_equipment_pocket_stats_orders_and_missing_sides_are_independent(self):
        equip = equip_frame(self.actor, slot=1)
        pocket = b'\x85\x00\x01' + record(ITEM)
        stats = stats_frame()
        for order in ((pocket, stats, equip), (equip, pocket, stats), (equip,), (pocket,), (stats,)):
            self.b.world = copy.deepcopy(self.initial)
            for body in order:
                await self.b.on_packet(body, 102)
            self.assertEqual(self.b.world['inventory']['equipment']['1'], {'slot': 1, **ITEM} if equip in order else self.initial['inventory']['equipment']['1'])
            self.assertEqual(self.b.world['inventory']['pocket']['0'], {'slot': 0, **ITEM} if pocket in order else self.initial['inventory']['pocket']['0'])
            self.assertEqual(self.b.world['player']['stats'], list(range(101, 115)) if stats in order else self.initial['player']['stats'])
            self.assertIsNone(self.b.world['inventory_operation'])

    async def test_snapshot_and_epoch_replacement_do_not_replay_old_observations(self):
        await self.b.on_packet(equip_frame(self.actor), 102)
        old_event = copy.deepcopy(self.events('equipment_delta')[-1])
        await self.b.on_packet(self.inventory, 103)
        self.assertEqual(self.b.world['inventory'], inventory_entry(self.inventory))
        self.b.begin_transition(104)
        await self.b.on_packet(equip_frame(self.actor), 105)
        await self.b.on_packet(stats_frame(), 106)
        self.assertIsNone(self.b.world)
        self.assertEqual(self.b.latest, {})
        self.assertEqual(self.events('equipment_ignored')[-1]['reason'], 'no_world')
        await self.b.on_packet(self.entry, 107)
        await self.b.on_packet(self.inventory, 108)
        self.assertEqual(self.b.world['inventory'], self.initial['inventory'])
        self.assertEqual(self.b.world['entities'], {})
        self.assertEqual((old_event['epoch'], self.b.epoch), (5, 6))
        self.assertEqual(old_event['item'], {'slot': 1, **ITEM})

    async def test_old_client_callback_is_discarded_by_existing_session_guard(self):
        connected = asyncio.Event()
        clients = []
        class OfflineClient:
            def __init__(self, packet, phase, trace):
                self.packet = packet
                clients.append(self)
            async def connect(self):
                connected.set()
                await asyncio.Future()
            async def close(self):
                pass
        self.b.desired = True
        with patch.object(standalone, 'GameClient', OfflineClient):
            task = asyncio.create_task(self.b.run_session())
            await connected.wait()
            self.b.client = object()
            self.b.world = copy.deepcopy(self.initial)
            before = copy.deepcopy(self.b.world)
            await clients[0].packet(equip_frame(self.actor), 200)
            await clients[0].packet(stats_frame(), 201)
            self.assertEqual(self.b.world, before)
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        self.assertFalse(self.events('equipment_delta'))
        self.assertFalse(self.events('player_stats'))

    async def test_capture_adds_only_equipment_to_existing_non_auth_allowlist(self):
        self.b.capture_packets = True
        frames = [equip_frame(self.actor), unequip_frame(self.actor)]
        for body in (*frames, b'\x01', b'\x88', b'\x89'):
            await self.b.on_packet(body, 102)
        captured = [json.loads(line) for line in (self.runtime / 'transition-packets.ndjson').read_text().splitlines()]
        self.assertEqual([row['data'] for row in captured], [body.hex() for body in frames])
        self.assertTrue(all(row['epoch'] == 5 for row in captured))


if __name__ == '__main__':
    unittest.main()
