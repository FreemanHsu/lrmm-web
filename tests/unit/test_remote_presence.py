"""Synthetic remote presence frames. No sockets, accounts or live assets required."""
import _paths
import copy
import json
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import bridge
import standalone
from entry import entity_entry
from test_equipment import equip_frame, unequip_frame


def introduction(op=0x6a, kind=3, owner=513, direction=5, flag=1,
                 name='行者', items=(900, 788, 132, 0, 300, 301)):
    resource = 2 if kind == 3 else 209
    if op == 0x6c:
        body = struct.pack('<BHHB4BIH5x', op, kind << 13 | owner,
                           resource << 5 | 6, 0, 21, 30, 22, 35, 123456, 8)
    else:
        body = struct.pack('<BHHB2BH5x', op, kind << 13 | owner << 3 | direction,
                           resource << 5 | 6, 0, 21, 30, 8)
    body += name.encode('gb18030') + b'\0'
    if kind != 3:
        return body + b'\xfa'
    body += struct.pack('<9H', *items, 0x1234, 0x9876, 0x1111) + b'guild\0\x07'
    if op == 0x6a:
        body += bytes([flag]) + (b'opaque\0' if flag in (1, 4) else b'') + b'\x23\x45'
    return body + bytes(range(32))


def motion(kind=3):
    return struct.pack('<BHB4BI', 0x78, kind << 13 | 513, 6, 21, 31, 24, 34, 234567)


def removal(kind=3):
    return struct.pack('<BH', 0x6d, kind << 13 | 513 << 3 | 3)


class RemoteCodecTests(unittest.TestCase):
    def test_fixed_moving_and_normal_variants(self):
        for op, flag in ((0x6a, 0), (0x6a, 1), (0x6a, 4), (0x6b, 0), (0x6c, 0)):
            entity = entity_entry(introduction(op, flag=flag))
            self.assertEqual(entity['key'], '3:513')
            self.assertEqual(entity['name'], '行者')
            self.assertEqual(entity['type'], 2)
            self.assertEqual(entity['color'], 0x1234)
            self.assertEqual(entity['appearance'], 0x9876)
            self.assertEqual(entity['equipment_observed'], {
                str(k): {'slot': k, 'item': v}
                for k, v in ((1, 900), (3, 788), (11, 132), (13, 300), (14, 301))})
            self.assertNotIn('guild', entity)
            self.assertNotIn('effects', entity)
            if op == 0x6c:
                self.assertNotIn('direction', entity)
                self.assertEqual(entity['target'], [22, 35])
            else:
                self.assertEqual(entity['direction'], 5)

    def test_exact_boundaries_and_name_limit(self):
        for op in (0x6a, 0x6b, 0x6c):
            for kind in (0, 3):
                limit = 12 if kind == 3 else 24
                frame = introduction(op, kind, name='a' * limit)
                self.assertEqual(entity_entry(frame)['name'], 'a' * limit)
                for i in range(len(frame)):
                    with self.assertRaises(ValueError):
                        entity_entry(frame[:i])
                with self.assertRaises(ValueError):
                    entity_entry(frame + b'\0')
                with self.assertRaises(ValueError):
                    entity_entry(introduction(op, kind, name='a' * (limit + 1)))


class RemoteSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        runtime = self.enterContext(tempfile.TemporaryDirectory())
        for module in (bridge, standalone):
            self.enterContext(patch.object(module, 'RUNTIME', Path(runtime).resolve()))
        self.enterContext(patch.object(standalone, 'WEB', Path(runtime)))
        self.b = standalone.StandaloneBridge()
        self.b.client = SimpleNamespace(characters=[], zone=object(), send=AsyncMock(),
                                        send_guarded=AsyncMock(), character={'pets': []})
        self.entry = b'\x66' + struct.pack('<IH', 100, 2) + bytes(106 + 2 + 2 + 1 + 1 + 1)
        await self.b.on_packet(self.entry, 100)
        self.b.events.clear()

    async def asyncTearDown(self):
        self.b.client.send.assert_not_called()
        self.b.client.send_guarded.assert_not_called()

    def events(self, kind):
        return [event for event in self.b.events if event['type'] == kind]

    async def test_independent_pet_lifetimes_and_replacement(self):
        await self.b.on_packet(introduction(0x6c, 2), 101)
        entities = self.b.world['entities']
        self.assertIsNone(entities['2:513']['owner_entry_generation'])
        for kind in (3, 0, 1, 2):
            await self.b.on_packet(introduction(kind=kind), 102)
        hero = entities['3:513']
        original = hero['entry_generation']
        self.assertEqual(len({e['entry_generation'] for e in entities.values()}), 4)
        for slot in range(3):
            self.assertEqual(entities[f'{slot}:513']['owner_entry_generation'], original)
        await self.b.on_packet(motion(), 103)
        self.assertEqual(hero['target'], [24, 34])
        self.assertEqual(hero['entry_generation'], original)
        for t in (104, 105):
            await self.b.on_packet(removal(), t)
        await self.b.on_packet(motion(), 106)
        self.assertEqual(len(entities), 3)
        self.assertEqual([e['entry_generation'] for e in self.events('entity_removed')], [original])
        await self.b.on_packet(introduction(0x6b, name='新人', items=(0,) * 6), 107)
        self.assertGreater(entities['3:513']['entry_generation'], original)
        self.assertEqual(entities['3:513']['equipment_observed'], {})
        self.assertEqual(entities['0:513']['owner_entry_generation'], original)
        await self.b.on_packet(removal(0), 108)
        self.assertEqual(set(entities), {'1:513', '2:513', '3:513'})

    async def test_state_and_snapshot_remain_bound_to_their_incarnation(self):
        await self.b.on_packet(introduction(0x6c), 101)
        hero = self.b.world['entities']['3:513']
        generation = hero['entry_generation']
        self.b.emit('snapshot', state=self.b.state())
        snapshot = self.events('snapshot')[-1]['state']['world']
        death = struct.pack('<BHB2B5x', 0x6e, 3 << 13 | 513, 1, 25, 26)
        await self.b.on_packet(death, 102)
        self.assertEqual(hero['hp'], 0)
        self.assertNotIn('deadline', hero)
        self.assertEqual(hero['target'], [25, 26])
        self.assertEqual(self.events('entity_state')[-1]['entry_generation'], generation)
        await self.b.on_packet(struct.pack('<BHB2B5x', 0x6e, 3 << 13 | 513, 0, 25, 26), 103)
        self.assertNotIn('hp', hero)
        await self.b.on_packet(removal(), 104)
        await self.b.on_packet(death, 105)
        self.assertEqual(len(self.events('entity_state')), 2)
        self.assertEqual(snapshot['entities']['3:513']['target'], [22, 35])
        self.assertEqual(snapshot['entities']['3:513']['entry_generation'], generation)

    async def test_equipment_visibility_and_raw_capture(self):
        self.b.capture_packets = True
        original = copy.deepcopy(self.b.world['inventory'])
        await self.b.on_packet(introduction(), 101)
        await self.b.on_packet(introduction(kind=1), 102)
        await self.b.on_packet(equip_frame(513, slot=2, appearance=7), 103)
        self.assertFalse(self.events('equipment_delta'))
        hero = self.b.world['entities']['3:513']
        self.assertEqual(hero['appearance'], 7)
        self.assertNotIn('2', hero['equipment_observed'])
        await self.b.on_packet(equip_frame(513, slot=12), 104)
        delta = self.events('equipment_delta')[-1]
        self.assertEqual(set(delta['item']), {'slot', 'item'})
        self.assertEqual(delta['entry_generation'], hero['entry_generation'])
        self.assertNotIn('12', self.events('entity')[0]['entity']['equipment_observed'])
        self.assertIn('12', hero['equipment_observed'])
        await self.b.on_packet(unequip_frame(513, slot=12, reason=2), 105)
        self.assertNotIn('12', hero['equipment_observed'])
        self.assertEqual(original, self.b.world['inventory'])
        self.assertFalse((standalone.RUNTIME / 'transition-packets.ndjson').exists())
        self.assertNotIn('opaque', json.dumps(self.b.events))
        self.assertNotIn('guild', json.dumps(self.b.events))

    async def test_local_echo_bad_replacement_and_map_reset(self):
        for kind in (0, 1, 2, 3):
            await self.b.on_packet(introduction(kind=kind, owner=2), 101)
        self.assertFalse(self.b.world['entities'])
        await self.b.on_packet(introduction(), 102)
        before = copy.deepcopy(self.b.world['entities'])
        with self.assertRaises(ValueError):
            await self.b.on_packet(introduction(0x6c)[:-1], 103)
        self.assertEqual(self.b.world['entities'], before)
        old_epoch = self.b.epoch
        await self.b.on_packet(b'\xb0', 104)
        self.assertIsNone(self.b.world)
        await self.b.on_packet(self.entry, 105)
        await self.b.on_packet(motion(), 106)
        self.assertGreater(self.b.epoch, old_epoch)
        self.assertEqual(self.b.world['entities'], {})
