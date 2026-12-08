"""T793 synthetic protocol/state observations; no live or save claims."""
import _paths
import copy
import itertools
import unittest

from equipment_enchant import EquipmentEnchant, enchant_request, enchant_result


def record(number, slot, count=1):
    return dict(slot=slot, item=number, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


class EnchantCodecTests(unittest.TestCase):
    def test_c3_exact_target_material_order_and_slot_boundaries(self):
        self.assertEqual(enchant_request(3, 17), bytes.fromhex('c3000311'))
        for target in range(80):
            material = (target + 1) % 80
            self.assertEqual(enchant_request(target, material),
                             bytes((0xC3, 0, target, material)))
            with self.assertRaises(ValueError):
                enchant_request(target, target)
        for bad in (-1, 80, 255, True, False, 0.0, '0', None):
            with self.assertRaises(ValueError):
                enchant_request(bad, 17)
            with self.assertRaises(ValueError):
                enchant_request(3, bad)

    def test_c4_exact_success_and_refusal_clone_no_mutation(self):
        for slot in range(80):
            for body in (bytes((0xC4, 1, 0, slot)), bytearray((0xC4, 1, 0, slot))):
                before = copy.deepcopy(body)
                self.assertEqual(enchant_result(body), {'result': 1, 'target_slot': slot})
                result = enchant_result(body)
                result['target_slot'] = -1
                self.assertEqual(enchant_result(body)['target_slot'], slot)
                self.assertEqual(body, before)
        for body in (b'\xc4\x00\x00', bytearray((0xC4, 0, 0))):
            self.assertEqual(enchant_result(body), {'result': 0, 'target_slot': None})

    def test_c4_rejects_unknown_kind_result_type_length_or_slot(self):
        bodies = [None, 'c4010003', [0xC4, 1, 0, 3], memoryview(b'\xc4\x00\x00'),
                  b'', b'\xc4', b'\xc4\x01', b'\xc4\x01\x00',
                  b'\xc4\x00\x00\x00', b'\xc4\x01\x00\x03\x00',
                  b'\xc3\x01\x00\x03']
        bodies += [bytes((0xC4, 1, kind, 3)) for kind in range(1, 256)]
        bodies += [bytes((0xC4, 0, kind)) for kind in range(1, 256)]
        bodies += [bytes((0xC4, result, 0, 3)) for result in range(2, 256)]
        bodies += [bytes((0xC4, 1, 0, slot)) for slot in range(80, 256)]
        for body in bodies:
            with self.subTest(body=body), self.assertRaises(ValueError):
                enchant_result(body)


class EquipmentEnchantTests(unittest.TestCase):
    def make(self, count=1, target=201):
        material, item = record(875, 17, count), record(target, 3)
        return (EquipmentEnchant('enchant-test', 17, material, 3, item),
                {'17': material, '3': item})

    def apply(self, intent, pocket, event):
        if event == 'result':
            return intent.observe_result(pocket, enchant_result(bytes.fromhex('c4010003')))
        after = intent.public()['expected_after'][event]
        slot = 17 if event == 'material' else 3
        if after is None:
            pocket.pop(str(slot), None)
        else:
            pocket[str(slot)] = after
        return intent.observe(pocket, slot)

    def test_exact_public_shape_and_readonly_properties(self):
        intent, pocket = self.make()
        self.assertEqual(intent.public(), dict(
            kind='enchant_item', request_id='enchant-test',
            profile_id='refined-hit-stone-875-v1', material_slot=17,
            material=pocket['17'], target_slot=3, target=pocket['3'], status='pending',
            expected_after={'material': None, 'target': dict(pocket['3'], option=1, option_level=1)},
            observed={'material': False, 'target': False, 'result': None}))
        self.assertEqual((intent.request_id, intent.material_slot, intent.target_slot),
                         ('enchant-test', 17, 3))
        for name in ('request_id', 'material_slot', 'target_slot'):
            with self.assertRaises(AttributeError):
                setattr(intent, name, None)

    def test_original_order_and_all_permutations_both_targets_stack_and_clear(self):
        orders = [('material', 'result', 'target')]
        orders += list(itertools.permutations(('material', 'target', 'result')))
        for target, count, order in itertools.product((201, 5910), (1, 2, 999), orders):
            with self.subTest(target=target, count=count, order=order):
                intent, pocket = self.make(count, target)
                for index, event in enumerate(order):
                    result = self.apply(intent, pocket, event)
                    self.assertEqual(result, 'confirmed' if index == 2 else None)
                self.assertEqual(intent.public()['observed'], {
                    'material': True, 'target': True,
                    'result': {'result': 1, 'target_slot': 3}})
                self.assertEqual(pocket.get('17'),
                                 record(875, 17, count - 1) if count > 1 else None)

    def test_each_missing_receipt_stays_pending_then_unconfirmed(self):
        for missing in ('material', 'target', 'result'):
            intent, pocket = self.make()
            for event in ('material', 'result', 'target'):
                if event != missing:
                    self.assertIsNone(self.apply(intent, pocket, event))
            self.assertEqual(intent.public()['status'], 'pending')
            self.assertEqual(intent.finish('unconfirmed'), 'unconfirmed')
            self.assertEqual(self.apply(intent, pocket, missing), 'unconfirmed')

    def test_unrelated_85_or_c4_cannot_supply_missing_slot_proof(self):
        for missing in ('material', 'target'):
            intent, pocket = self.make(2)
            other = 'target' if missing == 'material' else 'material'
            self.apply(intent, pocket, other)
            slot = 17 if missing == 'material' else 3
            pocket[str(slot)] = intent.public()['expected_after'][missing]
            for wrong_slot in (None, 0, 79):
                self.assertIsNone(intent.observe(pocket, wrong_slot))
            self.assertIsNone(self.apply(intent, pocket, 'result'))
            self.assertFalse(intent.public()['observed'][missing])
            self.assertEqual(intent.observe(pocket, slot), 'confirmed')

    def test_unchanged_slot_updates_and_success_only_are_not_asset_proof(self):
        intent, pocket = self.make()
        for slot in (3, 17, None, 79):
            self.assertIsNone(intent.observe(pocket, slot))
        self.assertIsNone(self.apply(intent, pocket, 'result'))
        self.assertFalse(intent.public()['observed']['material'])
        self.assertFalse(intent.public()['observed']['target'])

    def test_duplicate_partial_and_final_receipts_are_idempotent(self):
        for first in ('material', 'target', 'result'):
            intent, pocket = self.make(2)
            self.apply(intent, pocket, first)
            before = intent.public()
            for _ in range(3):
                self.assertIsNone(self.apply(intent, pocket, first))
                self.assertEqual(intent.public(), before)
            for event in ('material', 'target', 'result'):
                if event != first:
                    self.apply(intent, pocket, event)
            before = intent.public()
            for event in ('material', 'target', 'result'):
                self.assertEqual(self.apply(intent, pocket, event), 'confirmed')
            self.assertEqual(intent.public(), before)

    def test_refusal_without_changes_rejected_with_any_changes_conflict(self):
        refusal = enchant_result(bytes.fromhex('c40000'))
        for changes in ((), ('material',), ('target',), ('material', 'target')):
            for proved in (False, True):
                intent, pocket = self.make(2)
                for name in changes:
                    if proved:
                        self.apply(intent, pocket, name)
                    else:
                        slot = '17' if name == 'material' else '3'
                        pocket[slot] = intent.public()['expected_after'][name]
                self.assertEqual(intent.observe_result(pocket, refusal),
                                 'conflict' if changes else 'rejected')
                self.assertEqual(intent.public()['observed']['result'], refusal)

    def test_wrong_success_slot_and_contradictory_c4_conflict(self):
        intent, pocket = self.make()
        wrong = {'result': 1, 'target_slot': 17}
        self.assertEqual(intent.observe_result(pocket, wrong), 'conflict')
        self.assertEqual(intent.public()['observed']['result'], wrong)
        intent, pocket = self.make()
        self.apply(intent, pocket, 'result')
        self.assertEqual(intent.observe_result(pocket, {'result': 0, 'target_slot': None}),
                         'conflict')

    def test_asset_replacements_malformed_records_and_wrong_decrement_conflict(self):
        for name, slot in (('material', '17'), ('target', '3')):
            intent, pocket = self.make(3)
            base = pocket[slot]
            changes = [None, {}, dict(base, extra=0), dict(base, slot=18),
                       dict(base, item=876), dict(base, count=0), dict(base, count=4)]
            changes += [dict(base, **{key: 2}) for key in
                        ('option', 'option_level', 'duration', 'synergy', 'synergy_level')]
            changes += [dict(base, **{key: float(value)}) for key, value in base.items()]
            changes += [dict(base, **{key: bool(value)}) for key, value in base.items()]
            if name == 'material':
                changes.append(dict(base, count=1))  # Must consume exactly one.
            for changed, observer in itertools.product(changes, ('slot', 'result')):
                intent, pocket = self.make(3)
                pocket[slot] = changed
                before = copy.deepcopy(pocket)
                result = (intent.observe(pocket, int(slot)) if observer == 'slot'
                          else self.apply(intent, pocket, 'result'))
                self.assertEqual(result, 'conflict', (name, changed, observer))
                self.assertEqual(pocket, before)

    def test_missing_target_or_premature_material_clear_conflicts(self):
        for count, slot in ((1, '3'), (2, '17')):
            intent, pocket = self.make(count)
            del pocket[slot]
            self.assertEqual(intent.observe(pocket, int(slot)), 'conflict')

    def test_observed_asset_cannot_revert_even_without_matching_85_proof(self):
        for name, slot in (('material', '17'), ('target', '3')):
            for proved in (False, True):
                intent, pocket = self.make(2)
                original = pocket[slot]
                pocket[slot] = intent.public()['expected_after'][name]
                intent.observe(pocket, int(slot) if proved else 79)
                pocket[slot] = original
                self.assertEqual(intent.observe(pocket, 79), 'conflict')

    def test_full68_retires_every_incomplete_evidence_combination(self):
        events = ('material', 'target', 'result')
        for size in range(3):
            for partial in itertools.combinations(events, size):
                intent, pocket = self.make()
                for event in partial:
                    self.apply(intent, pocket, event)
                observed = intent.public()['observed']
                complete_pocket = {'3': intent.public()['expected_after']['target']}
                self.assertEqual(intent.observe(complete_pocket, full=True), 'unconfirmed')
                self.assertEqual(intent.public()['observed'], observed)
                for event in events:
                    self.assertEqual(self.apply(intent, pocket, event), 'unconfirmed')

    def test_terminal_states_ignore_late_inputs_and_never_change(self):
        for terminal in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            intent, pocket = self.make()
            if terminal == 'confirmed':
                for event in ('material', 'result', 'target'):
                    self.apply(intent, pocket, event)
            elif terminal == 'rejected':
                intent.observe_result(pocket, {'result': 0, 'target_slot': None})
            else:
                intent.finish(terminal)
            before = intent.public()
            self.assertEqual(intent.observe(None, True, 1), terminal)
            self.assertEqual(intent.observe_result(None, []), terminal)
            self.assertEqual(intent.finish('conflict'), terminal)
            self.assertEqual(intent.finish('unconfirmed'), terminal)
            self.assertEqual(intent.public(), before)

    def test_constructor_rejects_incomplete_or_nonordinary_records(self):
        for material in (True, False):
            base = record(875, 17, 2) if material else record(201, 3)
            cases = [None, {}, dict(base, extra=0), dict(base, item=319), dict(base, slot=18)]
            cases += [dict(base, **{key: 1}) for key in
                      ('option', 'option_level', 'duration', 'synergy', 'synergy_level')]
            cases += [{key: value for key, value in base.items() if key != missing}
                      for missing in base]
            cases += [dict(base, **{key: float(value)}) for key, value in base.items()]
            cases += [dict(base, **{key: bool(value)}) for key, value in base.items()]
            cases += [dict(base, count=count) for count in
                      ((0, 1000, -1, '1') if material else (0, 2, 999, -1, '1'))]
            for bad in cases:
                with self.subTest(material=material, bad=bad), self.assertRaises(ValueError):
                    EquipmentEnchant('test', 17, bad if material else record(875, 17),
                                     3, record(201, 3) if material else bad)

    def test_constructor_rejects_id_and_slots(self):
        for request_id in (None, 1, True, '', 'a b', '中文', 'a' * 81):
            with self.assertRaises(ValueError):
                EquipmentEnchant(request_id, 17, record(875, 17), 3, record(201, 3))
        for slot in (-1, 80, True, 3.0, '3', None):
            with self.assertRaises(ValueError):
                EquipmentEnchant('test', slot, record(875, 17), 3, record(201, 3))
            with self.assertRaises(ValueError):
                EquipmentEnchant('test', 17, record(875, 17), slot, record(201, 3))
        with self.assertRaises(ValueError):
            EquipmentEnchant('test', 3, record(875, 3), 3, record(201, 3))

    def test_pending_invalid_calls_are_atomic(self):
        pockets = [None, [], {17: record(875, 17)}, {'017': None}, {'80': None}]
        calls = [lambda i, p=p: i.observe(p, 17) for p in pockets]
        calls += [lambda i, p=p: i.observe_result(p, {'result': 0, 'target_slot': None})
                  for p in pockets]
        calls += [lambda i, s=s: i.observe({}, s) for s in (-1, 80, True, 3.0, '3')]
        calls += [lambda i, f=f: i.observe({}, full=f) for f in (None, 1, 'true')]
        results = [None, [], {}, {'result': 1}, {'result': 0, 'target_slot': None, 'extra': 0},
                   {'result': 0, 'target_slot': 3}, {'result': 1, 'target_slot': None}]
        results += [{'result': value, 'target_slot': 3} for value in (True, False, 1.0, -1, 2, '1')]
        results += [{'result': 1, 'target_slot': value} for value in (True, 3.0, -1, 80, '3')]
        calls += [lambda i, r=r: i.observe_result({}, r) for r in results]
        calls += [lambda i, s=s: i.finish(s) for s in ('pending', 'confirmed', 'rejected', None, [])]
        for call in calls:
            intent, pocket = self.make()
            self.apply(intent, pocket, 'result')
            before = intent.public()
            with self.assertRaises(ValueError):
                call(intent)
            self.assertEqual(intent.public(), before)

    def test_constructor_public_observation_inputs_do_not_alias_or_mutate(self):
        intent, pocket = self.make(2)
        before = intent.public()
        pocket['17']['count'] = 50
        pocket['3']['option'] = 20
        public = intent.public()
        public['material']['count'] = 5
        public['target']['option'] = 7
        public['expected_after']['material']['count'] = 5
        public['expected_after']['target']['option'] = 7
        public['observed']['material'] = True
        self.assertEqual(intent.public(), before)
        intent, pocket = self.make(2)
        result = {'result': 1, 'target_slot': 3}
        pocket_before, result_before = copy.deepcopy(pocket), copy.deepcopy(result)
        intent.observe(pocket, 17)
        intent.observe_result(pocket, result)
        self.assertEqual(pocket, pocket_before)
        self.assertEqual(result, result_before)
        result['target_slot'] = 79
        public = intent.public()
        public['observed']['result']['target_slot'] = 79
        self.assertEqual(intent.public()['observed']['result'], result_before)


if __name__ == '__main__':
    unittest.main()
