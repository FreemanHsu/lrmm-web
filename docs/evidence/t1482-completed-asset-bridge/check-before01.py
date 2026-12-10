"""Actual880 source replay + explicitly synthetic future entries. No live operations."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime,timedelta
import importlib.util,json,struct,unittest
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('t1482_bridge',P/'completed_assets.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
from skill_effects import reset_skill_effect_state,apply_skill_effect_snapshot
REF=m.load_completed_reference()
REPORT=json.loads((m.ROOT/'var/t1477-cast01/report.json').read_text())
BASE=next(x['state']for x in REPORT['steps']if x['step']=='fresh_complete')
BASE_ROWS=m.prefix(BASE,REF['previous_rows'])

def pair(ms):
 anchor=REPORT['clock_start'];wall=datetime.fromisoformat(anchor['utc'])+timedelta(milliseconds=ms-anchor['monotonic_ms'])
 return dict(utc=wall.isoformat(),monotonic_ms=ms)

def encode_inv(inv):
 b=bytearray(b'\x68')
 for group in ('pocket','equipment'):
  b.append(len(inv[group]))
  for k,v in inv[group].items():b.extend(struct.pack('<BHHBBIBB',int(k),v['item'],v['count'],v['option'],v['option_level'],v['duration'],v['synergy'],v['synergy_level']))
 return bytes(b)

def newentry(old,start,*,epoch,loss=1,wall_decrement=10):
 n=deepcopy(old);n.update(epoch=epoch,entry_generation=old['entry_generation']+1,retry=old['retry']+1,bridge_ms=start+2000)
 n['world']['skill_operation']=dict(REF['receipt'],prior_session=True)
 for domain,rows in n['world']['inventory'].items():
  for v in rows.values():
   if(domain,v['item'])in m.p.EXISTING_TIMERS:v['duration']-=wall_decrement if domain=='pocket'else 1
 rawpets=[]
 for a in old['world']['pets'].values():
  raw=bytearray(m.g.origin_bytes(a));stats=deepcopy(a['stats'])
  if a['storage']==0:stats[11]-=loss
  struct.pack_into('<14H',raw,62,*stats)
  if a['storage']==0 and a['resource']==543:
   for i,t in enumerate(a['equipment_durations']):struct.pack_into('<I',raw,104+6*i,t-1)
  rawpets.append(b'\x67'+raw)
 it=iter(rawpets);rows=[];boundary=False
 for original in BASE_ROWS:
  b=bytes.fromhex(original['data'])
  if b[0]==0x66:
   boundary=True
   original_stats=struct.pack('<14H',*m.g.map_entry(b,0)['player']['stats'])
   assert b.count(original_stats)==1
   b=b.replace(original_stats,struct.pack('<14H',*old['world']['player']['stats']))
  elif b[0]==0x67:b=next(it)
  elif b[0]==0x68:b=encode_inv(n['world']['inventory'])
  elif boundary and b[0]in(0xbc,0xbd):continue
  # Preserve the exact adjacent46 capture duplicate time/schema.
  ms=start+500+len(rows)*2
  if rows and b[0]==0x46:ms=rows[-1]['received_ms']if rows[-1]['data'].startswith('46')else ms
  rows.append(dict(original,epoch=epoch,received_ms=ms,data=b.hex()))
 life=m.PetLifecycle(epoch)
 bidx=next(i for i,r in enumerate(rows)if r['data'].startswith('66'))
 for row in m.g.preparation_frames(rows[bidx+1:],epoch,n['world']['player']['entity_id']):life.apply(bytes.fromhex(row['data']),epoch,life.snapshot()['last_sequence']+1)
 n['world']['pets']=m.g._rows(life.snapshot()['records']);n['world']['pet_roster_revision']=life.snapshot()['revision']
 n['world']['skill_effects']=apply_skill_effect_snapshot(reset_skill_effect_state(epoch,n['world']['player']['entity_id']),b'\x00',epoch=epoch,entity=n['world']['player']['entity_id']).public()
 n['packet_counts']={'zone:send:100':1,'zone:send:105':1}
 for r in rows:
  k='zone:receive:'+str(int(r['data'][:2],16));n['packet_counts'][k]=n['packet_counts'].get(k,0)+1
 return n,rows

def scenario():
 start=REF['tail_end_ms']+86400000;fresh,rows=newentry(REF['previous'],start,epoch=900)
 obj=m.CompletedOwnerPetAssets(**deepcopy(REF));proof=obj.bridge(fresh,rows,current_start=pair(start),current_fresh=pair(fresh['bridge_ms']+1))
 req=[dict(path='/api/login',body={'select_character':True},http_status=200),dict(path='/api/characters/select',body=dict(epoch=900,selection_id=1,slot=0,name='arlen1707'),http_status=200)]
 obj.observe(fresh,rows,requests=req)
 return obj,fresh,rows,req,proof

class Checks(unittest.TestCase):
 def test_actual880_complete_and_tail_replayed_without_business(self):
  self.assertEqual(REF['previous']['world']['player']['stats'][11],877)
  self.assertEqual(REF['receipt']['expected']['mp'],915)
  self.assertEqual([REF['previous']['world']['pets']['0:'+str(i)]['budget']for i in range(3)],[0,0,0])
 def test_long_wall_new_entry_debt_and_complete_recovery(self):
  obj,f,r,q,proof=scenario();self.assertGreater(proof['duration_budget']['wall_seconds'],900)
  self.assertEqual([x['mp_delta']for x in proof['pet_vitals']],[-1,-1,-1]);self.assertFalse(proof['persistence_verified'])
  start=f['bridge_ms']+1000;n,rr=newentry(f,start,epoch=901,wall_decrement=1)
  q2=q+[dict(path='/api/resync',body={'epoch':900},http_status=200)]
  result=obj.recover(n,rr,old_rows=r,old_end=pair(start),current_start=pair(start),current_fresh=pair(n['bridge_ms']+1),requests=q2)
  self.assertTrue(result['full_assets_verified']);obj.observe(n,rr,requests=q2)
  with self.assertRaises(AssertionError):obj.recover(n,rr,old_rows=r,old_end=pair(start),current_start=pair(start),current_fresh=pair(n['bridge_ms']+1),requests=q2)
 def test_owner_new66_fullmp_is_not_natural_proof(self):
  old=deepcopy(REF['previous']);old['world']['player']['stats'][11]=915
  start=REF['tail_end_ms']+10000;n,rr=newentry(old,start,epoch=900)
  obj=m.CompletedOwnerPetAssets(**deepcopy(REF))
  with self.assertRaisesRegex(AssertionError,'New66 owner'):obj.bridge(n,rr,current_start=pair(start),current_fresh=pair(n['bridge_ms']+1))
 def test_strict_nontarget_budget_raw_and_timer(self):
  start=REF['tail_end_ms']+10000
  for change in ('budget','nonvital','raw92','gp','timer','skill'):
   n,rr=newentry(REF['previous'],start,epoch=900)
   if change=='budget':n['world']['pets']['0:1']['budget']=3
   elif change=='nonvital':n['world']['pets']['0:1']['stats'][4]+=1
   elif change=='raw92':
    for r in rr:
     if r['data'].startswith('670001'):
      b=bytearray.fromhex(r['data']);b[93]^=1;r['data']=b.hex();break
   elif change=='gp':n['world']['player']['gold']-=1
   elif change=='timer':next(v for v in n['world']['inventory']['equipment'].values()if v['duration']>0)['duration']-=500
   else:n['world']['skills'][0]['level']+=1
   obj=m.CompletedOwnerPetAssets(**deepcopy(REF))
   with self.subTest(change=change),self.assertRaises(AssertionError):obj.bridge(n,rr,current_start=pair(start),current_fresh=pair(n['bridge_ms']+1))
 def test_natural_same_entry_and_tail_no_debit_or_send(self):
  obj,f,r,q,_=scenario();n=deepcopy(f);n['bridge_ms']+=10
  body=struct.pack('<BBBH',0xbd,3,11,878);row=dict(epoch=900,received_ms=n['bridge_ms']-1,data=body.hex());rr=r+[row]
  n['world']['player']['stats'][11]=878;n['packet_counts']['zone:receive:189']=n['packet_counts'].get('zone:receive:189',0)+1
  obj.observe(n,rr,requests=q)
  self.assertFalse(obj.tail_proof(n,rr,end_ms=n['bridge_ms']+1)['complete_public_snapshot_after_tail'])
  for bad in (dict(n['packet_counts'],**{'zone:send:152':1}),dict(n['packet_counts'],**{'zone:send:None':True})):
   x=deepcopy(n);x['packet_counts']=bad
   with self.assertRaises(AssertionError):obj.observe(x,rr,requests=q)
  x=deepcopy(n);x['world']['skill_operation']['effect_observed']=True
  with self.assertRaises(AssertionError):obj.observe(x,rr,requests=q)
 def test_future_missing_auth_badclock_and_extra_resync_refused(self):
  obj,f,r,q,_=scenario()
  with self.assertRaises(AssertionError):obj.observe(f,r,requests=[])
  with self.assertRaises(AssertionError):obj.observe(f,r,requests=q+[dict(path='/api/skill/owner-pet-positive',body={},http_status=200)])
  start=f['bridge_ms']+1000;n,rr=newentry(f,start,epoch=901,wall_decrement=1)
  bad=pair(n['bridge_ms']+1);bad['monotonic_ms']+=5000
  with self.assertRaises(AssertionError):obj.recover(n,rr,old_rows=r,old_end=pair(start),current_start=pair(start),current_fresh=bad,requests=q+[dict(path='/api/resync',body={'epoch':900},http_status=200)])

if __name__=='__main__':unittest.main(verbosity=2)
