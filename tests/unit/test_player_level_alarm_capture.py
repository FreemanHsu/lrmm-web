"""Synthetic BA capture only; does not reconstruct missing actual961 payload."""
import _paths
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import standalone
from player_growth import player_level_alarm, level_alarm
import test_pet_summon_session as fixture


class PlayerLevelAlarmCaptureTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.alarm_tmp = tempfile.TemporaryDirectory()
        self.runtime = Path(self.alarm_tmp.name)
        self.runtime_patch = patch.object(standalone, 'RUNTIME', self.runtime)
        self.runtime_patch.start()
        self.b.capture_packets = True

    async def asyncTearDown(self):
        self.runtime_patch.stop(); self.alarm_tmp.cleanup()
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    def raw(self):
        p = self.runtime / 'transition-packets.ndjson'
        return [] if not p.exists() else [json.loads(x) for x in p.read_text().splitlines()]

    async def test_exact_own_or_remote_alarm_records_body_without_asset_change(self):
        before = deepcopy(self.b.world)
        floor = len(self.b.events)
        for actor in (self.b.world['player']['entity_id'], 65535):
            body = bytes((0xba, 3)) + actor.to_bytes(2, 'little')
            self.assertEqual(player_level_alarm(body), {'actor_kind': 3, 'entity_id': actor})
            await self.b.on_packet(body, 1000 + actor)
        self.assertEqual([r['data'] for r in self.raw()],
                         ['ba03'+self.b.world['player']['entity_id'].to_bytes(2,'little').hex(), 'ba03ffff'])
        self.assertEqual(self.b.world, before)
        self.assertFalse(any(e['type'] in ('player_growth','vitals','growth_operation','skills_state')
                             for e in self.b.events[floor:]))
        self.assertFalse(self.frames)

    async def test_pet_alarm_domains_capture_without_ownership_or_asset_inference(self):
        before = deepcopy(self.b.world)
        floor = len(self.b.events)
        expected = []
        for slot in range(3):
            for owner in (self.b.world['player']['entity_id'], 65535):
                body = bytes((0xba, slot)) + owner.to_bytes(2, 'little')
                self.assertEqual(level_alarm(body), {'actor_kind': slot, 'entity_id': owner})
                with self.assertRaises(ValueError): player_level_alarm(body)
                await self.b.on_packet(body, 1000 + slot)
                expected.append(body.hex())
        self.assertEqual([q['data'] for q in self.raw()], expected)
        self.assertEqual(self.b.world, before)
        self.assertFalse(any(e['type'] in ('level_alarm_ignored', 'owner_pets', 'player_growth',
                                          'vitals', 'growth_operation', 'skills_state')
                             for e in self.b.events[floor:]))
        self.assertFalse(self.frames)

    async def test_unrecognized_body_retains_metadata_without_payload(self):
        before = deepcopy(self.b.world)
        for body in (b'\xba', b'\xba\x03', b'\xba\x03\x16', b'\xba\x04\x16\0',
                     b'\xba\x03\x16\0private-synthetic'):
            with self.assertRaises(ValueError): player_level_alarm(body)
            await self.b.on_packet(body, 1234)
            event = next(e for e in reversed(self.b.events) if e['type']=='level_alarm_ignored')
            self.assertEqual((event['opcode'],event['bytes']), (0xba,len(body)))
            self.assertEqual(set(event), {'id','type','epoch','bridge_ms','opcode','bytes'})
        self.assertEqual(self.raw(), [])
        self.assertEqual(self.b.world, before)
        self.assertNotIn('private-synthetic', json.dumps(self.b.events))

    async def test_capture_off_keeps_existing_no_projection_behavior(self):
        self.b.capture_packets = False; before = deepcopy(self.b.world)
        await self.b.on_packet(b'\xba\x03\x16\0', 1000)
        self.assertEqual(self.raw(), []); self.assertEqual(self.b.world, before)

    def test_non_bytes_and_other_domains_rejected(self):
        for body in (None, True, 'ba031600', [186,3,22,0], b'\xb8\x03\x16\0',
                     b'\xba\x01\x16\0', b'\xba\x02\x16\0', b'\xba\x04\x16\0'):
            with self.subTest(body=repr(body)), self.assertRaises(ValueError): player_level_alarm(body)


if __name__ == '__main__': unittest.main()
