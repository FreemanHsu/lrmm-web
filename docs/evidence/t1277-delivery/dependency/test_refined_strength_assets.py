"""T1276 synthetic878 transactions on historical full eight-pet/nine-timer data.

OrdinaryPurchase/EquipmentEnchant are real models. No live receipt, raw packet
attribution, fresh baseline, transport, or persistence claim is manufactured.
"""
from copy import deepcopy
import unittest

import test_refined_evasion_assets as ev
from test_refined_attack_assets import ordinary
import refined_attack_assets as a
from equipment_enchant import EquipmentEnchant
from pet_view import PetView

PROFILE = 'refined-strength-stone-878-v1'


def initial():
    s = ev.initial()
    pocket = s['world']['inventory']['pocket']
    pocket['20'] = dict(ordinary(20, 201), option=4, option_level=1)
    # Synthetic non-target assets mirror the kinds protected by the contract.
    pocket['1']['count'] = 93
    pocket['15']['count'] = 9
    pocket['13'] = ordinary(13, 1027, 86)
    pocket['14'] = ordinary(14, 1018, 93)
    for slot in ('2', '6'):
        s['world']['inventory']['equipment'][slot]['synergy_level'] = 25
    return s


# Existing builder uses the actual OrdinaryPurchase profile and receipt, with
# dynamic first-empty placement, fresh synthetic catalog and real85/BE observers.
purchase = ev.purchase


def acquired(base=None):
    base = initial() if base is None else deepcopy(base)
    first, one = purchase(base, 201)
    second, two = purchase(first, 878)
    return base, second, [one, two]


def prepared(count=1):
    _, s, _ = acquired()
    s['epoch'] += 1; s['entry_generation'] += 1
    s['world']['shop_operation'] = None
    next(r for r in s['world']['inventory']['pocket'].values() if r['item'] == 878)['count'] = count
    return s


def enchant(before):
    after = deepcopy(before); after['bridge_ms'] += 1000
    pocket = after['world']['inventory']['pocket']
    material = next(r for r in pocket.values() if r['item'] == 878)
    target = next(r for r in pocket.values() if r['item'] == 201 and a.ordinary_record(r, r['slot']))
    ms, ts = material['slot'], target['slot']
    model = EquipmentEnchant('strength-fixture', ms, material, ts, target)
    expected = model.public()['expected_after']
    if expected['material'] is None: del pocket[str(ms)]
    else: pocket[str(ms)] = expected['material']
    model.observe(pocket, slot=ms)
    model.observe_result(pocket, dict(result=1, target_slot=ts))
    pocket[str(ts)] = expected['target']; model.observe(pocket, slot=ts)
    after['world']['inventory_operation'] = model.public()
    return after, dict(kind='enchant', before=deepcopy(before), after=deepcopy(after), receipt=model.public())


def check(base, prev, state, records, mode='acquisition'):
    return a.asset_observation(base, prev, state, records, mode=mode, profile_id=PROFILE)


class StrengthAssetsTests(unittest.TestCase):
    def test_explicit_closed_mode_and_initial_sources(self):
        s = initial()
        for mode, profile in ((None, PROFILE), (True, PROFILE), ('prepared', PROFILE),
                              ('acquisition', 'refined-strength-stone-879-v1'),
                              ('acquisition', 878)):
            with self.subTest(mode=mode, profile=profile), self.assertRaises(AssertionError):
                a.asset_observation(s,s,s,[],mode=mode,profile_id=profile)
        for variant in ('201','878','capacity','gold','map'):
            bad=deepcopy(s);p=bad['world']['inventory']['pocket']
            if variant in ('201','878'): p['79']=ordinary(79,int(variant))
            elif variant=='capacity':
                for slot in range(79):p.setdefault(str(slot),ordinary(slot,123))
            elif variant=='gold':bad['world']['player']['gold']=5002499
            else:bad['world']['map']='111'
            with self.subTest(variant=variant),self.assertRaises(AssertionError):check(bad,bad,bad,[])

    def test_two_real_purchases_dynamic_first_empty_and_input_immutability(self):
        for gap in (None, 2):
            base=initial()
            if gap is not None: del base['world']['inventory']['pocket'][str(gap)]
            base,after,records=acquired(base);frozen=deepcopy((base,after,records))
            result=check(base,records[0]['after'],after,records)
            self.assertEqual(result['profile_id'],PROFILE)
            self.assertEqual(result['request_ids'],['buy-201','buy-878'])
            self.assertEqual(result['receipts'],['purchase','purchase'])
            self.assertEqual(base['world']['player']['gold']-after['world']['player']['gold'],5002500)
            for r in records:
                first=next(i for i in range(80) if str(i) not in r['before']['world']['inventory']['pocket'])
                self.assertEqual(r['receipt']['slot'],first)
                self.assertEqual(r['receipt']['status'],'confirmed')
            self.assertEqual(result['protected_existing']['19']['option'],2)
            self.assertEqual(result['protected_existing']['20']['option'],4)
            self.assertFalse(result['raw_rx_sse_verified_by_this_helper'])
            self.assertFalse(result['selected_sql_verified'])
            self.assertEqual((base,after,records),frozen)

    def test_exact_order_unique_uuid_and_only_two_purchases(self):
        base,after,records=acquired()
        for kind in ('reverse','skip','third','uuid','877','return_scroll','enchant'):
            rs=deepcopy(records)
            if kind=='reverse':rs.reverse()
            elif kind=='skip':rs=rs[1:]
            elif kind=='third':rs.append(deepcopy(rs[-1]))
            elif kind=='uuid':
                rs[1]['receipt']['request_id']=rs[0]['receipt']['request_id']
                rs[1]['after']['world']['shop_operation']=deepcopy(rs[1]['receipt'])
            elif kind=='877':rs[1]['receipt']['item']=877
            else:rs[0]['kind']=kind
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,after,rs)

    def test_purchase_full_receipt_catalog_gp_and_exact_source(self):
        base,after,records=acquired()
        for index in (0,1):
            for kind in ('slot','float_item','quantity','partial','quote','merchant','tax','gold','aux'):
                rs=deepcopy(records);r=rs[index]
                if kind=='slot':r['receipt']['slot']+=1
                elif kind=='float_item':r['receipt']['item']=float(r['receipt']['item'])
                elif kind=='quantity':r['receipt']['quantity']=2
                elif kind=='partial':r['receipt']['gold_observed']=False
                elif kind=='quote':r['before']['shop_session']['catalog']['items'][4]['base_price']+=1
                elif kind=='merchant':r['before']['world']['entities']['5:7']['resource']+=1
                elif kind=='tax':r['before']['shop_session']['catalog']['tax_ratio']=99
                elif kind=='gold':r['after']['world']['player']['gold']-=1
                else:r['after']['world']['inventory']['pocket'][str(r['receipt']['slot'])]['synergy']=1
                r['after']['world']['shop_operation']=deepcopy(r['receipt'])
                with self.subTest(index=index,kind=kind),self.assertRaises(AssertionError):check(base,base,after,rs)

    def test_prepared_actual_model8_1_last_and_stack_material_recovery(self):
        for count in (1,9):
            base=prepared(count);after,r=enchant(base)
            self.assertEqual(r['receipt']['status'],'confirmed')
            self.assertEqual(r['receipt']['profile_id'],PROFILE)
            target=after['world']['inventory']['pocket'][str(r['receipt']['target_slot'])]
            self.assertEqual((target['option'],target['option_level']),(8,1))
            self.assertEqual(check(base,base,after,[r],'prepared')['receipts'],['enchant'])
            recovered=deepcopy(after);recovered['epoch']+=1;recovered['entry_generation']+=1
            recovered['bridge_ms']+=1000;recovered['world']['inventory_operation']=None
            check(base,after,recovered,[r],'prepared')
            for item in (201,878):
                duplicate=deepcopy(base);duplicate['world']['inventory']['pocket']['79']=ordinary(79,item)
                with self.assertRaises(AssertionError):check(duplicate,duplicate,duplicate,[],'prepared')

    def test_wrong_option_partial_new_entry_or_unreceipted_never_normalize(self):
        base=prepared();after,record=enchant(base)
        for kind in ('1','2','4','no_receipt','partial','entry','old201','material876'):
            r=deepcopy(record);rs=[r]
            if kind in ('1','2','4'):r['after']['world']['inventory']['pocket'][str(r['receipt']['target_slot'])]['option']=int(kind)
            elif kind=='no_receipt':rs=[]
            elif kind=='partial':r['receipt']['observed']['target']=False
            elif kind=='entry':r['after']['epoch']+=1
            elif kind=='old201':r['receipt']['target_slot']=19
            else:r['receipt']['material_slot']=15
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,r['after'],rs,'prepared')

    def test_real_fixed_result2_3_4_and_missing_proofs_remain_unconfirmed(self):
        base=prepared();p=base['world']['inventory']['pocket']
        material=next(r for r in p.values() if r['item']==878)
        target=next(r for r in p.values() if r['item']==201 and a.ordinary_record(r,r['slot']))
        for code in (2,3,4,None):
            after=deepcopy(base);after['bridge_ms']+=1000;pocket=after['world']['inventory']['pocket']
            model=EquipmentEnchant('bad-result',material['slot'],material,target['slot'],target)
            del pocket[str(material['slot'])];model.observe(pocket,slot=material['slot'])
            if code is not None:model.observe_result(pocket,dict(result=code,target_slot=None))
            after['world']['inventory_operation']=model.public()
            self.assertNotEqual(model.public()['status'],'confirmed')
            r=dict(kind='enchant',before=base,after=after,receipt=model.public())
            with self.subTest(code=code),self.assertRaises(AssertionError):check(base,base,after,[r],'prepared')

    def test_all_eight_fields_old_targets_and_material_assets_protected_at_intermediate(self):
        base,after,records=acquired()
        for slot in ('19','20','1','13','14','15'):
            for field in ordinary(0,201):
                rs=deepcopy(records);rs[1]['before']['world']['inventory']['pocket'][slot][field]+=1
                with self.subTest(slot=slot,field=field),self.assertRaises((AssertionError,ValueError)):
                    check(base,base,after,rs)
        for slot in ('2','6'):
            rs=deepcopy(records);rs[1]['before']['world']['inventory']['equipment'][slot]['synergy_level']-=1
            with self.assertRaises(AssertionError):check(base,base,after,rs)

    def test_prewrite_complete_window_unchanged_and_partial_cannot_hide(self):
        base,after,records=acquired()
        cases=[(base,after,records,r,'acquisition') for r in records]
        ready=prepared();enchanted,r=enchant(ready);cases.append((ready,enchanted,[r],r,'prepared'))
        for base,state,rs,r,mode in cases:
            late=deepcopy(r['before']);late['bridge_ms']+=500
            check(base,late,state,rs,mode)
            for kind in ('gold','entry','target','non_target'):
                bad=deepcopy(late)
                if kind=='gold':bad['world']['player']['gold']-=1
                elif kind=='entry':bad['entry_generation']+=1
                elif kind=='non_target':bad['world']['inventory']['pocket']['20']['count']+=1
                else:
                    slot=str(r['receipt']['slot'] if r['kind']=='purchase' else r['receipt']['target_slot'])
                    bad['world']['inventory']['pocket'][slot]=deepcopy(r['after']['world']['inventory']['pocket'][slot])
                with self.subTest(mode=mode,kind=kind),self.assertRaises(AssertionError):check(base,bad,state,rs,mode)

    def test_eight_pets_full_raw_budget_and_all_other_assets(self):
        base=prepared();after,r=enchant(base)
        for kind in ('pet','raw','skill','xp','free','effects','budget','inventory'):
            s=deepcopy(after);w=s['world']
            if kind=='pet':w['pets']['1:0']['stats'][0]+=1
            elif kind=='raw':
                pet=w['pets']['1:0'];raw=bytearray.fromhex(pet['record_hex']);raw[96]^=1
                pet['record_hex']=raw.hex();pet['origin']=PetView.from_packet(b'\x67'+raw).public()['origin'];pet['raw_hash']=pet['origin']['raw_hash']
            elif kind=='skill':w['skill_points']+=1
            elif kind=='xp':w['player']['experience']=str(int(w['player']['experience'])+1)
            elif kind=='free':w['player']['free_points']+=1
            elif kind=='effects':w['player']['effects']=[]
            elif kind=='budget':w['player']['budget']+=1
            else:w['inventory']['pocket']['2']['count']-=1
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,s,[r],'prepared')

    def test_original_nine_timer_gate_no_relaxation(self):
        base=prepared();after,r=enchant(base)
        for group,rows in after['world']['inventory'].items():
            for row in rows.values():
                if (group,row['item']) in a.EXISTING_TIMERS:row['duration']-=1
        r['after']=deepcopy(after)
        self.assertEqual(len(check(base,base,after,[r],'prepared')['observations'][-1]['timers']),9)
        for kind in ('rebound','excess','zero','unknown'):
            s=deepcopy(after);s['bridge_ms']+=1000
            row=s['world']['inventory']['pocket']['11' if kind=='unknown' else '0']
            row['duration']=0 if kind=='zero' else row['duration']+(1 if kind=='rebound' else -100)
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,after,s,[r],'prepared')

    def test_acquisition_600seconds_24moves_no_recovery_prepared_zero_moves(self):
        base,after,rs=acquired()
        for kind in ('clock','nan','move','epoch','map'):
            s=deepcopy(after)
            if kind=='clock':s['bridge_ms']=base['bridge_ms']+600001
            elif kind=='nan':s['bridge_ms']=float('nan')
            elif kind=='move':s['packet_counts']['zone:send:114']=25
            elif kind=='epoch':s['epoch']+=1
            else:s['world']['map']='003'
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,s,rs)
        ready=prepared();after,r=enchant(ready);after['packet_counts']['zone:send:114']=1
        with self.assertRaises(AssertionError):check(ready,ready,after,[r],'prepared')


if __name__ == '__main__': unittest.main()
