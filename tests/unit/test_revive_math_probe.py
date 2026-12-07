import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import build_revive_math_probe as t


class ReviveMathProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile, cls.elf = t.build_profile()

    def test_exact_adapter_and_elf_are_reproducible(self):
        self.assertEqual(self.profile['elf_sha256'],
                         '5b68569692aad9598499ceacd0c74f3bf6df10673ff8e6faae8640fcfc3a5f9e')
        self.assertEqual(self.profile['stub_sha256'],
                         '45488bfb21d2317f1a4c4c1cf8765bab76d46fadf5cf23cdd744ca1e42536068')
        path = Path(__file__).resolve().parents[1] / 'fixtures/t335-revive-math-probe/profile.json'
        self.assertEqual(json.loads(path.read_text()), self.profile)

    def test_freestanding_elf_has_only_expected_loads_and_nonexecutable_stack(self):
        h = struct.unpack_from('<16sHHIIIIIHHHHHH', self.elf)
        self.assertEqual(h[1:4], (2, 3, 1))
        self.assertEqual(h[4], t.TEXT_BASE)
        self.assertEqual(h[6], 0)  # No section table required at runtime.
        segments = [struct.unpack_from('<8I', self.elf, 52 + n * 32) for n in range(4)]
        self.assertEqual([p[0] for p in segments], [1, 1, 1, 0x6474e551])
        self.assertEqual([p[6] for p in segments], [5, 5, 6, 6])
        self.assertEqual(segments[2][4:6], (0, 0x101000))
        for segment in segments[:3]:
            self.assertEqual(segment[1] % 4096, segment[2] % 4096)
            self.assertLessEqual(segment[1] + segment[4], len(self.elf))

    def test_guest_can_reconstruct_from_literals_and_only_three_original_slices(self):
        from research_runtime_math_symbols import FIXTURE, Image
        image = Image(json.loads(FIXTURE.read_bytes())['windows']['libm'])
        reconstructed = bytearray(self.profile['elf_size'])
        for item in self.profile['literal_segments']:
            value = bytes.fromhex(item['hex'])
            reconstructed[item['offset']:item['offset'] + len(value)] = value
        for item in self.profile['libm_slices']:
            value = image.read(item['source_offset'], item['size'])
            self.assertEqual(t.sha(value), item['sha256'])
            reconstructed[item['offset']:item['offset'] + item['size']] = value
        self.assertEqual(bytes(reconstructed), self.elf)
        self.assertEqual(sum(x['size'] for x in self.profile['libm_slices']), 681)

    def test_pic_relative_call_and_constants_preserve_original_addresses(self):
        offset = t.MATH_OFFSET + 0xfa46
        self.assertEqual(self.elf[offset], 0xe8)
        target = t.LIB_BASE + 0xfa4b + struct.unpack_from('<i', self.elf, offset + 1)[0]
        self.assertEqual(target, t.LIB_BASE + 0x85a5)
        pic = t.LIB_BASE + 0xfa4b + struct.unpack_from('<I', self.elf,
                                                    t.MATH_OFFSET + 0xfa4d)[0]
        self.assertEqual(pic, t.LIB_BASE + 0x25ff4)
        self.assertEqual(pic - 0x5ce4, t.LIB_BASE + 0x20310)
        self.assertEqual(struct.unpack_from('<d', self.elf, t.MATH_OFFSET + 0x20310)[0], 1)

    def test_complete_output_layout_and_validated_record_count(self):
        # Synthetic parser-only bytes, never archived/reported as probe execution.
        data = bytearray(t.OUTPUT_HEADER)
        for cw in t.CONTROL_WORDS:
            data.extend(b''.join(struct.pack('<HHIQ', cw, level, 0, 0)
                                 for level in range(65536)))
        self.assertEqual(len(data), 12582976)
        result = t.summarize_output(data)
        self.assertEqual(result['records_validated'], 786432)
        self.assertEqual(len(result['rows']), 12)
        self.assertFalse(result['exact_target_fee_verified'])
        # Corrupt a non-sample final record to ensure full-domain validation.
        struct.pack_into('<Q', data, 64 + (786432 - 2) * 16 + 8, 1)
        with self.assertRaisesRegex(ValueError, 'FISTP'):
            t.summarize_output(data)
        struct.pack_into('<Q', data, 64 + (786432 - 2) * 16 + 8, 0)
        struct.pack_into('<H', data, 64 + (786432 - 2) * 16, 0)
        with self.assertRaisesRegex(ValueError, 'ordering/mode'):
            t.summarize_output(data)

    def test_incomplete_output_rejected_and_profile_claims_stay_narrow(self):
        for data in (b'', t.OUTPUT_HEADER, b'x' * t.OUTPUT_SIZE):
            with self.assertRaises(ValueError):
                t.summarize_output(data)
        self.assertFalse(self.profile['original_kernel_executed_by_builder'])
        self.assertFalse(self.profile['original_wrapper_executed'])
        self.assertFalse(self.profile['original_server_executed'])
        self.assertTrue(self.profile['wrapper_f32_store_and_server_truncation_are_adapter'])


if __name__ == '__main__':
    unittest.main()
