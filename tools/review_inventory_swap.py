"""Root review of actual T634 swaps, complete assets, raw entries and double85."""
from copy import deepcopy
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests/browser'))
import test_inventory_swap_live as d
from entry import map_entry
from gameplay import inventory_entry,inventory_delta
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from quest_state import parse_quest_snapshot
FOLDER=ROOT/'docs/evidence/t634-inventory-swap-actual01'
def review():
 r=d.read(FOLDER/'report.json');tp=ROOT/'docs/evidence/t634-offline-final-state-01.json';terminal=d.read(tp)
 assert r['tool']=='T634' and r['status']=='passed' and not r['errors'] and not r['root_action_required'] and not r['synthetic_events']
 assert all(r[k] for k in ('actual_game_server','real_browser','ended_offline','normal_close_verified','source_hashes_stable','protected_assets_verified','swap_roundtrip_confirmed','same_session_refresh_zero_POST','recovery_verified','cancel_zero_POST'))
 assert r['source_digest']==d.digest(r['source_sha256'])
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
 for p,h in r['source_sha256'].items():
  actual=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest() if p in tracked else d.sha(ROOT/p)
  assert actual==h,p
 for p,h in r['static_sha256'].items():assert d.sha(ROOT/'web'/p)==h
 for p in r['screenshots']:assert d.sha(FOLDER/p['file'])==p['sha256']
 basepath=ROOT/'docs/evidence/t630-completed-recovery-actual01/report.json';base=d.read(basepath)
 ref,history=d.baseline_reference(base,d.read(ROOT/'docs/evidence/t630-offline-final-state-01.json'),d.read(ROOT/'docs/evidence/t630-root-verification-01.json'),report_sha=d.sha(basepath),terminal_sha=d.sha(ROOT/'docs/evidence/t630-offline-final-state-01.json'),source_commit=base['source_commit'])
 assert r['historical_baseline']==history;original=deepcopy(ref['inventory'])
 entries={};final=None
 for row in r['steps']:
  s=row['state']
  if not s.get('world'):continue
  if row['step'] in ('swap1_confirmed','swap2_confirmed'):ref['inventory']=d.swap_inventory(ref['inventory'])
  cross=row['step'].startswith('entry_');unexposed=d.assets(ref,s,cross_entry=cross)
  if cross:
   entries[s['epoch']]=s;ref['pets']=deepcopy(s['world']['pets'])
   for key in unexposed:ref['player'].pop(key)
  else:assert s['world']['player']==entries[s['epoch']]['world']['player'] and s['world']['pets']==entries[s['epoch']]['world']['pets']
  final=s
 assert set(entries)=={247,248} and final['world']['inventory']==original
 assert [x['path'] for x in r['requests']]==[d.LOGIN,d.SELECT,d.TRANSFER,d.RESYNC,d.TRANSFER,d.LOGOUT] and not r['walks'] and not r['budget']['poisoned']
 swaps=r['swaps'];assert len(swaps)==2 and swaps[0]['body']['request_id']!=swaps[1]['body']['request_id']
 for swap in swaps:
  expected=d.swap_events(swap['before'],swap['after'],swap['body'],r['events'])
  assert all(swap[k]==v for k,v in expected.items())
 raw=[json.loads(line) for line in (FOLDER/'transition-packets.ndjson').read_text().splitlines()];counts={};models={epoch:PetLifecycle(epoch) for epoch in entries};bags={};deltas={epoch:[] for epoch in entries}
 for sequence,row in enumerate(raw,1):
  epoch=row['epoch'];body=bytes.fromhex(row['data']);op=body[0];assert epoch in entries and op in (0x43,0x66,0x67,0x68,0x6a,0x85)
  counts[(epoch,op)]=counts.get((epoch,op),0)+1;w=entries[epoch]['world']
  if op==0x66:
   value=map_entry(body,row['received_ms']);p=value['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);assert p==w['player'] and value['map']==w['map']=='017'
  elif op==0x67:models[epoch].apply(body,epoch,sequence)
  elif op==0x68:bags[epoch]=inventory_entry(body);assert bags[epoch]==w['inventory']
  elif op==0x43:assert parse_quest_snapshot(body)==w['quests']=={'1':2,'2':2}
  elif op==0x85:
   slot,item=inventory_delta(body);assert slot in (3,4) and item is not None
   deltas[epoch].append((slot,item));bags[epoch]['pocket'][str(slot)]=item
 for epoch,s in entries.items():
  assert counts[(epoch,0x66)]==counts[(epoch,0x68)]==counts[(epoch,0x43)]==1 and counts[(epoch,0x67)]==6 and counts[(epoch,0x85)]==2
  assert _rows(models[epoch].snapshot()['records'])==s['world']['pets']
  swap=next(x for x in swaps if x['body']['epoch']==epoch)
  assert bags[epoch]==swap['after']['world']['inventory'] and deltas[epoch]==[(x['slot'],x['item']) for x in swap['deltas']]
 assert len(raw)==24 and all(r['recovery'][k] for k in ('fresh66_68_43','new68_preserves_swapped_full_inventory','prior_receipt_unchanged','current_receipt_absent','no_old_POST_replay','full_other_assets_verified'))
 d.t.offline(terminal,249,attempt=248,zones=1,retry=1)
 assert {k:v for k,v in terminal.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
 return dict(status='verified_actual_swap_roundtrip_and_recovery',source_commit=r['source_commit'],report_sha256=d.sha(FOLDER/'report.json'),terminal_sha256=d.sha(tp),source_files_verified=len(r['source_sha256']),raw_packets=len(raw),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),actual_swaps=2,actual85=4,first_swap_restored_by_new68=True,final_inventory_equals_original=True,full_other_assets_verified=True,normal_close=True,offline_epoch=249,retry=1,gold=final['world']['player']['gold'],final_position=final['world']['player']['cell'],limits=['Partial85 interruption not exercised','Second swap final save/serial SQL not observed','Normal success and recovery scope only; broader item swap types remain partial'])
if __name__=='__main__':
 proof=review()
 if sys.argv[1:]==['--write-proof']:(ROOT/'docs/evidence/t634-root-verification-01.json').write_text(json.dumps(proof,indent=2)+'\n')
 else:assert not sys.argv[1:]
 print(proof['status'])
