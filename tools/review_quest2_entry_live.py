"""Offline bounded review of failed T605 route and root-owned final closure.

Preserves the failed report: proves only 24 moves and authenticated017 entry,
not quest acceptance,017 browser rendering, persistence or recovery.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from entry import map_entry
from gameplay import inventory_entry
from pet_view import PetView
from quest_state import parse_quest_snapshot
from storage_pet import matches_transfer_record


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review():
    folder = ROOT / 'docs/evidence/t605-quest2-accept-live-01'
    report_path = folder / 'report.json'
    before_path = ROOT / 'docs/evidence/t605-before-root-owned-close.json'
    terminal_path = ROOT / 'docs/evidence/t605-offline-final-state.json'
    r, s, terminal = [json.loads(p.read_text()) for p in (report_path, before_path, terminal_path)]
    assert r['status'] == 'failed' and r['actual_game_server'] and not r['synthetic_events']
    assert r['error']['message'] == 'B1 route observed; root action required'
    assert not r['ended_offline'] and r['root_action_required'] and not r['errors']
    assert r['budget']['counts'] == {'/api/login': 1, '/api/characters/select': 1, '/api/move': 24}
    assert [x['path'] for x in r['requests']].count('/api/quests/action') == 0
    tracked = set(subprocess.check_output(['git', 'ls-files'], cwd=ROOT, text=True).splitlines())
    for path, expected in r['source_sha256'].items():
        actual = (hashlib.sha256(subprocess.check_output(['git', 'show', r['source_commit'] + ':' + path], cwd=ROOT)).hexdigest()
                  if path in tracked else sha(ROOT / path))
        assert actual == expected, path
    for path, expected in r['static_sha256'].items():
        assert sha(ROOT / 'web' / path) == expected, path
    for item in r['screenshots']:
        assert sha(folder / item['file']) == item['sha256']
    baseline = json.loads((ROOT / 'docs/evidence/t592-quest-submit-live-01/report.json').read_text())
    old = next(x['state']['world'] for x in baseline['steps'] if x['step'] == 'before_normal_close')
    world = s['world']
    assert (s['epoch'], s['retry'], s['phase'], s['ready'], world['map']) == (198, 0, 'online', True, '017')
    assert world['player']['cell'] == [37, 136] and world['quests'] == {'1': 2}
    for key in ('inventory', 'skills', 'skill_points', 'pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete'):
        assert old[key] == world[key], key
    ignore = {'cell', 'entity_id'}
    assert {k:v for k,v in old['player'].items() if k not in ignore} == {k:v for k,v in world['player'].items() if k not in ignore}
    assert set(old['pets']) == set(world['pets'])
    differences = {}
    for key, previous in old['pets'].items():
        current = world['pets'][key]
        assert matches_transfer_record(previous['record_hex'], current['record_hex'])
        exclude = {'origin', 'record_hex', 'raw_hash'}
        assert {k:v for k,v in previous.items() if k not in exclude} == {k:v for k,v in current.items() if k not in exclude}
        before, after = bytes.fromhex(previous['record_hex']), bytes.fromhex(current['record_hex'])
        offsets = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
        assert offsets == [96, 97, 98, 99]
        differences[key] = dict(offsets=offsets, before=before[96:100].hex(), after=after[96:100].hex())
    transport = s['transport']
    assert transport['zone_connections'] == 2 and transport['zone_port'] == 20168 and transport['last_close'] is None
    assert len(transport['handoffs']) == 1
    handoff = transport['handoffs'][0]
    assert handoff['from_port'] == 20167 and handoff['to_port'] == 20168 and handoff['authenticated_ms'] >= handoff['received_ms']
    assert [(x['from_map'], x['to_map'], x['epoch']) for x in s['transitions']] == [('057','003',197),('003','017',198)]
    assert s['transitions'][-1]['new_zone_connection'] is True
    counts = s['packet_counts']
    assert counts['zone:receive:117'] == counts['zone:send:114'] == 24
    assert counts['zone:receive:176'] == 2 and counts['zone:receive:177'] == 1
    assert counts['zone:send:100'] == 2 and counts['zone:send:105'] == 3
    assert not any(counts.get(k, 0) for k in ('zone:send:166','zone:receive:133','zone:receive:66'))
    wires = [e for e in r['events'] if e['type'] == 'wire_update']
    assert len(wires) == len(r['walks']) == 24
    for walk, event in zip(r['walks'], wires):
        assert walk['actual_wire_update'] == event and event['position_valid'] and not event.get('position_requires_resync')
        assert event['request_id'] == walk['response']['request_id'] and event['epoch'] == walk['epoch'] and event['target'] == walk['plan']['target']
    raw_path = folder / 'transition-packets-epochs196-198.ndjson'
    rows = [json.loads(line) for line in raw_path.read_text().splitlines()]
    entries, bags, quests, pets = [], [], [], {}
    for row in rows:
        assert set(row) == {'epoch','received_ms','data'} and row['epoch'] in (196,197,198)
        body, epoch = bytes.fromhex(row['data']), row['epoch']
        assert body[0] in (0x66,0x67,0x68,0x6a,0x6d,0x77,0xb0,0x6c,0x78,0x43)
        if body[0] == 0x66:
            entry = map_entry(body, row['received_ms']); entries.append([epoch,entry['map'],entry['player']['cell']])
            if epoch == 198:
                player = entry['player'];player.update(hp=player['stats'][10],max_hp=player['stats'][12]);assert player == world['player']
        elif body[0] == 0x68:
            assert inventory_entry(body) == old['inventory'];bags.append(epoch)
        elif body[0] == 0x43:
            assert parse_quest_snapshot(body) == {'1':2};quests.append(epoch)
        elif body[0] == 0x67:
            parsed = PetView.from_packet(body).public();key = str(parsed['view']['storage'])+':'+str(parsed['view']['slot'])
            pets.setdefault(epoch,{})[key] = body[1:].hex()
    assert entries == [[196,'057',[173,85]],[197,'003',[24,183]],[198,'017',[37,136]]]
    assert bags == quests == [196,197,198]
    for epoch, expected in ((196,old['pets']),(197,old['pets']),(198,world['pets'])):
        assert pets[epoch] == {k:v['record_hex'] for k,v in expected.items()}
    assert terminal['epoch'] == 199 and terminal['retry'] == 0 and terminal['phase'] == 'offline'
    assert not terminal['ready'] and not terminal['connected'] and terminal['world'] is None
    assert terminal['transport']['last_close'] == dict(epoch=196,complete=True,roles=['login','manager','zone','zone'])
    assert terminal['transport']['zone_connections'] == 0 and not terminal['transport']['handoffs']
    return dict(status='verified_partial_route_and_root_owned_close',source_commit=r['source_commit'],
        report_sha256=sha(report_path),before_close_sha256=sha(before_path),terminal_sha256=sha(terminal_path),
        raw_sha256=sha(raw_path),actual_game_server=True,original_report_status='failed',
        entry_verified=True,entries=entries,handoff=handoff,actual_movement_updates=24,
        movement_evidence='Current SSE75 and send/receive counts; raw75 and auth/B1 payload excluded by capture policy',
        inventory_gold_player_skills_unchanged=True,pet_functional_fields_unchanged=True,
        pet_original_bytes_differences=differences,pet_difference_basis='docs/tasks/T373-pet-reentry-timer.md; gateway/storage_pet.py matches_transfer_record',
        quest_actions=0,quest2_accepted=False,offline_epoch=199,closed_attempt=196,closed_zones=2,
        root_owned_close_verified=True,no_unresolved_economic_result=True,
        limitations=['Original T605 remains failed; no017 browser/render/movement or task2 action/recovery acceptance.',
                    'No SQL or permanent pet identity proof; raw records preserved, only packet96..99 differ.'])


if __name__ == '__main__':
    result = review()
    (ROOT / 'docs/evidence/t605-root-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(result['status'])
