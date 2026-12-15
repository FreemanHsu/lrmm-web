"""Verify the two 057 emote sessions without reading credentials or chat bodies."""
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, check, compare, snapshot, Mismatch


RUN = '7af-01'
REV = '0a2652e0'
TAGS = ['first', 'exchanged', 'refreshed', 'off', 'final', 'done']
SEATS = {'A': ('8ar-02/A-final', 1964, 7), 'D': ('7ac-01/D-final', 222, 13)}


def original(path):
    return subprocess.check_output(['git', 'show', REV+':'+path], cwd=ROOT.parent,
                                   stderr=subprocess.DEVNULL)


def audit(rows):
    check({r['seat'] for r in rows} == set(SEATS), 'participants')
    check(not any(r['kind'] in ('requestfailed', 'denied', 'pageerror') for r in rows), 'browser error')
    manifest = json.loads(original('assets-manifest.json'))['files']
    art = {k: manifest['chat-emotes/'+k]['sha256'] for k in ('icons.png', 'icons.css')}
    for seat, (prior, epoch, icon) in SEATS.items():
        def events(kind):
            return [r for r in rows if r['seat'] == seat and r['kind'] == kind]

        start, = events('start')
        for group, filename in [('web', 'chat-ui.js'), ('web', 'index.html'), ('web', 'chat-ui.css'),
                                ('gateway', 'chat.py'), ('gateway', 'chat_session.py')]:
            check(start[group][filename] == sha256(original(group+'/'+filename)).hexdigest(), 'source')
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
              [s['index'] for s in seen] == [7, 13], 'observers')
        for probe, row in zip(probes, seen):
            own = int(row['index'] == icon)
            check(probe['events'] >= probe['stream_matches'] > 0 and probe['snapshot'] and
                  probe['visible'] and row['epoch'] == epoch and row['received'] == 1 and
                  row['writes'] == own and row['icons'] == 1+own and not row['scroll'], 'display')
            source, = [r for r in rows if r['kind'] == 'intent' and r['index'] == row['index']]
            check(source['mono'] < probe['mono'] < row['mono'] < refresh['mono'], 'receipt window')

        check([r['tag'] for r in events('audit')] == TAGS, 'audit order')
        for tag, delta in zip(TAGS, (0, 0, 0, 1, 2, 3)):
            state = snapshot(f'{RUN}/{seat}-{tag}')
            check(state['epoch'] == epoch+delta and state['pending'] is None, 'epoch or pending')
            if delta % 2:
                check(state['phase'] == 'offline' and state['world']['player'] is None, 'offline')
                continue
            compare(seat, snapshot(prior), state)
            counts = state['packet_counts']
            expected = (1, 2) if tag in ('exchanged','refreshed') else (0, 0)
            check(tuple(counts.get('zone:'+verb+':125', 0) for verb in ('send','receive')) == expected,
                  'chat counts')
        released, = events('released')
        check(released['epoch'] == epoch+3, 'release')


if __name__ == '__main__':
    try:
        path = ROOT / ('multi-'+RUN) / 'timeline.ndjson'
        audit([json.loads(s) for s in path.read_text().splitlines()])
        print('Two local sends, four echoes including self, two refreshes, two relogs, no asset drift.')
    except Mismatch as exc:
        sys.exit(f'Emote audit mismatch: {exc}')
    except (OSError, ValueError, TypeError, KeyError, IndexError, subprocess.SubprocessError):
        sys.exit('Emote evidence unavailable or invalid')
