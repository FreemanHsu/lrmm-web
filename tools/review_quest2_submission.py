"""Root actual T61502 submission; original metadata-check failure stays failed."""
from copy import deepcopy
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests/browser'))
import test_quest2_return_submit_live as d
from entry import map_entry
from gameplay import inventory_entry,inventory_delta
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from quest_state import parse_quest_snapshot,parse_quest_update
from quest_consumption import ConsumptionQuestIntent
from npc import npc_dialog
FOLDER=ROOT/'docs/evidence/t615-return-submit-actual02'
def review():
 r=d.read(FOLDER/'report.json');tp=ROOT/'docs/evidence/t615-offline-final-state-02.json';t=d.read(tp)
 assert r['tool']=='T615' and r['status']=='failed' and r['error']==dict(type='AssertionError',message='Actual unique42/85/A7 packet metadata required') and not r['errors']
 assert r['source_digest']==d.digest(r['source_sha256']) and r['source_commit']=='a0574a1'+subprocess.check_output(['git','rev-parse','a0574a1'],cwd=ROOT,text=True).strip()[7:]
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
 for p,h in r['source_sha256'].items():
  got=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest() if p in tracked else d.sha(ROOT/p);assert got==h,p
 for p,h in r['static_sha256'].items():assert d.sha(ROOT/'web'/p)==h
 for im in r['screenshots']:assert d.sha(FOLDER/im['file'])==im['sha256']
 s={x['step']:x['state'] for x in r['steps']};before=s['before_submit'];after=s['before_owned_cleanup'];entry=s['entry_241']
 body=next(x['body'] for x in r['requests'] if x['path']==d.ACTION);op=d.receipt(after,body);d.action_events(before,after,op,r['events'])
 ref={k:deepcopy(before['world'][k]) for k in d.FIELDS};d.assets(ref,after,stage='complete')
 assert [x['path'] for x in r['requests']]==[d.LOGIN,d.SELECT,d.MOVE,d.MOVE,d.OPEN,d.ACTION,d.LOGOUT]
 assert len(r['walks'])==2 and r['cancel_zero_POST'] is True
 rows=[json.loads(v) for v in (FOLDER/'transition-packets.ndjson').read_text().splitlines()];pet=PetLifecycle(241);counts={};inv=deepcopy(before['world']['inventory']);model=ConsumptionQuestIntent(body['request_id'],'submit',body['expected'],npc=0,sequence=0);submission=[]
 for i,row in enumerate(rows,1):
  assert row['epoch']==241;b=bytes.fromhex(row['data']);opcode=b[0];counts[opcode]=counts.get(opcode,0)+1
  assert opcode in (0x42,0x43,0x66,0x67,0x68,0x6a,0x77,0x85,0xa7)
  if opcode==0x66:
   p=map_entry(b,row['received_ms'])['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);assert p==entry['world']['player']
  if opcode==0x67:pet.apply(b,241,i)
  if opcode==0x68:assert inventory_entry(b)==before['world']['inventory']
  if opcode==0x43:assert parse_quest_snapshot(b)=={'1':2,'2':1}
  if opcode==0x85:
   slot,item=inventory_delta(b);assert slot==12 and item is None;inv['pocket'].pop('12')
  if opcode==0x42:assert parse_quest_update(b)==dict(quest=2,state=2)
  if opcode in (0x42,0x85) or opcode==0xa7 and npc_dialog(b)==op['observed']['dialog']:
   model.observe(b,sequence=i,inventory=inv);submission.append(dict(line=i,opcode=opcode,received_ms=row['received_ms']))
 assert len(rows)==15 and counts[0x42]==counts[0x85]==1 and counts[0xa7]==2 and len(submission)==3
 actual=model.public();assert actual['status']=='confirmed' and all(op[k]==v for k,v in actual.items()) and model.inventory()==after['world']['inventory']
 assert _rows(pet.snapshot()['records'])==before['world']['pets']==after['world']['pets'] and after['world']['player']['gold']==1719915
 d.offline(t,242,attempt=241,zones=1,retry=0);assert {k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
 return dict(status='verified_submission_despite_diagnostic_metadata_failure',report_sha256=d.sha(FOLDER/'report.json'),terminal_sha256=d.sha(tp),source_commit=r['source_commit'],source_digest=r['source_digest'],source_files_verified=len(r['source_sha256']),full_other_assets_verified=True,no_unresolved_economic_result=True,normal_close=True,quest2_completion_confirmed=True,baseline_step='before_owned_cleanup',baseline_state_sha256=d.digest(after),submit_before_step='before_submit',submit_after_step='before_owned_cleanup',submit_request_id=body['request_id'],submit_receipt_sha256=d.digest(op),possible_owner_cells=d.saved_path(after),offline_epoch=242,raw_packets=len(rows),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),submission_raw_order=submission,original_report_status='failed',limitations=['Original unresolved/failed flags retained; independent original packets prove economic completion','No same-session refresh, post-submit recovery or SQL yet; never resubmit','Actual protocol metadata intentionally omits42/85; typed SSE and counters plus raw packets are present'])
if __name__=='__main__':
 p=review()
 if sys.argv[1:]==['--write-proof']:(ROOT/'docs/evidence/t615-root-verification-02.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n')
 else:assert not sys.argv[1:]
 print(p['status'])
