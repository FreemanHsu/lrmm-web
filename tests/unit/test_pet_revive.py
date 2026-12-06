"""Synthetic T222 wire vectors; no service, fee or game acceptance claims."""
import _paths
import unittest

from pet_revive import (parse_revive_service, revive_one_request,
                        revive_open_request)
from shop import shop_catalog, shop_catalog_request


class PetReviveRequestTests(unittest.TestCase):
    def test_literal_open_bytes_and_fixed_mode(self):
        for npc, literal in ((0, '9b0000'), (23, '9b1700'), (63, '9b3f00')):
            with self.subTest(npc=npc):
                result = revive_open_request(npc)
                self.assertIs(type(result), bytes)
                self.assertEqual(result, bytes.fromhex(literal))

    def test_literal_single_pet_bytes_and_field_order(self):
        for args, literal in (((0, 0, 0), '9f000000'),
                              ((23, 100, 7), '9f176407'),
                              ((1, 255, 19), '9f01ff13'),
                              ((63, 255, 19), '9f3fff13')):
            with self.subTest(args=args):
                result = revive_one_request(*args)
                self.assertIs(type(result), bytes)
                self.assertEqual(result, bytes.fromhex(literal))

    def test_all_valid_npc_and_pocket_indices(self):
        for npc in range(64):
            self.assertEqual(revive_open_request(npc), bytes((0x9b, npc, 0)))
            for pocket in range(20):
                self.assertEqual(revive_one_request(npc, 100, pocket),
                                 bytes((0x9f, npc, 100, pocket)))

    def test_all_tax_bytes_preserved_without_normalization(self):
        for tax in range(256):
            self.assertEqual(revive_one_request(23, tax, 7),
                             bytes((0x9f, 23, tax, 7)))

    def test_each_argument_requires_builtin_int(self):
        class IntSubclass(int):
            pass

        for bad in (True, False, None, 0.0, 1.0, float('nan'), float('inf'),
                    '0', b'\0', [], {}, (0,), IntSubclass(1)):
            with self.subTest(field='open_npc', value=bad), self.assertRaises(ValueError):
                revive_open_request(bad)
            for index in range(3):
                args = [23, 100, 7]
                args[index] = bad
                with self.subTest(field=index, value=bad), self.assertRaises(ValueError):
                    revive_one_request(*args)

    def test_out_of_range_fields_never_wrap(self):
        for npc in (-1, 64, 255, 256, 383, 1 << 64):
            with self.subTest(npc=npc), self.assertRaises(ValueError):
                revive_open_request(npc)
        for index, maximum in enumerate((63, 255, 19)):
            for bad in (-1, maximum + 1, 256, 65535, 1 << 64):
                args = [23, 100, 7]
                args[index] = bad
                with self.subTest(field=index, value=bad), self.assertRaises(ValueError):
                    revive_one_request(*args)

    def test_no_variable_mode_quantity_or_independent_tax_version(self):
        with self.assertRaises(TypeError):
            revive_open_request(23, 1)
        with self.assertRaises(TypeError):
            revive_one_request(23, 100, 7, 2)
        with self.assertRaises(TypeError):
            revive_one_request(23, 100, 7, tax_version=1)


class PetReviveServiceTests(unittest.TestCase):
    def test_literal_reply_and_unsigned_boundaries(self):
        for literal, npc, tax in (('9c000000', 0, 0), ('9c170064', 23, 100),
                                  ('9c010001', 1, 1), ('9c3f00ff', 63, 255)):
            with self.subTest(literal=literal):
                self.assertEqual(parse_revive_service(bytes.fromhex(literal)),
                                 {'npc': npc, 'mode': 0, 'tax_ratio_raw': tax})

    def test_every_valid_npc_and_raw_tax(self):
        for npc in range(64):
            for tax in range(256):
                self.assertEqual(parse_revive_service(bytes((0x9c, npc, 0, tax))),
                                 {'npc': npc, 'mode': 0, 'tax_ratio_raw': tax})

    def test_reply_tax_is_the_single_echoed_submission_byte(self):
        reply = parse_revive_service(bytes.fromhex('9c17007d'))
        self.assertEqual(revive_one_request(reply['npc'], reply['tax_ratio_raw'], 7),
                         bytes.fromhex('9f177d07'))

    def test_every_invalid_npc_rejected(self):
        for npc in range(64, 256):
            with self.subTest(npc=npc), self.assertRaises(ValueError):
                parse_revive_service(bytes((0x9c, npc, 0, 100)))

    def test_every_nonzero_mode_rejected(self):
        # Other type4 modes and ordinary-shop modes are outside this profile.
        for mode in range(1, 256):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                parse_revive_service(bytes((0x9c, 23, mode, 100)))

    def test_every_wrong_opcode_rejected(self):
        for opcode in range(256):
            if opcode != 0x9c:
                with self.subTest(opcode=opcode), self.assertRaises(ValueError):
                    parse_revive_service(bytes((opcode, 23, 0, 100)))

    def test_every_truncation_and_trailing_data_rejected(self):
        packet = bytes.fromhex('9c170064')
        for bad in ([packet[:length] for length in range(4)]
                    + [packet + b'\0', packet + b'\xff' * 9, packet * 2]):
            with self.subTest(packet=bad.hex()), self.assertRaises(ValueError):
                parse_revive_service(bad)

    def test_nonbinary_values_are_not_coerced(self):
        packet = bytes.fromhex('9c170064')
        for bad in (None, True, False, 4, 4.0, '', packet.hex(), list(packet),
                    tuple(packet), {}, memoryview(packet), iter(packet)):
            with self.subTest(input_type=type(bad).__name__), self.assertRaises(ValueError):
                parse_revive_service(bad)

    def test_bytearray_input_and_results_are_independent(self):
        packet = bytes.fromhex('9c170064')
        mutable = bytearray(packet)
        first = parse_revive_service(mutable)
        second = parse_revive_service(mutable)
        self.assertEqual(mutable, packet)
        mutable[:] = b'\xff' * 4
        self.assertEqual(first, {'npc': 23, 'mode': 0, 'tax_ratio_raw': 100})
        first['tax_ratio_raw'] = 0
        self.assertEqual(second, parse_revive_service(packet))

    def test_ordinary_catalogs_and_revive_replies_are_not_interchangeable(self):
        # The shared mode0 request itself provides no proof of service type.
        self.assertEqual(revive_open_request(23), shop_catalog_request(23))
        for literal in ('9c17006400', '9c17006401022603000064000000'):
            catalog = bytes.fromhex(literal)
            self.assertEqual(shop_catalog(catalog)['tax_ratio'], 100)
            with self.subTest(catalog=literal), self.assertRaises(ValueError):
                parse_revive_service(catalog)
        reply = bytes.fromhex('9c170064')
        self.assertEqual(parse_revive_service(reply)['tax_ratio_raw'], 100)
        with self.assertRaises(ValueError):
            shop_catalog(reply)


if __name__ == '__main__':
    unittest.main()
