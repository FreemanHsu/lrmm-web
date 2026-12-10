"""T1197 synthetic877 flows on historical793 full assets, never live receipts.

Real OrdinaryPurchase/EquipmentEnchant models supply complete observed receipts.
The historical fixture's source records are test data, not a fresh game baseline.
"""
from copy import deepcopy
import unittest

import test_refined_attack_assets as old
from test_refined_attack_assets import ordinary
import refined_attack_assets as a
from equipment_enchant import EquipmentEnchant
from pet_view import PetView
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile

PROFILE = 'refined-evasion-stone-877-v1'


def initial():
    s = old.fixture()
    s['world']['map'] = '057'
    s['world']['inventory']['pocket']['19'] = dict(ordinary(19, 201), option=2, option_level=1)
    s['world']['inventory']['pocket']['20'] = dict(ordinary(20, 201), option=1, option_level=2)
    return s


def purchase(s, item):
    before = deepcopy(s); before['bridge_ms'] += 100
    resource, price = (33, 2500) if item == 201 else (57, 5000000)
    before['shop_session']['catalog'] = dict(npc=7, resource=resource, revision=3, mode=0,
        tax_ratio=100, request_id='catalog-'+str(item),
        items=[dict(slot=i, kind=2, resource=100+i, base_price=1) for i in range(4)]
              + [dict(slot=4, kind=2, resource=item, base_price=price)])
    before['world']['entities']['5:7'] = dict(kind=5, id=7, resource=resource, cell=[97,95])
    after = deepcopy(before); after['bridge_ms'] += 1000
    pocket = after['world']['inventory']['pocket']
    slot = next(i for i in range(80) if str(i) not in pocket)
    model = OrdinaryPurchase('buy-'+str(item), pocket, before['world']['player']['gold'], 10,
                            profile=ordinary_purchase_profile(item), quantity=1, unit_price=price)
    pocket[str(slot)] = ordinary(slot, item)
    model.observe_inventory(pocket, slot, 11)
    after['world']['player']['gold'] -= price
    model.observe_gold(after['world']['player']['gold'], 12)
    receipt = dict(model.public(), epoch=before['epoch'], npc_key='5:7', npc_resource=resource,
                   catalog_revision=3, catalog_slot=4)
    after['world']['shop_operation'] = receipt
    return after, dict(kind='purchase', before=before, after=deepcopy(after), receipt=deepcopy(receipt))


def acquired():
    base = initial()
    first, one = purchase(base, 201)
    second, two = purchase(first, 877)
    return base, second, [one, two]


def prepared(count=1):
    _, s, _ = acquired()
    s['epoch'] += 1; s['entry_generation'] += 1
    s['world']['shop_operation'] = None
    for row in s['world']['inventory']['pocket'].values():
        if row['item'] == 877: row['count'] = count
    return s


def enchant(before):
    after = deepcopy(before); after['bridge_ms'] += 1000
    pocket = after['world']['inventory']['pocket']
    material = next(r for r in pocket.values() if r['item'] == 877)
    target = next(r for r in pocket.values() if r['item'] == 201 and a.ordinary_record(r, r['slot']))
    ms, ts = material['slot'], target['slot']
    model = EquipmentEnchant('evasion-fixture', ms, material, ts, target)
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


class EvasionAssetsTests(unittest.TestCase):
    def test_explicit_modes_and_fixed_profile_only_old_default_preserved(self):
        base = initial()
        for changes in ({}, {'mode':None}, {'mode':True}, {'mode':'prepared'},
                        {'mode':'acquisition','profile_id':True},
                        {'mode':'acquisition','profile_id':'refined-evasion-stone-878-v1'}):
            kwargs = dict(profile_id=PROFILE); kwargs.update(changes)
            with self.subTest(changes=changes), self.assertRaises(AssertionError):
                a.asset_observation(base,base,base,[],**kwargs)
        self.assertEqual(check(base,base,base,[])['receipts'], [])
        for ready in (False, True):
            s=old.fixture(ready)
            expected=a.asset_observation(s,s,s,[])
            mode='prepared' if ready else 'acquisition'
            self.assertEqual(a.asset_observation(s,s,s,[],mode=mode),expected)
            with self.assertRaises(AssertionError):
                a.asset_observation(s,s,s,[],mode='acquisition' if ready else 'prepared')

    def test_real_two_purchase_models_dynamic_first_empty_and_all_old_records(self):
        base, after, records = acquired()
        originals=deepcopy((base,after,records))
        first=records[0]['after']
        result=check(base,first,after,records)
        self.assertEqual(result['receipts'], ['purchase','purchase'])
        self.assertEqual(result['request_ids'], ['buy-201','buy-877'])
        self.assertEqual([r['receipt']['item'] for r in records], [201,877])
        for record in records:
            first_empty=next(i for i in range(80) if str(i) not in record['before']['world']['inventory']['pocket'])
            self.assertEqual(record['receipt']['slot'],first_empty)
            self.assertEqual(record['receipt']['status'],'confirmed')
        self.assertEqual(base['world']['player']['gold']-after['world']['player']['gold'],5002500)
        self.assertEqual(result['protected_existing'], {k:r for k,r in base['world']['inventory']['pocket'].items() if r['item'] in (201,876,8593)})
        self.assertFalse(result['raw_rx_sse_verified_by_this_helper'])
        self.assertEqual((base,after,records), originals)
        # Neither a876 source nor an8593 source is required for877 acquisition.
        empty=initial()
        empty['world']['inventory']['pocket']={k:r for k,r in empty['world']['inventory']['pocket'].items() if r['item'] not in (876,8593)}
        one,r1=purchase(empty,201);two,r2=purchase(one,877)
        check(empty,one,two,[r1,r2])

    def test_prepared_unique_ordinary_target_ignores_protected_enhanced201(self):
        for count in (1,9):
            base=prepared(count);after,record=enchant(base)
            result=check(base,base,after,[record],'prepared')
            self.assertEqual(result['receipts'],['enchant'])
            target=str(record['receipt']['target_slot'])
            self.assertEqual(after['world']['inventory']['pocket'][target]['option'],4)
            self.assertNotIn(target,('19','20'))
            recovered=deepcopy(after);recovered['bridge_ms']+=1000
            recovered['epoch']+=1;recovered['entry_generation']+=1
            recovered['world']['inventory_operation']=None
            check(base,after,recovered,[record],'prepared')

    def test_sources_existing_partial_or_ambiguous_do_not_select_a_mode(self):
        for variant in ('201','877','one_empty','gold','map'):
            base=initial();pocket=base['world']['inventory']['pocket']
            if variant in ('201','877'): pocket['79']=ordinary(79,int(variant))
            elif variant=='one_empty':
                for slot in range(79):pocket.setdefault(str(slot),ordinary(slot,123))
            elif variant=='gold':base['world']['player']['gold']=5002499
            else:base['world']['map']='111'
            with self.subTest(variant=variant),self.assertRaises(AssertionError):check(base,base,base,[])
        for item in (201,877):
            base=prepared();base['world']['inventory']['pocket']['79']=ordinary(79,item)
            with self.assertRaises(AssertionError):check(base,base,base,[],'prepared')

    def test_purchase_order_duplicate_ids_and_extra_business_rejected(self):
        base,after,records=acquired()
        for kind in ('reversed','duplicate','third','id','skip','enchant','return_scroll'):
            rs=deepcopy(records)
            if kind=='reversed':rs.reverse()
            elif kind=='duplicate':rs[1]=deepcopy(rs[0])
            elif kind=='third':rs.append(deepcopy(rs[1]))
            elif kind=='id':
                rs[1]['receipt']['request_id']=rs[0]['receipt']['request_id']
                rs[1]['after']['world']['shop_operation']=deepcopy(rs[1]['receipt'])
            elif kind=='skip':rs=rs[1:]
            else:rs[0]['kind']=kind
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,after,rs)

    def test_forged_purchase_receipt_quote_slot_and_gp_rejected(self):
        base,after,records=acquired()
        for index in (0,1):
            for kind in ('slot','quantity','item_type','status','missing','price','merchant','tax','gp','extra'):
                rs=deepcopy(records);r=rs[index]
                if kind=='slot':r['receipt']['slot']+=1
                elif kind=='quantity':r['receipt']['quantity']=2
                elif kind=='item_type':r['receipt']['item']=float(r['receipt']['item'])
                elif kind=='status':r['receipt']['status']='pending'
                elif kind=='missing':r['receipt']['inventory_observed']=False
                elif kind=='price':r['before']['shop_session']['catalog']['items'][4]['base_price']+=1
                elif kind=='merchant':r['before']['world']['entities']['5:7']['resource']+=1
                elif kind=='tax':r['before']['shop_session']['catalog']['tax_ratio']=99
                elif kind=='gp':r['after']['world']['player']['gold']-=1
                else:r['receipt']['extra']=0
                r['after']['world']['shop_operation']=deepcopy(r['receipt'])
                with self.subTest(index=index,kind=kind),self.assertRaises(AssertionError):check(base,base,after,rs)

    def test_old201_876_8593_whole_records_and_hidden_intermediate_unchanged(self):
        base,after,records=acquired()
        for slot in ('19','20','15','1'):
            for field in ('count','option','option_level','duration','synergy','synergy_level','item','slot'):
                state=deepcopy(after);state['world']['inventory']['pocket'][slot][field]+=1
                with self.subTest(slot=slot,field=field),self.assertRaises((AssertionError,ValueError)):
                    check(base,base,state,records)
            rs=deepcopy(records);rs[1]['before']['world']['inventory']['pocket'][slot]['count']+=1
            with self.assertRaises(AssertionError):check(base,base,after,rs)

    def test_t1174_complete_late_preimages_for_both_purchases_and_enchant(self):
        base,after,records=acquired()
        cases=[(base,after,records,r,'acquisition') for r in records]
        ready=prepared();enchanted,r=enchant(ready);cases.append((ready,enchanted,[r],r,'prepared'))
        for initial,state,rs,r,mode in cases:
            late=deepcopy(r['before']);late['bridge_ms']+=500
            check(initial,late,state,rs,mode)
            for kind in ('gp','target','entry'):
                partial=deepcopy(late)
                if kind=='gp':partial['world']['player']['gold']-=1
                elif kind=='entry':partial['entry_generation']+=1
                else:
                    slot=str(r['receipt']['slot'] if r['kind']=='purchase' else r['receipt']['target_slot'])
                    partial['world']['inventory']['pocket'][slot]=deepcopy(r['after']['world']['inventory']['pocket'][slot])
                with self.subTest(mode=mode,item=r['receipt'].get('item'),kind=kind),self.assertRaises(AssertionError):
                    check(initial,partial,state,rs,mode)

    def test_unreceipted_partial_new_entry_and_wrong_enchant_cannot_normalize(self):
        base=prepared();after,record=enchant(base)
        for kind in ('no_receipt','entry','partial','target1','target2','target8','old_target','source876'):
            r=deepcopy(record);rs=[r]
            if kind=='no_receipt':rs=[]
            elif kind=='entry':r['after']['epoch']+=1
            elif kind=='partial':r['receipt']['observed']['result']=None
            elif kind.startswith('target'):
                r['after']['world']['inventory']['pocket'][str(r['receipt']['target_slot'])]['option']=int(kind[-1])
            elif kind=='old_target':r['receipt']['target_slot']=19
            else:r['receipt']['material_slot']=15
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,r['after'],rs,'prepared')

    def test_timers_original_cumulative_clock_and_rebound_still_strict(self):
        base=prepared();after,record=enchant(base)
        for group,rows in after['world']['inventory'].items():
            for row in rows.values():
                if (group,row['item']) in a.EXISTING_TIMERS:row['duration']-=1
        record['after']=deepcopy(after)
        self.assertEqual(len(check(base,base,after,[record],'prepared')['observations'][-1]['timers']),9)
        for kind in ('rebound','excess','zero','unknown'):
            later=deepcopy(after);later['bridge_ms']+=1000
            row=later['world']['inventory']['pocket']['11' if kind=='unknown' else '0']
            row['duration']=0 if kind=='zero' else row['duration']+(1 if kind=='rebound' else -100)
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,after,later,[record],'prepared')

    def test_full_pets_skills_effects_and_same_entry_raw_remain_protected(self):
        base=prepared();after,record=enchant(base)
        for kind in ('pet_stats','pet_raw','skill','effects','budget','other_item','bool'):
            state=deepcopy(after);w=state['world']
            if kind=='pet_stats':w['pets']['1:0']['stats'][0]+=1
            elif kind=='pet_raw':
                p=w['pets']['1:0'];raw=bytearray.fromhex(p['record_hex']);raw[96]^=1
                p['record_hex']=raw.hex();p['origin']=PetView.from_packet(b'\x67'+raw).public()['origin']
                p['raw_hash']=p['origin']['raw_hash']
            elif kind=='skill':w['skill_points']+=1
            elif kind=='effects':w['player']['effects']=[]
            elif kind=='budget':w['player']['budget']+=1
            elif kind=='other_item':w['inventory']['pocket']['2']['count']-=1
            else:w['player']['free_points']=float(w['player']['free_points'])
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,state,[record],'prepared')

    def test_recovered_pet_packet_local_bytes_only_and_prepared_budget_type(self):
        base=prepared();after,record=enchant(base)
        recovered=deepcopy(after);recovered['bridge_ms']+=1000
        recovered['epoch']+=1;recovered['entry_generation']+=1
        recovered['world']['inventory_operation']=None
        p=recovered['world']['pets']['1:0'];raw=bytearray.fromhex(p['record_hex']);raw[96]^=1
        p['record_hex']=raw.hex();p['origin']=PetView.from_packet(b'\x67'+raw).public()['origin']
        p['raw_hash']=p['origin']['raw_hash']
        result=check(base,after,recovered,[record],'prepared')
        self.assertTrue(result['observations'][-1]['pet_wire_changes'])
        for value in (True, float(base['world']['player']['budget']), base['world']['player']['budget']-1):
            bad=deepcopy(after);bad['world']['player']['budget']=value
            with self.subTest(value=value),self.assertRaises(AssertionError):check(base,base,bad,[record],'prepared')

    def test_window_movement_and_acquisition_resync_bounds(self):
        base,after,records=acquired()
        for kind in ('clock','nonfinite','move','entry','map'):
            state=deepcopy(after)
            if kind=='clock':state['bridge_ms']=base['bridge_ms']+600001
            elif kind=='nonfinite':state['bridge_ms']=float('nan')
            elif kind=='move':state['packet_counts']['zone:send:114']=25
            elif kind=='entry':state['epoch']+=1
            else:state['world']['map']='003'
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,state,records)
        ready=prepared();state,r=enchant(ready);state['packet_counts']['zone:send:114']=1
        with self.assertRaises(AssertionError):check(ready,ready,state,[r],'prepared')


if __name__ == '__main__': unittest.main()
