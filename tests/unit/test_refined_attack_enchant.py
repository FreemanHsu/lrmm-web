"""T1159: actual model and Standalone adapters, synthetic packets/no live I/O."""
import _paths
import copy
import itertools
import unittest

from enchant_profiles import enchant_capability, enchant_capabilities, enchant_target, ordinary_record
from equipment_enchant import EquipmentEnchant, enchant_result
from test_equipment_enchant import record
import test_equipment_enchant_session as original


def make(count=1, target=201):
    material, item = record(876, 17, count), record(target, 3)
    return EquipmentEnchant('attack-offline', 17, material, 3, item), {'17': material, '3': item}


def observe(intent, pocket, event):
    if event == 'result':
        return intent.observe_result(pocket, enchant_result(bytes.fromhex('c4010003')))
    slot = 17 if event == 'material' else 3
    after = intent.public()['expected_after'][event]
    if after is None:
        pocket.pop(str(slot), None)
    else:
        pocket[str(slot)] = after
    return intent.observe(pocket, slot)


class RefinedAttackModelTests(unittest.TestCase):
    def test_exact_appended_profile_and_ordinary_bounds(self):
        expected = dict(profile_id='refined-attack-stone-876-v1', material_item=876,
                        target_items=[201, 5910], quantity=1, option=2, option_level=1, random=False)
        self.assertEqual(enchant_capability(876), expected)
        self.assertEqual([p['material_item'] for p in enchant_capabilities()['profiles']], [875, 311, 319, 876, 877, 878, 879, 880, 881])
        public = enchant_capability(876)
        public['target_items'].clear()
        self.assertEqual(enchant_capability(876), expected)
        for count in (1, 2, 999):
            self.assertTrue(ordinary_record(record(876, 17, count), 17, True))
        for bad in (True, 876.0, '876', 882):
            with self.assertRaises(ValueError):
                enchant_capability(bad)
        for target in (170, 876, 202):
            self.assertFalse(enchant_target(record(target, 3), 3, 876))
            with self.assertRaises(ValueError):
                make(target=target)
        for patch in ({'count': 0}, {'count': 1000}, {'count': True}, {'duration': 1},
                      {'synergy': 1}, {'option': 1}, {'option_level': 1}, {'synergy_level': 1}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                EquipmentEnchant('bad', 17, dict(record(876, 17), **patch), 3, record(201, 3))
        for patch in ({'count': 2}, {'option': 1}, {'option_level': 1}, {'duration': 1},
                      {'synergy': 1}, {'synergy_level': 1}, {'count': True}):
            self.assertFalse(enchant_target(dict(record(201, 3), **patch), 3, 876))

    def test_three_receipts_both_targets_counts_and_terminal_latch(self):
        for target, count in itertools.product((201, 5910), (1, 2, 999)):
            with self.subTest(target=target, count=count):
                intent, pocket = make(count, target)
                self.assertEqual(intent.public()['expected_after']['target'], dict(record(target, 3), option=2, option_level=1))
                for index, event in enumerate(('material', 'result', 'target')):
                    self.assertEqual(observe(intent, pocket, event), 'confirmed' if index == 2 else None)
                frozen = intent.public()
                self.assertEqual(pocket.get('17'), record(876, 17, count - 1) if count > 1 else None)
                for event in ('target', 'result', 'material'):
                    self.assertEqual(observe(intent, pocket, event), 'confirmed')
                self.assertEqual(intent.public(), frozen)

    def test_wrong_option_random_results_and_decrement_conflict(self):
        for code in (2, 3, 4):
            intent, pocket = make()
            self.assertEqual(intent.observe_result(pocket, enchant_result(bytes((0xc4, code, 0)))), 'conflict')
        for patch in ({'option': 1, 'option_level': 1}, {'option': 2, 'option_level': 2}):
            intent, pocket = make()
            pocket['3'] = dict(pocket['3'], **patch)
            self.assertEqual(intent.observe(pocket, 3), 'conflict')
        intent, pocket = make(3)
        pocket['17']['count'] = 1
        self.assertEqual(intent.observe(pocket, 17), 'conflict')

    def test_each_missing_receipt_full_snapshot_and_late_packets_do_not_confirm(self):
        for missing in ('material', 'target', 'result'):
            intent, pocket = make(2)
            for event in ('material', 'result', 'target'):
                if event != missing:
                    self.assertIsNone(observe(intent, pocket, event))
            expected = intent.public()['expected_after']
            complete = {'17': expected['material'], '3': expected['target']}
            before = intent.public()['observed']
            self.assertEqual(intent.observe(complete, full=True), 'unconfirmed')
            self.assertEqual(intent.public()['observed'], before)
            self.assertEqual(observe(intent, pocket, missing), 'unconfirmed')

    def test_refusal_only_without_changes(self):
        for partial in (False, True):
            intent, pocket = make()
            if partial:
                observe(intent, pocket, 'material')
            self.assertEqual(intent.observe_result(pocket, enchant_result(b'\xc4\0\0')),
                             'conflict' if partial else 'rejected')


class RefinedAttackSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await original.EquipmentEnchantSessionTests.asyncSetUp(self)
        self.material['item'] = 876
        self.obj['expected_material'] = copy.deepcopy(self.material)
        self.b.world['inventory']['pocket']['18'] = copy.deepcopy(self.material)

    asyncTearDown = original.EquipmentEnchantSessionTests.asyncTearDown
    fresh = original.EquipmentEnchantSessionTests.fresh
    update = original.EquipmentEnchantSessionTests.update
    result = original.EquipmentEnchantSessionTests.result
    use = original.EquipmentEnchantSessionTests.use
    change_context = original.EquipmentEnchantSessionTests.change_context

    async def receipt(self, kind):
        if kind == 'target':
            await self.b.on_packet(self.update(19, dict(self.target, option=2, option_level=1)), 100)
        else:
            await original.EquipmentEnchantSessionTests.receipt(self, kind)

    # Execute the existing actual API/dispatcher/write-guard tests with876 sources.
    test_three_actual_receipts = original.EquipmentEnchantSessionTests.test_both_targets_all_three_receipt_orders_and_duplicate_id
    test_last_material_clear = original.EquipmentEnchantSessionTests.test_last_material_consumption_clears_slot
    test_prewrite_owner_and_source_guard = original.EquipmentEnchantSessionTests.test_write_guard_rechecks_both_sources_death_and_all_owner_coordinates
    test_old_owner_epoch_evidence_ignored = original.EquipmentEnchantSessionTests.test_replaced_owner_cannot_receive_old_evidence_or_unknown_c4_recovery
    test_request_lock_epoch_guard = original.EquipmentEnchantSessionTests.test_epoch_rechecked_after_request_lock_wait
    test_shared_mutex = original.EquipmentEnchantSessionTests.test_shared_inventory_mutex_and_id_namespace

    async def test_actual_random_c4_and_wrong_option_rejected(self):
        for code in (2, 3, 4):
            await self.fresh()
            await self.use()
            await self.b.on_packet(bytes((0xc4, code, 0)), 100)
            self.assertEqual(self.result()['status'], 'conflict')
            self.assertEqual(self.sent, [bytes.fromhex('c3001312')])
        await self.fresh()
        await self.use()
        await self.b.on_packet(self.update(19, dict(self.target, option=1, option_level=1)), 100)
        self.assertEqual(self.result()['status'], 'conflict')
