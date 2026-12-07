"""Synthetic boundary cases and explicit T527 replay; no new live evidence."""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import struct
import unittest

from entry import pet_entry
from storage import storage_event, storage_pet_request
from storage_pet import (decode_storage_pet, matches_summary, matches_transfer_record,
                         StoragePetTransfer)


def raw(storage=1, slot=5, marker=17, **changes):
    b = bytearray(120)
    b[0:4] = bytes((storage, slot)) + struct.pack('<H', 208)
    b[4:8] = b'pet\0'
    b[29], b[30] = 1, 1  # Dead variant is deliberately eligible.
    struct.pack_into('<H', b, 35, 16)
    b[37], b[61], b[91], b[100] = marker, 3, 23, 42
    struct.pack_into('<14H', b, 62, *range(14))
    b[92:100] = bytes.fromhex('123456789abcdef0')
    for offset, value in changes.items():
        b[int(offset)] = value
    return b.hex()


def arguments(direction='deposit', **changes):
    return dict(request_id='pet-1', direction=direction,
                source_slot=5 if direction == 'deposit' else 59,
                source_record_hex=raw() if direction == 'deposit' else raw(2, 59),
                pocket_records={str(slot): raw(slot=slot) for slot in range(6 if direction == 'deposit' else 5)},
                stored_slots=[] if direction == 'deposit' else [59],
                capacity=2, barrier=10) | changes


def update(slot=0, record=None):
    return storage_event(bytes((0xf8, 7, 1, slot)) + bytes.fromhex(raw() if record is None else record))


def remove(slot=59):
    return storage_event(bytes((0xf8, 7, 0, slot)))


def refusal(code):
    return dict(action=7, kind='pet_refusal', mode=code, raw_result=code)


def evidence(model):
    view = model.public()
    if view['direction'] == 'deposit':
        return [lambda seq: model.observe_storage(update(view['target_slot'], view['expected_source_record_hex']), seq),
                lambda seq: model.observe_owner('remove', view['source_slot'], None, seq)]
    b = bytearray.fromhex(view['expected_source_record_hex'])
    b[:2] = bytes((1, view['target_slot']))
    return [lambda seq: model.observe_owner('entry', view['target_slot'], b.hex(), seq),
            lambda seq: model.observe_storage(remove(view['source_slot']), seq)]


class PetRecordTests(unittest.TestCase):
    def test_request_exact_five_bytes_and_strict_domains(self):
        for npc in (0, 63):
            for action in (1, 2, 3):
                for slot in (0, 19 if action == 1 else 59):
                    self.assertEqual(storage_pet_request(npc, action, slot), bytes((0xf7, npc, 6, action, slot)))
        for index, bad in enumerate(((-1, 64), (0, 4), (-1, 20))):
            for value in (*bad, None, True, False, 1.0, '1'):
                args = [0, 1, 0]
                args[index] = value
                with self.subTest(args=args), self.assertRaises(ValueError):
                    storage_pet_request(*args)
        for action in (2, 3):
            with self.assertRaises(ValueError):
                storage_pet_request(0, action, 60)

    def test_independent_full_record_preserves_unknowns_and_owner_domain(self):
        value = raw(2, 59)
        decoded = decode_storage_pet(value, expected_storage=2, expected_slot=59)
        self.assertEqual(decoded, dict(storage=2, slot=59, resource=208, name='pet', name_hex='706574',
                name_text_valid=True, level=16, sex=1, variant=1, record91=23, stats=list(range(14)),
                budget=3, synergy=42, equipment_slots=0, equipment_items=[0, 0, 0],
                equipment_durations=[0, 0, 0], record_hex=value,
                raw_hash=hashlib.sha256(bytes.fromhex(value)).hexdigest()))
        self.assertNotIn('raw53', decoded)
        self.assertNotIn('raw54', decoded)
        self.assertNotIn('generation', decoded)
        with self.assertRaises(ValueError):
            pet_entry(b'\x67' + bytes.fromhex(value))
        self.assertEqual(pet_entry(b'\x67' + bytes.fromhex(raw()))['record_hex'], raw())
        decoded['stats'][0] = 999
        self.assertEqual(decode_storage_pet(value)['stats'][0], 0)

    def test_fixed_name_bytes_invalid_encoding_and_equipment_offsets(self):
        b = bytearray.fromhex(raw(2, 0))
        b[4:29] = b'\x81\0' + b'Z'*23
        b[101] = 3
        for i, offset in enumerate((102, 108, 114)):
            struct.pack_into('<HI', b, offset, 100+i, 0xffffffff-i)
        decoded = decode_storage_pet(b.hex())
        self.assertIsNone(decoded['name'])
        self.assertFalse(decoded['name_text_valid'])
        self.assertEqual(decoded['name_hex'], '81')
        self.assertEqual(decoded['record_hex'], b.hex())
        self.assertEqual(decoded['equipment_items'], [100, 101, 102])
        self.assertEqual(decoded['equipment_durations'], [0xffffffff, 0xfffffffe, 0xfffffffd])

    def test_record_exact_hex_length_and_metadata(self):
        value = raw()
        invalid = [None, True, bytes.fromhex(value), value.upper(), 'g'*240,
                   value[:10]+' '+value[11:], raw(0, 0), raw(1, 20), raw(2, 60)]
        invalid += [value[:end] for end in range(240)] + [value+'00', value+'abcd']
        for item in invalid:
            with self.subTest(value=item), self.assertRaises(ValueError):
                decode_storage_pet(item)
        for field, values in (('expected_storage', (0, 2, 3, True, False, 1.0, '1')),
                              ('expected_slot', (-1, 4, 20, True, False, 5.0, '5'))):
            for item in values:
                with self.subTest(field=field, value=item), self.assertRaises(ValueError):
                    decode_storage_pet(value, **{field: item})

    def test_transfer_comparison_excludes_only_four_time_bytes_and_optional_address(self):
        source = raw()
        for offset in range(120):
            changed = bytearray.fromhex(source)
            changed[offset] ^= 1
            if offset == 0:
                changed[0] = 2  # Both inputs must have valid strict addresses.
            destination = changed.hex()
            with self.subTest(offset=offset):
                self.assertEqual(matches_transfer_record(source, destination), 96 <= offset <= 99)
                self.assertEqual(matches_transfer_record(source, destination, readdress=True),
                                 offset in (0, 1) or 96 <= offset <= 99)
        self.assertTrue(matches_transfer_record(source, source))
        for bad in (None, True, b'', source[:-2], source+'00', source.upper(), raw(0, 0), raw(1, 20)):
            for first, second in ((bad, source), (source, bad)):
                with self.assertRaises(ValueError):
                    matches_transfer_record(first, second)
        for bad in (None, 0, 1, '', 'true', [], {}):
            with self.assertRaises(ValueError):
                matches_transfer_record(source, source, readdress=bad)

    def test_summary_checks_only_evidenced_fields_and_keeps_raw_observations(self):
        record = decode_storage_pet(raw(2, 5))
        summary = dict(slot=5, resource=208, name='pet', name_hex='706574', name_text_valid=True,
                       level=16, sex=1, variant=1, raw52=23, raw53=211, raw54=54321)
        before = copy.deepcopy((record, summary))
        self.assertTrue(matches_summary(record, summary))
        self.assertTrue(matches_summary(record, summary | {'raw53': 99, 'raw54': 1}))
        self.assertEqual((record, summary), before)
        self.assertFalse(matches_summary(decode_storage_pet(raw()), summary))
        for key in ('slot', 'resource', 'name_hex', 'level', 'sex', 'variant', 'raw52'):
            for value in (None, True, False, 1.0, -1, 65536, 'wrong'):
                self.assertFalse(matches_summary(record, summary | {key: value}), (key, value))
            missing = summary.copy()
            missing.pop(key)
            self.assertFalse(matches_summary(record, missing))
        self.assertFalse(matches_summary(record | {'level': 99}, summary))
        self.assertFalse(matches_summary(record | {'stats': [False]+record['stats'][1:]}, summary))
        self.assertFalse(matches_summary({}, summary))

    def test_f8_full_record_truncation_tail_and_separate_outer_address(self):
        for mode in (1, 8):
            body = bytes((0xf8, 7, mode, 0)) + bytes.fromhex(raw() if mode == 1 else raw(2, 0))
            event = storage_event(body)
            self.assertEqual(event['slot'], 0)
            self.assertEqual(decode_storage_pet(event['record_hex'])['slot'], 5 if mode == 1 else 0)
            for end in range(len(body)):
                with self.assertRaises(ValueError):
                    storage_event(body[:end])
            with self.assertRaises(ValueError):
                storage_event(body+b'\0')


class PetTransferTests(unittest.TestCase):
    def test_both_directions_both_orders_and_frozen_originals(self):
        for direction in ('deposit', 'withdraw'):
            for reverse in (False, True):
                args = arguments(direction)
                before = copy.deepcopy(args)
                model = StoragePetTransfer(**args)
                self.assertEqual(model.public()['target_slot'], 0 if direction == 'deposit' else 5)
                observations = evidence(model)
                if reverse:
                    observations.reverse()
                self.assertIsNone(observations[0](11))
                self.assertEqual(observations[1](12), 'confirmed')
                self.assertTrue(model.public()['source_observed'])
                self.assertTrue(model.public()['destination_observed'])
                self.assertEqual(args, before)
                self.assertEqual(model.public()['expected_source_record_hex'], before['source_record_hex'])
                args['pocket_records'].clear()
                args['stored_slots'].append(1)
                self.assertEqual(model.public()['expected_source_record_hex'], before['source_record_hex'])

    def test_physical_source_not_capacity_and_first_empty_destination(self):
        model = StoragePetTransfer(**arguments(stored_slots=[0, 2, 59], capacity=4))
        self.assertEqual(model.public()['target_slot'], 1)
        model = StoragePetTransfer(**arguments(stored_slots=list(range(59)), capacity=60))
        self.assertEqual(model.public()['target_slot'], 59)
        model = StoragePetTransfer(**arguments('withdraw', capacity=1, pocket_records={}))
        self.assertEqual(model.public()['source_slot'], 59)
        self.assertEqual(model.public()['target_slot'], 0)
        for changes in (dict(stored_slots=[59], capacity=1), dict(stored_slots=list(range(60)), capacity=60)):
            with self.assertRaises(ValueError):
                StoragePetTransfer(**arguments(**changes))
        with self.assertRaises(ValueError):
            StoragePetTransfer(**arguments('withdraw', pocket_records={str(i): raw(slot=i) for i in range(20)}))

    def test_dead_and_zero_level_not_rejected_but_equipment_unsupported(self):
        source = raw(**{'35': 0, '36': 0})
        model = StoragePetTransfer(**arguments(source_record_hex=source, pocket_records={'5': source}))
        self.assertEqual(model.public()['status'], 'pending')
        for offset in (101, 102, 104, 108, 110, 114, 116):
            source = raw(**{str(offset): 1})
            with self.assertRaises(ValueError):
                StoragePetTransfer(**arguments(source_record_hex=source, pocket_records={'5': source}))

    def test_source_exact_and_destination_non_time_raw_is_never_substituted(self):
        with self.assertRaises(ValueError):
            StoragePetTransfer(**arguments(source_record_hex=raw(marker=18)))
        for offset in range(96, 100):
            with self.assertRaises(ValueError):
                StoragePetTransfer(**arguments(source_record_hex=raw(**{str(offset): 0})))
        for direction in ('deposit', 'withdraw'):
            for offset in (*range(2, 96), *range(100, 120)):
                model = StoragePetTransfer(**arguments(direction))
                b = bytearray.fromhex(raw() if direction == 'deposit' else raw(1, 5))
                b[offset] ^= 1
                result = (model.observe_storage(update(record=b.hex()), 11) if direction == 'deposit'
                          else model.observe_owner('entry', 5, b.hex(), 11))
                self.assertEqual(result, 'conflict', (direction, offset))

    def test_time_only_destination_keeps_first_raw_and_requires_source_proof(self):
        for direction in ('deposit', 'withdraw'):
            for offset in range(96, 100):
                model = StoragePetTransfer(**arguments(direction))
                self.assertIsNone(model.public()['destination_record_hex'])
                first = raw(**{str(offset): 1})
                later = raw(**{str(offset): 2})
                def observe(value, seq):
                    if direction == 'deposit':
                        return model.observe_storage(update(record=value), seq)
                    return model.observe_owner('entry', 5, value, seq)
                self.assertIsNone(observe(first, 12))
                self.assertEqual(model.public()['status'], 'pending')
                self.assertTrue(model.public()['destination_observed'])
                self.assertFalse(model.public()['source_observed'])
                for sequence in (11, 12, 13):
                    self.assertIsNone(observe(later, sequence))
                    self.assertEqual(model.public()['destination_record_hex'], first)
                external = model.public()
                external['destination_record_hex'] = later
                self.assertEqual(model.public()['destination_record_hex'], first)
                self.assertEqual(evidence(model)[1](14), 'confirmed')
                self.assertEqual(observe(later, 15), 'confirmed')
                self.assertEqual(model.public()['destination_record_hex'], first)

    def test_t527_actual_withdrawal_replay_requires_explicit_synthetic_source_ack(self):
        report_path = Path(__file__).resolve().parents[2] / 'docs/evidence/t527-pet-live-01/report.json'
        report_bytes = report_path.read_bytes()
        self.assertEqual(hashlib.sha256(report_bytes).hexdigest(),
                         '74ee62586f4001f284a82229076b29e64365af192da759ee56972349b0d03d5c')
        report = json.loads(report_bytes)
        self.assertEqual(report['status'], 'failed')
        self.assertFalse(report['synthetic_events'])
        source = report['actual_storage2_detail']['record_hex']
        packets = [row['data'] for row in report['public_raw_packets'] if row['epoch'] == 135]
        actual67 = [packet for packet in packets if packet.startswith('670105')][-1]
        destination = pet_entry(bytes.fromhex(actual67))['record_hex']
        self.assertEqual([i for i, (a, b) in enumerate(zip(bytes.fromhex(source),
                         bytes.fromhex(destination))) if a != b], [0, 1, 96])
        self.assertFalse(any(packet.startswith('f80700') for packet in packets))
        pocket = {key.split(':')[1]: row['record_hex'] for key, row in
                  report['preimages']['withdraw']['public']['pets'].items() if key.startswith('1:')}
        for outcome in ('missing', 'synthetic_ack', 'synthetic_refusal'):
            model = StoragePetTransfer('t527-offline-replay', 'withdraw', 0, source,
                                       pocket, [0], 60, 10)
            self.assertIsNone(model.observe_owner('entry', 5, destination, 11))
            partial = model.public()
            self.assertEqual(partial['status'], 'pending')
            self.assertFalse(partial['source_observed'])
            self.assertTrue(partial['destination_observed'])
            self.assertEqual(partial['destination_record_hex'], destination)
            self.assertEqual(partial['expected_source_record_hex'], source)
            self.assertEqual(decode_storage_pet(destination)['raw_hash'],
                             hashlib.sha256(bytes.fromhex(actual67)[1:]).hexdigest())
            if outcome == 'missing':
                self.assertEqual(model.finish('unconfirmed'), 'unconfirmed')
            elif outcome == 'synthetic_ack':
                # This ACK was NOT observed in T527: synthetic dual-proof coverage only.
                synthetic_source_ack = storage_event(bytes.fromhex('f8070000'))
                self.assertEqual(model.observe_storage(synthetic_source_ack, 12), 'confirmed')
            else:
                self.assertEqual(model.observe_storage(refusal(6), 12), 'conflict')
            self.assertEqual(model.public()['destination_record_hex'], destination)
        self.assertEqual(report_path.read_bytes(), report_bytes)

    def test_single_proof_duplicates_and_old_sequence_never_fill_other_domain(self):
        for direction in ('deposit', 'withdraw'):
            for index in (0, 1):
                model = StoragePetTransfer(**arguments(direction))
                before = model.public()
                for seq in (0, 9, 10):
                    self.assertIsNone(model.observe_storage(None, seq))
                    self.assertIsNone(model.observe_owner(None, None, None, seq))
                self.assertEqual(model.public(), before)
                observations = evidence(model)
                for seq in (12, 11, 12, 13):
                    self.assertIsNone(observations[index](seq))
                self.assertIsNone(observations[1-index](13))
                self.assertEqual(model.public()['status'], 'pending')
                self.assertEqual(model.finish('unconfirmed'), 'unconfirmed')
                self.assertEqual(observations[1-index](14), 'unconfirmed')

    def test_wrong_domains_slots_and_embedded_address_conflict(self):
        observations = [('deposit', lambda m: m.observe_storage(update(slot=1), 11)),
                        ('deposit', lambda m: m.observe_storage(update(record=raw(2, 0)), 11)),
                        ('deposit', lambda m: m.observe_storage(update(record=raw(1, 4)), 11)),
                        ('deposit', lambda m: m.observe_storage(remove(0), 11)),
                        ('deposit', lambda m: m.observe_owner('remove', 4, None, 11)),
                        ('deposit', lambda m: m.observe_owner('entry', 5, raw(), 11)),
                        ('withdraw', lambda m: m.observe_storage(remove(58), 11)),
                        ('withdraw', lambda m: m.observe_storage(update(), 11)),
                        ('withdraw', lambda m: m.observe_owner('remove', 5, None, 11)),
                        ('withdraw', lambda m: m.observe_owner('entry', 6, raw(1, 6), 11))]
        for direction, observation in observations:
            self.assertEqual(observation(StoragePetTransfer(**arguments(direction))), 'conflict')

    def test_known_and_unknown_refusals_preserve_codes_and_partial_conflict(self):
        for direction in ('deposit', 'withdraw'):
            for code in (0, 1, 2, 3, 4, 5, 6, 7, 255):
                for partial in (None, 0, 1):
                    model = StoragePetTransfer(**arguments(direction))
                    if partial is not None:
                        evidence(model)[partial](11)
                    expected = 'conflict' if partial is not None else 'rejected' if 2 <= code <= 6 else 'unconfirmed'
                    self.assertEqual(model.observe_storage(refusal(code), 12), expected)
                    self.assertEqual(model.public()['raw_result'], code)
        for code in range(2, 7):
            self.assertEqual(storage_event(bytes((0xf8, 7, code))), refusal(code))

    def test_constructor_rejects_malformed_metadata_and_records(self):
        fields = {'request_id': (None, True, '', 'a b', 'x'*81),
                  'direction': (None, True, 1, 'Deposit', ''),
                  'source_slot': (None, True, False, -1, 20, 1.0, '5'),
                  'capacity': (None, True, False, 0, 61, 1.0, '2'),
                  'barrier': (None, True, False, -1, 1.0, '10'),
                  'pocket_records': (None, [], {5: raw()}, {'05': raw()}, {'5': raw(2, 5)}, {'5': raw(1, 4)}),
                  'stored_slots': (None, {}, (), [0, 0], [True], [False], [1.0], ['1'], [-1], [60]),
                  'source_record_hex': (None, raw(2, 5), raw(1, 4), raw(marker=3))}
        for key, values in fields.items():
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    StoragePetTransfer(**arguments(**{key: value}))
        with self.assertRaises(ValueError):
            StoragePetTransfer(**arguments('withdraw', stored_slots=[]))

    def test_malformed_observations_atomic_without_sequence_consumption(self):
        malformed = [None, {}, dict(kind='closed', action=12),
                     storage_event(bytes((0xf8, 7, 8, 0))+bytes.fromhex(raw(2, 0)))]
        for event in (update(), remove(), refusal(2)):
            malformed.append(event | {'extra': 1})
            for key in event:
                missing = event.copy()
                missing.pop(key)
                malformed.append(missing)
                for value in (None, True, False, 1.0, []):
                    malformed.append(event | {key: value})
        malformed += [refusal(2) | {'raw_result': 3}, update() | {'slot': 60},
                      update() | {'record_hex': raw()+'00'}, remove() | {'mode': 7}]
        for event in malformed:
            model = StoragePetTransfer(**arguments())
            before = model.public()
            with self.subTest(event=event), self.assertRaises(ValueError):
                model.observe_storage(event, 11)
            self.assertEqual(model.public(), before)
            self.assertIsNone(evidence(model)[0](11))
        for kind, slot, record in ((None, 5, None), ('remove', True, None), ('remove', 5, raw()),
                ('entry', 5, None), ('entry', 5, raw(2, 5)), ('entry', 4, raw()), ('entry', 5, raw()[:-2])):
            model = StoragePetTransfer(**arguments('withdraw'))
            before = model.public()
            with self.assertRaises(ValueError):
                model.observe_owner(kind, slot, record, 11)
            self.assertEqual(model.public(), before)
            self.assertIsNone(evidence(model)[0](11))
        for seq in (None, True, False, -1, 1.0, '11'):
            model = StoragePetTransfer(**arguments())
            before = model.public()
            for observation in evidence(model):
                with self.assertRaises(ValueError):
                    observation(seq)
                self.assertEqual(model.public(), before)

    def test_terminal_latching_public_copy_and_finish_scope(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            model = StoragePetTransfer(**arguments())
            if status == 'confirmed':
                for seq, observation in enumerate(evidence(model), 11):
                    observation(seq)
            elif status == 'rejected':
                model.observe_storage(refusal(6), 11)
            else:
                model.finish(status)
            before = model.public()
            self.assertEqual(model.observe_owner(None, None, None, None), status)
            self.assertEqual(model.observe_storage(None, None), status)
            self.assertEqual(model.finish('confirmed'), status)
            self.assertEqual(model.public(), before)
            before['expected_source_record_hex'] = ''
            self.assertNotEqual(model.public(), before)
        model = StoragePetTransfer(**arguments())
        for status in ('confirmed', 'rejected', 'pending', None, True, []):
            with self.assertRaises(ValueError):
                model.finish(status)


if __name__ == '__main__':
    unittest.main()
