"""Original785 pocket origin plus synthetic equipment events, no live claims."""
import _paths
from copy import deepcopy
import hashlib
import struct
import unittest

from pet_lifecycle import PetLifecycle
from pet_view import PetView
from test_owner_pet_session import FakeBridge
from test_pet_lifecycle import packet as synthetic_packet

# T1114 actual03 bulk_before_close/785, actual pocket0 unchanged by C7.
ORIGIN = bytes.fromhex('01000d01c2edb6fbd2c1c5b500000000000000000000000000000000000000010033001000115c000000000000115c000000000000217800000000000003000017001b001e0017000400040004000c000b0006001a0074002100020000023800000000000001000000000000000000000000000000000000')
ORIGIN_SHA = '602212afb7df11bfebd9b1c1e3ff662d2a62c28bca9ed8c4a27262e5a535f10b'
EQUIP = bytes.fromhex('4e00007d0ea08c0000')  # 3709, 36000; synthetic result.
TIMER = bytes.fromhex('3d0100009f8c0000')  # 35999, not elapsed-time proof.
REMOVE = bytes.fromhex('4c010000ff')


def pocket_stats(values=None):
    return struct.pack('<BB14HB', 0xbc, 10,
                       *(values or range(100, 114)), 23)


class EquipmentProjectionTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(len(ORIGIN), 120)
        self.assertEqual(hashlib.sha256(ORIGIN).hexdigest(), ORIGIN_SHA)
        self.life = PetLifecycle(7)
        self.life.apply(b'\x67' + ORIGIN, 7, 1)
        self.initial = self.life.snapshot()

    def projection(self):
        return self.life.snapshot()['records']['1:0']['projection']

    def test_equipment_then_pocket_bc_keeps_received_origin_and_generation(self):
        self.life.apply(EQUIP, 7, 2)
        p = self.projection()
        self.assertEqual(p['origin'], self.initial['records']['1:0']['projection']['origin'])
        self.assertEqual(p['view']['equipment_items'], [3709, 0, 0])
        self.assertEqual(p['view']['equipment_durations'], [36000, 0, 0])
        self.assertEqual(p['view']['stats'], self.initial['records']['1:0']['projection']['view']['stats'])
        self.assertFalse(p['stats_current'])
        self.life.apply(pocket_stats(), 7, 3)
        q = self.projection()
        self.assertTrue(q['stats_current'])
        self.assertEqual(q['view']['stats'], list(range(100, 114)))
        self.assertEqual((q['view']['hp'], q['view']['max_hp'], q['view']['synergy']), (110, 112, 23))
        self.assertEqual(q['origin'], p['origin'])
        self.assertEqual(q['revision'], 2)
        self.assertEqual(self.life.snapshot()['records']['1:0']['generation'], 1)
        self.assertEqual(self.initial['records']['1:0']['projection']['revision'], 0)

    def test_duration_and_removal_preserve_received_stats_completeness(self):
        self.life.apply(EQUIP, 7, 2)
        self.life.apply(TIMER, 7, 3)
        self.assertEqual(self.projection()['view']['equipment_durations'][0], 35999)
        self.assertFalse(self.projection()['stats_current'])
        self.life.apply(pocket_stats(), 7, 4)
        self.life.apply(TIMER, 7, 5)
        self.assertTrue(self.projection()['stats_current'])
        self.life.apply(REMOVE, 7, 6)
        self.assertEqual(self.projection()['view']['equipment_items'], [0, 0, 0])
        self.assertEqual(self.projection()['view']['equipment_durations'], [0, 0, 0])
        self.assertTrue(self.projection()['stats_current'])
        self.assertEqual(self.projection()['origin']['raw_hash'], ORIGIN_SHA)

    def test_removal_cannot_supply_missing_stats(self):
        self.life.apply(EQUIP, 7, 2)
        self.assertFalse(self.projection()['stats_current'])
        self.life.apply(REMOVE, 7, 3)
        self.assertFalse(self.projection()['stats_current'])

    def test_full_new_67_starts_new_origin_instead_of_fabricated_equipment_67(self):
        self.life.apply(EQUIP, 7, 2)
        old = self.projection()
        new = bytearray(ORIGIN)
        new[102:108] = bytes.fromhex('7d0ea08c0000')
        self.life.apply(b'\x67' + new, 7, 3)
        current = self.projection()
        self.assertEqual(current['origin']['record_hex'], new.hex())
        self.assertNotEqual(current['origin']['raw_hash'], ORIGIN_SHA)
        self.assertEqual(current['revision'], 0)
        self.assertTrue(current['stats_current'])
        self.assertEqual(self.life.snapshot()['records']['1:0']['generation'], 2)
        self.assertEqual(old['origin']['record_hex'], ORIGIN.hex())

    def test_invalid_sources_and_equipment_are_atomic(self):
        for body in (bytes.fromhex('4e00017d0ea08c0000'),
                     bytes.fromhex('4e00000000a08c0000'),
                     bytes.fromhex('4e01007d0ea08c0000'), TIMER,
                     bytes.fromhex('4c01000100'), EQUIP[:-1],
                     bytes.fromhex('3d0000009f8c0000'),
                     bytes.fromhex('bc0b') + pocket_stats()[2:]):
            before = self.life.snapshot()
            with self.subTest(body=body.hex()), self.assertRaises(ValueError):
                self.life.apply(body, 7, 2)
            self.assertEqual(self.life.snapshot(), before)

    def test_stale_epoch_and_sequence_do_not_parse_or_mutate(self):
        for epoch, sequence in ((6, 2), (7, 1), (7, 0)):
            self.life.apply(b'\x4e', epoch, sequence)
            self.assertEqual(self.life.snapshot(), self.initial)

    def test_refusal_is_unattributed_notice_not_asset_mutation(self):
        event = self.life.apply(bytes.fromhex('4bffff'), 7, 2)
        self.assertEqual(event, {'opcode': 0x4b, 'kind': 255, 'code': 255})
        self.assertEqual(self.life.snapshot()['records'], self.initial['records'])
        self.assertEqual(self.life.snapshot()['last_sequence'], 2)
        event['code'] = 0
        self.assertEqual(self.life.snapshot()['records'], self.initial['records'])

    def test_active_timer_and_removal_do_not_claim_retired_equipment(self):
        self.life.apply(synthetic_packet(0, 2), 7, 2)
        self.life.apply(bytes.fromhex('3d00020207000000'), 7, 3)
        active = self.life.snapshot()['records']['0:2']['projection']
        self.assertEqual(active['view']['equipment_durations'][2], 7)
        # Original expiry emits BC then4C, without another BC afterward.
        self.life.apply(struct.pack('<BB14HB', 0xbc, 2, *range(200, 214), 17), 7, 4)
        self.life.apply(bytes.fromhex('4c00020202'), 7, 5)
        self.assertEqual(self.life.snapshot()['records']['0:2']['projection']['view']['equipment_items'][2], 0)
        self.assertTrue(self.life.snapshot()['records']['0:2']['projection']['stats_current'])
        self.assertEqual(self.life.snapshot()['records']['0:2']['projection']['view']['stats'], list(range(200, 214)))
        self.life.apply(bytes.fromhex('5302'), 7, 6)
        before = self.life.snapshot()
        with self.assertRaises(ValueError):
            self.life.apply(bytes.fromhex('4c00020100'), 7, 7)
        self.assertEqual(self.life.snapshot(), before)
        self.assertEqual(self.projection(), self.initial['records']['1:0']['projection'])

    def test_pocket_stats_does_not_relax_active_view_methods(self):
        p = PetView.from_packet(b'\x67' + ORIGIN)
        with self.assertRaises(ValueError): p.updated_stats(list(range(14)), 0)
        active = PetView.from_packet(synthetic_packet(0, 2))
        with self.assertRaises(ValueError): active.updated_pocket_stats(list(range(14)), 0)
        with self.assertRaises(ValueError): active.equipped(0, 3709, 36000)
        for bad in (True, 1.0, -1, 3):
            with self.assertRaises(ValueError): p.equipped(bad, 3709, 36000)


class OwnerSessionProjectionTests(unittest.TestCase):
    def test_real_owner_adapter_emits_current_view_with_original_67_evidence(self):
        bridge = FakeBridge()
        bridge.receive(b'\x67' + ORIGIN)
        bridge.finish()
        latest = deepcopy(bridge.latest)
        snapshot = deepcopy(bridge.pet_snapshot.records)
        bridge.receive(EQUIP)
        pending = deepcopy(bridge.world['pets']['1:0'])
        self.assertFalse(pending['stats_current'])
        self.assertEqual(pending['equipment_items'], [3709, 0, 0])
        self.assertEqual(pending['record_hex'], ORIGIN.hex())
        bridge.receive(pocket_stats())
        self.assertTrue(bridge.world['pets']['1:0']['stats_current'])
        self.assertEqual(bridge.world['pets']['1:0']['raw_hash'], ORIGIN_SHA)
        self.assertEqual(bridge.latest, latest)
        self.assertEqual(bridge.pet_snapshot.records, snapshot)
        self.assertEqual(bridge.events[-1]['type'], 'owner_pets')
        self.assertFalse(pending['stats_current'])

    def test_incomplete_entry_and_invalidated_context_never_apply(self):
        bridge = FakeBridge()
        bridge.receive(b'\x67' + ORIGIN)
        before = deepcopy(bridge.world)
        with self.assertRaises(ValueError): bridge.receive(EQUIP)
        self.assertEqual(bridge.world, before)
        bridge.finish()
        bridge.invalidate_owner_pet_context()
        bridge.receive(EQUIP)
        self.assertEqual(bridge.world, before)


if __name__ == '__main__': unittest.main()
