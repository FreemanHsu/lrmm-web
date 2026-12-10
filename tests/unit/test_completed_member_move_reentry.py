"""Actual893 movement and891 bridge; future entries below are explicitly synthetic."""
from pathlib import Path
from copy import deepcopy
from datetime import datetime,timedelta
import gzip,json,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import completed_owner_pet_assets as m
from skill_effects import apply_skill_effect_snapshot,reset_skill_effect_state

def read(path):
 b=(ROOT/path).read_bytes();return json.loads(gzip.decompress(b)if path.endswith('.gz')else b)
D='docs/evidence/t1530-marquee-actual02/'
REPORT=read(D+'report.json.gz')
ROWS=[json.loads(l)for l in gzip.decompress((ROOT/(D+'packets.ndjson.gz')).read_bytes()).splitlines()]
STATES={x['step']:x['state']for x in REPORT['steps']}
LAST=STATES['before_normal_close'];FRESH=STATES['fresh_entry']
OWNER_MOVE=dict(proof=REPORT['movement_proof'],local_completion=REPORT['movement']['local_completion'],local_projection=REPORT['movement']['local_projection'])

def clock(ms):
 c=REPORT['clock_start'];return dict(utc=(datetime.fromisoformat(c['utc'])+timedelta(milliseconds=ms-c['monotonic_ms'])).isoformat(),monotonic_ms=ms)
def kwargs(owner_move=True):
 value=dict(previous=deepcopy(LAST),previous_rows=deepcopy(ROWS),tail_end_ms=REPORT['clock_end']['monotonic_ms'],previous_interval=dict(start=REPORT['clock_start']['utc'],end=REPORT['clock_end']['utc'],source='actual893'),receipt=deepcopy(LAST['world']['skill_operation']))
 if owner_move:value['owner_move']=deepcopy(OWNER_MOVE)
 return value
def entry(old,*,epoch=9000,target=None,start=None):
 """New66/67/68 bytes are synthetic; all other baseline bytes are historical."""
 start=REPORT['clock_end']['monotonic_ms']+10000 if start is None else start
 target=deepcopy(OWNER_MOVE['proof']['body']['actors'][0]['target']if target is None else target)
 n=deepcopy(old);n.update(epoch=epoch,entry_generation=old['entry_generation']+1,retry=old['retry']+1,bridge_ms=start+2000)
 n['world']['player']['cell']=target;n['world']['skill_operation']=None if old['world']['skill_operation'] is None else dict(old['world']['skill_operation'],prior_session=True)
 rawpets=[]
 for p in old['world']['pets'].values():
  b=bytearray(m.g.origin_bytes(p));struct.pack_into('<14H',b,62,*p['stats'])
  for i,d in enumerate(p['equipment_durations']):struct.pack_into('<I',b,104+6*i,d)
  rawpets.append(bytes(b'\x67'+b))
 it=iter(rawpets);rr=[];started=False
 for q in m.prefix(FRESH,ROWS):
  b=bytes.fromhex(q['data'])
  if b[0]==0x66:
   started=True;b=bytearray(b);b[23:25]=bytes(target);struct.pack_into('<14H',b,58,*old['world']['player']['stats']);b=bytes(b)
  elif b[0]==0x67:b=next(it)
  elif started and b[0]in(0xbc,0xbd):continue
  t=start+500+len(rr)*2
  if b[0]==0x46 and rr[-1]['data'].startswith('46'):t=rr[-1]['received_ms']
  rr.append(dict(q,epoch=epoch,received_ms=t,data=b.hex()))
 life=m.PetLifecycle(epoch);i=next(i for i,q in enumerate(rr)if q['data'].startswith('66'))
 for q in m.g.preparation_frames(rr[i+1:],epoch,n['world']['player']['entity_id']):life.apply(bytes.fromhex(q['data']),epoch,(life.snapshot()['last_sequence']or 0)+1)
 n['world']['pets']=m.g._rows(life.snapshot()['records']);n['world']['pet_roster_revision']=life.snapshot()['revision']
 n['world']['skill_effects']=apply_skill_effect_snapshot(reset_skill_effect_state(epoch,n['world']['player']['entity_id']),b'\x00',epoch=epoch,entity=n['world']['player']['entity_id']).public()
 n['latest']=deepcopy(FRESH['latest'])
 for v in n['latest']:v['cell']=deepcopy(target);v['target']=deepcopy(target)
 n['world']['owner_motion_eligibility']=dict(FRESH['world']['owner_motion_eligibility'],epoch=epoch,entry_generation=n['entry_generation'])
 n['packet_counts']={'zone:send:100':1,'zone:send:105':1}
 for q in rr:
  k='zone:receive:'+str(int(q['data'][:2],16));n['packet_counts'][k]=n['packet_counts'].get(k,0)+1
 return n,rr,clock(start),clock(n['bridge_ms']+1)
def bridge(kw=None,new=None):
 obj=m.CompletedOwnerPetAssets(**(kwargs()if kw is None else kw));f,rr,start,now=entry(LAST)if new is None else new
 result=obj.bridge(f,rr,current_start=start,current_fresh=now);return obj,f,rr,start,now,result

def auth(epoch):return [dict(path='/api/login',body={'select_character':True},http_status=200),dict(path='/api/characters/select',body=dict(epoch=epoch,selection_id=1,slot=0,name='arlen1707'),http_status=200)]

class CompletedMemberMoveTests(unittest.TestCase):
 def test_actual891_to893_default_result_byte_identical(self):
  d='docs/evidence/t1516-owner-pet-shield-completed-recovery/';r=read(d+'report.json');rows=[json.loads(l)for l in (ROOT/(d+'packets.ndjson')).read_bytes().splitlines()];last=next(v['state']for v in r['steps']if v['step']=='completed_before_close')
  obj=m.CompletedOwnerPetAssets(last,rows,tail_end_ms=r['clock_end']['monotonic_ms'],previous_interval=dict(start=r['recovery_close_boundary']['clock']['utc'],end=r['clock_end']['utc'],source='T1516_actual891_observed_old_close_through_normal_close_envelope_not_exact_socket_time'),receipt=last['world']['skill_operation'])
  proof=obj.bridge(FRESH,ROWS,current_start=REPORT['clock_start'],current_fresh=REPORT['fresh_clock'])
  self.assertEqual(json.dumps(proof,sort_keys=True),json.dumps(REPORT['completed_predecessor_mapping'],sort_keys=True));self.assertNotIn('owner_position_reentry_verified',proof)
 def test_actual_movement_synthetic_new66_position_only_and_no_mutation(self):
  kw=kwargs();new=entry(LAST);before=deepcopy((kw,new));obj,f,rr,start,now,result=bridge(kw,new)
  self.assertTrue(result['owner_position_reentry_verified']);self.assertEqual(result['owner_position_reentry']['target'],[93,106]);self.assertFalse(result['persistence_verified']);self.assertFalse(result['vital_rollback_resolved']);self.assertEqual((kw,new),before)
  self.assertEqual(f['world']['player']['stats'],LAST['world']['player']['stats']);self.assertEqual(LAST['world']['player']['cell'],[94,107]);obj.observe(f,rr,requests=auth(f['epoch']))
 def test_none_and_wrong_target_or_mp_cannot_reanchor(self):
  with self.assertRaises(AssertionError):bridge(kwargs(False))
  with self.assertRaises(AssertionError):bridge(new=entry(LAST,target=[94,107]))
  old=deepcopy(LAST);old['world']['player']['stats'][11]-=1
  with self.assertRaisesRegex(AssertionError,'New66 owner'):bridge(new=entry(old))
 def test_exact_owner_move_and_local_fields(self):
  for label,change in [('missing',lambda v:v.pop('local_completion')),('extra',lambda v:v.update(extra=True)),('not_complete',lambda v:v.update(local_completion=False)),('wrong_cell',lambda v:v['local_projection'][0]['cell'].update(x=94)),('moving',lambda v:v['local_projection'][2].update(action=1)),('boolslot',lambda v:v['local_projection'][0].update(slot=False)),('route',lambda v:v['local_projection'][1].update(route=[{}]))]:
   with self.subTest(label=label):
    kw=kwargs();change(kw['owner_move'])
    with self.assertRaises(AssertionError):bridge(kw)
 def test_old_or_changed_proof_and_later_move_refused(self):
  for label in ('epoch','entry','retry','future','latest','eligibility','send','later_raw','missing_ack','wrong_body'):
   with self.subTest(label=label):
    kw=kwargs();pr=kw['owner_move']['proof']
    if label in ('epoch','entry','retry'):kw['previous'][{'epoch':'epoch','entry':'entry_generation','retry':'retry'}[label]]+=1
    elif label=='future':kw['previous']['bridge_ms']=pr['after']['bridge_ms']-1
    elif label=='latest':kw['previous']['latest'][0]['target'][0]+=1
    elif label=='eligibility':kw['previous']['world']['owner_motion_eligibility']['generation']+=1
    elif label=='send':kw['previous']['packet_counts']['zone:send:115']+=1
    elif label=='later_raw':kw['previous_rows'].append(dict(pr['raw'][0],received_ms=kw['previous']['bridge_ms']-1))
    elif label=='missing_ack':kw['previous_rows']=[q for q in kw['previous_rows']if q!=pr['raw'][0]]
    else:pr['body']['actors'][0]['target'][0]+=1
    with self.assertRaises(AssertionError):bridge(kw)
 def test_profile_pairs_are_closed(self):
  for skill,level in [(True,7),(2,True),(7,7),(2,5),(9,1)]:
   kw=kwargs();kw['receipt'].update(skill=skill,level=level)
   with self.subTest(skill=skill,level=level),self.assertRaises(AssertionError):m.CompletedOwnerPetAssets(**kw)
  for skill,level in [(2,7),(7,5)]:
   kw=kwargs();kw['receipt'].update(skill=skill,level=level);obj=m.CompletedOwnerPetAssets(**kw);self.assertEqual(obj.profile['skill'],skill)
 def test_recovery_does_not_reuse_movement_exception(self):
  obj,f,rr,start,now,result=bridge();q=auth(f['epoch']);obj.observe(f,rr,requests=q)
  nextentry=entry(f,epoch=9001,start=f['bridge_ms']+1000,target=[94,107]);n,nr,ns,nn=nextentry
  with self.assertRaisesRegex(AssertionError,'New66 owner'):obj.recover(n,nr,old_rows=rr,old_end=ns,current_start=ns,current_fresh=nn,requests=q+[dict(path='/api/resync',body={'epoch':f['epoch']},http_status=200)])
  n,nr,ns,nn=entry(f,epoch=9001,start=f['bridge_ms']+1000,target=[93,106]);proof=obj.recover(n,nr,old_rows=rr,old_end=ns,current_start=ns,current_fresh=nn,requests=q+[dict(path='/api/resync',body={'epoch':f['epoch']},http_status=200)])
  self.assertNotIn('owner_position_reentry_verified',proof);self.assertFalse(proof['persistence_verified'])
 def test_unrelated_asset_and_original_row_tampering_refused(self):
  for field in ('gp','pet','inventory','skills','44'):
   f,rr,start,now=entry(LAST)
   if field=='gp':f['world']['player']['gold']-=1
   elif field=='pet':f['world']['pets']['1:1']['stats'][0]+=1
   elif field=='inventory':next(iter(f['world']['inventory']['pocket'].values()))['count']+=1
   elif field=='skills':f['world']['skills'][0]['level']+=1
   else:f['world']['initial_sections']['0x44']['payload_hex']='00'
   with self.subTest(field=field),self.assertRaises(AssertionError):bridge(new=(f,rr,start,now))

if __name__=='__main__':unittest.main()
