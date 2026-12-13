"""World gear, independent static fingerprint and synthetic guarded receipts."""
import _paths
import unittest
from unittest.mock import patch

import equipment_profiles as profiles
import review_world_equipment as review
import test_equipment_operation_session as fixture
from test_equipment_intent import delta, equip, full, row, unequip


class WorldEquipmentProfiles(unittest.TestCase):
    def test_original_static_digest_and_closed_scope(self):
        ids = sorted(i for group in review.GROUPS.values() for i in group)
        rows = []
        for item in ids:
            rule = profiles.profile(item)
            self.assertEqual(rule.pop('configuration_profile'), profiles.WORLD_PROFILE)
            rows.append(rule)
        self.assertEqual(len(rows), 75)
        masks = [profiles.hero_mask(i) for i in range(4)]
        self.assertEqual(review.fingerprint(rows, masks), profiles.WORLD_EVIDENCE_SHA256)
        for invalid in (False, '5925', 5925.0, 188, 193, 203, 213, 223, 5948, 6100, 6112, 8345, 8368):
            self.assertIsNone(profiles.profile(invalid))
        for hero, weapon in enumerate((1, 4, 2, 3)):
            self.assertEqual(masks[hero] & 0x1e, 1 << weapon)
            for kind in (14, 15, 20, 21, 23, 24, 25):
                self.assertTrue(masks[hero] & (1 << kind))
        for invalid in (True, -1, 4, 3.0, '3'):
            self.assertIsNone(profiles.hero_mask(invalid))

    def test_tiger_static_digest_and_role_level_slot_boundaries(self):
        self.assertEqual(tuple(review.TIGER_IDS), tuple(range(6101, 6112)))
        rows = []
        for item in review.TIGER_IDS:
            rule = profiles.profile(item)
            self.assertEqual(rule.pop('configuration_profile'), profiles.TIGER_PROFILE)
            rows.append(rule)
        self.assertEqual([r['require_level'] for r in rows], [31]*4 + [32]*3 + [33]*4)
        self.assertEqual([r['equip_type'] for r in rows], [14, 15, 21, 20, 24, 25, 23, 1, 4, 2, 3])
        self.assertEqual([r['equip_part0'] for r in rows], [2, 3, 5, 4, 7, 9, 6, 1, 1, 1, 1])
        self.assertEqual([r['equip_part1'] for r in rows], [0]*4 + [8, 10] + [0]*5)
        self.assertEqual(review.fingerprint(rows, [profiles.hero_mask(i) for i in range(4)]),
                         '364881d290e384732fde88dd14ca9c667f794e409518373b79787a363add1676')


class WorldEquipmentSession(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixture.EquipmentSessionTests.asyncSetUp
    asyncTearDown = fixture.EquipmentSessionTests.asyncTearDown
    receive = fixture.EquipmentSessionTests.receive
    player_bc = fixture.EquipmentSessionTests.player_bc
    expire = fixture.EquipmentSessionTests.expire
    result = fixture.EquipmentSessionTests.result

    async def prepare(self, item, slot, hero, level, equipment=None, **fields):
        self.b.world['player'].update(type=hero, level=level)
        record = row(5, item, **fields)
        await self.receive(full({'pocket': {'5': record}, 'equipment': equipment or {}}))
        return dict(epoch=self.b.epoch, request_id=f'wear-{item}', pocket_slot=5,
                    equipment_slot=slot, expected_item=record)

    async def test_ordinary_wear_and_remove_across_heroes_and_both_accessory_slots(self):
        for hero, item, level, slot in ((0, 189, 1, 1), (1, 201, 12, 1), (2, 5913, 8, 1),
                                        (3, 8348, 1, 1), (3, 5925, 13, 1), (0, 5917, 10, 5),
                                        (3, 5927, 15, 3), (0, 5930, 15, 8), (1, 5931, 15, 10),
                                        (2, 5932, 15, 6), (0, 5938, 21, 3), (2, 5941, 22, 7),
                                        (0, 6101, 31, 2), (3, 6102, 31, 3), (1, 6103, 31, 5),
                                        (2, 6104, 31, 4), (3, 6105, 32, 8), (1, 6106, 32, 10),
                                        (2, 6107, 32, 6), (0, 6108, 33, 1), (1, 6109, 33, 1),
                                        (2, 6110, 33, 1), (3, 6111, 33, 1)):
            with self.subTest(hero=hero, item=item):
                peer = {8: 5908, 10: 5909}.get(slot)
                equipment = {str(slot-1): row(slot-1, peer)} if peer else {}
                obj = await self.prepare(item, slot, hero, level, equipment)
                start = len(self.sent)
                self.assertEqual((await self.b.equip_item(obj))['status'], 'pending')
                self.assertEqual((await self.b.equip_item(obj))['status'], 'pending')
                self.assertEqual(self.sent[start:], [bytes((0x88, 5, slot))])
                actor = self.b.world['player']['entity_id']
                await self.receive(delta(5))
                await self.receive(self.player_bc())
                await self.receive(equip(row(slot, item), slot, actor))
                self.assertEqual(self.result()['status'], 'confirmed')
                self.assertEqual(self.b.world['player']['appearance'], 0xabcd)
                self.assertEqual(self.b.world['inventory']['equipment'], equipment | {str(slot): row(slot, item)})
                await self.b.unequip_item(dict(epoch=self.b.epoch, request_id=f'off-{item}',
                                               equipment_slot=slot, expected_item=row(slot, item)))
                self.assertEqual(self.sent[start+1:], [bytes((0x89, slot))])
                await self.receive(delta(0, row(0, item)))
                await self.receive(self.player_bc())
                await self.receive(unequip(slot, actor))
                self.assertEqual(self.result()['status'], 'confirmed')
                self.assertEqual(self.b.world['inventory'], {'pocket': {'0': row(0, item)}, 'equipment': equipment})

    async def test_refuse_role_level_instance_occupied_and_source_drift_before_write(self):
        for item in (5911, 5912, 5913, 5914, 6108, 6109, 6110, 6111):
            hero = item - (6108 if item >= 6108 else 5911)
            for other in range(4):
                if other == hero:
                    continue
                obj = await self.prepare(item, 1, other, 99)
                self.assertFalse(self.b.equipment_capabilities_view()['items'][str(item)]['can_equip_type'])
                with self.assertRaisesRegex(ValueError, '类型'):
                    await self.b.equip_item(obj)
        for item, slot, hero, level, worn, fields in (
                (5925, 1, 3, 12, {}, {}), (5917, 5, 0, 10, {}, {'duration': 1}),
                (5927, 3, 0, 15, {'3': row(3, 5905)}, {}), (5931, 10, 0, 15, {}, {}),
                (5925, 1, 3, 13, {}, {'count': 2}), (5948, 2, 0, 30, {}, {}),
                (6102, 3, 3, 30, {}, {}), (6105, 7, 3, 31, {}, {}), (6111, 1, 3, 32, {}, {}),
                (6111, 1, 3, 33, {'1': row(1, 5925)}, {}), (6111, 1, 3, 33, {}, {'duration': 1})):
            obj = await self.prepare(item, slot, hero, level, worn, **fields)
            with self.assertRaises(ValueError):
                await self.b.equip_item(obj)
        for item in (209, 5925, 8348, 6111):
            obj = await self.prepare(item, 1, 3, 33)
            record = profiles.profile(item)
            for patch_fields in (dict(require_level=99), dict(block_part1=2), dict(duration_type=1),
                                 dict(restrict_type=32), dict(restrict_type=0 if item != 209 else 14),
                                 dict(equip_type=1), dict(configuration_profile='missing')):
                with patch.object(self.b, '_equipment_profile', return_value=record | patch_fields):
                    with self.assertRaises(ValueError):
                        await self.b.equip_item(obj)
            with patch.object(self.b, '_equipment_hero_mask', return_value=0xffffffff):
                with self.assertRaises(ValueError):
                    await self.b.equip_item(obj)
        self.assertEqual(self.sent, [])

    async def test_silent_server_timeout_cannot_become_replay_or_confirmation(self):
        obj = await self.prepare(5925, 1, 3, 13)
        await self.b.equip_item(obj)
        await self.expire()
        self.assertTrue(self.aborted)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.result()['assets_confirmed'])
        for request in (obj, obj | {'request_id': 'retry'}):
            with self.assertRaises(ValueError):
                await self.b.equip_item(request)
        self.assertEqual(self.sent, [bytes((0x88, 5, 1))])
