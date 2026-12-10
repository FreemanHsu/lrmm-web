"""T1137 recovered789 originals; every unequip, SSE and recovery is synthetic."""
from copy import copy, deepcopy
import gzip
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import test_pet_equipment_flow as old
from pet_unequip_intent import PetUnequipIntent

f, ROOT = old.f, old.ROOT


def fixture():
    archive = ROOT/'docs/evidence/t1137-equipment-actual01/actual'
    report = json.loads(gzip.decompress((archive/'report.json.gz').read_bytes()))
    s = deepcopy(next(r['state'] for r in report['steps'] if r['step'] == 'pet_equipment_recovered'))
    rows = [json.loads(line) for line in gzip.open(archive/'packets.ndjson.gz', 'rt')]
    rows = f.snapshot_rx_prefix(s, rows)
    p = f.profile(f.ITEM)
    s['pet_unequip_capabilities'] = dict(items={'3709': dict(item=3709,
        profile_id=p['configuration_profile'], source_count=1, duration_type=1)})
    s['pet_unequip_operation'] = None; s['pet_unequip_operations'] = []
    return s, rows


def unequipped(before, rows, *, passive=False, aux=False):
    after = deepcopy(before); life = f.lifecycle(before, rows)
    body = dict(f.unequip_selection(before), request_id='b18257d2-4986-4bc7-9c3c-9f8fed1701af')
    inv = deepcopy(before['world']['inventory']); gold = before['world']['player']['gold']
    pure = PetUnequipIntent(body['request_id'], 5, 0, life, expected_pet=body['expected_pet'],
        expected_bag_slot=body['expected_bag_slot'], inventory=inv, gold=gold, sequence=1000,
        entry_generation=before['entry_generation'], profile_id=f.profile(3709)['configuration_profile'])
    eid = before['last_event_id'] + 1
    events = [dict(id=eid, epoch=before['epoch'], type='pet_equipment_operation', operation=pure.public())]
    returned = dict(slot=body['expected_bag_slot'], item=3709, count=1,
        option=255 if aux else 0, option_level=19 if aux else 0,
        duration=body['expected_pet']['equipment_durations'][0], synergy=12 if aux else 0,
        synergy_level=255 if aux else 0)
    bc = struct.pack('<BB14HB',0xbc,15,*body['expected_pet']['stats'],23)
    packets = [bytes((0x85, returned['slot'], 1)) + struct.pack('<HHBBIBB',
        *(returned[k] for k in ('item','count','option','option_level','duration','synergy','synergy_level'))),
        bc, bytes((0x4c,1,5,0,0)), bc]
    if passive:
        pet = before['world']['pets']['1:0']
        packets.insert(1,struct.pack('<BB14HB',0xbc,10,*pet['stats'],pet['synergy']))
    result_rows = deepcopy(rows)
    for seq, packet in enumerate(packets,1001):
        after['bridge_ms'] += 2; prior, oldinv = copy(life), deepcopy(inv)
        result_rows.append(dict(epoch=before['epoch'],received_ms=after['bridge_ms'],data=packet.hex()))
        eid += 1
        if packet[0] == 0x85:
            inv['pocket'][str(returned['slot'])] = deepcopy(returned)
            event = dict(id=eid,epoch=before['epoch'],type='inventory_delta',slot=returned['slot'],
                         item=deepcopy(returned),before=None)
        else:
            life.apply(packet,before['epoch'],seq)
            event = dict(id=eid,epoch=before['epoch'],type='owner_pets',opcode=packet[0],
                sequence=seq,received_ms=after['bridge_ms'],revision=life.snapshot()['revision'],
                pets=f._rows(life.snapshot()['records']),actors_added=[],actors_removed=[],pending_cancelled_slots=[])
        events.append(event)
        pure.observe(packet,prior,life,before['epoch'],seq,inventory_before=oldinv,inventory_after=inv,
                     gold_before=gold,gold_after=gold)
        eid += 1; events.append(dict(id=eid,epoch=before['epoch'],type='pet_equipment_operation',operation=pure.public()))
        key=f'zone:receive:{packet[0]}'; after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
    after['packet_counts']['zone:send:77']=1
    after['world'].update(inventory=inv,pets=f._rows(life.snapshot()['records']),pet_roster_revision=life.snapshot()['revision'])
    after.update(pet_unequip_operation=pure.public(),pet_unequip_operations=[pure.public()],last_event_id=eid)
    return after,body,result_rows,events


def recovered(after, rows):
    # Existing fixture encoder only; product flow never rewrites an original67.
    s, prefix = old.recovered(after,rows)
    s['pet_unequip_operation'] = dict(after['pet_unequip_operation'],prior_session=True)
    s['pet_unequip_operations'] = []
    return s,prefix


class Locator(old.Locator):
    def click(self):
        if self.selector=='#pet-unequip-cancel' and self.page.bad_cancel:
            self.page.owned.report['requests'].append(dict(path='/unarmed-cancel',body={}))


class Page(old.Page):
    def locator(self,selector):return Locator(self,selector)


class Owned(old.Owned):
    def __init__(self,path,before,rows):
        self.raw=path;self.state_value=deepcopy(before);self.rows=rows
        self.after,self.body,self.after_rows,self.events=unequipped(before,rows)
        self.recovered,self.recovery_rows=recovered(self.after,rows)
        self.report=dict(requests=[],steps=[],errors=[]);self.page=Page(self);self.stages=[]
        self.source={'offline':'fixture'};self.extra_sources=f.EXTRA
        self.write_rows(rows)
    def pet_unequip_boundary(self,stage,before,after):self.stages.append(stage);return True
    def click(self,selector,path,expected,**kwargs):
        assert selector=='#pet-unequip-confirm' and path==f.UNEQUIP_PATH and kwargs=={'fresh':True}
        assert f._equal(expected,{k:v for k,v in self.body.items() if k!='request_id'})
        self.report['requests'].append(dict(path=path,body=deepcopy(self.body),http_status=200))
        self.state_value=deepcopy(self.after);self.write_rows(self.after_rows)


class PetUnequipFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.base,cls.rows=fixture()

    def test_actual789_complete_entry_and_dynamic_first_free_selection(self):
        proof=f.entry_proof(self.rows,self.base)
        self.assertEqual(proof['pets67'],8)
        selected=f.unequip_selection(self.base)
        self.assertEqual(selected['equipment_slot'],0)
        self.assertEqual(selected['expected_pet']['equipment_items'][0],3709)
        inv=self.base['world']['inventory']['pocket']
        self.assertEqual(selected['expected_bag_slot'],next(i for i in range(80) if str(i) not in inv))
        s=deepcopy(self.base); first=selected['expected_bag_slot']
        s['world']['inventory']['pocket'][str(first)]=dict(next(iter(inv.values())),slot=first)
        self.assertNotEqual(f.unequip_selection(s)['expected_bag_slot'],first)
        self.assertEqual(set(selected),{'epoch','entry_generation','pocket_slot','equipment_slot','expected_pet','expected_bag_slot'})

    def test_current_source_closed_slot_unknown_dependency_and_capability_rejected(self):
        for change in ('source','closed','unknown','duration','profile','capacity','resource','variant','level'):
            s=deepcopy(self.base); pet=s['world']['pets']['1:5']
            if change=='source':pet['equipment_items'][0]=0
            elif change=='closed':pet['equipment_slots']=1;pet['equipment_items'][1]=3709;pet['equipment_durations'][1]=1
            elif change=='unknown':pet['equipment_items'][1]=999;pet['equipment_durations'][1]=1
            elif change=='duration':pet['equipment_durations'][0]=0
            elif change=='profile':s['pet_unequip_capabilities']['items']['3709']['source_count']=True
            elif change=='capacity':pet['equipment_slots']=True
            elif change=='resource':pet['resource']=269
            elif change=='variant':pet['variant']=1
            else:pet['level']=38
            with self.subTest(change=change),self.assertRaises((AssertionError,ValueError)):f.unequip_selection(s)

    def test_four_real_model_proofs_equal_bc_distinct_sse_and_nonzero_actual_aux(self):
        for aux in (False,True):
            after,body,rows,events=unequipped(self.base,self.rows,aux=aux)
            proof=f.unequip_receipt_proof(self.base,after,body,rows,events)
            self.assertEqual([r['data'][:2] for r in proof['raw_packets']],['85','bc','4c','bc'])
            self.assertEqual(proof['raw_packets'][1]['data'],proof['raw_packets'][3]['data'])
            self.assertEqual([x['sequence'] for x in proof['sse_bindings'][1:]],[1002,1003,1004])
            self.assertFalse(proof['raw_outbound_4D_captured'])
            self.assertFalse(proof['receipt']['hidden_source_fields_verified'])
            self.assertEqual(proof['receipt']['observations']['inventory']['item']['option'],255 if aux else 0)
            self.assertEqual(after['world']['pets']['1:5']['origin'],self.base['world']['pets']['1:5']['origin'])

    def test_non_target_passive_projection_in_full_owner_sse(self):
        after,body,rows,events=unequipped(self.base,self.rows,passive=True)
        proof=f.unequip_receipt_proof(self.base,after,body,rows,events)
        self.assertEqual(proof['sse_bindings'][1]['pets']['1:0'],after['world']['pets']['1:0'])
        self.assertEqual(proof['receipt']['observations']['stats_before']['sequence'],1003)

    def test_wrong_order_missing_duplicate_source_duration_or_new_entry_stops(self):
        for change in ('order','missing85','duplicateBC','source','duration','reason','new_entry','receipt','sequence','counts'):
            after,body,rows,events=unequipped(self.base,self.rows)
            if change=='order':rows[-3]['data'],rows[-2]['data']=rows[-2]['data'],rows[-3]['data']
            elif change=='missing85':del rows[-4]
            elif change=='duplicateBC':rows.insert(-2,deepcopy(rows[-3]))
            elif change=='source':rows[-4]['data']='85ff'+rows[-4]['data'][4:]
            elif change=='duration':
                raw=bytearray.fromhex(rows[-4]['data']);struct.pack_into('<I',raw,9,600);rows[-4]['data']=raw.hex()
            elif change=='reason':rows[-2]['data']='4c010500ff'
            elif change=='new_entry':after['entry_generation']+=1
            elif change=='receipt':after['pet_unequip_operation']['observations']['stats_after']['synergy']+=1
            elif change=='sequence':after['pet_unequip_operation']['observations']['stats_after']['sequence']=1002
            else:after['packet_counts']['zone:send:77']=2
            with self.subTest(change=change),self.assertRaises((AssertionError,ValueError)):
                f.unequip_receipt_proof(self.base,after,body,rows,events)

    def test_fabricated_or_missing_sse_cannot_bind_absolute_sequences(self):
        for change in ('missing','time','pets','inventory','missing_before','regression','oldkind'):
            after,body,rows,events=unequipped(self.base,self.rows)
            if change=='missing':events=[e for e in events if not(e['type']=='owner_pets' and e['opcode']==0x4c)]
            elif change=='time':next(e for e in events if e['type']=='owner_pets')['received_ms']+=1
            elif change=='pets':next(e for e in events if e['type']=='owner_pets')['pets']['1:0']['level']+=1
            elif change=='inventory':next(e for e in events if e['type']=='inventory_delta')['item']['option']=99
            elif change=='missing_before':del next(e for e in events if e['type']=='inventory_delta')['before']
            elif change=='oldkind':events[-1]['operation']['kind']='pet_equipment'
            else:events[-1]['operation']=deepcopy(events[0]['operation'])
            with self.subTest(change=change),self.assertRaises(AssertionError):
                f.unequip_receipt_proof(self.base,after,body,rows,events)

    def test_recovered_new_67_68_prove_current_not_old_ack(self):
        after,body,rows,events=unequipped(self.base,self.rows)
        s,prefix=recovered(after,self.rows)
        self.assertEqual(f.entry_proof(prefix,s)['pets67'],8)
        self.assertEqual(s['world']['pets']['1:5']['equipment_items'][0],0)
        self.assertEqual(s['world']['pets']['1:5']['synergy'],23)
        self.assertEqual(s['world']['inventory']['pocket'][str(body['expected_bag_slot'])]['item'],3709)
        self.assertNotEqual(s['world']['pets']['1:5']['origin'],after['world']['pets']['1:5']['origin'])
        with self.assertRaises(AssertionError):f.unequip_receipt_proof(self.base,s,body,rows+prefix,events)

    def test_mutually_exclusive_true_type_single_action_budget(self):
        f.budget(self.base)
        for args in ({'equipped':True,'unequipped':True},{'unequipped':1},{'equipped':1}):
            with self.assertRaises(AssertionError):f.budget(self.base,**args)
        after,*_=unequipped(self.base,self.rows);f.budget(after,unequipped=True)
        with self.assertRaises(AssertionError):f.budget(after,equipped=True)
        after['packet_counts']['zone:send:79']=1
        with self.assertRaises(AssertionError):f.budget(after,unequipped=True)

    def test_normal_finite_flow_cancel_reload_one_completed_resync_root_close(self):
        with tempfile.TemporaryDirectory() as folder:
            x=Owned(Path(folder)/'raw.ndjson',self.base,self.rows)
            with patch.object(f,'source_hashes',return_value=x.source):final=f.run_unequip(x,x.raw,0)
            self.assertEqual([r['path'] for r in x.report['requests']],[f.UNEQUIP_PATH,'/api/resync'])
            self.assertEqual(x.page.selected,{'#pet-unequip-source':'5:0'})
            self.assertEqual(x.stages,['fresh','cancelled','before_confirm','confirmed','reloaded','before_resync','recovered','before_close'])
            self.assertTrue(all(r['step'].startswith('pet_unequip_') for r in x.report['steps']))
            self.assertTrue(x.report['pet_unequip_cancel_zero_POST'])
            self.assertTrue(x.report['pet_unequip_hard_reload_zero_POST'])
            self.assertTrue(x.report['pet_unequip_observed'])
            self.assertTrue(x.report['normal_logout_owned_by_root'])
            self.assertFalse(x.report['selected_sql_verified'])
            self.assertEqual(final['epoch'],self.base['epoch']+1)
            with self.assertRaises(AssertionError):f.run_unequip(x,x.raw,0)

    def test_cancel_reload_violation_stops_before_resync_without_repeat(self):
        for kind in ('cancel','reload'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as folder:
                x=Owned(Path(folder)/'raw.ndjson',self.base,self.rows);setattr(x.page,'bad_'+kind,True)
                with self.assertRaises(AssertionError):f.run_unequip(x,x.raw,0)
                paths=[r['path'] for r in x.report['requests']]
                self.assertNotIn('/api/resync',paths)
                if kind=='cancel':self.assertNotIn(f.UNEQUIP_PATH,paths)

    def test_unknown_partial_rejected_or_deadline_never_resync_and_tap_cleaned(self):
        for status in ('unconfirmed','conflict','rejected','pending'):
            with self.subTest(status=status),tempfile.TemporaryDirectory() as folder:
                x=Owned(Path(folder)/'raw.ndjson',self.base,self.rows)
                x.after['pet_unequip_operation']['status']=status
                with self.assertRaises(AssertionError):f.run_unequip(x,x.raw,0)
                self.assertEqual([r['path'] for r in x.report['requests']],[f.UNEQUIP_PATH])
                self.assertFalse(x.page.tapped)
                self.assertNotIn('pet_unequip_observed',x.report)
        with tempfile.TemporaryDirectory() as folder:
            x=Owned(Path(folder)/'raw.ndjson',self.base,self.rows)
            with patch.object(f.time,'monotonic',side_effect=[0,601]),self.assertRaises(AssertionError):
                f.run_unequip(x,x.raw,0)
            self.assertEqual(x.report['requests'],[])


if __name__=='__main__':unittest.main()
