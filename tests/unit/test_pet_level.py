"""T223 offline synthetic level vectors; no price or live acceptance claims."""
import _paths
import hashlib
import struct
import unittest
from unittest.mock import patch

from entry import pet_entry
from pet_view import PetView
from research_pet_level import verify_archive, verify_mapping
from verify_starter_source_archive import window_reader


def packet(level=0x1234, record33=200):
    record = bytearray(120)
    record[0:2] = bytes((1, 3))
    struct.pack_into('<H', record, 2, 208)
    record[4:8] = b'pet\0'
    record[30] = 1
    struct.pack_into('<HH', record, 33, record33, level)
    struct.pack_into('<14H', record, 62, *range(701, 715))
    record[101] = 3
    return b'\x67' + record


class PetLevelTests(unittest.TestCase):
    def test_raw_u16_little_endian_without_domain_guess_or_clamp(self):
        for level in (0, 1, 199, 200, 201, 255, 256, 0x1234, 0xffff):
            with self.subTest(level=level):
                body = packet(level)
                self.assertEqual(body[36:38], level.to_bytes(2, 'little'))
                direct = pet_entry(body)
                self.assertEqual(direct['level'], level)
                self.assertEqual(direct['record_hex'], body[1:].hex())
                self.assertEqual(direct['raw_hash'], hashlib.sha256(body[1:]).hexdigest())
                self.assertEqual(PetView.from_packet(body).public()['view']['level'], level)

    def test_neighbors_record33_and_stats_are_not_level(self):
        original = packet()
        # Every byte outside the two level bytes can change independently.
        # Leave address/opcode intact so each vector remains a valid record.
        for offset in range(2, 120):
            if offset in (35, 36):
                continue
            changed = bytearray(original)
            changed[offset + 1] ^= 0xff
            with self.subTest(record_offset=offset):
                self.assertEqual(pet_entry(changed)['level'], 0x1234)
        self.assertEqual(pet_entry(packet(7, 65535))['level'], 7)

    def test_full_packet_boundary_still_required(self):
        body = packet()
        for invalid in [body[:i] for i in range(len(body))] + [body + b'\0', b'\x68' + body[1:]]:
            with self.subTest(length=len(invalid)), self.assertRaises(ValueError):
                pet_entry(invalid)

    def test_a4_conversion_stats_and_state_preserve_level_and_origin(self):
        initial = PetView.from_packet(packet())
        before = initial.public()
        with patch('pet_view.pet_entry', side_effect=AssertionError('Must not fabricate 67')):
            revived = initial.revived()
            active = revived.converted(0, 2, [0, 1, 2])
            refreshed = active.updated_stats([65535] * 14, 255)
            delta = refreshed.updated_stat(0, 0)
            dead = delta.updated_state(1)
            pocket = dead.converted(1, 19, [3, 4, 5])
            restored = pocket.revived()
        for projection in (revived, active, refreshed, delta, dead, pocket, restored):
            public = projection.public()
            self.assertEqual(public['view']['level'], 0x1234)
            self.assertEqual(public['origin'], before['origin'])
            public['view']['level'] = -1
            self.assertEqual(projection.public()['view']['level'], 0x1234)
        self.assertEqual(initial.public(), before)

    def test_new_authoritative_67_replaces_level(self):
        first = PetView.from_packet(packet(7))
        replacement = PetView.from_packet(packet(9))
        self.assertEqual(first.public()['view']['level'], 7)
        self.assertEqual(replacement.public()['view']['level'], 9)
        self.assertNotEqual(first.public()['origin'], replacement.public()['origin'])
        self.assertEqual(replacement.revision, 0)

    def test_archive_mapping_and_corrupt_level_load_or_store_rejected(self):
        windows, result = verify_archive()
        self.assertEqual((result['record_offset'], result['width'], result['client_object_offset']),
                         (35, 2, 0x146))
        for address in (0x41d4a7, 0x41d4c4, 0x809528b, 0x809529b, 0x481e04):
            source = 'server' if address > 0x8000000 else 'client'
            original_read = window_reader(windows)
            def corrupted(kind, start, size):
                raw = bytearray(original_read(kind, start, size))
                if kind == source and start <= address < start + size:
                    raw[address - start] ^= 1
                return bytes(raw)
            with self.subTest(address=hex(address)), self.assertRaises(ValueError):
                verify_mapping(corrupted)


if __name__ == '__main__':
    unittest.main()
