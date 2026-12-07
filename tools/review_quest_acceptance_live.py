"""Offline root recheck of the fixed T569 actual run; no game/network actions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from entry import map_entry
from npc import npc_dialog
from quest_state import parse_quest_snapshot, parse_quest_update


def sha(data):
    return hashlib.sha256(data).hexdigest()


def review(directory):
    r = json.loads((directory / 'report.json').read_text())
    assert r['status'] == 'passed' and r['actual_game_server'] and not r['synthetic_events']
    assert r['source_commit'] == 'cda70de82f7360f0400f0656ddef38e1eccda800'
    tracked = 0
    for name, value in r['source_sha256'].items():
        result = subprocess.run(['git', 'show', r['source_commit'] + ':' + name],
                                cwd=ROOT, capture_output=True)
        if result.returncode == 0:
            assert sha(result.stdout) == value, name
            tracked += 1
        else:
            assert sha((ROOT / name).read_bytes()) == value, name
    for name, value in r['static_sha256'].items():
        assert sha((ROOT / 'web' / name).read_bytes()) == value, name
    steps = {x['step']: x['state'] for x in r['steps']}
    rows = [json.loads(x) for x in (directory / 'transition-packets-epochs166-167.ndjson').read_text().splitlines()]
    assert all(x['epoch'] in (166, 167) and set(x) == {'epoch', 'received_ms', 'data'} for x in rows)
    snapshots, updates, dialogs, entries = [], [], [], []
    for row in rows:
        data = bytes.fromhex(row['data']); epoch = row['epoch']
        assert data[0] in (0x66, 0x67, 0x68, 0x6a, 0x6d, 0x77, 0x42, 0x43, 0xa7)
        if data[0] == 0x43:
            snapshots.append([epoch, parse_quest_snapshot(data)])
        elif data[0] == 0x42:
            updates.append([epoch, parse_quest_update(data)])
        elif data[0] == 0xa7:
            dialogs.append(npc_dialog(data))
        elif data[0] == 0x66:
            parsed = map_entry(data, row['received_ms'])
            parsed['player'].update(hp=parsed['player']['stats'][10], max_hp=parsed['player']['stats'][12])
            assert parsed['player'] == steps['entry_' + str(epoch)]['world']['player']
            entries.append(dict(epoch=epoch, map=parsed['map'], cell=parsed['player']['cell']))
    assert snapshots == [[166, {}], [167, {'1': 1}]]
    assert updates == [[166, {'quest': 1, 'state': 1}]] and len(dialogs) == 8
    assert dialogs[5] == r['accept_receipt']['observed']['dialog']
    assert dialogs[7] == r['submit_receipt']['observed']['dialog']
    assert r['accept_receipt']['status'] == 'confirmed' and r['submit_receipt']['status'] == 'rejected'
    assert [d['options'][0]['id'] if d['options'] else 0 for d in dialogs] == [2, 3, 4, 5, 6, 0, 12, 0]
    reference = steps['entry_166']['world']
    protected = ('inventory', 'pets', 'skills', 'skill_points', 'pets_snapshot_complete',
                 'skills_snapshot_complete', 'quests_snapshot_complete')
    for step in r['steps']:
        w = step['state'].get('world')
        if not w:
            continue
        assert all(w[k] == reference[k] for k in protected), step['step']
        assert {k: v for k, v in w['player'].items() if k not in ('cell', 'entity_id')} == {
            k: v for k, v in reference['player'].items() if k not in ('cell', 'entity_id')}
    prior = dict(r['submit_receipt'], prior_session=True)
    assert steps['after_owned_recovery']['quest_action']['operation'] == prior
    assert len(r['walks']) == 1 and r['walks'][0]['actual_wire_update']['position_valid']
    assert r['cancel_zero_POST'] and r['same_session_refresh_zero_POST'] and r['normal_close_verified']
    assert r['terminal_state']['epoch'] == 168 and r['terminal_state']['retry'] == 1
    assert r['terminal_state']['transport']['last_close'] == dict(epoch=167, complete=True, roles=['login', 'manager', 'zone'])
    # Historical driver reused this filename; keep original report intact and
    # explicitly account for the superseded first preview instead of rerunning.
    screenshots, overwritten = {}, []
    for i, shot in enumerate(r['screenshots']):
        actual = sha((directory / shot['file']).read_bytes())
        if actual != shot['sha256']:
            assert shot['file'] == 'preview-6.png' and i == 1
            assert any(later['file'] == shot['file'] and later['sha256'] == actual for later in r['screenshots'][i+1:])
            overwritten.append(dict(index=i, **shot, reason='Overwritten by second preview; original image unavailable'))
        else:
            screenshots[shot['file']] = actual
    return dict(status='verified_actual_task1_accept_refusal_and_recovery', source_commit=r['source_commit'],
        actual_game_server=True, actual_browser=True, report_sha256=sha((directory/'report.json').read_bytes()),
        source_files_checked=len(r['source_sha256']), tracked_equal_git=tracked,
        loaded_static_files=len(r['static_sha256']), raw_non_auth_packets=len(rows),
        raw_sha256=sha((directory/'transition-packets-epochs166-167.ndjson').read_bytes()),
        entries=entries, raw_quest_snapshots=snapshots, raw_quest_updates=updates,
        original_dialog_count=len(dialogs), full_other_assets_unchanged=True,
        cancel_zero_POST=True, same_session_refresh_zero_POST=True, recovery=r['recovery'],
        post_budget=r['budget'], offline_epoch=168, retry=1, screenshots_verified=screenshots,
        unavailable_screenshots=overwritten,
        limits=['No natural bead drops or completed quest submission yet.',
                'No new SQL save observation or hidden-switch delta claim.',
                'First cancelled preview screenshot overwritten; cancellation verified by state/request evidence.'])


if __name__ == '__main__':
    path = ROOT / 'docs/evidence/t569-quest-live-01'
    print(json.dumps(review(path), ensure_ascii=False, indent=2))
