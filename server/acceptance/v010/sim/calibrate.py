"""Extract only aggregate action timings from one local play evidence prefix."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from server.acceptance.v010.play.timing import credit, distribute


def prefix(path, limit):
    with path.open() as stream:
        for line in stream:
            if not line.endswith('\n'):
                break
            row = json.loads(line)
            if row['t'] > limit:
                break
            yield row


def calibrate(folder, seconds):
    prev = None
    totals = Counter()
    samples = 0
    active = 0
    for row in prefix(folder / 'activity.jsonl', seconds):
        value = credit(prev, row)
        if value != row['credit'] or prev and row['doc'] != prev['doc']:
            raise ValueError('invalid credit or multiple documents')
        active += value
        if active != row['active']:
            raise ValueError('invalid accumulated clock')
        if value:
            distribute(totals, row, value)
        prev = row
        samples += 1
    if not prev or prev['t'] < seconds - 2:
        raise ValueError('insufficient samples')
    events = list(prefix(folder / 'events.jsonl', prev['t']))
    actions = Counter(e['event'] for e in events)
    commands = Counter(e['control'] for e in events if e['event'] == 'command' and not e['code'])
    menus = sum(commands[k] for k in ('item-equip', 'pet-revive', 'pet-team', 'pet-scroll',
                                     'pet-equip', 'buy-submit', 'sell-confirm', 'sell-submit'))
    counts = dict(aim_ms=actions['select'], quest_ms=actions['quest'], menu_ms=menus,
                  use_ms=sum(n for k, n in commands.items() if k.startswith('stat-')))
    if min(counts.values()) <= 0:
        raise ValueError('not enough matched actions')
    params = json.loads((HERE / 'params.json').read_text())
    phases = dict(aim_ms=totals['select'], quest_ms=totals['quest'],
                  menu_ms=totals['gear']+totals['pets']+totals['supply'],
                  use_ms=totals['stats'])
    params.update({key: round(1000 * dt / counts[key]) for key, dt in phases.items()})
    if commands['game-auto']:
        params['pickup_ms'] = 0
    evidence = dict(prefix_seconds=seconds, samples=samples, wall=round(prev['t'], 3),
                    active=round(active, 3), kills=actions['kill'], counts=counts,
                    phase_seconds={k: round(v, 6) for k, v in sorted(totals.items())})
    return params, evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--seconds', type=int, default=180)
    args = parser.parse_args()
    params, stats = calibrate(args.folder, args.seconds)
    print(json.dumps(stats, sort_keys=True), file=sys.stderr)
    print(json.dumps(params, sort_keys=True, indent=2))
