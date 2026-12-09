"""T903 synthetic driver checks only; no live API, browser or credentials."""
import _paths
from copy import deepcopy
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import Mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'browser'))
import test_pet_target_live as d
sys.path.pop(0)
from pet_target_skill import profile, pet_target_request


def state(active=True):
    pets = {}
    for slot in (0,1,2,3,4,6):
        pet = dict(storage=1,slot=slot,resource=208 if slot==6 else 269,name='pet'+str(slot),level=16,sex=0,
            variant=0,record91=0,experience='20',base_experience='0',next_experience='40',synergy=0,
            equipment_slots=0,equipment_items=[0,0,0],equipment_durations=[0,0,0],stats=[0]*10+[131,50,131,50],
            stats_current=True,hp=131,max_hp=131,generation=slot+7)
        pets['1:'+str(slot)] = pet
    w = dict(map='003',player=dict(name=d.CHARACTER,type=0,level=15,cell=[20,30],entity_id=9,budget=3,
        stats=[0]*10+[59,15,59,15],hp=59,max_hp=59,gold=100,effects=[],experience='0'),
        inventory={'pocket':{'1':dict(slot=1,item=8593,count=98,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)},'equipment':{}},
        pets=pets,skills=[],skill_points=0,quests=[],initial_sections={'0x44':{'payload_hex':'00'}},
        synthesis_techniques=[0]*10,synthesis_techniques_complete=True,pets_snapshot_complete=True,
        skills_snapshot_complete=True,quests_snapshot_complete=True,combat={'target':None},pickup_pending={},
        entities={'4:37':dict(kind=4,id=37,key='4:37',entry_generation=71,resource=385,status=0,hp=100,cell=[24,30])})
    s = dict(world=w,ready=True,phase='online',epoch=10,pending=None,bridge_ms=100,
        latest=[dict(slot=0,generation=1,cell=[20,30],target=[20,30],position_valid=True)],
        packet_counts={'zone:send:100':1,'zone:send:105':1},pet_target_operation=None)
    if active:
        pet = pets.pop('1:6'); pet.update(storage=0,slot=0);pets['0:0']=pet
        s['latest'].append(dict(slot=1,generation=pet['generation'],cell=[21,30],target=[21,30],position_valid=True))
        caster={k:pet[k] for k in ('slot','generation','resource','level')}
        s['pet_target_capabilities']={'casters':[dict(caster=caster,profile=profile(caster),cooldown_until=0)]}
    return s


def rows(*packets, epoch=10):
    return [dict(epoch=epoch,data=p.hex(),direction='receive',role='zone') for p in packets]


def alarm(result=1, caster=0, target=37):
    return struct.pack('<BHBHH',0x99,(caster<<13)|(4<<10)|target,result,20,65535)


def receipt(body, status='confirmed', result=1):
    return dict(kind='pet_target',request_id='rid',epoch=body['epoch'],caster=body['caster'],target=body['target'],
        skill=20,level=2,status=status,raw_result=result,mp_observed=status in ('confirmed','resisted'),result_observed=True)


class PetTargetLiveDriverTests(unittest.TestCase):
    def test_position_recovery_once_before_any_summon_or_cast(self):
        old=state(False);old['latest'][0]['target']=[21,30]
        fresh=state(False);fresh['epoch']=11;fresh['latest'][0]['cell']=fresh['latest'][0]['target']=[21,30]
        x=Mock();x.report={'requests':[]};x.wait.return_value=fresh
        self.assertIs(d.settle_owner(x,old),fresh)
        self.assertEqual(x.write.call_args.args[:2],('/api/resync',{'epoch':10}))
        self.assertEqual(old['latest'][0]['cell'],[20,30])
        with self.assertRaises(AssertionError):d.settle_owner(x,old)
        x.write.assert_called_once()
        for active,requests in ((True,[]),(False,[{'path':d.CAST_PATH}])):
            s=state(active);s['latest'][0]['target']=[21,30]
            x=Mock();x.report={'requests':requests}
            with self.assertRaises(AssertionError):d.settle_owner(x,s)
            x.write.assert_not_called()

    def test_fresh_candidate_exact_intent_and_encoding(self):
        s=state(); body=d.intent(s)
        self.assertEqual(body,dict(epoch=10,caster=dict(slot=0,generation=13,resource=208,level=16),
            target=dict(kind=4,id=37,generation=71,resource=385),expected=dict(skill=20,level=2,mp_cost=10)))
        self.assertEqual(pet_target_request(body['caster']['slot'],body['target']['id']).hex(),'9800140425000000000000')
        self.assertEqual(d.source(state(False))['slot'],6)
        current=deepcopy(s);current['pet_target_capabilities']['casters'][0]['cooldown_until']=50.25
        self.assertEqual(d.intent(current),body)
        for mutate in (lambda q:q['world']['pets']['0:0'].update(resource=269),
                       lambda q:q['world']['pets']['0:0']['stats'].__setitem__(11,9),
                       lambda q:q['world']['entities']['4:37'].update(entry_generation=True),
                       lambda q:q['world']['entities']['4:37'].update(target=[25,30]),
                       lambda q:q['world']['entities']['4:37'].update(hp=0),
                       lambda q:q['latest'][1].update(generation=14),
                       lambda q:q['latest'][0].update(target=[21,30]),
                       lambda q:q['pet_target_capabilities']['casters'][0].update(cooldown_until=101),
                       lambda q:q['pet_target_capabilities']['casters'][0].update(cooldown_until=True),
                       lambda q:q['pet_target_capabilities']['casters'][0]['profile'].update(mp_cost=11),
                       lambda q:q['world']['combat'].update(target='4:37')):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):d.intent(bad)
        body['target']['id']=0
        self.assertEqual(d.intent(s)['target']['id'],37)

    def test_range_uses_pet_and_resolves_entity_generation(self):
        s=state();s['world']['entities']['4:37']['cell']=[12,30]
        self.assertEqual(d.target(s,0)['id'],37)
        with self.assertRaises(AssertionError):d.intent(s)  # pet is nine cells away
        s['world']['entities']['4:37']['cell']=[13,30]
        self.assertEqual(d.intent(s)['target']['generation'],71)

    def test_single_http_counter_delta_and_unresolved_no_retry(self):
        s=state();after=deepcopy(s);after['packet_counts']['zone:send:152']=1
        self.assertEqual(d.send_delta(s,after,0x98),{'zone:send:152':1})
        for mutate in (lambda q:q['packet_counts'].update({'zone:send:152':2}),
                       lambda q:q['packet_counts'].update({'zone:send:122':1}),
                       lambda q:q.update(epoch=11)):
            bad=deepcopy(after);mutate(bad)
            with self.assertRaises(AssertionError):d.send_delta(s,bad,0x98)
        for status in ('pending','unconfirmed'):
            s=state();s['pet_target_operation']={'request_id':'old','status':status}
            with self.assertRaises(AssertionError):d.intent(s)
        x=Mock();x.report={'requests':[{'path':d.CAST_PATH,'body':{'request_id':'old'}}]}
        with self.assertRaises(AssertionError):d.cast_once(x,{})
        x.click.assert_not_called()
        self.assertFalse(d.terminal({'pet_target_operation':{'request_id':'other','status':'confirmed'}},'rid'))
        self.assertTrue(d.terminal({'pet_target_operation':{'request_id':'rid','status':'unconfirmed'}},'rid'))

    def test_outcomes_need_matching99_and_own_adjacent_mp(self):
        body=d.intent(state())
        for result,status in ((1,'confirmed'),(14,'resisted'),(0,'failed'),(2,'rejected'),(9,'rejected')):
            packets=([bytes.fromhex('bd000b2800')] if status in ('confirmed','resisted') else [])+[alarm(result)]
            proof=d.proofs(rows(*packets),10,body,50,9)
            self.assertEqual(d.verify_receipt(receipt(body,status,result),body,'rid',proof),status)
        for packets in ([alarm()], [bytes.fromhex('bd030b2800'),alarm()],
                        [bytes.fromhex('bd010b2800'),alarm()],
                        [bytes.fromhex('bd000b2900'),alarm()],
                        [bytes.fromhex('bd000b2800'),alarm(target=38)],
                        [bytes.fromhex('bd000b2800'),alarm(),b'\x7b']):
            proof=d.proofs(rows(*packets),10,body,50,9)
            with self.assertRaises(AssertionError):d.verify_receipt(receipt(body),body,'rid',proof)
        # Natural +1 then exact10 debit is retained separately, no fixed snapshot deduction.
        proof=d.proofs(rows(bytes.fromhex('bd000b3300'),bytes.fromhex('bd000b2900'),alarm()),10,body,50,9)
        self.assertEqual(proof['adjacent_pet_mp_debits'][0]['before'],51)
        self.assertEqual(d.verify_receipt(receipt(body),body,'rid',proof),'confirmed')
        for mutate in (lambda op:op.update(prior_session=True),lambda op:op.update(request_id='other'),
                       lambda op:op['caster'].update(generation=99),lambda op:op.update(epoch=11)):
            op=deepcopy(receipt(body));mutate(op)
            with self.assertRaises(AssertionError):d.verify_receipt(op,body,'rid',proof)

    def test_rx_filter_redacts_unknown_values_and_never_uses_tx98(self):
        body=d.intent(state());broadcast=struct.pack('<BHHBHHB',0x9a,9,(4<<13)|37,14,20,65535,2)
        raw=rows(alarm(14),broadcast,b'\x98secret')
        raw += [dict(rows(bytes.fromhex('bd000b2800'))[0],direction='send')]
        safe=d.safe_rows(raw)
        self.assertEqual(len(safe),2)
        self.assertEqual(bytes.fromhex(safe[0]['data'])[-2:],b'\0\0')
        self.assertEqual(bytes.fromhex(safe[1]['data'])[8:10],b'\0\0')
        proof=d.proofs(raw,10,body,50,9)
        self.assertFalse(proof['adjacent_pet_mp_debits'])
        self.assertNotIn('value',proof['broadcasts9A'][0]['parsed'])
        self.assertFalse(d.proofs(raw,11,body,50,9)['alarms99'])

    def test_non_target_assets_protected_but_vitals_and_recall_location_recorded(self):
        s=state(False);baseline=d.assets(s['world'],'1:6');after=state()
        after['world']['pets']['0:0']['stats'][10:12]=[100,40]
        after['world']['pets']['0:0']['hp']=100
        after['world']['player']['stats'][10:12]=[40,14];after['world']['player']['hp']=40
        x=Mock();x.report={}
        d.check_assets(x,baseline,after,'0:0','active')
        self.assertEqual(x.report['vitals']['active']['pet'],[100,40,131,50])
        pet=after['world']['pets'].pop('0:0');pet.update(storage=1,slot=5);after['world']['pets']['1:5']=pet
        d.check_assets(x,baseline,after,'1:5','recalled')
        for mutate in (lambda w:w['player'].update(gold=101),
                       lambda w:w['inventory']['pocket']['1'].update(count=97),
                       lambda w:w['pets']['1:0']['stats'].__setitem__(11,49),
                       lambda w:w['pets']['1:5'].update(experience='21'),
                       lambda w:w['initial_sections']['0x44'].update(payload_hex='01')):
            bad=deepcopy(after);mutate(bad['world'])
            with self.assertRaises(AssertionError):d.check_assets(x,baseline,bad,'1:5','bad')
            self.assertTrue(x.report['asset_differences']['bad'])

    def test_lifecycle_actual_conversion_and_full_followup_both_required(self):
        full=bytes((0xbc,0))+struct.pack('<14HB',*([0]*10+[131,50,131,50]),0)
        self.assertIn('fullBC',d.lifecycle_proof(rows(bytes.fromhex('8f0600'),full),10,summon=True,pocket_slot=6))
        record=bytearray(120);record[:4]=bytes.fromhex('0105d000');record[35:37]=(16).to_bytes(2,'little')
        recall=bytes.fromhex('8e0005')+bytes(12);pocket=b'\x67'+record
        self.assertIn('pocket67',d.lifecycle_proof(rows(recall,pocket),10,summon=False,pocket_slot=5))
        for packets in ([recall],[pocket],[pocket,recall]):
            with self.assertRaises(AssertionError):d.lifecycle_proof(rows(*packets),10,summon=False,pocket_slot=5)
        with self.assertRaises(AssertionError):d.lifecycle_proof(rows(recall,pocket),10,summon=False,pocket_slot=6)


if __name__=='__main__':unittest.main()
