import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools'))
from gateway.pet_synthesis_price import PRICE_PROFILE, quote
from research_revive_tax_modes import possible_fees


class SynthesisPriceTests(unittest.TestCase):
    def test_level_sums_against_original_tax_model(self):
        # Reuse the original instruction model, including x87 mode variants.
        for main, sub, base in ((17, 16, 3300), (1, 1, 200),
                                (38, 35, 7300), (65535, 65535, 13107000)):
            self.assertEqual(possible_fees(base, 100), (base,))
            self.assertEqual(quote(main, sub, 100),
                             {'fee': base, 'price_profile': PRICE_PROFILE})

    def test_unsupported_prices_do_not_fall_back_to_approximation(self):
        for tax in (0, 1, 99, 101, 255):
            self.assertIsNone(quote(17, 16, tax))
        self.assertIsNone(quote(0, 16, 100))
        self.assertIsNone(quote(17, 0, 100))

    def test_wire_domains_and_mutable_quote_are_not_trusted(self):
        for field in range(3):
            for value in (True, None, '16', 16.0, -1, 65536):
                args = [17, 16, 100]
                args[field] = value
                with self.assertRaises(ValueError):
                    quote(*args)
        with self.assertRaises(ValueError):
            quote(17, 16, 256)
        result = quote(17, 16, 100)
        result['fee'] = 0
        self.assertEqual(quote(17, 16, 100)['fee'], 3300)


if __name__ == '__main__':
    unittest.main()
