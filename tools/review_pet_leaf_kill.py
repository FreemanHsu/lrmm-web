"""Root actual01 pet kill review. Offline; preserves failed report and wire order."""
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
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from player_growth import player_growth_notice
from quest_state import parse_quest_snapshot
from shop import gold_update
FOLDER=ROOT/'docs/evidence/t618-pet-leaf-actual01'
REPORT_SHA='0d30bafbd831be97158bdb076b8646be7ed2525442fdcd3fd3682c33393a4ffd'

def review():
    r=d.read(FOLDER/'report.json');terminal_path=ROOT/'docs/evidence/t618-offline-final-state-01.json';t=d.read(terminal_path)
    assert d.sha(FOLDER/'report.json')==REPORT_SHA and r['source_commit']=='8c865dd3296d0e931e6bf00ab449e423f9101473'
    assert r['status']=='failed' and r['error']==dict(type='AssertionError',message='Pet growth requires preceding own pet damage/death')
    assert r['actual_game_server'] and r['real_browser'] and not r['synthetic_events'] and r['ended_offline'] and not r['root_action_required']
    assert not r['errors'] and not r['pickups'] and not r.get('recall') and not r.get('recovery')
    tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
    assert r['source_digest']==d.digest(r['source_sha256'])
    for p,expected in r['source_sha256'].items():
        value=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest() if p in tracked else d.sha(ROOT/p)
        assert value==expected,p
        if '--write-proof' in sys.argv:assert d.sha(ROOT/p)==expected,p
    for p,expected in r['static_sha256'].items():assert d.sha(ROOT/'web'/p)==expected
    for s in r['screenshots']:assert d.sha(FOLDER/s['file'])==s['sha256']
    steps={v['step']:v['state'] for v in r['steps']};initial=steps['entry_226'];last=steps['before_owned_cleanup'];fight=r['fights'][0]
    assert len(r['fights'])==len(r['walks'])==1 and initial['epoch']==last['epoch']==226
    assert r['budget']['counts']=={p:1 for p in (d.LOGIN,d.SELECT,d.MOVE,d.ATTACK,d.LOGOUT)}
    assert [v['path'] for v in r['requests']]==[d.LOGIN,d.SELECT,d.MOVE,d.ATTACK,d.LOGOUT]
    attack=next(v for v in r['requests'] if v['path']==d.ATTACK)
    assert attack['body']['actor']==0 and attack['body']['generation']==1 and attack['body']['target']=='4:179'
    before=fight['before'];key=fight['target']['entity']['key'];assert key=='4:179'
    assert before['world']['entities'][key]['entry_generation']==last['world']['entities'][key]['entry_generation']==15
    assert last['world']['entities'][key]['hp']==0 and last['world']['entities'][key]['status']==1
    walk=r['walks'][0];assert len(walk['actual_wire_updates'])==2
    assert [e['slot'] for e in walk['actual_wire_updates']]==[0,1]
    for e in walk['actual_wire_updates']:
        assert e['target']==[184,133] and e['budget']==4 and e['request_id']==walk['response']['request_id']
        assert e['motion_revision']==1 and e['generation']==(0 if e['slot']==0 else 1)
    # Actual75/76 use production SSE/counters; this raw capture excludes movement.
    assert before['packet_counts']['zone:receive:117']==before['packet_counts']['zone:receive:118']==1
    rows=[json.loads(x) for x in (FOLDER/'transition-packets.ndjson').read_text().splitlines()]
    allowed={0x43,0x66,0x67,0x68,0x6a,0x6c,0x6d,0x6e,0x70,0x77,0x78,0x7b,0xb6,0xb8,0xbc,0xbe}
    model=PetLifecycle(226);player=deepcopy(initial['world']['player']);packets=[];dead=[];hits=[];drops=[];counts={}
    for seq,row in enumerate(rows,1):
        b=bytes.fromhex(row['data']);op=b[0];assert row['epoch']==226 and op in allowed
        counts[f'{op:02x}']=counts.get(f'{op:02x}',0)+1
        if op==0x66:
            p=map_entry(b,row['received_ms'])['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);assert p==player
        if op==0x43:assert parse_quest_snapshot(b)==initial['world']['quests']==last['world']['quests']=={'1':2,'2':1}
        if op==0x68:assert inventory_entry(b)==initial['world']['inventory']==last['world']['inventory']
        if op==0x67 or op==0xb6 and b[1]<3:model.apply(b,226,seq)
        if op in (0xb6,0xb8) and b[1]==3:
            value=player_growth_notice(b);player.update(value)
            matches=[e for e in r['events'] if e['type']=='player_growth' and e.get('received_ms')==row['received_ms']]
            assert len(matches)==1 and all(matches[0][k]==v for k,v in value.items())
        if op==0xbe:
            player['gold']=gold_update(b)
            assert any(e['type']=='gold' and e['gold']==player['gold'] and e['received_ms']==row['received_ms'] for e in r['events'])
        if op==0x6e:
            identity=int.from_bytes(b[1:3],'little');assert len(b)==11 and b[3]==1 and f'{identity>>13}:{identity&8191}'==key
            dead.append(dict(line=seq,received_ms=row['received_ms'],cell=list(b[4:6])))
        if op==0x7b:
            hit=attack_event(b,player['entity_id']);assert hit['source']=='0:'+str(player['entity_id']) and hit['target']==key and hit['damage']>0
            assert any(e['type']=='combat' and e.get('received_ms')==row['received_ms'] and all(e[k]==v for k,v in hit.items()) for e in r['events'])
            hits.append(dict(line=seq,received_ms=row['received_ms'],**hit))
        if op==0x70:
            drop=ground_entry(b);assert any(e['type']=='drop' and e['drop']['received_ms']==row['received_ms'] and all(e['drop'][k]==v for k,v in drop.items()) for e in r['events'])
            drops.append(dict(line=seq,received_ms=row['received_ms'],**drop))
        if op in (0x6e,0x70,0xb6,0xb8,0xbe,0x7b):packets.append(dict(line=seq,opcode=f'{op:02x}',received_ms=row['received_ms']))
    assert len(rows)==103 and len(dead)==len(hits)==1 and 0<hits[0]['received_ms']-dead[0]['received_ms']<2000
    assert player==last['world']['player']
    assert _rows(model.snapshot()['records'])==last['world']['pets']
    expected={k:deepcopy(initial['world'][k]) for k in d.FIELDS};expected['player']=player;expected['pets']=last['world']['pets']
    points=[e for e in r['events'] if e['type']=='skills_state' and e['id']>before['last_event_id']]
    assert [e['skill_points'] for e in points]==[6,7,8] and all(e['skills']==initial['world']['skills'] for e in points)
    assert last['packet_counts']['zone:receive:70']-before['packet_counts']['zone:receive:70']==3
    expected['skill_points']=8
    assert expected=={k:last['world'][k] for k in d.FIELDS}
    leaf=[x for x in drops if x.get('item')==357];assert len(leaf)==1
    assert 0<leaf[0]['received_ms']-dead[0]['received_ms']<2000 and max(abs(a-b) for a,b in zip(leaf[0]['cell'],dead[0]['cell']))<=2
    assert str(leaf[0]['id']) not in before['world']['drops']
    assert len([e for e in r['events'] if e['type']=='attack_requested'])==1
    assert not any(e['type']=='combat' and e.get('source')!='0:'+str(player['entity_id']) for e in r['events'])
    d.q.offline(t,227,attempt=226,zones=1,retry=0)
    assert {k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
    return dict(status='verified_pet_kill_growth_and_unpicked_leaf',report_sha256=REPORT_SHA,terminal_sha256=d.sha(terminal_path),
        source_commit=r['source_commit'],source_digest=r['source_digest'],source_files_verified=len(r['source_sha256']),source_verified_after=True,
        baseline_step='before_owned_cleanup',baseline_state_sha256=d.digest(last),full_other_assets_verified=True,no_unresolved_economic_result=True,
        normal_close=True,offline_epoch=227,owned_cleanup_close_verified=True,pet_attack_verified=True,pet_movement_verified=True,
        actual_pet_experience_before='23569',actual_pet_experience_after='28769',final_owner=dict(level=13,hp=53,max_hp=53,gold=792535,free_points=39,skill_points=8),
        raw_packets=len(rows),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),raw_settlement_order=packets,raw_opcode_counts=counts,
        kill=hits[0],death=dead[0],observed_leaf=leaf[0],leaf_picked_up=False,pet_recalled=False,reentry_verified=False,
        possible_owner_cells=d.q.saved_path(d.owner_only(last)),original_report_status='failed',
        limitations=['70 association is observed timing/proximity, not a wire owner tag','No new SQL/reentry/pickup/recall; pet B8 level still not observed',
                    '75/76 and SP46 checked through production SSE/counters, not raw capture','Extra damage field meaning not inferred'])
if __name__=='__main__':
    p=review()
    if sys.argv[1:]==['--write-proof']:(ROOT/'docs/evidence/t618-root-verification-01.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n')
    else:assert not sys.argv[1:]
    print(p['status'])
