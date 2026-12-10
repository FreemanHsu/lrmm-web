"""T1192: actual model and Standalone adapters, synthetic packets/no live I/O."""
import _paths
import copy
import itertools
import unittest

from enchant_profiles import enchant_capability, enchant_capabilities, enchant_target, ordinary_record
from equipment_enchant import EquipmentEnchant, enchant_result
from test_equipment_enchant import record
import test_equipment_enchant_session as original


def make(count=1, target=201):
    material, item = record(877, 17, count), record(target, 3)
    return EquipmentEnchant('evasion-offline', 17, material, 3, item), {'17': material, '3': item}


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


class RefinedEvasionModelTests(unittest.TestCase):
    def test_exact_appended_profile_and_ordinary_bounds(self):
        expected = dict(profile_id='refined-evasion-stone-877-v1', material_item=877,
                        target_items=[201, 5910], quantity=1, option=4, option_level=1, random=False)
        self.assertEqual(enchant_capability(877), expected)
        self.assertEqual([p['material_item'] for p in enchant_capabilities()['profiles']], [875, 311, 319, 876, 877, 878, 879, 880, 881])
        public = enchant_capability(877)
        public['target_items'].clear()
        self.assertEqual(enchant_capability(877), expected)
        for count in (1, 2, 999):
            self.assertTrue(ordinary_record(record(877, 17, count), 17, True))
        for bad in (True, 877.0, '877', 882):
            with self.assertRaises(ValueError):
                enchant_capability(bad)
        for target in (170, 877, 202):
            self.assertFalse(enchant_target(record(target, 3), 3, 877))
            with self.assertRaises(ValueError):
                make(target=target)
        for patch in ({'count': 0}, {'count': 1000}, {'count': True}, {'duration': 1},
                      {'synergy': 1}, {'option': 1}, {'option_level': 1}, {'synergy_level': 1}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                EquipmentEnchant('bad', 17, dict(record(877, 17), **patch), 3, record(201, 3))
        for patch in ({'count': 2}, {'option': 1}, {'option_level': 1}, {'duration': 1},
                      {'synergy': 1}, {'synergy_level': 1}, {'count': True}):
            self.assertFalse(enchant_target(dict(record(201, 3), **patch), 3, 877))

    def test_three_receipts_both_targets_counts_and_terminal_latch(self):
        for target, count in itertools.product((201, 5910), (1, 2, 999)):
            with self.subTest(target=target, count=count):
                intent, pocket = make(count, target)
                self.assertEqual(intent.public()['expected_after']['target'], dict(record(target, 3), option=4, option_level=1))
                for index, event in enumerate(('material', 'result', 'target')):
                    self.assertEqual(observe(intent, pocket, event), 'confirmed' if index == 2 else None)
                frozen = intent.public()
                self.assertEqual(pocket.get('17'), record(877, 17, count - 1) if count > 1 else None)
                for event in ('target', 'result', 'material'):
                    self.assertEqual(observe(intent, pocket, event), 'confirmed')
                self.assertEqual(intent.public(), frozen)

    def test_wrong_option_random_results_and_decrement_conflict(self):
        for code in (2, 3, 4):
            intent, pocket = make()
            self.assertEqual(intent.observe_result(pocket, enchant_result(bytes((0xc4, code, 0)))), 'conflict')
        for patch in ({'option': 1, 'option_level': 1}, {'option': 2, 'option_level': 1}, {'option': 8, 'option_level': 1}, {'option': 4, 'option_level': 2}):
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


class RefinedEvasionSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await original.EquipmentEnchantSessionTests.asyncSetUp(self)
        self.material['item'] = 877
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
            await self.b.on_packet(self.update(19, dict(self.target, option=4, option_level=1)), 100)
        else:
            await original.EquipmentEnchantSessionTests.receipt(self, kind)

    # Execute the existing actual API/dispatcher/write-guard tests with877 sources.
    test_three_actual_receipts = original.EquipmentEnchantSessionTests.test_both_targets_all_three_receipt_orders_and_duplicate_id
    test_last_material_clear = original.EquipmentEnchantSessionTests.test_last_material_consumption_clears_slot
    test_prewrite_owner_and_source_guard = original.EquipmentEnchantSessionTests.test_write_guard_rechecks_both_sources_death_and_all_owner_coordinates
    test_old_owner_epoch_evidence_ignored = original.EquipmentEnchantSessionTests.test_replaced_owner_cannot_receive_old_evidence_or_unknown_c4_recovery
    test_request_lock_epoch_guard = original.EquipmentEnchantSessionTests.test_epoch_rechecked_after_request_lock_wait
    test_shared_mutex = original.EquipmentEnchantSessionTests.test_shared_inventory_mutex_and_id_namespace

    test_late_terminal_receipts = original.EquipmentEnchantSessionTests.test_late_c4_and_85_cannot_rewrite_any_terminal_receipt
    test_disconnect_history = original.EquipmentEnchantSessionTests.test_disconnect_history_new_entry_cannot_replay_or_backfill
    test_strict_api_sources = original.EquipmentEnchantSessionTests.test_strict_api_inputs_and_stale_sources_are_zero_write

    async def test_matching_full_68_cannot_supply_missing_ack(self):
        for present in (('material', 'target'), ('result',)):
            await self.fresh()
            await self.use()
            for kind in present:
                await self.receipt(kind)
            self.b.world['initial_sections'] = {}
            records = [dict(self.material, count=1), dict(self.target, option=4, option_level=1)]
            packet = b'\x68\x02' + b''.join(bytes([r['slot']]) + self.update(r['slot'], r)[3:] for r in records) + b'\x00'
            await self.b.on_packet(packet, 103)
            self.assertEqual(self.result()['status'], 'unconfirmed')
            self.assertTrue(self.aborted)
            self.assertEqual(self.sent, [bytes.fromhex('c3001312')])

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


class EvasionProvenanceAndPurchaseTests(unittest.TestCase):
    def test_current_49_fields_and_original_22_projection_provenance(self):
        import hashlib
        import json
        from pathlib import Path
        from shop_purchase_profile import ordinary_purchase_profile
        root = Path(__file__).resolve().parents[2]
        p = ordinary_purchase_profile(877)
        current_path = root / p['current_configuration_evidence']
        self.assertEqual(hashlib.sha256(current_path.read_bytes()).hexdigest(), p['current_configuration_sha256'])
        current = json.loads(current_path.read_text())
        self.assertTrue(current['complete'] and current['console_logged_out'] and current['source_hashes_stable'])
        rows = {row[0]: row for row in current['rows']}
        self.assertEqual(sorted(rows), [201, 877, 5910])
        self.assertTrue(all(type(v) is int for row in rows.values() for v in row))
        source_path = root / p['evidence'][0]
        self.assertEqual(hashlib.sha256(source_path.read_bytes()).hexdigest(), p['evidence_sha'])
        source = json.loads(source_path.read_text())
        for item in (201, 877, 5910):
            row = next(r for r in source['item_rows'] if r['item'] == item)
            self.assertEqual(rows[item][:49], [int(row['fields'][key]) for key in current['fields'][:49]])
            self.assertEqual(rows[item][49:], [1, 1, 3, 1, 2])
        original = next(r for r in source['item_rows'] if r['item'] == 877)
        self.assertEqual(p['source_item_offset'], original['offset'])
        self.assertEqual(p['source_version'], source['sources']['server']['sha256'])
        self.assertEqual(p['source_table_sha256'], source['tables']['s_item.MYD'])
        self.assertEqual(p['configuration'], {k: int(original['fields'][k]) for k in p['configuration']})
        self.assertEqual(len(p['configuration']), 22)
        self.assertEqual(hashlib.sha256((root / p['evidence'][1]).read_bytes()).hexdigest(), p['generation_evidence_sha256'])
        self.assertEqual(p['expected_new_fields'], dict(option=0, option_level=0, duration=0, synergy=0, synergy_level=0))
        self.assertEqual((p['type'], p['max_count'], p['restrict_type']), (4, 999, 326))
        p['configuration']['idx'] = 878
        self.assertEqual(ordinary_purchase_profile(877)['configuration']['idx'], 877)
        for bad in (True, 877.0, '877', 882):
            self.assertIsNone(ordinary_purchase_profile(bad))

    def test_old_four_capabilities_and_purchase_objects_unchanged(self):
        import hashlib
        import json
        from enchant_purchase_profiles import profiles
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        self.assertEqual(digest({'profiles': enchant_capabilities()['profiles'][:4]}),
                         '9aafb85cc3c2d6458ddf9aac6f59568395c472dc59843e30c7b4debbfa38d49e')
        self.assertEqual(digest({k: v for k, v in profiles().items() if k not in ('877','878','879','880','881')}),
                         'd43ccc5891e94fa1b7b6a10dabf1e21ffc17dff876068536982e6f80a90d8965')
        self.assertEqual(enchant_capability(), enchant_capability(875))

    def test_stack_first_empty_exact_fields_and_positive_dynamic_price(self):
        from shop_purchase import OrdinaryPurchase, purchase_quote
        from shop_purchase_profile import ordinary_purchase_profile
        profile = ordinary_purchase_profile(877)
        for bad in (0, -1, True, 100.0):
            with self.assertRaises(ValueError):
                purchase_quote(profile, 1, bad, 1000)
        for count, target_slot in ((998, 2), (999, 1)):
            before = {'0': record(201, 0), '2': record(877, 2, count)}
            use = OrdinaryPurchase('buy-evasion', before, 1000, 10,
                                   profile=profile, quantity=1, unit_price=100)
            after = copy.deepcopy(before)
            after[str(target_slot)] = record(877, target_slot, 999 if target_slot == 2 else 1)
            self.assertIsNone(use.observe_inventory(after, target_slot, 11))
            self.assertEqual(use.observe_gold(900, 12), 'confirmed')
            self.assertEqual(use.public()['slot'], target_slot)
        for patch in ({'duration': 1}, {'option': 1}, {'option_level': 1},
                      {'synergy': 1}, {'synergy_level': 1}, {'count': True}, {'extra': 0}):
            with self.assertRaises(ValueError):
                OrdinaryPurchase('bad', {'2': dict(record(877, 2), **patch)}, 1000, 10,
                                 profile=profile, quantity=1, unit_price=100)


import test_shop_purchase_session as purchase_original
import struct


class EvasionPurchaseSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await purchase_original.ShopPurchaseIntegration.asyncSetUp(self)
        self.b.world['map'] = '057'
        self.b.world['entities']['5:7']['resource'] = 57
        self.b.world['inventory']['pocket'] = {'0': record(201, 0)}
        self.b.shop_session.catalog.update(resource=57,
            items=[dict(slot=0, kind=2, resource=877, base_price=100)])
        self.obj.update(expected_resource=57, expected=dict(kind=2, resource=877,
            base_price=100, tax_ratio=100, quantity=1, total=100, profile_id='ordinary-877-v1'))

    asyncTearDown = purchase_original.ShopPurchaseIntegration.asyncTearDown
    operation = purchase_original.ShopPurchaseIntegration.operation

    async def buy(self, obj=None):
        return await self.b.api_post('/api/shop/buy', self.obj if obj is None else obj)

    async def item(self):
        await self.b.on_packet(bytes([0x85, 1, 1]) + struct.pack('<HHBBIBB', 877, 1, 0, 0, 0, 0, 0), 101)

    async def gold(self):
        await self.b.on_packet(struct.pack('<BI', 0xbe, 900), 102)

    async def test_real_dispatch_two_receipts_and_unique_send(self):
        self.assertEqual((await self.buy())['status'], 'pending')
        await self.item()
        self.assertEqual(self.operation()['status'], 'pending')
        await self.gold()
        self.assertEqual((await self.buy())['status'], 'confirmed')
        self.assertEqual(self.sent, [bytes.fromhex('9d076401000100')])
        self.assertEqual(self.b.world['inventory']['pocket'], {'0': record(201, 0), '1': record(877, 1)})

    test_partial_phase_loss = purchase_original.ShopPurchaseIntegration.test_partial_phase_loss_retains_unconfirmed_without_new_entry_confirmation
    test_full_snapshot_not_ack = purchase_original.ShopPurchaseIntegration.test_full_snapshot_is_not_purchase_ack

    async def test_zero_or_changed_quote_strict_types_send_nothing(self):
        for patch in ({'resource': 878}, {'quantity': True}, {'total': 100.0}, {'base_price': 0}, {'profile_id': 'ordinary-875-v1'}):
            with self.assertRaises(ValueError):
                await self.buy(dict(self.obj, expected=dict(self.obj['expected'], **patch)))
        self.assertEqual(self.sent, [])
