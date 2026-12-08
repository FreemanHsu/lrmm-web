"""Root review of T625 actual01: current leaf absent, no business writes."""
from copy import deepcopy
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests/browser'))
import test_leaf_pickup_continuation_live as d
from entry import map_entry
from gameplay import inventory_entry
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from quest_state import parse_quest_snapshot
FOLDER=ROOT/'docs/evidence/t625-leaf-pickup-actual01'
def review():
 r=d.read(FOLDER/'report.json');tp=ROOT/'docs/evidence/t625-offline-final-state-01.json';t=d.read(tp)
 assert r['tool']=='T625' and r['status']=='partial' and r['stop_reason']=='observed_leaf_not_current_or_mismatched'
 assert not r['errors'] and not r['pickups'] and not r['root_action_required'] and not r['collection_confirmed']
 assert all(r[k] for k in ('actual_game_server','real_browser','ended_offline','normal_close_verified','source_hashes_stable','protected_assets_verified')) and not r['synthetic_events']
 assert [x['path'] for x in r['requests']]==[d.LOGIN,d.SELECT,d.LOGOUT] and not r['budget']['poisoned']
 assert r['budget']['counts']=={d.LOGIN:1,d.SELECT:1,d.LOGOUT:1}
 assert r['source_digest']==d.digest(r['source_sha256'])
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
 for p,h in r['source_sha256'].items():
  got=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest() if p in tracked else d.sha(ROOT/p)
  assert got==h,p
 for p,h in r['static_sha256'].items():assert d.sha(ROOT/'web'/p)==h
 for im in r['screenshots']:assert d.sha(FOLDER/im['file'])==im['sha256']
 old=d.read(ROOT/'docs/evidence/t618-pet-leaf-actual02/report.json');before=next(x['state'] for x in old['steps'] if x['step']=='before_normal_close')
 states=[x['state'] for x in r['steps'] if x['state'].get('world')];last=states[-1]
 assert len(states)==2 and all(s['epoch']==232 and s['world']['drops']=={} for s in states)
 for s in states:d.q.recovered_assets(before,s,before['world']['inventory']['pocket'])
 rows=[json.loads(v) for v in (FOLDER/'transition-packets.ndjson').read_text().splitlines()];pets=PetLifecycle(232);counts={}
 for i,row in enumerate(rows,1):
  assert row['epoch']==232;b=bytes.fromhex(row['data']);op=b[0];counts[op]=counts.get(op,0)+1
  assert op in (0x43,0x66,0x67,0x68,0x6a,0x6c,0x6d,0x6e,0x77,0x78)
  if op==0x66:
   p=map_entry(b,row['received_ms'])['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);assert p==last['world']['player']
  if op==0x67:pets.apply(b,232,i)
  if op==0x68:assert inventory_entry(b)==last['world']['inventory']
  if op==0x43:assert parse_quest_snapshot(b)==last['world']['quests']
 assert _rows(pets.snapshot()['records'])==last['world']['pets']
 assert counts[0x66]==counts[0x68]==counts[0x43]==1 and counts[0x67]==6 and len(rows)==33
 d.q.offline(t,233,attempt=232,zones=1,retry=1)
 assert {k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
 return dict(status='verified_current_leaf_absent_no_business_writes',report_sha256=d.sha(FOLDER/'report.json'),terminal_sha256=d.sha(tp),source_commit=r['source_commit'],source_digest=r['source_digest'],source_files_verified=len(r['source_sha256']),full_other_assets_verified=True,no_unresolved_economic_result=True,normal_close=True,baseline_step='before_normal_close',baseline_state_sha256=d.digest(last),possible_owner_cells=d.q.saved_path(last),offline_epoch=233,raw_packets=len(rows),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),collection_confirmed=False,limitations=['No current70 for prior leaf; disappearance cause not established','No move, attack, pickup, recovery or new SQL in this attempt','Pocket pet level17/XP33969/HP59 retained; owner XP unexposed in66'])
if __name__=='__main__':
 proof=review()
 if sys.argv[1:]==['--write-proof']:(ROOT/'docs/evidence/t625-root-verification-01.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
 else:assert not sys.argv[1:]
 print(proof['status'])
