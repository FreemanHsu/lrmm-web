"""Root T627 actual01: raw-authoritative summon, kill, recall and own pickup."""
from copy import deepcopy
import hashlib,json,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests/browser'))
import test_pet_collection_cycle_live as d
from entry import map_entry
from gameplay import inventory_entry,inventory_delta,ground_entry,attack_event
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from player_growth import player_growth_notice
from quest_state import parse_quest_snapshot
from shop import gold_update
FOLDER=ROOT/'docs/evidence/t627-pet-cycle-actual01'
def review():
 r=d.read(FOLDER/'report.json');tp=ROOT/'docs/evidence/t627-offline-final-state-01.json';t=d.read(tp)
 assert r['tool']=='T627' and r['status']=='passed' and not r['errors'] and not r['root_action_required'] and not r['synthetic_events']
 assert all(r[k] for k in ('actual_game_server','real_browser','ended_offline','normal_close_verified','source_hashes_stable','protected_assets_verified','pet_summoned','pet_recalled','collection_confirmed'))
 assert r['source_commit']=='5ffc2b6dd217d3b0543e2cdebe4792f5ac6efcaf' and r['source_digest']==d.digest(r['source_sha256'])
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
 for p,h in r['source_sha256'].items():
  got=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest() if p in tracked else d.sha(ROOT/p)
  assert got==h,p
 for p,h in r['static_sha256'].items():assert d.sha(ROOT/'web'/p)==h
 for im in r['screenshots']:assert d.sha(FOLDER/im['file'])==im['sha256']
 s={x['step']:x['state'] for x in r['steps']};entry=s['entry_234'];pre=s['before_resync'];reentry=s['entry_235'];last=s['before_normal_close'];fight=r['fights'][0];pickup=r['pickups'][0]
 assert len(r['fights'])==len(r['pickups'])==1 and len(r['walks'])==2 and fight['kill_verified']
 ref={k:deepcopy(entry['world'][k]) for k in d.FIELDS};ref.update(_event_floor=entry['last_event_id'],_roster_revision=entry['world']['pet_roster_revision'],_battle_binding=fight['target'],_battle_floor=fight['before']['last_event_id'])
 for x in r['steps']:
  if x['state']['epoch']==234 and x['state'].get('world'):d.p.assets(ref,x['state'],r['events'])
 batch=d.p.settlement_batch(pre,r['events'],binding=fight['target'],floor=fight['before']['last_event_id'],initial_gold=1302594,initial_sp=9)
 assert batch['complete'] and len(batch['finishing_hits'])==1
 recovered,_=d.q.recovered_assets(pre,reentry,pre['world']['inventory']['pocket'])
 recovered.update(_event_floor=reentry['last_event_id'],_roster_revision=reentry['world']['pet_roster_revision'])
 d.q.assets(recovered,last,r['events'],pocket=last['world']['inventory']['pocket'])
 assert d.q.receipt(pickup['before'],pickup['after'],pickup['body'],r['events'])==pickup['receipt']==last['world']['inventory_operation']
 assert last['world']['inventory']==pickup['after']['world']['inventory'] and pickup['receipt']['slot']==12
 assert r['health_wait']['before']['world']['pets']['0:0']['hp']==60 and r['health_wait']['after']['world']['pets']['0:0']['hp']==67 and r['health_wait']['healthy']
 expected=[d.LOGIN,d.SELECT,d.SUMMON,d.ATTACK,d.STOP,d.RECALL,d.RESYNC,d.MOVE,d.MOVE,d.PICKUP,d.LOGOUT]
 assert [x['path'] for x in r['requests']]==expected and r['budget']['counts']=={k:expected.count(k) for k in expected} and not r['budget']['poisoned']
 models={epoch:PetLifecycle(epoch) for epoch in (234,235)};counts={};player=deepcopy(entry['world']['player']);inventory=None;leaf={};hits=[];own=[]
 rows=[json.loads(v) for v in (FOLDER/'transition-packets.ndjson').read_text().splitlines()]
 for i,row in enumerate(rows,1):
  epoch=row['epoch'];b=bytes.fromhex(row['data']);op=b[0];assert epoch in models
  assert op in (0x43,0x53,0x66,0x67,0x68,0x6a,0x6c,0x6d,0x6e,0x70,0x71,0x78,0x7b,0x8e,0x8f,0x85,0x87,0xb6,0xbc,0xbd,0xbe)
  key=f'{epoch}:{op:02x}';counts[key]=counts.get(key,0)+1
  expected_state=entry if epoch==234 else reentry
  if op==0x66:
   value=map_entry(b,row['received_ms'])['player'];value.update(hp=value['stats'][10],max_hp=value['stats'][12]);assert value==expected_state['world']['player']
  if op==0x43:assert parse_quest_snapshot(b)=={'1':2,'2':1}==expected_state['world']['quests']
  if op==0x68:inventory=inventory_entry(b);assert inventory==entry['world']['inventory']==reentry['world']['inventory']
  if op==0x85:
   assert epoch==235;slot,item=inventory_delta(b);assert slot==12 and item==pickup['receipt']['item_observed'];inventory['pocket'][str(slot)]=item
  if op in (0x53,0x67,0x8e,0x8f) or op in (0xb6,0xbc,0xbd) and b[1]<3:models[epoch].apply(b,epoch,i)
  if epoch==234 and op==0xb6 and b[1]==3:player.update(player_growth_notice(b))
  if op==0xbe:assert epoch==234;player['gold']=gold_update(b)
  if op==0x7b:hits.append(attack_event(b,player['entity_id']))
  if op==0x70:
   value=ground_entry(b)
   if value.get('item')==357:leaf[epoch]=value
  if op==0x87:
   who,identity=struct.unpack_from('<HH',b,1);own.append((epoch,who,identity));assert (who>>13,who&8191,identity)==(3,last['world']['player']['entity_id'],pickup['body']['expected']['id'])
 assert len(rows)==245 and player==pre['world']['player'] and inventory==last['world']['inventory']
 for epoch,state in ((234,pre),(235,last)):assert _rows(models[epoch].snapshot()['records'])==state['world']['pets']
 assert counts['234:8f']==counts['234:53']==counts['234:8e']==counts['235:85']==counts['235:87']==1 and len(own)==len(hits)==1
 assert all(batch['finishing_hits'][0][k]==v for k,v in hits[0].items())
 assert leaf[234]==leaf[235]=={k:v for k,v in pickup['body']['expected'].items() if k!='generation'}
 assert d.p.attributed_drops(fight,r['events'])==r['attributed_drops']
 assert r['summon']['receipt']['status']==r['recall']['receipt']['status']=='confirmed' and r['recovery']['no_old_POST_replay'] and not r['post_pickup_save_verified']
 d.q.offline(t,236,attempt=235,zones=1,retry=1)
 assert {k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
 return dict(status='verified_pet_cycle_and_personal_leaf_pickup',report_sha256=d.sha(FOLDER/'report.json'),terminal_sha256=d.sha(tp),source_commit=r['source_commit'],source_digest=r['source_digest'],source_files_verified=len(r['source_sha256']),full_other_assets_verified=True,collection_confirmed=True,no_unresolved_economic_result=True,normal_close=True,offline_epoch=236,raw_packets=len(rows),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),possible_owner_cells=d.q.saved_path(last),pickup_receipt=pickup['receipt'],final_gold=1719915,final_pet0=dict(level=17,hp=68,max_hp=132,experience='36569'),limitations=['Recovery precedes pickup; post-pickup reentry/save and SQL still unverified','Natural70 association is observational, no protocol owner tag','One pet, one target, one ordinary pickup; not full combat/pet system acceptance'])
if __name__=='__main__':
 proof=review()
 if sys.argv[1:]==['--write-proof']:(ROOT/'docs/evidence/t627-root-verification-01.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
 else:assert not sys.argv[1:]
 print(proof['status'])
