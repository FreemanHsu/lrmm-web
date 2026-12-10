"""T1334 synthetic881 on historical793 eight-pet/nine-timer fixtures.

Old T1315 synthetic helpers supply protected assets; five enhanced201 records
and later material counts are explicit test data, never current/live evidence.
OrdinaryPurchase and EquipmentEnchant generate actual model receipts offline.
"""
from copy import deepcopy
import unittest

import test_refined_accuracy_assets as accuracy
from test_refined_attack_assets import ordinary
import refined_attack_assets as a
from equipment_enchant import EquipmentEnchant
from pet_view import PetView

PROFILE = 'refined-wisdom-stone-881-v1'


def initial():
    s = accuracy.initial()
    s['world']['inventory']['pocket']['23'] = dict(ordinary(23, 201), option=32, option_level=1)
    return s


purchase = accuracy.purchase


def acquired(base=None):
    base = initial() if base is None else deepcopy(base)
    first, one = purchase(base, 201)
    second, two = purchase(first, 881)
    return base, second, [one, two]


def prepared(count=1):
    _, s, _ = acquired()
    s['epoch'] += 1; s['entry_generation'] += 1
    s['world']['shop_operation'] = None
    next(r for r in s['world']['inventory']['pocket'].values() if r['item'] == 881)['count'] = count
    return s


def enchant(before):
    after = deepcopy(before); after['bridge_ms'] += 1000
    pocket = after['world']['inventory']['pocket']
    material = next(r for r in pocket.values() if r['item'] == 881)
    target = next(r for r in pocket.values() if r['item'] == 201 and a.ordinary_record(r, r['slot']))
    ms, ts = material['slot'], target['slot']
    model = EquipmentEnchant('wisdom-fixture', ms, material, ts, target)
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


class WisdomAssetsTests(unittest.TestCase):
    def test_explicit_mode_initial_sources_capacity_and_budget(self):
        s = initial()
        for mode, profile in ((None,PROFILE),(True,PROFILE),('prepared',PROFILE),
                              ('acquisition','refined-wisdom-stone-882-v1'),('acquisition',True)):
            with self.subTest(mode=mode,profile=profile), self.assertRaises(AssertionError):
                a.asset_observation(s,s,s,[],mode=mode,profile_id=profile)
        for kind in ('201','881','capacity','gold','map'):
            bad=deepcopy(s); p=bad['world']['inventory']['pocket']
            if kind in ('201','881'):p['79']=ordinary(79,int(kind))
            elif kind=='capacity':
                for slot in range(79):p.setdefault(str(slot),ordinary(slot,123))
            elif kind=='gold':bad['world']['player']['gold']=5002499
            else:bad['world']['map']='111'
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(bad,bad,bad,[])

    def test_two_real_purchases_dynamic_first_empty_and_no_mutation(self):
        for gap in (None,2):
            base=initial()
            if gap is not None:del base['world']['inventory']['pocket'][str(gap)]
            base,after,records=acquired(base);original=deepcopy((base,after,records))
            result=check(base,records[0]['after'],after,records)
            self.assertEqual(result['profile_id'],PROFILE)
            self.assertEqual(result['request_ids'],['buy-201','buy-881'])
            self.assertEqual(result['receipts'],['purchase','purchase'])
            self.assertEqual(base['world']['player']['gold']-after['world']['player']['gold'],5002500)
            for r in records:
                first=next(i for i in range(80) if str(i) not in r['before']['world']['inventory']['pocket'])
                self.assertEqual(r['receipt']['slot'],first)
                self.assertEqual(r['receipt']['status'],'confirmed')
            self.assertEqual([result['protected_existing'][str(i)]['option'] for i in (19,20,21,22,23)],[2,4,8,16,32])
            self.assertFalse(result['raw_rx_sse_verified_by_this_helper'])
            self.assertFalse(result['selected_sql_verified'])
            self.assertEqual((base,after,records),original)

    def test_purchase_order_uuid_exact_quote_and_complete_receipt(self):
        base,after,records=acquired()
        for kind in ('reverse','third','uuid','wrong_item','slot','quantity','partial','tax','price','merchant','gold','bool'):
            rs=deepcopy(records);r=rs[1]
            if kind=='reverse':rs.reverse()
            elif kind=='third':rs.append(deepcopy(r))
            elif kind=='uuid':r['receipt']['request_id']=rs[0]['receipt']['request_id']
            elif kind=='wrong_item':r['receipt']['item']=878
            elif kind=='slot':r['receipt']['slot']+=1
            elif kind=='quantity':r['receipt']['quantity']=2
            elif kind=='partial':r['receipt']['gold_observed']=False
            elif kind=='tax':r['before']['shop_session']['catalog']['tax_ratio']=99
            elif kind=='price':r['before']['shop_session']['catalog']['items'][4]['base_price']=5000001
            elif kind=='merchant':r['before']['world']['entities']['5:7']['resource']=77
            elif kind=='gold':r['after']['world']['player']['gold']-=1
            else:r['receipt']['quantity']=True
            r['after']['world']['shop_operation']=deepcopy(r['receipt'])
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,after,rs)

    def test_prepared_real_three_proof64_1_last_and_stack_and_recovery(self):
        for count in (1,9):
            base=prepared(count);after,r=enchant(base)
            self.assertEqual((r['receipt']['status'],r['receipt']['profile_id']),('confirmed',PROFILE))
            target=after['world']['inventory']['pocket'][str(r['receipt']['target_slot'])]
            self.assertEqual((target['option'],target['option_level']),(64,1))
            self.assertEqual(check(base,base,after,[r],'prepared')['receipts'],['enchant'])
            recovered=deepcopy(after);recovered['epoch']+=1;recovered['entry_generation']+=1
            recovered['bridge_ms']+=1000;recovered['world']['inventory_operation']=None
            check(base,after,recovered,[r],'prepared')
            for item in (201,881):
                duplicate=deepcopy(base);duplicate['world']['inventory']['pocket']['79']=ordinary(79,item)
                with self.assertRaises(AssertionError):check(duplicate,duplicate,duplicate,[],'prepared')

    def test_wrong_option_partial_unknown_and_new_entry_never_complete(self):
        base=prepared();after,record=enchant(base)
        for kind in ('1','2','4','8','16','32','bool','partial','unknown','entry','old201','unreceipted'):
            r=deepcopy(record);rs=[r]
            if kind in ('1','2','4','8','16','32'):r['after']['world']['inventory']['pocket'][str(r['receipt']['target_slot'])]['option']=int(kind)
            elif kind=='bool':r['receipt']['observed']['result']['result']=True
            elif kind=='partial':r['receipt']['observed']['target']=False
            elif kind=='unknown':r['receipt']['status']='unconfirmed'
            elif kind=='entry':r['after']['epoch']+=1
            elif kind=='old201':r['receipt']['target_slot']=23
            else:rs=[]
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,r['after'],rs,'prepared')
        p=base['world']['inventory']['pocket'];m=next(r for r in p.values() if r['item']==881)
        t=next(r for r in p.values() if r['item']==201 and a.ordinary_record(r,r['slot']))
        for code in (2,3,4,None):
            partial=deepcopy(base);partial['bridge_ms']+=1000;pocket=partial['world']['inventory']['pocket']
            model=EquipmentEnchant('incomplete',m['slot'],m,t['slot'],t)
            del pocket[str(m['slot'])];model.observe(pocket,slot=m['slot'])
            if code is not None:model.observe_result(pocket,dict(result=code,target_slot=None))
            partial['world']['inventory_operation']=model.public()
            r=dict(kind='enchant',before=base,after=partial,receipt=model.public())
            self.assertNotEqual(r['receipt']['status'],'confirmed')
            with self.subTest(code=code),self.assertRaises(AssertionError):check(base,base,partial,[r],'prepared')

    def test_all_eight_fields_of_five_old_targets_and_other_materials(self):
        base,after,records=acquired()
        for slot in ('19','20','21','22','23','1','13','14','15'):
            for field in ordinary(0,201):
                rs=deepcopy(records);rs[1]['before']['world']['inventory']['pocket'][slot][field]+=1
                with self.subTest(slot=slot,field=field),self.assertRaises((AssertionError,ValueError)):
                    check(base,base,after,rs)
        for slot in ('2','6'):
            rs=deepcopy(records);rs[1]['before']['world']['inventory']['equipment'][slot]['synergy_level']-=1
            with self.assertRaises(AssertionError):check(base,base,after,rs)

    def test_complete_late_prewrite_only_no_partial_hidden(self):
        base,after,records=acquired();cases=[(base,after,records,r,'acquisition') for r in records]
        ready=prepared();done,r=enchant(ready);cases.append((ready,done,[r],r,'prepared'))
        for base,state,rs,r,mode in cases:
            late=deepcopy(r['before']);late['bridge_ms']+=500;check(base,late,state,rs,mode)
            for kind in ('gold','entry','target','old201'):
                bad=deepcopy(late)
                if kind=='gold':bad['world']['player']['gold']-=1
                elif kind=='entry':bad['entry_generation']+=1
                elif kind=='old201':bad['world']['inventory']['pocket']['23']['option']=64
                else:
                    slot=str(r['receipt']['slot'] if r['kind']=='purchase' else r['receipt']['target_slot'])
                    bad['world']['inventory']['pocket'][slot]=deepcopy(r['after']['world']['inventory']['pocket'][slot])
                with self.subTest(mode=mode,kind=kind),self.assertRaises(AssertionError):check(base,bad,state,rs,mode)

    def test_full_non_target_assets_pets_raw_and_nine_timers(self):
        base=prepared();after,r=enchant(base)
        for kind in ('pet','raw','skill','xp','free','effects','budget','inventory','quests'):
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
            elif kind=='quests':w['quests']={}
            else:w['inventory']['pocket']['2']['count']-=1
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,s,[r],'prepared')
        timed=deepcopy(after)
        for group,rows in timed['world']['inventory'].items():
            for row in rows.values():
                if (group,row['item']) in a.EXISTING_TIMERS:row['duration']-=1
        r['after']=deepcopy(timed)
        self.assertEqual(len(check(base,base,timed,[r],'prepared')['observations'][-1]['timers']),9)
        for kind in ('rebound','excess','zero','unknown'):
            s=deepcopy(timed);s['bridge_ms']+=1000
            row=s['world']['inventory']['pocket']['11' if kind=='unknown' else '0']
            row['duration']=0 if kind=='zero' else row['duration']+(1 if kind=='rebound' else -100)
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,timed,s,[r],'prepared')

    def test_600seconds_24moves_same_entry_and_prepared_zero_moves(self):
        base,after,rs=acquired()
        for kind in ('clock','move','epoch','map'):
            s=deepcopy(after)
            if kind=='clock':s['bridge_ms']=base['bridge_ms']+600001
            elif kind=='move':s['packet_counts']['zone:send:114']=25
            elif kind=='epoch':s['epoch']+=1
            else:s['world']['map']='003'
            with self.subTest(kind=kind),self.assertRaises(AssertionError):check(base,base,s,rs)
        ready=prepared();after,r=enchant(ready);after['packet_counts']['zone:send:114']=1
        with self.assertRaises(AssertionError):check(ready,ready,after,[r],'prepared')


if __name__=='__main__':unittest.main()
