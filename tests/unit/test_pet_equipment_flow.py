"""Historical route02 originals plus synthetic transactions; no live authority."""
from copy import copy, deepcopy
import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT/'tests/browser'), str(ROOT/'gateway')]
import pet_equipment_flow as f
from pet_equipment_intent import PetEquipmentIntent
from pet_lifecycle import PetLifecycle
from test_equipment_intent import full


def fixture():
    archive = ROOT/'docs/evidence/t1068-route02'
    report = json.loads(gzip.decompress((archive/'report.json.gz').read_bytes()))
    s = deepcopy(next(r['state'] for r in report['steps'] if r['step'] == 'entered_111'))
    rows = [json.loads(line) for line in gzip.open(archive/'packets.ndjson.gz', 'rt')]
    rows = f.snapshot_rx_prefix(s, rows)
    # Historical route counters are explicitly synthetic fresh-login counters.
    s['packet_counts'] = {'zone:send:100': 1, 'zone:send:105': 1}
    for op in (0x85, 0x4e, 0xbc):
        s['packet_counts'][f'zone:receive:{op}'] = sum(int(r['data'][:2],16) == op for r in rows)
    p = f.profile(f.ITEM)
    s['pet_equipment_capabilities'] = dict(items={'3709':dict(item=3709,
        profile_id=p['configuration_profile'], required_level=p['require_level'], source_count=1, duration_type=1)})
    s['pet_equipment_operation'] = None; s['pet_equipment_operations'] = []
    return s, rows


def equipped(before, rows, *, passive=False):
    after = deepcopy(before); life = f.lifecycle(before, rows)
    body = dict(f.selection(before), request_id='d2af390b-186b-4154-a7be-e9151b49b055')
    inv = deepcopy(before['world']['inventory']); gold = before['world']['player']['gold']
    pure = PetEquipmentIntent(body['request_id'], 5, body['equipment_slot'], 23, life,
        expected_pet=body['expected_pet'], expected_item=body['expected_item'], inventory=inv,
        gold=gold, sequence=1000, entry_generation=before['entry_generation'],
        profile_id=f.profile(3709)['configuration_profile'])
    eid = before['last_event_id']
    events = [dict(id=eid+1, epoch=before['epoch'], type='pet_equipment_operation', operation=pure.public())]
    eid += 1
    packets = [b'\x85\x17\0', struct.pack('<BBBHI',0x4e,5,body['equipment_slot'],3709,body['expected_item']['duration']),
        struct.pack('<BB14HB',0xbc,15,*body['expected_pet']['stats'],23)]
    if passive:
        pet=before['world']['pets']['1:0']
        packets.insert(1,struct.pack('<BB14HB',0xbc,10,*pet['stats'],pet['synergy']))
    result_rows = deepcopy(rows)
    for seq, packet in enumerate(packets, 1001):
        after['bridge_ms'] += 2; prior, oldinv = copy(life), deepcopy(inv)
        result_rows.append(dict(epoch=before['epoch'], received_ms=after['bridge_ms'], data=packet.hex()))
        eid += 1
        if packet[0] == 0x85:
            del inv['pocket']['23']
            event = dict(id=eid, epoch=before['epoch'], type='inventory_delta', slot=23,
                         item=None, before=deepcopy(body['expected_item']))
        else:
            life.apply(packet, before['epoch'], seq)
            event = dict(id=eid, epoch=before['epoch'], type='owner_pets', opcode=packet[0],
                sequence=seq, received_ms=after['bridge_ms'], revision=life.snapshot()['revision'],
                pets=f._rows(life.snapshot()['records']), actors_added=[],actors_removed=[],pending_cancelled_slots=[])
        events.append(event)
        pure.observe(packet,prior,life,before['epoch'],seq,inventory_before=oldinv,inventory_after=inv,gold_before=gold,gold_after=gold)
        eid += 1;events.append(dict(id=eid,epoch=before['epoch'],type='pet_equipment_operation',operation=pure.public()))
        key=f'zone:receive:{packet[0]}';after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
    after['packet_counts']['zone:send:79']=1
    after['world'].update(inventory=inv,pets=f._rows(life.snapshot()['records']),pet_roster_revision=life.snapshot()['revision'])
    after.update(pet_equipment_operation=pure.public(),pet_equipment_operations=[pure.public()],last_event_id=eid)
    return after, body, result_rows, events


def recovered(after, prefix):
    s=deepcopy(after);s['epoch']+=1;s['entry_generation']+=1;s['retry']+=1;s['bridge_ms']+=100
    life=PetLifecycle(s['epoch']);rows=[]
    for row in prefix:
        packet=bytearray.fromhex(row['data']);op=packet[0]
        if op==0x67:
            pet=after['world']['pets'][f'1:{packet[2]}']
            struct.pack_into('<14H',packet,63,*pet['stats']);packet[101]=pet['synergy']
            for i,(item,duration) in enumerate(zip(pet['equipment_items'],pet['equipment_durations'])):
                struct.pack_into('<HI',packet,103+6*i,item,duration)
            life.apply(packet,s['epoch'],len(life.snapshot()['records'])+1)
        elif op==0x68:packet=full(s['world']['inventory'])
        rows.append(dict(row,epoch=s['epoch'],received_ms=s['bridge_ms'],data=packet.hex()))
    s['world'].update(pets=f._rows(life.snapshot()['records']),pet_roster_revision=life.snapshot()['revision'])
    s['pet_equipment_operation']=dict(after['pet_equipment_operation'],prior_session=True)
    s['pet_equipment_operations']=[];s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
    return s,rows


class Locator:
    def __init__(self,page,selector):self.page,self.selector=page,selector
    def select_option(self,value):self.page.selected[self.selector]=value
    def click(self):
        if self.selector=='#pet-equipment-cancel' and self.page.bad_cancel:
            self.page.owned.report['requests'].append(dict(path='/unarmed-cancel',body={}))


class Page:
    def __init__(self,owned):
        self.owned=owned;self.selected={};self.bad_cancel=False;self.bad_reload=False;self.tapped=False
    def locator(self,selector):return Locator(self,selector)
    def wait_for_function(self,*args,**kwargs):pass
    def evaluate(self,script,*args):
        if script==f._TAP:self.tapped=True;return
        if script==f._UNTAP:self.tapped=False;return
        if 'events:s.events' in script:return dict(events=deepcopy(self.owned.events),overflow=False,bound=True)
        raise AssertionError('Unexpected fake page evaluation')
    def reload(self,**kwargs):
        if self.bad_reload:self.owned.report['requests'].append(dict(path='/unarmed-reload',body={}))


class Owned:
    def __init__(self,path,before,rows):
        self.raw=path;self.state_value=deepcopy(before);self.rows=rows
        self.after,self.body,self.after_rows,self.events=equipped(before,rows)
        self.recovered,self.recovery_rows=recovered(self.after,rows)
        self.report=dict(requests=[],steps=[],errors=[]);self.page=Page(self);self.stages=[]
        self.source={'offline':'fixture'};self.extra_sources=f.EXTRA
        self.write_rows(rows)
    def write_rows(self,rows):self.raw.write_text(''.join(json.dumps(r)+'\n' for r in rows))
    def state(self):return deepcopy(self.state_value)
    def snapshot(self,label,state=None):
        s=self.state() if state is None else deepcopy(state)
        self.report['steps'].append(dict(step=label,state=s));return s
    def save(self):pass
    def panel(self,name):assert name=='bag'
    def shot(self,label):pass
    def pet_equipment_boundary(self,stage,before,after):self.stages.append(stage);return True
    def click(self,selector,path,expected,**kwargs):
        assert selector=='#pet-equipment-confirm' and path==f.PATH and kwargs=={'fresh':True}
        assert f._equal(expected,{k:v for k,v in self.body.items() if k!='request_id'})
        self.report['requests'].append(dict(path=path,body=deepcopy(self.body),http_status=200))
        self.state_value=deepcopy(self.after);self.write_rows(self.after_rows)
    def wait(self,predicate,**kwargs):
        assert predicate(self.state_value);return self.state()
    def write(self,path,expected,action,**kwargs):
        assert path=='/api/resync' and expected==dict(epoch=self.after['epoch'])
        self.report['requests'].append(dict(path=path,body=expected,http_status=200))
        self.state_value=deepcopy(self.recovered)
        self.write_rows(self.after_rows+self.recovery_rows)


class PetEquipmentFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.base,cls.rows=fixture()

    def test_real_original_eight_pet_entry_and_explicit_selection(self):
        s=deepcopy(self.base)
        proof=f.entry_proof(self.rows,s)
        self.assertEqual(proof['pets67'],8)
        self.assertEqual(f.selection(s)['expected_item']['duration'],36000)
        self.assertEqual(f.selection(s)['equipment_slot'],0)
        s['world']['player']['stats'][0]+=1
        with self.assertRaises(AssertionError):f.entry_proof(self.rows,s)

    def test_current_identity_roster_and_actual_capability_do_not_fallback(self):
        for change in ('role','map','level','roster','source','profile','active'):
            s=deepcopy(self.base)
            if change=='role':s['world']['player']['name']='1707120702'
            elif change=='map':s['world']['map']=s['map']='057'
            elif change=='level':s['world']['player']['level']=True
            elif change=='roster':s['characters'][0]['slot']=2
            elif change=='source':del s['world']['inventory']['pocket']['23']
            elif change=='profile':s['pet_equipment_capabilities']['items']['3709']['duration_type']=True
            else:s['world']['pets']['0:0']=s['world']['pets'].pop('1:0')
            with self.subTest(change=change),self.assertRaises((AssertionError,ValueError)):
                f.selection(s)

    def test_actual_three_proofs_full_receipt_and_absolute_sse_sequences(self):
        after,body,rows,events=equipped(self.base,self.rows)
        proof=f.receipt_proof(self.base,after,body,rows,events)
        self.assertEqual(proof['receipt']['status'],'confirmed')
        self.assertEqual([r['data'][:2] for r in proof['raw_packets']],['85','4e','bc'])
        self.assertEqual(proof['receipt']['observations']['inventory']['sequence'],1001)
        self.assertFalse(proof['raw_outbound_4F_captured'])
        self.assertEqual(after['world']['pets']['1:5']['origin'],self.base['world']['pets']['1:5']['origin'])
        f.current(after)  # Derived equipped current must not be equated to old raw67.

    def test_non_target_passive_pet_stats_do_not_break_actual_full_sse_binding(self):
        after,body,rows,events=equipped(self.base,self.rows,passive=True)
        proof=f.receipt_proof(self.base,after,body,rows,events)
        self.assertEqual(proof['receipt']['status'],'confirmed')
        self.assertEqual(proof['sse_bindings'][1]['pets']['1:0'],after['world']['pets']['1:0'])

    def test_wrong_order_duration_source_or_new_entry_cannot_supply_success(self):
        for change in ('order','duration','source','new_entry','receipt','sequence','counts','duplicate'):
            after,body,rows,events=equipped(self.base,self.rows)
            if change=='order':rows[-3]['data'],rows[-2]['data']=rows[-2]['data'],rows[-3]['data']
            elif change=='duration':rows[-2]['data']=struct.pack('<BBBHI',0x4e,5,0,3709,600).hex()
            elif change=='source':rows[-3]['data']='851600'
            elif change=='new_entry':after['epoch']+=1
            elif change=='receipt':after['pet_equipment_operation']['observations']['stats']['synergy']+=1
            elif change=='sequence':after['pet_equipment_operation']['observations']['equipment']['sequence']=1001
            elif change=='counts':after['packet_counts']['zone:send:79']=2
            else:rows.insert(-2,deepcopy(rows[-3]))
            with self.subTest(change=change),self.assertRaises((AssertionError,ValueError)):
                f.receipt_proof(self.base,after,body,rows,events)

    def test_missing_or_fabricated_sse_binding_is_not_sequence_evidence(self):
        for change in ('missing','time','pets','inventory','regression'):
            after,body,rows,events=equipped(self.base,self.rows)
            if change=='missing':events=[e for e in events if not(e['type']=='owner_pets' and e['opcode']==0x4e)]
            elif change=='time':next(e for e in events if e['type']=='owner_pets')['received_ms']+=1
            elif change=='pets':next(e for e in events if e['type']=='owner_pets')['pets']['1:0']['level']+=1
            elif change=='inventory':next(e for e in events if e['type']=='inventory_delta')['before']['duration']=600
            else:
                events[-1]['operation']=deepcopy(events[0]['operation'])
            with self.subTest(change=change),self.assertRaises(AssertionError):
                f.receipt_proof(self.base,after,body,rows,events)

    def test_complete_recovery_is_new_origin_history_never_ack(self):
        after,body,rows,events=equipped(self.base,self.rows)
        s,recovery=recovered(after,self.rows)
        self.assertEqual(f.entry_proof(recovery,s)['pets67'],8)
        self.assertNotEqual(s['world']['pets']['1:5']['origin'],after['world']['pets']['1:5']['origin'])
        self.assertEqual(s['world']['pets']['1:5']['equipment_items'],after['world']['pets']['1:5']['equipment_items'])
        self.assertEqual(s['world']['pets']['1:5']['synergy'],23)
        self.assertEqual(bytes.fromhex(s['world']['pets']['1:5']['origin']['record_hex'])[100],23)
        with self.assertRaises(AssertionError):f.receipt_proof(self.base,s,body,rows+recovery,events)

    def test_raw_prefix_keeps_duplicates_and_rejects_incomplete_entry(self):
        missing=[r for r in self.rows if not r['data'].startswith('43')]
        with self.assertRaises(AssertionError):f.entry_proof(missing,self.base)
        duplicate=deepcopy(self.rows)
        index=next(i for i,r in enumerate(duplicate) if r['data'].startswith('67'))
        duplicate.insert(index,deepcopy(duplicate[index]))
        with self.assertRaises(AssertionError):f.entry_proof(duplicate,self.base)

    def test_normal_finite_flow_cancel_reload_and_one_completed_resync(self):
        with tempfile.TemporaryDirectory() as folder:
            x=Owned(Path(folder)/'raw.ndjson',self.base,self.rows)
            with patch.object(f,'source_hashes',return_value=x.source):final=f.run(x,x.raw,0)
            self.assertEqual([r['path'] for r in x.report['requests']],[f.PATH,'/api/resync'])
            self.assertEqual(x.stages,['fresh','cancelled','before_confirm','confirmed','reloaded','before_resync','recovered','before_close'])
            self.assertTrue(x.report['pet_equipment_cancel_zero_POST'])
            self.assertTrue(x.report['pet_equipment_hard_reload_zero_POST'])
            self.assertTrue(x.report['pet_equipment_observed'])
            self.assertEqual(final['epoch'],self.base['epoch']+1)
            with self.assertRaises(AssertionError):f.run(x,x.raw,0)

    def test_cancel_or_reload_post_violation_stops_without_next_business(self):
        for kind in ('cancel','reload'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as folder:
                x=Owned(Path(folder)/'raw.ndjson',self.base,self.rows)
                setattr(x.page,'bad_'+kind,True)
                with patch.object(f,'source_hashes',return_value=x.source),self.assertRaises(AssertionError):
                    f.run(x,x.raw,0)
                paths=[r['path'] for r in x.report['requests']]
                self.assertNotIn('/api/resync',paths)
                if kind=='cancel':self.assertNotIn(f.PATH,paths)

    def test_partial_or_rejected_never_resync_or_repeat_and_tap_is_removed(self):
        for status in ('unconfirmed','rejected','conflict'):
            with self.subTest(status=status),tempfile.TemporaryDirectory() as folder:
                x=Owned(Path(folder)/'raw.ndjson',self.base,self.rows)
                x.after['pet_equipment_operation']['status']=status
                with self.assertRaises(AssertionError):f.run(x,x.raw,0)
                self.assertEqual([r['path'] for r in x.report['requests']],[f.PATH])
                self.assertFalse(x.page.tapped)
                self.assertNotIn('pet_equipment_observed',x.report)

    def test_existing_callback_tap_binding_bound_and_foreign_replacement_cleanup(self):
        script = r'''const fs=require('fs'),assert=require('assert');
const code=JSON.parse(fs.readFileSync(0,'utf8'));global.window={};let called=0;
const original=function(){assert.strictEqual(this,live);called++};
const live={epoch:7,generation:9,onEvent:original};global.worldPreview={live};
const tap=eval('('+code.tap+')'),untap=eval('('+code.untap+')');
tap({epoch:7});
live.onEvent({id:1,epoch:7,type:'authentication',token:'never-store'});
assert.strictEqual(window.t1137Tap.events.length,0);
live.onEvent({id:2,epoch:7,type:'inventory_delta',slot:23,item:null,before:{item:3709}});
assert.strictEqual(window.t1137Tap.events.length,1);
live.generation=10;live.onEvent({id:3,epoch:7,type:'owner_pets'});
assert.strictEqual(window.t1137Tap.events.length,1);
live.generation=9;window.t1137Tap.events.length=4096;
live.onEvent({id:4,epoch:7,type:'owner_pets'});
assert.strictEqual(window.t1137Tap.events.length,4096);assert.strictEqual(window.t1137Tap.overflow,true);
assert.strictEqual(called,4);untap();assert.strictEqual(live.onEvent,original);
tap({epoch:7});const newer=()=>{};live.onEvent=newer;untap();
assert.strictEqual(live.onEvent,newer);assert.strictEqual(window.t1137Tap,undefined);
console.log('bounded existing callback tap passed; no transport');'''
        result=subprocess.run(['node','-e',script],input=json.dumps(dict(tap=f._TAP,untap=f._UNTAP)),
                              text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':unittest.main()
