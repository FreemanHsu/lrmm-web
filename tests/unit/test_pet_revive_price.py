import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))

from gateway.pet_revive_price import PRICE_PROFILE, quote
from research_revive_tax_modes import possible_fees


class PetRevivePriceTests(unittest.TestCase):
    def test_all_supported_prices_match_frozen_table_and_exact_mode_model(self):
        raw = (ROOT / 'tests/fixtures/t335-revive-tax-modes/results.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '58c637e5969037e3616f11ac962b4dd6a3b6310618b97dedd70d0944db804178')
        rows = json.loads(raw)['rows']
        self.assertEqual([r['historical_level_context_only'] for r in rows], [16, 35, 38])
        for row in rows:
            level = row['historical_level_context_only']
            base = row['hypothetical_known_base_u32']
            self.assertEqual(row['mode_dependent_tax_bytes'], [])
            for tax in range(256):
                result = quote(level, tax)
                self.assertEqual([result['fee']], row['candidate_fees_by_tax'][tax])
                self.assertEqual((result['fee'],), possible_fees(base, tax))
                self.assertEqual(result['price_profile'], PRICE_PROFILE)

    def test_zero_tax_and_identity_tax(self):
        for level, base in ((16, 1024), (35, 7247), (38, 8901)):
            self.assertEqual(quote(level, 0)['fee'], 0)
            self.assertEqual(quote(level, 100)['fee'], base)

    def test_tax_byte_edges_and_adjacent_tax_values(self):
        for level, fees in ((16, (10, 1014, 1034, 2611)),
                            (35, (72, 7175, 7319, 18480)),
                            (38, (89, 8812, 8990, 22698))):
            self.assertEqual(tuple(quote(level, tax)['fee'] for tax in (1, 99, 101, 255)),
                             fees)

    def test_other_wire_levels_are_unsupported_without_extrapolation(self):
        for level in (0, 1, 9, 15, 17, 34, 36, 37, 39, 219, 7132, 65535):
            for tax in (0, 100, 255):
                self.assertIsNone(quote(level, tax))

    def test_invalid_types_and_wire_domains_raise(self):
        class IntSubclass(int):
            pass
        bad_levels = (True, False, 16.0, '16', None, [], {}, IntSubclass(16), -1, 65536)
        bad_taxes = (True, False, 100.0, '100', None, [], {}, IntSubclass(100), -1, 256)
        for level in bad_levels:
            with self.subTest(level=repr(level)), self.assertRaises(ValueError):
                quote(level, 100)
        for tax in bad_taxes:
            for level in (16, 17):
                with self.subTest(tax=repr(tax), level=level), self.assertRaises(ValueError):
                    quote(level, tax)

    def test_result_has_exact_contract_and_cannot_modify_future_quote(self):
        result = quote(16, 100)
        self.assertEqual(result, {'fee': 1024,
                                 'price_profile': 't343-original-libm-levels-16-35-38-tax-u8-v1'})
        result['fee'] = -1
        result['price_profile'] = 'changed'
        self.assertEqual(quote(16, 100), {'fee': 1024, 'price_profile': PRICE_PROFILE})


if __name__ == '__main__':
    unittest.main()
