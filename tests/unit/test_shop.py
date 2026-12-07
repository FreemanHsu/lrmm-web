"""Synthetic, independent 9B/9C/9D/BE vectors; no game or purchase traffic."""
import _paths
import unittest

from shop import buy_request, buy_one_request, gold_update, shop_catalog, shop_catalog_request


CATALOG = bytes.fromhex(
    '9c17006403'
    '02780e000088130000'
    'ff78563412efcdab89'
    '00780e000000000000')
EXPECTED = {
    'npc': 23, 'mode': 0, 'tax_ratio': 100,
    'items': [
        {'slot': 0, 'kind': 2, 'resource': 3704, 'base_price': 5000},
        {'slot': 1, 'kind': 255, 'resource': 0x12345678, 'base_price': 0x89abcdef},
        {'slot': 2, 'kind': 0, 'resource': 3704, 'base_price': 0},
    ],
}


class ShopCatalogTests(unittest.TestCase):
    def test_literal_catalog_raw_unsigned_fields_and_wire_order(self):
        self.assertEqual(shop_catalog(CATALOG), EXPECTED)

    def test_empty_catalog_and_npc_tax_boundaries(self):
        for packet, npc, tax in (
                ('9c00000000', 0, 0), ('9c3f00ff00', 63, 255),
                ('9c01000100', 1, 1), ('9c3e006400', 62, 100)):
            with self.subTest(packet=packet):
                self.assertEqual(shop_catalog(bytes.fromhex(packet)),
                                 {'npc': npc, 'mode': 0, 'tax_ratio': tax, 'items': []})

    def test_one_hundred_rows_slots_are_positions_not_resources(self):
        # Reverse resource order and repeated prices cannot determine slots.
        rows = [bytes((slot,)) + (1000 - slot).to_bytes(4, 'little') + b'\xff' * 4
                for slot in range(100)]
        result = shop_catalog(bytes.fromhex('9c3f00ff64') + b''.join(rows))
        self.assertEqual(result, {'npc': 63, 'mode': 0, 'tax_ratio': 255, 'items': [
            {'slot': slot, 'kind': slot, 'resource': 1000 - slot,
             'base_price': 4294967295} for slot in range(100)]})

    def test_arbitrary_binary_fields_are_not_text_or_currency(self):
        for kind in range(256):
            result = shop_catalog(bytes.fromhex('9c0000ff01') + bytes((kind,))
                                  + bytes.fromhex('ffffffff00000080'))
            self.assertEqual(result['items'], [{'slot': 0, 'kind': kind,
                'resource': 4294967295, 'base_price': 2147483648}])
        self.assertEqual(shop_catalog(bytes.fromhex('9c00000001000000000000000000')),
                         {'npc': 0, 'mode': 0, 'tax_ratio': 0, 'items': [
                             {'slot': 0, 'kind': 0, 'resource': 0, 'base_price': 0}]})

    def test_every_invalid_npc_and_nonzero_mode_rejected(self):
        for npc in range(64, 256):
            with self.subTest(npc=npc), self.assertRaises(ValueError):
                shop_catalog(bytes((0x9c, npc, 0, 100, 0)))
        for mode in range(1, 256):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                shop_catalog(bytes((0x9c, 0, mode, 100, 0)))

    def test_count_mismatch_and_oversized_complete_catalog_rejected(self):
        for count in (0, 1, 2, 4, 99, 100, 101, 255):
            with self.subTest(count=count), self.assertRaises(ValueError):
                shop_catalog(CATALOG[:4] + bytes((count,)) + CATALOG[5:])
        for count in (101, 255):
            with self.subTest(full_count=count), self.assertRaises(ValueError):
                shop_catalog(bytes((0x9c, 0, 0, 100, count)) + b'\0' * (count * 9))

    def test_bytearray_and_returned_rows_have_no_shared_mutable_state(self):
        mutable = bytearray(CATALOG)
        result = shop_catalog(mutable)
        self.assertEqual(mutable, CATALOG)
        mutable[:] = b'\xff' * len(mutable)
        self.assertEqual(result, EXPECTED)
        result['items'][0]['resource'] = 0
        result['items'].append({})
        self.assertEqual(shop_catalog(CATALOG), EXPECTED)


class GoldUpdateTests(unittest.TestCase):
    def test_literal_unsigned_little_endian_absolute_balances(self):
        for packet, balance in (
                ('be00000000', 0), ('be01000000', 1), ('beff000000', 255),
                ('be00010000', 256), ('be78563412', 0x12345678),
                ('beffffff7f', 2147483647), ('be00000080', 2147483648),
                ('beffffffff', 4294967295)):
            with self.subTest(packet=packet):
                self.assertEqual(gold_update(bytes.fromhex(packet)), balance)
        # Repeated, falling and zero values are absolute observations, not ACKs.
        self.assertEqual([gold_update(bytes.fromhex(value)) for value in
                          ('be64000000', 'be64000000', 'be01000000', 'be00000000')],
                         [100, 100, 1, 0])

    def test_bytearray_not_mutated_or_retained(self):
        mutable = bytearray.fromhex('be78563412')
        result = gold_update(mutable)
        self.assertEqual(mutable.hex(), 'be78563412')
        mutable[:] = b'\0' * 5
        self.assertEqual(result, 0x12345678)


class ReplyValidationTests(unittest.TestCase):
    def test_every_truncation_and_trailing_data_rejected(self):
        for parse, packet in ((shop_catalog, CATALOG),
                              (shop_catalog, bytes.fromhex('9c00006400')),
                              (gold_update, bytes.fromhex('be78563412'))):
            for bad in ([packet[:n] for n in range(len(packet))]
                        + [packet + b'\0', packet + b'\xff' * 9, packet * 2]):
                with self.subTest(parser=parse.__name__, length=len(bad)), self.assertRaises(ValueError):
                    parse(bad)

    def test_all_wrong_opcodes_rejected(self):
        for parse, packet in ((shop_catalog, CATALOG),
                              (gold_update, bytes.fromhex('be78563412'))):
            for opcode in range(256):
                if opcode != packet[0]:
                    with self.subTest(parser=parse.__name__, opcode=opcode), self.assertRaises(ValueError):
                        parse(bytes((opcode,)) + packet[1:])

    def test_nonbinary_sources_not_coerced(self):
        for parse, packet in ((shop_catalog, CATALOG),
                              (gold_update, bytes.fromhex('be78563412'))):
            for bad in (None, True, False, 5, 5.0, '', packet.hex(), list(packet),
                        tuple(packet), memoryview(packet), {}, iter(packet)):
                with self.subTest(parser=parse.__name__, input_type=type(bad).__name__), self.assertRaises(ValueError):
                    parse(bad)


class ShopRequestTests(unittest.TestCase):
    def test_literal_catalog_requests_fixed_mode(self):
        for npc, packet in ((0, '9b0000'), (1, '9b0100'), (23, '9b1700'), (63, '9b3f00')):
            with self.subTest(npc=npc):
                result = shop_catalog_request(npc)
                self.assertIs(type(result), bytes)
                self.assertEqual(result, bytes.fromhex(packet))

    def test_literal_single_line_single_quantity_purchase(self):
        for args, packet in (
                ((0, 0, 0), '9d000001000100'),
                ((23, 100, 1), '9d176401010100'),
                ((63, 255, 99), '9d3fff01630100')):
            with self.subTest(args=args):
                result = buy_one_request(*args)
                self.assertIs(type(result), bytes)
                self.assertEqual(result, bytes.fromhex(packet))

    def test_general_single_row_quantity_vectors_and_legacy_equivalence(self):
        for quantity, expected in ((1, '0100'), (256, '0001'), (65535, 'ffff')):
            self.assertEqual(buy_request(23, 100, 99, quantity),
                             bytes.fromhex('9d17640163' + expected))
        self.assertEqual(buy_request(23, 100, 99, 1), buy_one_request(23, 100, 99))

    def test_general_request_rejects_invalid_quantity_and_other_fields(self):
        class Number(int):
            pass
        for index, maximum in enumerate((63, 255, 99, 65535)):
            invalid = (-1, maximum + 1, True, False, 1.0, '1', None, Number(1))
            if index == 3:
                invalid += (0,)
            for value in invalid:
                args = [23, 100, 0, 4]
                args[index] = value
                with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                    buy_request(*args)

    def test_request_tuple_uses_current_catalog_identity_tax_and_row(self):
        catalog = shop_catalog(CATALOG)
        row = catalog['items'][2]
        self.assertEqual(buy_one_request(catalog['npc'], catalog['tax_ratio'], row['slot']),
                         bytes.fromhex('9d176401020100'))
        # Repeated resource3704 is still the distinct third catalog row.
        with self.assertRaises(ValueError):
            buy_one_request(catalog['npc'], catalog['tax_ratio'], row['resource'])

    def test_every_argument_requires_builtin_int_not_bool_or_coercion(self):
        class IntSubclass(int):
            pass
        for bad in (True, False, 0.0, 1.0, '0', None, b'\0', [], {}, (0,), IntSubclass(1)):
            with self.subTest(field='catalog_npc', input_type=type(bad).__name__), self.assertRaises(ValueError):
                shop_catalog_request(bad)
            for index in range(3):
                args = [0, 100, 0]
                args[index] = bad
                with self.subTest(field=index, input_type=type(bad).__name__), self.assertRaises(ValueError):
                    buy_one_request(*args)

    def test_out_of_range_fields_rejected_instead_of_wrapped(self):
        for npc in (-1, 64, 90, 255, 256, 2 ** 64):
            with self.subTest(npc=npc), self.assertRaises(ValueError):
                shop_catalog_request(npc)
        for index, maximum in enumerate((63, 255, 99)):
            for bad in (-1, maximum + 1, 65535, 2 ** 64):
                args = [0, 100, 0]
                args[index] = bad
                with self.subTest(field=index, bad=bad), self.assertRaises(ValueError):
                    buy_one_request(*args)


if __name__ == '__main__':
    unittest.main()
