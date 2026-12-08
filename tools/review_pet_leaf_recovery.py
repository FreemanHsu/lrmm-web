"""Root T618 actual02: actual growth, recall, recovery and still-unpicked357."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests/browser'))
import test_pet_leaf_collection_live as d
from entry import map_entry
from gameplay import inventory_entry,ground_entry,attack_event
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from player_growth import player_growth_notice
from quest_state import parse_quest_snapshot
from shop import gold_update
FOLDER=ROOT/'docs/evidence/t618-pet-leaf-actual02'
REPORT_SHA='acb7adb47447a8259dde14131576be3fc52f6ad6befc7fa1bc1d9e4a968b1b68'

def review():
    r=d.read(FOLDER/'report.json');tp=ROOT/'docs/evidence/t618-offline-final-state-02.json';t=d.read(tp)
    assert d.sha(FOLDER/'report.json')==REPORT_SHA and r['status']=='partial' and r['stop_reason']=='owner_or_pet_health_stop'
    assert r['source_commit']=='988aef250d2cd98110fd4edb229f704659a7a14b' and not r['errors'] and not r['pickups']
    assert all(r[k] for k in ('actual_game_server','real_browser','pet_recalled','ended_offline','normal_close_verified','source_hashes_stable','protected_assets_verified'))
    assert not r['synthetic_events'] and not r['root_action_required'] and not r['collection_confirmed']
    assert r['source_digest']==d.digest(r['source_sha256'])
    tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
    for p,expected in r['source_sha256'].items():
        actual=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest() if p in tracked else d.sha(ROOT/p)
        assert actual==expected,p
        if '--write-proof' in sys.argv:assert d.sha(ROOT/p)==expected,p
    for p,value in r['static_sha256'].items():assert d.sha(ROOT/'web'/p)==value
    for image in r['screenshots']:assert d.sha(FOLDER/image['file'])==image['sha256']
    s={v['step']:v['state'] for v in r['steps']};entry=s['entry_228'];pre=s['before_resync'];last=s['before_normal_close'];fight=r['fights'][0]
    assert not fight['kill_verified'] and len(r['fights'])==1 and not r['walks']
    ref={k:deepcopy(entry['world'][k]) for k in d.FIELDS};ref.update(_event_floor=entry['last_event_id'],_roster_revision=entry['world']['pet_roster_revision'],_battle_binding=fight['target'],_battle_floor=fight['before']['last_event_id'])
    for row in r['steps']:
        if row['state']['epoch']==228 and row['state'].get('world'):d.assets(ref,row['state'],r['events'])
    batch=d.settlement_batch(pre,r['events'],binding=fight['target'],floor=fight['before']['last_event_id'],initial_gold=792535,initial_sp=8)
    assert batch['complete'] and batch['target']=='4:166' and len(batch['finishing_hits'])==1
    assert batch['finishing_hits'][0]['source']=='0:22' and batch['finishing_hits'][0]['damage']==36
    requests=[x['path'] for x in r['requests']];assert requests==[d.LOGIN,d.SELECT,d.ATTACK,d.STOP,d.RECALL,d.RESYNC,d.LOGOUT]
    assert r['budget']['counts']=={k:1 for k in requests} and r['budget']['poisoned'] is False
    model={epoch:PetLifecycle(epoch) for epoch in (228,229)};counts={};player=deepcopy(entry['world']['player']);drops={};settlement=[]
    rows=[json.loads(v) for v in (FOLDER/'transition-packets.ndjson').read_text().splitlines()]
    for seq,row in enumerate(rows,1):
        epoch=row['epoch'];b=bytes.fromhex(row['data']);op=b[0];assert epoch in model
        assert op in (0x43,0x53,0x66,0x67,0x68,0x6a,0x6c,0x6d,0x6e,0x70,0x77,0x78,0x7b,0x8e,0xb6,0xb8,0xbc,0xbd,0xbe)
        key=f'{epoch}:{op:02x}';counts[key]=counts.get(key,0)+1
        expected=entry if epoch==228 else last
        if op==0x66:
            value=map_entry(b,row['received_ms'])['player'];value.update(hp=value['stats'][10],max_hp=value['stats'][12]);assert value==expected['world']['player']
        if op==0x43:assert parse_quest_snapshot(b)=={'1':2,'2':1}==expected['world']['quests']
        if op==0x68:assert inventory_entry(b)==entry['world']['inventory']==last['world']['inventory']
        if op in (0x53,0x67,0x8e) or op in (0xb6,0xb8,0xbc,0xbd) and b[1]<3 and counts.get(f'{epoch}:66'):
            model[epoch].apply(b,epoch,seq)
        if epoch==228 and op in (0xb6,0xb8) and b[1]==3:
            value=player_growth_notice(b);player.update(value)
            assert any(e['type']=='player_growth' and e.get('received_ms')==row['received_ms'] and all(e[k]==v for k,v in value.items()) for e in r['events'])
        if op==0xbe:
            assert epoch==228;player['gold']=gold_update(b)
            assert any(e['type']=='gold' and e['received_ms']==row['received_ms'] and e['gold']==player['gold'] for e in r['events'])
        if op==0x7b:
            hit=attack_event(b,player['entity_id']);assert epoch==228 and all(batch['finishing_hits'][0][k]==v for k,v in hit.items())
        if op==0x6e and b[3]==1:
            identity=int.from_bytes(b[1:3],'little');assert epoch==228 and f'{identity>>13}:{identity&8191}'==batch['target'] and list(b[4:6])==batch['death']['cell']
        if op==0x70:
            value=ground_entry(b);drops[(epoch,value['id'])]=value
            assert any(e['type']=='drop' and e['epoch']==epoch and e['drop']['received_ms']==row['received_ms'] and all(e['drop'][k]==v for k,v in value.items()) for e in r['events'])
        if op in (0x53,0x8e,0x6e,0x7b,0xb6,0xb8,0xbc,0xbd,0xbe):settlement.append(dict(line=seq,epoch=epoch,opcode=f'{op:02x}',received_ms=row['received_ms']))
    assert len(rows)==89 and player==pre['world']['player']
    assert _rows(model[228].snapshot()['records'])==pre['world']['pets'] and _rows(model[229].snapshot()['records'])==last['world']['pets']
    assert counts['228:53']==counts['228:8e']==1 and counts['228:67']==7 and counts['229:67']==6
    recall=r['recall'];assert recall['receipt']==recall['after']['world']['pet_operation'] and recall['receipt']['status']=='confirmed'
    assert r['recovery']['no_old_POST_replay'] and r['recovery']['fresh66_68_43'] and r['recovery']['public_epoch']==229
    d.q.recovered_assets(pre,last,pre['world']['inventory']['pocket'])
    leaf=dict(id=6,kind=0,item=357,count=1,cell=[188,134])
    for epoch in (228,229):assert drops[(epoch,6)]==leaf
    current=last['world']['drops']['6'];assert all(current[k]==v for k,v in leaf.items())
    seen=[e for e in r['events'] if e['type']=='drop' and e['epoch']==228 and e['drop'].get('item')==357]
    assert len(seen)==1 and 0<=seen[0]['bridge_ms']-batch['death']['bridge_ms']<2000 and '6' not in fight['before']['world']['drops']
    assert max(abs(a-b) for a,b in zip(leaf['cell'],batch['death']['cell']))<=2
    assert last['world']['skill_points']==9 and last['world']['pets']['1:0']['experience']=='33969'
    assert last['world']['pets']['1:0']['level']==17 and last['world']['pets']['1:0']['hp']==59
    d.q.offline(t,230,attempt=229,zones=1,retry=1)
    assert {k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
    return dict(status='verified_pet_kill_recall_reentry_and_unpicked_leaf',report_sha256=REPORT_SHA,terminal_sha256=d.sha(tp),
        source_commit=r['source_commit'],source_digest=r['source_digest'],source_files_verified=len(r['source_sha256']),source_verified_after=True,
        full_other_assets_verified=True,no_unresolved_economic_result=True,normal_close=True,pet_attack_verified=True,pet_recalled=True,
        pet_recall_verified=True,reentry_verified=True,leaf_picked_up=False,natural_leaf_observation_verified=True,offline_epoch=230,
        baseline_step='before_normal_close',baseline_state_sha256=d.digest(last),possible_owner_cells=d.q.saved_path(last),
        observed_leaf=leaf,current_leaf=current,observed_source_epoch=228,current_source_epoch=229,kill_proof=batch,
        raw_packets=len(rows),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),raw_transition_order=settlement,
        original_report_status='partial',final_owner=dict(level=14,hp=56,max_hp=56,gold=1302594,free_points=44,skill_points=9),
        final_pet=dict(storage=1,slot=0,level=17,experience='33969',hp=59,max_hp=132),
        limitations=['No357pickup or new SQL','Original health-stop/kill_verifiedfalse unchanged; target death is separately verified',
        'Pet B8HP132 followed by actualBC HP56, then actualBD59; no damage or healing formula inferred',
        'Owner XP fields absent in new66 are unexposed; pet XP/level are actually present in new67',
        'Natural70 association is observational; no protocol owner tag'])
if __name__=='__main__':
    p=review()
    if sys.argv[1:]==['--write-proof']:(ROOT/'docs/evidence/t618-root-verification-02.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n')
    else:assert not sys.argv[1:]
    print(p['status'])
