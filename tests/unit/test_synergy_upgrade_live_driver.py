"""T1226 normal-control composition in memory, with real T1225 models/proofs.

The page/HTTP and root ownership boundary are synthetic. Asset/proof functions
are not mocked. These tests neither create a browser nor call the live stack.
"""
import _paths
from copy import deepcopy
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'browser'))
import test_equipment_enchant_live as d
import test_synergy_upgrade_assets as fixtures


class Locator:
    def __init__(self,page,name):self.page,self.name=page,name
    def select_option(self,value):
        self.page.ui.append((self.name,value));self.page.selected[self.name]=value
    def click(self):
        self.page.ui.append(self.name)
        if self.name.endswith('-cancel') and self.page.owner.fault=='cancel_post':
            self.page.owner.report['requests'].append(dict(path='/api/equipment/unequip',body={}))
    def inner_text(self):
        if self.name=='#synergy-preview':
            return ('消耗 1 件，原规则固定升一级，消费与结果仍需服务器完整确认'
                    if self.page.owner.material_item==1027 else '消耗 1 件，可能升一级或降一级')
        which='pocket'if '#equipment-source'in self.page.selected else'equipment'
        field='#equipment-source'if which=='pocket'else'#equipment-worn'
        item=self.page.owner.s['world']['inventory'][which][self.page.selected[field]]
        return f"附加 {item['option']}/{item['option_level']}，协同 {item['synergy']}/{item['synergy_level']}"


class Page:
    def __init__(self,owner):self.owner=owner;self.ui=[];self.selected={};self.reloads=0
    def locator(self,name):return Locator(self,name)
    def wait_for_function(self,*args,**kwargs):self.ui.append(('wait',args[0]))
    def reload(self,**kwargs):
        self.reloads+=1
        if self.owner.fault=='reload_post':self.owner.report['requests'].append(dict(path='/api/resync',body={}))
        if self.owner.fault=='reload_receipt':self.owner.s['equipment_operation']=None
    def evaluate(self,*args,**kwargs):raise AssertionError('No live JS/HTTP execution in memory fixture')


class Owned(d.OwnedSession):
    def __init__(self,state,raw,*,code=0,fault=None,material_item=1018):
        self.s=deepcopy(state);self.raw=raw;self.code=code;self.fault=fault
        self.material_item=material_item
        self.page=Page(self);self.extra_sources=();self.source={}
        self.report=dict(requests=[],steps=[],errors=[]);self.boundaries=[];self.released=True
    def save(self):pass
    def state(self):return deepcopy(self.s)
    def snapshot(self,label,state=None):
        s=self.state()if state is None else state
        self.report['steps'].append(dict(step=label,state=deepcopy(s)));return s
    def shot(self,label):self.page.ui.append(('shot',label))
    def panel(self,name):self.page.ui.append(('panel',name))
    def wait(self,predicate,**kwargs):
        if not predicate(self.state()):raise AssertionError('Finite pending timeout, no resend')
        return self.state()
    def synergy_upgrade_boundary(self,stage,before,after):
        self.boundaries.append(stage)
        if stage in ('unequip_confirmed','synergy_confirmed','synergy_rejected','equip_confirmed'):
            record=self.report['synergy_upgrade_receipts'][-1]
            assert record['before']==before and record['after']==after and record['body']['request_id']==record['receipt']['request_id']
        return 1 if self.fault=='truthy_root'else self.fault!=stage
    def append_rows(self,rows):
        with self.raw.open('a')as out:
            for row in rows:out.write(json.dumps(row)+'\n')
    def click(self,selector,path,expected,*,fresh=False):
        assert fresh is True
        if path.startswith('/api/equipment/'):
            kind=path.rsplit('/',1)[1];after,record,rows=fixtures.equipment(self.s,kind,material_item=self.material_item)
        else:
            assert path=='/api/inventory/synergy-upgrade';after,record,rows=fixtures.upgrade(self.s,self.code,material_item=self.material_item)
        assert {k:v for k,v in record['body'].items()if k!='request_id'}==expected
        self.report['requests'].append(dict(path=path,body=deepcopy(record['body']),http_status=200));self.page.ui.append(selector)
        if path=='/api/inventory/synergy-upgrade':
            if self.fault=='missing_debit':rows=[r for r in rows if not bytes.fromhex(r['data'])[:2]==bytes((0x85,record['body']['material_slot']))]
            if self.fault=='reversed':rows[0]['data'],rows[1]['data']=rows[1]['data'],rows[0]['data']
            if self.fault=='new68':rows[1]['data']=fixtures.full(after['world']['inventory']).hex()
            if self.fault=='partial':after['world']['inventory_operation']['status']='unconfirmed'
            if self.fault=='unknown_epoch':after['epoch']+=1
        if path=='/api/equipment/unequip':
            if self.fault=='budget':after['world']['player']['budget']+=1;after['latest'][0]['budget']+=1
            if self.fault=='effects':after['world']['player']['effects']=[dict(kind=29,slot=14)]
            if self.fault=='pet':after['world']['pets']['1:0']['stats'][0]+=1
            if self.fault=='timer':after['world']['inventory']['pocket']['1']['duration']=1
            if self.fault in ('wrong_slot','remote_actor'):
                b=bytearray.fromhex(rows[-1]['data']);b[5 if self.fault=='wrong_slot' else 1]^=4
                rows[-1]['data']=b.hex()
            if self.fault=='receipt_uuid':after['equipment_operation']['request_id']='wrong-request'
            if self.fault=='source_field':
                b=bytearray.fromhex(rows[0]['data']);b[7]^=1;rows[0]['data']=b.hex()
        self.s=after;self.append_rows(rows)
    def write(self,path,body,action,*,fresh=False):
        assert path=='/api/resync'and body==dict(epoch=self.s['epoch'])and fresh is False
        self.report['requests'].append(dict(path=path,body=deepcopy(body),http_status=200))
        self.s,rows=fixtures.recovery(self.s)
        if self.fault=='recovery_equipment':self.s['equipment_operation']=None
        if self.fault=='recovery_inventory':self.s['world']['inventory_operation']=deepcopy(self.report['synergy_upgrade_receipts'][1]['receipt'])
        self.append_rows(rows)
    def close(self):raise AssertionError('Driver must leave normal logout to root')


class SynergyLiveTests(unittest.TestCase):
    def stack(self):
        stack=ExitStack()
        stack.enter_context(patch.object(d,'source_hashes',return_value={}))
        return stack

    def owned(self,folder,code=0,fault=None,*,material_item=1018,mutate=None):
        raw=Path(folder)/'raw.ndjson';raw.write_text('')
        s=fixtures.fresh(material_item=material_item)
        if mutate:mutate(s)
        s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        rows=fixtures.entry_rows(s);x=Owned(s,raw,code=code,fault=fault,material_item=material_item);x.append_rows(rows)
        return x,raw

    def test_real_model_upgrade_downgrade_and_clean_refusal_restore(self):
        for code,outcome in ((0,'upgraded'),(2,'downgraded'),(5,'rejected_restored'),(6,'rejected_restored')):
            with self.subTest(code=code),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,code);initial=deepcopy(x.s)
                final=d.run_synergy_upgrade(x,raw,0)
                self.assertEqual([r['path']for r in x.report['requests']],list(d.SYNERGY_PATHS))
                self.assertEqual(x.report['synergy_upgrade_outcome'],outcome)
                self.assertEqual(final,x.s);self.assertEqual(x.page.reloads,1)
                self.assertEqual([r['kind']for r in x.report['synergy_upgrade_receipts']],['unequip','synergy_upgrade','equip'])
                self.assertEqual(final['world']['inventory']['equipment']['6']['synergy_level'],24+(1 if code==0 else -1 if code==2 else 0))
                self.assertEqual(final['world']['inventory']['pocket']['14']['count'],initial['world']['inventory']['pocket']['14']['count']-(code in (0,2)))
                self.assertIn('#synergy-cancel',x.page.ui);self.assertEqual(x.page.ui.count('#equipment-cancel'),2)
                self.assertTrue(final['equipment_operation']['prior_session']);self.assertIsNone(final['world']['inventory_operation'])
                self.assertTrue(x.report['synergy_upgrade_observations'])

    def test_missing_debit_partial_and_new_epoch_never_restore_or_resend(self):
        for fault in ('missing_debit','reversed','new68','partial','unknown_epoch'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,fault=fault)
                with self.assertRaises((AssertionError,ValueError)):d.run_synergy_upgrade(x,raw,0)
                self.assertEqual([r['path']for r in x.report['requests']],list(d.SYNERGY_PATHS[:2]))
                self.assertEqual(x.page.reloads,0)
                with self.assertRaises(AssertionError):d.run_synergy_upgrade(x,raw,0)
                self.assertEqual(len(x.report['requests']),2)

    def test_real_full_assets_reject_budget_effect_pet_or_unknown_timer(self):
        for fault in ('budget','effects','pet','timer'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,fault=fault)
                with self.assertRaises((AssertionError,ValueError)):d.run_synergy_upgrade(x,raw,0)
                self.assertEqual([r['path']for r in x.report['requests']],[d.SYNERGY_PATHS[0]])

    def test_cancel_post_and_refresh_mutation_stop(self):
        for fault in ('cancel_post','reload_post','reload_receipt'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,fault=fault)
                with self.assertRaises((AssertionError,ValueError)):d.run_synergy_upgrade(x,raw,0)
                self.assertFalse(x.report.get('synergy_upgrade_observed',False))
                self.assertEqual(len(x.report['synergy_upgrade_receipts']),0 if fault=='cancel_post'else 3)

    def test_two_recovery_history_contracts_are_not_interchangeable(self):
        for fault in ('recovery_equipment','recovery_inventory'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,fault=fault)
                with self.assertRaises((AssertionError,ValueError)):d.run_synergy_upgrade(x,raw,0)
                self.assertEqual(len(x.report['requests']),4)
                self.assertNotIn('before_close',x.boundaries)

    def test_root_callback_exact_true_and_stage_refusal(self):
        for fault in ('truthy_root','unequip_confirmed','synergy_confirmed'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,fault=fault)
                with self.assertRaises(AssertionError):d.run_synergy_upgrade(x,raw,0)
                self.assertEqual(len(x.report['requests']),{'truthy_root':0,'unequip_confirmed':1,'synergy_confirmed':2}[fault])

    def test_fresh_owner_map_source_and_budget_fail_before_write(self):
        for field in ('map','owner','missing_source','noempty'):
            with self.subTest(field=field),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder)
                if field=='map':x.s['map']=x.s['world']['map']='111'
                elif field=='owner':x.s['world']['player']['name']='other'
                elif field=='missing_source':del x.s['world']['inventory']['pocket']['14']
                else:
                    for i in range(80):x.s['world']['inventory']['pocket'].setdefault(str(i),d.ordinary(i,201))
                with self.assertRaises((AssertionError,ValueError)):d.run_synergy_upgrade(x,raw,0)
                self.assertEqual(x.report['requests'],[])
        with tempfile.TemporaryDirectory()as folder,self.stack():
            x,raw=self.owned(folder);f=d.SynergyFlow(x,raw,0);f.deadline=-1
            with self.assertRaises(AssertionError):f.initialize()
            self.assertEqual(x.report['requests'],[])

    def test_attempt_is_reserved_before_unknown_click_and_no_other_paths(self):
        with tempfile.TemporaryDirectory()as folder,self.stack():
            x,raw=self.owned(folder);f=d.SynergyFlow(x,raw,0);f.initialize()
            with patch.object(x,'click',side_effect=AssertionError('uncertain dispatch')):
                with self.assertRaises(AssertionError):f.equipment('unequip')
            self.assertEqual(f.attempted,{'unequip'})
            with self.assertRaises(AssertionError):f.equipment('unequip')
            for path in ('/api/move','/api/shop/buy','/api/logout','/api/characters/cancel'):
                x.report['requests']=[dict(path=path)]
                with self.assertRaises(AssertionError):f.budget()

    def test_blessed_real_model_success_and_clean_refusal_restore_slot2(self):
        for code,outcome in ((0,'upgraded'),(5,'rejected_restored'),(6,'rejected_restored')):
            with self.subTest(code=code),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,code,material_item=1027);initial=deepcopy(x.s)
                final=d.run_synergy_upgrade(x,raw,0,material_item=1027)
                self.assertEqual([r['path']for r in x.report['requests']],list(d.SYNERGY_PATHS))
                self.assertEqual(x.report['synergy_upgrade_outcome'],outcome)
                self.assertEqual(x.report['synergy_upgrade_mode']['equipment_slot'],2)
                self.assertEqual(final['world']['inventory']['equipment']['2']['synergy_level'],24+(code==0))
                self.assertEqual(final['world']['inventory']['equipment']['6'],initial['world']['inventory']['equipment']['6'])
                self.assertEqual(final['world']['inventory']['pocket']['14'],initial['world']['inventory']['pocket']['14'])
                self.assertEqual([r['body']['equipment_slot'] for r in x.report['synergy_upgrade_receipts'] if r['kind']!='synergy_upgrade'],[2,2])
                self.assertEqual(x.page.ui.count('#equipment-cancel'),2);self.assertIn('#synergy-cancel',x.page.ui)
                self.assertEqual(x.page.reloads,1);self.assertTrue(final['equipment_operation']['prior_session'])
                self.assertIsNone(final['world']['inventory_operation'])

    def test_blessed_conflict2_even_late_inventory_packets_never_restores(self):
        for late in (False,True):
            with self.subTest(late=late),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,2,material_item=1027)
                original=x.click
                def click(selector,path,expected,**kwargs):
                    original(selector,path,expected,**kwargs)
                    if late and path=='/api/inventory/synergy-upgrade':
                        op=x.s['world']['inventory_operation'];target=op['target'];source=op['material']
                        x.append_rows([dict(epoch=x.s['epoch'],received_ms=x.s['bridge_ms']-20+i,
                            data=fixtures.delta(item['slot'],item).hex()) for i,item in enumerate(
                            (dict(source,count=source['count']-1),dict(target,synergy_level=target['synergy_level']-1)))])
                x.click=click
                with self.assertRaises(AssertionError):d.run_synergy_upgrade(x,raw,0,material_item=1027)
                self.assertEqual([r['path']for r in x.report['requests']],list(d.SYNERGY_PATHS[:2]))
                op=x.s['world']['inventory_operation'];self.assertEqual(op['status'],'conflict')
                self.assertEqual(op['observed']['result']['result'],2);self.assertIsNone(op['expected_after']['target'])
                self.assertEqual(x.page.reloads,0);self.assertNotIn('synergy_confirmed',x.boundaries)

    def test_blessed_dynamic_slots_and_unequip_receipt_identity(self):
        def moved(s):
            p=s['world']['inventory']['pocket'];r=next(r for r in p.values()if r['item']==1027)
            del p[str(r['slot'])];p['79']=dict(r,slot=79)
            timer=p.pop('4');p[str(r['slot'])]=dict(timer,slot=r['slot'])
        with tempfile.TemporaryDirectory()as folder,self.stack():
            x,raw=self.owned(folder,material_item=1027,mutate=moved)
            d.run_synergy_upgrade(x,raw,0,material_item=1027)
            self.assertEqual(x.report['synergy_upgrade_selection']['material_slot'],79)
            self.assertEqual(x.report['synergy_upgrade_receipts'][0]['receipt']['pocket_slot'],4)
        for fault in ('wrong_slot','remote_actor','receipt_uuid','source_field'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,material_item=1027,fault=fault)
                with self.assertRaises((AssertionError,ValueError)):d.run_synergy_upgrade(x,raw,0,material_item=1027)
                self.assertEqual(len(x.report['requests']),1)

    def test_blessed_revoke_cross_material_and_zero_write_controls(self):
        for change in ('revoke','cross'):
            with self.subTest(change=change),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,material_item=1027)
                f=d.SynergyFlow(x,raw,0,material_item=1027);f.initialize()
                if change=='revoke':x.s['synergy_upgrade_capabilities']['profiles']=[]
                else:x.s['world']['inventory']['pocket'][str(f.selection['material_slot'])]['item']=1018
                with self.assertRaises((AssertionError,ValueError)):f.equipment('unequip')
                self.assertEqual(x.report['requests'],[])
        for fault in ('cancel_post','reload_post','reload_receipt'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder,material_item=1027,fault=fault)
                with self.assertRaises((AssertionError,ValueError)):d.run_synergy_upgrade(x,raw,0,material_item=1027)
                self.assertFalse(x.report.get('synergy_upgrade_observed',False))
        for material in (True,1018.0,1027.0,'1027',1028,None):
            with self.subTest(material=material),tempfile.TemporaryDirectory()as folder,self.stack():
                x,raw=self.owned(folder)
                with self.assertRaises((AssertionError,ValueError)):d.SynergyFlow(x,raw,0,material_item=material)
                self.assertEqual(x.report['requests'],[])

    def test_wear_raw_exact_selected_slot_and_true_integer(self):
        from test_enchanted_equipment_live_driver import packets,player
        for kind in ('equip','unequip'):
            item,rows=packets(kind);b=bytearray.fromhex(rows[-1]['data']);b[3 if kind=='equip'else 5]=2
            rows[-1]['data']=b.hex();item=dict(item,slot=22 if kind=='equip'else 2)
            proof=d.wear_raw(rows,9,kind,7,item,22,player(),equipment_slot=2)
            self.assertEqual(proof['equipment'][0]['parsed']['slot'],2)
            for slot in (6,True,2.0,'2',0,11,None):
                with self.subTest(kind=kind,slot=slot),self.assertRaises(AssertionError):
                    d.wear_raw(rows,9,kind,7,item,22,player(),equipment_slot=slot)


if __name__=='__main__':unittest.main()
