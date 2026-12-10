"""Actual final898 party72 evidence; every future entry is explicitly synthetic."""
from pathlib import Path
from copy import deepcopy
import importlib.util,json,sys,unittest,gzip
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway'),str(ROOT/'tests/unit')]

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod);return mod
import completed_owner_pet_assets as m
old=load('t1540_old_tests','tests/unit/test_completed_member_move_reentry.py')
new=load('t1576_entry_fixture','tests/unit/test_completed_member_move_reentry.py')
D=ROOT/'docs/evidence/t1571-party-route-partial01'
def evidence(name):return gzip.decompress((D/('var__t1571-exit01__'+name+'.gz')).read_bytes()).decode()
REPORT=json.loads(evidence('report.json'))
ROWS=[json.loads(l)for l in evidence('packets.ndjson').splitlines()]
EVENTS=json.loads(evidence('movement-events.json'))
STATES={x['step']:x['state']for x in REPORT['steps']}
BEFORE=REPORT['dispatch_candidates'][-1]['before'];AFTER=STATES['normal_move_057_5'];LAST=STATES['root_failed_current']
REQUEST=REPORT['requests'][-2]
PARTY=dict(kind='party72',before=BEFORE,after=AFTER,request=REQUEST,
           events=[e for e in EVENTS if e['type']in('request','wire_update')and BEFORE['last_event_id']<e['id']<=AFTER['last_event_id']])
new.REPORT=REPORT;new.ROWS=ROWS;new.FRESH=STATES['fresh_entry']
D895=ROOT/'docs/evidence/t1542-completed-position-actual01'
PRIOR=json.loads(gzip.decompress((D895/'artifacts/var__t1542-completed01__report.json.gz').read_bytes()))
RECEIPT=next(x['state']['world']['skill_operation']for x in PRIOR['steps']if x['step']=='completed_before_close')

def kwargs():return dict(previous=deepcopy(LAST),previous_rows=deepcopy(ROWS),tail_end_ms=REPORT['clock_end']['monotonic_ms'],
 previous_interval=dict(start=REPORT['clock_start']['utc'],end=REPORT['clock_end']['utc'],source='actual898'),receipt=deepcopy(RECEIPT),owner_party_move=deepcopy(PARTY))
def future(target=(133,97)):
 return new.entry(LAST,target=list(target),epoch=9000)
def bridge(kw=None,entry=None):
 kw=kwargs()if kw is None else kw;entry=future()if entry is None else entry
 obj=m.CompletedOwnerPetAssets(**kw);fresh,rows,start,end=entry
 return obj.bridge(fresh,rows,current_start=start,current_fresh=end)

class PartyChecks(unittest.TestCase):
 def test_actual_last72_without_fabricated_local_or_reply(self):
  saved=deepcopy((LAST,ROWS,PARTY))
  value=m._owner_party_move(LAST,ROWS,PARTY,tail_end_ms=REPORT['clock_end']['monotonic_ms'])
  self.assertEqual(value['target'],[133,97]);self.assertEqual(value['actual_reported_start'],[125,100]);self.assertEqual(value['old_cached_cell'],[93,106])
  self.assertFalse(value['local_completion_verified']);self.assertFalse(value['server_arrival_verified']);self.assertEqual((LAST,ROWS,PARTY),saved)
 def test_complete_bridge_synthetic66_only_target_and_inputs_unchanged(self):
  kw=kwargs();entry=future();saved=deepcopy((kw,entry));p=bridge(kw,entry)
  self.assertTrue(p['owner_position_reentry_verified']);self.assertEqual(p['owner_position_reentry']['kind'],'party72');self.assertFalse(p['persistence_verified']);self.assertEqual((kw,entry),saved)
 def test_defaults_and_mutually_exclusive_families(self):
  kw=kwargs();kw.pop('owner_party_move')
  with self.assertRaisesRegex(AssertionError,'New66 owner'):bridge(kw)
  kw=kwargs();kw['owner_move']=deepcopy(old.OWNER_MOVE)
  with self.assertRaisesRegex(AssertionError,'one optional'):m.CompletedOwnerPetAssets(**kw)
  kw=kwargs();kw['owner_party_move']={'proof':{}}
  with self.assertRaisesRegex(AssertionError,'Exact optional party72'):bridge(kw)
 def test_wrong_raw_request_identity_and_missing_sse(self):
  for kind in('body','rawtarget','generation','source','wire','counter','http','local'):
   with self.subTest(kind=kind):
    kw=kwargs();v=kw['owner_party_move']
    if kind=='body':v['request']['body']['actors'][0]['target'][0]-=1
    elif kind=='rawtarget':
     r=next(r for r in kw['previous_rows']if r['data'][:2]=='75'and r['received_ms']>v['before']['bridge_ms']);b=bytearray.fromhex(r['data']);b[3]-=1;r['data']=b.hex()
    elif kind=='generation':v['request']['body']['actors'][1]['generation']+=1
    elif kind=='source':v['events'][0]['source']='selected_members'
    elif kind=='wire':v['events'].pop()
    elif kind=='counter':v['after']['packet_counts']['zone:receive:118']-=1
    elif kind=='http':v['request']['http_status']=409
    else:v['local_projection']=[]
    with self.assertRaises((AssertionError,ValueError)):bridge(kw)
 def test_no_later_motion_reservation_command_or_tail_motion(self):
  for kind in('latest','reservation','command','tail'):
   with self.subTest(kind=kind):
    kw=kwargs()
    if kind=='latest':kw['previous']['latest'][0]['target'][0]+=1
    elif kind=='reservation':kw['previous']['world']['owner_motion_eligibility']['generation']+=1
    elif kind=='command':kw['previous']['packet_counts']['zone:send:114']+=1
    else:
     r=next(r for r in reversed(kw['previous_rows'])if r['data'][:2]=='75');kw['previous_rows'].append(dict(r,received_ms=kw['previous']['bridge_ms']+0.1))
    with self.assertRaises(AssertionError):bridge(kw)
 def test_wrong_fresh66_or_unrelated_assets_not_masked(self):
  for kind in('oldcell','target','mp','gold','pet','timer'):
   with self.subTest(kind=kind):
    entry=future(target=(93,106)if kind=='oldcell'else(132,97)if kind=='target'else(133,97));fresh=entry[0]
    if kind=='mp':fresh['world']['player']['stats'][11]-=1
    elif kind=='gold':fresh['world']['player']['gold']-=1
    elif kind=='pet':fresh['world']['pets']['1:1']['stats'][0]+=1
    elif kind=='timer':next(v for vs in fresh['world']['inventory'].values()for v in vs.values()if v['duration']>0)['duration']=1
    with self.assertRaises(AssertionError):bridge(entry=entry)
if __name__=='__main__':unittest.main()
