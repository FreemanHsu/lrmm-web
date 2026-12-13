"""Original starter equipment records and synthetic standalone session checks."""
import _paths
from copy import deepcopy
import hashlib
import json
import unittest
from unittest.mock import patch

import equipment_profiles as profiles
from equipment_session import PROFILE_FIELDS
import test_equipment_operation_session as fixture
from test_equipment_intent import delta, equip, full, row, unequip


def archive(task):
    text = (_paths.ROOT / 'docs/tasks' / task).read_text()
    return json.loads(text.split('<!-- ' + task[:4] + '-ARCHIVE -->\n```json\n')[1].split('\n```')[0])


def plain(slot, item):
    return row(slot, item, option=0, option_level=0, synergy=0, synergy_level=0)


class StarterEquipmentProfiles(unittest.TestCase):
    def test_complete_static_records_and_observed_subset(self):
        base = _paths.ROOT / 'docs/evidence'
        raw = (base / 'starter-equipment-static.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), profiles.STARTER_EVIDENCE_SHA256)
        evidence = json.loads(raw)
        self.assertIs(evidence['full_live_configuration_verified'], False)
        server = archive('T372-npc-sale-semantics.md')
        client = archive('T377-sale-client-item-gate.md')
        sale = json.loads((base / 't378-npc-sale-configuration-01.json').read_text())['configuration']
        hero = json.loads((base / 't387-equipment-configuration-01.json').read_text())['configuration']['hero']
        self.assertEqual(hero, evidence['observed_t387_hero'])
        self.assertEqual(hero['equip_able'], profiles.hero_mask(0))
        self.assertEqual(set(evidence['observed_t378_columns']), set(sale['items'][0]))
        self.assertEqual([p['idx'] for p in evidence['profiles']], list(range(5904, 5910)))
        self.assertEqual(set(profiles.STARTER_ITEMS), set(range(5904, 5910)))
        for key in ('s_item.frm', 's_item.MYD'):
            self.assertEqual(evidence['sha256'][key], server['table_sha256'][key])
        self.assertEqual(evidence['sha256']['item.sct'], client['source_sha256']['item.sct'])
        for entry in evidence['profiles']:
            item = entry['idx']
            with self.subTest(item=item):
                source, = (r for r in server['static_rows'] if r.get('item') == item)
                data = bytes.fromhex(source['hex'])
                self.assertEqual(hashlib.sha256(data).hexdigest(), source['sha256'])
                fields, pos = {}, 0
                for key in server['fields']:
                    size = data[pos]
                    pos += 1
                    if key != 'name':
                        fields[key] = int(data[pos:pos + size])
                    pos += size
                self.assertEqual(len(data), pos)
                self.assertEqual(entry, {k: fields[k] for k in PROFILE_FIELDS - {'configuration_profile'}})
                current, = (r for r in sale['items'] if r['idx'] == item)
                self.assertEqual(current, {k: fields[k] for k in current})
                text, = (s for s in client['rows'] if s.startswith(str(item) + '\t'))
                columns = ('type', 'require_level', 'require_type', 'require_value', 'equip_type',
                           'equip_part0', 'equip_part1', 'equip_part2', 'block_part0', 'block_part1',
                           'duration_type', 'restrict_type')
                self.assertEqual(list(map(int, text.split('\t')[9:21])), [entry[k] for k in columns])
                expected = entry | {'configuration_profile': profiles.STARTER_PROFILE}
                self.assertEqual(profiles.profile(item), expected)
                self.assertTrue(hero['equip_able'] & (1 << entry['equip_type']))
                changed = profiles.profile(item)
                changed['require_level'] = 0
                self.assertEqual(profiles.profile(item), expected)


class StarterEquipmentSession(unittest.IsolatedAsyncioTestCase):
    # Use the existing standalone offline harness, including its real write guard.
    asyncSetUp = fixture.EquipmentSessionTests.asyncSetUp
    asyncTearDown = fixture.EquipmentSessionTests.asyncTearDown
    receive = fixture.EquipmentSessionTests.receive
    player_bc = fixture.EquipmentSessionTests.player_bc
    result = fixture.EquipmentSessionTests.result

    async def load(self, item, equipment=None):
        self.b.world['player'].update(type=0, level=5)
        await self.receive(full({'pocket': {'5': plain(5, item)}, 'equipment': equipment or {}}))

    async def wear(self, item, slot):
        return await self.b.api_post('/api/equipment/equip', dict(
            epoch=self.b.epoch, request_id=f'wear-{item}-{slot}', pocket_slot=5,
            equipment_slot=slot, expected_item=plain(5, item)))

    async def test_first_empty_and_unequip_preserve_other_slot(self):
        caps = self.b.equipment_capabilities_view()['items']
        for item, slots in ((5904, [2]), (5905, [3]), (5906, [5]), (5907, [4]),
                            (5908, [7, 8]), (5909, [9, 10])):
            self.assertEqual(caps[str(item)], dict(item=item, required_level=5, allowed_slots=slots,
                                                   can_equip_type=True, ordinary=True))
            for slot in slots:
                with self.subTest(item=item, slot=slot):
                    # Paired gear can fill either hole independently.
                    peer = {str(i): plain(i, item) for i in slots if i != slot}
                    await self.load(item, deepcopy(peer))
                    before = len(self.sent)
                    self.assertEqual((await self.wear(item, slot))['status'], 'pending')
                    self.assertEqual(self.sent[before:], [bytes((0x88, 5, slot))])
                    self.assertEqual((await self.wear(item, slot))['status'], 'pending')
                    self.assertEqual(len(self.sent), before + 1)
                    actor = self.b.world['player']['entity_id']
                    await self.receive(delta(5))
                    await self.receive(self.player_bc())
                    self.assertEqual(self.result()['status'], 'pending')
                    await self.receive(equip(plain(slot, item), slot, actor))
                    self.assertEqual(self.result()['status'], 'confirmed')
                    self.assertEqual(self.b.world['inventory']['equipment'], peer | {str(slot): plain(slot, item)})
                    self.b.world['player'].update(level=1, type=255)
                    op = await self.b.api_post('/api/equipment/unequip', dict(
                        epoch=self.b.epoch, request_id=f'off-{item}-{slot}', equipment_slot=slot,
                        expected_item=plain(slot, item)))
                    self.assertEqual(op['pocket_slot'], 0)
                    self.assertEqual(self.sent[before + 1:], [bytes((0x89, slot))])
                    await self.receive(delta(0, plain(0, item)))
                    await self.receive(self.player_bc())
                    await self.receive(unequip(slot, actor))
                    self.assertEqual(self.result()['status'], 'confirmed')
                    self.assertEqual(self.b.world['inventory'], {'pocket': {'0': plain(0, item)}, 'equipment': peer})

    async def test_pair_requires_two_separate_confirmations(self):
        for item, first in ((5908, 7), (5909, 9)):
            await self.receive(full({'pocket': {str(s): plain(s, item) for s in (5, 6)}, 'equipment': {}}))
            actor = self.b.world['player']['entity_id']
            count = len(self.sent)
            await self.wear(item, first)
            await self.receive(delta(5))
            await self.receive(self.player_bc())
            await self.receive(equip(plain(first, item), first, actor))
            self.assertEqual(self.result()['status'], 'confirmed')
            self.assertEqual(len(self.sent), count + 1)
            second = first + 1
            await self.b.api_post('/api/equipment/equip', dict(
                epoch=self.b.epoch, request_id=f'wear-{item}-{second}', pocket_slot=6,
                equipment_slot=second, expected_item=plain(6, item)))
            self.assertEqual(self.sent[count:], [bytes((0x88, 5, first)), bytes((0x88, 6, second))])
            await self.receive(delta(6))
            await self.receive(self.player_bc())
            await self.receive(equip(plain(second, item), second, actor))
            self.assertEqual(self.result()['status'], 'confirmed')
            self.assertEqual(self.b.world['inventory'], {
                'pocket': {}, 'equipment': {str(s): plain(s, item) for s in (first, second)}})

    async def test_restrictions_and_profile_drift_refuse_before_write(self):
        for item in profiles.STARTER_ITEMS:
            original = profiles.profile(item)
            slot = original['equip_part0']
            await self.load(item)
            self.b.world['player']['level'] = 4
            with self.assertRaisesRegex(ValueError, '等级'):
                await self.wear(item, slot)
            self.b.world['player'].update(level=5, type=4)
            with self.assertRaisesRegex(ValueError, '类型'):
                await self.wear(item, slot)
            self.b.world['player']['type'] = 0
            with self.assertRaises(ValueError):
                await self.wear(item, 1)
            for altered in (dict(require_level=1), dict(configuration_profile='other'),
                            dict(block_part1=1), dict(equip_part0=1), dict(equip_type=23)):
                with patch.object(self.b, '_equipment_profile', return_value=original | altered):
                    self.assertIsNone(self.b._ordinary_profile(item))
                    with self.assertRaises(ValueError):
                        await self.wear(item, slot)
        self.assertEqual(self.sent, [])

    async def test_no_skipping_empty_slot_or_forcing_replacement(self):
        for item, first in ((5908, 7), (5909, 9)):
            await self.load(item)
            with self.assertRaisesRegex(ValueError, '占用'):
                await self.wear(item, first + 1)
            await self.load(item, {str(i): plain(i, item) for i in (first, first + 1)})
            for slot in (first, first + 1):
                with self.assertRaisesRegex(ValueError, '占用'):
                    await self.wear(item, slot)
        self.assertEqual(self.sent, [])


if __name__ == '__main__':
    unittest.main()
