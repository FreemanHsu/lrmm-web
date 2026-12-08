"""Offline root acceptance: exact T799 actual03 (default), or T810 --map114.

Only reads evidence/source files and git objects; never opens the game/network.
A successful report is required. Source archives must retain original relative
paths; every byte is checked, including generated assets. No hash normalization.
"""
import argparse
import base64
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests/browser'), str(ROOT / 'gateway')]
from test_map113_live import MODES, assets, box, current
from live_owned_session import source_hashes
from test_pet_heal_live import writes
from test_fireball_live import differences
from protocol import decode_update
from entry import map_entry


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, stderr=subprocess.DEVNULL)


def verify_sources(report, mode, source_root=None):
    """Exact source membership plus current/archive/recorded-commit byte identity."""
    commit = report['source_commit']
    require(re.fullmatch(r'[0-9a-f]{40}', commit), 'Explicit full source commit required')
    require(git('rev-parse', commit + '^{commit}').decode().strip() == commit, 'Source commit unavailable')
    recorded = report['source_sha256']
    if mode == '113':
        # Historical schema/membership is anchored to the immutable original.
        original = ROOT / 'docs/evidence/t799-map113-actual03/report.json'
        require(sha(original) == HISTORICAL_REPORT_SHA, 'Historical source manifest changed')
        expected = set(json.loads(original.read_text())['source_sha256'])
    else:
        expected = set(source_hashes(MODES[mode]['extra']))
    require(set(recorded) == expected, 'Incomplete or unexpected source fingerprint membership')
    matches = {}
    for name, digest in sorted(recorded.items()):
        require(re.fullmatch(r'[0-9a-f]{64}', digest), 'Invalid source fingerprint')
        rel = Path(name)
        require(not rel.is_absolute() and '..' not in rel.parts, 'Unsafe source member')
        blob = None
        try:
            blob = git('show', commit + ':' + name)
        except subprocess.CalledProcessError:
            pass  # Generated cache is intentionally untracked; still exact-hashed.
        require(blob is not None or name in GENERATED_TOP or name.startswith('web/maps/'),
                'Source missing from recorded commit: ' + name)
        if mode == '114' and blob is not None:
            require(hashlib.sha256(blob).hexdigest() == digest,
                    'Tracked source must be frozen in recorded commit: ' + name)
        candidates = ([('archive', source_root / rel)] if source_root else []) + [('current', ROOT / rel)]
        for origin, path in candidates:
            if path.is_file() and not path.is_symlink() and sha(path) == digest:
                matches[name] = origin
                break
        else:
            require(blob is not None and hashlib.sha256(blob).hexdigest() == digest,
                    'Exact source bytes unavailable: ' + name)
            matches[name] = 'recorded_commit'
    return matches


def check_assets(label, before, after):
    elapsed = after['bridge_ms'] - before['bridge_ms']
    require(math.isfinite(elapsed) and elapsed >= 0, 'Invalid asset elapsed time')
    seconds = math.ceil(elapsed / 1000) + 3
    left, right = assets(before['world']), assets(after['world'])
    left.pop('map'); right.pop('map')  # The separate route/66 checks own map identity.
    delta = differences(left, right)
    for d in delta:
        path, old, new = d['path'], d['before'], d['after']
        if re.fullmatch(r'/inventory/(pocket|equipment)/[^/]+/duration', path):
            require(type(old) is int and type(new) is int and 0 <= new <= old and old-new <= seconds,
                    'Unexpected item time difference: ' + path)
        elif re.fullmatch(r'/pets/[^/]+/equipment_durations', path):
            require(type(old) is list and type(new) is list and len(old) == len(new)
                    and all(type(a) is int and type(b) is int and 0 <= b <= a and a-b <= seconds
                            for a, b in zip(old, new)), 'Unexpected pet item time difference')
        elif path == '/player/stats' or re.fullmatch(r'/pets/[^/]+/stats', path):
            require(len(old) == len(new) == 14 and all(old[i] == new[i] for i in range(14) if i not in (10, 11))
                    and all(type(old[i]) is int and type(new[i]) is int and old[i] <= new[i] <= new[i+2]
                            for i in (10, 11)), 'Unexpected vital/stat difference: ' + path)
            if path.startswith('/pets/'):
                key = path.split('/')[2]
                require(left['pets'][key]['storage'] == 0, 'Stored pet vital change needs review')
        elif path in ('/player/hp', '/player/mp'):
            i = 10 if path.endswith('/hp') else 11
            require(old == left['player']['stats'][i] and new == right['player']['stats'][i]
                    and old <= new <= right['player']['stats'][i+2], 'Unexpected owner vital difference')
        else:
            raise ValueError('Unexplained full asset difference: ' + path)
    return dict(scope=label, differences=delta, maximum_elapsed_seconds=seconds, all_other_fields_equal=True)


def verify_report(r, raw, mode='113'):
    """Pure evidence checks, also used for in-memory corruption negatives."""
    config = MODES[mode]; target = config['target']; returned = config['returned']
    require(r['status'] == 'observed_map'+target+'_roundtrip_requires_asset_review'
            and r['actual_game_server'] is True and r['synthetic_events'] is False
            and r['source_hashes_stable'] is True and not r['errors']
            and not r.get('failure') and not r.get('cleanup_error'), 'Successful actual source report required')
    steps = {x['step']: x['state'] for x in r['steps']}
    labels = Counter(x['step'] for x in r['steps'])
    require(all(n == 1 or (mode == '114' and name == 'entered_113' and n == 2)
                for name, n in labels.items()), 'Duplicate snapshot label')
    start = steps['fresh_assets']; final = steps['final_assets']; recovered = steps['recovered_assets']
    before = steps['before_refresh']; after = steps['after_refresh']
    require(start['world']['map'] in config['starts'], 'Wrong fresh starting map')
    online = [x for x in r['steps'] if x['state'].get('world') is not None]
    require(online[0]['step'] == 'fresh_assets' and online[-1]['step'] == 'final_assets', 'Incomplete snapshot sequence')
    require(all(a['state']['bridge_ms'] <= b['state']['bridge_ms'] for a, b in zip(r['steps'], r['steps'][1:])), 'Unordered snapshots')
    require(0 <= final['bridge_ms'] - start['bridge_ms'] <= config['max_seconds'] * 1000, 'Time budget exceeded')
    require(writes(start) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Fresh entry replayed commands')
    for item in online:
        current(item['state'], config['gates'])
        require(set(writes(item['state'])) <= {'zone:send:100', 'zone:send:105', 'zone:send:114'}, 'Unexpected game write')
        check_assets(item['step'], start, item['state'])
    require(r['refresh_zero_POST'] is True and before['epoch'] == after['epoch']
            and before['transport'] == after['transport'] and writes(before) == writes(after)
            and before['retry'] == after['retry'], 'Refresh changed transport or replayed a command')
    require(r['recovery_no_replay'] is True and recovered['epoch'] == after['epoch'] + 1
            and recovered['retry'] == after['retry'] + 1 and recovered['world']['map'] == target
            and before['world']['map'] == after['world']['map'] == target
            and writes(recovered) == {'zone:send:100': 1, 'zone:send:105': 1}
            and recovered['transport']['last_close']['complete'] is True, 'Recovery must only send64/69')
    owner = next(v for v in after['latest'] if v['slot'] == 0)
    require(recovered['world']['player']['cell'] == owner['target'], 'Recovery changed actual interior position')
    terminal = r['terminal_state']
    require(r['ended_offline'] is True and r['normal_close_verified'] is True
            and terminal['epoch'] == final['epoch'] + 1 and terminal['phase'] == 'offline'
            and terminal['connected'] is False and terminal['world'] is None
            and terminal['transport']['zone_connections'] == 0
            and terminal['transport']['last_close']['complete'] is True
            and writes(terminal) == writes(final), 'Complete normal logout required')
    requests = r['requests']; counts = Counter(q['path'] for q in requests)
    total = r['moves_total']
    require(type(total) is int and 1 <= total <= config['max_moves']
            and counts == {'/api/login': 1, '/api/characters/select': 1, '/api/move': total, '/api/resync': 1, '/api/logout': 1}
            and all(q['http_status'] == 200 for q in requests), 'Exact finite HTTP intents required')
    require(requests[0]['path'] == '/api/login' and requests[0]['body'] == {'select_character': True}
            and requests[1]['path'] == '/api/characters/select' and requests[-1]['path'] == '/api/logout'
            and requests[-1]['body'] == {}, 'Normal login/select/logout sequence required')
    selected = requests[1]['body']; roster = steps['login_roster']; gateway = steps['login_gateway']
    require(gateway['phase'] == 'offline' and gateway['world'] is None and not gateway['connected']
            and selected == dict(epoch=start['epoch'], selection_id=roster['character_selection']['selection_id'], slot=0, name='arlen1707')
            and roster['epoch'] == start['epoch'] == gateway['epoch']+1, 'Fresh owned selection missing')
    require(any(c['slot'] == 0 and c['name'] == 'arlen1707' and c['status'] == 0
                for c in roster['character_selection']['characters']), 'Owned roster missing')
    require(all(type(row['epoch']) is int and type(row['received_ms']) in (int, float)
                and math.isfinite(row['received_ms']) and re.fullmatch(r'(?:[0-9a-f]{2})+', row['data'])
                for row in raw), 'Malformed raw packet')
    require(all(a['received_ms'] <= b['received_ms'] for a,b in zip(raw, raw[1:])), 'Unordered raw packets')
    members = {json.dumps(row, sort_keys=True) for row in raw}
    def proof(rows):
        require(rows and all(json.dumps(row, sort_keys=True) in members for row in rows), 'Proof absent from raw archive')
    def entry(rows, state):
        proof(rows)
        decoded = [map_entry(bytes.fromhex(row['data']), row['received_ms']) for row in rows
                   if row['epoch'] == state['epoch'] and row['data'].startswith('66')]
        require(len(decoded) == 1 and decoded[0]['map'] == state['world']['map']
                and decoded[0]['player']['cell'] == state['world']['player']['cell']
                and decoded[0]['player']['name'] == 'arlen1707', 'Actual66 map/position missing')
    entry([row for row in raw if row['epoch'] == start['epoch'] and row['data'].startswith('66')], start)
    entry(r['recovery_raw66'], recovered)
    events = [x for x in online if x['step'].startswith(('move_', 'entered_'))]
    require(len(events) == total and len(r['moves']) + len(r['transitions']) == total, 'Movement snapshot/proof count differs')
    actions = [q for q in requests[2:-1]]
    move_index = transition_index = 0; previous = start; route = [start['world']['map']]
    expected_map = start['world']['map']; expected_epoch = start['epoch']; stage_counts = Counter()
    event_index = 0; recovered_once = False
    used_request_ids = set()
    for action in actions:
        if action['path'] == '/api/resync':
            require(not recovered_once and previous['epoch'] == before['epoch'] == expected_epoch
                    and action['body'] == {'epoch': expected_epoch} and expected_map == target,
                    'Resync sequence differs')
            require(stage_counts['interior'] >= 1, 'Actual interior movement missing')
            require(writes(before) == writes(previous) and before['latest'] == after['latest']
                    and previous['bridge_ms'] <= before['bridge_ms'] <= after['bridge_ms'] <= recovered['bridge_ms'],
                    'Refresh/recovery snapshot boundary differs')
            previous = recovered; expected_epoch += 1; recovered_once = True
            continue
        require(action['path'] == '/api/move', 'Unexpected action')
        item = events[event_index]; event_index += 1; state = item['state']; body = action['body']
        require(body['epoch'] == expected_epoch == previous['epoch'], 'Move epoch differs')
        actors = body['actors']; latest = {a['slot']: a for a in previous['latest']}
        require([a['slot'] for a in actors] == sorted(latest) and len(actors) == len(latest)
                and all(a['generation'] == latest[a['slot']]['generation'] for a in actors), 'Complete current party intent required')
        window = [row for row in raw if row['epoch'] == expected_epoch
                  and previous['bridge_ms'] <= row['received_ms'] <= state['bridge_ms']]
        for actor in actors:
            observed = [(row, decode_update(bytes.fromhex(row['data']))) for row in window]
            matching = [(row, u) for row,u in observed if u and u['slot'] == actor['slot'] and u['target'] == actor['target']]
            require(len(matching) == 1, 'Unique actual75/76 party target missing')
            if item['step'].startswith('move_'):
                current_motion = next(a for a in state['latest'] if a['slot'] == actor['slot'])
                row, decoded = matching[0]
                require(all(current_motion[k] == decoded[k] for k in ('cell', 'target', 'deadline'))
                        and current_motion['received_ms'] == row['received_ms']
                        and (actor['slot'] == 0 or current_motion['budget'] == decoded['budget']), 'Raw motion/snapshot mismatch')
        stage = 'return' if recovered_once else ('interior' if expected_map == target else expected_map)
        stage_counts[stage] += 1
        if item['step'].startswith('move_'):
            require(item['step'] == 'move_'+str(event_index), 'Movement serial differs')
            move = r['moves'][move_index]; move_index += 1
            require(move['plan']['body'] == body and move['reply']['epoch'] == expected_epoch
                    and state['epoch'] == expected_epoch and state['world']['map'] == expected_map, 'Movement report/intent differs')
            request_id = move['reply']['request_id']
            require(request_id not in used_request_ids, 'Repeated movement request id'); used_request_ids.add(request_id)
            for actor in actors:
                motion = next(a for a in state['latest'] if a['slot'] == actor['slot'])
                require(motion.get('request_id') == request_id and motion['target'] == actor['target']
                        and motion['generation'] == actor['generation'], 'Current actor feedback missing')
            proof(move['proof'])
            require(any(row in window and (u := decode_update(bytes.fromhex(row['data'])))
                        and u['slot'] == 0 and u['target'] == actors[0]['target'] for row in move['proof']), 'Owner75 proof missing')
            require(writes(state) == writes(previous) | {'zone:send:114': writes(previous).get('zone:send:114', 0)+1}, 'Movement write count differs')
        else:
            transition = r['transitions'][transition_index]; transition_index += 1
            attr, bounds, destination, arrival = config['gates'][expected_map]
            record = transition['transition']; owner_target = next(a['target'] for a in actors if a['slot'] == 0)
            metadata = base64.b64decode(previous['world']['map_collision']['metadata_b64'], validate=True)
            at = 2*(owner_target[0]*256+owner_target[1])
            require(box(owner_target, bounds) and int.from_bytes(metadata[at:at+2], 'little') == attr, 'Gate requires actual attribute and bounds')
            require(transition['before_epoch'] == expected_epoch and transition['after_epoch'] == expected_epoch+1
                    and transition['gate'] == attr and record['previous_epoch'] == expected_epoch
                    and record['epoch'] == state['epoch'] == expected_epoch+1
                    and record['from_map'] == expected_map and record['to_map'] == state['world']['map'] == destination
                    and record['cell'] == state['world']['player']['cell'] and box(record['cell'], arrival)
                    and item['step'] == 'entered_'+destination and state['retry'] == previous['retry'], 'Actual gate/layer sequence differs')
            require(record in state['transitions']
                    and previous['bridge_ms'] <= record['started_ms'] <= record['completed_ms'] <= state['bridge_ms'],
                    'Transition snapshot/time binding missing')
            entry(transition['proof'], state)
            require(any(row in window and row['data'][:2] in ('b0','b1') for row in raw), 'Actual B0/B1 missing')
            delta = lambda k: state['packet_counts'].get(k,0)-previous['packet_counts'].get(k,0)
            require(delta('zone:receive:102') == delta('zone:send:105') == 1
                    and delta('zone:send:114') == 1 and delta('zone:send:100') == 0
                    and delta('zone:receive:176')+delta('zone:receive:177') >= 1, 'Gate packet barrier missing')
            expected_epoch += 1; expected_map = destination; route.append(destination)
        previous = state
    expected_route = [start['world']['map']]
    for map_id, _ in config['approach']:
        if expected_route[-1] == map_id: expected_route.append(config['gates'][map_id][2])
    expected_route.append(returned)
    require(route == expected_route and recovered_once and final['world']['map'] == expected_map == returned
            and final['epoch'] == expected_epoch and final['world']['player']['cell'] == previous['world']['player']['cell']
            and writes(final) == writes(previous) and final['retry'] == previous['retry'], 'Finite roundtrip incomplete')
    limits = dict(config['approach'], interior=4, **{'return': 12})
    require(all(count <= limits[stage] for stage,count in stage_counts.items()), 'Route segment budget exceeded')
    require(sum(row['data'].startswith('66') for row in raw) == len(r['transitions'])+2
            and {row['epoch'] for row in raw} == set(range(start['epoch'], final['epoch']+1)), 'Unexpected or missing raw entry/epoch')
    require(sum(row['data'].startswith('75') for row in raw) == total
            and sum(row['data'].startswith('76') for row in raw)
            == sum(len(q['body']['actors'])-1 for q in requests if q['path'] == '/api/move'),
            'Unaccounted actual75/76 packets')
    checks = [check_assets('roundtrip', start, final), check_assets('recovery', before, recovered)]
    require(r['asset_differences'] == differences(assets(start['world']), assets(final['world']))
            and r['recovery_asset_differences'] == differences(assets(after['world']), assets(recovered['world'])), 'Asset summary differs from complete snapshots')
    if mode == '113':
        require([(steps[k]['epoch'], steps[k]['world']['map']) for k in ('fresh_assets','entered_113','recovered_assets','final_assets')]
                == [(410,'111'),(411,'113'),(412,'113'),(413,'111')]
                and counts['/api/move'] == 16 and len(r['moves']) == 14 and len(r['transitions']) == 2
                and recovered['world']['player']['cell'] == [127,220]
                and final['world']['player']['cell'] == [173,26], 'T799 actual03 historical identity differs')
    return dict(status='verified_actual_map'+target+'_roundtrip_refresh_recovery_and_assets',
                request_counts=dict(counts), moves=total, transitions=len(r['transitions']), route=route,
                final_epoch=terminal['epoch'], final_map=returned, final_cell=final['world']['player']['cell'],
                gold=final['world']['player']['gold'], assets=checks, stage_move_counts=dict(stage_counts),
                party_raw75_76_verified=True,
                limits=['Finite original map route and normal party movement only; screenshots require human visual review.',
                        'No Windows comparison, NPC business, combat or complete-map acceptance claim.',
                        'No separate SQL/crash persistence proof; ordinary normal logout is observed.'])


GENERATED_TOP = {'web/' + name for name in (
    'animations.js', 'avatar-assets.js', 'effect-assets.js', 'game-catalog.js',
    'gameplay-assets.js', 'npc-assets.js', 'npc-marked-assets.js',
    'runtime-calibration.js', 'world-data.js')}

HISTORICAL_REPORT_SHA = '7dcb1699dbdb3bead37f1c22b26fb656686df6832d87880d213281b73a35b1bd'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-root', type=Path, help='Exact archived files with original relative paths')
    parser.add_argument('--map114', action='store_true')
    args = parser.parse_args(); folder = args.input.resolve(); out = args.output.resolve()
    require(folder.parent == ROOT/'var' and out.parent == ROOT/'var' and not out.exists(), 'Dedicated private paths required')
    source_root = args.source_root.resolve() if args.source_root else None
    if source_root:
        require(source_root.is_relative_to(ROOT/'var') and source_root.is_dir(), 'Private source archive required')
    report = json.loads((folder/'report.json').read_text())
    require(sha(folder/'packets.ndjson') == report['raw_sha256'], 'Raw archive changed')
    raw = [json.loads(line) for line in (folder/'packets.ndjson').read_text().splitlines()]
    mode = '114' if args.map114 else '113'
    sources = verify_sources(report, mode, source_root)
    result = verify_report(report, raw, mode)
    expected_shots = ['entered_'+mode, 'interior_'+mode, 'refreshed_'+mode, 'recovered_'+mode, 'returned_'+MODES[mode]['returned']]
    require(report['screenshots'] == [s+'.png' for s in expected_shots]
            and [v['step'] for v in report['views']] == expected_shots, 'Required screenshots/views missing')
    screenshots = {name: sha(folder/name) for name in report['screenshots']}
    result.update(source_commit=report['source_commit'], source_files_verified=len(sources), source_matches=sources,
                  report_sha256=sha(folder/'report.json'), raw_sha256=report['raw_sha256'], raw_rows=len(raw), screenshots=screenshots,
                  verifier_sha256=sha(Path(__file__)))
    with out.open('x') as stream: stream.write(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k: result[k] for k in ('status','source_files_verified','raw_rows','final_epoch')}))


if __name__ == '__main__':
    main()
