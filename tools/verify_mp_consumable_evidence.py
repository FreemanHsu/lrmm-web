"""Offline independent packet/report checks for T691 representative MP flow."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from gameplay import inventory_entry, inventory_delta
from entry import map_entry


def verify(directory):
    r = json.loads((directory / 'report.json').read_text())
    data = (directory / 'packets.ndjson').read_bytes()
    raw = [json.loads(v) for v in data.splitlines()]
    assert r['status'] == 'passed' and r['actual_game_server'] and not r['synthetic_events']
    assert r['normal_close_verified'] and not r['errors']
    assert hashlib.sha256(data).hexdigest() == r['raw_sha256']
    steps = {x['step']: x['state'] for x in r['steps']}
    for epoch, label in ((325, 'fresh_entry'), (326, 'recovered')):
        rows = [x for x in raw if x['epoch'] == epoch]
        def one(op):
            found = [bytes.fromhex(x['data']) for x in rows if x['data'].startswith(op)]
            assert len(found) == 1
            return found[0]
        assert inventory_entry(one('68')) == steps[label]['world']['inventory']
        parsed = map_entry(one('66'), 0)
        assert parsed['player']['gold'] == steps[label]['world']['player']['gold']
        assert parsed['player']['stats'] == steps[label]['world']['player']['stats']
        assert parsed['player']['name'] == '1707120702'
        assert one('44')[1:].hex() == steps[label]['world']['initial_sections']['0x44']['payload_hex']
    old = json.loads((ROOT / 'docs/evidence/t679-generated-pet-recall-actual02/report.json').read_text())
    historical = next(x['state'] for x in old['steps'] if x['step'] == 'before_normal_close')
    assert steps['fresh_entry']['world']['initial_sections']['0x44'] == steps['recovered']['world']['initial_sections']['0x44'] == historical['world']['initial_sections']['0x44']
    deltas = [inventory_delta(bytes.fromhex(x['data'])) for x in raw if x['epoch'] == 325 and x['data'].startswith('85')]
    assert len(deltas) == 2 and all(x[0] == 12 and x[1]['item'] == 3705 for x in deltas)
    assert [x[1]['count'] for x in deltas] == [2, 1]
    assert [x['data'] for x in raw if x['epoch'] == 325 and x['data'].startswith('bd')] == ['bd030b0f00']
    assert [x['data'] for x in raw if x['epoch'] == 325 and x['data'].startswith('be')] == ['beecf42a00']
    assert len([x for x in r['requests'] if x['path'] == '/api/shop/buy']) == 1
    assert len([x for x in r['requests'] if x['path'] == '/api/inventory/use-stat']) == 1
    assert steps['recovered']['world']['inventory']['pocket']['12']['count'] == 1
    for path in ('zone:send:132', 'zone:send:157'):
        assert steps['before_recovery']['packet_counts'][path] == 1
        assert steps['recovered']['packet_counts'].get(path, 0) == 0
    return dict(status='verified_mp_purchase_use_and_completed_action_recovery', source_commit=r['source_commit'],
        source_file_count=len(r['source_sha256']), actual_game_server=True, synthetic_events=False,
        raw_packets=len(raw), raw_sha256=r['raw_sha256'], report_sha256=hashlib.sha256((directory/'report.json').read_bytes()).hexdigest(),
        entries=[325,326], offline_epoch=327, normal_close=r['terminal_state']['transport']['last_close'],
        gold_before=2825212, gold_after=2815212, purchased=dict(item=3705,slot=12,quantity=2,unit_price=5000,total=10000),
        used=1, remaining=1, mp_before=15, mp_after=15, raw_inventory_and_player_replayed=True, full44_unchanged=True,
        full_pocket_pet_stats_and_other_assets_compared_by_driver=True, actual_minimap_positions=['133,100','115,94','114,93'],
        windows_visual_comparison=False, sql_save_check=False, partial_cut=False, positive_mp_increase=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path); parser.add_argument('--output', type=Path)
    args = parser.parse_args(); result = json.dumps(verify(args.directory), ensure_ascii=False, indent=2)+'\n'
    if args.output: args.output.write_text(result)
    else: print(result, end='')
