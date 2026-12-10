"""T1245 real pure models/decoders on synthetic packets; no live1027 result."""
import _paths
from copy import deepcopy
import hashlib
import gzip
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import equipment_profiles as profiles
from equipment_session import EquipmentSession, ITEMS
from synergy_upgrade import (SynergyUpgrade, synergy_capability, synergy_capabilities,
                             synergy_material, synergy_target, synergy_result)
from test_synergy_upgrade import record, apply85, public_fixtures as ordinary_fixtures
from test_equipment_intent import Flow, row

ROOT=Path(__file__).resolve().parents[2]


def make(count=87, level=24):
    source=record(1027,13,count)
    target=record(9003,21,option=8,option_level=10,synergy=194,synergy_level=level)
    pocket={'13':source,'21':target,'14':record(1018,14,93),'1':record(8593,1,93)}
    return SynergyUpgrade('blessed-test',13,source,21,target,pocket),pocket


def event(intent,pocket,name,code=0):
    if name=='result':return intent.observe_result(pocket,synergy_result(bytes((0xc4,code,2,21))))
    if name=='material':
        return apply85(intent,pocket,13,dict(pocket['13'],count=pocket['13']['count']-1)if pocket['13']['count']>1 else None)
    return apply85(intent,pocket,21,dict(pocket['21'],synergy_level=pocket['21']['synergy_level']+(1 if code==0 else -1)))


def public_fixtures():
    cases={'ordinary_'+key:value for key,value in ordinary_fixtures()['cases'].items()}
    for name,count in (('blessed_upgrade',87),('blessed_last_item',1)):
        intent,p=make(count);states=[intent.public()]
        for step in ('result','material','target'):event(intent,p,step);states.append(intent.public())
        cases[name]=states
    for code in (5,6,2):
        intent,p=make();states=[intent.public()];event(intent,p,'result',code);states.append(intent.public())
        cases['blessed_result'+str(code)]=states
    for name,steps,finish in (('blessed_partial',('result','material'),'unconfirmed'),
                              ('blessed_new68',('result',),'full'),
                              ('blessed_nonatomic',('result','target'),None),
                              ('blessed_before_result',('material',),None)):
        intent,p=make();states=[intent.public()]
        for step in steps:event(intent,p,step);states.append(intent.public())
        if finish:
            intent.observe(p,full=True)if finish=='full'else intent.finish(finish)
            states.append(intent.public())
        cases[name]=states
    intent,p=make();event(intent,p,'result');event(intent,p,'material');states=[intent.public()]
    event(intent,p,'result',2);states.append(intent.public());cases['blessed_contradictory_result']=states
    intent,p=make();intent.observe_result(p,synergy_result(bytes((0xc4,0,2,22))))
    cases['blessed_wrong_slot']=[intent.public()]
    return dict(synthetic=True,actual_game_server=False,capability=synergy_capability(),
                capabilities=synergy_capabilities(),cases=cases)


class BlessedSynergyTests(unittest.TestCase):
    def test_exact_capabilities_default_compatibility_and_aliases(self):
        old=synergy_capability();new=synergy_capability(1027)
        self.assertEqual(old,synergy_capability(1018))
        self.assertEqual(new,dict(profile_id='blessed-synergy-upgrade-1027-v1',material_item=1027,
            target_items=[9003],quantity=1,min_level=1,max_level=24,random=False))
        self.assertEqual(synergy_capabilities(),{'profiles':[old,new]})
        for value in (None,True,False,1027.0,'1027',875,0,-1,[]):self.assertIsNone(synergy_capability(value))
        c=synergy_capabilities();c['profiles'][1]['target_items'].append(9004)
        self.assertEqual(synergy_capability(1027)['target_items'],[9003])

    def test_old1018_public_fixtures_exact_archived_shape(self):
        archived=json.loads((ROOT/'docs/evidence/t1218-delivery/public-fixtures.json').read_text())
        actual=ordinary_fixtures()
        self.assertEqual(actual,{k:archived[k]for k in actual})

    def test_original813_c4_and_two85_replay_same_full_public(self):
        from gameplay import inventory_delta
        folder=ROOT/'docs/evidence/t1227-synergy-actual01/actual'
        report_raw=gzip.decompress((folder/'report.json.gz').read_bytes())
        report=json.loads(report_raw)
        raw=gzip.decompress((folder/'packets.ndjson.gz').read_bytes())
        self.assertEqual(hashlib.sha256(raw).hexdigest(),report['raw_sha256'])
        self.assertEqual(report['status'],'failed')  # Historical recovery stop remains unchanged.
        entries=[e for e in report['synergy_upgrade_receipts']if e['kind']=='synergy_upgrade']
        self.assertEqual(len(entries),1);e=entries[0];body=e['body']
        pocket=deepcopy(e['before']['world']['inventory']['pocket'])
        intent=SynergyUpgrade(body['request_id'],body['material_slot'],body['expected_material'],
                              body['target_slot'],body['expected_target'],pocket)
        actual=[]
        for line in raw.splitlines():
            row=json.loads(line)
            if row['epoch']!=e['before']['epoch'] or not e['before']['bridge_ms']<row['received_ms']<=e['after']['bridge_ms']:continue
            packet=bytes.fromhex(row['data'])
            if packet[0]==0xc4:
                actual.append(packet[0]);intent.observe_result(pocket,synergy_result(packet))
            elif packet[0]==0x85:
                actual.append(packet[0]);slot,item=inventory_delta(packet)
                if item is None:pocket.pop(str(slot),None)
                else:pocket[str(slot)]=item
                intent.observe(pocket,slot)
        self.assertEqual(actual,[0xc4,0x85,0x85]);self.assertEqual(intent.public(),e['receipt'])
        self.assertEqual(pocket,e['after']['world']['inventory']['pocket'])

    def test_material_target_types_ranges_and_cross_family_reject(self):
        _,p=make();source,target=p['13'],p['21']
        self.assertTrue(synergy_material(source,13,1027));self.assertTrue(synergy_target(target,21,1027))
        self.assertFalse(synergy_material(source,13));self.assertFalse(synergy_target(target,21))
        for material,target_item in ((1018,9003),(1027,9004),(1027,201),(1018,9002)):
            q=deepcopy(p);q['13']['item']=material;q['21']['item']=target_item
            with self.assertRaises(ValueError):SynergyUpgrade('cross',13,q['13'],21,q['21'],q)
        for slot,base,validator in ((13,source,synergy_material),(21,target,synergy_target)):
            for field,value in base.items():
                for bad in (True,float(value),str(value),-1):self.assertFalse(validator(dict(base,**{field:bad}),slot,1027))
            self.assertFalse(validator(dict(base,extra=0),slot,1027))
        for count in (1,999):self.assertTrue(synergy_material(dict(source,count=count),13,1027))
        for count in (0,1000):self.assertFalse(synergy_material(dict(source,count=count),13,1027))
        for key in ('option','option_level','duration','synergy','synergy_level'):
            self.assertFalse(synergy_material(dict(source,**{key:1}),13,1027))
        for level in (0,25,255):self.assertFalse(synergy_target(dict(target,synergy_level=level),21,1027))
        for wrong in (None,dict(profiles.profile(9003),equip_type=23),dict(profiles.profile(9003),equip_part0=6)):
            with patch('synergy_upgrade.equipment_profile',return_value=wrong):self.assertFalse(synergy_target(target,21,1027))

    def test_fixed_increment_requires_complete_order_and_preserves_aux(self):
        for count in (1,2,999):
            for level in (1,24):
                intent,p=make(count,level);before=deepcopy(p)
                self.assertIsNone(event(intent,p,'result'));self.assertFalse(intent.writable(p))
                self.assertEqual(intent.public()['status'],'pending')
                self.assertIsNone(event(intent,p,'material'));self.assertEqual(intent.public()['status'],'pending')
                self.assertEqual(event(intent,p,'target'),'confirmed')
                self.assertEqual(p['21'],dict(before['21'],synergy_level=level+1))
                self.assertEqual(p.get('13'),dict(before['13'],count=count-1)if count>1 else None)
                self.assertEqual(p['14'],before['14']);self.assertEqual(p['1'],before['1'])

    def test_result2_never_builds_downgrade_or_repaired_by_late85(self):
        for level in (1,24):
            intent,p=make(level=level);self.assertEqual(event(intent,p,'result',2),'conflict')
            frozen=intent.public();self.assertIsNone(frozen['expected_after']['target'])
            self.assertEqual(frozen['observed']['result'],{'result':2,'target_slot':21})
            event(intent,p,'material');event(intent,p,'target',2);intent.observe(p,full=True)
            self.assertEqual(intent.public(),frozen)

    def test_clean5_6_rejected_and_contradiction_keeps_actual_first_prefix(self):
        for code in (5,6):
            intent,p=make();before=deepcopy(p);self.assertEqual(event(intent,p,'result',code),'rejected')
            self.assertEqual(p,before);self.assertEqual(intent.public()['expected_after']['target'],before['21'])
            self.assertFalse(intent.public()['observed']['material']);self.assertFalse(intent.public()['observed']['target'])
        intent,p=make();event(intent,p,'result');event(intent,p,'material');before=intent.public()
        self.assertEqual(event(intent,p,'result',2),'conflict')
        self.assertEqual(intent.public()['observed'],before['observed']);self.assertEqual(intent.public()['expected_after'],before['expected_after'])

    def test_partial_new68_nonatomic_and_other_asset_changes_never_confirm(self):
        for prefix in ((),('result',),('result','material')):
            intent,p=make()
            for name in prefix:event(intent,p,name)
            observed=intent.public()['observed'];self.assertEqual(intent.observe(p,full=True),'unconfirmed')
            self.assertEqual(intent.public()['observed'],observed)
            for name in ('result','material','target'):event(intent,p,name)
            self.assertEqual(intent.public()['status'],'unconfirmed')
        intent,p=make();event(intent,p,'result');self.assertEqual(event(intent,p,'target'),'conflict')
        intent,p=make();event(intent,p,'result');p['14']['count']-=1
        self.assertEqual(intent.observe(p,14),'conflict')

    def test_new_public_and_input_no_aliasing(self):
        intent,p=make();before=intent.public();p['13']['count']=1;p['21']['option']=0
        view=intent.public();view['expected_after']['material']['count']=1;view['target']['synergy_level']=1
        self.assertEqual(intent.public(),before)
        self.assertEqual(set(before),set(ordinary_fixtures()['cases']['upgrade'][0]))

    def test_9003_provider_actual_evidence_and_old_tags_unchanged(self):
        path=ROOT/'docs/evidence/t1243-current-configuration01/t1243-current-configuration01.json'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),profiles.HELMET_EVIDENCE_SHA256)
        evidence=json.loads(path.read_text())
        for field in ('complete','configuration_matched','console_logged_out','source_hashes_stable','evidence_stable'):self.assertIs(evidence[field],True)
        actual=next(r for r in evidence['rows']if r[0]==12411);fields=evidence['branch_columns']['12411'][1:19]
        profile=profiles.profile(9003);self.assertEqual(profile.pop('configuration_profile'),profiles.HELMET_PROFILE)
        self.assertEqual(profile,dict(zip(fields,actual[1:19])))
        hero=next(r for r in evidence['rows']if r[0]==12412);self.assertEqual(profiles.hero_mask(0),hero[2])
        self.assertEqual(profiles.HERO_MASK_EVIDENCE_SHA256,profiles.HELMET_EVIDENCE_SHA256)
        for item in (5910,6162,9004):self.assertEqual(profiles.profile(item)['configuration_profile'],profiles.PROFILE)
        for item in (9003.0,'9003',True,9002):self.assertIsNone(profiles.profile(item))
        profile=profiles.profile(9003);profile['equip_part0']=6;self.assertEqual(profiles.profile(9003)['equip_part0'],2)

    def test_9003_capability_and_actual_selection_guards(self):
        class View(EquipmentSession):
            _equipment_profile=staticmethod(profiles.profile)
            _equipment_hero_mask=staticmethod(profiles.hero_mask)
            def _equipment_ready(self):return {'synthetic':True}
            def _equipment_other_idle(self):pass
        v=View();v.world={'player':{'type':0,'level':200},'inventory':{'pocket':{'21':row(21,9003)},'equipment':{}}}
        self.assertIn(9003,ITEMS)
        self.assertEqual(v.equipment_capabilities_view()['items']['9003'],dict(item=9003,required_level=140,allowed_slots=[2],ordinary=True,can_equip_type=True))
        obj=dict(pocket_slot=21,equipment_slot=2,expected_item=row(21,9003))
        self.assertEqual(v._equipment_selection('equip',obj)['profile'],profiles.profile(9003))
        for changes in ({'equipment_slot':6},{'expected_item':dict(obj['expected_item'],option=0)}):
            with self.assertRaises(ValueError):v._equipment_selection('equip',obj|changes)
        v.world['player']['level']=139
        with self.assertRaises(ValueError):v._equipment_selection('equip',obj)
        v.world['player'].update(level=200,type=1)
        with self.assertRaises(ValueError):v._equipment_selection('equip',obj)
        v.world['player']['type']=0;v.world['inventory']['equipment']['2']=row(2,9003)
        with self.assertRaises(ValueError):v._equipment_selection('equip',obj)

    def test_slot2_actual_equipment_model_three_receipts(self):
        for kind in ('equip','unequip'):
            inv={'pocket':{'13':record(1027,13,87)},'equipment':{}}
            inv['pocket'if kind=='equip'else'equipment']['21'if kind=='equip'else'2']=row(21 if kind=='equip'else 2,9003)
            flow=Flow(kind,inventory=inv,equipment_slot=2,pocket_slot=21 if kind=='equip'else None)
            self.assertEqual(flow.intent.payload.hex(),'881502'if kind=='equip'else'8902')
            flow.feed(flow.pocket());flow.feed(b'\xbc\x03'+struct.pack('<14HHB',*range(14),0,0))
            self.assertEqual(flow.feed(flow.equipment()),'assets_confirmed')
            self.assertEqual(flow.intent.public()['equipment_slot'],2)
            self.assertTrue(flow.intent.public()['stats_observed'])


class HelmetSessionTests(unittest.IsolatedAsyncioTestCase):
    # Reuse the existing in-memory Connection fixture, never a listening service.
    async def asyncSetUp(self):
        from test_equipment_operation_session import EquipmentSessionTests
        from test_equipment_intent import full
        await EquipmentSessionTests.asyncSetUp(self)
        await self.b.on_packet(full({'pocket': {'5': row(5,9003)}, 'equipment': {}}),102)
        self.obj.update(equipment_slot=2,expected_item=row(5,9003))

    async def asyncTearDown(self):
        from test_equipment_operation_session import EquipmentSessionTests
        await EquipmentSessionTests.asyncTearDown(self)

    async def test_slot2_public_session_equip_and_unequip_exact_three_receipts(self):
        from test_equipment_operation_session import EquipmentSessionTests as Fixture
        from test_equipment_intent import delta,equip,unequip
        result=await self.b.api_post('/api/equipment/equip',self.obj)
        self.assertEqual(result['status'],'pending');self.assertEqual(self.sent,[b'\x88\x05\x02'])
        actor=self.b.world['player']['entity_id']
        for frame in (delta(5),Fixture.player_bc(self),equip(row(2,9003),2,actor)):
            await Fixture.receive(self,frame)
        result=self.b.equipment_operation_view()
        self.assertEqual((result['status'],result['assets_status']),('confirmed','assets_confirmed'))
        self.assertEqual(result['item'],row(5,9003))
        body=dict(epoch=self.b.epoch,request_id='helmet-off',equipment_slot=2,expected_item=row(2,9003))
        result=await self.b.api_post('/api/equipment/unequip',body)
        self.assertEqual(result['status'],'pending');self.assertEqual(self.sent[-1],b'\x89\x02')
        slot=result['pocket_slot']
        for frame in (delta(slot,row(slot,9003)),Fixture.player_bc(self),unequip(2,actor)):
            await Fixture.receive(self,frame)
        result=self.b.equipment_operation_view()
        self.assertEqual(result['status'],'confirmed');self.assertTrue(result['stats_observed'])
        self.assertNotIn('2',self.b.world['inventory']['equipment'])
        self.assertEqual(self.b.world['inventory']['pocket'][str(slot)],row(slot,9003))
        self.assertEqual(len(self.sent),2)


if __name__=='__main__':unittest.main()
