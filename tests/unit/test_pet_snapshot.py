"""Offline T025 regressions: historical records and explicitly synthetic vectors."""
import _paths
import copy
import hashlib
import json
import struct
import unittest

from entry import pet_entry
from pet_snapshot import PetSnapshot


def packet(storage=1, slot=0):
    # Patterned unknown fields expose accidental truncation or reconstruction.
    record = bytearray((i * 37 + 11) % 256 for i in range(120))
    record[0:4] = struct.pack('<BBH', storage, slot, 543)
    record[4:29] = b'synthetic\0' + bytes(range(15))
    return b'\x67' + bytes(record)


class PetRecordTests(unittest.TestCase):
    def test_historical_records_preserve_all_120_bytes(self):
        rows = json.loads((_paths.ROOT / 'tests/fixtures/entry-packets.json').read_text())
        bodies = [bytes.fromhex(row['data']) for row in rows if row['data'].startswith('67')]
        self.assertEqual(len(bodies), 6)
        for body in bodies:
            with self.subTest(storage=body[1], slot=body[2]):
                pet = pet_entry(body)
                self.assertEqual(bytes.fromhex(pet['record_hex']), body[1:])
                self.assertEqual(len(pet['record_hex']), 240)
                self.assertEqual(pet['raw_hash'], hashlib.sha256(body[1:]).hexdigest())
                self.assertNotEqual(pet['raw_hash'], hashlib.sha256(body).hexdigest())

    def test_unknown_bytes_and_existing_fields_are_preserved(self):
        body = packet()
        pet = pet_entry(body)
        self.assertEqual((pet['storage'], pet['slot'], pet['resource'], pet['name']),
                         (1, 0, 543, 'synthetic'))
        self.assertEqual(pet['budget'], body[62])
        self.assertEqual(pet['stats'], list(struct.unpack_from('<14H', body, 63)))
        self.assertEqual(pet['record_hex'], body[1:].hex())
        for offset in (29, *range(31, 61), *range(90, 120)):
            changed = bytearray(body)
            changed[1 + offset] ^= 0xff
            parsed = pet_entry(changed)
            with self.subTest(record_offset=offset):
                self.assertEqual(bytes.fromhex(parsed['record_hex']), changed[1:])
                self.assertNotEqual(parsed['raw_hash'], pet['raw_hash'])

    def test_variant_is_raw_record_byte_30_including_zero(self):
        for variant in (0, 1, 255):
            body = bytearray(packet())
            body[31] = variant
            self.assertEqual(pet_entry(body)['variant'], variant)

    def test_sex_variant_and_color_aux_are_independent_record_bytes(self):
        body=bytearray(packet());body[30]=1;body[31]=0;body[92]=7
        pet=pet_entry(body)
        self.assertEqual((pet['sex'],pet['variant'],pet['record91']),(1,0,7))
        self.assertEqual(pet['record_hex'],body[1:].hex())

    def test_current_hp_change_changes_record_hash(self):
        first = bytearray(packet())
        struct.pack_into('<H', first, 1 + 62 + 10 * 2, 4321)
        second = bytearray(first)
        struct.pack_into('<H', second, 1 + 62 + 10 * 2, 4320)
        before, after = pet_entry(first), pet_entry(second)
        self.assertEqual(before['stats'][10], 4321)
        self.assertEqual(after['stats'][10], 4320)
        self.assertNotEqual(before['raw_hash'], after['raw_hash'])

    def test_accepts_only_the_23_supported_container_slots(self):
        for storage, limit in ((0, 3), (1, 20)):
            for slot in range(256):
                with self.subTest(storage=storage, slot=slot):
                    if slot < limit:
                        self.assertEqual(pet_entry(packet(storage, slot))['slot'], slot)
                    else:
                        with self.assertRaises(ValueError):
                            pet_entry(packet(storage, slot))
        for storage in range(2, 256):
            with self.subTest(storage=storage), self.assertRaises(ValueError):
                pet_entry(packet(storage))

    def test_rejects_every_truncation_trailing_bytes_and_wrong_opcode(self):
        body = packet()
        for size in range(len(body)):
            with self.subTest(size=size), self.assertRaises(ValueError):
                pet_entry(body[:size])
        for bad in (body + b'\0', body + bytes(120), b'\x68' + body[1:]):
            with self.assertRaises(ValueError):
                pet_entry(bad)


class PetSnapshotTests(unittest.TestCase):
    def test_zero_pets_finish_without_any_observation(self):
        snapshot = PetSnapshot()
        self.assertFalse(snapshot.complete)
        self.assertEqual(snapshot.records, {})
        self.assertIsNone(snapshot.finish())
        self.assertTrue(snapshot.complete)

    def test_sparse_and_full_snapshots_do_not_assume_six_records(self):
        for slots in ([(1, 19)], [(0, 2), (1, 0), (1, 8), (1, 19)],
                      [(storage, slot) for storage, limit in ((0, 3), (1, 20))
                       for slot in range(limit)]):
            with self.subTest(slots=slots):
                snapshot = PetSnapshot()
                for storage, slot in slots:
                    self.assertIsNone(snapshot.observe(pet_entry(packet(storage, slot))))
                    self.assertFalse(snapshot.complete)
                self.assertEqual(set(snapshot.records), {f'{s}:{n}' for s, n in slots})
                self.assertIsNone(snapshot.finish())
                self.assertTrue(snapshot.complete)

    def test_identical_duplicate_is_idempotent_and_container_is_part_of_key(self):
        snapshot = PetSnapshot()
        pet = pet_entry(packet())
        before = copy.deepcopy(pet)
        snapshot.observe(pet)
        snapshot.observe(copy.deepcopy(pet))
        snapshot.observe(pet_entry(packet(0, 0)))
        self.assertEqual(set(snapshot.records), {'0:0', '1:0'})
        self.assertEqual(pet, before)

    def test_conflicting_duplicate_uses_full_record_not_resource_or_hash(self):
        snapshot = PetSnapshot()
        pet = pet_entry(packet())
        snapshot.observe(pet)
        changed = bytearray(packet())
        changed[-1] ^= 1
        update = pet_entry(changed)
        # Even an accidentally stale derived hash cannot hide a raw conflict.
        update['raw_hash'] = pet['raw_hash']
        with self.assertRaisesRegex(ValueError, 'Conflicting initial pet record'):
            snapshot.observe(update)
        self.assertFalse(snapshot.complete)
        self.assertEqual(snapshot.records['1:0'], pet['record_hex'])

    def test_after_finish_changed_or_new_pets_are_not_initial_duplicates(self):
        snapshot = PetSnapshot()
        pet = pet_entry(packet())
        snapshot.observe(pet)
        initial = dict(snapshot.records)
        snapshot.finish()
        changed = bytearray(packet())
        changed[-1] ^= 1
        self.assertIsNone(snapshot.observe(pet_entry(changed)))
        self.assertIsNone(snapshot.observe(pet_entry(packet(1, 19))))
        self.assertIsNone(snapshot.finish())
        self.assertTrue(snapshot.complete)
        self.assertEqual(snapshot.records, initial)

    def test_new_entry_instance_starts_empty_and_independent(self):
        old = PetSnapshot()
        pet = pet_entry(packet())
        old.observe(pet)
        old.finish()
        new = PetSnapshot()
        self.assertFalse(new.complete)
        self.assertEqual(new.records, {})
        new.observe(pet_entry(packet(1, 19)))
        self.assertEqual(set(old.records), {'1:0'})


if __name__ == '__main__':
    unittest.main()
