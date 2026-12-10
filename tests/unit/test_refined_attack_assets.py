"""Historical793 full assets; all travel/purchase/enchant changes are synthetic.

Real product receipt models generate terminal fixtures; these are offline tests,
not actual876 use, raw85/C4/B0 evidence, or proof of persisted assets.
"""
from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT/'tests/browser'), str(ROOT/'gateway')]
import refined_attack_assets as a
from equipment_enchant import EquipmentEnchant
from return_scroll import ReturnScrollUse
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile


def ordinary(slot, item, count=1):
    return dict(slot=slot, item=item, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def fixture(prepared=False, count=10):
    path = ROOT/'docs/evidence/t1149-unequip-actual01/actual/report.json.gz'
    report = json.loads(gzip.decompress(path.read_bytes()))
    s = deepcopy(next(x['state'] for x in report['steps'] if x['step'] == 'pet_unequip_recovered'))
    s['bridge_ms'] = 100000; s['packet_counts'] = {}
    s['world']['inventory']['pocket']['15']['count'] = count
    if prepared:
        s['world']['map'] = '057'
        s['world']['inventory']['pocket']['19'] = ordinary(19, 201)
    return s


def returned(before, source85=False, destination='057'):
    after = deepcopy(before); after['bridge_ms'] += 1000
    after['epoch'] += 1; after['entry_generation'] += 1
    after['world']['map'] = destination
    item = before['world']['inventory']['pocket']['1']
    model = ReturnScrollUse('return-fixture', before['epoch'], 1, item, 'arlen1707',
                            '111', before['world']['player']['cell'])
    record = model.public()['expected_after']['source']
    if record is None: del after['world']['inventory']['pocket']['1']
    else: after['world']['inventory']['pocket']['1'] = record
    if source85: model.observe_source(record)
    model.transition(); model.ready(after['epoch'], destination, after['world']['player']['cell'], record)
    after['return_scroll_operation'] = model.public()
    return after, dict(kind='return_scroll', before=deepcopy(before), after=deepcopy(after), receipt=model.public())


def purchase_before(s):
    before = deepcopy(s); before['bridge_ms'] += 100
    before['shop_session']['catalog'] = dict(npc=6, resource=33, revision=2, mode=0,
        tax_ratio=100, request_id='catalog-fixture', items=[dict(slot=0, kind=2, resource=201, base_price=2500)])
    before['world']['entities']['5:6'] = dict(kind=5, id=6, resource=33, cell=[97,95])
    return before


def purchased(before):
    after = deepcopy(before); after['bridge_ms'] += 1000
    pocket = after['world']['inventory']['pocket']
    model = OrdinaryPurchase('purchase-fixture', pocket, before['world']['player']['gold'], 100,
                            profile=ordinary_purchase_profile(201), quantity=1, unit_price=2500)
    slot = next(i for i in range(80) if str(i) not in pocket)
    pocket[str(slot)] = ordinary(slot, 201)
    model.observe_inventory(pocket, slot, 101)
    after['world']['player']['gold'] -= 2500
    model.observe_gold(after['world']['player']['gold'], 102)
    receipt = dict(model.public(), epoch=before['epoch'], npc_key='5:6', npc_resource=33,
                   catalog_revision=2, catalog_slot=0)
    after['world']['shop_operation'] = receipt
    return after, dict(kind='purchase', before=deepcopy(before), after=deepcopy(after), receipt=deepcopy(receipt))


def enchanted(before):
    after = deepcopy(before); after['bridge_ms'] += 1000
    pocket = after['world']['inventory']['pocket']
    material = next(r for r in pocket.values() if r['item'] == 876)
    target = next(r for r in pocket.values() if r['item'] == 201)
    ms, ts = material['slot'], target['slot']
    model = EquipmentEnchant('enchant-fixture', ms, material, ts, target)
    expected = model.public()['expected_after']
    if expected['material'] is None: del pocket[str(ms)]
    else: pocket[str(ms)] = expected['material']
    model.observe(pocket, slot=ms)
    model.observe_result(pocket, dict(result=1, target_slot=ts))
    pocket[str(ts)] = expected['target']; model.observe(pocket, slot=ts)
    after['world']['inventory_operation'] = model.public()
    return after, dict(kind='enchant', before=deepcopy(before), after=deepcopy(after), receipt=model.public())


class RefinedAttackAssetsTests(unittest.TestCase):
    def test_t1174_actual_acquire_clock_structure_allows_unchanged_prewrite(self):
        # Actual acquire01 recorded these clocks; arm/dispatch full snapshots
        # were not serialized. The copied before-images below are synthetic.
        initial = fixture(); initial['bridge_ms'] = 2297356680.349625
        initial['epoch'], initial['entry_generation'] = 796, 4
        before = deepcopy(initial); before['bridge_ms'] = 2297357762.202125
        after, record = returned(before, True)
        after['bridge_ms'] = record['after']['bridge_ms'] = 2297360349.722666
        for stamp in (2297357862.162708, 2297357988.152916):
            prewrite = deepcopy(before); prewrite['bridge_ms'] = stamp
            original = deepcopy(prewrite)
            with self.subTest(prewrite_ms=stamp):
                result = a.asset_observation(initial, prewrite, after, [record])
                self.assertEqual(result['receipts'], ['return_scroll'])
                self.assertEqual(prewrite, original)

    def test_t1174_all_businesses_allow_only_complete_late_preimages(self):
        acquisition = fixture(); acquisition['world']['map'] = '057'
        cases = [(fixture(), returned), (purchase_before(acquisition), purchased),
                 (fixture(True), enchanted)]
        for before, complete in cases:
            after, record = complete(before)
            late = deepcopy(before); late['bridge_ms'] += 500
            with self.subTest(kind=record['kind']):
                a.asset_observation(before, late, after, [record])
            for changed in ('epoch', 'entry', 'gold', 'source', 'target', 'other'):
                bad = deepcopy(late)
                if changed == 'epoch': bad['epoch'] += 1
                elif changed == 'entry': bad['entry_generation'] += 1
                elif changed == 'gold': bad['world']['player']['gold'] -= 1
                elif changed == 'other': bad['world']['inventory']['pocket']['2']['count'] -= 1
                elif changed == 'target' and record['kind'] == 'enchant':
                    bad['world']['inventory']['pocket']['19']['option'] = 2
                    bad['world']['inventory']['pocket']['19']['option_level'] = 1
                elif record['kind'] == 'return_scroll': bad['world']['inventory']['pocket']['1']['count'] -= 1
                elif record['kind'] == 'enchant': bad['world']['inventory']['pocket']['15']['count'] -= 1
                else:
                    slot = str(record['receipt']['slot'])
                    bad['world']['inventory']['pocket'][slot] = deepcopy(after['world']['inventory']['pocket'][slot])
                with self.subTest(kind=record['kind'], changed=changed), self.assertRaises(AssertionError):
                    a.asset_observation(before, bad, after, [record])

    def test_no_business_and_inputs_unchanged(self):
        for prepared in (False, True):
            s = fixture(prepared); original = deepcopy(s)
            result = a.asset_observation(s, s, s, [])
            self.assertEqual(result['mode'], 'prepared' if prepared else 'acquisition')
            self.assertEqual(s, original)

    def test_real_models_return_purchase_dynamic_first_empty(self):
        initial = fixture(); initial['world']['inventory']['pocket']['1']['count'] = 1
        landing, scroll = returned(initial, True)
        before = purchase_before(landing); after, buy = purchased(before)
        originals = deepcopy((initial, before, after, [scroll, buy]))
        result = a.asset_observation(initial, before, after, [scroll, buy])
        self.assertEqual(buy['receipt']['slot'], 1)
        self.assertEqual(result['receipts'], ['return_scroll', 'purchase'])
        self.assertFalse(result['raw_rx_sse_verified_by_this_helper'])
        self.assertEqual((initial, before, after, [scroll, buy]), originals)

    def test_both_return_evidence_forms_and003_gate(self):
        for source85 in (False, True):
            initial = fixture(); landing, scroll = returned(initial, source85, '003')
            gate = deepcopy(landing); gate['bridge_ms'] += 1000
            gate['world']['map'] = '057'; gate['epoch'] += 1; gate['entry_generation'] += 1
            before = purchase_before(gate); after, buy = purchased(before)
            a.asset_observation(initial, landing, after, [scroll, buy])

    def test_prepared_real_three_receipts_both_stack_cases_and_recovery(self):
        for count in (1,10):
            initial = fixture(True, count); after, receipt = enchanted(initial)
            self.assertEqual(receipt['receipt']['status'], 'confirmed')
            a.asset_observation(initial, initial, after, [receipt])
            recovered = deepcopy(after); recovered['bridge_ms'] += 1000
            recovered['epoch'] += 1; recovered['entry_generation'] += 1
            recovered['world']['inventory_operation'] = None
            a.asset_observation(initial, after, recovered, [receipt])

    def test_complete_receipt_not_status_string_and_true_types(self):
        initial = fixture(True); after, record = enchanted(initial)
        for field, value in [('status','pending'), ('observed',{'material':True,'target':True}),
                             ('profile_id','refined-hit-stone-875-v1'), ('material_slot',15.0),
                             ('prior_session',True), ('extra',1)]:
            r = deepcopy(record); r['receipt'][field] = value
            r['after']['world']['inventory_operation'] = deepcopy(r['receipt'])
            with self.subTest(field=field), self.assertRaises(AssertionError):
                a.asset_observation(initial, initial, r['after'], [r])

    def test_purchase_forged_slot_qty_quote_tax_and_merchant(self):
        initial = fixture(); initial['world']['map'] = '057'
        before = purchase_before(initial); after, record = purchased(before)
        for change in ('slot','quantity','price','tax','duplicate','merchant','gp','aux'):
            r = deepcopy(record)
            if change == 'slot': r['receipt']['slot'] += 1
            elif change == 'quantity': r['receipt']['quantity'] = 2
            elif change == 'price': r['before']['shop_session']['catalog']['items'][0]['base_price'] = 2501
            elif change == 'tax': r['before']['shop_session']['catalog']['tax_ratio'] = 99
            elif change == 'duplicate': r['before']['shop_session']['catalog']['items'].append(dict(slot=1,kind=2,resource=201,base_price=2500))
            elif change == 'merchant': r['before']['world']['entities']['5:6']['resource'] = 34
            elif change == 'gp': r['after']['world']['player']['gold'] -= 1
            else: r['after']['world']['inventory']['pocket'][str(r['receipt']['slot'])]['option'] = 1
            r['after']['world']['shop_operation'] = deepcopy(r['receipt'])
            with self.subTest(change=change), self.assertRaises(AssertionError):
                a.asset_observation(initial, initial, r['after'], [r])

    def test_unreceipted_and_non_target_changes_rejected(self):
        initial = fixture(True); after, record = enchanted(initial)
        with self.assertRaises(AssertionError): a.asset_observation(initial,initial,after,[])
        for change in ('other_item','gp','skill_points','pet','owner_type'):
            r = deepcopy(record); s = r['after']
            if change == 'other_item': s['world']['inventory']['pocket']['2']['count'] -= 1
            elif change == 'gp': s['world']['player']['gold'] -= 1
            elif change == 'skill_points': s['world']['skill_points'] += 1
            elif change == 'pet': s['world']['pets']['1:0']['stats'][0] += 1
            else: s['world']['player']['free_points'] = float(s['world']['player']['free_points'])
            with self.subTest(change=change), self.assertRaises(AssertionError):
                a.asset_observation(initial, initial, s, [r])

    def test_intermediate_protected_change_cannot_be_hidden(self):
        initial = fixture(True); after, record = enchanted(initial)
        record['before']['world']['inventory']['pocket']['2']['count'] -= 1
        with self.assertRaises(AssertionError): a.asset_observation(initial,initial,after,[record])

    def test_nine_known_timers_pass_but_unknown_rebound_zero_excess_fail(self):
        initial = fixture(True); after, record = enchanted(initial)
        for group, rows in after['world']['inventory'].items():
            for row in rows.values():
                if (group,row['item']) in a.EXISTING_TIMERS: row['duration'] -= 1
        record['after'] = deepcopy(after)
        result = a.asset_observation(initial, initial, after, [record])
        self.assertEqual(len(result['observations'][-1]['timers']), 9)
        for kind in ('unknown','rebound','zero','excess'):
            later = deepcopy(after); later['bridge_ms'] += 1000
            slot = '11' if kind == 'unknown' else '0'
            if kind == 'zero': later['world']['inventory']['pocket'][slot]['duration'] = 0
            else: later['world']['inventory']['pocket'][slot]['duration'] += 1 if kind == 'rebound' else -100
            with self.subTest(kind=kind), self.assertRaises(AssertionError):
                a.asset_observation(initial, after, later, [record])

    def test_duplicate_reordered_outside_window_and_new_entry_no_ack(self):
        initial = fixture(True); after, record = enchanted(initial)
        for kind in ('duplicate','future','predates','entry','partial','timeout'):
            r = deepcopy(record); s = deepcopy(after); prev = initial; records = [r]
            if kind == 'duplicate': records.append(deepcopy(r))
            elif kind == 'future': r['after']['bridge_ms'] += 1
            elif kind == 'predates': r['before']['bridge_ms'] -= 1
            elif kind == 'entry': r['after']['epoch'] += 1; s = r['after']
            elif kind == 'partial':
                prev = deepcopy(initial); prev['bridge_ms'] += 500
                prev['world']['inventory']['pocket']['15']['count'] -= 1
            else: s['bridge_ms'] += 600000
            with self.subTest(kind=kind), self.assertRaises(AssertionError):
                a.asset_observation(initial, prev, s, records)

    def test_prepared_never_acquires_or_moves_and_requires_unique_sources(self):
        initial = fixture(True); after, record = enchanted(initial)
        for kind in ('travel','move_counter','purchase','duplicate_source','duplicate_target','target_aux'):
            base = deepcopy(initial); r = deepcopy(record); s = deepcopy(after)
            if kind == 'travel': s['world']['player']['cell'][0] += 1
            elif kind == 'move_counter': s['packet_counts']['zone:send:114'] = 1
            elif kind == 'purchase': r['kind'] = 'purchase'
            elif kind == 'duplicate_source': base['world']['inventory']['pocket']['20'] = ordinary(20,876)
            elif kind == 'duplicate_target': base['world']['inventory']['pocket']['20'] = ordinary(20,201)
            else: base['world']['inventory']['pocket']['19']['option'] = 1
            with self.subTest(kind=kind), self.assertRaises(AssertionError):
                a.asset_observation(base,base,s,[r])

    def test_return_requires_full_actual_receipt_not_recovered_inventory(self):
        initial = fixture(); after, record = returned(initial)
        for kind in ('no_transition','prior','wrong_from','wrong_to','no_receipt'):
            r = deepcopy(record)
            if kind == 'no_transition': r['receipt']['observed']['transition'] = False
            elif kind == 'prior': r['receipt']['prior_session'] = True
            elif kind == 'wrong_from': r['receipt']['from']['map'] = '003'
            elif kind == 'wrong_to': r['receipt']['to']['epoch'] += 1
            r['after']['return_scroll_operation'] = deepcopy(r['receipt'])
            with self.subTest(kind=kind), self.assertRaises(AssertionError):
                a.asset_observation(initial,initial,r['after'],[] if kind == 'no_receipt' else [r])


if __name__ == '__main__': unittest.main()
