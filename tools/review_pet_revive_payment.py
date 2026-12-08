"""Root review of T641: actual BE/A4, complete assets and new-entry save.

Offline evidence reader only. Never runs gameplay or SQL, reconstructs a wire
packet, or upgrades an unconfirmed receipt from a recovered asset snapshot.
"""
from copy import copy, deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'gateway'), str(ROOT/'tests/browser')]
from entry import map_entry
from gameplay import inventory_entry
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from pet_revive_intent import PetReviveIntent
from quest_state import parse_quest_snapshot
from shop import gold_update
import test_quest2_017_live as shared

FOLDER = ROOT/'docs/evidence/t641-paid-revive-actual01'
TERMINAL = ROOT/'docs/evidence/t641-offline-final-state-01.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def stable_world(world):
    value = {k: deepcopy(world[k]) for k in shared.FIELDS}
    value.pop('map')
    value.pop('pets')
    for key in ('cell', 'entity_id', 'gold'):
        value['player'].pop(key)
    return value


def pet_fields(row):
    value = deepcopy(row)
    for key in ('generation', 'origin', 'record_hex', 'raw_hash',
                'provenance', 'projection_revision'):
        value.pop(key)
    return value


def review():
    r, terminal = read(FOLDER/'report.json'), read(TERMINAL)
    assert r['tool'] == 'T641' and r['status'] == 'passed'
    assert not r['errors'] and not r['root_action_required'] and not r['synthetic_events']
    assert all(r[k] is True for k in ('actual_game_server', 'real_browser',
        'ended_offline', 'normal_close_verified', 'source_hashes_stable',
        'protected_assets_verified', 'same_session_refresh_zero_POST', 'cancel_zero_POST'))
    assert shared.digest(r['source_sha256']) == r['source_digest']
    tracked = set(subprocess.check_output(['git', 'ls-tree', '-r', '--name-only',
        r['source_commit']], cwd=ROOT, text=True).splitlines())
    def frozen(name):
        return (hashlib.sha256(subprocess.check_output(['git', 'show',
            r['source_commit']+':'+name], cwd=ROOT)).hexdigest()
            if name in tracked else sha(ROOT/name))
    for name, digest in r['source_sha256'].items():
        assert frozen(name) == digest, name
    for name, digest in r['static_sha256'].items():
        assert frozen('web/'+name) == digest, name
    for im in r['screenshots']:
        assert sha(FOLDER/im['file']) == im['sha256']
    steps = {x['step']: x['state'] for x in r['steps']}
    entries = {s['epoch']: s for name, s in steps.items() if name.startswith('entry_')}
    assert [s['world']['map'] for s in entries.values()] == ['023','059','017','003','057','057']
    payment = r['payment']
    before, after, body, receipt = (payment[k] for k in ('before','after','body','receipt'))
    epoch = before['epoch']
    assert epoch == after['epoch'] == body['epoch'] == receipt['epoch']
    assert receipt['status'] == 'confirmed' and receipt['request_id'] == body['request_id']
    assert body['pocket_slot'] == receipt['pocket_slot'] == 1
    assert body['expected_source'] == before['world']['pets']['1:1']
    assert before['world']['pets']['1:1']['variant'] == 1
    fee, gold = receipt['fee'], before['world']['player']['gold']
    assert type(fee) is int and 0 < fee <= 2611 and gold == 1719915
    assert body['expected_fee'] == fee and body['expected_gold'] == receipt['gold_before'] == gold
    assert after['world']['player']['gold'] == gold-fee
    service = body['expected_service']
    assert service == before['pet_revive_service']['service'] and service['resource'] == 28
    assert fee == (1024*service['tax_ratio_raw']+50)//100
    final = steps['before_normal_close']
    assert final['epoch'] > epoch and final['world']['player']['gold'] == gold-fee
    assert stable_world(before['world']) == stable_world(after['world']) == stable_world(final['world'])
    history_path = ROOT/'docs/evidence/t639-map023-npc-actual01/report.json'
    assert sha(history_path)=='65324162a425de6ec5aa7fc36740a70bab525b30a6dac84f6018de9acce44cc1'
    historical = read(history_path)
    base = next(x['state'] for x in historical['steps'] if x['step']=='before_normal_close')
    shared.cross_entry_pets(base['world']['pets'], before['world']['pets'])
    assert stable_world(base['world']) == stable_world(before['world'])
    for key, old in before['world']['pets'].items():
        live, saved = after['world']['pets'][key], final['world']['pets'][key]
        shared.validate_pet(key, saved)
        a, b = bytes.fromhex(old['record_hex']), bytes.fromhex(saved['record_hex'])
        allowed = {96,97,98,99} | ({30} if key=='1:1' else set())
        assert all(a[i]==b[i] for i in range(120) if i not in allowed)
        assert pet_fields(live) == pet_fields(saved)
        if key=='1:1':
            assert a[30]==1 and b[30]==0 and live['variant']==0
            assert old['stats'][10:12]==old['stats'][12:14]
        else:
            assert old == live
    raw = [json.loads(v) for v in (FOLDER/'transition-packets.ndjson').read_text().splitlines()]
    models = {e: PetLifecycle(e) for e in entries}
    counts, intent, observed_gold, actual_order = {}, None, gold, []
    for seq, row in enumerate(raw, 1):
        e, b = row['epoch'], bytes.fromhex(row['data'])
        assert e in entries
        op, world = b[0], entries[e]['world']
        assert op in (0x43,0x66,0x67,0x68,0x6a,0x6b,0x6c,0x6d,0x6e,
                      0x70,0x77,0x78,0x9c,0xa4,0xb0,0xbe)
        counts[e,op] = counts.get((e,op),0)+1
        if op==0x66:
            value = map_entry(b,row['received_ms']); player=value['player']
            player.update(hp=player['stats'][10],max_hp=player['stats'][12])
            assert value['map']==world['map'] and player==world['player']
        elif op==0x67:
            models[e].apply(b,e,seq)
        elif op==0x68:
            assert inventory_entry(b)==world['inventory']==final['world']['inventory']
        elif op==0x43:
            assert parse_quest_snapshot(b)==world['quests']=={'1':2,'2':2}
        elif op==0x9c:
            assert e==epoch and b==bytes((0x9c,service['npc'],0,service['tax_ratio_raw']))
        elif op in (0xbe,0xa4):
            assert e==epoch
            pre=models[e]
            if intent is None:
                assert op==0xbe and _rows(pre.snapshot()['records'])==before['world']['pets']
                intent=PetReviveIntent(body['request_id'],1,pre,
                    expected_source=pre.snapshot()['records']['1:1'],service=service,
                    expected_service=service,fee=fee,gold=gold,sequence=seq-1)
                assert intent.public()=={k:receipt[k] for k in intent.public()}
            # Lifecycle updates replace immutable records; its PetView contains
            # mappingproxy fields and follows the production shallow-copy API.
            post=copy(pre)
            new_gold=gold_update(b) if op==0xbe else observed_gold
            if op==0xa4:
                assert b==bytes((0xa4,1)); post.apply(b,e,seq)
            outcome=intent.observe(b,pre,post,e,seq,gold_before=observed_gold,gold_after=new_gold)
            assert outcome==(None if op==0xbe else 'confirmed')
            models[e],observed_gold=post,new_gold;actual_order.append(op)
    assert actual_order==[0xbe,0xa4] and observed_gold==gold-fee
    assert counts[epoch,0x9c]==1
    for e,state in entries.items():
        assert counts[e,0x66]==counts[e,0x68]==counts[e,0x43]==1 and counts[e,0x67]==6
        expected=after if e==epoch else state
        assert _rows(models[e].snapshot()['records'])==expected['world']['pets']
    posts=[x['path'] for x in r['requests']]
    assert posts.count('/api/pets/revive/one')==posts.count('/api/pets/revive/open')==1
    assert posts.count('/api/login')==posts.count('/api/characters/select')==posts.count('/api/resync')==posts.count('/api/logout')==1
    assert set(posts)<={'/api/login','/api/characters/select','/api/move','/api/resync','/api/logout',
        '/api/pets/revive/open','/api/pets/revive/close','/api/pets/revive/one'}
    assert after['packet_counts']['zone:send:159']==1 and before['packet_counts'].get('zone:send:159',0)==0
    movements=[json.loads(v) for v in (FOLDER/'movement-events.ndjson').read_text().splitlines()]
    assert len(movements)==len(r['walks'])==posts.count('/api/move')
    for walk,event in zip(r['walks'],movements):
        assert walk['actual_wire_update']==event and event in r['events']
        assert event['type']=='wire_update' and event['slot']==0 and event['target']==walk['plan']['target']
        assert event['epoch']==walk['epoch'] and event['position_valid'] is True
        assert not event.get('position_requires_resync')
    counts_before_resync=steps['before_resync']['packet_counts']
    assert counts_before_resync['zone:send:114']==counts_before_resync['zone:receive:117']==len(movements)
    identity=r['close_identity']
    shared.offline(terminal,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
    strip_clock=lambda value:{k:v for k,v in value.items() if k!='bridge_ms'}
    assert strip_clock(terminal)==strip_clock(r['terminal_state']) and terminal['epoch']==final['epoch']+1
    return dict(status='verified_actual_paid_revive_and_reentry',source_commit=r['source_commit'],
        source_digest=r['source_digest'],
        report_sha256=sha(FOLDER/'report.json'),terminal_sha256=sha(TERMINAL),
        raw_sha256=sha(FOLDER/'transition-packets.ndjson'),raw_packets=len(raw),
        movement_events_sha256=sha(FOLDER/'movement-events.ndjson'),actual_moves=len(movements),
        source_files_verified=len(r['source_sha256']),offline_epoch=terminal['epoch'],
        paid_revive_confirmed=True,authoritative_BE_then_A4_verified=True,
        recovered_new_entry_verified=True,normal_offline_verified=True,
        complete_protected_assets_verified=True,complete_final_public_snapshot_verified=True,
        no_unresolved_economic_result=True,save_inspection_authorized=True,
        actual9F_send_counter=1,fee=fee,gold=gold-fee,target_slot=1,
        limits=['9F sending is evidenced by production API/codec/counter; no raw outgoing9F capture.',
            'Normal payment and subsequent refresh/reentry; no partial-payment cut or real refusal.',
            'SQL selected fields not yet inspected; no atomic/full-save or permanent pet identity claim.'])


if __name__=='__main__':
    proof=review()
    if sys.argv[1:]==['--write-proof']:
        (ROOT/'docs/evidence/t641-root-verification-01.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    else:
        assert not sys.argv[1:]
    print(proof['status'])
