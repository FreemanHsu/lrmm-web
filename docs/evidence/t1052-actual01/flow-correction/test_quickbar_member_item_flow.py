"""Offline boundaries only: fixture shape is never an execution baseline."""
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2] if Path(__file__).parent.name == 'unit' else Path('/Users/jun/Repos/lrmm-web')
sys.path[:0] = [str(ROOT / 'tests/browser'), str(ROOT / 'gateway')]
MODULE = Path(__file__).with_name('quickbar_member_item_flow.py')
if not MODULE.exists(): MODULE = ROOT / 'tests/browser/quickbar_member_item_flow.py'
spec = importlib.util.spec_from_file_location('quickbar_member_item_flow', MODULE)
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)


def source(slot=18, count=2):
    return dict(slot=slot, item=3704, count=count, option=0, option_level=0, duration=0, synergy=0, synergy_level=0)


def state():
    from consumable_profiles import consumable_profile
    data = json.loads((ROOT / 'docs/evidence/t836-stack-family-actual01/report.json').read_text())
    s = deepcopy(next(r['state'] for r in data['steps'] if r['step'] == 'fresh_entry'))
    s['entry_generation'] = 7
    w = s['world']; w['player']['name'] = f.CHARACTER; w['player']['type'] = 0
    w['consumable_capabilities'] = {'profiles': [consumable_profile(3704)]}
    w['inventory']['pocket'] = {k:v for k,v in w['inventory']['pocket'].items() if v['item'] != 3704}
    w['inventory']['pocket']['18'] = source()
    # A synthetic active pet supplies shape for the known vitality-debt tests.
    p = w['pets'].pop('1:0'); raw = bytearray.fromhex(p['record_hex']); raw[0:2] = b'\x00\x00'
    p.update(storage=0, slot=0, record_hex=raw.hex(), raw_hash=hashlib.sha256(raw).hexdigest())
    p['origin'].update(storage=0, slot=0, record_hex=raw.hex(), raw_hash=p['raw_hash'])
    p['stats'][10] = p['hp'] = min(p['stats'][12], 10)
    p['stats'][11] = min(p['stats'][13], 10)
    w['pets']['0:0'] = p
    return s


def delta(item):
    if item is None:return bytes((0x85, 18, 0))
    return bytes((0x85, item['slot'], 1)) + struct.pack('<HHBBIBB', item['item'], item['count'],
        item['option'], item['option_level'], item['duration'], item['synergy'], item['synergy_level'])


def used(before, item):
    s = deepcopy(before); w=s['world']; maximum=w['player']['stats'][12]
    w['player']['hp']=w['player']['stats'][10]=maximum
    if f.after_item(item) is None:w['inventory']['pocket'].pop(str(item['slot']))
    else:w['inventory']['pocket'][str(item['slot'])]=f.after_item(item)
    body=dict(epoch=s['epoch'],request_id='finite-id',source_slot=item['slot'],expected=deepcopy(item))
    w['inventory_operation']=dict(kind='use_stat',request_id=body['request_id'],source_slot=item['slot'],
        item=deepcopy(item),profile_id=f.PROFILE,stat='hp',stat_index=10,status='confirmed',
        observed=dict(source=True,stat=True,value=maximum))
    s['packet_counts']['zone:send:132']=before['packet_counts'].get('zone:send:132',0)+1
    packets=[delta(f.after_item(item)),bytes((0xbd,3,10))+maximum.to_bytes(2,'little')]
    rows=[dict(epoch=s['epoch'],received_ms=s['bridge_ms'],data=p.hex()) for p in packets]
    return s,body,rows


class FiniteFlow(unittest.TestCase):
    def test_first_stack_full_fields_and_no_skip_or_substitute(self):
        s=state();self.assertEqual(f.choose(s),source())
        for replacement in (dict(source(),count=True), dict(source(),extra=0), dict(source(),duration=1)):
            q=deepcopy(s);q['world']['inventory']['pocket']['18']=replacement
            q['world']['inventory']['pocket']['79']=source(79)
            with self.assertRaises(AssertionError):f.choose(q)
        s['world']['inventory']['pocket'].pop('18')
        with self.assertRaisesRegex(AssertionError,'without purchase'):f.choose(s)

    def test_profile_and_identity_cannot_coerce_or_reuse_historical(self):
        for key,value in [('amount',1),('client_delay_ms',True),('item',3705),('target',0),('profile_id','old')]:
            s=state();s['world']['consumable_capabilities']['profiles'][0][key]=value
            with self.assertRaises(AssertionError):f.choose(s)
        for key,value in [('name','1707120702'),('type',1),('status',1)]:
            s=state();s['world']['player'][key]=value
            with self.assertRaises(AssertionError):f.choose(s)

    def test_exact_source_consumption_for_many_and_last_item(self):
        for count in (1,2,999):
            s=state();item=source(count=count);s['world']['inventory']['pocket']['18']=item
            after,body,rows=used(s,item)
            proof=f.receipt_proof(s,after,body,rows)
            self.assertFalse(proof['send84']['raw84_captured'])
            audit=f.asset_observation(s,s,after,item,consumed=True)
            self.assertEqual(audit['protected_differences'],[])

    def test_no68_bc_wrong_owner_wrong_epoch_or_duplicate85_ack(self):
        s=state();item=f.choose(s);after,body,rows=used(s,item)
        variants=[[],[rows[0]],rows+[rows[0]],
            [rows[0],dict(rows[1],data='bd000a'+rows[1]['data'][6:])],
            [dict(r,epoch=s['epoch']-1) for r in rows],
            [dict(rows[0],data='680000'),dict(rows[1],data='bc03')]]
        for bad in variants:
            with self.assertRaises(AssertionError):f.receipt_proof(s,after,body,bad)
        for key,value in [('prior_session',True),('request_id','old'),('status','pending')]:
            bad=deepcopy(after);bad['world']['inventory_operation'][key]=value
            with self.assertRaises(AssertionError):f.receipt_proof(s,bad,body,rows)
        bad=deepcopy(after);bad['packet_counts']['zone:send:114']=1
        with self.assertRaises(AssertionError):f.receipt_proof(s,bad,body,rows)

    def test_all_protected_asset_differences_recorded(self):
        s=state();item=f.choose(s);after,_,_=used(s,item)
        for mutate in (lambda w:w['player'].update(gold=w['player']['gold']+1),
                       lambda w:w['inventory']['pocket']['18'].update(count=2),
                       lambda w:w.update(skill_points=w['skill_points']+1),
                       lambda w:w['pets']['0:0']['stats'].__setitem__(0,99),
                       lambda w:w['pets']['0:0'].update(experience='999999999')):
            bad=deepcopy(after);mutate(bad['world'])
            self.assertTrue(f.asset_observation(s,s,bad,item,consumed=True)['protected_differences'])
        bad=deepcopy(after);bad['world']['pets'].pop('0:0')
        with self.assertRaises(AssertionError):f.asset_observation(s,s,bad,item,consumed=True)

    def test_active_pet_vital_regression_retained_without_save_pass(self):
        s=state();item=f.choose(s);after,_,_=used(s,item)
        recovered=deepcopy(after);recovered['epoch']+=1
        p=recovered['world']['pets']['0:0'];p['stats'][11]=0
        raw=bytearray.fromhex(p['record_hex']);raw[84:86]=b'\x00\x00'
        p.update(record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest(),generation=p['generation']+1)
        audit=f.asset_observation(s,after,recovered,item,consumed=True)
        self.assertEqual(audit['protected_differences'],[])
        self.assertFalse(audit['vital_persistence_verified'])
        pet=next(r for r in audit['vitals'] if r['actor']=='0:0')
        self.assertTrue(pet['decreased']);self.assertTrue(pet['cross_entry'])
        self.assertTrue(audit['pet_raw_changes'])

    def test_pocket_vitals_opaque_pet_bytes_and_roster_cannot_be_hidden(self):
        s=state();item=f.choose(s);after,_,_=used(s,item)
        bad=deepcopy(after);p=next(p for p in bad['world']['pets'].values() if p['storage']==1);p['stats'][11]=max(0,p['stats'][11]-1)
        self.assertTrue(f.asset_observation(s,s,bad,item,consumed=True)['protected_differences'])
        bad=deepcopy(after);bad['epoch']+=1;p=bad['world']['pets']['0:0'];raw=bytearray.fromhex(p['record_hex']);raw[90]^=1
        p.update(record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
        with self.assertRaisesRegex(AssertionError,'opaque'):f.asset_observation(s,s,bad,item,consumed=True)

    def test_expired_window_and_capture_sampling_are_not_silent_pass(self):
        s=state();bad=deepcopy(s);bad['bridge_ms']+=181000
        with self.assertRaises(AssertionError):f.asset_observation(s,s,bad,source(),consumed=False)
        with tempfile.TemporaryDirectory(dir='/private/tmp/t1052-quick-item-fix') as d:
            raw=Path(d)/'raw';raw.write_bytes(b'{')
            with self.assertRaisesRegex(AssertionError,'sampling failure'):f.packet_rows(raw,0,1)
            with self.assertRaises(AssertionError):f.packet_rows(raw,0,2)

    def test_entry_proof_requires_every_original66_67_68_and_zero_business(self):
        s=state();w=s['world']
        archive=ROOT/'docs/evidence/t836-stack-family-actual01/packets.ndjson'
        old=next(bytes.fromhex(r['data']) for line in archive.read_text().splitlines()
                 if (r:=json.loads(line))['epoch']==s['epoch'] and r.get('data','').startswith('66'))
        raw=bytearray(old);raw[7:20]=f.CHARACTER.encode().ljust(13,b'\0');raw[20]=0
        inv=bytearray([0x68])
        for group in ('pocket','equipment'):
            inv.append(len(w['inventory'][group]))
            for row in w['inventory'][group].values():
                inv.append(row['slot']);inv.extend(struct.pack('<HHBBIBB',row['item'],row['count'],
                    row['option'],row['option_level'],row['duration'],row['synergy'],row['synergy_level']))
        packets=[bytes(raw),bytes(inv)]+[b'\x67'+bytes.fromhex(p['record_hex']) for p in w['pets'].values()]
        rows=[dict(epoch=s['epoch'],received_ms=s['bridge_ms'],data=p.hex()) for p in packets]
        s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        self.assertEqual(f.entry_proof(rows,s)['pets67'],len(w['pets']))
        for badrows in (rows[:-1],rows+rows[:1],rows[1:],rows[:1]+rows[2:]):
            with self.assertRaises(AssertionError):f.entry_proof(badrows,s)
        bad=deepcopy(s);bad['packet_counts']['zone:send:132']=1
        with self.assertRaises(AssertionError):f.entry_proof(rows,bad)

    def test_missing_source_stops_after_preserving_fresh_snapshot_with_no_ui_action(self):
        s=state();s['world']['inventory']['pocket'].pop('18')
        class Fake:
            page=object()
            report={'steps':[]}
            def save(self):pass
            def snapshot(self,label):
                self.report['steps'].append({'step':label,'state':deepcopy(s)})
                return deepcopy(s)
            def quick_item_boundary(self,stage,before,after):return True
        x=Fake()
        with self.assertRaisesRegex(AssertionError,'without purchase'):f.run(x,None,0)
        self.assertEqual(x.report['steps'][0]['state'],s)
        with self.assertRaisesRegex(AssertionError,'no retry'):f.run(x,None,0)

    def test_flow_requires_root_hook_before_any_action(self):
        class Unowned: pass
        with self.assertRaisesRegex(AssertionError,'Root ownership'):f.run(Unowned(),None,0)

    def test_import_and_flow_have_no_new_driver_or_login_retry(self):
        tree=ast.parse(MODULE.read_text())
        text=MODULE.read_text()
        self.assertNotIn('sync_playwright',text)
        self.assertNotIn('urlopen',text)
        self.assertNotIn('select_owned_character(',text)
        self.assertNotIn('x.close(',text)
        self.assertEqual(text.count("p.keyboard.press('F1')"),1)
        self.assertEqual(text.count("x.write('/api/resync'"),1)
        self.assertNotIn('/api/shop/',text)
        self.assertFalse(any(isinstance(n,ast.While) for n in ast.walk(tree)))



ACTUAL=ROOT/'var/t1052-actual01/report.json'

def actual_states():
    report=json.loads(ACTUAL.read_text())
    states={r['step']:r['state'] for r in report['steps']}
    return report,states

def rewrite_raw(p,offset,data):
    raw=bytearray.fromhex(p['record_hex']);raw[offset:offset+len(data)]=data
    p.update(record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
    p['origin'].update(record_hex=p['record_hex'],raw_hash=p['raw_hash'])

class PetEquipmentTimerFix(unittest.TestCase):
    def setUp(self):
        self.report,self.states=actual_states()
        self.initial=self.states['quick_item_fresh']
        self.previous=self.states['quick_item_before_resync']
        self.recovered=self.states['quick_item_recovered_assets']
        self.item=self.report['target_item']
    def audit(self,s=None,previous=None):
        return f.asset_observation(self.initial,previous or self.previous,s or self.recovered,self.item,consumed=True)
    def test_actual_recovery_has_three_exact_elapsed3709_durations(self):
        audit=self.audit()
        self.assertEqual(audit['protected_differences'],[])
        self.assertFalse(audit['vital_persistence_verified'])
        timers=audit['pet_equipment_timers']
        self.assertEqual([(r['actor'],r['slot'],r['item'],r['initial'],r['current'],r['raw_offset']) for r in timers],
            [('0:0',i,3709,35056,35051,104+6*i) for i in range(3)])
        self.assertEqual(self.audit(self.states['root_failed_current'],self.recovered)['protected_differences'],[])
    def test_original_report_remains_failed_and_immutable(self):
        digest=hashlib.sha256(ACTUAL.read_bytes()).hexdigest()
        self.audit()
        self.assertEqual(self.report['status'],'failed')
        self.assertEqual(self.report['failure']['message'],'Non-vital opaque pet bytes changed')
        self.assertEqual(hashlib.sha256(ACTUAL.read_bytes()).hexdigest(),digest)
    def test_other_resource_equipment_slot_or_item_is_not_allowed(self):
        for field,value in [('resource',544),('equipment_slots',2),('equipment_items',[3709,3710,3709]),
                            ('equipment_durations',[35051,35051])]:
            s=deepcopy(self.recovered);s['world']['pets']['0:0'][field]=value
            with self.assertRaises(AssertionError):self.audit(s)
    def test_each_duration_requires_positive_integer_monotonic_total_and_step_bounds(self):
        for slot in range(3):
            for value in (0,True,35057,35000):
                s=deepcopy(self.recovered);p=s['world']['pets']['0:0'];p['equipment_durations'][slot]=value
                rewrite_raw(p,104+6*slot,int(value).to_bytes(4,'little'))
                with self.assertRaises(AssertionError):self.audit(s)
        s=deepcopy(self.recovered);s['bridge_ms']=self.previous['bridge_ms']
        p=s['world']['pets']['0:0'];p['equipment_durations'][0]=35050
        rewrite_raw(p,104,(35050).to_bytes(4,'little'))
        with self.assertRaises(AssertionError):self.audit(s)
    def test_raw_must_match_all_three_preimages_and_current_arrays(self):
        for sample in ('initial','previous','recovered'):
            old=getattr(self,sample);s=deepcopy(old);p=s['world']['pets']['0:0']
            rewrite_raw(p,104,(35052).to_bytes(4,'little'))
            setattr(self,sample,s)
            with self.assertRaises(AssertionError):self.audit()
            setattr(self,sample,old)
        for slot in range(3):
            s=deepcopy(self.recovered);p=s['world']['pets']['0:0'];rewrite_raw(p,102+6*slot,(3710).to_bytes(2,'little'))
            with self.assertRaises(AssertionError):self.audit(s)
    def test_every_opaque_byte_outside_existing_vital_packet_and_timer_ranges_stays_exact(self):
        permitted=set(range(82,86))|set(range(96,100))|set(range(104,108))|set(range(110,114))|set(range(116,120))
        for offset in set(range(120))-permitted:
            s=deepcopy(self.recovered);p=s['world']['pets']['0:0'];raw=bytes.fromhex(p['record_hex'])
            rewrite_raw(p,offset,bytes([raw[offset]^1]))
            with self.subTest(offset=offset),self.assertRaises(AssertionError):self.audit(s)
    def test_same_entry_new_timer_is_rejected_and_non_target_assets_still_surface(self):
        s=deepcopy(self.recovered);s['epoch']=self.previous['epoch']
        with self.assertRaises(AssertionError):self.audit(s)
        for mutate in (lambda w:w['player'].update(gold=w['player']['gold']+1),
                       lambda w:w['pets']['0:1'].update(experience='1')):
            s=deepcopy(self.recovered);mutate(s['world'])
            self.assertTrue(self.audit(s)['protected_differences'])
    def test_vital_decrease_is_still_visible_and_never_persistence_success(self):
        s=deepcopy(self.recovered);p=s['world']['pets']['0:1'];p['stats'][11]-=1
        audit=self.audit(s)
        self.assertEqual(audit['protected_differences'],[])
        self.assertTrue(next(r for r in audit['vitals'] if r['actor']=='0:1')['decreased'])
        self.assertFalse(audit['vital_persistence_verified'])

if __name__=='__main__':unittest.main()
