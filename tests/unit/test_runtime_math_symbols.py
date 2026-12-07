"""Offline static evidence and rational arithmetic, never target execution."""
import copy
from fractions import Fraction
import json
from pathlib import Path
import random
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import research_runtime_math_symbols as t


class RuntimeMathSymbolsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = json.loads(t.FIXTURE.read_bytes())

    def changed(self, kind, offset, payload):
        a = copy.deepcopy(self.archive)
        for w in a['windows'][kind]:
            if w['offset'] <= offset and offset+len(payload) <= w['offset']+w['size']:
                b = bytearray.fromhex(w['hex']); i = offset-w['offset']
                b[i:i+len(payload)] = payload
                w['hex'] = b.hex(); w['sha256'] = t.sha(b)
                return a
        self.fail('Mutation outside fixture')

    def image(self, kind):
        return t.Image(self.archive['windows'][kind])

    def test_default_reads_only_local_fixture(self):
        read = Path.read_bytes
        calls = []
        def guarded(path):
            calls.append(path)
            self.assertEqual(path, t.FIXTURE)
            return read(path)
        with patch.object(Path, 'read_bytes', guarded):
            r = t.verify()
        self.assertEqual(calls, [t.FIXTURE])
        self.assertEqual(r['archived_bytes'], 17708)
        for key in ['exact_target_fee_verified', 'fpu_state_known',
                    'runtime_symbol_binding_proved', 'powf_correct_rounding_proved',
                    'library_executed', 'full_sources_authenticated']:
            self.assertIs(r[key], False)
        self.assertTrue(r['powf_returns_binary32_when_normal_return'])

    def test_symbol_versions_aliases(self):
        r = t.inspect_archive(self.archive)
        p = r['symbols']['powf']; f = r['symbols']['__fixunsdfdi']
        self.assertEqual((p['index'], p['value'], p['version'], p['binding']),
                         (260, 0x12130, 'GLIBC_2.0', 2))
        self.assertEqual((f['index'], f['value'], f['version'], f['binding']),
                         (38, 0x40f0, 'GCC_3.0', 1))
        self.assertEqual(r['local_symbols'][0]['value'], p['value'])

    def test_t258_import_requirements_match_file_definitions(self):
        from research_pet_revive_fee import verify_archive
        requirements = verify_archive()['import_requirements']
        definitions = t.inspect_archive(self.archive)['symbols']
        for name, req in requirements.items():
            self.assertEqual(req['soname'], definitions[name]['soname'])
            self.assertEqual(req['symbol_version'], definitions[name]['version'])
            self.assertFalse(req['resolved_runtime_path_verified'])

    def test_window_digest_and_hole_rejected(self):
        a = copy.deepcopy(self.archive)
        a['windows']['libm'][0]['hex'] = '00'+a['windows']['libm'][0]['hex'][2:]
        with self.assertRaisesRegex(ValueError, 'digest'):
            t.inspect_archive(a)
        with self.assertRaisesRegex(ValueError, 'Unarchived'):
            self.image('libm').read(0x5000, 1)

    def test_duplicate_window_rejected(self):
        a = copy.deepcopy(self.archive)
        a['windows']['libm'].append(a['windows']['libm'][0])
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            t.inspect_archive(a)

    def test_elf_identity_corruption_with_updated_window_hash(self):
        with self.assertRaisesRegex(ValueError, 'ELF identity'):
            t.inspect_archive(self.changed('libm', 4, b'\x02'))

    def test_symbol_address_corruption_with_updated_window_hash(self):
        im = self.image('libm')
        off = im.sections['.dynsym'][4]+260*16+4
        with self.assertRaisesRegex(ValueError, 'Target symbol'):
            t.inspect_archive(self.changed('libm', off, struct.pack('<I', 0xfa40)))

    def test_version_corruption_with_updated_window_hash(self):
        im = self.image('libm')
        off = im.sections['.gnu.version'][4]+260*2
        with self.assertRaisesRegex(ValueError, 'version'):
            t.inspect_archive(self.changed('libm', off, b'\x03\x00'))

    def test_call_target_corruption_with_updated_window_hash(self):
        with self.assertRaisesRegex(ValueError, 'Relative branch'):
            t.inspect_archive(self.changed('libm', 0x12158, b'\0\0\0\0'))

    def test_rounding_store_corruption_with_updated_window_hash(self):
        with self.assertRaisesRegex(ValueError, 'Instruction anchor'):
            t.inspect_archive(self.changed('libm', 0x12162, b'\xdd'))

    def test_conversion_constant_corruption_with_updated_window_hash(self):
        with self.assertRaisesRegex(ValueError, 'scale constants'):
            t.inspect_archive(self.changed('libgcc_s', 0x9120, b'\x01'))

    def test_archive_digest_rejects_any_unchecked_byte(self):
        raw = t.FIXTURE.read_bytes()
        with patch.object(Path, 'read_bytes', return_value=raw+b' '):
            with self.assertRaisesRegex(ValueError, 'Archive digest'):
                t.verify()

    def test_sources_fixed_path_and_corruption(self):
        original = Path.read_bytes
        expected = t.ROOT/t.SOURCES['libm'][0]
        calls = []
        def corrupted(path):
            calls.append(path)
            if path == t.FIXTURE:
                return original(path)
            self.assertEqual(path, expected)
            return b'not a target library'
        with patch.object(Path, 'read_bytes', corrupted):
            with self.assertRaisesRegex(ValueError, 'Full source digest'):
                t.verify(sources=True)
        self.assertEqual(calls, [t.FIXTURE, expected])

    def test_round_modes_and_ties(self):
        x = Fraction(2**24+1, 2**24)
        self.assertEqual(t.round_fraction(x, 24, 'nearest'), 1)
        self.assertEqual(t.round_fraction(x, 24, 'up'), Fraction(2**23+1, 2**23))
        self.assertEqual(t.round_fraction(-x, 24, 'down'), -Fraction(2**23+1, 2**23))
        self.assertEqual(t.round_fraction(-x, 24, 'zero'), -1)

    def test_conversion_wide_precision_against_integer_oracle(self):
        # Construct exact normal binary64 values; independent expected truncation.
        rng = random.Random(277)
        values = [Fraction(0), Fraction(1,2), Fraction(2**32-1),
                  Fraction(2**32)+Fraction(1,2), Fraction(2**64-2048)]
        for _ in range(200):
            mant = rng.randrange(2**52, 2**53)
            exp = rng.randrange(-75, 11)
            values.append(Fraction(mant*2**exp) if exp >= 0 else Fraction(mant, 2**-exp))
        for p in (53,64):
            for mode in ('nearest','down','up','zero'):
                for value in values:
                    self.assertEqual(t.fixunsdfdi_model(value,p,mode), int(value), (p,mode,value))

    def test_precision24_counterexamples(self):
        x = Fraction(2**53-1, 2**53)
        self.assertEqual(int(x), 0)
        self.assertEqual(t.fixunsdfdi_model(x,24), 1)
        self.assertEqual(t.fixunsdfdi_model(2**32-1,24), 0x1ffffffff)
        self.assertEqual(t.fixunsdfdi_model(2**32-1,53), 0xffffffff)

    def test_conversion_rejects_unmodelled_domain(self):
        for value in (True, -1, 2**64, 1.0, Fraction(1,3), Fraction(1,2**1074)):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    t.fixunsdfdi_model(value)
        with self.assertRaisesRegex(ValueError, 'residual'):
            t.fixunsdfdi_model(2**64-2048,24)

    def test_bounded_inputs_take_noninteger_log_path(self):
        y = Fraction(5,2)
        # The FISTP exponent candidate is 2 or 3 in every RC; FUCOMP rejects it.
        self.assertNotEqual(y, 2); self.assertNotEqual(y, 3)
        threshold = Fraction(29,100)
        for level in (16,35,38):
            self.assertGreater(abs(level-1), threshold)
        m = self.image('libm')
        self.assertEqual(m.va(0xfaa4,3), bytes.fromhex('db1c24'))
        self.assertEqual(m.va(0xfb23,2), bytes.fromhex('d9f1'))
        self.assertEqual(m.va(0xfb29,2), bytes.fromhex('d9fc'))
        self.assertEqual(m.va(0xfb2f,2), bytes.fromhex('d9f0'))
        self.assertEqual(m.va(0xfb37,2), bytes.fromhex('d9fd'))


if __name__ == '__main__':
    unittest.main()
