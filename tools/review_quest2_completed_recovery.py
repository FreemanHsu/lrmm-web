"""Root T630: independent completed-task reentry/recovery and SQL eligibility."""
from copy import deepcopy
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests/browser'));sys.path.insert(0,str(ROOT/'tools'))
import test_quest2_completed_recovery_live as d
import quest2_completion_save_model as save_model
from entry import map_entry
from gameplay import inventory_entry
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from quest_state import parse_quest_snapshot
FOLDER=ROOT/'docs/evidence/t630-completed-recovery-actual01'
def review():
 r=d.read(FOLDER/'report.json');tp=ROOT/'docs/evidence/t630-offline-final-state-01.json';t=d.read(tp)
 assert r['tool']=='T630' and r['status']=='passed' and not r['errors'] and not r['root_action_required'] and not r['synthetic_events']
 assert all(r[k] for k in ('actual_game_server','real_browser','ended_offline','normal_close_verified','source_hashes_stable','protected_assets_verified','completion_recovered','same_session_refresh_zero_POST','recovery_verified'))
 assert r['source_digest']==d.digest(r['source_sha256'])
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
 for p,h in r['source_sha256'].items():
  got=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest() if p in tracked else d.sha(ROOT/p);assert got==h,p
 for p,h in r['static_sha256'].items():assert d.sha(ROOT/'web'/p)==h
 for im in r['screenshots']:assert d.sha(FOLDER/im['file'])==im['sha256']
 oldp=ROOT/'docs/evidence/t615-return-submit-actual02/report.json';old=d.read(oldp);proof=d.read(ROOT/'docs/evidence/t615-root-verification-02.json');terminal=d.read(ROOT/'docs/evidence/t615-offline-final-state-02.json')
 ref,cells,history=d.completion_reference(old,terminal,proof,report_sha=d.sha(oldp),terminal_sha=d.sha(ROOT/'docs/evidence/t615-offline-final-state-02.json'),source_commit=old['source_commit'])
 assert r['historical_submission']==history and 'submit' not in r and 'submit_receipt' not in r
 states=[x['state'] for x in r['steps'] if x['state'].get('world')];entries={x['state']['epoch']:x['state'] for x in r['steps'] if x['step'].startswith('entry_')};last=states[-1]
 assert set(entries)=={243,245} and entries[243]['world']['player']['cell'] in cells
 for s in states:
  d.current_receipt_absent(s);d.t.assets(ref,s,stage='complete',cross_entry=True)
  assert s['world']['player']==entries[s['epoch']]['world']['player'] and s['world']['pets']==entries[s['epoch']]['world']['pets']
 assert [x['path'] for x in r['requests']]==[d.LOGIN,d.SELECT,d.RESYNC,d.LOGOUT] and not r['walks'] and not r['budget']['poisoned']
 assert r['budget']['counts']=={k:1 for k in (d.LOGIN,d.SELECT,d.RESYNC,d.LOGOUT)}
 models={epoch:PetLifecycle(epoch) for epoch in entries};counts={};rows=[json.loads(v) for v in (FOLDER/'transition-packets.ndjson').read_text().splitlines()]
 for i,row in enumerate(rows,1):
  epoch=row['epoch'];b=bytes.fromhex(row['data']);op=b[0];assert epoch in entries and op in (0x43,0x66,0x67,0x68,0x6a,0x77);counts[(epoch,op)]=counts.get((epoch,op),0)+1
  w=entries[epoch]['world']
  if op==0x66:
   value=map_entry(b,row['received_ms']);p=value['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);assert p==w['player'] and value['map']==w['map']=='017'
  if op==0x67:models[epoch].apply(b,epoch,i)
  if op==0x68:assert inventory_entry(b)==w['inventory']==history['after']['world']['inventory']
  if op==0x43:assert parse_quest_snapshot(b)==w['quests']=={'1':2,'2':2}
 for epoch,s in entries.items():
  assert counts[(epoch,0x66)]==counts[(epoch,0x68)]==counts[(epoch,0x43)]==1 and counts[(epoch,0x67)]==6
  assert _rows(models[epoch].snapshot()['records'])==s['world']['pets']
 assert len(rows)==20 and all(r['recovery'][k] for k in ('fresh66_68_43','new43_preserves_task','current_receipt_absent','no_old_POST_replay'))
 d.t.offline(t,246,attempt=245,zones=1,retry=2)
 assert {k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
 expected=save_model.snapshot(r,246,r['source_commit']);assert expected['submitted_leaf']['quantity']==1 and expected['public_player']['gold']==1719915
 return dict(status='verified_completed_quest_reentry_refresh_recovery',report_sha256=d.sha(FOLDER/'report.json'),terminal_sha256=d.sha(tp),source_commit=r['source_commit'],source_digest=r['source_digest'],source_files_verified=len(r['source_sha256']),save_inspection_authorized=True,complete_final_public_snapshot_verified=True,no_unresolved_economic_result=True,quest2_completion_confirmed=True,submission_report_sha256=history['report_sha256'],submission_source_commit=history['source_commit'],full_other_assets_verified=True,normal_close=True,current_receipt_absent=True,offline_epoch=246,raw_packets=len(rows),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),final_position=last['world']['player']['cell'],final_gold=1719915,limitations=['Historical submission remains separate; new snapshots are not old ACKs','Fixed selected SQL still pending; no full-save/atomic durability claim'])
if __name__=='__main__':
 p=review()
 if sys.argv[1:]==['--write-proof']:(ROOT/'docs/evidence/t630-root-verification-01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n')
 else:assert not sys.argv[1:]
 print(p['status'])
