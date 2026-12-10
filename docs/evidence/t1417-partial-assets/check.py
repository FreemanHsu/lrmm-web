"""Actual862 reference, synthetic new-entry replies only; no browser or service."""
from pathlib import Path
from copy import deepcopy
import json,struct,sys,unittest,hashlib
from datetime import datetime
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'var/t1417'))
import partial_assets as p
from pet_lifecycle import PetLifecycle
from skill_effects import reset_skill_effect_state,apply_skill_effect_snapshot
from gameplay import inventory_entry

def fresh(*,loss=1,timer=1,record_change=None):
 ref=p.load_reference();before=ref['before'];r=json.loads((ROOT/'var/t1411-prepare_pets01/report.json').read_text());initial=next(x['state']for x in r['steps']if x['step']=='fresh_complete')
 state=deepcopy(before);state['epoch']=864;state['entry_generation']+=1;state['bridge_ms']+=10000
 base=p.snapshot_rx_prefix(initial,ref['rows']);packets=[]
 for key,v in before['world']['pets'].items():
  raw=bytearray(p.origin_bytes(v));raw[:2]=bytes((v['storage'],v['slot']));stats=list(v['stats']);stats[11]-=loss if v['storage']==0 else 0;struct.pack_into('<14H',raw,62,*stats);raw[100]=v['synergy']
  for i,t in enumerate(v['equipment_durations']):struct.pack_into('<I',raw,104+6*i,t-timer if t and v['storage']==0 else t)
  if record_change:record_change(key,raw)
  packets.append(b'\x67'+raw)
 cursor=iter(packets);rows=[]
 for old in base:
  body=bytes.fromhex(old['data']);body=next(cursor)if body[0]==0x67 else body
  if body[0]==0x68:
   b=bytearray(body);pos=1
   for domain in ('pocket','equipment'):
    count=b[pos];pos+=1
    for _ in range(count):
     item=int.from_bytes(b[pos+1:pos+3],'little')
     if (domain,item)in p.EXISTING_TIMERS:
      value=int.from_bytes(b[pos+7:pos+11],'little');struct.pack_into('<I',b,pos+7,value-timer)
     pos+=13
   body=bytes(b);state['world']['inventory']=inventory_entry(body)
  rows.append(dict(old,epoch=864,received_ms=state['bridge_ms']-10,data=body.hex()))
 life=PetLifecycle(864)
 for i,row in enumerate(p.base.preparation_frames(rows,864,state['world']['player']['entity_id']),1):life.apply(bytes.fromhex(row['data']),864,i)
 state['world']['pets']=p.base._rows(life.snapshot()['records']);state['world']['pet_roster_revision']=life.snapshot()['revision'];state['world']['pet_operation']=None
 state['world']['skill_effects']=apply_skill_effect_snapshot(reset_skill_effect_state(864,state['world']['player']['entity_id']),b'\0',epoch=864,entity=state['world']['player']['entity_id']).public()
 state['packet_counts']={'zone:send:100':1,'zone:send:105':1}
 for row in rows:
  k='zone:receive:'+str(int(row['data'][:2],16));state['packet_counts'][k]=state['packet_counts'].get(k,0)+1
 return state,rows
WINDOWS=[dict(start='2026-12-10T12:30:34.725786+00:00',end='2026-12-10T12:30:42.766003+00:00',source='actual862 entire observed online envelope'),dict(start='2026-12-10T12:31:00+00:00',end='2026-12-10T12:31:05+00:00',source='explicit synthetic new fresh interval')]

def compare(state,rows,*,intervals,clocks=None):
 if clocks is None:
  seconds=(datetime.fromisoformat(intervals[1]['end'])-datetime.fromisoformat(intervals[1]['start'])).total_seconds()
  clocks=(dict(utc=intervals[1]['start'],monotonic_ms=state['bridge_ms']-seconds*1000),dict(utc=intervals[1]['end'],monotonic_ms=state['bridge_ms']))
 return p.compare_partial_fresh(state,rows,intervals=intervals,current_start=clocks[0],current_fresh=clocks[1])

class Tests(unittest.TestCase):
 def test_actual_reference_and_original_failure(self):
  ref=p.load_reference();self.assertEqual(ref['evidence']['original_status'],'failed');self.assertEqual(ref['evidence']['confirmed_active_slots'],[0]);self.assertEqual(ref['evidence']['tail'],[])
 def test_partial_positive_real_reducers_and_timer(self):
  state,rows=fresh();out=compare(state,rows,intervals=WINDOWS)
  self.assertEqual(out['remaining_active_slots'],[1,2]);self.assertEqual(len(out['comparison']['pet_vitals']),1);self.assertEqual(len(out['comparison']['timers']),9);self.assertEqual(out['comparison']['pet_vitals'][0]['after'][11],220)
 def test_default_original_three_not_relaxed(self):
  ref=p.load_reference();s,r=fresh()
  with self.assertRaises(AssertionError):p.compare_entries(ref['before'],s,ref['rows'],r,intervals=WINDOWS)
  for slots in ((1,),(False,),(0,0),(0,1),[0]):
   with self.assertRaises(AssertionError):p.compare_entries(ref['before'],s,ref['rows'],r,intervals=WINDOWS,expected_active_slots=slots)
 def test_sha_binding(self):
  d=ROOT/'var/t1411-prepare_pets01';rb=(d/'report.json').read_bytes();raw=(d/'packets.ndjson').read_bytes()
  for a,b in ((rb+b' ',raw),(rb,raw+b'\n')):
   with self.assertRaisesRegex(AssertionError,'SHA'):p.reference_bytes(a,b)
 def test_wrong_roster_source0_replayed_or_removed(self):
  s,r=fresh()
  for change in (lambda q:q['world']['pets'].pop('0:0'),lambda q:q['world']['pets'].update({'0:1':deepcopy(q['world']['pets']['1:6'])}),lambda q:q['packet_counts'].update({'zone:send:141':1})):
   q=deepcopy(s);change(q)
   with self.assertRaises((AssertionError,ValueError)):compare(q,r,intervals=WINDOWS)
 def test_nonvital_and_raw_reject_packetlocal_accept(self):
  for offset in (37,92,102):
   s,r=fresh(record_change=lambda key,b:b.__setitem__(offset,b[offset]^1)if key=='0:0'else None)
   with self.subTest(offset=offset),self.assertRaises((AssertionError,ValueError)):compare(s,r,intervals=WINDOWS)
  s,r=fresh(record_change=lambda key,b:b.__setitem__(96,b[96]^1)if key=='1:1'else None);compare(s,r,intervals=WINDOWS)
 def test_protected_assets_and_raw_missing(self):
  s,r=fresh()
  for change in (lambda q:q['world']['player'].update(gold=0),lambda q:q['world']['player'].update(budget=1),lambda q:q['world']['player'].update(cell=[0,0]),lambda q:q['world']['inventory']['pocket']['19'].update(option=0),lambda q:q['world']['pets']['1:6']['stats'].__setitem__(11,1)):
   q=deepcopy(s);change(q)
   with self.assertRaises(AssertionError):compare(q,r,intervals=WINDOWS)
  with self.assertRaises(AssertionError):compare(s,[x for x in r if not x['data'].startswith('68')],intervals=WINDOWS)
 def test_closed_old_run_long_offline_not_new_online_budget(self):
  s,r=fresh();windows=deepcopy(WINDOWS);windows[1].update(start='2026-12-10T13:30:00+00:00',end='2026-12-10T13:30:05+00:00')
  # Synthetic current complete68: only six type2 clocks consume long wall gap.
  for row in r:
   if row['data'].startswith('68'):
    b=bytearray.fromhex(row['data']);pos=1
    for domain in ('pocket','equipment'):
     count=b[pos];pos+=1
     for _ in range(count):
      item=int.from_bytes(b[pos+1:pos+3],'little')
      if domain=='pocket' and (domain,item)in p.EXISTING_TIMERS:
       value=int.from_bytes(b[pos+7:pos+11],'little');struct.pack_into('<I',b,pos+7,value-1000)
      pos+=13
    row['data']=b.hex();s['world']['inventory']=inventory_entry(b)
  e=compare(s,r,intervals=windows);self.assertGreater(e['comparison']['duration_budget']['wall_seconds'],900);self.assertLess(e['comparison']['duration_budget']['online_seconds'],20)
  for row in r:
   if row['data'].startswith('68'):
    b=bytearray.fromhex(row['data']);pos=2+13*b[1];count=b[pos];pos+=1
    for _ in range(count):
     item=int.from_bytes(b[pos+1:pos+3],'little')
     if ('equipment',item)in p.EXISTING_TIMERS:
      v=int.from_bytes(b[pos+7:pos+11],'little');struct.pack_into('<I',b,pos+7,v-1000)
     pos+=13
    row['data']=b.hex();s['world']['inventory']=inventory_entry(b)
  with self.assertRaises(AssertionError):compare(s,r,intervals=windows)
 def test_current_clock_and_old_interval_exact(self):
  s,r=fresh();c=(dict(utc=WINDOWS[1]['start'],monotonic_ms=s['bridge_ms']-5000),dict(utc=WINDOWS[1]['end'],monotonic_ms=s['bridge_ms']))
  for change in (lambda a:a[0].update(monotonic_ms=True),lambda a:a[0].update(monotonic_ms=s['bridge_ms']-10000),lambda a:a[1].update(monotonic_ms=s['bridge_ms']-1),lambda a:a[1].update(utc='2026-12-10T12:31:05')):
   cc=deepcopy(c);change(cc)
   with self.assertRaises((AssertionError,ValueError)):compare(s,r,intervals=WINDOWS,clocks=cc)
  w=deepcopy(WINDOWS);w[0]['start']='2026-12-10T12:29:34+00:00'
  with self.assertRaises(AssertionError):compare(s,r,intervals=w)
 def test_elapsed_limit_and_input_not_mutated(self):
  s,r=fresh();saved=deepcopy((s,r,WINDOWS));compare(s,r,intervals=WINDOWS);self.assertEqual((s,r,WINDOWS),saved)
  s,r=fresh(timer=100)
  with self.assertRaises(AssertionError):compare(s,r,intervals=WINDOWS)
  wrong=deepcopy(WINDOWS);wrong[-1]['end']='2026-12-10T13:00:00+00:00'
  with self.assertRaises(AssertionError):compare(s,r,intervals=wrong)
if __name__=='__main__':unittest.main(verbosity=2)
