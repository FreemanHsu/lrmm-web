"""Real907 predecessor plus explicitly synthetic fresh/recovery packet fixtures."""
import sys,json,unittest,importlib.util,struct,gzip
from pathlib import Path
from copy import deepcopy
R=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway'),str(R/'tests/unit')]
import completed_owner_pet_assets as m
from owner_attack_predecessor import attack_predecessor
from owner_attack_timeline import EVENTS

def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);mod=importlib.util.module_from_spec(s);s.loader.exec_module(mod);return mod
old=load('t1602_old','tests/unit/test_completed_member_move_reentry.py')
build=load('t1602_builder','tests/unit/test_completed_member_move_reentry.py')
party=load('t1602_party','tests/unit/test_completed_party_move_reentry.py')
D=R/'docs/evidence/t1593-ordinary-pair-partial'
def original(name):return gzip.decompress((D/('var__t1593-pair01__'+name+'.gz')).read_bytes()).decode()
r=json.loads(original('report.json'));rows=[json.loads(l)for l in original('packets.ndjson').splitlines()]
states={q['step']:q['state']for q in r['steps']};before=states['before_pair'];last=states['root_failed_current']
events=[e for e in json.loads(original('attack-events.json'))if e['type']in EVENTS and before['last_event_id']<e['id']<=last['last_event_id']]
value=dict(before=before,bodies=r['selected_pair']['bodies'],replies=r['pair_outcome']['replies'],events=events,
           proof=attack_predecessor(before,last,r['selected_pair']['bodies'],r['pair_outcome']['replies'],rows,events,end_ms=r['clock_end']['monotonic_ms']))
build.REPORT=r;build.ROWS=rows;build.FRESH=states['fresh_entry']

def kwargs():return dict(previous=deepcopy(last),previous_rows=deepcopy(rows),tail_end_ms=r['clock_end']['monotonic_ms'],previous_interval=dict(start=r['clock_start']['utc'],end=r['clock_end']['utc'],source='original907'),receipt=deepcopy(party.RECEIPT),owner_attack_move=deepcopy(value))
def rebuild(f,rr):
 life=m.PetLifecycle(f['epoch']);i=next(i for i,q in enumerate(rr)if q['data'].startswith('66'))
 for row in m.g.preparation_frames(rr[i+1:],f['epoch'],f['world']['player']['entity_id']):life.apply(bytes.fromhex(row['data']),f['epoch'],(life.snapshot()['last_sequence']or 0)+1)
 f['world']['pets']=m.g._rows(life.snapshot()['records']);f['world']['pet_roster_revision']=life.snapshot()['revision']
 return f,rr

def future(source=None,*,target=(42,198),epoch=9100,start=None):
 source=last if source is None else source
 f,rr,cs,cf=build.entry(source,target=list(target),epoch=epoch,start=start)
 f['world']['combat']={'target':None,'events':[]};f['world']['pickup_pending']=None
 for row in rr:
  b=bytearray.fromhex(row['data'])
  if b[0]==0x66:b[33:41]=int(source['world']['player']['experience']).to_bytes(8,'little')
  elif b[0]==0x67:
   p=source['world']['pets'][str(b[1])+':'+str(b[2])];b[38:46]=int(p['experience']).to_bytes(8,'little')
  row['data']=b.hex()
 rebuild(f,rr)
 return f,rr,cs,cf

def bridge(kw=None,f=None):
 kw=kwargs()if kw is None else kw;f=future()if f is None else f
 obj=m.CompletedOwnerPetAssets(**kw);s,rr,cs,cf=f;return obj,obj.bridge(s,rr,current_start=cs,current_fresh=cf),f

class NewChecks(unittest.TestCase):
 def test_complete_actual907_to_synthetic_fresh_and_inputs_unchanged(self):
  kw=kwargs();f=future();saved=deepcopy((kw,f));obj,p,_=bridge(kw,f)
  self.assertEqual((kw,f),saved);self.assertTrue(p['full_assets_verified']);self.assertEqual(p['owner_position_reentry']['kind'],'automatic_attack75');self.assertEqual(p['owner_position_reentry']['target'],[42,198]);self.assertFalse(p['vital_rollback_resolved']);self.assertFalse(p['all_receive_payloads_captured']);self.assertEqual(p['predecessor_combat_history'],last['world']['combat']);self.assertEqual([x['key']for x in p['pet_experience_origin_mapping']],['0:1','0:2']);self.assertEqual(p['old_tail']['raw'],[rows[-1]])
  obj.observe(f[0],f[1],requests=old.auth(f[0]['epoch']))
 def test_mutual_exclusion_self_reported_and_changed_inputs_reject(self):
  for kind in ('owner','party','empty','proof','missingb6','oldgeneration','tail','history'):
   kw=kwargs()
   if kind=='owner':kw['owner_move']=deepcopy(old.OWNER_MOVE)
   elif kind=='party':kw['owner_party_move']=deepcopy(party.PARTY)
   elif kind=='empty':kw['owner_attack_move']={'verified':True}
   elif kind=='proof':kw['owner_attack_move']['proof']['target']=[43,200]
   elif kind=='missingb6':kw['previous_rows']=[x for x in kw['previous_rows']if not x['data'].startswith('b601')]
   elif kind=='oldgeneration':kw['previous']['world']['pets']['0:1']['generation']+=1
   elif kind=='tail':kw['previous_rows'][-1]['data']='78'+kw['previous_rows'][-1]['data'][2:-2]+'00'
   else:kw['previous']['world']['combat']['events']=[]
   with self.subTest(kind=kind),self.assertRaises((AssertionError,ValueError)):bridge(kw)
 def test_new67_xp_and_unrelated_raw_never_masked(self):
  for kind in ('stale','arbitrary','base','offset92','nonvital','timerincrease'):
   f=future();row=next(x for x in f[1]if x['data'].startswith('670001'));b=bytearray.fromhex(row['data'])
   if kind=='stale':b[38:46]=(int(last['world']['pets']['0:1']['experience'])-300).to_bytes(8,'little')
   elif kind=='arbitrary':b[38]^=1
   elif kind=='base':b[46]^=1
   elif kind=='offset92':b[93]^=1
   elif kind=='nonvital':b[63]^=1
   else:
    row=next(x for x in f[1]if x['data'].startswith('670000'));b=bytearray.fromhex(row['data']);b[105:109]=(int.from_bytes(b[105:109],'little')+1).to_bytes(4,'little')
   row['data']=b.hex();rebuild(f[0],f[1])
   with self.subTest(kind=kind),self.assertRaises(AssertionError):bridge(f=f)
 def test_new66_wrong_position_owner_mp_xp_and_other_assets_reject(self):
  for kind in ('cached','lastC','mp','xp','gp','skill','44'):
   f=future(target=(25,184)if kind=='cached'else(43,200)if kind=='lastC'else(42,198))
   if kind in ('mp','xp','gp'):
    row=next(x for x in f[1]if x['data'].startswith('66'));b=bytearray.fromhex(row['data']);b[80 if kind=='mp' else 33 if kind=='xp' else 27]^=1;row['data']=b.hex()
   elif kind=='skill':f[0]['world']['skills'][0]['level']+=1
   elif kind=='44':f[0]['world']['initial_sections']['0x44']['payload_hex']='00'
   with self.subTest(kind=kind),self.assertRaises(AssertionError):bridge(f=f)
 def test_recover_does_not_reuse_attack_or_xp_exception(self):
  obj,p,f=bridge();s,rr,cs,cf=f;auth=old.auth(s['epoch']);obj.observe(s,rr,requests=auth)
  newer=future(s,epoch=9101,start=s['bridge_ms']+1000);ns,nr,ncs,ncf=newer
  p=obj.recover(ns,nr,old_rows=rr,old_end=ncs,current_start=ncs,current_fresh=ncf,requests=auth+[dict(path='/api/resync',body={'epoch':s['epoch']},http_status=200)])
  self.assertNotIn('owner_position_reentry_verified',p);self.assertNotIn('pet_experience_origin_mapping',p)
 def test_ordinary_default_does_not_adopt_attack(self):
  kw=kwargs();kw.pop('owner_attack_move')
  with self.assertRaises(AssertionError):bridge(kw)

if __name__=='__main__':unittest.main()
