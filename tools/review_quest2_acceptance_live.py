"""Offline root verification of actual T609-02, preserving both failed attempts."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'gateway'))
from entry import map_entry
from gameplay import inventory_entry, inventory_delta
from npc import npc_dialog
from quest_state import parse_quest_snapshot, parse_quest_update
from quest_bead_save_model import resolved_operations


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def review():
    folder=ROOT/'docs/evidence/t609-quest2-017-live-02'
    report_path=folder/'report.json';terminal_path=ROOT/'docs/evidence/t609-offline-final-state.json'
    r=json.loads(report_path.read_text());terminal=json.loads(terminal_path.read_text())
    assert r['status']=='passed' and r['actual_game_server'] and r['real_browser'] and not r['synthetic_events']
    assert all(r[k] is True for k in ('quest2_accepted','missing_leaf_rejected','post_accept_reentry_verified',
        'normal_close_verified','ended_offline','protected_assets_verified','source_hashes_stable',
        'same_session_refresh_zero_POST','cancel_zero_POST','protected_assets_unchanged'))
    assert not r['errors'] and not r['root_action_required'] and not r['budget']['poisoned']
    assert r['budget']['counts']=={'/api/login':1,'/api/characters/select':1,'/api/move':8,
        '/api/npc/open':2,'/api/npc/select':1,'/api/quests/action':2,'/api/npc/close':2,'/api/resync':1,'/api/logout':1}
    tracked=set(subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines())
    for path,expected in r['source_sha256'].items():
        actual=(hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+path],cwd=ROOT)).hexdigest()
            if path in tracked else sha(ROOT/path))
        assert actual==expected,path
    for path,expected in r['static_sha256'].items():assert sha(ROOT/'web'/path)==expected,path
    for picture in r['screenshots']:assert sha(folder/picture['file'])==picture['sha256']
    code=subprocess.check_output(['git','show',r['source_commit']+':tests/browser/test_quest2_017_live.py'],cwd=ROOT,text=True)
    ns={'__file__':str(ROOT/'tests/browser/test_quest2_017_live.py'),'__name__':'frozen_review'}
    exec(compile(code,'frozen_review','exec'),ns)
    reference=ns['historical']();steps={x['step']:x['state'] for x in r['steps']};assert len(steps)==len(r['steps'])
    last=steps['before_normal_close'];initial=steps['entry_202'];reentry=steps['entry_203']
    for row in r['steps']:
        s=row['state']
        if not s.get('world'):continue
        ref=copy.deepcopy(reference);ref['pets']=copy.deepcopy(steps['entry_'+str(s['epoch'])]['world']['pets'])
        ns['assets'](ref,s,[{'1':2},{'1':2,'2':1}],True)
    for a,b in ((reference['pets'],initial['world']['pets']),(initial['world']['pets'],reentry['world']['pets'])):
        ns['cross_entry_pets'](a,b)
    assert len(r['pet_packet_local_differences'])==2
    intents=[x['body'] for x in r['requests'] if x['path']=='/api/quests/action']
    assert intents==[r['accept']['body'],r['submit']['body']]
    assert intents[0]['request_id']=='002c7d11-e128-4e3a-89fc-e9de1143e80b'
    assert intents[1]['request_id']=='d6c80c28-bd2e-4f83-a10a-e2562a673f7d'
    for kind in ('accept','submit'):
        action=r[kind];op=r[kind+'_receipt']
        assert action['before']==steps['before_'+kind] and action['after']==steps[kind+'_terminal']
        assert action['receipt']==op==ns['receipt'](action['after'],action['body'])
        ns['action_events'](action['before'],action['after'],op,
            [e for e in r['events'] if e.get('id',0)<=action['after']['last_event_id']])
    ns['audit'](steps['before_resync'],moves=8,menus=5,updates=1,consumed=3)
    ns['audit'](last,moves=0,menus=0,updates=0,consumed=0)
    ns['prior_receipt'](r['submit_receipt'],reentry);ns['prior_receipt'](r['submit_receipt'],last)
    assert r['recovery']['prior_connection_close']==dict(epoch=202,complete=True,roles=['login','manager','zone'])
    ns['offline'](terminal,204,attempt=203,zones=1,retry=1)
    assert {k:v for k,v in terminal.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
    raw_path=folder/'transition-packets-epochs202-203.ndjson';rows=[json.loads(x) for x in raw_path.read_text().splitlines()]
    entries=[];bags=[];quests=[];updates=[];deltas=[];dialogs=[];pets={202:{},203:{}}
    for row in rows:
        assert set(row)=={'epoch','received_ms','data'} and row['epoch'] in (202,203)
        body=bytes.fromhex(row['data']);epoch=row['epoch']
        assert body[0] in (0x66,0x67,0x68,0x6a,0x6c,0x6d,0x77,0x78,0xa7,0x42,0x43,0x85)
        if body[0]==0x66:
            entry=map_entry(body,row['received_ms']);player=entry['player'];player.update(hp=player['stats'][10],max_hp=player['stats'][12])
            assert player==steps['entry_'+str(epoch)]['world']['player'];entries.append([epoch,entry['map'],player['cell']])
        elif body[0]==0x68:bags.append([epoch,inventory_entry(body)])
        elif body[0]==0x43:quests.append([epoch,parse_quest_snapshot(body)])
        elif body[0]==0x42:updates.append([epoch,parse_quest_update(body)])
        elif body[0]==0x85:deltas.append([epoch,inventory_delta(body)])
        elif body[0]==0xa7:dialogs.append(npc_dialog(body));assert epoch==202
        elif body[0]==0x67:pets[epoch][str(body[1])+':'+str(body[2])]=body[1:].hex()
    assert entries==[[202,'017',[37,136]],[203,'017',[113,87]]]
    assert quests==[[202,{'1':2}],[203,{'1':2,'2':1}]] and updates==[[202,{'quest':2,'state':1}]]
    assert bags==[[202,reference['inventory']],[203,ns['inventory_after'](reference,{13,14,15})]]
    assert sorted((e,slot,item) for e,(slot,item) in deltas)==[(202,13,None),(202,14,None),(202,15,None)]
    assert len(dialogs)==5 and dialogs[2]==r['accept_receipt']['observed']['dialog'] and dialogs[4]==r['submit_receipt']['observed']['dialog']
    assert [[o['id'] for o in d['options']] for d in dialogs]==[[2],[101],[],[32],[]]
    for epoch in (202,203):assert pets[epoch]=={k:v['record_hex'] for k,v in steps['entry_'+str(epoch)]['world']['pets'].items()}
    wires=[e for e in r['events'] if e['type']=='wire_update'];assert len(wires)==len(r['walks'])==8
    for walk,event in zip(r['walks'],wires):
        assert walk['actual_wire_update']==event and event['epoch']==202 and event['position_valid']
        assert event['request_id']==walk['response']['request_id'] and event['target']==walk['plan']['target']
    assert last['world']['inventory']==bags[1][1] and last['world']['player']['gold']==282476
    resolved_operations(last)
    return dict(status='verified_actual_task2_accept_refusal_and_recovery',source_commit=r['source_commit'],
        report_sha256=sha(report_path),terminal_sha256=sha(terminal_path),raw_sha256=sha(raw_path),
        actual_game_server=True,actual_browser=True,source_files_checked=len(r['source_sha256']),
        static_files_checked=len(r['static_sha256']),screenshots_checked=len(r['screenshots']),root_viewed=['accept-terminal.png','submit-terminal.png','quest-recovered.png'],
        raw_packets=len(rows),entries=entries,raw_quest_snapshots=quests,raw_quest_updates=updates,
        raw_consumed_slots=[13,14,15],raw_original_dialogs=5,actual_movement_updates=8,
        movement_evidence='8 actual SSE75 plus cumulative counts; raw75 excluded by capture policy',
        acceptance_request_id=intents[0]['request_id'],refusal_request_id=intents[1]['request_id'],
        pet_packet_local_differences=r['pet_packet_local_differences'],protected_asset_rule=r['protected_assets_comparison'],
        final_player=last['world']['player'],final_inventory_slots=13,final_quests=last['world']['quests'],
        recovery=r['recovery'],offline_epoch=204,retry=1,closed_attempt=203,
        save_inspection_authorized=True,complete_final_public_snapshot_verified=True,
        no_unresolved_economic_result=True,quest2_acceptance_confirmed=True,
        limitations=['Only task2 acceptance/missing-leaf refusal/cancel/refresh/recovery; natural357 and submission pending.',
                    'Selected SQL save still pending; no complete client or original visual parity claim.'])


if __name__=='__main__':
    result=review();(ROOT/'docs/evidence/t609-root-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(result['status'])
