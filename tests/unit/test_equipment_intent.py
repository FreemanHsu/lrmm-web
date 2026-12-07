"""Offline asset authority tests; constructed 85/8A/8B are not live evidence."""
import _paths
import copy
import hashlib
import json
import struct
import unittest

from equipment import equipment_event
from equipment_intent import EquipmentIntent
from gameplay import inventory_delta, inventory_entry


ACTOR = 0xe123
FIELDS = ('item', 'count', 'option', 'option_level', 'duration',
          'synergy', 'synergy_level')


def row(slot=5, item=9004, **changes):
    return dict(slot=slot, item=item, count=1, option=8, option_level=10,
                duration=0, synergy=194, synergy_level=24) | changes


def inventory(kind='equip', equipment_slot=6):
    inv = {'pocket': {'0': row(0, 8115, count=9), '2': row(2, 8326, duration=10800)},
           'equipment': {'1': row(1, 9315, duration=100)}}
    if kind == 'equip':
        inv['pocket']['5'] = row()
    else:
        inv['equipment'][str(equipment_slot)] = row(equipment_slot)
    return inv


def record(item):
    return struct.pack('<HHBBIBB', *(item[key] for key in FIELDS))


def delta(slot, item=None, mode=None):
    mode = (0 if item is None else 1) if mode is None else mode
    return bytes((0x85, slot, mode)) + (record(item) if mode == 1 else b'')


def equip(item=None, slot=6, actor=ACTOR):
    return struct.pack('<BHB', 0x8a, actor, slot) + record(
        row(slot) if item is None else item) + b'\xcd\xab'


def unequip(slot=6, actor=ACTOR, reason=0):
    return struct.pack('<BHHBB', 0x8b, actor, 0xabcd, slot, reason)


def full(inv):
    result = b'\x68'
    for name in ('pocket', 'equipment'):
        result += bytes((len(inv[name]),))
        for item in inv[name].values():
            result += bytes((item['slot'],)) + record(item)
    return result


def applied(body, before):
    """Actual public parsers used by the production reducers, including actor."""
    after = copy.deepcopy(before)
    if body[0] == 0x68:
        return inventory_entry(body)
    if body[0] == 0x85:
        slot, item = inventory_delta(body)
        container = 'pocket'
    elif body[0] in (0x8a, 0x8b):
        event = equipment_event(body)
        if event['actor'] != ACTOR:
            return after
        slot, item, container = event['slot'], event['item'], 'equipment'
    else:
        return after
    if item is None:
        after[container].pop(str(slot), None)
    else:
        after[container][str(slot)] = item
    return after


class Flow:
    def __init__(self, kind='equip', **changes):
        self.inv = copy.deepcopy(changes.get('inventory', inventory(kind)))
        self.intent = EquipmentIntent(**(dict(kind=kind, request_id='equipment-1',
            epoch=7, actor=ACTOR, pocket_slot=5 if kind == 'equip' else None,
            equipment_slot=6, inventory=self.inv, sequence=10) | changes))
        self.sequence = 10

    def feed(self, body):
        self.sequence += 1
        after = applied(body, self.inv)
        result = self.intent.observe(body, 7, self.sequence,
            inventory_before=self.inv, inventory_after=after)
        self.inv = after
        return result

    def pocket(self):
        public = self.intent.public()
        slot = public['pocket_slot']
        return delta(slot, None if public['kind'] == 'equip'
                     else dict(public['item'], slot=slot))

    def equipment(self):
        public = self.intent.public()
        slot = public['equipment_slot']
        return equip(public['item'], slot) if public['kind'] == 'equip' else unequip(slot)


class EquipmentIntentTests(unittest.TestCase):
    def test_literal_nonzero_record_receipts_and_original_codec_payloads(self):
        flow = Flow()
        self.assertEqual(flow.intent.payload.hex(), '880506')
        self.assertIsNone(flow.feed(bytes.fromhex('850500')))
        self.assertEqual(flow.intent.public()['status'], 'pending')
        self.assertTrue(flow.intent.public()['inventory_observed'])
        self.assertEqual(flow.feed(bytes.fromhex(
            '8a23e1062c230100080a00000000c218cdab')), 'assets_confirmed')
        self.assertEqual(flow.inv['equipment']['6'], row(6))
        self.assertNotIn('5', flow.inv['pocket'])
        self.assertTrue(flow.intent.public()['assets_confirmed'])
        self.assertTrue(flow.intent.public()['equipment_observed'])
        self.assertFalse(flow.intent.public()['stats_observed'])

        flow = Flow('unequip')
        self.assertEqual(flow.intent.payload.hex(), '8906')
        self.assertEqual(flow.intent.public()['pocket_slot'], 1)
        self.assertIsNone(flow.feed(bytes.fromhex('8501012c230100080a00000000c218')))
        self.assertEqual(flow.feed(bytes.fromhex('8b23e1cdab0600')), 'assets_confirmed')
        self.assertEqual(flow.inv['pocket']['1'], row(1))
        self.assertNotIn('6', flow.inv['equipment'])

    def test_both_candidate_slots_and_all_ordinary_slots(self):
        for kind in ('equip', 'unequip'):
            for slot in range(1, 11):
                inv = inventory(kind, slot)
                if slot == 1:
                    inv['equipment'].pop('1', None)
                    if kind == 'unequip':
                        inv['equipment']['1'] = row(1)
                flow = Flow(kind, equipment_slot=slot, inventory=inv)
                self.assertIsNone(flow.feed(flow.pocket()))
                self.assertEqual(flow.feed(flow.equipment()), 'assets_confirmed')
                self.assertEqual(flow.intent.public()['equipment_slot'], slot)

    def test_first_empty_pocket_is_server_selected_and_full_equip_is_legal(self):
        for empty in (0, 1, 37, 79):
            inv = {'pocket': {str(s): row(s, 8115, count=9) for s in range(80)
                              if s != empty}, 'equipment': {'6': row(6)}}
            flow = Flow('unequip', inventory=inv)
            self.assertEqual(flow.intent.public()['pocket_slot'], empty)
            flow.feed(flow.pocket())
            self.assertEqual(flow.feed(flow.equipment()), 'assets_confirmed')
        inv = {'pocket': {str(s): row(s) for s in range(80)}, 'equipment': {}}
        flow = Flow(inventory=inv)
        flow.feed(flow.pocket())
        self.assertEqual(flow.feed(flow.equipment()), 'assets_confirmed')
        inv['equipment']['6'] = row(6)
        with self.assertRaises(ValueError):
            Flow('unequip', inventory=inv)

    def test_historical_68_nonzero_additions_preserved_through_unequip(self):
        raw = (_paths.ROOT / 'tests/fixtures/gameplay-fixture.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f')
        packets = [bytes.fromhex(p['data']) for p in json.loads(raw)]
        inv = inventory_entry(next(p for p in packets if p[0] == 0x68))
        self.assertEqual(inv['equipment']['6'], row(6))
        flow = Flow('unequip', inventory=inv)
        self.assertEqual(flow.intent.public()['pocket_slot'], 5)
        flow.feed(flow.pocket())  # Constructed deltas, not historical wire evidence.
        self.assertEqual(flow.feed(flow.equipment()), 'assets_confirmed')
        expected = copy.deepcopy(inv)
        expected['pocket']['5'] = dict(expected['equipment'].pop('6'), slot=5)
        self.assertEqual(flow.inv, expected)

    def test_ctor_rejects_occupied_missing_timed_or_stacked_sources(self):
        inv = inventory()
        inv['equipment']['6'] = row(6)
        with self.assertRaises(ValueError):
            Flow(inventory=inv)
        for kind, container, key in (('equip', 'pocket', '5'),
                                     ('unequip', 'equipment', '6')):
            for change in (None, {'count': 0}, {'count': 2}, {'duration': 1}, {'item': 0}):
                inv = inventory(kind)
                if change is None:
                    del inv[container][key]
                else:
                    inv[container][key].update(change)
                with self.subTest(kind=kind, change=change), self.assertRaises(ValueError):
                    Flow(kind, inventory=inv)

    def test_ctor_strict_context_and_no_client_unequip_destination(self):
        for field, values in {
            'kind': ('swap', '', None, True),
            'request_id': ('', 'x' * 81, 'has space', None, 1),
            'epoch': (-1, True, 7.0, '7', None, 2 ** 53),
            'sequence': (-1, True, 10.0, '10', None, 2 ** 53),
            'actor': (-1, True, 1.0, '1', None, 65536),
            'pocket_slot': (-1, True, 5.0, '5', None, 80),
            'equipment_slot': (-1, 0, True, 6.0, '6', None, 11, 14, 15),
        }.items():
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    Flow(**{field: value})
        for value in (0, 1, 79, False, '1'):
            with self.assertRaises(ValueError):
                Flow('unequip', pocket_slot=value)
        for field in ('price', 'profile', 'target_slot'):
            with self.assertRaises(TypeError):
                Flow(**{field: 1})

    def test_reverse_receipts_conflict_and_one_side_or_silence_stays_unknown(self):
        for kind in ('equip', 'unequip'):
            flow = Flow(kind)
            self.assertEqual(flow.feed(flow.equipment()), 'conflict')
            self.assertEqual(flow.feed(flow.pocket()), 'conflict')
            self.assertFalse(flow.intent.public()['equipment_observed'])
            for partial in (False, True):
                flow = Flow(kind)
                if partial:
                    self.assertIsNone(flow.feed(flow.pocket()))
                self.assertEqual(flow.intent.public()['status'], 'pending')
                self.assertEqual(flow.intent.finish_unconfirmed(), 'unconfirmed')
                self.assertEqual(flow.feed(flow.equipment()), 'unconfirmed')

    def test_character_and_pet_stats_are_allowed_but_not_required_or_causal(self):
        for kind in ('equip', 'unequip'):
            flow = Flow(kind)
            bc = b'\xbc\x03' + struct.pack('<15HB', *range(15), 9)
            self.assertIsNone(flow.feed(bc))
            self.assertTrue(flow.intent.public()['stats_observed'])
            self.assertFalse(flow.intent.public()['inventory_observed'])
            self.assertFalse(flow.intent.public()['assets_confirmed'])
            flow.feed(flow.pocket())
            # Same-value player updates, pet BC/BD, movement, and hints are not assets.
            for body in (bc, bc, b'\xbc\x00' + bytes(29), b'\xbd\x00\x0a\x01\x00',
                         b'\x6e', b'\xf3'):
                self.assertIsNone(flow.feed(body))
            self.assertEqual(flow.feed(flow.equipment()), 'assets_confirmed')

    def test_remote_actor_never_proves_or_changes_owner_inventory(self):
        for kind in ('equip', 'unequip'):
            flow = Flow(kind)
            flow.feed(flow.pocket())
            for actor in (0, 23, 0x123, 0x6123, 65535):
                for body in (equip(actor=actor), unequip(actor=actor, reason=2)):
                    self.assertIsNone(flow.feed(body))
                    self.assertFalse(flow.intent.public()['equipment_observed'])
            self.assertEqual(flow.feed(flow.equipment()), 'assets_confirmed')
        flow = Flow()
        remote = equip(actor=23)
        forged = copy.deepcopy(flow.inv)
        forged['equipment']['6'] = row(6)
        before = copy.deepcopy(flow.intent.__dict__)
        with self.assertRaises(ValueError):
            flow.intent.observe(remote, 7, 11, inventory_before=flow.inv, inventory_after=forged)
        self.assertEqual(flow.intent.__dict__, before)

    def test_every_complete_snapshot_is_unconfirmed_not_a_missing_receipt(self):
        for kind in ('equip', 'unequip'):
            for partial in (False, True):
                for state in ('original', 'partial', 'final', 'different'):
                    flow = Flow(kind)
                    snapshots = {'original': copy.deepcopy(flow.inv)}
                    snapshots['partial'] = applied(flow.pocket(), flow.inv)
                    snapshots['final'] = applied(flow.equipment(), snapshots['partial'])
                    snapshots['different'] = {'pocket': {}, 'equipment': {}}
                    if partial:
                        flow.feed(flow.pocket())
                    self.assertEqual(flow.feed(full(snapshots[state])), 'unconfirmed')
                    self.assertFalse(flow.intent.public()['assets_confirmed'])
                    self.assertEqual(flow.feed(flow.equipment()), 'unconfirmed')

    def test_expiration_unknown_reason_wrong_opcode_or_slot_conflicts(self):
        for kind in ('equip', 'unequip'):
            for partial in (False, True):
                for body in (unequip(reason=2), unequip(reason=1), unequip(reason=255),
                             unequip(slot=1), equip(slot=7), equip(slot=14)):
                    flow = Flow(kind)
                    if partial:
                        flow.feed(flow.pocket())
                    self.assertEqual(flow.feed(body), 'conflict')
        flow = Flow('unequip')
        flow.feed(flow.pocket())
        self.assertEqual(flow.feed(equip()), 'conflict')
        flow = Flow()
        flow.feed(flow.pocket())
        self.assertEqual(flow.feed(unequip()), 'conflict')

    def test_record_mismatch_never_confirms_even_with_matching_item_number(self):
        for field in FIELDS:
            wrong = row()
            wrong[field] += 1
            flow = Flow()
            flow.feed(flow.pocket())
            self.assertEqual(flow.feed(equip(wrong)), 'conflict')
            flow = Flow('unequip')
            self.assertEqual(flow.feed(delta(1, wrong)), 'conflict')

    def test_wrong_pocket_mode_landing_or_other_slot_changes_conflict(self):
        for kind in ('equip', 'unequip'):
            for body in (delta(5 if kind == 'equip' else 1, mode=2),
                         delta(4, row(4)), delta(2), delta(0, row(0, count=8))):
                flow = Flow(kind)
                self.assertEqual(flow.feed(body), 'conflict')
        flow = Flow()
        self.assertEqual(flow.feed(delta(5, row(count=0))), 'conflict')

    def test_noop_or_duplicate_pocket_packet_cannot_create_a_second_receipt(self):
        for kind in ('equip', 'unequip'):
            flow = Flow(kind)
            noop = delta(5, row()) if kind == 'equip' else delta(1)
            self.assertIsNone(flow.feed(noop))
            self.assertFalse(flow.intent.public()['inventory_observed'])
            body = flow.pocket()
            self.assertIsNone(flow.feed(body))
            self.assertIsNone(flow.feed(body))
            self.assertEqual(flow.intent.public()['status'], 'pending')
            self.assertFalse(flow.intent.public()['equipment_observed'])
            self.assertEqual(flow.feed(flow.equipment()), 'assets_confirmed')

    def test_stale_context_and_duplicate_sequences_ignore_even_malformed_data(self):
        flow = Flow()
        saved = copy.deepcopy(flow.intent.__dict__)
        for epoch, seq in ((6, 11), (8, 11), (7, 0), (7, 10)):
            self.assertIsNone(flow.intent.observe(None, epoch, seq,
                inventory_before=None, inventory_after=None))
            self.assertEqual(flow.intent.__dict__, saved)
        flow.feed(flow.pocket())
        for seq in (0, 10, 11):
            self.assertIsNone(flow.intent.observe(flow.equipment(), 7, seq,
                inventory_before=flow.inv, inventory_after=applied(flow.equipment(), flow.inv)))
        self.assertFalse(flow.intent.public()['equipment_observed'])
        self.assertEqual(flow.feed(flow.equipment()), 'assets_confirmed')

    def test_missing_continuity_conflicts_even_if_later_transition_is_exact(self):
        for kind in ('equip', 'unequip'):
            for partial in (False, True):
                flow = Flow(kind)
                if partial:
                    flow.feed(flow.pocket())
                flow.inv['pocket']['0']['count'] -= 1
                self.assertEqual(flow.feed(flow.equipment() if partial else flow.pocket()), 'conflict')

    def test_malformed_packets_and_fabricated_transitions_are_atomic(self):
        flow = Flow()
        valid = [flow.pocket(), flow.equipment(), unequip(), full(flow.inv),
                 b'\xbc\x03' + bytes(31)]
        invalid = [None, [], '85', b'', b'\xbc', b'\x85\x50\x00', b'\x85\x05\x03']
        for body in valid:
            invalid.extend(body[:length] for length in range(len(body)))
            invalid.append(body + b'\0')
        saved = copy.deepcopy(flow.intent.__dict__)
        for body in invalid:
            with self.subTest(body=body), self.assertRaises(ValueError):
                flow.intent.observe(body, 7, 11, inventory_before=flow.inv, inventory_after=flow.inv)
            self.assertEqual(flow.intent.__dict__, saved)
        for body, after in ((flow.pocket(), flow.inv),
                            (b'\xf3', applied(flow.pocket(), flow.inv)),
                            (flow.equipment(), applied(flow.pocket(), flow.inv))):
            with self.assertRaises(ValueError):
                flow.intent.observe(body, 7, 11, inventory_before=flow.inv, inventory_after=after)
            self.assertEqual(flow.intent.__dict__, saved)
        # A packet cannot conceal an unrelated extra inventory transition.
        after = applied(flow.pocket(), flow.inv)
        after['equipment']['1']['option'] += 1
        with self.assertRaises(ValueError):
            flow.intent.observe(flow.pocket(), 7, 11, inventory_before=flow.inv, inventory_after=after)
        self.assertEqual(flow.intent.__dict__, saved)
        flow.feed(flow.pocket())
        self.assertEqual(flow.feed(flow.equipment()), 'assets_confirmed')

    def test_strict_inventory_shape_and_observation_types_are_atomic(self):
        invalid = [None, {}, {'pocket': {}, 'equipment': {}, 'extra': 1}]
        for container, key in (('pocket', '5'), ('equipment', '1')):
            for field, value in (('slot', 80), ('item', -1), ('count', True),
                                 ('count', 1.0), ('duration', 2 ** 32), ('extra', 1)):
                inv = inventory()
                inv[container][key][field] = value
                invalid.append(inv)
            inv = inventory()
            inv[container]['05'] = inv[container].pop(key)
            invalid.append(inv)
        flow = Flow()
        saved = copy.deepcopy(flow.intent.__dict__)
        for inv in invalid:
            with self.assertRaises(ValueError):
                Flow(inventory=inv)
            for before, after in ((inv, flow.inv), (flow.inv, inv)):
                with self.assertRaises(ValueError):
                    flow.intent.observe(b'\xf3', 7, 11, inventory_before=before, inventory_after=after)
                self.assertEqual(flow.intent.__dict__, saved)
        for value in (True, -1, 1.0, None, 2 ** 53):
            for epoch, sequence in ((value, 11), (7, value)):
                with self.assertRaises(ValueError):
                    flow.intent.observe(b'\xf3', epoch, sequence,
                        inventory_before=flow.inv, inventory_after=flow.inv)
                self.assertEqual(flow.intent.__dict__, saved)

    def test_inputs_and_public_are_detached_and_all_terminals_latch(self):
        inv = inventory()
        flow = Flow(inventory=inv)
        inv['pocket']['5']['option'] = 0
        public = flow.intent.public()
        public['item']['option'] = 0
        self.assertEqual(flow.intent.public()['item']['option'], 8)
        flow.feed(flow.pocket())
        flow.feed(flow.equipment())
        for state in ('assets_confirmed', 'unconfirmed', 'conflict'):
            use = flow.intent if state == 'assets_confirmed' else Flow().intent
            if state != 'assets_confirmed':
                use.finish(state)
            saved = copy.deepcopy(use.__dict__)
            self.assertEqual(use.observe(None, None, None,
                inventory_before=None, inventory_after=None), state)
            self.assertEqual(use.finish_unconfirmed(), state)
            self.assertEqual(use.finish('assets_confirmed'), state)
            self.assertEqual(use.__dict__, saved)
        for state in ('assets_confirmed', 'confirmed', 'pending', 'rejected', True, None, []):
            with self.assertRaises(ValueError):
                Flow().intent.finish(state)


if __name__ == '__main__':
    unittest.main()
