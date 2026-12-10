"""T1436 finite checks: historical866 real; ALL future W1/native are synthetic.
No sockets, network, UI, process control, SQL or production wrapper imports.
"""
from pathlib import Path
import importlib.util,json,struct,unittest
from copy import deepcopy
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('t1436_candidate',P/'continuation.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
from pet_lifecycle import PetLifecycle
from native_vitals_observer import NativeVitalsObserver
from protocol import frame
from skill_effects import reset_skill_effect_state,apply_skill_effect_snapshot

def encoded(inv):
 b=bytearray((0x68,))
 for group in('pocket','equipment'):
  b.append(len(inv[group]))
  for key,v in inv[group].items():b.extend(struct.pack('<BHHBBIBB',int(key),v['item'],v['count'],v['option'],v['option_level'],v['duration'],v['synergy'],v['synergy_level']))
 return b.hex()
def encodejson(v):return (json.dumps(v,ensure_ascii=False,allow_nan=False)+'\n').encode()
def encoderows(v):return b''.join(encodejson(r)for r in v)
def new_fixture(*,pet_timer=1):
 ref=m.historical_reference();s=deepcopy(ref['last']);s['epoch']=900;s['entry_generation']+=1;s['bridge_ms']=400002000.;s['retry']+=1
 start={'utc':'2026-12-11T12:54:48+00:00','monotonic_ms':400000000.};freshclock={'utc':'2026-12-11T12:54:50+00:00','monotonic_ms':400002000.}
 # New future raw packets are explicit SYNTHETIC. They are not an actual snapshot.
 rawpets=[]
 for row in ref['tail']['pets'].values():
  b=bytearray(m.g.origin_bytes(row));b[:2]=bytes((row['storage'],row['slot']));b[61]=0 if row['storage']==0 else row['budget']
  struct.pack_into('<14H',b,62,*row['stats']);b[100]=row['synergy']
  for i,v in enumerate(row['equipment_durations']):struct.pack_into('<I',b,104+i*6,v-pet_timer if row['storage']==0 and v else v)
  rawpets.append(bytes((0x67,))+b)
 inventory=s['world']['inventory']
 for group,records in inventory.items():
  for v in records.values():
   if (group,v['item'])in m.g.EXISTING_TIMERS:v['duration']-=86400 if group=='pocket'else 1
 baseline=m._one(ref['report'],'fresh_complete');initial=m.g.snapshot_rx_prefix(baseline,ref['rows']);it=iter(rawpets);rr=[];clocks={}
 for row in initial:
  b=bytes.fromhex(row['data'])
  # EarlyBC remain actual-derived shape and are deliberately unattributed;
  # new synthetic full67 defines the new identity/current projection.
  if b[0]==0x67:b=next(it)
  elif b[0]==0x68:b=bytes.fromhex(encoded(inventory))
  clocks.setdefault(row['received_ms'],400001000.+len(clocks)*5)
  rr.append(dict(row,epoch=900,received_ms=clocks[row['received_ms']],data=b.hex()))
 life=PetLifecycle(900)
 boundary=next(i for i,q in enumerate(rr)if q['data'].startswith('66'))
 for i,row in enumerate(m.g.preparation_frames(rr[boundary+1:],900,s['world']['player']['entity_id']),1):life.apply(bytes.fromhex(row['data']),900,i)
 s['world']['pets']=m.g._rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision'];s['world']['pet_operation']=None
 s['world']['skill_effects']=apply_skill_effect_snapshot(reset_skill_effect_state(900,s['world']['player']['entity_id']),b'\x00',epoch=900,entity=s['world']['player']['entity_id']).public()
 s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
 for row in rr:
  k='zone:receive:'+str(int(row['data'][:2],16));s['packet_counts'][k]=s['packet_counts'].get(k,0)+1
 return s,rr,start,freshclock

def w1_fixture():
 s,rr,start,fclock=new_fixture();last=deepcopy(s);last['bridge_ms']+=200
 end={'utc':'2026-12-11T12:54:51+00:00','monotonic_ms':400003000.}
 terminal=deepcopy(last);terminal.update(epoch=901,phase='offline',connected=False,ready=False,world=None,pending=None,latest=[])
 terminal['transport']=dict(zone_connections=0,handoffs=[],last_close=dict(epoch=900,complete=True,roles=['login','manager','zone']))
 r=dict(status='observed_reanchor_requires_root_review',normal_close_verified=True,ended_offline=True,source_hashes_stable=True,errors=[],raw_sha256=m.digest(encoderows(rr)),clock_start=start,fresh_clock=fclock,clock_end=end,observed_start_utc=start['utc'],observed_end_utc=end['utc'],steps=[dict(step='fresh_complete',state=s),dict(step='before_normal_close',state=last)],terminal_state=terminal,requests=[dict(path=p,body=b,http_status=200)for p,b in [('/api/login',{'select_character':True}),('/api/characters/select',dict(epoch=900,selection_id=1,slot=0,name='arlen1707')),('/api/logout',{})]])
 return r,rr

def native_fixture(*,natural_bd=True):
 r,rr=w1_fixture();w1=m.seal_w1(encodejson(r),encoderows(rr));anchor=w1['clock_start'];offset=anchor['monotonic_ms']
 rows=[dict(type='capture_listening',at_ms=offset+4000,ports=[22005,21286,20167,20168])];sessions=[]
 for label,cid,base in (('A',1,5000),('B',2,25000)):
  fields=dict(connection_id=cid,port=20167);rows.append(dict(type='connection_opening',at_ms=offset+base,**fields));o=NativeVitalsObserver();now=offset+base
  bodies=[b'\x65']
  for slot in range(3):
   v=w1['native_w1_pets'][str(slot)];raw=bytearray(m.g.origin_bytes(v));stats=list(v['stats'])
   # Precise SAME A low max supplied by BC. No historical numeric gate.
   low=list(stats)
   if slot==1:low[11]=400;low[13]=500
   bodies.append(struct.pack('<BB14HB',0xbc,slot,*low,v['synergy']))
   if label=='B'and slot==1:stats[11]=400
   struct.pack_into('<14H',raw,62,*stats)
   for i,t in enumerate(v['equipment_durations']):struct.pack_into('<I',raw,104+6*i,t-(1 if label=='A'else 2)if t and slot==0 else t)
   bodies.append(b'\x67'+raw)
  if label=='A'and natural_bd:bodies.append(struct.pack('<BBBH',0xbd,1,11,543))
  for b in bodies:
   now+=100;rows.extend(dict(e,**fields)for e in o.feed('rx',frame(b,17,93),now))
  exit_ms=now+100
  for d in('rx','tx'):rows.extend(dict(e,**fields)for e in o.finish(d,now+200))
  end=now+300
  rows.append(dict(type='relay_closed',at_ms=end,termination='both_eof',normal_transport_close=True,forced_cancel=False,directions={d:dict(eof=True,stop='eof')for d in('rx','tx')},writers={w:dict(close='ok',wait_closed='ok')for w in('client','server')},observation=dict(stopped=False,failure=None,summary=o.summary()),**fields))
  sessions.append(dict(label=label,zone_connection_id=cid,connection_ids=[cid],exit_clicked_ms=exit_ms))
 rows.append(dict(type='capture_stopped',connections=2,connections_completed=2,journal_failure=None,observation_failures=0,connection_errors=0,connections_cancelled=0,listener_close_failures=0,listener_wait_failures=0))
 end=dict(utc=m._utc_at(anchor,offset+30000),monotonic_ms=offset+30000)
 closure=dict(owner='root',character='arlen1707',slot=0,game_process_absent=True,capture_stopped=True,normal_exit_control=342,sessions=sessions,finished_clock=end,root_auth_evidence_sha256='a'*64,ui_evidence_sha256='b'*64)
 intervals=[w1['online_interval']]
 for session in sessions:
  op=next(v for v in rows if v['type']=='connection_opening'and v['connection_id']==session['zone_connection_id']);cl=next(v for v in rows if v['type']=='relay_closed'and v['connection_id']==session['zone_connection_id'])
  intervals.append(dict(start=m._utc_at(anchor,op['at_ms']),end=m._utc_at(anchor,cl['at_ms']),source='actual_native_'+session['label']))
 plan=dict(a=1,b=2,a_exit_at_ms=sessions[0]['exit_clicked_ms'],w1_pets=w1['native_w1_pets'],timer_clocks=dict(start=anchor,end=end),online_intervals=intervals)
 return r,rr,rows,plan,closure,end

class Checks(unittest.TestCase):
 def test_real866_tail_and_old_entry_unchanged(self):
  ref=m.historical_reference();self.assertEqual(ref['tail']['pets']['0:0']['stats'][10:12],[13146,271]);self.assertEqual(ref['last']['world']['pets']['0:0']['stats'][10:12],[13136,261]);self.assertFalse(ref['tail']['complete_public_snapshot_after_tail'])
 def test_synthetic_new_three_entry_long_wall_true_assets(self):
  s,rows,start,end=new_fixture();old=deepcopy((s,rows));p=m.historical_fresh(s,rows,current_start=start,current_fresh=end)
  self.assertGreater(p['comparison']['duration_budget']['wall_seconds'],900);self.assertLess(p['comparison']['duration_budget']['online_seconds'],20)
  self.assertEqual([v['active_slot']for v in p['comparison']['budget_bridges']],[1,2]);self.assertEqual(p['tail_to_fresh_vitals'][0]['after_actual_tail'][11],271);self.assertEqual((s,rows),old)
  ref=m.historical_reference()
  with self.assertRaisesRegex(AssertionError,'900'):m.partial.compare_entries(ref['last'],s,ref['rows'],rows,intervals=p['comparison']['duration_budget']['intervals'])
 def test_actual_packets_not_mocked_missing68_wrong_stat_and_business(self):
  s,rows,start,end=new_fixture()
  with self.assertRaises(AssertionError):m.historical_fresh(s,[q for q in rows if not q['data'].startswith('68')],current_start=start,current_fresh=end)
  for change in (lambda x:x['world']['player'].update(gold=1),lambda x:x['world']['pets']['0:1']['stats'].__setitem__(4,1),lambda x:x['world']['pets']['0:0'].update(budget=3),lambda x:x['packet_counts'].update({'zone:send:141':1})):
   q=deepcopy(s);change(q)
   with self.assertRaises((AssertionError,ValueError)):m.historical_fresh(q,rows,current_start=start,current_fresh=end)
 def test_time1_must_not_use_long_offline_wall(self):
  s,rows,start,end=new_fixture();s['world']['inventory']['equipment']['1']['duration']-=1000
  for q in rows:
   if q['data'].startswith('68'):q['data']=encoded(s['world']['inventory'])
  with self.assertRaisesRegex(AssertionError,'Duration'):m.historical_fresh(s,rows,current_start=start,current_fresh=end)
  end=dict(end,monotonic_ms=end['monotonic_ms']+2000)
  with self.assertRaisesRegex(AssertionError,'clock'):m.historical_fresh(s,rows,current_start=start,current_fresh=end)
 def test_pet3709_cannot_spend_long_offline_as_online(self):
  s,rows,start,end=new_fixture(pet_timer=1000)
  with self.assertRaisesRegex(AssertionError,'equipment clock'):m.historical_fresh(s,rows,current_start=start,current_fresh=end)
 def test_initial67_high_is_not_natural_MP_BD(self):
  r,rr,j,p,c,n=native_fixture(natural_bd=False)
  self.assertEqual(m.analyzer.analyze(j,p)['gate_slots'],[1])
  with self.assertRaisesRegex(AssertionError,'natural MP BD'):m.recall_boundary(encodejson(r),encoderows(rr),encoderows(j),p,c,now=n)
 def test_new_w1_zero_business_only_and_real_close(self):
  r,rr=w1_fixture();s=m.seal_w1(encodejson(r),encoderows(rr));self.assertEqual(s['summons'],0);self.assertFalse(s['recall_permitted'])
  for change in (lambda x:x['requests'].insert(2,dict(path='/api/pets/summon',body={},http_status=200)),lambda x:x['terminal_state']['transport']['last_close'].update(epoch=866),lambda x:x.update(normal_close_verified=False)):
   q=deepcopy(r);change(q)
   with self.assertRaises(AssertionError):m.seal_w1(encodejson(q),encoderows(rr))
 def test_true_observer_synthetic_AB_natural_gate(self):
  r,rr,j,p,c,n=native_fixture();orig=deepcopy((r,rr,j,p,c,n));b=m.recall_boundary(encodejson(r),encoderows(rr),encoderows(j),p,c,now=n)
  self.assertEqual(b['native_analysis']['gate_slots'],[1]);self.assertEqual(b['max_summons'],0);self.assertTrue(b['recall_requires_fresh_full_asset_proof']);self.assertEqual((r,rr,j,p,c,n),orig)
 def test_zero_or_one_native_never_fabricated_AB(self):
  r,rr,j,p,c,n=native_fixture();zero=[j[0],dict(j[-1],connections=0,connections_completed=0)]
  with self.assertRaises(AssertionError):m.recall_boundary(encodejson(r),encoderows(rr),encoderows(zero),p,c,now=n)
  one=[v for v in j if v.get('connection_id')!=2];one[-1].update(connections=1,connections_completed=1);c['sessions']=c['sessions'][:1]
  with self.assertRaises(AssertionError):m.recall_boundary(encodejson(r),encoderows(rr),encoderows(one),p,c,now=n)
 def test_no_natural_gate_and_abnormal_close_and_expired(self):
  r,rr,j,p,c,n=native_fixture()
  # All bytes/identities still genuine synthetic observer output; earlier exit
  # cannot claim a later high-MP event as a pre-exit gate.
  p['a_exit_at_ms']=c['sessions'][0]['exit_clicked_ms']=400005050.
  with self.assertRaisesRegex(AssertionError,'natural MP gate'):m.recall_boundary(encodejson(r),encoderows(rr),encoderows(j),p,c,now=n)
  r,rr,j,p,c,n=native_fixture();next(q for q in j if q['type']=='relay_closed')['termination']='grace_timeout'
  with self.assertRaises((AssertionError,ValueError)):m.recall_boundary(encodejson(r),encoderows(rr),encoderows(j),p,c,now=n)
  r,rr,j,p,c,n=native_fixture();n=dict(utc=m._utc_at(p['timer_clocks']['start'],400901000.),monotonic_ms=400901000.)
  with self.assertRaisesRegex(AssertionError,'clock'):m.recall_boundary(encodejson(r),encoderows(rr),encoderows(j),p,c,now=n)
if __name__=='__main__':unittest.main(verbosity=2)
