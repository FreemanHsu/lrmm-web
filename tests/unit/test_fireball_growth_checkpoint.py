"""Actual923 checkpoint replay; any later operation is explicitly synthetic."""
from pathlib import Path
from copy import deepcopy,copy
from types import SimpleNamespace
import sys,unittest,struct
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import fireball_growth_assets as d
import test_fireball_growth_actual_replay as actual
from owner_pet_session import OwnerPetSession,_rows
from pet_summon import PetSummon
from pet_lifecycle import PetLifecycle

def case():return actual.replay('t1647-first-slot2-growth',False)
def checkpoint(c):
 motion=actual.MotionLedger.from_checkpoint(c.motion,c.final,c.rows,c.events)
 return d.GrowthAssets.from_checkpoint(c.assets,c.final,c.rows,c.events,motion_check=motion.check),motion

class Checks(unittest.TestCase):
 def test_real923_factory_keeps_full_inputs_prefix_and_current_assets(self):
  c=case();old=deepcopy((c.final,c.rows,c.events));g,m=checkpoint(c)
  self.assertEqual(old,(c.final,c.rows,c.events));self.assertEqual(g.initial,c.final)
  self.assertEqual((g.prefix,g.events),(c.assets.prefix,c.assets.events))
  self.assertEqual(g.initial['world']['player']['experience'],'65739')
  self.assertEqual(g.initial['world']['pets']['1:1']['experience'],'73569')
  self.assertFalse(g.entry['new_entry_verified']);self.assertTrue(g.entry['complete']['full_assets_verified'])
  self.assertEqual(g.base_writes,d.command_writes(c.final));self.assertEqual(g._checkpoint_start_ms,c.initial['bridge_ms'])
  self.assertEqual(sum(r['data'].startswith('66')for r in g.prefix),1)
  g.initial['world']['pets']['1:1']['level']=99
  self.assertEqual(c.final['world']['pets']['1:1']['level'],20)
 def test_unrecalled_rejects(self):
  c=case();c.assets.recall=None
  with self.assertRaises(AssertionError):checkpoint(c)
 def test_missing_settlement_rejects(self):
  c=case();c.assets.settled=False
  with self.assertRaises(AssertionError):checkpoint(c)
 def test_changed_hp_rejects(self):
  c=case();c.final['world']['player']['hp']-=1;c.final['world']['player']['stats'][10]-=1
  with self.assertRaises(AssertionError):checkpoint(c)
 def test_changed_old_raw_and_event_prefix_reject(self):
  for kind in ('raw','event'):
   c=case()
   if kind=='raw':c.rows[0]['data']=c.rows[0]['data'][:-2]+'ff'
   else:c.events[0]['type']='changed'
   with self.subTest(kind=kind),self.assertRaises(AssertionError):checkpoint(c)
 def test_changed_epoch_timer_and_packet_count_reject(self):
  for kind in ('epoch','timer','count'):
   c=case()
   if kind=='epoch':c.final['epoch']+=1
   elif kind=='timer':c.final['world']['inventory']['pocket']['0']['duration']-=1
   else:c.final['packet_counts']['zone:receive:188']+=1
   with self.subTest(kind=kind),self.assertRaises(AssertionError):checkpoint(c)
 def test_no_600second_reset_or_unknown_business(self):
  c=case();g,m=checkpoint(c);bad=deepcopy(c.final);bad['bridge_ms']=c.initial['bridge_ms']+600000
  with self.assertRaises(AssertionError):g.check('before_summon',bad,bad,None,c.rows,c.events)
  bad=deepcopy(c.final);bad['packet_counts']['zone:send:152']=1
  with self.assertRaises(AssertionError):g.check('before_summon',bad,bad,None,c.rows,c.events)
 def test_partial_pet_hp_or_mp_cannot_checkpoint(self):
  for index in (10,11):
   c=case();p=c.final['world']['pets']['1:1'];p['stats'][index]-=1
   if index==10:p['hp']-=1
   with self.subTest(index=index),self.assertRaises(AssertionError):checkpoint(c)
 def test_original_constructor_does_not_admit_level21_without_checkpoint(self):
  c=case();fresh=deepcopy(c.initial);fresh['world']['player']['level']=21;fresh['world']['skill_points']=4
  def no_entry(*args):raise RuntimeError('Should reject original scope before entry callback')
  with self.assertRaises(AssertionError):
   d.GrowthAssets(fresh,c.rows,c.events,entry_check=no_entry,motion_check=c.motion.check)
 def test_explicit_synthetic_next_summon_real_lifecycle_and_motion(self):
  c=case();g,m=checkpoint(c);before=deepcopy(c.final);s=deepcopy(before)
  # Branch only after the accepted snapshot; real later close-tail is not replayed
  # as a new snapshot. No actual second summon occurred in923.
  rows=deepcopy(g.prefix);events=deepcopy(g.events)
  body=dict(epoch=s['epoch'],active_slot=0,pocket_slot=1,expected_source=deepcopy(s['world']['pets']['1:1']),expected_target=None,request_id='synthetic-next-summon')
  g.check('before_summon',before,before,body,rows,events)
  g.prewrite('summon',before,body,rows,events)
  life=d.preparation_lifecycle(before,rows);tracker=PetSummon(body['request_id'],1,0,life)
  pending=dict(tracker.public(),status='pending')
  m.register('summon',before,body,pending,http_status=200)
  s['packet_counts']['zone:send:141']+=1
  for index,op in enumerate((0x8f,0xbc)):
   t=before['bridge_ms']+10+index
   raw=b'\x8f\x01\x00'if op==0x8f else b'\xbc\x00'+struct.pack('<14H',*s['world']['pets']['0:0']['stats'])+bytes([s['world']['pets']['0:0']['synergy']])
   rows.append(dict(epoch=s['epoch'],received_ms=t,data=raw.hex()))
   key='zone:receive:'+str(op);s['packet_counts'][key]=s['packet_counts'].get(key,0)+1
   prior=copy(life);sequence=max(e.get('sequence',0)for e in events if e['type']=='owner_pets')+1;life.apply(raw,s['epoch'],sequence)
   status=tracker.observe(raw,prior,life,s['epoch'],sequence);snap=life.snapshot()
   added=[]
   if op==0x8f:
    host=SimpleNamespace(latest={0:deepcopy(s['latest'][0])},pending=None,world=before['world'],motion_proof=True,motion_attack_tainted=False)
    seed=OwnerPetSession._owner_pet_seed(host,1,snap['records']['0:0'],t,False)
    s['latest'].append(seed);added=[deepcopy(seed)]
   s['world']['pets']=_rows(snap['records']);s['world']['pet_roster_revision']=snap['revision']
   event=dict(type='owner_pets',id=events[-1]['id']+1,epoch=s['epoch'],bridge_ms=t,received_ms=t,opcode=op,sequence=sequence,revision=snap['revision'],pets=deepcopy(s['world']['pets']),actors_added=added,actors_removed=[],pending_cancelled_slots=[])
   events.append(event);s['last_event_id']=event['id'];s['bridge_ms']=t+.5
  s['world']['pet_operation']=dict(tracker.public(),status=status)
  proof=g.check('summon',before,s,body,rows,events)
  self.assertTrue(proof['full_assets_verified']);self.assertTrue(proof['motion']['full_motion_verified'])
  self.assertEqual(s['world']['pets']['0:0']['experience'],'73569')
  self.assertEqual(s['packet_counts']['zone:send:141'],2)

if __name__=='__main__':unittest.main(verbosity=2)
