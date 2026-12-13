"""T1802 synthetic 3306 transcripts. Real reducers and send guard, no game I/O."""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

from pet_equipment_intent import PetEquipmentIntent
from pet_equipment_profiles import PROFILE, profile
from pet_unequip_intent import PetUnequipIntent
from test_equipment_intent import delta, full, row
from test_pet_equipment_projection import ORIGIN, pocket_stats
import test_pet_summon_session as harness


GLASSES = 't1802-f7e6f5d68461127d2c080924bbf0e4a6429b26937f1c945bf181d28d00c27781'
SOURCE = row(28, 3306, duration=54000, option=0, option_level=0, synergy=0, synergy_level=0)
EQUIP = '/api/pets/equipment/equip'
REMOVE = '/api/pets/equipment/unequip'


def equipped(item=3306, duration=54000):
    return struct.pack('<BBBHI', 0x4e, 0, 0, item, duration)


def entry(*pairs):
    record = bytearray(ORIGIN)
    record[101] = 3
    for index, pair in enumerate(pairs):
        struct.pack_into('<HI', record, 102 + index * 6, *pair)
    return b'\x67' + record


class PetGlassesTests(unittest.IsolatedAsyncioTestCase):
    asyncTearDown = harness.PetSummonSessionTests.asyncTearDown

    async def asyncSetUp(self):
        await harness.PetSummonSessionTests.asyncSetUp(self)
        await self.receive(b'\x67' + ORIGIN, full({'pocket': {'28': SOURCE}, 'equipment': {}}))
        self.frames.clear()
        self.sent = []
        sender = self.b.client.send_guarded

        async def send(payload, guard):
            def record():
                if not guard():
                    return False
                self.sent.append(payload)
                return True
            return await sender(payload, record)

        self.b.client.send_guarded = send

    async def receive(self, *packets):
        for body in packets:
            await self.b.on_packet(body, 110 + self.b.skill_rx_seq)

    def request(self, *, remove=False, slot=0):
        obj = dict(epoch=self.b.epoch, entry_generation=self.b.entry_generation,
                   request_id='remove' if remove else 'wear', pocket_slot=0, equipment_slot=slot,
                   expected_pet=deepcopy(self.b.world['pets']['1:0']))
        if remove:
            return dict(obj, expected_bag_slot=0)
        return dict(obj, bag_slot=28, expected_item=deepcopy(self.b.world['inventory']['pocket']['28']))

    async def test_pinned_profile_and_capabilities_fail_closed_independently(self):
        expected = dict(profile(3709), configuration_profile=GLASSES, idx=3306, equip_type=6,
                        ech_typenum0=3, ech_x0=7, duration=900, restrict_type=2)
        self.assertEqual(profile(3306), expected)
        for value in (3306.0, '3306', True, 3305, 3307):
            self.assertIsNone(profile(value))
        p = profile(3306)
        p['idx'] = 3709
        self.assertEqual(profile(3306), expected)
        cap = dict(item=3306, profile_id=GLASSES, source_count=1, duration_type=1)
        state = self.b.state()
        self.assertEqual(state['pet_equipment_capabilities']['items']['3306'], dict(cap, required_level=0))
        self.assertEqual(state['pet_unequip_capabilities']['items']['3306'], cap)
        for key in expected:
            wrong = dict(expected)
            wrong[key] = PROFILE if key == 'configuration_profile' else wrong[key] + 1
            with self.subTest(key=key), patch.object(
                    self.b, '_pet_equipment_profile', side_effect=lambda i: wrong if i == 3306 else profile(i)):
                for view in (self.b.pet_equipment_capabilities_view, self.b.pet_unequip_capabilities_view):
                    self.assertEqual(set(view()['items']), {'3709'})
                with self.assertRaises(ValueError):
                    await self.b.api_post(EQUIP, self.request())
        self.assertEqual(self.frames, [])

    async def test_full_round_trip_preserves_actual_seconds_origin_and_both_stats(self):
        wear = self.request()
        pending = await self.b.api_post(EQUIP, wear)
        self.assertEqual((pending['status'], pending['profile_id']), ('pending', GLASSES))
        self.assertEqual(await self.b.api_post(EQUIP, wear), pending)
        with self.assertRaises(ValueError):
            self.b.check_shop_idle()
        await self.receive(delta(28), equipped())
        self.assertEqual(self.b.pet_equipment_operation_view()['status'], 'pending')
        self.assertFalse(self.b.world['pets']['1:0']['stats_current'])
        await self.receive(pocket_stats())
        first = self.b.pet_equipment_operation_view()
        self.assertEqual(first['status'], 'confirmed')
        self.assertEqual(first['observations']['equipment']['duration'], 54000)
        self.assertNotIn('28', self.b.world['inventory']['pocket'])
        stale = self.request(remove=True)
        await self.receive(struct.pack('<BBBBI', 0x3d, 1, 0, 0, 53971))
        with self.assertRaises(ValueError):
            await self.b.api_post(REMOVE, stale)
        remove = self.request(remove=True)
        for change in (dict(expected_bag_slot=28), dict(request_id='wear')):
            with self.assertRaises(ValueError):
                await self.b.api_post(REMOVE, remove | change)
        pending = await self.b.api_post(REMOVE, remove)
        self.assertEqual((pending['status'], pending['profile_id']), ('pending', GLASSES))
        self.assertEqual(await self.b.api_post(REMOVE, remove), pending)
        returned = dict(SOURCE, slot=0, duration=53971)
        stats = pocket_stats(wear['expected_pet']['stats'])
        for index, body in enumerate((delta(0, returned), stats, bytes.fromhex('4c01000000'), stats)):
            await self.receive(body)
            result = self.b.pet_unequip_operation_view()
            self.assertEqual(result['status'], 'confirmed' if index == 3 else 'pending')
        proof = result['observations']
        self.assertLess(proof['stats_before']['sequence'], proof['removal']['sequence'])
        self.assertLess(proof['removal']['sequence'], proof['stats_after']['sequence'])
        self.assertFalse(result['hidden_source_fields_verified'])
        self.assertEqual(proof['inventory']['item'], returned)
        self.assertEqual(self.b.world['inventory']['pocket'], {'0': returned})
        pet = self.b.world['pets']['1:0']
        self.assertEqual(pet['origin'], wear['expected_pet']['origin'])
        self.assertEqual(pet['equipment_items'], [0, 0, 0])
        self.assertEqual(await self.b.api_post(EQUIP, wear), first)
        self.assertEqual(await self.b.api_post(REMOVE, remove), result)
        self.assertEqual(self.sent, [bytes.fromhex('4f00001c'), bytes.fromhex('4d0000')])
        self.b.check_shop_idle()

    async def test_actual_item_selects_profile_in_both_pure_intents(self):
        def kwargs():
            return dict(inventory=self.b.world['inventory'], gold=self.b.world['player']['gold'],
                        expected_pet=self.b.world['pets']['1:0'], sequence=self.b.skill_rx_seq,
                        entry_generation=self.b.entry_generation, profile_id=PROFILE)
        with self.assertRaises(ValueError):
            PetEquipmentIntent('wear', 0, 0, 28, self.b.owner_pets, expected_item=SOURCE, **kwargs())
        await self.receive(delta(28), entry((3306, 1)))
        with self.assertRaises(ValueError):
            PetUnequipIntent('remove', 0, 0, self.b.owner_pets, expected_bag_slot=0, **kwargs())
        op = await self.b.api_post(REMOVE, self.request(remove=True))
        self.assertEqual((op['duration'], op['profile_id']), (1, GLASSES))
        await self.receive(bytes.fromhex('4b0202'))
        self.assertEqual(self.b.pet_unequip_operation_view()['status'], 'rejected')
        self.b.check_shop_idle()

    async def test_single_plain_only_exact_remaining_lifetime_and_item(self):
        for field, value in (('duration', 0), ('duration', 54001), ('count', 2), ('item', 3307),
                             ('option', 1), ('option_level', 1), ('synergy', 1), ('synergy_level', 1)):
            await self.receive(delta(28, SOURCE | {field: value}))
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                await self.b.api_post(EQUIP, self.request())
        await self.receive(delta(28, dict(SOURCE, duration=1)))
        request = self.request()
        with self.assertRaises(ValueError):
            await self.b.api_post(EQUIP, request | dict(expected_item=SOURCE))
        self.assertEqual(self.frames, [])
        await self.b.api_post(EQUIP, request)
        await self.receive(delta(28), equipped(duration=1), pocket_stats())
        self.assertEqual(self.b.pet_equipment_operation_view()['status'], 'confirmed')

    async def test_no_mixing_or_stacking_glasses_or_unknown_dependencies(self):
        for pair in ((3306, 100), (3709, 100), (9999, 100), (0, 100)):
            await self.receive(entry(pair))
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                await self.b.api_post(EQUIP, self.request(slot=1))
            await self.receive(entry((3306, 100), pair))
            with self.assertRaises(ValueError):
                await self.b.api_post(REMOVE, self.request(remove=True))
        await self.receive(delta(28, dict(SOURCE, item=3709)), entry((3306, 100)))
        with self.assertRaises(ValueError):
            await self.b.api_post(EQUIP, self.request(slot=1))
        await self.receive(entry((3709, 100), (3306, 100)))
        with self.assertRaises(ValueError):
            await self.b.api_post(REMOVE, self.request(remove=True))
        await self.receive(entry((3306, 54001)))
        with self.assertRaises(ValueError):
            await self.b.api_post(REMOVE, self.request(remove=True))
        self.assertEqual(self.frames, [])

    async def test_guard_rechecks_glasses_profile_while_waiting_on_connection(self):
        async with self.b.client.zone.lock:
            task = asyncio.create_task(self.b.api_post(EQUIP, self.request()))
            for _ in range(40):
                if self.b.pet_equipment_pending is not None:
                    break
                await asyncio.sleep(0)
            self.assertIsNotNone(self.b.pet_equipment_pending)
            self.b._pet_equipment_profile = lambda item: dict(profile(item), restrict_type=262)
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_badge_receipt_cannot_complete_glasses_after_inventory_debit(self):
        await self.b.api_post(EQUIP, self.request())
        await self.receive(delta(28), equipped(3709))
        op = self.b.pet_equipment_operation_view()
        self.assertEqual(op['status'], 'conflict')
        self.assertTrue(op['partial_observed'])
        self.assertFalse(op['equipment_observed'])
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_changed_pet_generation_or_role_cannot_use_the_preview(self):
        request = self.request()
        await self.receive(b'\x67' + ORIGIN)
        self.assertNotEqual(self.request()['expected_pet']['generation'], request['expected_pet']['generation'])
        with self.assertRaises(ValueError):
            await self.b.api_post(EQUIP, request)
        self.b.client.character['name'] = 'different'
        with self.assertRaises(ValueError):
            await self.b.api_post(EQUIP, self.request())
        self.assertEqual(self.frames, [])

    async def test_equip_receipt_cannot_reset_seconds_to_new_item_duration(self):
        await self.receive(delta(28, dict(SOURCE, duration=53999)))
        await self.b.api_post(EQUIP, self.request())
        await self.receive(delta(28), equipped())
        op = self.b.pet_equipment_operation_view()
        self.assertEqual(op['status'], 'conflict')
        self.assertTrue(op['partial_observed'])
        self.assertEqual(len(self.frames), 1)

    async def test_unequip_receipt_rejects_even_one_second_unobserved_drift(self):
        await self.receive(delta(28), entry((3306, 54000)))
        await self.b.api_post(REMOVE, self.request(remove=True))
        await self.receive(delta(0, dict(SOURCE, slot=0, duration=53999)))
        self.assertEqual(self.b.pet_unequip_operation_view()['status'], 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_unexpected_returned_aux_is_projected_but_cannot_confirm(self):
        await self.receive(delta(28), entry((3306, 54000)))
        await self.b.api_post(REMOVE, self.request(remove=True))
        wrong = dict(SOURCE, slot=0, synergy_level=1)
        await self.receive(delta(0, wrong))
        self.assertEqual(self.b.world['inventory']['pocket']['0'], wrong)
        self.assertEqual(self.b.pet_unequip_operation_view()['status'], 'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_unequip_partial_disconnect_cannot_backfill_final_stats(self):
        await self.receive(delta(28), entry((3306, 54000)))
        await self.b.api_post(REMOVE, self.request(remove=True))
        await self.receive(delta(0, dict(SOURCE, slot=0)), pocket_stats(), bytes.fromhex('4c01000000'))
        self.b.set_phase('reconnecting')
        result = self.b.pet_unequip_operation_view()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertTrue(result['partial_observed'])
        self.assertFalse(result['stats_after_observed'])
        self.assertEqual(len(self.frames), 1)
