"""Offline T258 arithmetic contracts; synthetic model, never target fee approval."""
from decimal import Decimal, localcontext
from fractions import Fraction
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import research_pet_revive_fee as fee


class PetReviveFeeResearchTests(unittest.TestCase):
    def test_archived_bytes_level_mapping_and_dynamic_dependencies(self):
        result = fee.verify_archive()
        self.assertEqual((result['windows'], result['bytes'], result['level_record_offset']), (22, 8935, 35))
        self.assertEqual(result['full_sources_checked'], 0)
        self.assertFalse(result['exact_target_fee_verified'])
        self.assertEqual(result['import_requirements']['powf']['symbol_version'], 'GLIBC_2.0')
        self.assertEqual(result['import_requirements']['__fixunsdfdi']['soname'], 'libgcc_s.so.1')

    def test_round_to_nearest_even_and_significand_carry(self):
        self.assertEqual(fee.round_binary(Fraction(9, 8), 3), 1)
        self.assertEqual(fee.round_binary(Fraction(11, 8), 3), Fraction(3, 2))
        self.assertEqual(fee.round_binary(Fraction(15, 8), 3), 2)
        self.assertEqual(fee.round_binary(0, 24), 0)

    def test_ideal_pow_reference_against_high_precision_independent_sqrt(self):
        # Decimal root is independent of the integer midpoint proof in the model.
        for level in (0, 1, 2, 16, 17, 35, 38, 218, 219, 7131, 7132, 65535):
            with self.subTest(level=level), localcontext() as context:
                context.prec = 100
                real = Decimal(level ** 5).sqrt()
                binary32 = struct.unpack('<f', struct.pack('<f', float(real)))[0]
                self.assertEqual(fee.ideal_powf_value(level), Fraction(binary32))

    def test_all_sample_taxes_independent_decimal_oracle(self):
        # These 1024 low-magnitude cases cannot straddle a binary64 store boundary.
        expected_bases = {16: 1024, 17: 1191, 35: 7247, 38: 8901}
        for level, base in expected_bases.items():
            for tax in range(256):
                with self.subTest(level=level, tax=tax), localcontext() as context:
                    context.prec = 100
                    f32 = struct.unpack('<f', struct.pack('<f', tax / 100))[0]
                    expected = int(Decimal(base) * Decimal(f32) + Decimal('0.5'))
                    case = fee.conditional_case(level, tax)
                    self.assertEqual(case['base_u32'], base)
                    self.assertEqual(case['fee_u32'], expected)
                    self.assertFalse(case['exact_target_fee_verified'])

    def test_tax_is_a_multiplier_and_is_after_base_truncation(self):
        self.assertEqual(fee.conditional_case(35, 100)['fee_u32'], 7247)
        self.assertEqual(fee.conditional_case(35, 255)['fee_u32'], 18480)
        self.assertEqual(fee.conditional_case(2, 70)['base_u32'], 5)
        self.assertEqual(fee.conditional_case(2, 70)['fee_u32'], 3)
        # Exact decimal ratio half-up would incorrectly say 4.
        self.assertEqual((5 * 70 + 50) // 100, 4)

    def test_x87_precision_sensitivity_is_exposed(self):
        self.assertEqual(fee.tax_model(50, 1, 64)['fee_u32'], 0)
        self.assertEqual(fee.tax_model(50, 1, 53)['fee_u32'], 0)
        self.assertEqual(fee.tax_model(50, 1, 24)['fee_u32'], 1)
        # Exactly-one branch bypasses the precision-sensitive conversion chain.
        for precision in (24, 53, 64):
            self.assertEqual(fee.tax_model(0xffffffff, 100, precision)['fee_u32'], 0xffffffff)

    def test_int64_truncate_then_low_u32(self):
        self.assertEqual(fee.base_from_pow_result(Fraction(17, 2))['base_u32'], 8)
        result = fee.base_from_pow_result(Fraction((1 << 33) + 3, 2))
        self.assertEqual(result, {'truncated_int64': 4294967297, 'base_u32': 1, 'base_wrapped': True})

    def test_raw_level_overflow_boundaries_do_not_imply_valid_levels(self):
        self.assertFalse(fee.conditional_case(7131, 100)['base_wrapped'])
        self.assertTrue(fee.conditional_case(7132, 100)['base_wrapped'])
        self.assertEqual(fee.conditional_case(7132, 100)['base_u32'], 677376)
        result = fee.conditional_case(65535, 255)
        self.assertEqual((result['tax_u64'], result['fee_u32']), (10845211650, 2255277058))
        self.assertTrue(result['tax_wrapped'])
        self.assertFalse(result['exact_target_fee_verified'])

    def test_client_and_server_base_can_differ_even_at_tax100(self):
        result = fee.conditional_case(219, 100, gold=709757)
        self.assertEqual(result['ideal_client_base_u32'], 709757)
        self.assertEqual(result['base_u32'], 709758)
        self.assertTrue(result['model_client_gold_gate'])
        self.assertFalse(result['model_server_gold_gate'])

    def test_gold_zero_and_gold_exact_fee_are_only_arithmetic_gates(self):
        for level in (16, 17, 35, 38):
            result = fee.conditional_case(level, 100, 0)
            self.assertFalse(result['model_client_gold_gate'])
            self.assertFalse(result['model_server_gold_gate'])
            self.assertTrue(fee.conditional_case(level, 100, result['fee_u32'])['model_server_gold_gate'])
            zero = fee.conditional_case(level, 0, 0)
            self.assertTrue(zero['model_server_gold_gate'])
            self.assertFalse(zero['model_client_gold_gate'])
            self.assertFalse(zero['exact_target_fee_verified'])

    def test_bad_types_and_out_of_domain_fail_closed_in_research_api(self):
        for bad in (True, False, -1, 65536, 1.0, '1', None):
            with self.subTest(level=bad), self.assertRaises(ValueError):
                fee.conditional_case(bad, 100)
        for bad in (True, -1, 256, 1.0, '100', None):
            with self.subTest(tax=bad), self.assertRaises(ValueError):
                fee.conditional_case(16, bad)
        for bad in (True, -1, 1 << 32, 0.0, None):
            with self.subTest(gold=bad), self.assertRaises(ValueError):
                fee.conditional_case(16, 100, bad)
        for bad in (True, -1, 1 << 63, float('inf'), float('nan'), '1024'):
            with self.subTest(post_pow=bad), self.assertRaises(ValueError):
                fee.base_from_pow_result(bad)

    def test_saved_classification_keeps_unverified_status(self):
        data = json.loads((fee.FIXTURE / 'conditional-results.json').read_text())
        self.assertFalse(data['evidence']['exact_target_fee_verified'])
        self.assertFalse(data['raw_level_classification']['valid_game_level_domain_proved'])
        self.assertEqual(data['raw_level_classification']['raw_levels'], 65536)
        self.assertEqual(data['sample_tax_classification'], fee.classify_sample_taxes())
        for case in data['cases']:
            self.assertEqual(case, fee.conditional_case(case['level'], case['tax_raw'], case['gold']))


if __name__ == '__main__':
    unittest.main()
