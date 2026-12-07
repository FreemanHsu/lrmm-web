"""Offline synthetic packets shaped from T459/T460; no account or network."""
import _paths
import struct
import unittest

from storage import (storage_event, storage_item_request, storage_list_request,
                     storage_purchase_request, storage_quote_request)


ITEM = struct.pack('<HHBBIBB', 3704, 7, 2, 3, 0x78563412, 4, 5)
PET = bytes((1, 19)) + bytes(range(2, 120))


def pet_row(slot=59, name=b'Pet'):
    return (struct.pack('<BH', slot, 543) + name + b'\0'
            + struct.pack('<HBBBHB', 130, 1, 0xfe, 0xff, 0xabcd, 2))


def catalog(pets=(), items=(), pet_capacity=20, item_capacity=20, unowned=0, gold=0):
    return (bytes((0xf8, 9, unowned, pet_capacity, len(pets))) + b''.join(pets)
            + bytes((item_capacity, len(items)))
            + b''.join(struct.pack('<BHH', *row) for row in items)
            + struct.pack('<I', gold))


def valid_packets():
    yield catalog()
    yield catalog([pet_row()], [(59, 3704, 7)], gold=0xffffffff)
    for state in range(6):
        yield bytes((0xf8, 2, state)) + struct.pack('<I', 2500000)
    yield bytes((0xf8, 3, 1, 0, 60))
    for mode in (2, 3):
        yield bytes((0xf8, 3, mode))
    for action, record in ((5, ITEM), (7, PET)):
        for mode in (1, 8):
            yield bytes((0xf8, action, mode, 59)) + record
        for mode in ((0, 7) if action == 5 else (0,)):
            yield bytes((0xf8, action, mode, 59))
        for mode in ((2, 3, 4, 5, 9, 10, 11) if action == 5 else (2, 3, 4, 5, 6)):
            yield bytes((0xf8, action, mode))
    yield b'\xf8\x0c'


class StorageRequests(unittest.TestCase):
    def test_exact_requests_and_legal_endpoints(self):
        for npc in (0, 63):
            self.assertEqual(storage_list_request(npc), bytes((0xf7, npc, 8)))
            self.assertEqual(storage_quote_request(npc), bytes((0xf7, npc, 1, 0)))
            self.assertEqual(storage_purchase_request(npc), bytes((0xf7, npc, 1, 1)))
            for action in (1, 2, 3):
                for slot in (0, 79 if action == 1 else 59):
                    for count in (1, 65535):
                        self.assertEqual(storage_item_request(npc, action, slot, count),
                                         bytes((0xf7, npc, 4, action, slot)) + count.to_bytes(2, 'little'))
        self.assertEqual(storage_item_request(3, 2, 4, 0x1234), bytes.fromhex('f7030402043412'))

    def test_request_domains_reject_bool_and_coercion(self):
        bad_types = (True, False, 1.0, '1', None, b'1')
        for function in (storage_list_request, storage_quote_request, storage_purchase_request):
            for npc in (*bad_types, -1, 64, 255):
                with self.subTest(function=function.__name__, npc=npc), self.assertRaises(ValueError):
                    function(npc)
        for index, invalid in enumerate(((*bad_types, -1, 64), (*bad_types, -1, 0, 4, 6, 10),
                                         (*bad_types, -1, 80), (*bad_types, -1, 0, 65536))):
            for value in invalid:
                args = [0, 1, 0, 1]
                args[index] = value
                with self.subTest(args=args), self.assertRaises(ValueError):
                    storage_item_request(*args)
        for action in (2, 3):
            with self.assertRaises(ValueError):
                storage_item_request(0, action, 60, 1)


class StorageEvents(unittest.TestCase):
    def test_catalog_is_summary_and_gold_is_unsigned(self):
        event = storage_event(catalog([pet_row(name='宠物'.encode('gb18030'))],
                                      [(59, 3704, 7)], gold=0xffffffff))
        self.assertEqual(event['items'], {'59': {'slot': 59, 'item': 3704, 'count': 7}})
        self.assertEqual(event['stored_gold'], 4294967295)
        pet = event['pets']['59']
        self.assertEqual((pet['slot'], pet['resource'], pet['name'], pet['level']), (59, 543, '宠物', 130))
        self.assertEqual((pet['sex'], pet['raw52'], pet['raw53'], pet['raw54'], pet['variant']),
                         (1, 254, 255, 0xabcd, 2))
        self.assertTrue(pet['name_text_valid'])
        self.assertEqual(pet['name_hex'], '宠物'.encode('gb18030').hex())
        self.assertNotIn('record_hex', pet)
        detail = storage_event(b'\xf8\x05\x08\x3b' + ITEM)
        self.assertEqual(detail['item']['duration'], 0x78563412)
        self.assertEqual(set(event['items']['59']), {'slot', 'item', 'count'})

    def test_catalog_physical_slots_are_independent_of_capacity(self):
        event = storage_event(catalog([pet_row()], [(59, 65535, 65535)], 0, 0, 1))
        self.assertEqual((event['unowned'], event['pet_capacity'], event['item_capacity']), (1, 0, 0))
        full = storage_event(catalog([pet_row(i) for i in range(60)],
                                     [(i, 3704, 1) for i in range(60)], 60, 60))
        self.assertEqual((len(full['pets']), len(full['items'])), (60, 60))
        self.assertEqual(storage_event(catalog(unowned=1))['items'], {})

    def test_name_bound_and_lossless_invalid_text(self):
        for name in (b'', b'a' * 24, '宠物'.encode('gb18030')):
            pet = storage_event(catalog([pet_row(name=name)]))['pets']['59']
            self.assertTrue(pet['name_text_valid'])
            self.assertEqual(pet['name_hex'], name.hex())
        pet = storage_event(catalog([pet_row(name=b'\xff')]))['pets']['59']
        self.assertIsNone(pet['name'])
        self.assertEqual(pet['name_hex'], 'ff')
        self.assertFalse(pet['name_text_valid'])
        for name in (b'a' * 25, b'a' * 128):
            with self.assertRaises(ValueError):
                storage_event(catalog([pet_row(name=name)]))

    def test_catalog_invalid_counts_slots_duplicates_flags_and_capacities(self):
        cases = [catalog(unowned=2), catalog(pet_capacity=61), catalog(item_capacity=61),
                 catalog([pet_row(60)]), catalog(items=[(60, 3704, 1)]),
                 catalog([pet_row(0), pet_row(0)]), catalog(items=[(0, 1, 1), (0, 2, 1)]),
                 catalog([pet_row(0)] * 61), catalog(items=[(0, 1, 1)] * 61),
                 catalog(items=[(0, 0, 1)]), catalog(items=[(0, 3704, 0)])]
        for body in cases:
            with self.subTest(body=body.hex()), self.assertRaises(ValueError):
                storage_event(body)

    def test_item_full_records_remove_and_raw_refusals(self):
        expected = {'slot': 59, 'item': 3704, 'count': 7, 'option': 2, 'option_level': 3,
                    'duration': 0x78563412, 'synergy': 4, 'synergy_level': 5}
        for mode, kind in ((1, 'item_update'), (8, 'item_detail')):
            self.assertEqual(storage_event(bytes((0xf8, 5, mode, 59)) + ITEM),
                             {'kind': kind, 'action': 5, 'mode': mode, 'slot': 59, 'item': expected})
        for mode in (0, 7):
            self.assertEqual(storage_event(bytes((0xf8, 5, mode, 0))),
                             {'kind': 'item_remove', 'action': 5, 'mode': mode, 'slot': 0})
        for mode in (2, 3, 4, 5, 9, 10, 11):
            self.assertEqual(storage_event(bytes((0xf8, 5, mode))),
                             {'kind': 'item_refusal', 'action': 5, 'mode': mode, 'raw_result': mode})
        for mode in (1, 8):
            for record in (b'\0\0' + ITEM[2:], ITEM[:2] + b'\0\0' + ITEM[4:]):
                with self.assertRaises(ValueError):
                    storage_event(bytes((0xf8, 5, mode, 0)) + record)

    def test_pet_record_remains_opaque_and_outer_slot_is_independent(self):
        for mode, kind in ((1, 'pet_update'), (8, 'pet_detail')):
            self.assertEqual(storage_event(bytes((0xf8, 7, mode, 59)) + PET),
                             {'kind': kind, 'action': 7, 'mode': mode, 'slot': 59, 'record_hex': PET.hex()})
        self.assertEqual(storage_event(b'\xf8\x07\x00\0'),
                         {'kind': 'pet_remove', 'action': 7, 'mode': 0, 'slot': 0})
        for mode in (2, 3, 4, 5, 6):
            self.assertEqual(storage_event(bytes((0xf8, 7, mode))),
                             {'kind': 'pet_refusal', 'action': 7, 'mode': mode, 'raw_result': mode})

    def test_quote_purchase_and_close(self):
        self.assertEqual(storage_event(b'\xf8\x02\0\xff\xff\xff\xff'),
                         {'kind': 'quote', 'action': 2, 'current_state': 0, 'price': 4294967295})
        self.assertEqual(storage_event(b'\xf8\x03\x01\0\0'),
                         {'kind': 'purchase', 'action': 3, 'mode': 1, 'raw_result': 1,
                          'pet_capacity': 0, 'item_capacity': 0})
        for mode in (2, 3):
            self.assertEqual(storage_event(bytes((0xf8, 3, mode))),
                             {'kind': 'purchase', 'action': 3, 'mode': mode, 'raw_result': mode})
        self.assertEqual(storage_event(b'\xf8\x0c'), {'kind': 'closed', 'action': 12})

    def test_all_variants_reject_every_truncation_and_extra_tail(self):
        for body in valid_packets():
            with self.subTest(body=body.hex()):
                self.assertEqual(storage_event(bytearray(body)), storage_event(body))
                for end in range(len(body)):
                    with self.subTest(end=end), self.assertRaises(ValueError):
                        storage_event(body[:end])
                for tail in (b'\0', b'\xff' * 12):
                    with self.assertRaises(ValueError):
                        storage_event(body + tail)

    def test_unknown_modes_opcodes_and_invalid_domains_fail_closed(self):
        for action, known in ((3, {1, 2, 3}), (5, {0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11}),
                              (7, {0, 1, 2, 3, 4, 5, 6, 8})):
            for mode in set(range(256)) - known:
                with self.assertRaises(ValueError):
                    storage_event(bytes((0xf8, action, mode)))
        for action in set(range(256)) - {2, 3, 5, 7, 9, 12}:
            with self.assertRaises(ValueError):
                storage_event(bytes((0xf8, action)))
        for body in (None, True, [], 'f80c', b'\xf7\x0c', b'\xf8\x02\x06' + bytes(4),
                     b'\xf8\x03\x01\x3d\0', b'\xf8\x03\x01\0\x3d'):
            with self.assertRaises(ValueError):
                storage_event(body)
        for action, mode, tail in ((5, 0, b''), (5, 7, b''), (5, 1, ITEM), (5, 8, ITEM),
                                   (7, 0, b''), (7, 1, PET), (7, 8, PET)):
            with self.assertRaises(ValueError):
                storage_event(bytes((0xf8, action, mode, 60)) + tail)


if __name__ == '__main__':
    unittest.main()
