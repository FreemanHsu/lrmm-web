"""T823 synthetic 319/201 evidence; no deployment, live RNG or save claims."""
import _paths
import copy
import itertools
import unittest

from enchant_profiles import enchant_capability, enchant_capabilities, enchant_target, ordinary_record
from equipment_enchant import EquipmentEnchant, enchant_result
from test_equipment_enchant import record


def target_record(item=201, slot=3):
    return dict(record(item, slot), option=1, option_level=1)


class OptionUpgradeProfileTests(unittest.TestCase):
    def test_exact_profiles_order_old_shape_and_independent_clones(self):
        fixed = dict(profile_id='refined-hit-stone-875-v1', material_item=875,
                     target_items=[201, 5910], quantity=1, option=1, option_level=1, random=False)
        random = dict(fixed, profile_id='ordinary-hit-stone-311-v1', material_item=311, random=True)
        upgrade = dict(fixed, profile_id='ordinary-option-upgrade-319-v1', material_item=319,
                       target_items=[201], option_level=2, random=True)
        attack = dict(fixed, profile_id='refined-attack-stone-876-v1', material_item=876, option=2)
        evasion = dict(fixed, profile_id='refined-evasion-stone-877-v1', material_item=877, option=4)
        strength = dict(fixed, profile_id='refined-strength-stone-878-v1', material_item=878, option=8)
        agility = dict(fixed, profile_id='refined-agility-stone-879-v1', material_item=879, option=16)
        accuracy = dict(fixed, profile_id='refined-accuracy-stone-880-v1', material_item=880, option=32)
        wisdom = dict(fixed, profile_id='refined-wisdom-stone-881-v1', material_item=881, option=64)
        expected = {'profiles': [fixed, random, upgrade, attack, evasion, strength, agility, accuracy, wisdom]}
        self.assertEqual(enchant_capabilities(), expected)
        self.assertEqual(enchant_capability(), fixed)
        public = enchant_capabilities()
        for profile in public['profiles']:
            profile['target_items'].append(999)
            profile['option_level'] = 9
        self.assertEqual(enchant_capabilities(), expected)
        for bad in (True, 319.0, '319', None, 320):
            with self.assertRaises(ValueError):
                enchant_capability(bad)
            self.assertFalse(enchant_target(target_record(), 3, bad))

    def test_material_specific_targets_preserve_ordinary_default(self):
        for item, option, level, material in itertools.product((201, 5910, 202), (0, 1, 2), (0, 1, 2), (875, 311, 319)):
            target = dict(record(item, 3), option=option, option_level=level)
            allowed = (item == 201 and (option, level) == (1, 1) if material == 319
                       else item in (201, 5910) and (option, level) == (0, 0))
            with self.subTest(item=item, option=option, level=level, material=material):
                self.assertEqual(enchant_target(target, 3, material), allowed)
                self.assertEqual(ordinary_record(target, 3), enchant_target(target, 3))
                if allowed:
                    EquipmentEnchant('match', 17, record(material, 17), 3, target)
                else:
                    with self.assertRaises(ValueError):
                        EquipmentEnchant('mismatch', 17, record(material, 17), 3, target)

    def test_complete_strict_material_and_target_records(self):
        for is_material in (False, True):
            valid = record(319, 17, 2) if is_material else target_record()
            cases = [None, {}, dict(valid, extra=0), dict(valid, slot=18), dict(valid, item=320)]
            cases += [{k: v for k, v in valid.items() if k != missing} for missing in valid]
            cases += [dict(valid, **{k: float(v)}) for k, v in valid.items()]
            cases += [dict(valid, **{k: bool(v)}) for k, v in valid.items()]
            cases += [dict(valid, **{k: 1}) for k in ('duration', 'synergy', 'synergy_level')]
            cases += [dict(valid, count=n) for n in ((0, -1, 1000) if is_material else (0, 2, 999))]
            if is_material:
                cases += [dict(valid, **{k: 1}) for k in ('option', 'option_level')]
            for bad in cases:
                with self.subTest(material=is_material, bad=bad), self.assertRaises(ValueError):
                    EquipmentEnchant('strict', 17, bad if is_material else record(319, 17),
                                     3, target_record() if is_material else bad)
            for slot in (True, 3.0, '3', -1, 80):
                self.assertFalse(enchant_target(target_record(), slot, 319))


class OptionUpgradeTests(unittest.TestCase):
    def make(self, count=2):
        material, target = record(319, 17, count), target_record()
        return EquipmentEnchant('upgrade', 17, material, 3, target), {'17': material, '3': target}

    def after_target(self, code):
        return {1: dict(target_record(), option_level=2), 2: target_record(),
                3: None, 4: record(201, 3)}[code]

    def event(self, intent, pocket, code, event):
        if event == 'result':
            return intent.observe_result(pocket, enchant_result(bytes((196, code, 0, 3))
                                         if code == 1 else bytes((196, code, 0))))
        slot = 17 if event == 'material' else 3
        value = intent.public()['expected_after']['material'] if event == 'material' else self.after_target(code)
        if value is None:
            pocket.pop(str(slot), None)
        else:
            pocket[str(slot)] = copy.deepcopy(value)
        return intent.observe(pocket, slot)

    def test_four_outcomes_every_receipt_order_count_and_partial_duplicate(self):
        for code, count, order in itertools.product(range(1, 5), (1, 2, 999), itertools.permutations(('material', 'target', 'result'))):
            with self.subTest(code=code, count=count, order=order):
                intent, pocket = self.make(count)
                for index, event in enumerate(order):
                    status = 'confirmed' if index == 2 else None
                    self.assertEqual(self.event(intent, pocket, code, event), status)
                    before = intent.public()
                    self.assertEqual(self.event(intent, pocket, code, event), status)
                    self.assertEqual(intent.public(), before)
                public = intent.public()
                self.assertEqual(public['observed'], dict(material=True, target=True,
                                 result=dict(result=code, target_slot=3 if code == 1 else None)))
                self.assertEqual(public['expected_after'], dict(material=pocket.get('17'), target=self.after_target(code)))
                for other in range(5):
                    self.event(intent, pocket, other, 'result')
                self.assertEqual(intent.public(), public)

    def test_original_destroy_order_with_repeated_empty85(self):
        intent, pocket = self.make()
        for event, status in zip(('target', 'material', 'result', 'target'), (None, None, 'confirmed', 'confirmed')):
            self.assertEqual(self.event(intent, pocket, 3, event), status)

    def test_each_missing_receipt_and_all_incomplete_full68_never_backfill(self):
        events = ('material', 'target', 'result')
        for code, size in itertools.product(range(1, 5), range(3)):
            for partial in itertools.combinations(events, size):
                for retire in ('full', 'timeout'):
                    with self.subTest(code=code, partial=partial, retire=retire):
                        intent, pocket = self.make()
                        for event in partial:
                            self.assertIsNone(self.event(intent, pocket, code, event))
                        observed = intent.public()['observed']
                        complete = {'17': record(319, 17)}
                        if self.after_target(code) is not None:
                            complete['3'] = self.after_target(code)
                        status = intent.observe(complete, full=True) if retire == 'full' else intent.finish('unconfirmed')
                        self.assertEqual(status, 'unconfirmed')
                        self.assertEqual(intent.public()['observed'], observed)
                        for event in events:
                            self.assertEqual(self.event(intent, pocket, code, event), 'unconfirmed')

    def test_unchanged_and_unrelated_updates_do_not_supply_target_receipt(self):
        for code in range(1, 5):
            intent, pocket = self.make()
            self.event(intent, pocket, code, 'material')
            self.event(intent, pocket, code, 'result')
            target = self.after_target(code)
            if target is None:
                pocket.pop('3')
            else:
                pocket['3'] = target
            for slot in (None, 0, 17, 79):
                self.assertIsNone(intent.observe(pocket, slot))
                self.assertFalse(intent.public()['observed']['target'])
            self.assertEqual(intent.observe(pocket, 3), 'confirmed')

    def test_before85_does_not_supply_changed_target_receipt(self):
        for code in (1, 3, 4):
            intent, pocket = self.make()
            intent.observe(pocket, 3)
            self.event(intent, pocket, code, 'material')
            self.assertIsNone(self.event(intent, pocket, code, 'result'))
            self.assertFalse(intent.public()['observed']['target'])
            self.assertEqual(self.event(intent, pocket, code, 'target'), 'confirmed')

    def test_contradictory_results_and_changed_candidates_lock_conflict(self):
        for first, second in itertools.permutations(range(1, 5), 2):
            intent, pocket = self.make()
            self.event(intent, pocket, first, 'result')
            self.assertEqual(self.event(intent, pocket, second, 'result'), 'conflict')
            self.assertEqual(intent.public()['observed']['result']['result'], second)
            for candidate in range(1, 5):
                self.assertEqual(self.event(intent, pocket, candidate, 'target'), 'conflict')
            if first != 2:
                intent, pocket = self.make()
                self.event(intent, pocket, first, 'target')
                self.assertEqual(self.event(intent, pocket, second, 'result'), 'conflict')
                intent, pocket = self.make()
                self.event(intent, pocket, first, 'target')
                self.assertEqual(self.event(intent, pocket, second, 'target'), 'conflict')

    def test_refusal_wrong_slot_and_wrong_material_decrement(self):
        for code in range(1, 5):
            for event in ('material', 'target'):
                intent, pocket = self.make()
                self.event(intent, pocket, code, event)
                self.assertEqual(self.event(intent, pocket, 0, 'result'),
                                 'rejected' if code == 2 and event == 'target' else 'conflict')
        intent, pocket = self.make()
        self.assertEqual(intent.observe_result(pocket, dict(result=1, target_slot=17)), 'conflict')
        for bad in (None, record(319, 17, 3), record(319, 17, 0), record(311, 17, 1)):
            intent, pocket = self.make()
            if bad is None:
                pocket.pop('17')
            else:
                pocket['17'] = bad
            self.assertEqual(intent.observe(pocket, 17), 'conflict')

    def test_result4_is_strict_and_never_accepted_by_old_profiles(self):
        self.assertEqual(enchant_result(bytes.fromhex('c40400')), dict(result=4, target_slot=None))
        for raw in ('c404', 'c4040003', 'c40401', 'c40500', 'c4ff00'):
            with self.assertRaises(ValueError):
                enchant_result(bytes.fromhex(raw))
        for material, target in itertools.product((875, 311), (201, 5910)):
            m, t = record(material, 17, 2), record(target, 3)
            intent = EquipmentEnchant('old', 17, m, 3, t)
            pocket = {'17': dict(m, count=1), '3': t}
            intent.observe(pocket, 17)
            intent.observe(pocket, 3)
            self.assertEqual(intent.observe_result(pocket, dict(result=4, target_slot=None)), 'conflict')
            self.assertEqual(intent.public()['status'], 'conflict')
        for result in (dict(result=4, target_slot=3), dict(result=5, target_slot=None),
                       dict(result=4.0, target_slot=None), dict(result=True, target_slot=3)):
            intent, pocket = self.make()
            before = intent.public()
            with self.assertRaises(ValueError):
                intent.observe_result(pocket, result)
            self.assertEqual(intent.public(), before)

    def test_malformed_candidate_targets_and_material_reversion_conflict(self):
        for code in (1, 2, 4):
            valid = self.after_target(code)
            invalid = [None, {}, dict(valid, extra=0), dict(valid, slot=4),
                       dict(valid, count=2), dict(valid, item=5910)]
            invalid += [dict(valid, **{k: 1}) for k in ('duration', 'synergy', 'synergy_level')]
            invalid += [dict(valid, **{k: float(v)}) for k, v in valid.items()]
            invalid += [dict(valid, **{k: bool(v)}) for k, v in valid.items()]
            for bad in invalid:
                intent, pocket = self.make()
                pocket['3'] = bad
                before = copy.deepcopy(pocket)
                self.assertEqual(intent.observe(pocket, 3), 'conflict')
                self.assertEqual(pocket, before)
        intent, pocket = self.make()
        self.event(intent, pocket, 4, 'material')
        pocket['17'] = record(319, 17, 2)
        self.assertEqual(intent.observe(pocket, 17), 'conflict')


if __name__ == '__main__':
    unittest.main()
