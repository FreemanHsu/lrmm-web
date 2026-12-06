"""Offline equipment codec tests: historical 68 plus explicitly synthetic deltas."""
import _paths
import hashlib
import json
import struct
import unittest

from equipment import equip_request, equipment_event, unequip_request
from gameplay import inventory_delta, inventory_entry


FIELDS = ('item', 'count', 'option', 'option_level', 'duration',
          'synergy', 'synergy_level')
ITEM = dict(zip(FIELDS, (0x1234, 0x5678, 0x9a, 0xbc, 0xdef01234, 0x56, 0x78)))


def record(item):
    return struct.pack('<HHBBIBB', *(item[field] for field in FIELDS))


def equip_frame(actor=22, slot=1, item=None, appearance=0x2345):
    return struct.pack('<BHB', 0x8a, actor, slot) + record(
        ITEM if item is None else item) + struct.pack('<H', appearance)


def unequip_frame(actor=22, slot=1, reason=0, appearance=0x2345):
    return struct.pack('<BHHBB', 0x8b, actor, appearance, slot, reason)


class EquipmentRequestTests(unittest.TestCase):
    def test_exact_bytes_and_wire_boundaries(self):
        self.assertEqual(equip_request(0, 0), bytes.fromhex('880000'))
        self.assertEqual(equip_request(79, 14), bytes.fromhex('884f0e'))
        self.assertEqual(equip_request(5, 1), bytes.fromhex('880501'))
        self.assertEqual(unequip_request(0), bytes.fromhex('8900'))
        self.assertEqual(unequip_request(14), bytes.fromhex('890e'))

    def test_structure_preserves_ordinary_and_special_slots(self):
        # Slot 0 and special 11..14 are wire values, not usable UI choices.
        for slot in range(15):
            with self.subTest(slot=slot):
                self.assertEqual(equip_request(79, slot), bytes((0x88, 79, slot)))
                self.assertEqual(unequip_request(slot), bytes((0x89, slot)))

    def test_pocket_type_and_range_rejected_without_coercion(self):
        for invalid in (-1, 80, 255, 256, True, False, 1.0, '1', None, [], {}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                equip_request(invalid, 1)

    def test_equipment_type_and_range_rejected_without_coercion(self):
        for invalid in (-1, 15, 255, 256, True, False, 1.0, '1', None, [], {}):
            for encode in (lambda value: equip_request(0, value), unequip_request):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    encode(invalid)

    def test_unequip_has_no_pocket_destination_argument(self):
        with self.assertRaises(TypeError):
            unequip_request(1, 79)


class EquipmentEventTests(unittest.TestCase):
    def test_literal_8a_record_and_appearance_offsets(self):
        body = bytes.fromhex('8a23e10e341278569abc3412f0de5678cdab')
        self.assertEqual(equipment_event(body), {
            'opcode': 0x8a, 'actor': 0xe123, 'slot': 14,
            'item': {'slot': 14, **ITEM}, 'appearance': 0xabcd, 'reason': None,
        })

    def test_literal_8b_offsets_and_expiration_reason(self):
        body = bytes.fromhex('8b23e1cdab0e02')
        self.assertEqual(equipment_event(body), {
            'opcode': 0x8b, 'actor': 0xe123, 'slot': 14,
            'item': None, 'appearance': 0xabcd, 'reason': 2,
        })

    def test_actor_is_full_u16_and_other_actor_stays_distinct(self):
        # 0xe123 must not become id 0x123 or be split into a kind/id pair.
        for actor in (0, 22, 23, 0x1fff, 0x2000, 0x6123, 0xe123, 0xffff):
            for frame in (equip_frame(actor=actor), unequip_frame(actor=actor)):
                with self.subTest(actor=actor, opcode=frame[0]):
                    event = equipment_event(frame)
                    self.assertEqual(event['actor'], actor)
                    self.assertNotIn('kind', event)
                    self.assertNotIn('key', event)

    def test_all_wire_slots_and_appearance_boundaries(self):
        for slot in range(15):
            for appearance in (0, 0xffff):
                for frame in (equip_frame(slot=slot, appearance=appearance),
                              unequip_frame(slot=slot, appearance=appearance)):
                    with self.subTest(slot=slot, appearance=appearance, opcode=frame[0]):
                        event = equipment_event(frame)
                        self.assertEqual((event['slot'], event['appearance']),
                                         (slot, appearance))

    def test_reason_is_preserved_without_inventing_success_or_rejection(self):
        for reason in range(256):
            with self.subTest(reason=reason):
                event = equipment_event(unequip_frame(reason=reason))
                self.assertEqual(event['reason'], reason)
                self.assertIsNone(event['item'])
                self.assertEqual(set(event), {'opcode', 'actor', 'slot', 'item',
                                             'appearance', 'reason'})

    def test_every_truncation_and_extra_tail_rejected(self):
        for frame in (equip_frame(), unequip_frame()):
            for length in range(len(frame)):
                with self.subTest(opcode=frame[0], length=length), self.assertRaises(ValueError):
                    equipment_event(frame[:length])
            for tail in (b'\0', b'\0' * 12):
                with self.subTest(opcode=frame[0], tail=tail), self.assertRaises(ValueError):
                    equipment_event(frame + tail)

    def test_out_of_range_equipment_slots_rejected(self):
        for slot in (15, 16, 79, 255):
            for frame in (equip_frame(slot=slot), unequip_frame(slot=slot)):
                with self.subTest(slot=slot, opcode=frame[0]), self.assertRaises(ValueError):
                    equipment_event(frame)

    def test_wrong_opcode_and_input_type_rejected(self):
        for frame in (equip_frame(), unequip_frame()):
            for opcode in range(256):
                if opcode == frame[0]:
                    continue
                with self.subTest(opcode=opcode, length=len(frame)), self.assertRaises(ValueError):
                    equipment_event(bytes((opcode,)) + frame[1:])
        for invalid in (None, True, 18, '', '8a', list(equip_frame()),
                        tuple(unequip_frame()), {}, memoryview(equip_frame())):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                equipment_event(invalid)

    def test_bytearray_input_is_not_mutated_or_retained(self):
        body = bytearray(equip_frame())
        original = bytes(body)
        event = equipment_event(body)
        self.assertEqual(bytes(body), original)
        body[:] = b'\0' * len(body)
        self.assertEqual(event['item'], {'slot': 1, **ITEM})
        self.assertEqual(equipment_event(bytearray(unequip_frame()))['reason'], 0)

    def test_record_reuses_inventory_fields_without_business_coercion(self):
        for item in (dict.fromkeys(FIELDS, 0), ITEM,
                     dict(zip(FIELDS, (65535, 65535, 255, 255, 0xffffffff, 255, 255)))):
            with self.subTest(item=item):
                snapshot = inventory_entry(b'\x68\0\x01\x0e' + record(item))
                delta_slot, delta_item = inventory_delta(b'\x85\x0e\x01' + record(item))
                parsed_item = equipment_event(equip_frame(slot=14, item=item))['item']
                self.assertEqual(parsed_item, snapshot['equipment']['14'])
                self.assertEqual((14, parsed_item), (delta_slot, delta_item))

    def test_historical_68_records_in_explicitly_constructed_8a_frames(self):
        fixture = (_paths.ROOT / 'tests/fixtures/gameplay-fixture.json').read_bytes()
        self.assertEqual(hashlib.sha256(fixture).hexdigest(),
                         '94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f')
        packets = [bytes.fromhex(row['data']) for row in json.loads(fixture)]
        self.assertFalse(any(body and body[0] in (0x8a, 0x8b) for body in packets))
        body = next(body for body in packets if body[0] == 0x68)
        equipment = inventory_entry(body)['equipment']
        self.assertEqual({slot: item['item'] for slot, item in equipment.items()}, {
            '1': 9315, '2': 9003, '3': 9001, '4': 9006, '5': 9007, '6': 9004,
            '7': 9002, '8': 9002, '9': 9005, '10': 9005, '11': 9485,
        })
        # These new frames are synthetic; the fixture only proves held records.
        for slot, item in equipment.items():
            with self.subTest(slot=slot):
                event = equipment_event(equip_frame(slot=int(slot), item=item))
                self.assertEqual(event['item'], item)


if __name__ == '__main__':
    unittest.main()
