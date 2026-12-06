"""T133 synthetic offline packets through real codecs; no live-server evidence."""
import _paths
import copy
import struct
import unittest

from core_pickup import CorePickup
from entry import pet_entry
from pet_lifecycle import PetLifecycle


DROP = {'id': 4, 'kind': 1, 'resource': 419, 'variant': 0,
        'cell': [45, 166], 'generation': 1}
EPOCH = 7


def packet(storage=1, slot=3, resource=419, marker=0):
    """Synthetic complete 67, including the known three-equipment profile."""
    record = bytearray(120)
    record[:4] = struct.pack('<BBH', storage, slot, resource)
    record[4:14] = b'synthetic\0'
    record[31] = marker
    struct.pack_into('<14H', record, 62, *range(100, 114))
    record[100:102] = bytes((231, 3))
    for offset, item, duration in ((102, 0, 0xffffffff),
                                   (108, 65535, 0), (114, 4321, 42)):
        struct.pack_into('<HI', record, offset, item, duration)
    return b'\x67' + record


def conversion(opcode, active=2, pocket=3):
    first, second = (active, pocket) if opcode == 0x8e else (pocket, active)
    return struct.pack('<BBB3I', opcode, first, second, 10, 20, 30)


def converted_lifecycle(recalled=True):
    lifecycle = PetLifecycle(EPOCH)
    lifecycle.apply(packet(), EPOCH, 1)
    lifecycle.apply(conversion(0x8f), EPOCH, 2)
    if recalled:
        lifecycle.apply(b'\x53\x02', EPOCH, 3)
        lifecycle.apply(conversion(0x8e, pocket=9), EPOCH, 4)
    return lifecycle


def intent(lifecycle, **overrides):
    args = dict(request_id='synthetic-core', drop=DROP, lifecycle=lifecycle,
                actor_id=22, epoch=EPOCH)
    args.update(overrides)
    return CorePickup.from_lifecycle(**args)


def own_ack(use, actor=22, kind=3):
    """Decode a synthetic exact 87 shape into the existing observer API."""
    body = struct.pack('<BHH', 0x87, (kind << 13) | actor, DROP['id'])
    who, drop_id = struct.unpack_from('<HH', body, 1)
    return use.observe_pickup(who >> 13, who & 8191, drop_id)


class CoreLifecycleBaselineTests(unittest.TestCase):
    def test_recalled_view_occupies_current_slot_and_requires_two_new_evidences(self):
        for pet_first in (True, False):
            lifecycle = converted_lifecycle()
            before = lifecycle.snapshot()
            projection = before['records']['1:9']['projection']
            self.assertEqual(projection['origin']['slot'], 3)
            self.assertEqual(projection['view']['slot'], 9)
            self.assertFalse(projection['stats_current'])
            use = intent(lifecycle)
            self.assertEqual(use._initial, {9: {'slot': 9, 'resource': 419}})
            # Same resource in the current occupied slot is never acquisition.
            self.assertIsNone(use.observe_pet(pet_entry(packet(slot=9, marker=2))))
            events = [lambda: use.observe_pet(pet_entry(packet(slot=3))),
                      lambda: own_ack(use)]
            if not pet_first:
                events.reverse()
            self.assertIsNone(events[0]())
            self.assertEqual(events[1](), 'confirmed')
            self.assertEqual(lifecycle.snapshot(), before)

    def test_active_conversion_does_not_block_new_core_or_consume_old_pocket(self):
        lifecycle = converted_lifecycle(recalled=False)
        use = intent(lifecycle)
        self.assertEqual(use._occupied, frozenset())
        self.assertIsNone(use.observe_pet(pet_entry(packet(0, 2))))
        self.assertIsNone(own_ack(use))
        self.assertEqual(use.observe_pet(pet_entry(packet(slot=3))), 'confirmed')

    def test_occupied_resource_replacement_conflicts_and_latches(self):
        use = intent(converted_lifecycle())
        self.assertEqual(use.observe_pet(pet_entry(packet(slot=9, resource=420))),
                         'conflict')
        self.assertEqual(own_ack(use), 'conflict')
        self.assertEqual(use.observe_pet(pet_entry(packet())), 'conflict')

    def test_candidate_refresh_is_one_slot_and_other_actor_never_confirms(self):
        use = intent(converted_lifecycle())
        for marker in (0, 1, 2):
            self.assertIsNone(use.observe_pet(pet_entry(packet(marker=marker))))
        self.assertEqual(own_ack(use), 'confirmed')
        self.assertEqual(use.reject_ownership(), 'confirmed')
        self.assertEqual(own_ack(use, actor=23), 'confirmed')
        for actor, kind in ((23, 3), (22, 2)):
            use = intent(converted_lifecycle())
            self.assertIsNone(use.observe_pet(pet_entry(packet())))
            self.assertEqual(own_ack(use, actor, kind), 'conflict')

    def test_second_candidate_and_wrong_resource_still_conflict(self):
        for next_pet in (packet(slot=4), packet(resource=420)):
            use = intent(converted_lifecycle())
            self.assertIsNone(use.observe_pet(pet_entry(packet())))
            self.assertEqual(use.observe_pet(pet_entry(next_pet)), 'conflict')
            self.assertEqual(own_ack(use), 'conflict')

    def test_requires_actual_lifecycle_and_strict_same_epoch(self):
        lifecycle = converted_lifecycle()
        class DuckLifecycle:
            def snapshot(self):
                return lifecycle.snapshot()
        for invalid in (None, {}, lifecycle.snapshot(), DuckLifecycle()):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                intent(invalid)
        class IntegerSubclass(int):
            pass
        for epoch in (6, 8, True, False, 7.0, '7', None, IntegerSubclass(7)):
            with self.subTest(epoch=epoch), self.assertRaises(ValueError):
                intent(lifecycle, epoch=epoch)

    def test_any_retired_preimage_rejects_without_changing_source(self):
        lifecycle = converted_lifecycle(recalled=False)
        lifecycle.apply(b'\x53\x02', EPOCH, 3)
        before = lifecycle.snapshot()
        with self.assertRaisesRegex(ValueError, 'retired'):
            intent(lifecycle)
        self.assertEqual(lifecycle.snapshot(), before)
        lifecycle.apply(conversion(0x8e, pocket=9), EPOCH, 4)
        self.assertIsNotNone(intent(lifecycle))

    def test_capacity_uses_current_pocket_and_accepts_hole_after_summon(self):
        lifecycle = PetLifecycle(EPOCH)
        for slot in range(20):
            lifecycle.apply(packet(slot=slot), EPOCH, slot)
        with self.assertRaisesRegex(ValueError, 'full'):
            intent(lifecycle)
        lifecycle.apply(conversion(0x8f, pocket=19), EPOCH, 20)
        use = intent(lifecycle)
        self.assertEqual(len(use._occupied), 19)
        self.assertIsNone(own_ack(use))
        self.assertEqual(use.observe_pet(pet_entry(packet(slot=19))), 'confirmed')

    def test_drop_actor_validation_is_shared_with_legacy_constructor(self):
        for drop in (None, {}, {**DROP, 'kind': 2}, {**DROP, 'generation': True},
                     {**DROP, 'cell': [True, 0]}, {**DROP, 'resource': 65536}):
            with self.subTest(drop=drop), self.assertRaises(ValueError):
                intent(PetLifecycle(EPOCH), drop=drop)
        for actor in (True, -1, 8192, 22.0, '22', None):
            with self.subTest(actor=actor), self.assertRaises(ValueError):
                intent(PetLifecycle(EPOCH), actor_id=actor)

    def test_lifecycle_baseline_detaches_from_later_source_and_public_mutation(self):
        lifecycle = converted_lifecycle()
        before = lifecycle.snapshot()
        drop, request_id = copy.deepcopy(DROP), ['synthetic-core']
        use = intent(lifecycle, drop=drop, request_id=request_id)
        self.assertEqual(lifecycle.snapshot(), before)
        exposed = lifecycle.snapshot()
        exposed['records']['1:9']['projection']['view']['resource'] = 420
        lifecycle.apply(b'\x91\x09', EPOCH, 5)
        lifecycle.apply(packet(slot=9, resource=420), EPOCH, 6)
        drop['cell'][0] = 0
        request_id.clear()
        public = use.public()
        public['drop']['cell'].clear()
        public['request_id'].clear()
        self.assertEqual(use.public(), {'kind': 'pickup_core',
                                       'request_id': ['synthetic-core'], 'drop': DROP})
        self.assertEqual(use.observe_pet(pet_entry(packet(slot=9, resource=420))),
                         'conflict')

    def test_legacy_constructor_still_rejects_derived_or_relocated_origin(self):
        projection = converted_lifecycle().snapshot()['records']['1:9']['projection']
        raw = pet_entry(b'\x67' + bytes.fromhex(projection['origin']['record_hex']))
        for value in (projection, projection['view'], {**raw, 'slot': 9},
                      {**raw, 'raw_hash': '0' * 64}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                CorePickup('synthetic-legacy', DROP, {'1:9': value}, 22)

    def test_derived_views_and_partial_or_forged_records_never_supply_new_evidence(self):
        projection = converted_lifecycle().snapshot()['records']['1:9']['projection']
        raw = pet_entry(packet())
        for value in (projection, projection['view'],
                      {'storage': 1, 'slot': 3, 'resource': 419},
                      {**raw, 'record_hex': raw['record_hex'][:-2]},
                      {**raw, 'raw_hash': '0' * 64},
                      {**raw, 'stats': [0] * 14},
                      {**projection['view'], **projection['origin'], 'slot': 9}):
            use = intent(converted_lifecycle())
            with self.subTest(value=value), self.assertRaises(ValueError):
                use.observe_pet(value)
            self.assertIsNone(own_ack(use))
            self.assertEqual(use.observe_pet(raw), 'confirmed')


if __name__ == '__main__':
    unittest.main()
