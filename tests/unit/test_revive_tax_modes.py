import json
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import research_revive_tax_modes as t
from research_pet_revive_fee import tax_model


class ReviveTaxModesTests(unittest.TestCase):
    def test_three_known_bases_all_tax_modes_match_independent_prior_model(self):
        for _, base in t.HYPOTHETICAL_BASES:
            for tax in range(256):
                self.assertEqual(t.possible_fees(base, tax),
                                 (tax_model(base, tax)['fee_u32'],), (base, tax))

    def test_archived_classification_is_reproducible(self):
        path = Path(__file__).resolve().parents[1] / 'fixtures/t335-revive-tax-modes/results.json'
        self.assertEqual(json.loads(path.read_text()), t.classify())

    def test_unknown_modes_can_change_real_tax_byte_results(self):
        # Reachable integer-base arithmetic, not a claim about actual powf(2).
        self.assertEqual(t.possible_fees(5, 70), (3, 4))
        self.assertEqual(t.possible_fees(50, 1), (0, 1))

    def test_tax100_is_identity_for_full_u32_boundary_in_every_mode(self):
        for base in (0, 1, 2**24 - 1, 2**24 + 1, 2**31, 2**32 - 1):
            self.assertEqual(t.possible_fees(base, 100), (base,))

    def test_conversion_preserves_actual_low_word_not_plain_truncation(self):
        # PC24 addition rounds 0xffffffff to 2**32. The archived libgcc
        # conversion retains low-word behavior; do not silently use int(D).
        self.assertEqual(t.tax_stage(0xffffffff, Fraction(0), 24, 'nearest'), 0)
        self.assertEqual(t.tax_stage(0xffffffff, Fraction(2), 24, 'nearest'), 0)
        self.assertEqual(t.tax_stage(0xffffffff, Fraction(2), 64, 'nearest'), 0xfffffffe)

    def test_multiplier_variants_include_directed_rounding(self):
        self.assertEqual(len(t.multiplier_variants(70)), 2)
        self.assertLess(min(t.multiplier_variants(70)), Fraction(7, 10))
        self.assertGreater(max(t.multiplier_variants(70)), Fraction(7, 10))
        self.assertEqual(t.multiplier_variants(100), (Fraction(1),))

    def test_invalid_types_and_domains_are_rejected(self):
        for base, tax in ((True, 100), (-1, 100), (2**32, 100), (1, True),
                          (1, -1), (1, 256), (1, 1.0)):
            with self.assertRaises(ValueError):
                t.possible_fees(base, tax)
        for p, mode in ((True, 'up'), (32, 'nearest'), (64, 'bogus')):
            with self.assertRaises(ValueError):
                t.multiplier(1, p, mode)
        with self.assertRaises(ValueError):
            t.tax_stage(1, Fraction(1, 3), 64, 'nearest')

    def test_reports_do_not_promote_assumed_bases_to_actual_quotes(self):
        report = t.classify()
        for flag in ('library_executed', 'exact_target_fee_verified',
                     'fpu_state_known', 'runtime_symbol_binding_proved',
                     'powf_correct_rounding_assumed', 'raw_level_domain_proved'):
            self.assertIs(report[flag], False)
        for row in report['rows']:
            self.assertFalse(row['powf_interval_proved'])
            self.assertEqual(row['mode_dependent_tax_bytes'], [])


if __name__ == '__main__':
    unittest.main()
