"""Offline T028 tests: synthetic records and read-only historical pet fixtures."""
import _paths
import copy
import hashlib
import json
import struct
import unittest

from core_pickup import CorePickup, core_pickup_request
from entry import pet_entry
from gameplay import ground_entry


DROP = {'id': 4, 'kind': 1, 'resource': 419, 'variant': 0,
        'cell': [45, 166], 'generation': 1}


class RealAcquisitionReplay(unittest.TestCase):
    def test_actual_natural_419_wire_triplet_and_preserved_initial_six(self):
        fixture=json.loads((_paths.ROOT/'tests/fixtures/core-pickup-fixture.json').read_text())
        before=[pet_entry(bytes.fromhex(x)) for x in fixture['before_pet_packets']]
        pets={f'{p["storage"]}:{p["slot"]}':p for p in before}
        drop=ground_entry(bytes.fromhex(fixture['packets']['ground']['data']))
        drop['generation']=fixture['drop_generation']
        who,identity=struct.unpack_from('<HH',bytes.fromhex(fixture['packets']['pickup']['data']),1)
        op=CorePickup('actual-wire-replay',drop,pets,who&8191)
        new=pet_entry(bytes.fromhex(fixture['packets']['pet']['data']))
        self.assertEqual((drop['resource'],drop['variant']),(419,1))
        self.assertEqual(core_pickup_request(drop['id']),bytes.fromhex('813000'))
        self.assertIsNone(op.observe_pet(new))
        self.assertEqual(op.observe_pickup(who>>13,who&8191,identity),'confirmed')
        self.assertEqual(len(pets),6)
        self.assertNotIn(fixture['new_pet_key'],pets)


def pet(storage=1, slot=3, resource=419, variant=0, changes=None):
    record = bytearray((i * 37 + 11) % 256 for i in range(120))
    record[:4] = struct.pack('<BBH', storage, slot, resource)
    record[4:29] = b'synthetic\0' + bytes(range(15))
    record[30] = variant
    for offset, value in (changes or {}).items():
        record[offset] = value
    return pet_entry(b'\x67' + record)


def world_pets():
    rows = json.loads((_paths.ROOT / 'tests/fixtures/entry-packets.json').read_text())
    records = [pet_entry(bytes.fromhex(row['data'])) for row in rows
               if row['data'].startswith('67')]
    return {f'{p["storage"]}:{p["slot"]}': p for p in records}


_DEFAULT = object()


def intent(pets=_DEFAULT, drop=_DEFAULT, actor_id=22):
    return CorePickup('core-1', DROP if drop is _DEFAULT else drop,
                      world_pets() if pets is _DEFAULT else pets, actor_id)


class CoreRequestTests(unittest.TestCase):
    def test_exact_bare_id_wire_layout(self):
        for drop_id in range(256):
            self.assertEqual(core_pickup_request(drop_id), bytes((0x81, drop_id, 0)))

    def test_invalid_ids_including_packed_kind_are_rejected(self):
        for value in (-1, 256, 8191, 0x2004, True, False, 4.0, '4', None, [], {}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                core_pickup_request(value)


class CoreAdmissionTests(unittest.TestCase):
    def test_drop_integer_boundaries_and_actor_boundaries(self):
        for drop in (DROP, {**DROP, 'id': 0, 'resource': 0, 'variant': 0, 'cell': [0, 0]},
                     {**DROP, 'id': 255, 'resource': 65535, 'variant': 65535,
                      'cell': (255, 255), 'generation': 10**30}):
            for actor_id in (0, 8191):
                self.assertEqual(intent({}, drop, actor_id).public()['drop'], drop)

    def test_drop_requires_every_typed_field(self):
        invalid = [None, [], {}, {**DROP, 'kind': 0}, {**DROP, 'kind': 2},
                   {**DROP, 'generation': 0}, {**DROP, 'generation': -1}]
        for key in ('kind', 'id', 'resource', 'variant', 'generation'):
            for value in (True, False, 1.0, '1', None):
                invalid.append({**DROP, key: value})
            invalid.append({k: v for k, v in DROP.items() if k != key})
        for key, high in (('id', 255), ('resource', 65535), ('variant', 65535)):
            invalid.extend(({**DROP, key: -1}, {**DROP, key: high + 1}))
        for drop in invalid:
            with self.subTest(drop=drop), self.assertRaises(ValueError):
                intent({}, drop)

    def test_drop_cell_requires_two_byte_integers(self):
        for cell in (None, [], [1], [1, 2, 3], '12', {0: 1, 1: 2},
                     [True, 2], [1, False], [1.0, 2], [1, '2'], [-1, 2], [1, 256]):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                intent({}, {**DROP, 'cell': cell})
        with self.assertRaises(ValueError):
            intent({}, {k: v for k, v in DROP.items() if k != 'cell'})

    def test_actor_id_is_strict_13_bit_integer(self):
        for actor_id in (-1, 8192, True, False, 22.0, '22', None):
            with self.subTest(actor_id=actor_id), self.assertRaises(ValueError):
                intent({}, actor_id=actor_id)

    def test_capacity_is_twenty_pocket_slots_with_holes_allowed(self):
        pets = {f'1:{slot}': pet(slot=slot) for slot in range(20)}
        with self.assertRaisesRegex(ValueError, 'full'):
            intent(pets)
        for hole in (0, 8, 19):
            sparse = {k: v for k, v in pets.items() if k != f'1:{hole}'}
            sparse.update({f'0:{slot}': pet(storage=0, slot=slot) for slot in range(3)})
            use = intent(sparse)
            self.assertIsNone(use.observe_pet(pet(slot=hole)))
            self.assertEqual(use.observe_pickup(3, 22, 4), 'confirmed')

    def test_empty_snapshot_and_battle_slots_do_not_consume_pocket_capacity(self):
        for pets in ({}, {f'0:{slot}': pet(storage=0, slot=slot) for slot in range(3)}):
            use = intent(pets)
            self.assertIsNone(use.observe_pickup(3, 22, 4))
            self.assertEqual(use.observe_pet(pet(slot=0)), 'confirmed')

    def test_pets_require_canonical_string_keys_and_complete_parser_records(self):
        p = pet()
        bad = (None, [], {3: p}, {'3': p}, {'1:03': p}, {'0:3': p},
               {'1:3': {}}, {'1:3': {**p, 'storage': True}},
               {'1:3': {**p, 'slot': True}}, {'1:3': {**p, 'slot': 20}},
               {'1:3': {**p, 'resource': 420}},
               {'1:3': {**p, 'record_hex': p['record_hex'][:-2]}},
               {'1:3': {**p, 'raw_hash': '0' * 64}})
        for pets in bad:
            with self.subTest(pets=pets), self.assertRaises(ValueError):
                intent(pets)
        self.assertIsNotNone(intent({'1:3': {**p, 'hp': 123, 'max_hp': 456}}))

    def test_initial_world_projections_can_change_after_the_last_67(self):
        pets = world_pets()
        before = copy.deepcopy(pets)
        # BD refreshes stats in world without replacing the last 67 raw record.
        for p in pets.values():
            p['stats'][10] += 1
            p['budget'] = (p['budget'] + 1) % 256
        changed = copy.deepcopy(pets)
        use = intent(pets)
        self.assertEqual(pets, changed)
        self.assertIsNone(use.observe_pickup(3, 22, 4))
        for key, p in before.items():
            self.assertEqual(pets[key]['record_hex'], p['record_hex'])
            self.assertEqual(pets[key]['raw_hash'], p['raw_hash'])
            self.assertIsNone(use.observe_pet(p))
        self.assertEqual(use.observe_pet(pet()), 'confirmed')


class CoreObservationTests(unittest.TestCase):
    def test_both_evidence_orders_confirm_only_on_second_kind(self):
        for pet_first in (True, False):
            use = intent()
            events = [lambda: use.observe_pet(pet()), lambda: use.observe_pickup(3, 22, 4)]
            if not pet_first:
                events.reverse()
            self.assertIsNone(events[0]())
            self.assertEqual(events[1](), 'confirmed')

    def test_single_evidence_and_duplicates_stay_pending(self):
        for pet_only in (True, False):
            use = intent()
            for _ in range(3):
                result = use.observe_pet(pet()) if pet_only else use.observe_pickup(3, 22, 4)
                self.assertIsNone(result)

    def test_same_candidate_can_receive_hp_exp_unknown_and_name_updates(self):
        use = intent()
        self.assertIsNone(use.observe_pet(pet()))
        changed = pet(changes={4: 88, 37: 99, 82: 30, 119: 77})
        self.assertIsNone(use.observe_pet(changed))
        self.assertIsNone(use.observe_pet(changed))
        self.assertEqual(use.observe_pickup(3, 22, 4), 'confirmed')

    def test_initial_slots_do_not_become_candidates_when_raw_record_changes(self):
        pets = world_pets()
        use = intent(pets)
        self.assertIsNone(use.observe_pickup(3, 22, 4))
        for original in pets.values():
            raw = bytearray.fromhex(original['record_hex'])
            for offset in (37, 82, 119):
                raw[offset] ^= 1
            changed = pet_entry(b'\x67' + raw)
            self.assertNotEqual(changed['raw_hash'], original['raw_hash'])
            self.assertIsNone(use.observe_pet(changed))
        self.assertEqual(use.observe_pet(pet()), 'confirmed')

    def test_existing_matching_resource_is_not_a_new_core(self):
        use = intent({'1:3': pet()})
        self.assertIsNone(use.observe_pet(pet(changes={37: 0, 82: 0})))
        self.assertIsNone(use.observe_pickup(3, 22, 4))
        self.assertEqual(use.observe_pet(pet(slot=19)), 'confirmed')

    def test_existing_pocket_resource_replacement_is_conflict(self):
        use = intent({'1:3': pet()})
        self.assertEqual(use.observe_pet(pet(resource=420)), 'conflict')

    def test_battle_storage_is_never_counted_even_matching_resource(self):
        use = intent()
        for slot in range(3):
            self.assertIsNone(use.observe_pet(pet(storage=0, slot=slot)))
        self.assertIsNone(use.observe_pickup(3, 22, 4))
        self.assertEqual(use.observe_pet(pet()), 'confirmed')

    def test_nonmatching_new_slot_or_second_matching_slot_conflicts(self):
        for first, second in ((None, pet(resource=420)), (pet(), pet(slot=4)),
                              (pet(), pet(resource=420))):
            use = intent()
            if first:
                self.assertIsNone(use.observe_pet(first))
            self.assertEqual(use.observe_pet(second), 'conflict')
            self.assertEqual(use.observe_pickup(3, 22, 4), 'conflict')

    def test_other_actor_or_nonplayer_kind_on_target_conflicts(self):
        for kind, actor in ((3, 23), (0, 22), (1, 22), (2, 22), (4, 22), (7, 22)):
            for candidate_first in (False, True):
                use = intent()
                if candidate_first:
                    use.observe_pet(pet())
                self.assertEqual(use.observe_pickup(kind, actor, 4), 'conflict')
                self.assertEqual(use.observe_pickup(3, 22, 4), 'conflict')

    def test_unrelated_drop_is_ignored_for_every_actor(self):
        use = intent()
        for kind, actor, drop_id in ((3, 22, 0), (3, 23, 255), (0, 22, 5)):
            self.assertIsNone(use.observe_pickup(kind, actor, drop_id))
        self.assertIsNone(use.observe_pet(pet()))
        self.assertEqual(use.observe_pickup(3, 22, 4), 'confirmed')

    def test_invalid_broadcast_fields_do_not_create_ack(self):
        use = intent()
        bad = ((3, 22, True), (3, 22, 4.0), (3, 22, 256), (3, True, 4),
               (3, -1, 4), (3, 8192, 4), (True, 22, 4), (-1, 22, 4), (8, 22, 4))
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                use.observe_pickup(*args)
        self.assertIsNone(use.observe_pet(pet()))

    def test_variant_zero_and_auxiliary_variant_not_used_as_identity(self):
        for variant in (0, 1, 255, 65535):
            use = intent(drop={**DROP, 'variant': variant})
            self.assertIsNone(use.observe_pet(pet(variant=0)))
            self.assertEqual(use.observe_pickup(3, 22, 4), 'confirmed')
            self.assertEqual(use.public()['drop']['variant'], variant)

    def test_invalid_pet_never_becomes_candidate(self):
        p = pet()
        for bad in (None, {}, {**p, 'record_hex': 'zz'}, {**p, 'record_hex': ''},
                    {**p, 'resource': 1}, {**p, 'raw_hash': '0' * 64},
                    {**p, 'stats': [0] * 14}, {**p, 'budget': p['budget'] + 1}):
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_pet(bad)
            self.assertIsNone(use.observe_pickup(3, 22, 4))

    def test_rejection_without_evidence_and_mixed_evidence(self):
        self.assertEqual(intent().reject_ownership(), 'rejected')
        for pet_first in (True, False):
            use = intent()
            if pet_first:
                use.observe_pet(pet())
            else:
                use.observe_pickup(3, 22, 4)
            self.assertEqual(use.reject_ownership(), 'conflict')

    def test_all_terminal_results_are_latched_even_for_late_bad_events(self):
        for state in ('confirmed', 'rejected', 'conflict'):
            use = intent()
            if state == 'confirmed':
                use.observe_pet(pet())
                use.observe_pickup(3, 22, 4)
            elif state == 'rejected':
                use.reject_ownership()
            else:
                use.observe_pickup(3, 23, 4)
            for event in (lambda: use.observe_pet(pet()), lambda: use.observe_pet(pet(slot=4)),
                          lambda: use.observe_pet(None), lambda: use.observe_pickup(3, 22, 4),
                          lambda: use.observe_pickup(3, 23, 4), lambda: use.observe_pickup(None, None, None),
                          use.reject_ownership):
                self.assertEqual(event(), state)

    def test_input_and_public_deepcopy_preserve_full_records_and_unknown_fields(self):
        drop = {**copy.deepcopy(DROP), 'extra': {'values': [1, 2]}}
        pets = world_pets()
        request_id = ['test-request']
        before = copy.deepcopy((drop, pets, request_id))
        use = CorePickup(request_id, drop, pets, 22)
        candidate = pet(changes={28: 255, 119: 231})
        original_candidate = copy.deepcopy(candidate)
        self.assertIsNone(use.observe_pet(candidate))
        self.assertEqual((drop, pets, request_id), before)
        self.assertEqual(candidate, original_candidate)
        self.assertEqual(use._candidate['record_hex'], original_candidate['record_hex'])
        raw = bytes.fromhex(use._candidate['record_hex'])
        self.assertEqual(len(raw), 120)
        self.assertEqual((raw[28], raw[119]), (255, 231))
        self.assertEqual(use._candidate['raw_hash'], hashlib.sha256(raw).hexdigest())
        candidate['slot'] = 19
        candidate['stats'][10] = -1
        drop['cell'][0] = 0
        drop['extra']['values'].append(3)
        pets['1:0']['resource'] = 0
        request_id.append('mutated')
        public = use.public()
        self.assertEqual(public, {'kind': 'pickup_core', 'request_id': before[2], 'drop': before[0]})
        public['drop']['cell'][0] = 0
        public['drop']['extra']['values'].clear()
        public['request_id'].clear()
        self.assertEqual(use.public()['drop'], before[0])
        self.assertEqual(use.public()['request_id'], before[2])
        self.assertIsNone(use.observe_pet(original_candidate))
        self.assertEqual(use.observe_pickup(3, 22, 4), 'confirmed')


if __name__ == '__main__':
    unittest.main()
