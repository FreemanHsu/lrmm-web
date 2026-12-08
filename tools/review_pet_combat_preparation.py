"""Root review of immutable T616 actual01; no game connection or action replay."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests/browser'))
import test_pet_combat_preparation_live as d
from entry import map_entry
from gameplay import inventory_entry, inventory_delta
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from quest_state import parse_quest_snapshot

FOLDER = ROOT / 'docs/evidence/t616-pet-preparation-actual01'
REPORT_SHA = 'f3d421a4b04b339d2264d0fb3ef4f9a8978c75504b479df549b5706781233728'

def review():
    r = d.read(FOLDER / 'report.json')
    terminal_path = ROOT / 'docs/evidence/t616-offline-final-state-01.json'
    t = d.read(terminal_path)
    assert d.sha(FOLDER / 'report.json') == REPORT_SHA
    assert r['status'] == 'failed' and r['error'] == {'type':'AssertionError','message':'Active new67 differs outside prior exact semantic projection/T37396..99'}
    assert r['actual_game_server'] and r['real_browser'] and not r['synthetic_events'] and not r['errors']
    assert r['source_verified_before'] and r['source_digest'] == d.digest(r['source_sha256'])
    assert r['ended_offline'] and not r['root_action_required']
    tracked = set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
    for path, expected in r['source_sha256'].items():
        actual = hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+path],cwd=ROOT)).hexdigest() if path in tracked else d.sha(ROOT/path)
        assert actual == expected, path
        if '--write-proof' in sys.argv: assert d.sha(ROOT/path) == expected, path
    for path, expected in r['static_sha256'].items(): assert d.sha(ROOT/'web'/path) == expected
    for shot in r['screenshots']: assert d.sha(FOLDER/shot['file']) == shot['sha256']
    steps = {x['step']:x['state'] for x in r['steps']}
    entry, before, recovered = (steps[k] for k in ('entry_223','before_resync','before_owned_cleanup'))
    assert before['epoch'] == 223 and recovered['epoch'] == 224
    for action in r['actions']:
        req = [x for x in r['requests'] if x['path'] == action['path']]
        assert len(req) == 1 and action['ui_verified']
        result = d.confirmation(action['before'],action['after'],req[0]['body'],action['path'],r['events'])
        assert all(action[k] == v for k,v in result.items())
    assert [x['path'] for x in r['actions']] == list(d.ACTIONS)
    assert [x['path'] for x in r['cancellations']] == list(d.ACTIONS)
    for x in r['cancellations']:
        assert x['zero_post']
        d.same_assets(d.public(x['before']),d.public(x['after']),d.rows_between(x['before'],x['after'],r['events']))
    assert r['budget']['counts'] == {p:1 for p in (d.LOGIN,d.SELECT,*d.ACTIONS,d.RESYNC,d.LOGOUT)}
    assert len(r['requests']) == 7
    rows = [json.loads(x) for x in (FOLDER/'transition-packets.ndjson').read_text().splitlines()]
    allowed = {0x43,0x66,0x67,0x68,0x6a,0x6c,0x6d,0x78,0x85,0xa4,0x8f,0xbc,0xbd}
    lifecycle = {epoch:PetLifecycle(epoch) for epoch in (223,224)}
    inventory, counts, vitals, deltas = {}, {}, [], []
    for seq,row in enumerate(rows,1):
        epoch,body = row['epoch'],bytes.fromhex(row['data'])
        assert epoch in lifecycle and body[0] in allowed and set(row) == {'epoch','received_ms','data'}
        op = body[0]; key = f'{epoch}:{op:02x}'; counts[key] = counts.get(key,0)+1
        state = entry if epoch == 223 else recovered
        if op == 0x66:
            player = map_entry(body,row['received_ms'])['player']; player.update(hp=player['stats'][10],max_hp=player['stats'][12])
            assert player == state['world']['player']
        if op == 0x43: assert parse_quest_snapshot(body) == state['world']['quests'] == {'1':2,'2':1}
        if op == 0x68:
            inventory[epoch] = inventory_entry(body)
            assert inventory[epoch] == state['world']['inventory']
        if op == 0x85:
            slot,item = inventory_delta(body); deltas.append([slot,item])
            if item is None: del inventory[epoch]['pocket'][str(slot)]
            else: inventory[epoch]['pocket'][str(slot)] = item
        if op in (0x67,0xa4,0x8f) or (op in (0xbc,0xbd) and body[1] < 3 and counts.get(f'{epoch}:66')):
            lifecycle[epoch].apply(body,epoch,seq)
        if op == 0xbd and body[1] == 3:
            assert epoch == 223 and body[2] == 10; vitals.append(int.from_bytes(body[3:5],'little'))
    assert len(rows) == 65 and vitals == [12,44]
    assert [x[0] for x in deltas] == [12,2] and deltas[0][1] is None and deltas[1][1]['count'] == 9
    for epoch,state in ((223,before),(224,recovered)):
        assert inventory[epoch] == state['world']['inventory']
        assert _rows(lifecycle[epoch].snapshot()['records']) == state['world']['pets']
        assert [counts.get(f'{epoch}:{op}',0) for op in ('66','67','68','43')] == [1,6,1,1]
    assert counts['223:a4'] == counts['223:8f'] == 1
    old, new = before['world']['pets']['0:0'], recovered['world']['pets']['0:0']
    raw = bytearray.fromhex(old['origin']['record_hex']); raw[:2] = bytes((0,0));raw[30] = old['variant'];raw[61] = old['budget']
    raw[62:90] = struct.pack('<14H',*old['stats']);raw[100] = old['synergy']
    for offset,value in zip((104,110,116),old['equipment_durations']):raw[offset:offset+4] = value.to_bytes(4,'little')
    actual = bytes.fromhex(new['record_hex']); differences = [i for i,(a,b) in enumerate(zip(raw,actual)) if a != b]
    assert differences == [61,96,97] and old['budget'] == 3 and new['budget'] == 0
    # Explicitly check all other fields with the old strict comparator. Only a
    # local expectation copy changes; raw origins and the failed report stay intact.
    expected = deepcopy(before);expected['world']['pets']['0:0']['budget'] = 0
    d.recovery_assets(expected,recovered,r['events'])
    assert before['world']['player']['hp'] == recovered['world']['player']['hp'] == 44
    assert recovered['world']['player']['gold'] == 282476
    assert recovered['world']['player']['cell'] == [180,145]
    d.owner(recovered,224,1)
    d.b.offline(t,225,attempt=224,zones=1,retry=1)
    assert {k:v for k,v in t.items() if k!='bridge_ms'} == {k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
    return dict(status='verified_preparation_with_active_budget_reentry',report_sha256=REPORT_SHA,
        terminal_sha256=d.sha(terminal_path),source_commit=r['source_commit'],source_digest=r['source_digest'],
        source_files_verified=len(r['source_sha256']),raw_packets=len(rows),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),
        packet_counts=counts,actions_confirmed=[x['path'] for x in r['actions']],full_other_assets_verified=True,
        no_unresolved_economic_result=True,normal_close=True,offline_epoch=225,recovered_step='before_owned_cleanup',
        preparation_confirmed=True,reentry_verified=True,owned_cleanup_close_verified=True,source_verified_after=True,
        baseline_step='before_owned_cleanup',baseline_state_sha256=d.digest(recovered),
        active_origins=dict(before=old['origin']['raw_hash'],after=new['origin']['raw_hash']),
        original_report_status='failed',raw_record_differences=differences,
        budget=dict(before=3,after=0,meaning='Pocket base H+4c vs active67 current B+4c1; not a persisted-asset equality field',
                    evidence=['docs/tasks/T270-pet-recall-confirmation.md','docs/tasks/T129-pet-actor-integration.md'],
                    boundary='No movement with recovered budget0 verified by this preparation'),
        final_state=dict(map='023',cell=[180,145],hp=44,gold=282476,scroll8115=9,potion3704=0,active_pets=1,pocket_pets=5),
        limitations=['No new SQL, combat, natural357 or crash-durability proof','Original failed report preserved; this root review qualifies the strict comparator assumption'])

if __name__ == '__main__':
    proof = review()
    if sys.argv[1:] == ['--write-proof']:
        (ROOT/'docs/evidence/t616-root-verification-01.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    else: assert not sys.argv[1:]
    print(proof['status'])
