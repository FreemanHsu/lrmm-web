"""Source-derived synthetic receipts; no server, SQL, sockets, or game writes."""
import _paths
import copy
import hashlib
import itertools
import json
from pathlib import Path
import struct
import unittest

from gameplay import inventory_delta
from quest_consumption import ConsumptionQuestIntent, SOURCE_SHA256

SOURCE = json.loads((Path(__file__).resolve().parents[2]
                     / 'docs/evidence/t600-quest2-consumption-source.json').read_text())
SAMPLES = {s['name']: bytes.fromhex(s['response_hex']) for s in SOURCE['samples']}


def item(slot, resource, count=1, **fields):
    return dict(slot=slot, item=resource, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0) | fields


def expected(action='accept'):
    rows = [item(13, 356), item(14, 354, 2), item(15, 355), item(16, 357), item(4, 5904)]
    return dict(quests={'1': 2, '65000': 255} | ({'2': 1} if action == 'submit' else {}),
                gold=282476, inventory=dict(pocket={str(r['slot']): r for r in rows},
                                           equipment={'6': item(6, 6162, option=7)}))


def intent(action='accept', **kwargs):
    return ConsumptionQuestIntent(**(dict(request_id='quest-2', action=action,
                expected=expected(action), npc=3, sequence=10) | kwargs))


def record(row):
    return struct.pack('<HHBBIBB', *(row[k] for k in
        ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')))


def packet(row):
    return bytes((0x85, row['slot'], 1)) + record(row)


def update(state, quest=2):
    return struct.pack('<BHB', 0x42, quest, state)


def snapshot(inventory):
    body = bytearray(b'\x68')
    for name in ('pocket', 'equipment'):
        body.append(len(inventory[name]))
        for row in inventory[name].values():
            body += bytes((row['slot'],)) + record(row)
    return bytes(body)


def apply(inventory, body):
    result = copy.deepcopy(inventory)
    if body[0] == 0x85:
        slot, row = inventory_delta(body)
        if row is None:
            result['pocket'].pop(str(slot), None)
        else:
            result['pocket'][str(slot)] = row
    return result


def receipts(action='accept'):
    # Numeric addresses/records are explicit synthetic fixtures, not model output.
    return ([update(1), SAMPLES['accept'], packet(item(14, 354)),
             bytes.fromhex('850f00'), bytes.fromhex('850d00')]
            if action == 'accept' else [update(2), SAMPLES['submit'], bytes.fromhex('851000')])


def feed(use, body, sequence, inventory=None):
    current = use.inventory() if inventory is None else inventory
    return use.observe(body, sequence=sequence, inventory=apply(current, body))


class ConsumptionQuestTests(unittest.TestCase):
    def test_source_hash_and_original_branches(self):
        raw = bytes.fromhex(SOURCE['script']['raw_hex'])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), SOURCE_SHA256)
        lines = raw.decode('gb18030').splitlines()
        for sample in SOURCE['samples']:
            self.assertTrue(sample['synthetic'])
            self.assertIn('"' + sample['text'] + '"', lines[sample['source_line'] - 1])
        self.assertIn('StartQuest(cnum, 2)', lines[27])
        self.assertIn('--AddMoney(cnum,3000)', lines[39])
        self.assertIn('AddSwitchCount(cnum,10,1)', lines[12])
        self.assertEqual(len(SOURCE['windows']), 5)

    def test_public_compatibility_and_deep_copies(self):
        baseline = expected()
        use = intent(expected=baseline)
        self.assertEqual(use.public(), dict(kind='quest_action', request_id='quest-2',
            action='accept', quest=2, npc=3, expected=expected(), status='pending', observed=None))
        baseline['inventory']['pocket'].clear()
        use.public()['expected']['quests'].clear()
        use.inventory()['equipment'].clear()
        self.assertEqual(use.public()['expected'], expected())
        self.assertEqual(use.inventory(), expected()['inventory'])
        self.assertFalse(hasattr(use, 'payload'))
        feed(use, receipts()[2], 11)
        observed = use.public()['observed']
        self.assertEqual(observed['consumed'], [dict(item=354, quantity=1, slot=14,
            before=item(14, 354, 2), after=item(14, 354))])
        observed['consumed'][0]['before']['count'] = 99
        self.assertEqual(use.public()['observed']['consumed'][0]['before']['count'], 2)

    def test_every_arrival_order_requires_all_independent_receipts(self):
        for action in ('accept', 'submit'):
            for order in itertools.permutations(receipts(action)):
                with self.subTest(action=action, order=[p.hex() for p in order]):
                    use = intent(action)
                    for at, body in enumerate(order):
                        self.assertEqual(feed(use, body, 11 + at),
                            'confirmed' if at == len(order) - 1 else None)
                    self.assertEqual(use.public()['status'], 'confirmed')
                    self.assertEqual(len(use.public()['observed']['consumed']),
                                     3 if action == 'accept' else 1)
                    self.assertEqual(use.inventory()['equipment'], expected()['inventory']['equipment'])
                    self.assertEqual(use.public()['expected']['gold'], 282476)

    def test_deleting_any_single_receipt_never_confirms(self):
        for action in ('accept', 'submit'):
            all_packets = receipts(action)
            for omitted in range(len(all_packets)):
                use = intent(action)
                for seq, body in enumerate(all_packets[:omitted] + all_packets[omitted + 1:], 11):
                    self.assertIsNone(feed(use, body, seq))
                self.assertEqual(use.finish(), 'unconfirmed')
                sealed = use.public()
                self.assertEqual(feed(use, all_packets[omitted], 100), 'unconfirmed')
                self.assertEqual(use.public(), sealed)

    def test_multiple_stacks_choose_numeric_first_and_preserve_attributes(self):
        baseline = expected()
        # Reverse insertion order and lexical trap 14 before 2.
        baseline['inventory']['pocket']['2'] = item(2, 354, 3, option=4,
            option_level=8, duration=0, synergy=6, synergy_level=2)
        before = copy.deepcopy(baseline['inventory']['pocket']['2'])
        use = intent(expected=baseline)
        self.assertIsNone(feed(use, packet(dict(before, count=2)), 11))
        self.assertEqual(use.inventory()['pocket']['14']['count'], 2)
        for seq, body in enumerate([update(1), SAMPLES['accept'], b'\x85\x0f\0', b'\x85\x0d\0'], 12):
            result = feed(use, body, seq)
        self.assertEqual(result, 'confirmed')
        self.assertEqual(use.public()['observed']['consumed'][0]['before'], before)
        wrong = intent(expected=baseline)
        self.assertEqual(feed(wrong, packet(item(14, 354)), 11), 'conflict')

    def test_slot_79_and_delete_last_item(self):
        baseline = expected('submit')
        del baseline['inventory']['pocket']['16']
        baseline['inventory']['pocket']['79'] = item(79, 357)
        use = intent('submit', expected=baseline)
        for seq, body in enumerate([b'\x85\x4f\0', update(2), SAMPLES['submit']], 11):
            result = feed(use, body, seq)
        self.assertEqual(result, 'confirmed')
        self.assertNotIn('79', use.inventory()['pocket'])

    def test_partial_stack_must_decrement_exactly_one(self):
        baseline = expected('submit')
        baseline['inventory']['pocket']['16']['count'] = 5
        for after in (None, 2, 3, 5, 6):
            use = intent('submit', expected=baseline)
            body = b'\x85\x10\0' if after is None else packet(item(16, 357, after))
            self.assertEqual(feed(use, body, 11), 'conflict')
        use = intent('submit', expected=baseline)
        self.assertIsNone(feed(use, packet(item(16, 357, 4)), 11))
        self.assertEqual(use.inventory()['pocket']['16']['count'], 4)

    def test_full_slot_records_not_just_resource_and_count(self):
        for field in ('item', 'option', 'option_level', 'duration', 'synergy', 'synergy_level'):
            use = intent()
            row = item(14, 354)
            row[field] += 1
            self.assertEqual(feed(use, packet(row), 11), 'conflict', field)
        use = intent()
        self.assertEqual(feed(use, bytes.fromhex('850f02'), 11), 'conflict')

    def test_unrelated_item_deletion_addition_or_equipment_drift(self):
        for body in (bytes.fromhex('850400'), packet(item(4, 5904, 2)), packet(item(70, 357))):
            self.assertEqual(feed(intent(), body, 11), 'conflict')
        for container, field in (('equipment', 'option'), ('pocket', 'count')):
            use = intent()
            inv = use.inventory()
            next(iter(inv[container].values()))[field] += 1
            self.assertEqual(use.observe(update(1), sequence=11, inventory=inv), 'conflict')

    def test_projection_mismatch_is_atomic_before_proof_and_sequence(self):
        for body in (receipts()[2], snapshot(expected()['inventory'])):
            use = intent()
            before = use.public(), use.inventory()
            inv = apply(use.inventory(), body)
            inv['pocket']['4']['option'] = 1
            with self.assertRaises(ValueError):
                use.observe(body, sequence=11, inventory=inv)
            self.assertEqual((use.public(), use.inventory()), before)
            # Same receive sequence remains available after the malformed attempt.
            self.assertEqual(feed(use, body, 11), 'unconfirmed' if body[0] == 0x68 else None)

    def test_noop_refresh_before_consumption_is_not_proof(self):
        use = intent()
        self.assertEqual(feed(use, packet(item(14, 354, 2)), 11), 'conflict')
        self.assertEqual(use.public()['observed']['consumed'], [])

    def test_duplicate_sequences_and_fresh_exact_duplicate_receipts(self):
        use = intent()
        body = receipts()[2]
        self.assertIsNone(feed(use, body, 11))
        before = use.public(), use.inventory()
        self.assertIsNone(use.observe(b'', sequence=11, inventory=None))
        self.assertIsNone(use.observe(b'', sequence=9, inventory=None))
        self.assertEqual((use.public(), use.inventory()), before)
        self.assertIsNone(feed(use, body, 12))
        self.assertEqual(len(use.public()['observed']['consumed']), 1)
        self.assertEqual(feed(use, b'\x85\x0e\0', 13), 'conflict')

    def test_duplicates_of_log_and_dialog_do_not_replace_missing_85(self):
        use = intent()
        for seq, body in enumerate([update(1), update(1), SAMPLES['accept'], SAMPLES['accept']], 11):
            self.assertIsNone(feed(use, body, seq))
        self.assertEqual(use.public()['observed']['consumed'], [])
        self.assertEqual(use.finish(), 'unconfirmed')

    def test_original_refusal_only_before_any_success_evidence(self):
        for has_leaf in (False, True):
            baseline = expected('submit')
            if not has_leaf:
                del baseline['inventory']['pocket']['16']
            use = intent('submit', expected=baseline)
            self.assertEqual(feed(use, SAMPLES['refusal'], 11), 'rejected')
            self.assertEqual(use.inventory(), baseline['inventory'])
        for prefix in (update(2), SAMPLES['submit'], b'\x85\x10\0'):
            use = intent('submit')
            feed(use, prefix, 11)
            self.assertEqual(feed(use, SAMPLES['refusal'], 12), 'conflict')
        self.assertEqual(feed(intent(), SAMPLES['refusal'], 11), 'conflict')

    def test_absent_leaf_success_text_and_log_never_confirm(self):
        baseline = expected('submit')
        del baseline['inventory']['pocket']['16']
        use = intent('submit', expected=baseline)
        self.assertIsNone(feed(use, update(2), 11))
        self.assertIsNone(feed(use, SAMPLES['submit'], 12))
        self.assertEqual(use.finish(), 'unconfirmed')
        use = intent('submit', expected=baseline)
        self.assertEqual(feed(use, b'\x85\x10\0', 11), 'conflict')

    def test_exact_target_log_and_dialog_identity_text_and_shape(self):
        bad_dialogs = [SAMPLES['submit'], SAMPLES['accept'].replace(b'\xa7\x03', b'\xa7\x04', 1),
            SAMPLES['accept'][:4] + b'\x01\0' + SAMPLES['accept'][6:],
            SAMPLES['accept'][:-1] + b' \0', b'\xa7\x03\0\0']
        for body in [update(1, 1), update(2), update(3), *bad_dialogs]:
            self.assertEqual(feed(intent(), body, 11), 'conflict')
        use = intent(npc=63)
        self.assertIsNone(feed(use, b'\xa7\x3f' + SAMPLES['accept'][2:], 11))

    def test_recovery_43_or_68_never_backfills_missing_receipt(self):
        for action in ('accept', 'submit'):
            for opcode in (0x43, 0x68):
                use = intent(action)
                feed(use, update(1 if action == 'accept' else 2), 11)
                feed(use, SAMPLES[action], 12)
                recovered = expected(action)['inventory']
                for body in receipts(action):
                    recovered = apply(recovered, body)
                body = (snapshot(recovered) if opcode == 0x68
                        else b'\x43\x01\0\x02\0' + bytes((1 if action == 'accept' else 2,)))
                inv = recovered if opcode == 0x68 else use.inventory()
                self.assertEqual(use.observe(body, sequence=13, inventory=inv), 'unconfirmed')
                self.assertEqual(use.public()['observed']['consumed'], [])
                self.assertEqual(use.inventory(), expected(action)['inventory'])

    def test_terminals_stable_under_late_contradiction_finish_and_bad_packets(self):
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            use = intent('submit')
            if status == 'confirmed':
                for seq, body in enumerate(receipts('submit'), 11):
                    feed(use, body, seq)
            elif status == 'rejected':
                feed(use, SAMPLES['refusal'], 11)
            else:
                use.finish(status)
            before = use.public(), use.inventory()
            self.assertEqual(use.observe(b'', sequence=False, inventory=None), status)
            self.assertEqual(use.finish('not-an-outcome'), status)
            self.assertEqual(feed(use, update(99), 100), status)
            self.assertEqual((use.public(), use.inventory()), before)

    def test_malformed_packets_and_snapshots_have_no_partial_mutation(self):
        bad = [b'', b'\x42', update(1) + b'\0', b'\x43', b'\x68',
               b'\x85', b'\x85\x50\0', b'\x85\x0f\x03', b'\x85\x0f\0\0',
               packet(item(14, 354))[:-1], b'\xa7', SAMPLES['accept'][:-1]]
        for body in bad:
            use = intent()
            before = use.public(), use.inventory()
            with self.assertRaises(ValueError, msg=body.hex()):
                use.observe(body, sequence=11, inventory=use.inventory())
            self.assertEqual((use.public(), use.inventory()), before)
        for invalid in (None, True, -1, 1.0, 2 ** 53):
            with self.assertRaises(ValueError):
                intent().observe(update(1), sequence=invalid, inventory=expected()['inventory'])

    def test_strict_expected_fields_types_and_occupied_records(self):
        for key, values in {'request_id': ['', True, 'a b', 'x' * 81],
                            'action': ['submit2', True, 1], 'npc': [-1, True, 64, 3.0],
                            'sequence': [-1, True, 2 ** 53, 0.0]}.items():
            for value in values:
                with self.assertRaises(ValueError, msg=f'{key}={value!r}'):
                    intent(**{key: value})
        for change in ('extra', 'gold_bool', 'quest_bool', 'quest_key', 'bag_extra',
                       'row_extra', 'count_bool', 'zero_count', 'zero_item', 'bad_key'):
            baseline = expected()
            if change == 'extra': baseline['extra'] = 0
            elif change == 'gold_bool': baseline['gold'] = True
            elif change == 'quest_bool': baseline['quests']['1'] = True
            elif change == 'quest_key': baseline['quests']['02'] = 1
            elif change == 'bag_extra': baseline['inventory']['other'] = {}
            elif change == 'row_extra': baseline['inventory']['pocket']['14']['extra'] = 0
            elif change == 'count_bool': baseline['inventory']['pocket']['14']['count'] = True
            elif change == 'zero_count': baseline['inventory']['pocket']['14']['count'] = 0
            elif change == 'zero_item': baseline['inventory']['pocket']['14']['item'] = 0
            elif change == 'bad_key': baseline['inventory']['pocket']['014'] = baseline['inventory']['pocket'].pop('14')
            with self.assertRaises(ValueError, msg=change): intent(expected=baseline)
        use = intent()
        inv = use.inventory()
        inv['pocket']['14']['count'] = True
        with self.assertRaises(ValueError): use.observe(update(1), sequence=11, inventory=inv)
        self.assertIsNone(use.public()['observed'])
        with self.assertRaises(ValueError): use.finish('confirmed')

    def test_accept_bead_gate_is_not_a_fabricated_server_refusal(self):
        for resource in (354, 355, 356):
            baseline = expected()
            baseline['inventory']['pocket'] = {k: v for k, v in baseline['inventory']['pocket'].items()
                                               if v['item'] != resource}
            with self.assertRaises(ValueError): intent(expected=baseline)
        baseline = expected()
        baseline['quests']['2'] = 0
        with self.assertRaises(ValueError): intent(expected=baseline)
        baseline = expected('submit')
        baseline['quests']['2'] = 2
        with self.assertRaises(ValueError): intent('submit', expected=baseline)

    def test_irrelevant_packet_checks_inventory_without_inventing_proof(self):
        use = intent()
        self.assertIsNone(feed(use, b'\xb6', 11))
        self.assertIsNone(use.public()['observed'])
        inv = use.inventory()
        del inv['pocket']['4']
        self.assertEqual(use.observe(b'\xb6', sequence=12, inventory=inv), 'conflict')


if __name__ == '__main__':
    unittest.main()
