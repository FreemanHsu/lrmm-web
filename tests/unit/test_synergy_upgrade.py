"""T1218 synthetic packets through the real85 decoder; no live observations."""
import _paths
from copy import deepcopy
import itertools
import struct
import unittest
from unittest.mock import patch

from equipment_enchant import enchant_request, enchant_result
from gameplay import inventory_delta
from synergy_upgrade import (SynergyUpgrade, synergy_capability, synergy_material,
                             synergy_target, synergy_result)


def record(item, slot, count=1, **fields):
    return dict(dict(slot=slot, item=item, count=count, option=0, option_level=0,
                     duration=0, synergy=0, synergy_level=0), **fields)


def make(count=94, level=24):
    source=record(1018,14,count)
    target=record(9004,21,option=8,option_level=10,synergy=194,synergy_level=level)
    pocket={'14':source,'21':target,'1':record(8593,1,93),'19':record(201,19,option=2,option_level=1)}
    return SynergyUpgrade('synergy-test',14,source,21,target,pocket),pocket


def apply85(intent,pocket,slot,value):
    body=bytes((0x85,slot,0)) if value is None else bytes((0x85,slot,1))+struct.pack(
        '<HHBBIBB',*[value[k]for k in ('item','count','option','option_level','duration','synergy','synergy_level')])
    actual_slot,actual=inventory_delta(body)
    if actual is None:pocket.pop(str(actual_slot),None)
    else:pocket[str(actual_slot)]=actual
    return intent.observe(pocket,actual_slot)


def event(intent,pocket,name,code=0):
    if name=='result':return intent.observe_result(pocket,synergy_result(bytes((0xc4,code,2,21))))
    if name=='material':return apply85(intent,pocket,14,dict(pocket['14'],count=pocket['14']['count']-1)if pocket['14']['count']>1 else None)
    return apply85(intent,pocket,21,dict(pocket['21'],synergy_level=pocket['21']['synergy_level']+(1 if code==0 else -1)))


def public_fixtures():
    """Actual public() values from this synthetic model, for T1219 cross-check."""
    cases={}
    for name,count,code in (('upgrade',94,0),('downgrade',1,2)):
        intent,pocket=make(count);states=[intent.public()]
        for kind in ('result','material','target'):
            event(intent,pocket,kind,code);states.append(intent.public())
        cases[name]=states
    for code in (5,6):
        intent,pocket=make();event(intent,pocket,'result',code);cases['rejected'+str(code)]=[intent.public()]
    intent,pocket=make();event(intent,pocket,'result');event(intent,pocket,'material')
    cases['partial']=[intent.public()];intent.finish('unconfirmed');cases['partial'].append(intent.public())
    intent,pocket=make();event(intent,pocket,'result');event(intent,pocket,'target')
    cases['non_atomic_no_debit']=[intent.public()]
    intent,pocket=make(level=1);event(intent,pocket,'result',2);cases['invalid_l1_downgrade']=[intent.public()]
    intent,pocket=make();intent.observe_result(pocket,synergy_result(bytes((0xc4,0,2,22))));cases['wrong_slot']=[intent.public()]
    intent,pocket=make();event(intent,pocket,'result');event(intent,pocket,'material');event(intent,pocket,'result',2)
    cases['contradictory_result']=[intent.public()]
    intent,pocket=make();event(intent,pocket,'material');cases['before_result_change']=[intent.public()]
    return dict(synthetic=True,actual_game_server=False,capability=synergy_capability(),cases=cases)


class SynergyUpgradeTests(unittest.TestCase):
    def test_capability_codec_and_old_kind0_isolation(self):
        self.assertEqual(synergy_capability(),dict(profile_id='ordinary-synergy-upgrade-1018-v1',material_item=1018,target_items=[9004],quantity=1,min_level=1,max_level=24,random=True))
        self.assertEqual(enchant_request(21,14),bytes.fromhex('c300150e'))
        for code,slot in itertools.product((0,2,5,6),(0,21,79)):
            for data in (bytes((0xc4,code,2,slot)),bytearray((0xc4,code,2,slot))):
                self.assertEqual(synergy_result(data),dict(result=code,target_slot=slot))
                with self.assertRaises(ValueError):enchant_result(data)
        for data in (None,[],memoryview(b'\xc4\x00\x02\x15'),b'',b'\xc4\x00\x02',b'\xc4\x00\x02\x15\x00',b'\xc3\x00\x02\x15',b'\xc4\x00\x00\x15',b'\xc4\x01\x02\x15',b'\xc4\x03\x02\x15',b'\xc4\x04\x02\x15',b'\xc4\xff\x02\x15',b'\xc4\x00\x02\x50'):
            with self.subTest(data=data),self.assertRaises(ValueError):synergy_result(data)

    def test_source_and_target_exact_fields_types_ranges_and_provider(self):
        _,p=make();source,target=p['14'],p['21']
        self.assertTrue(synergy_material(source,14));self.assertTrue(synergy_target(target,21))
        for slot,base,validator in ((14,source,synergy_material),(21,target,synergy_target)):
            cases=[{},dict(base,extra=0),dict(base,slot=79)]
            for field,value in base.items():
                cases.extend((dict(base,**{field:float(value)}),dict(base,**{field:bool(value)})))
            for bad in cases:self.assertFalse(validator(bad,slot),bad)
        for count in (1,999):self.assertTrue(synergy_material(dict(source,count=count),14))
        for count in (0,1000):self.assertFalse(synergy_material(dict(source,count=count),14))
        for field in ('option','option_level','duration','synergy','synergy_level'):
            self.assertFalse(synergy_material(dict(source,**{field:1}),14))
        for level in (1,24):self.assertTrue(synergy_target(dict(target,synergy_level=level),21))
        for field,value in (('item',201),('count',2),('duration',1),('synergy_level',0),('synergy_level',25),('option',256),('option_level',-1),('synergy',256)):
            self.assertFalse(synergy_target(dict(target,**{field:value}),21))
        self.assertTrue(synergy_target(dict(target,option=255,option_level=255,synergy=255),21))
        with patch('synergy_upgrade.equipment_profile',return_value=None):self.assertFalse(synergy_target(target,21))

    def test_constructor_complete_pocket_and_writable_strict_preimage(self):
        intent,p=make();self.assertTrue(intent.writable(p))
        for bad in (None,[],{14:p['14']},{'014':p['14']},{'80':p['14']},dict(p,**{'1':dict(p['1'],count=93.0)}),{k:v for k,v in p.items()if k!='14'}):
            self.assertFalse(intent.writable(bad))
            with self.assertRaises(ValueError):SynergyUpgrade('test',14,p['14'],21,p['21'],bad)
        for request in ('',True,1,'a b','中文','a'*81):
            with self.assertRaises(ValueError):SynergyUpgrade(request,14,p['14'],21,p['21'],p)
        for slot in (True,14.0,'14',-1,80):
            with self.assertRaises(ValueError):SynergyUpgrade('test',slot,p['14'],21,p['21'],p)
        changed=deepcopy(p);changed['1']['count']-=1;self.assertFalse(intent.writable(changed))
        event(intent,p,'result');self.assertFalse(intent.writable(p))

    def test_original_order_upgrade_downgrade_clear_and_remainder(self):
        for count,level,code in itertools.product((1,2,999),(1,2,24),(0,2)):
            if level==1 and code==2:continue
            intent,p=make(count,level);original=deepcopy(p)
            self.assertIsNone(intent.public()['expected_after']['target'])
            self.assertIsNone(event(intent,p,'result',code));self.assertEqual(p,original)
            self.assertIsNone(event(intent,p,'material',code))
            self.assertEqual(event(intent,p,'target',code),'confirmed')
            self.assertEqual(p['21'],dict(original['21'],synergy_level=level+(1 if code==0 else -1)))
            self.assertEqual(p.get('14'),dict(original['14'],count=count-1)if count>1 else None)
            self.assertEqual(intent.public()['observed'],dict(material=True,target=True,result=dict(result=code,target_slot=21)))

    def test_wrong_order_and_nonatomic_no_source_debit_never_confirm(self):
        for order in itertools.permutations(('result','material','target')):
            if order==('result','material','target'):continue
            intent,p=make()
            for kind in order:event(intent,p,kind)
            self.assertEqual(intent.public()['status'],'conflict',order)
            self.assertFalse(intent.public()['observed']['target'])
        intent,p=make();event(intent,p,'result');self.assertEqual(event(intent,p,'target'),'conflict')
        self.assertEqual(p['14']['count'],94)
        self.assertEqual(intent.public()['observed'],dict(material=False,target=False,result=dict(result=0,target_slot=21)))
        # A later source update, or a full68 containing both postimages, cannot repair it.
        event(intent,p,'material');self.assertEqual(intent.observe(p,full=True),'conflict')

    def test_each_incomplete_prefix_and_full_snapshot_cannot_supply_ack(self):
        for size in (0,1,2):
            for method in ('finish','full'):
                intent,p=make()
                for kind in ('result','material','target')[:size]:event(intent,p,kind)
                before=intent.public()['observed']
                result=intent.finish('unconfirmed')if method=='finish'else intent.observe({'21':dict(p['21'],synergy_level=25)},full=True)
                self.assertEqual(result,'unconfirmed');self.assertEqual(intent.public()['observed'],before)
                for kind in ('result','material','target')[size:]:event(intent,p,kind)
                self.assertEqual(intent.public()['status'],'unconfirmed')

    def test_actual_slot_only_and_all_non_targets_frozen(self):
        for slot in (None,1,21):
            intent,p=make();event(intent,p,'result');p['14']['count']-=1
            self.assertEqual(intent.observe(p,slot),'conflict')
        for change in ('other','extra','remove','float','target_aux','decrement_two','both'):
            intent,p=make();event(intent,p,'result')
            if change=='other':p['1']['count']-=1
            elif change=='extra':p['2']=record(201,2)
            elif change=='remove':del p['19']
            elif change=='float':p['1']['count']=93.0
            elif change=='target_aux':p['21']['synergy']=0
            elif change=='decrement_two':p['14']['count']-=2
            else:p['14']['count']-=1;p['21']['synergy_level']+=1
            self.assertEqual(intent.observe(p,14),'conflict',change)

    def test_rejected_clean_only_and_l1_cannot_downgrade(self):
        for code in (5,6):
            intent,p=make();self.assertEqual(event(intent,p,'result',code),'rejected')
            self.assertEqual(intent.public()['expected_after']['target'],p['21'])
            intent,p=make();p['1']['count']-=1
            self.assertEqual(event(intent,p,'result',code),'conflict')
        intent,p=make(level=1);self.assertEqual(event(intent,p,'result',2),'conflict')
        self.assertIsNone(intent.public()['expected_after']['target'])
        self.assertEqual(intent.public()['observed']['result'],dict(result=2,target_slot=21))
        self.assertEqual(p['21']['synergy_level'],1)

    def test_identical_duplicates_noop_and_contradiction_keeps_first_prefix(self):
        intent,p=make();first=intent.public()
        for slot in (None,1,14,21,79):self.assertIsNone(intent.observe(p,slot))
        self.assertEqual(intent.public(),first)
        event(intent,p,'result');before=intent.public();event(intent,p,'result');self.assertEqual(intent.public(),before)
        event(intent,p,'material');before=intent.public()
        for slot in (None,1,14,21):self.assertIsNone(intent.observe(p,slot))
        event(intent,p,'result');self.assertEqual(intent.public(),before)
        self.assertEqual(event(intent,p,'result',2),'conflict')
        after=intent.public();self.assertEqual(after['observed'],before['observed']);self.assertEqual(after['expected_after'],before['expected_after'])
        intent,p=make();self.assertEqual(intent.observe_result(p,dict(result=0,target_slot=22)),'conflict')
        self.assertEqual(intent.public()['observed']['result']['target_slot'],22);self.assertIsNone(intent.public()['expected_after']['target'])

    def test_invalid_calls_are_atomic_and_terminal_latched(self):
        intent,p=make();before=intent.public()
        calls=[lambda:intent.observe(None),lambda:intent.observe(p,True),lambda:intent.observe(p,full=1),lambda:intent.observe_result(p,{}),lambda:intent.observe_result(p,dict(result=True,target_slot=21)),lambda:intent.observe_result(p,dict(result=0,target_slot=21.0)),lambda:intent.finish('confirmed')]
        for call in calls:
            with self.assertRaises(ValueError):call()
            self.assertEqual(intent.public(),before)
        for status in ('confirmed','rejected','conflict','unconfirmed'):
            intent,p=make()
            if status=='confirmed':
                for kind in ('result','material','target'):event(intent,p,kind)
            elif status=='rejected':event(intent,p,'result',5)
            else:intent.finish(status)
            before=intent.public();self.assertEqual(intent.observe(None,True,1),status);self.assertEqual(intent.observe_result(None,None),status);self.assertEqual(intent.finish('conflict'),status);self.assertEqual(intent.public(),before)

    def test_inputs_public_and_capability_do_not_alias(self):
        intent,p=make();before=intent.public();p['1']['count']=1;p['14']['count']=2;p['21']['synergy_level']=1
        view=intent.public();view['target']['synergy']=0;view['expected_after']['material']['count']=1
        self.assertEqual(intent.public(),before)
        c=synergy_capability();c['target_items'].append(201);self.assertEqual(synergy_capability()['target_items'],[9004])
        intent,p=make();result=dict(result=0,target_slot=21);before=deepcopy(p);intent.observe_result(p,result);result['result']=2
        self.assertEqual(p,before);self.assertEqual(intent.public()['observed']['result']['result'],0)
        for attr in ('request_id','material_slot','target_slot'):
            with self.assertRaises(AttributeError):setattr(intent,attr,0)

    def test_fixture_public_shape_and_no_nonprefix_confirmation(self):
        fixtures=public_fixtures();self.assertTrue(fixtures['synthetic']);self.assertFalse(fixtures['actual_game_server'])
        keys={'kind','request_id','profile_id','material_slot','material','target_slot','target','status','expected_after','observed'}
        for states in fixtures['cases'].values():
            for state in states:
                self.assertEqual(set(state),keys)
                if state['observed']['target']:self.assertTrue(state['observed']['material']);self.assertIsNotNone(state['observed']['result'])
        self.assertEqual(fixtures['cases']['downgrade'][-1]['status'],'confirmed')
        self.assertEqual(fixtures['cases']['non_atomic_no_debit'][0]['status'],'conflict')


if __name__=='__main__':unittest.main()
