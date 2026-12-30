"""Re-run the two story audits using only the completed local exports."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.story import delivery, tree_ledger, wild
from tests.e2e.story.rules import same
from tests.integration import audit


SUITES = {'s20': (['enroute', 'final'], delivery.verify), 's20b': (tree_ledger.PHASES, tree_ledger.verify)}
EVENTS = {'one receipt', 'refused', 'UI refused', 'desk', 'write', 'ended',
          'consumed', 'claimed', 'free gate', 'no commit'}


class Export:
    """In-memory source and sink for the existing audit. Never invoke accounts SQL."""
    def __init__(self, rows):
        self.rows = rows
        self.checked = False

    def read(self, ids):
        assert len(ids) == len(set(ids)) and set(ids) == self.rows.keys()
        return self.rows

    def write_text(self, text):
        same(json.loads(text), self.rows)
        self.checked = True


def evidence(rows):
    return [e for e in rows if e['action'].startswith('story ') or e['action'] in EVENTS]


def terminal(events, phase, saved):
    stops = [i for i, e in enumerate(events) if e['action'] == 'story shutdown' and e['phase'] == phase]
    start, = stops
    assert events[-1]['action'] == 'story restored' and events[-1]['phase'] == phase
    same(events[start]['versions'], [s['version'] for s in saved])
    same(events[-1]['versions'], events[start]['versions'])
    ids = [s['hero']['id'] for s in saved]
    replays = [e for e in evidence(events[start+1:-1]) if e['action'].startswith('story ')]
    assert all(e['action'] == 'story replay' and e['phase'] == phase for e in replays)
    assert ids == list(dict.fromkeys(e['cid'] for e in replays))
    return events[:start]


def witnesses(events):
    # Pair independent UI control evidence with the decoded story receipt.
    orders, refused, rejected = [], [], []
    for e in events:
        a = e['action']
        if a in ('one receipt', 'UI refused', 'refused') and e['operation'].startswith('quest_'):
            if a == 'one receipt':
                orders.append([e['operation'], e['version'], e['replay'], e['loss']])
            elif a == 'UI refused':
                refused.append([e['operation'], e['version'], e['code']])
            else:
                rejected.append([e['version'], e['code']])
    same(orders, [[e['operation'], e['version'], e['replay'], e['loss']]
                  for e in events if e['action'] == 'story order'])
    same(refused, [[e['operation'], e['version'], e['code']]
                   for e in events if e['action'] == 'story refused'])
    same(rejected, [[e['version'], 'STALE_NPC' if e['action'] == 'story cancelled' else e['code']]
                    for e in events if e['action'] in ('story cancelled', 'story probe')])


def grounds(early, late):
    assert len(early) == len(late)
    for a, b in zip(early, late):
        assert a['read_at'] <= b['read_at']
        same({k: v for k, v in a.items() if k not in ('drops', 'read_at', 'unclaimed')},
             {k: v for k, v in b.items() if k not in ('drops', 'read_at', 'unclaimed')})
        assert len(a['drops']) == len(b['drops'])
        for first, last in zip(a['drops'], b['drops']):
            if first['ground'] != last['ground']:
                assert first['ground'] is True and last['ground'] is False
                assert first['expires'] <= b['read_at'] and not first['picked']
            same(dict(first, ground=last['ground']), last)


def compare(suite):
    phases, verify = SUITES[suite]
    root = ROOT/'var/items'/suite
    assert root.resolve() == root
    if suite == 's20b':
        wild.sites()
        wild.passage()

    def read(name):
        file = root/name
        assert file.resolve() == file and file.is_file()
        return file.read_bytes()

    progress = [json.loads(line) for line in read('progress.jsonl').splitlines()]
    previous = []
    for phase in phases:
        prefix = '' if phase == 'final' else phase + '-'

        def data(name):
            return json.loads(read(prefix + name + '.json'))

        after, ledger, deaths = data('after'), data('ledger'), data('deaths')
        before, initial, prior = data('before'), data('before-ledger'), data('before-deaths')
        same(before, after)
        same(initial, ledger)
        grounds(prior, deaths)
        report = data('report')
        same(report['saved'], after)
        events = report['events']
        same(previous, events[:len(previous)])
        previous = events
        limit, = [i+1 for i, e in enumerate(progress) if e['action'] == 'story restored' and e['phase'] == phase]
        same(evidence(progress[:limit]), evidence(events))
        pre = terminal(events, phase, after)
        witnesses(events)
        sink = Export(ledger)
        audit.reconcile(after, sink, read_accounts=sink.read)
        assert sink.checked
        for i, saved in enumerate(after):
            assert read(prefix+f'relogin-{i}.png').startswith(b'\x89PNG\r\n\x1a\n')
            row = ledger[saved['hero']['id']]['state']
            for k in ('bound_gold', 'bound_bank', 'medicine_ready'):
                same(row.get(k, {} if k == 'medicine_ready' else 0), saved[k])
        verify(pre, before, initial, prior, phase, cold=False)
        totals = verify(events, after, ledger, deaths, phase, cold=True)
        same(report['totals'], totals)
        print(suite, phase, 'restarts', len(totals['phases']), 'receipts', totals['receipts'],
              'kills', len(deaths), 'pickups', sum(d['picks'] for d in deaths))
    assert limit == len(progress)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions must be enabled.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('suite', choices=SUITES)
    compare(cli.parse_args().suite)
