"""T857 offline guards/raw counterexamples; archived T852 data, no config/network."""
import _paths
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'browser'))
import test_pet_stat_item_live as d
sys.path.pop(0)


class DelayedPetDriver(unittest.TestCase):
    def state(self,active=False):
        report=json.loads((d.ROOT/'docs/evidence/t852-delayed-recovery-actual01/report.json').read_text())
        s=deepcopy(next(v['state'] for v in report['steps'] if v['step']=='fresh_persistence_verified'))
        s['world']['pet_consumable_capabilities']['profiles'].append(dict(profile_id=d.DELAYED_PROFILE,
            item=4376,target='own_active_pet',quantity=1,stat='mp',stat_index=11,maximum_stat='max_mp',amount=20,client_delay_ms=231))
        if active:
            pet=s['world']['pets'].pop('1:0');pet.update(storage=0,slot=0)
            s['world']['pets']['0:0']=pet
            motion=deepcopy(s['latest'][0]);motion.update(slot=1,generation=pet['generation']);s['latest'].append(motion)
        return s

    def rows(self,*bodies):return [dict(epoch=460,data=b.hex()) for b in bodies]

    def test_exact_fresh_target_and_one_existing_item(self):
        for active in (False,True):
            s=self.state(active);self.assertEqual(d.delayed_choose(s,active=active)[0],d.DELAYED_ITEM)
            key='0:0' if active else '1:0'
            for mutate in (
                lambda w:w['inventory']['pocket']['19'].update(count=2),
                lambda w:w['inventory']['pocket']['19'].update(option=1),
                lambda w:w['inventory']['pocket'].update({'18':dict(d.DELAYED_ITEM,slot=18)}),
                lambda w:w['pets'][key].update(resource=270),
                lambda w:w['pets'][key].update(level=17),
                lambda w:w['pets'][key].update(status=1),
                lambda w:w['pets'][key]['stats'].__setitem__(11,33),
                lambda w:w['pet_consumable_capabilities']['profiles'][-1].update(client_delay_ms=230),
                lambda w:w['pet_consumable_capabilities']['profiles'][-1].update(target=3),
                lambda w:w.update(map='058')):
                bad=deepcopy(s);mutate(bad['world'])
                with self.assertRaises(AssertionError):d.delayed_choose(bad,active=active)
        # Historic 5/116,5/33 is only a baseline, not a forced fresh value.
        s=self.state();s['world']['pets']['1:0']['stats'][11]=7
        self.assertEqual(d.delayed_choose(s)[1]['stats'][11],7)

    def test_budget_excludes_every_extra_write(self):
        s=self.state();d.delayed_budget(s)
        for opcode in (132,141,140,78,120,160):
            bad=deepcopy(s);bad['packet_counts']['zone:send:'+str(opcode)]=1
            with self.assertRaises(AssertionError):d.delayed_budget(bad)
        s['packet_counts'].update({'zone:send:141':1,'zone:send:132':1,'zone:send:140':1})
        d.delayed_budget(s,summoned=1,used=1,recalled=1)
        with self.assertRaises(AssertionError):d.delayed_budget(s,summoned=2,used=1,recalled=1)

    def test_source_clear_and_target_mp_both_required(self):
        source=bytes.fromhex('851300');mp=bytes.fromhex('bd000b1900')
        rows=self.rows(source,mp)
        self.assertTrue(d.delayed_use_proof(rows,460,d.DELAYED_ITEM,dict(slot=0),25))
        self.assertTrue(d.delayed_use_proof(rows[::-1],460,d.DELAYED_ITEM,dict(slot=0),25))
        for rows in (self.rows(source),self.rows(mp),self.rows(source,bytes.fromhex('bd030b1900')),
                     self.rows(source,bytes.fromhex('bd010b1900')),self.rows(source,bytes.fromhex('bd000a1900')),
                     self.rows(source,bytes.fromhex('bd000b1a00')),self.rows(bytes.fromhex('851200'),mp)):
            with self.assertRaises(AssertionError):d.delayed_use_proof(rows,460,d.DELAYED_ITEM,dict(slot=0),25)
        with self.assertRaises(AssertionError):d.delayed_use_proof(self.rows(source,mp),461,d.DELAYED_ITEM,dict(slot=0),25)

    def test_summon_requires_ordered_correct_slot_pair(self):
        convert=bytes.fromhex('8f0000');full=bytes((0xbc,0))+struct.pack('<14HB',*([0]*14),0)
        self.assertTrue(d.delayed_summon_proof(self.rows(convert,full),460))
        for rows in (self.rows(convert),self.rows(full),self.rows(full,convert),self.rows(bytes.fromhex('8f0100'),full)):
            with self.assertRaises(AssertionError):d.delayed_summon_proof(rows,460)

    def test_asset_diffs_retained_and_nontarget_strict(self):
        class Report:
            report={}
            def save(self):pass
        x=Report();s=self.state();baseline=d.delayed_assets(s['world'])
        used=self.state(active=True);used['world']['inventory']['pocket'].pop('19');used['world']['pets']['0:0']['stats'][11]=25
        d.delayed_asset_check(x,baseline,used,'used',used=True,active=True)
        self.assertTrue(x.report['asset_differences']['used'])
        lower=deepcopy(used);lower['world']['pets']['0:0']['stats'][11]=5
        d.delayed_asset_check(x,baseline,lower,'rollback',used=True,active=True)
        self.assertTrue(any('decreased' in r for r in x.report['partial_reasons']))
        for mutate in (lambda w:w['player'].update(gold=w['player']['gold']+1),
                       lambda w:w['player']['stats'].__setitem__(11,14),
                       lambda w:w['pets']['1:2']['stats'].__setitem__(11,17),
                       lambda w:w['initial_sections'].update({'0x44':{}})):
            bad=deepcopy(used);mutate(bad['world'])
            with self.assertRaises(AssertionError):d.delayed_asset_check(x,baseline,bad,'bad',used=True,active=True)
            self.assertTrue(x.report['asset_differences']['bad'])

    def test_delay_positive_and_private_packet_filter(self):
        state=dict(profile_id='same-item-client-delay-v1',epoch=460,remaining_ms={'4376':57})
        self.assertTrue(d.delay_positive(state,460))
        for value in (0,-1,233,True,1.5,None):
            bad=deepcopy(state);bad['remaining_ms']['4376']=value;self.assertFalse(d.delay_positive(bad,460))
        self.assertFalse(d.delay_positive(state,461))
        with tempfile.TemporaryDirectory() as folder:
            raw=Path(folder)/'packets.ndjson';raw.write_text('\n'.join(json.dumps(r) for r in self.rows(b'\x98secret',b'\x85\x13\0\0')))
            self.assertEqual(len(d.delayed_rows(raw,0,460)),1)

    def test_archived_summon_recall_shapes_and_actual_pair(self):
        summon=json.loads((d.ROOT/'docs/evidence/t676-generated-pet-actual01/report.json').read_text())
        recall=json.loads((d.ROOT/'docs/evidence/t679-generated-pet-recall-actual02/report.json').read_text())
        for report,path,fields in ((summon,'/api/pets/summon',{'epoch','request_id','expected_source','active_slot','pocket_slot','expected_target'}),
                                   (recall,'/api/pets/recall',{'epoch','request_id','expected_source','active_slot'})):
            req=next(r for r in report['requests'] if r['path']==path)
            self.assertEqual(set(req['body']),fields)
            self.assertEqual(req['body']['expected_source']['resource'],269)
        raw=d.ROOT/'docs/evidence/t676-generated-pet-actual01/transition-packets.ndjson'
        self.assertTrue(d.delayed_summon_proof(d.delayed_rows(raw,0,314),314))

    def test_unknown_summon_or_use_never_proceeds_or_retries(self):
        for failure in ('summon','use'):
            fresh=self.state();summoned=self.state(True)
            summoned['world']['pet_operation']=dict(kind='pet_summon',request_id='summon',status='confirmed',
                active_slot=0,pocket_slot=0,source_generation=fresh['world']['pets']['1:0']['generation'])
            unknown=deepcopy(summoned)
            unknown['world']['inventory_operation']=dict(request_id='use',status='unconfirmed')
            if failure=='summon':summoned['world']['pet_operation']['status']='unconfirmed'
            queue=[fresh,summoned,unknown];current=[fresh]
            x=MagicMock();x.report={'requests':[]}
            def wait(predicate,**kwargs):
                current[0]=queue.pop(0);self.assertTrue(predicate(current[0]));return current[0]
            def snapshot(label,state=None):return state if state is not None else current[0]
            def click(selector,path,body,**kwargs):
                rid='summon' if path.endswith('summon') else 'use'
                x.report['requests'].append(dict(path=path,body=dict(body,request_id=rid)))
            x.wait.side_effect=wait;x.snapshot.side_effect=snapshot;x.click.side_effect=click
            with tempfile.TemporaryDirectory() as folder:
                raw=Path(folder)/'raw';raw.write_text('')
                with patch.object(d,'delayed_budget'),patch.object(d,'delayed_asset_check'),patch.object(d,'delayed_summon_proof',return_value={}):
                    with self.assertRaisesRegex(AssertionError,'unknown'):d.run_delayed(x,raw)
            self.assertEqual([r['path'] for r in x.report['requests']],
                ['/api/pets/summon']+([] if failure=='summon' else ['/api/inventory/use-pet-stat']))
            x.write.assert_not_called();x.close.assert_not_called()

if __name__=='__main__':unittest.main()
