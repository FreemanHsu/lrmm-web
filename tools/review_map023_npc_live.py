"""Root T639 review: original NPC draws, raw entries/movement and complete assets."""
from copy import deepcopy
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests/browser'))
import test_map023_npc_live as d
from entry import map_entry,entity_entry
from gameplay import inventory_entry
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from quest_state import parse_quest_snapshot
FOLDER=ROOT/'docs/evidence/t639-map023-npc-actual01'


def review():
    r=d.read(FOLDER/'report.json');tp=ROOT/'docs/evidence/t639-offline-final-state-01.json';terminal=d.read(tp)
    assert r['tool']=='T639' and r['status']=='passed' and not r['synthetic_events'] and not r['root_action_required'] and not r['errors']
    assert all(r[k] for k in ('actual_game_server','real_browser','npc_art_complete','route_verified',
        'recovery_verified','normal_close_verified','ended_offline','protected_assets_verified','source_hashes_stable','same_session_refresh_zero_POST'))
    tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
    assert d.digest(r['source_sha256'])==r['source_digest']
    for path,value in r['source_sha256'].items():
        actual=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+path],cwd=ROOT)).hexdigest() if path in tracked else d.sha(ROOT/path)
        assert actual==value,path
    for path,value in r['static_sha256'].items():
        name='web/'+path
        actual=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+name],cwd=ROOT)).hexdigest() if name in tracked else d.sha(ROOT/name)
        assert actual==value,name
    for im in r['screenshots']:assert d.sha(FOLDER/im['file'])==im['sha256']
    ref=d.historical();entries={};last=None
    for row in r['steps']:
        s=row['state']
        if not s.get('world'):continue
        cross=row['step'].startswith('entry_');d.assets(ref,s,cross_entry=cross)
        if cross:entries[s['epoch']]=s;ref={k:deepcopy(s['world'][k]) for k in d.FIELDS}
        else:assert s['world']['pets']==entries[s['epoch']]['world']['pets']
        last=s
    assert [s['world']['map'] for s in entries.values()]==['017','059','023','023']
    assert not r['budget']['poisoned'] and r['budget']['counts']=={d.LOGIN:1,d.SELECT:1,d.MOVE:len(r['walks']),d.RESYNC:1,d.LOGOUT:1}
    assert all(x['path'] in d.POSTS for x in r['requests']) and 1<=len(r['walks'])<=160
    raw=[json.loads(v) for v in (FOLDER/'transition-packets.ndjson').read_text().splitlines()]
    counts={};models={epoch:PetLifecycle(epoch) for epoch in entries};npcs=[]
    for sequence,row in enumerate(raw,1):
        epoch=row['epoch'];b=bytes.fromhex(row['data']);op=b[0]
        assert epoch in entries and op in (0x43,0x66,0x67,0x68,0x6a,0x6b,0x6c,0x6d,0x6e,0x78,0xb0,0x75,0x77,0x70)
        counts[(epoch,op)]=counts.get((epoch,op),0)+1;w=entries[epoch]['world']
        if op==0x66:
            v=map_entry(b,row['received_ms']);p=v['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12])
            assert v['map']==w['map'] and p==w['player']
        elif op==0x67:models[epoch].apply(b,epoch,sequence)
        elif op==0x68:assert inventory_entry(b)==w['inventory']==ref['inventory']
        elif op==0x43:assert parse_quest_snapshot(b)==w['quests']=={'1':2,'2':2}
        elif op in (0x6a,0x6b,0x6c):
            e=entity_entry(b)
            if e['kind']==5:npcs.append(dict(epoch=epoch,received_ms=row['received_ms'],entity=e))
    for epoch,s in entries.items():
        assert counts[(epoch,0x66)]==counts[(epoch,0x68)]==counts[(epoch,0x43)]==1 and counts[(epoch,0x67)]==6
        assert _rows(models[epoch].snapshot()['records'])==s['world']['pets']
    # Production routes 75 through on_update before the raw transition capture.
    # Use the actual gateway event log, not reconstructed packets, for movement.
    movements=[json.loads(v) for v in (FOLDER/'movement-events.ndjson').read_text().splitlines()]
    assert len(movements)==len(r['walks'])
    before_resync=next(x['state'] for x in r['steps'] if x['step']=='before_resync')
    assert before_resync['packet_counts']['zone:send:114']==before_resync['packet_counts']['zone:receive:117']==len(movements)
    for walk,event in zip(r['walks'],movements):
        e=walk['actual_wire_update'];assert e==event and e['epoch']==walk['epoch']
        assert e['type']=='wire_update' and e['slot']==0 and e['target']==walk['plan']['target']
        assert any(x==e for x in r['events'])
        assert e['position_valid'] and not e.get('position_requires_resync')
    assert len(r['npc_views'])==6 and {(v['label'],v['resource']) for v in r['npc_views']}=={(label,resource) for label in ('current','refresh','recovered') for resource in (39,223)}
    for v in r['npc_views']:
        e=v['entity'];draw=v['draw'];pack=v['pack']
        assert v['observed'] and v['result']=='original_sprite_drawn' and e['resource']==v['resource'] and e['kind']==5
        assert draw['entity']==e and draw['epoch']==v['epoch'] and draw['changed_pixels']>0 and draw['complete'] and draw['width']>0
        assert pack['source']=='np005' and pack['name']=={39:'守城队长',223:'爱卡'}[v['resource']]
        assert d.sha(ROOT/'web'/pack['atlas'])==v['atlas_sha256']==d.sha(ROOT/'web/npc/210.png')
        assert any(x['epoch']==v['epoch'] and x['received_ms']==e['received_ms']
            and all(e.get(k)==value for k,value in x['entity'].items()) for x in npcs)
        if v['label']=='current':assert v['selection']['key']==e['key'] and v['selection']['disabled']
    identity=r['close_identity'];d.offline(terminal,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
    assert terminal==r['terminal_state'] and last['world']['map']=='023'
    return dict(status='verified_map023_npc_art_movement_recovery',source_commit=r['source_commit'],
        report_sha256=d.sha(FOLDER/'report.json'),terminal_sha256=d.sha(tp),source_files_verified=len(r['source_sha256']),
        raw_packets=len(raw),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),actual_moves=len(movements),
        movement_events_sha256=d.sha(FOLDER/'movement-events.ndjson'),movement_evidence='Gateway wire_update log, browser SSE, matching requests and packet counters; no raw75 capture',
        actual_entries=list(entries),npc_resources=[39,223],actual_draws_verified=6,
        complete_assets_unchanged=True,normal_close=True,offline_epoch=terminal['epoch'],retry=terminal['retry'],
        final_position=last['world']['player']['cell'],gold=last['world']['player']['gold'],
        limits=['Reuses original np005 pixel evidence; no new Windows display/timing parity claim.',
                'Initial root verifier incorrectly expected raw75 in transition capture; corrected to actual separate gateway events, without changing original run evidence.',
                'NPC art and selection/nearby movement only; these services remain unopened.',
                'No SQL or atomic/crash-durability claim; full client still incomplete.'])


if __name__=='__main__':
    proof=review()
    if sys.argv[1:]==['--write-proof']:(ROOT/'docs/evidence/t639-root-verification-01.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    else:assert not sys.argv[1:]
    print(proof['status'])
