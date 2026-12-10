"""T1335 synthetic normal transport; real881 production models and frozen assets.
Entry/source-attestation boundaries use the existing T1198 harness, never live I/O.
"""
import _paths
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
import test_refined_evasion_live as prior
import test_refined_strength_live as strength
import test_refined_agility_live as agility
import test_refined_accuracy_live as accuracy
from test_refined_attack_live import d

PROFILE='refined-wisdom-stone-881-v1'


def fresh(*,prepared=False,count=1):
    s=prior.fresh();p=s['world']['inventory']['pocket']
    p['20']=dict(d.ordinary(20,201),option=4,option_level=1)
    p['21']=dict(d.ordinary(21,201),option=8,option_level=1)
    p['22']=dict(d.ordinary(22,201),option=16,option_level=1)
    p['23']=dict(d.ordinary(23,201),option=32,option_level=1)
    p['13']=dict(d.ordinary(13,1027),count=86);p['14']=dict(d.ordinary(14,1018),count=93)
    for slot in ('2','6'):s['world']['inventory']['equipment'][slot]['synergy_level']=25
    s['shop_capabilities']['57']['purchase_profiles']['881']=dict(profile_id='ordinary-881-v1',item=881,max_count=999,generation='ordinary-zero-v1')
    if prepared:p.update({'24':d.ordinary(24,201),'25':dict(d.ordinary(25,881),count=count)})
    return s


def transact(before,**kw):return prior.transact(before,profile_id=PROFILE,**kw)


class Owned(prior.Owned):
    material_item=881
    profile_id=PROFILE


class WisdomLiveTests(unittest.TestCase):
    stack=prior.EvasionLiveTests.stack

    def test_exact_nine_capabilities_selection_legacy_prefixes_and_no_extra_targets(self):
        s=fresh(prepared=True);body=d.refined_selection(s,profile_id=PROFILE)
        self.assertEqual((body['material_slot'],body['target_slot']),(25,24))
        for change in (lambda s:s['enchant_capabilities'].update(profiles=s['enchant_capabilities']['profiles'][:8]),
                       lambda s:s['enchant_capabilities']['profiles'].reverse(),
                       lambda s:s['enchant_capabilities']['profiles'].append(deepcopy(s['enchant_capabilities']['profiles'][-1])),
                       lambda s:s['enchant_capabilities']['profiles'][-1].update(option=True),
                       lambda s:s['enchant_capabilities']['profiles'][-1].update(material_item=882),
                       lambda s:s['enchant_capabilities']['profiles'][-1].update(material_item=True),
                       lambda s:s['world']['inventory']['pocket'].update({'26':d.ordinary(26,881)}),
                       lambda s:s['world']['inventory']['pocket'].update({'26':d.ordinary(26,201)})):
            q=deepcopy(s);change(q)
            with self.assertRaises(AssertionError):d.refined_selection(q,profile_id=PROFILE)
        for old_profile,make,lengths in ((d.REFINED_PROFILE['profile_id'],prior.old.fresh,(4,5,6,7,8,9)),(prior.PROFILE,lambda:prior.fresh(prepared=True),(5,6,7,8,9)),(strength.PROFILE,lambda:strength.fresh(prepared=True),(6,7,8,9)),(agility.PROFILE,lambda:agility.fresh(prepared=True),(7,8,9)),(accuracy.PROFILE,lambda:accuracy.fresh(prepared=True),(8,9))):
            for n in lengths:
                q=make();q['enchant_capabilities']['profiles']=q['enchant_capabilities']['profiles'][:n]
                self.assertEqual(d.refined_selection(q,profile_id=old_profile)['expected_material']['item'],d.fixed_refined_profile(old_profile)['material_item'])
        for bad in (None,881,True,'refined-wisdom-stone-882-v1'):
            with self.assertRaises(AssertionError):d.fixed_refined_profile(bad)

    def test_real881_raw_proof_single_multi_order_option_and_uuid(self):
        for count in (1,9):
            before=fresh(prepared=True,count=count);after,body,rows=transact(before)
            proof=d.refined_enchant_proof(before,after,body,rows,profile_id=PROFILE)
            self.assertEqual(proof['model']['expected_after']['target']['option'],64)
            self.assertEqual(before['world']['inventory']['pocket']['25']['count'],count)
            for kw in ({'wrong_option':1},{'wrong_option':2},{'wrong_option':4},{'wrong_option':8},{'wrong_option':16},{'wrong_option':32},{'count_result':2},{'count_result':3},{'count_result':4}):
                a,b,r=transact(before,**kw)
                with self.assertRaises(AssertionError):d.refined_enchant_proof(before,a,b,r,profile_id=PROFILE)
            for r in (rows[:2],rows+[rows[-1]],[dict(rows[j],received_ms=rows[i]['received_ms'])for i,j in enumerate((1,0,2))]):
                with self.assertRaises(AssertionError):d.refined_enchant_proof(before,after,body,r,profile_id=PROFILE)
            bad=deepcopy(body);bad['request_id']='wrong'
            with self.assertRaises(AssertionError):d.refined_enchant_proof(before,after,bad,rows,profile_id=PROFILE)

    def test_acquisition_complete_two_actual_models_and_catalogs_protect_five_enhanced201(self):
        with tempfile.TemporaryDirectory()as tmp:
            raw=Path(tmp)/'raw';raw.write_text('');s=fresh();x=Owned(s,raw)
            with self.stack(x):d.run_refined_acquisition(x,raw,0,profile_id=PROFILE)
            self.assertEqual([r['receipt']['item']for r in x.report['refined_attack_receipts']],[201,881])
            self.assertEqual([r['path']for r in x.report['requests']],['/api/shop/open','/api/shop/close','/api/shop/open','/api/shop/buy','/api/shop/close']*2)
            self.assertEqual(s['world']['player']['gold']-x.s['world']['player']['gold'],5002500)
            self.assertEqual(len(x.report['refined_catalog_proofs']),4)
            self.assertEqual(x.page.ui.count('#shop-buy-cancel'),2)
            self.assertEqual(x.report['refined_material_item'],881)
            for slot,row in s['world']['inventory']['pocket'].items():self.assertEqual(row,x.s['world']['inventory']['pocket'][slot])
            with self.stack(x),self.assertRaises(AssertionError):d.run_refined_acquisition(x,raw,0,profile_id=PROFILE)

    def test_prepared_cancel_reload_and_once_recovery_keep_five_old_targets(self):
        with tempfile.TemporaryDirectory()as tmp:
            raw=Path(tmp)/'raw';raw.write_text('');s=fresh(prepared=True);x=Owned(s,raw)
            with self.stack(x):d.run_refined_prepared(x,raw,0,profile_id=PROFILE)
            self.assertEqual([r['path']for r in x.report['requests']],['/api/inventory/enchant','/api/resync'])
            self.assertIn('#enchant-cancel',x.page.ui);self.assertEqual(x.page.reloads,1)
            self.assertIsNone(x.s['world']['inventory_operation'])
            self.assertEqual(x.s['world']['inventory']['pocket']['24']['option'],64)
            for slot in ('1','15','19','20','21','22','23'):self.assertEqual(s['world']['inventory']['pocket'][slot],x.s['world']['inventory']['pocket'][slot])
            self.assertEqual(x.boundaries,['fresh','cancelled','enchant_confirmed','reloaded','before_resync','recovered','before_close'])

    def test_capability_or_initial_assets_missing_before_first_business_zero_post(self):
        edits=(lambda s:s['enchant_capabilities'].update(profiles=s['enchant_capabilities']['profiles'][:8]),lambda s:s.pop('enchant_capability'),
               lambda s:s['world']['inventory']['pocket'].update({'24':d.ordinary(24,201)}),
               lambda s:s['world']['inventory']['pocket'].update({'25':d.ordinary(25,881)}),
               lambda s:s['world']['player'].update(gold=5002499),
               lambda s:s['world']['inventory']['pocket'].update({str(i):d.ordinary(i,999)for i in range(80)if str(i)not in s['world']['inventory']['pocket']}))
        for edit in edits:
            with tempfile.TemporaryDirectory()as tmp:
                raw=Path(tmp)/'raw';raw.write_text('');s=fresh();edit(s);x=Owned(s,raw)
                with self.stack(x),self.assertRaises(AssertionError):d.run_refined_acquisition(x,raw,0,profile_id=PROFILE)
                self.assertEqual(x.report['requests'],[])

    def test_changed_catalog_missing_be_root_rejection_stop_before_material_purchase(self):
        for failure in ('bad_catalog','drop_be','purchase_confirmed'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory()as tmp:
                raw=Path(tmp)/'raw';raw.write_text('');x=Owned(fresh(),raw)
                if failure=='purchase_confirmed':x.failure=failure
                else:setattr(x,failure,True)
                with self.stack(x),self.assertRaises(AssertionError):d.run_refined_acquisition(x,raw,0,profile_id=PROFILE)
                self.assertLessEqual(sum(r['path']=='/api/shop/buy'for r in x.report['requests']),0 if failure=='bad_catalog'else 1)
                self.assertNotIn(881,[r['body'].get('expected',{}).get('resource')for r in x.report['requests']])

    def test_partial_conflict_and_effect_change_never_recover(self):
        for failure in ('result2','effect_change'):
            with tempfile.TemporaryDirectory()as tmp:
                raw=Path(tmp)/'raw';raw.write_text('');x=Owned(fresh(prepared=True),raw)
                if failure=='result2':x.failure=failure
                else:x.effect_change=True
                with self.stack(x),self.assertRaises(AssertionError):d.run_refined_prepared(x,raw,0,profile_id=PROFILE)
                self.assertEqual([r['path']for r in x.report['requests']],['/api/inventory/enchant'])

    def test_dynamic_empty_and_frozen_profile_quote_no_arbitrary_mapping(self):
        q=dict(resource=57,mode=0,tax_ratio=100,items=[dict(kind=2,resource=881,base_price=5000000,slot=49)])
        owner=SimpleNamespace(evasion=True,profile=deepcopy(d.WISDOM_PROFILE),sources=deepcopy(d.WISDOM_SOURCES))
        self.assertEqual(d.RefinedFlow.purchase_quote(owner,q,881)[1]['slot'],49)
        for change in ('price','tax','source','profile','material'):
            bad=deepcopy(q);o=deepcopy(owner);item=881
            if change=='price':bad['items'][0]['base_price']+=1
            elif change=='tax':bad['tax_ratio']=True
            elif change=='source':o.sources[881]=(57,[97,104],5000001)
            elif change=='profile':o.profile['option']=True
            else:item=877
            with self.assertRaises(AssertionError):d.RefinedFlow.purchase_quote(o,bad,item)
        with tempfile.TemporaryDirectory()as tmp:
            raw=Path(tmp)/'raw';raw.write_text('');s=fresh();s['world']['inventory']['pocket'].pop('2');x=Owned(s,raw)
            with self.stack(x):d.run_refined_acquisition(x,raw,0,profile_id=PROFILE)
            self.assertEqual(x.s['world']['inventory']['pocket']['2']['item'],201)

    def test_phase_budgets_order_revocation_and_no_travel(self):
        for prepared in (False,True):
            with tempfile.TemporaryDirectory()as tmp:
                raw=Path(tmp)/'raw';raw.write_text('');x=Owned(fresh(prepared=prepared),raw)
                with self.stack(x):
                    f=d.RefinedFlow(x,raw,0,prepared=prepared,profile_id=PROFILE);f.initialize()
                    for method in (f.return_scroll,f.gate):
                        with self.assertRaises(AssertionError):method()
                    if not prepared:
                        with self.assertRaises(AssertionError):f.purchase(881)
                        f.merchant_moves={33:12,57:12};x.report['requests']=[dict(path='/api/move')]*24;f.budget()
                        x.report['requests'].append(dict(path='/api/move'))
                        with self.assertRaises(AssertionError):f.budget()
                        x.report['requests']=[];f.merchant_moves={33:0,57:0}
                    for path in (['/api/shop/buy','/api/move']if prepared else ['/api/resync','/api/inventory/enchant','/api/inventory/use-return-scroll']):
                        x.report['requests']=[dict(path=path)]
                        with self.assertRaises(AssertionError):f.budget()
                    x.report['requests']=[]
                    with self.assertRaises(AssertionError):f.finish()
                    x.s['enchant_capabilities'].update(profiles=x.s['enchant_capabilities']['profiles'][:8])
                    with self.assertRaises(AssertionError):f.check(x.s)
                    f.deadline=0
                    with self.assertRaises(AssertionError):f.budget()


    def test_each_of_five_enhanced_targets_stays_fully_protected(self):
        for slot in ('19','20','21','22','23'):
            with self.subTest(slot=slot), tempfile.TemporaryDirectory() as tmp:
                raw=Path(tmp)/'raw';raw.write_text('');x=Owned(fresh(),raw)
                with self.stack(x):
                    flow=d.RefinedFlow(x,raw,0,prepared=False,profile_id=PROFILE);flow.initialize()
                    changed=deepcopy(x.s);changed['world']['inventory']['pocket'][slot]['option_level']+=1
                    with self.assertRaises(AssertionError):flow.check(changed)
                    self.assertEqual(x.report['requests'],[])


if __name__=='__main__':unittest.main()
