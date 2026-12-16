"""Verify three pairs of 057 emote sessions without credentials or chat bodies."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from review_client_saves import ROOT, check, compare, snapshot, Mismatch
from review_client_checkpoint import check_runtime, TAILS


RUN = '7af-01'
REV = '0a2652e0'
TAGS = ['first', 'exchanged', 'refreshed', 'off', 'final', 'done']
SEATS = {'A': ('8ar-02/A-final', 1964, 7), 'D': ('7ac-01/D-final', 222, 13)}
RUNS = {
    RUN: (REV, SEATS),
    '7ag-01': ('5f9c18f3', {'A': ('7af-01/A-final', 1969, 2), 'D': ('7af-01/D-final', 227, 10)}),
    '7ag-02': ('c493eb6f', {'A': ('7ag-01/A-final', 1974, 4), 'D': ('7ag-01/D-final', 232, 14)}),
}


def original(path, rev):
    return subprocess.check_output(['git', 'show', rev+':'+path], cwd=ROOT.parent,
                                   stderr=subprocess.DEVNULL)


def scene(run, seat, epoch, events, probes, seen, refresh):
    check(refresh['replayed'] == 0, 'history replay')
    bubbles, expired = events('bubble'), events('expired')
    check(len(bubbles) == len(expired) == 2, 'scene count')
    marks = []
    for probe, bubble, row, gone in zip(probes, bubbles, seen, expired):
        check(probe['mono'] < bubble['mono'] < row['mono'] < gone['mono'] < refresh['mono'], 'scene order')
        box, = bubble['boxes']
        check(bubble['epoch'] == epoch and box['index'] == bubble['index'] == row['index']
              and box['sheet'] and box['passthrough'], 'scene icon')
        # Keep the known cut-off observation. Do not count it as a successful view.
        clipped = run == '7ag-01' and seat == 'A' and row['index'] == 10
        x, y = box['x'], box['y']
        contained = 29 <= x <= 1440-29 and 29 <= y <= 900-29
        check(box['whole'] is contained and box['world'] is contained and contained != clipped, 'bounds')
        if row['writes']:
            check(x == 720 and abs(y-319) < 1, 'owner')
        elif seat == 'D':
            check((x, y) == (1072, 655), 'distant peer')
        else:
            check((x, y) == ((368, -17) if clipped else (436, 60)), 'upper peer')
        icon, duration = gone['marks'][-1]
        check(icon == row['index'] and 4900 <= duration <= 5100, 'lifetime')
        marks.append([icon, duration])
        check(gone['marks'] == marks, 'duplicate bubble')


def audit(rows, run=RUN):
    rev, seats = RUNS[run]
    check({r['seat'] for r in rows} == set(seats), 'participants')
    check(not any(r['kind'] in ('requestfailed', 'denied', 'pageerror') for r in rows), 'browser error')
    manifest = json.loads(original('assets-manifest.json', rev))['files']
    art = {k: manifest['chat-emotes/'+k]['sha256'] for k in ('icons.png', 'icons.css')}
    for seat, (prior, epoch, icon) in seats.items():
        def events(kind):
            return [r for r in rows if r['seat'] == seat and r['kind'] == kind]

        start, = events('start')
        for group, filename in [('web', 'chat-ui.js'), ('web', 'index.html'), ('web', 'chat-ui.css'), ('web', 'world-player.js'),
                                ('gateway', 'chat.py'), ('gateway', 'chat_session.py')]:
            check(start[group][filename] == sha256(original(group+'/'+filename, rev)).hexdigest(), 'source')
        loaded, = events('art')
        check(loaded['files'] == art, 'icons')
        login = ['api/login', 'api/characters/select']
        expected = login + ['api/chat/channel', 'api/logout'] + login + ['api/logout']
        for kind in ('request', 'response'):
            check([r['path'] for r in events(kind)] == expected, 'request order')
        check(all(r['status'] == 200 for r in events('response')), 'HTTP response')
        draft, = events('draft')
        intent, = events('intent')
        refresh, = events('refresh')
        check(draft['epoch'] == intent['epoch'] == refresh['epoch'] == epoch and
              draft['index'] == intent['index'] == icon and intent['entry'] == 4, 'emote identity')
        # Playwright announces the request before the route guard records its permit.
        check(draft['mono'] < events('request')[2]['mono'] <= intent['mono'] <
              events('response')[2]['mono'] < refresh['mono'] and
              refresh['rows'] == 3, 'draft or reload')
        probes, seen = events('probe'), events('seen')
        check([p['tag'] for p in probes] == ['from-a', 'from-d'] and
              [s['index'] for s in seen] == [seats[k][2] for k in 'AD'], 'observers')
        if run != RUN:
            scene(run, seat, epoch, events, probes, seen, refresh)
        for probe, row in zip(probes, seen):
            own = int(row['index'] == icon)
            check(probe['events'] >= probe['stream_matches'] > 0 and probe['snapshot'] and
                  probe['visible'] and row['epoch'] == epoch and row['received'] == 1 and
                  row['writes'] == own and row['icons'] == 1+own and not row['scroll'], 'display')
            source, = [r for r in rows if r['kind'] == 'intent' and r['index'] == row['index']]
            check(source['mono'] < probe['mono'] < row['mono'] < refresh['mono'], 'receipt window')

        check([r['tag'] for r in events('audit')] == TAGS, 'audit order')
        # One pre-selection retry occurred on A before the 7ag-02 final login.
        retry = int(run == '7ag-02' and seat == 'A')
        for tag, delta in zip(TAGS, (0, 0, 0, 1, 2+retry, 3+retry)):
            state = snapshot(f'{run}/{seat}-{tag}')
            check(state['epoch'] == epoch+delta and state['pending'] is None, 'epoch or pending')
            if tag in ('off', 'done'):
                check(state['phase'] == 'offline' and state['world']['player'] is None, 'offline')
                continue
            compare(seat, snapshot(prior), state)
            counts = state['packet_counts']
            expected = (1, 2) if tag in ('exchanged','refreshed') else (0, 0)
            check(tuple(counts.get('zone:'+verb+':125', 0) for verb in ('send','receive')) == expected,
                  'chat counts')
        released, = events('released')
        check(released['epoch'] == epoch+3+retry, 'release')


def controls(rows):
    def reject(kind, change):
        altered = deepcopy(rows)
        change([r for r in altered if r['seat'] == 'A' and r['kind'] == kind])
        try:
            audit(altered, '7ag-02')
        except Mismatch:
            return
        raise Mismatch('missed '+kind)

    reject('bubble', lambda r: r[-1].update(kind='missing'))
    reject('bubble', lambda r: r[1]['boxes'][0].update(y=-17))
    reject('bubble', lambda r: r[1]['boxes'][0].update(passthrough=False))
    reject('bubble', lambda r: r[1]['boxes'][0].update(index=4))
    reject('expired', lambda r: r[1]['marks'][-1].__setitem__(1, 1))
    reject('expired', lambda r: r[1]['marks'].append([4, 5000]))
    reject('refresh', lambda r: r[0].update(replayed=1))
    reject('request', lambda r: r[2].update(path='api/login'))
    reject('released', lambda r: r[0].update(epoch=1977))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', type=Path)
    args = parser.parse_args()
    try:
        for run in RUNS:
            path = ROOT / ('multi-'+run) / 'timeline.ndjson'
            rows = [json.loads(s) for s in path.read_text().splitlines()]
            audit(rows, run)
            if run == '7ag-02':
                controls(rows)
            print(run, 'two local sends, four receipts, two reloads and relogs, no asset drift.')
        print('7ag-01 clipped 1 of 4. 7ag-02 contained 4 of 4, no replay.')
        if args.runtime:
            check_runtime(args.runtime, dict(TAILS, A=1979, D=236))
    except Mismatch as exc:
        sys.exit(f'Emote audit mismatch: {exc}')
    except (OSError, ValueError, TypeError, KeyError, IndexError, subprocess.SubprocessError):
        sys.exit('Emote evidence unavailable or invalid')
