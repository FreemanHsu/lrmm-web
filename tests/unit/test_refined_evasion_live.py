"""T1198 bounded normal-UI composition; real pure models/assets, no live I/O.

Archived793 gives only full projection shape. New catalog/transactions are synthetic;
entry capture and source attestation boundaries are explicitly mocked, not assets.
"""
import _paths
from copy import deepcopy
from contextlib import ExitStack
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import test_refined_attack_live as old
from test_refined_attack_live import d,encode,EquipmentEnchant,enchant_result,inventory_delta,OrdinaryPurchase,ordinary_purchase_profile,shop_catalog

PROFILE='refined-evasion-stone-877-v1'


def fresh(*,prepared=False,count=1):
    s=old.fresh(prepared=False)
    pocket=s['world']['inventory']['pocket']
    pocket['19']=dict(d.ordinary(19,201),option=2,option_level=1)
    pocket['15']['count']=9;pocket['1']['count']=93
    if prepared:
        pocket['20']=d.ordinary(20,201);pocket['21']=dict(d.ordinary(21,877),count=count)
    cell=s['world']['player']['cell']
    s['world']['entities']={f'5:{key}':dict(key=f'5:{key}',id=key,kind=5,resource=resource,cell=cell,status=0)
                           for key,resource in ((8,33),(9,57))}
    for resource,item in ((33,201),(57,877)):
        s['shop_capabilities'].setdefault(str(resource),{})['purchase_profiles']={str(item):dict(
            profile_id=f'ordinary-{item}-v1',item=item,max_count=1 if item==201 else 999,generation='ordinary-zero-v1')}
    return s


def transact(before,*,count_result=1,wrong_option=None,profile_id=PROFILE):
    after=deepcopy(before);body=dict(d.refined_selection(before,profile_id=profile_id),request_id='synthetic-enchant')
    model=EquipmentEnchant(body['request_id'],body['material_slot'],body['expected_material'],body['target_slot'],body['expected_target'])
    wanted=model.public()['expected_after'];target=deepcopy(wanted['target'])
    if wrong_option is not None:target['option']=wrong_option
    packets=[encode(wanted['material'],body['material_slot']),bytes((0xc4,1,0,body['target_slot']))if count_result==1 else bytes((0xc4,count_result,0)),encode(target)]
    rows=[];pocket=after['world']['inventory']['pocket']
    for packet in packets:
        after['bridge_ms']+=1;rows.append(dict(epoch=after['epoch'],received_ms=after['bridge_ms'],data=packet.hex()))
        if packet[0]==0x85:
            slot,value=inventory_delta(packet)
            if value is None:pocket.pop(str(slot),None)
            else:pocket[str(slot)]=value
            model.observe(pocket,slot)
        else:model.observe_result(pocket,enchant_result(packet))
    after['packet_counts']['zone:send:195']=1;after['world']['inventory_operation']=model.public()
    return after,body,rows


class Locator(old.Locator):
    def fill(self,value):self.page.ui.append(('quantity',value))


class Page(old.Page):
    def locator(self,name):return Locator(self,name)


class Owned(old.Owned):
    material_item=877
    profile_id=PROFILE
    def __init__(self,s,raw):
        super().__init__(s,raw);self.page=Page();self.catalogs={};self.price_by_item={201:2500,self.material_item:5000000}
        self.bad_catalog=False;self.drop_be=False;self.effect_change=False
    def click(self,selector,path,expected,*,fresh=False):
        body=deepcopy(expected)
        if fresh:body['request_id']='mock-'+str(len(self.report['requests']))
        if path=='/api/shop/close':return super().click(selector,path,expected,fresh=fresh)
        self.report['requests'].append(dict(path=path,body=body,http_status=200));self.page.ui.append(selector)
        if path=='/api/shop/open':
            resource=body['expected_resource'];item=201 if resource==33 else self.material_item;key=8 if resource==33 else 9
            self.catalogs[item]=self.catalogs.get(item,0)+1
            # A non-selected row proves the whole catalog comparison matters.
            other=999 if self.bad_catalog and self.catalogs[item]==2 else 998
            packet=bytes((0x9c,key,0,100,2))+struct.pack('<BII',2,other,1)+struct.pack('<BII',2,item,self.price_by_item[item])
            self.add(packet);counts=self.s['packet_counts'];counts['zone:send:155']=counts.get('zone:send:155',0)+1
            c=dict(shop_catalog(packet),resource=resource,request_id=body['request_id'],revision=len(self.report['requests']))
            self.s['shop_session'].update(catalog=c,pending=None,uncertain=False)
        elif path=='/api/shop/buy':
            w=self.s['world'];c=self.s['shop_session']['catalog'];item=body['expected']['resource'];price=body['expected']['total']
            model=OrdinaryPurchase(body['request_id'],w['inventory']['pocket'],w['player']['gold'],0,
                profile=ordinary_purchase_profile(item),quantity=1,unit_price=price)
            slot=next(i for i in range(80)if str(i)not in w['inventory']['pocket']);record=d.ordinary(slot,item)
            w['inventory']['pocket'][str(slot)]=record;self.add(encode(record));model.observe_inventory(w['inventory']['pocket'],slot,1)
            if not self.drop_be:
                w['player']['gold']-=price;self.add(b'\xbe'+struct.pack('<I',w['player']['gold']));model.observe_gold(w['player']['gold'],2)
            w['shop_operation']=dict(model.public(),epoch=self.s['epoch'],npc_key=f"5:{c['npc']}",npc_resource=c['resource'],catalog_revision=c['revision'],catalog_slot=body['slot'])
            counts=self.s['packet_counts'];counts['zone:send:157']=counts.get('zone:send:157',0)+1
        elif path=='/api/inventory/enchant':
            self.s,actual,rows=transact(self.s,count_result=2 if self.failure=='result2'else 1,profile_id=self.profile_id)
            self.s['world']['inventory_operation']['request_id']=body['request_id']
            if self.effect_change:self.s['world']['player']['effects']=[]
            with self.raw.open('a')as f:
                for row in rows:f.write(json.dumps(row)+'\n')
        else:raise AssertionError(path)


class EvasionLiveTests(unittest.TestCase):
    def stack(self,x):
        stack=ExitStack()
        stack.enter_context(patch.object(d,'refined_entry_proof',return_value={'synthetic_entry_boundary_only':True}))
        stack.enter_context(patch.object(d,'source_hashes',return_value={}))
        stack.enter_context(patch.object(d,'npc',side_effect=lambda s,r,**kw:next(v for v in s['world']['entities'].values()if v['resource']==r)))
        # _refined_assets and asset_observation deliberately remain real.
        return stack

    def test_selection_ordinary_target_among_enhanced_and_exact_prefixes(self):
        s=fresh(prepared=True);body=d.refined_selection(s,profile_id=PROFILE)
        self.assertEqual((body['material_slot'],body['target_slot']),(21,20))
        self.assertEqual(s['world']['inventory']['pocket']['19']['option'],2)
        for change in (lambda s:s['enchant_capabilities'].update(profiles=s['enchant_capabilities']['profiles'][:4]),
                       lambda s:s['enchant_capabilities']['profiles'].reverse(),
                       lambda s:s['enchant_capabilities']['profiles'][-1].update(option=True),
                       lambda s:s['world']['inventory']['pocket'].update({'22':d.ordinary(22,201)}),
                       lambda s:s['world']['inventory']['pocket']['20'].update(option=2,option_level=1),
                       lambda s:s['world']['inventory']['pocket'].update({'22':d.ordinary(22,877)})):
            q=deepcopy(s);change(q)
            with self.assertRaises(AssertionError):d.refined_selection(q,profile_id=PROFILE)
        for n in (4,5):
            q=old.fresh();q['enchant_capabilities']['profiles']=q['enchant_capabilities']['profiles'][:n]
            self.assertEqual(d.refined_selection(q)['expected_material']['item'],876)
        for invalid in (None,877,True,'refined-strength-stone-879-v1'):
            with self.assertRaises(AssertionError):d.refined_selection(s,profile_id=invalid)

    def test_actual_enchant_model_proofs_count1_multi_and_bad_result_or_option(self):
        for count in (1,6):
            before=fresh(prepared=True,count=count);after,body,rows=transact(before)
            self.assertEqual(d.refined_enchant_proof(before,after,body,rows,profile_id=PROFILE)['model']['expected_after']['target']['option'],4)
            self.assertEqual(before['world']['inventory']['pocket']['21']['count'],count)
        before=fresh(prepared=True);after,body,rows=transact(before)
        for kw in ({'wrong_option':1},{'wrong_option':2},{'wrong_option':8},{'count_result':2},{'count_result':3},{'count_result':4}):
            a,b,r=transact(before,**kw)
            with self.subTest(kw=kw),self.assertRaises(AssertionError):d.refined_enchant_proof(before,a,b,r,profile_id=PROFILE)
        ordered_wrong = [dict(rows[j], received_ms=rows[i]['received_ms']) for i,j in enumerate((1,0,2))]
        for r in (ordered_wrong,rows[:2],rows[1:],list(reversed(rows)),rows+[rows[-1]],
                  [*rows[:2],dict(rows[2],received_ms=after['bridge_ms']+1)]):
            with self.assertRaises(AssertionError):d.refined_enchant_proof(before,after,body,r,profile_id=PROFILE)

    def test_whole_two_purchase_normal_ui_and_real_asset_helper(self):
        with tempfile.TemporaryDirectory()as tmp:
            raw=Path(tmp)/'raw';raw.write_text('');s=fresh();x=Owned(s,raw);frozen={k:deepcopy(s['world']['inventory']['pocket'][k])for k in ('1','15','19')}
            with self.stack(x):d.run_refined_acquisition(x,raw,0,profile_id=PROFILE)
            self.assertEqual([r['receipt']['item']for r in x.report['refined_attack_receipts']],[201,877])
            self.assertEqual([r['path']for r in x.report['requests']],['/api/shop/open','/api/shop/close','/api/shop/open','/api/shop/buy','/api/shop/close']*2)
            self.assertEqual(s['world']['player']['gold']-x.s['world']['player']['gold'],5002500)
            self.assertEqual(x.page.ui.count('#shop-buy-cancel'),2)
            self.assertEqual({k:x.s['world']['inventory']['pocket'][k]for k in frozen},frozen)
            self.assertEqual(x.report['refined_material_item'],877)
            self.assertEqual(x.report['refined_attack_receipts'][1]['before']['shop_session']['catalog']['resource'],57)
            self.assertTrue(all(v['proof']['raw_rx_sse_verified_by_this_helper']is False for v in x.report['refined_asset_observations']))
            with self.stack(x),self.assertRaises(AssertionError):d.run_refined_acquisition(x,raw,0,profile_id=PROFILE)

    def test_whole_prepared_cancel_refresh_one_recovery_and_protected_records(self):
        with tempfile.TemporaryDirectory()as tmp:
            raw=Path(tmp)/'raw';raw.write_text('');s=fresh(prepared=True);x=Owned(s,raw)
            with self.stack(x):d.run_refined_prepared(x,raw,0,profile_id=PROFILE)
            self.assertEqual([r['path']for r in x.report['requests']],['/api/inventory/enchant','/api/resync'])
            self.assertIn('#enchant-cancel',x.page.ui);self.assertEqual(x.page.reloads,1)
            self.assertIsNone(x.s['world']['inventory_operation'])
            self.assertEqual(x.s['world']['inventory']['pocket']['20']['option'],4)
            for slot in ('1','15','19'):self.assertEqual(s['world']['inventory']['pocket'][slot],x.s['world']['inventory']['pocket'][slot])
            self.assertEqual(x.boundaries,['fresh','cancelled','enchant_confirmed','reloaded','before_resync','recovered','before_close'])

    def test_catalog_nonselected_change_missing_be_and_root_rejection_stop(self):
        for failure in ('bad_catalog','drop_be','purchase_confirmed'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory()as tmp:
                raw=Path(tmp)/'raw';raw.write_text('');x=Owned(fresh(),raw)
                if failure=='purchase_confirmed':x.failure=failure
                else:setattr(x,failure,True)
                with self.stack(x),self.assertRaises(AssertionError):d.run_refined_acquisition(x,raw,0,profile_id=PROFILE)
                self.assertLessEqual(sum(r['path']=='/api/shop/buy'for r in x.report['requests']),0 if failure=='bad_catalog'else 1)
                self.assertNotIn(877,[r['body'].get('expected',{}).get('resource')for r in x.report['requests']])

    def test_fresh_existing_partial_source_wrong_map_money_capacity_stop_zero_post(self):
        changes=(lambda s:s['world']['inventory']['pocket'].update({'20':d.ordinary(20,201)}),
                 lambda s:s['world']['inventory']['pocket'].update({'21':d.ordinary(21,877)}),
                 lambda s:s['world']['player'].update(gold=5002499),lambda s:s['world'].update(map='111'),
                 lambda s:s['world']['inventory']['pocket'].update({str(i):d.ordinary(i,999)for i in range(80)if str(i)not in s['world']['inventory']['pocket']}))
        for change in changes:
            with tempfile.TemporaryDirectory()as tmp:
                raw=Path(tmp)/'raw';raw.write_text('');s=fresh();change(s);x=Owned(s,raw)
                with self.stack(x),self.assertRaises(AssertionError):d.run_refined_acquisition(x,raw,0,profile_id=PROFILE)
                self.assertEqual(x.report['requests'],[])

    def test_mode_budgets_forbid_travel_cast_purchase_overflow_and_timeout(self):
        for prepared in (False,True):
            with tempfile.TemporaryDirectory()as tmp:
                raw=Path(tmp)/'raw';raw.write_text('');x=Owned(fresh(prepared=prepared),raw)
                with self.stack(x):
                    f=d.RefinedFlow(x,raw,0,prepared=prepared,profile_id=PROFILE);f.initialize()
                    for method in (f.return_scroll,f.gate):
                        with self.assertRaises(AssertionError):method()
                    bad='/api/shop/buy'if prepared else '/api/inventory/enchant'
                    x.report['requests']=[dict(path=bad)]
                    with self.assertRaises(AssertionError):f.budget()
                    x.report['requests']=[]
                    if not prepared:
                        f.merchant_moves={33:12,57:12};x.report['requests']=[dict(path='/api/move')]*24
                        f.budget();x.report['requests'].append(dict(path='/api/move'))
                        with self.assertRaises(AssertionError):f.budget()
                        x.report['requests']=[];f.merchant_moves={33:0,57:0}
                    with self.assertRaises(AssertionError):f.finish()
                    f.merchant_moves[33]=13
                    with self.assertRaises(AssertionError):f.budget()
                    f.merchant_moves[33]=0;f.deadline=0
                    with self.assertRaises(AssertionError):f.budget()

    def test_unknown_cast_or_effect_change_does_not_resync_or_ignore_assets(self):
        for failure in ('result2','effect_change'):
            with tempfile.TemporaryDirectory()as tmp:
                raw=Path(tmp)/'raw';raw.write_text('');x=Owned(fresh(prepared=True),raw)
                if failure=='result2':x.failure=failure
                else:x.effect_change=True
                with self.stack(x),self.assertRaises(AssertionError):d.run_refined_prepared(x,raw,0,profile_id=PROFILE)
                self.assertEqual([r['path']for r in x.report['requests']],['/api/inventory/enchant'])


if __name__=='__main__':unittest.main()
