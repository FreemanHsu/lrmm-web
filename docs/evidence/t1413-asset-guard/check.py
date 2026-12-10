"""Synthetic replies using actual reducers and archived845; never a live claim."""
from pathlib import Path
from copy import copy,deepcopy
import gzip,json,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'var/t1413'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import asset_guard as g
from pet_summon import PetSummon
from pet_recall import PetRecall
from pet_lifecycle import PetLifecycle
from skill_effects import reset_skill_effect_state,apply_skill_effect_snapshot

def fixture():
 r=json.loads(gzip.decompress((ROOT/'docs/evidence/t1337-prepared01/actual/report.json.gz').read_bytes()))
 s=deepcopy(next(x['state']for x in r['steps']if x['step']=='refined_before_close'))
 rows=[json.loads(x)for x in gzip.decompress((ROOT/'docs/evidence/t1337-prepared01/actual/packets.ndjson.gz').read_bytes()).splitlines()]
 rows=g.snapshot_rx_prefix(s,rows)
 return s,rows

def step(s,rows,active,pocket=None,updates=(),duration=0):
 summon=pocket is not None;life=g.preparation_lifecycle(s,rows);rid='synthetic_'+str(active)+'_'+str(summon)
 tracker=PetSummon(rid,pocket,active,life)if summon else PetRecall(rid,active,life)
 source=s['world']['pets'][('1:'+str(pocket))if summon else '0:'+str(active)]
 body=dict(epoch=s['epoch'],request_id=rid,active_slot=active,expected_source=deepcopy(source))
 if summon:body.update(pocket_slot=pocket,expected_target=None)
 durations=[x-duration if x else 0 for x in source['equipment_durations']]
 if summon:
  packets=[struct.pack('<BBB'+str(source['equipment_slots'])+'I',0x8f,pocket,active,*durations[:source['equipment_slots']]),struct.pack('<BB14HB',0xbc,active,*source['stats'],source['synergy']),*updates]
 else:
  projected=copy(life)
  for b in updates:projected.apply(b,s['epoch'],projected.snapshot()['last_sequence']+1)
  src=g._rows(projected.snapshot()['records'])['0:'+str(active)]
  raw=bytearray(g.origin_bytes(source));raw[:2]=bytes((1,tracker.public()['pocket_slot']));struct.pack_into('<14H',raw,62,*src['stats']);raw[100]=src['synergy']
  for i,v in enumerate(durations):struct.pack_into('<I',raw,104+6*i,v)
  packets=[*updates,bytes((0x53,active)),struct.pack('<BBB3I',0x8e,active,tracker.public()['pocket_slot'],*durations),b'\x67'+raw]
 after=deepcopy(s);after['bridge_ms']+=1000;extra=[]
 for b in packets:
  old=copy(life);seq=life.snapshot()['last_sequence']+1;life.apply(b,s['epoch'],seq);tracker.observe(b,old,life,s['epoch'],seq)
  extra.append(dict(epoch=s['epoch'],received_ms=after['bridge_ms'],data=bytes(b).hex()))
  key='zone:receive:'+str(b[0]);after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
 after['world']['pets']=g._rows(life.snapshot()['records']);after['world']['pet_roster_revision']=life.snapshot()['revision'];after['world']['pet_operation']=dict(tracker.public(),status='confirmed')
 key='zone:send:'+str(0x8d if summon else 0x8c);after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
 return after,rows+extra,body

def three():
 s,rows=fixture();initial=deepcopy(s)
 for a,p in enumerate((0,6,7)):
  n,rr,b=step(s,rows,a,p);g.validate_step(s,n,rr,body=b,baseline=initial);s,rows=n,rr
 return initial,s,rows

def newentry(s,rows,*,loss=10,timer=0):
 original,base=fixture();after=deepcopy(s);after['epoch']+=1;after['entry_generation']+=1;after['bridge_ms']+=30000
 packets=[]
 for p in s['world']['pets'].values():
  raw=bytearray(g.origin_bytes(p));raw[:2]=bytes((p['storage'],p['slot']));stats=list(p['stats']);stats[11]-=loss if p['storage']==0 else 0;struct.pack_into('<14H',raw,62,*stats);raw[100]=p['synergy']
  for i,v in enumerate(p['equipment_durations']):struct.pack_into('<I',raw,104+i*6,v-timer if v and p['storage']==0 else v)
  packets.append(b'\x67'+raw)
 it=iter(packets);fresh=[]
 for row in base:
  data=bytes.fromhex(row['data']);data=next(it)if data[0]==0x67 else data
  fresh.append(dict(row,epoch=after['epoch'],received_ms=after['bridge_ms']-100,data=data.hex()))
 life=PetLifecycle(after['epoch'])
 for i,r in enumerate(g.preparation_frames(fresh,after['epoch'],after['world']['player']['entity_id']),1):life.apply(bytes.fromhex(r['data']),after['epoch'],i)
 after['world']['pets']=g._rows(life.snapshot()['records']);after['world']['pet_roster_revision']=life.snapshot()['revision'];after['world']['pet_operation']=None
 after['world']['skill_effects']=apply_skill_effect_snapshot(reset_skill_effect_state(after['epoch'],after['world']['player']['entity_id']),b'\x00',epoch=after['epoch'],entity=after['world']['player']['entity_id']).public()
 after['packet_counts']={'zone:send:100':1,'zone:send:105':1}
 for row in fresh:
  k='zone:receive:'+str(int(row['data'][:2],16));after['packet_counts'][k]=after['packet_counts'].get(k,0)+1
 return after,fresh
WINDOWS=[dict(start='2026-12-10T00:00:00+00:00',end='2026-12-10T00:00:10+00:00',source='synthetic-web'),dict(start='2026-12-10T00:00:11+00:00',end='2026-12-10T00:01:00+00:00',source='synthetic-native-and-web')]
class Checks(unittest.TestCase):
 def test_complete_archived_entry(self):
  s,r=fixture();self.assertEqual(g.entry_proof(s,r)['epoch'],845);g.validate_step(s,s,r)
 def test_three_summons_three_recalls_real_models(self):
  initial,s,rows=three()
  for a in range(3):
   n,rr,b=step(s,rows,a);e=g.validate_step(s,n,rr,body=b,baseline=initial);self.assertEqual(e['receipt']['receipt']['status'],'confirmed');s,rows=n,rr
  self.assertTrue(all(p['storage']==1 for p in s['world']['pets'].values()))
 def test_heartbeat_valid_and_bounded(self):
  s,r=fixture();a,rr,b=step(s,r,0,0);a['packet_counts']['zone:send:None']=1;g.validate_step(s,a,rr,body=b)
  for value in (True,8,2):
   q=deepcopy(a);q['packet_counts']['zone:send:None']=value
   with self.assertRaises(AssertionError):g.validate_step(s,q,rr,body=b)
 def test_no_mutation(self):
  s,r=fixture();a,rr,b=step(s,r,0,0);old=deepcopy((s,a,rr,b));g.validate_step(s,a,rr,body=b);self.assertEqual((s,a,rr,b),old)
 def test_full_protected_negatives(self):
  s,r=fixture();a,rr,b=step(s,r,0,0)
  changes=[lambda q:q['world']['player'].update(gold=1),lambda q:q['world']['player'].update(budget=6),lambda q:q['world']['player'].update(cell=[1,1]),lambda q:q['world']['player'].update(experience='0'),lambda q:q['world'].update(skill_points=0),lambda q:q['world']['quests'].update({'169':2}),lambda q:q['world']['inventory']['pocket']['0'].update(duration=1),lambda q:q['world']['initial_sections']['0x44'].update(payload_hex=''),lambda q:q['world']['pets']['1:1'].update(generation=999),lambda q:q.update(epoch=q['epoch']+1),lambda q:q['packet_counts'].update({'zone:send:114':1})]
  for change in changes:
   q=deepcopy(a);change(q)
   with self.subTest(change=str(change)),self.assertRaises((AssertionError,ValueError)):g.validate_step(s,q,rr,body=b)
 def test_missing_control_bad_body_pending(self):
  s,r=fixture();a,rr,b=step(s,r,0,0)
  for bad in (rr[:-1],rr[:-2]+rr[-1:],rr+rr[-1:]):
   with self.assertRaises((AssertionError,ValueError)):g.validate_step(s,a,bad,body=b)
  for change in (lambda q:q.update(active_slot=True),lambda q:q['expected_source'].update(generation=999)):
   bb=deepcopy(b);change(bb)
   with self.assertRaises((AssertionError,ValueError)):g.validate_step(s,a,rr,body=bb)
  a['world']['pet_operation']['status']='unconfirmed'
  with self.assertRaises(AssertionError):g.validate_step(s,a,rr,body=b)
 def test_non_source_actual_bc_not_blanket_permission(self):
  s,r=fixture();s,r,_=step(s,r,0,0);p=s['world']['pets']['0:0'];stats=list(p['stats']);stats[4]+=1
  bad=struct.pack('<BB14HB',0xbc,0,*stats,p['synergy']);a,rr,b=step(s,r,1,6,updates=[bad])
  with self.assertRaisesRegex(AssertionError,'Non-source'):g.validate_step(s,a,rr,body=b)
 def test_actual_non_source_regen_and_owner_delta(self):
  s,r=fixture();s,r,_=step(s,r,0,0);hp=s['world']['pets']['0:0']['stats'][10]
  bd=struct.pack('<BBBH',0xbd,0,10,hp+1);a,rr,b=step(s,r,1,6,updates=[bd]);g.validate_step(s,a,rr,body=b)
  owner=struct.pack('<BBBH',0xbd,3,11,s['world']['player']['stats'][11]);rr.append(dict(epoch=s['epoch'],received_ms=a['bridge_ms'],data=owner.hex()));g.validate_step(s,a,rr,body=b)
  q=deepcopy(a);q['world']['player']['stats'][11]-=1
  with self.assertRaises(AssertionError):g.validate_step(s,q,rr,body=b)
 def test_known_source_clamp_and_overclamp(self):
  initial,s,rows=three();p=s['world']['pets']['0:1'];stats=list(p['stats']);stats[4]-=10;stats[13]=stats[4]+10;stats[11]=min(stats[11],stats[13]);bc=struct.pack('<BB14HB',0xbc,1,*stats,p['synergy']);a,rr,b=step(s,rows,1,updates=[bc]);g.validate_step(s,a,rr,body=b,baseline=initial)
  stats[11]-=1;bc=struct.pack('<BB14HB',0xbc,1,*stats,p['synergy']);a,rr,b=step(s,rows,1,updates=[bc])
  with self.assertRaisesRegex(AssertionError,'clamp'):g.validate_step(s,a,rr,body=b,baseline=initial)
 def test_cross_entry_vital_debt_real_new67(self):
  _,s,r=three();a,rr=newentry(s,r);e=g.compare_entries(s,a,r,rr,intervals=WINDOWS);self.assertEqual(len(e['pet_vitals']),3);self.assertFalse(e['vital_rollback_resolved'])
 def test_cross_entry_protected_and_missing_original(self):
  _,s,r=three();a,rr=newentry(s,r)
  for change in (lambda q:q['world']['player'].update(gold=1),lambda q:q['world']['player'].update(budget=1),lambda q:q['world']['pets']['0:1']['stats'].__setitem__(4,1),lambda q:q['world']['pets']['1:1']['stats'].__setitem__(11,1)):
   q=deepcopy(a);change(q)
   with self.assertRaises((AssertionError,ValueError)):g.compare_entries(s,q,r,rr,intervals=WINDOWS)
  with self.assertRaises(AssertionError):g.compare_entries(s,a,r,[x for x in rr if not x['data'].startswith('68')],intervals=WINDOWS)
 def test_cross_entry_nine_inventory_timers_full_original68(self):
  _,s,r=three();a,rr=newentry(s,r)
  for group,items in a['world']['inventory'].items():
   for row in items.values():
    if (group,row['item'])in g.EXISTING_TIMERS:row['duration']-=2
  def encode(inv):
   data=bytearray((0x68,))
   for group in ('pocket','equipment'):
    items=inv[group];data.append(len(items))
    for key,v in items.items():data.extend(struct.pack('<BHHBBIBB',int(key),v['item'],v['count'],v['option'],v['option_level'],v['duration'],v['synergy'],v['synergy_level']))
   return data.hex()
  for row in rr:
   if row['data'].startswith('68'):row['data']=encode(a['world']['inventory'])
  e=g.compare_entries(s,a,r,rr,intervals=WINDOWS);self.assertEqual(len(e['timers']),9)
  q=deepcopy(a);bad=deepcopy(rr);q['world']['inventory']['pocket']['0']['duration']=0
  for row in bad:
   if row['data'].startswith('68'):row['data']=encode(q['world']['inventory'])
  with self.assertRaises(AssertionError):g.compare_entries(s,q,r,bad,intervals=WINDOWS)
  with self.assertRaises(AssertionError):g.compare_entries(s,a,r,rr+[dict(epoch=a['epoch'],received_ms=a['bridge_ms'],data='850d00')],intervals=WINDOWS)
 def test_cross_entry_equipment_clock_and_time_cap(self):
  _,s,r=three();a,rr=newentry(s,r,timer=2);g.compare_entries(s,a,r,rr,intervals=WINDOWS)
  a,rr=newentry(s,r,timer=100)
  with self.assertRaises(AssertionError):g.compare_entries(s,a,r,rr,intervals=WINDOWS)
  windows=deepcopy(WINDOWS);windows[-1]['end']='2026-12-10T01:00:00+00:00'
  with self.assertRaises(AssertionError):g.compare_entries(s,a,r,rr,intervals=windows)
if __name__=='__main__':unittest.main(verbosity=2)
