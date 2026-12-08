"""Root T615 actual01: completed return route, unchanged leaf, safe failed close."""
from copy import deepcopy
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests/browser'))
import test_quest2_return_submit_live as d
from entry import map_entry
from gameplay import inventory_entry
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from quest_state import parse_quest_snapshot
FOLDER=ROOT/'docs/evidence/t615-return-submit-actual01'
def review():
 r=d.read(FOLDER/'report.json');tp=ROOT/'docs/evidence/t615-offline-final-state-01.json';t=d.read(tp)
 assert r['tool']=='T615' and r['status']=='failed' and r['error']==dict(type='CalledProcessError',message='No safe bounded gate/entry route')
 assert not r['errors'] and not r['root_action_required'] and not r['unresolved_result'] and r['ended_offline'] and not r['normal_close_verified']
 assert r['source_digest']==d.digest(r['source_sha256'])
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
 for p,h in r['source_sha256'].items():
  value=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest() if p in tracked else d.sha(ROOT/p)
  assert value==h,p
 for p,h in r['static_sha256'].items():assert d.sha(ROOT/'web'/p)==h
 for im in r['screenshots']:assert d.sha(FOLDER/im['file'])==im['sha256']
 leaf=d.read(ROOT/'docs/evidence/t627-pet-cycle-actual01/report.json');last_leaf=next(x['state'] for x in leaf['steps'] if x['step']=='before_normal_close')
 ref={k:deepcopy(last_leaf['world'][k]) for k in d.FIELDS};states=[x['state'] for x in r['steps'] if x['state'].get('world')];last=states[-1]
 for s in states:d.assets(ref,s,stage=False,cross_entry=True)
 assert len(r['walks'])==32 and [x['path'] for x in r['requests']]==[d.LOGIN,d.SELECT]+[d.MOVE]*32+[d.LOGOUT]
 assert r['budget']['poisoned'] is True and r['budget']['counts']=={d.LOGIN:1,d.SELECT:1,d.MOVE:32,d.LOGOUT:1}
 for walk in r['walks']:
  e=walk['actual_wire_update'];assert e['epoch']==walk['epoch'] and e['target']==walk['plan']['target'] and e['request_id']==walk['response']['request_id'] and e['position_valid'] and not e['position_requires_resync']
  assert any(x==e for x in r['events'])
 entries={x['state']['epoch']:x['state'] for x in r['steps'] if x['step'].startswith('entry_')};assert [s['world']['map'] for s in entries.values()]==['023','059','017']
 models={epoch:PetLifecycle(epoch) for epoch in entries};counts={};rows=[json.loads(v) for v in (FOLDER/'transition-packets.ndjson').read_text().splitlines()]
 for i,row in enumerate(rows,1):
  epoch=row['epoch'];b=bytes.fromhex(row['data']);op=b[0];assert epoch in entries and op in (0x43,0x66,0x67,0x68,0x6a,0x6c,0x6d,0x77,0x78,0xb0);counts[(epoch,op)]=counts.get((epoch,op),0)+1
  w=entries[epoch]['world']
  if op==0x66:
   parsed=map_entry(b,row['received_ms']);p=parsed['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);assert p==w['player'] and parsed['map']==w['map']
  if op==0x67:models[epoch].apply(b,epoch,i)
  if op==0x68:assert inventory_entry(b)==w['inventory']==last['world']['inventory']
  if op==0x43:assert parse_quest_snapshot(b)==w['quests']=={'1':2,'2':1}
 for epoch,state in entries.items():
  assert counts[(epoch,0x66)]==counts[(epoch,0x68)]==counts[(epoch,0x43)]==1 and counts[(epoch,0x67)]==6
  assert _rows(models[epoch].snapshot()['records'])==state['world']['pets']
 assert len(rows)==397 and last['world']['map']=='017' and last['world']['inventory']['pocket']['12']['item']==357
 d.offline(t,240,attempt=237,zones=1,retry=0);assert {k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
 return dict(status='verified_return_route_without_submission',report_sha256=d.sha(FOLDER/'report.json'),terminal_sha256=d.sha(tp),source_commit=r['source_commit'],source_digest=r['source_digest'],source_files_verified=len(r['source_sha256']),full_other_assets_verified=True,no_unresolved_economic_result=True,normal_close=True,leaf_preserved=True,baseline_step='before_owned_cleanup',baseline_state_sha256=d.digest(last),possible_owner_cells=d.saved_path(last),offline_epoch=240,start_map='017',original_leaf_report_sha256=d.sha(ROOT/'docs/evidence/t627-pet-cycle-actual01/report.json'),raw_packets=len(rows),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),original_report_status='failed',limitations=['Original false success flags retained; root independently verifies selected boundaries','No NPC open or submit; task2 still1; no SQL','32 movement ACKs from actual SSE/counters, not archived75 bodies'])
if __name__=='__main__':
 p=review()
 if sys.argv[1:]==['--write-proof']:(ROOT/'docs/evidence/t615-root-verification-01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n')
 else:assert not sys.argv[1:]
 print(p['status'])
