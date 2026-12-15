"""Read-only validation of 7aj-01, prior receipts and the three independent saves."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_client_checkpoint import CASES, TAILS, check_runtime, check_seat
from review_trade_interruption import LOG_ROOT, audit as previous_trade, find_receipt, read_record
from trade_reconciliation import receipt_path, reconcile_trade
from ordinary_pickup import strict_equal


RUN = '7aj-01'
REV = '88340935'
MEET = [117, 99]
# Previous independent save, exchange epoch, entry, balance and expected change.
SEATS = {
    'A': ('9bd-01/A-final', 1987, 9, 107905178, -1),
    'D': ('7ag-02/D-final', 237, 4, 0, 1),
    'E': ('7t-01/E-final', 141, 4, 0, 0),
}
INTENTS = [('A','invite','D',14), ('D','accept','A',7), ('A','gold','D',17),
           ('A','ready','D',19), ('D','ready','A',10), ('D','confirm','A',12), ('A','confirm','D',21)]
STATES = {
    'A': 'requesting outgoing open offering open ready both_ready confirming confirming confirmed',
    'D': 'incoming accepting open open ready both_ready confirming confirming confirmed',
    'E': '',
}


def tags(k):
    return (['initial'] + (['arrived', 'walkoff'] if k == 'A' else []) +
            ['before','offer','locked'] + (['witness'] if k == 'E' else []) +
            ['after','reload','off','final','last','done'])


def read_sources(rows):
    for folder, files in [('web', ['social-ui.js', 'world-player.js']),
                          ('gateway', ['player_trade.py', 'player_trade_session.py',
                                       'durable_json_store.py', 'trade_reconciliation.py'])]:
        for file in files:
            raw = subprocess.check_output(['git','show',f'{REV}:{folder}/{file}'],
                                          cwd=ROOT.parent, stderr=subprocess.DEVNULL)
            check(all(row[folder][file] == sha256(raw).hexdigest()
                      for row in rows if row['kind'] == 'start'), 'run version')


def stream(rows, k):
    _, epoch, entry, _, _ = SEATS[k]
    def events(kind):
        return [r for r in rows if r['seat'] == k and r['kind'] == kind]
    login = ['api/login','api/characters/select']
    close = ['api/logout']
    paths = ((login + ['api/move']*15 + close if k == 'A' else []) +
             login + ['api/player-trade']*sum(i[0] == k for i in INTENTS) + close + login + close)
    check([r['path'] for r in events('request')] == paths, 'no extra submissions')
    check([(r['path'],r['status']) for r in events('response')] == [(p,200) for p in paths],
          'response order')
    check([r['epoch'] for r in events('start')] == [epoch-(3 if k == 'A' else 1)] and
          [r['epoch'] for r in events('released')] == [epoch+3], 'gateway lifetime')
    check([r['tag'] for r in events('audit')] == tags(k), 'audit sequence')
    check([r['epoch'] for r in events('social') if r['event']=='snapshot'] ==
          ([1985] if k=='A' else []) + [epoch,epoch+2], 'entry snapshots')
    notices = [r for r in events('social') if r['event'] == 'player_trade']
    check([r['trade'] for r in notices] == STATES[k].split(), 'trade notices')
    first = {'A':15, 'D':7, 'E':0}[k]
    for i,r in enumerate(notices, first):
        check(r['epoch'] == epoch and r['trade_revision'] == i and
              r['offers'] is (i >= (19 if k == 'A' else 10)), 'quotation visibility')
    if k == 'E':
        check(len(events('privacy')) == 3 and all(r['idle'] and r['no_price'] for r in events('privacy'))
              and all(not r['offers'] and r['trade'] in (None,'idle') for r in events('social')),
              'observer details')
    for row in events('intent'):
        check((row['epoch'],row['entry']) == (epoch,entry), 'intent generation')
    return events('audit'), events('checked')


def packets(k, states):
    expected = {}
    if k != 'E':
        sent = (168,171,173,174) if k == 'A' else (169,173,174)
        expected = {**{f'zone:send:{n}':1 for n in sent},
                    'zone:receive:170':4, 'zone:receive:172':1, 'zone:receive:190':1}
    keys = ([f'zone:send:{n}' for n in range(168,176)] +
            [f'zone:receive:{n}' for n in (133,170,172,190)])
    for tag in ('after','reload','final'):
        for key in keys:
            value = states[tag]['packet_counts'].get(key,0)
            if tag == 'final':
                check(not value, 'relog replay')
            else:
                check(value-states['before']['packet_counts'].get(key,0) == expected.get(key,0),
                      'wire counts')


def seat(k, states, baseline, rows):
    _, epoch, entry, balance, change = SEATS[k]
    checks, views = stream(rows, k)
    check([v['tag'] for v in views] == [t for t in tags(k) if t not in ('walkoff','off','done')],
          'visible checks')
    check(baseline['world']['player']['gold'] == balance, 'previous balance')
    for r in checks:
        tag = r['tag']
        s = states[tag]
        shift = {'off':1, 'final':2, 'last':2, 'done':3}.get(tag,0)
        generation = entry + {0:0,1:1,2:5,3:6}[shift]
        if k == 'A' and tag in ('initial','arrived','walkoff'):
            shift,generation = (-1,5) if tag == 'walkoff' else (-2,4)
        online = tag not in ('walkoff','off','done')
        check((r['epoch'],r['entry'],r['phase'],r['connections']) ==
              (epoch+shift,generation,'online' if online else 'offline',int(online)) and
              (s['epoch'],s['entry_generation'],s['phase']) == (r['epoch'],r['entry'],r['phase'])
              and s['pending'] is None and not r['pending'], 'entry or pending')
        if not online:
            check(s['world']['player'] is None, 'offline player')
            continue
        view, = [v for v in views if v['tag']==tag]
        status = ({'offer':'open','locked':'both_ready','after':'confirmed','reload':'confirmed'}
                  .get(tag,'idle') if k!='E' else 'idle')
        quoted = status != 'idle'
        check((view['status'],view['offers'],view['locked'],view['exact']) ==
              (status,quoted,status in ('open','both_ready'),quoted) and not view['party'] and
              s['social']['trade'] == status and s['social']['offers'] is quoted, 'visible quote')
        ref = deepcopy(baseline)
        if tag in ('after','reload','final','last'):
            ref['world']['player']['gold'] += change
        if k != 'A' or tag not in ('initial','arrived'):
            ref['world']['player']['cell'] = MEET
        motion, = [m for m in s['latest'] if m['slot']==0]
        check(motion['target'] == ([96,194] if k=='A' and tag=='initial' else MEET)
              and motion['position_valid'] is True, 'arrival')
        check(strict_equal(persistent(s),persistent(ref)), 'asset comparison')
        if tag in ('final','last'):
            compare(k,ref,s)
    packets(k, states)

def verify(rows, states, previous, records):
    check(all(r['seat'] in SEATS and r['kind'] in {
        'sample','social','request','response','timing','audit','checked','intent','start',
        'privacy','released','reviewed','arrival'} for r in rows), 'unexpected event')
    check([(r['seat'],r['action'],r['to'],r['revision']) for r in rows if r['kind']=='intent']
          == INTENTS, 'confirmation order')
    check([(r['seat'],r['outgoing'],r['incoming'],r['items'],r['revision']) for r in rows
           if r['kind']=='reviewed'] == [('A',1,0,0,21),('D',0,1,0,12)], 'review')
    check([r['segments'] for r in rows if r['kind']=='arrival']==[15] and
          states['A']['arrived']['packet_counts']['zone:send:114']==15, 'walk')
    order = [r['seat']+'-'+r.get('action', r['kind']) for r in rows
             if r['kind'] in ('intent','reviewed','privacy')]
    check(order == ['A-invite','D-accept','A-gold','E-privacy','A-ready','D-ready',
                    'A-reviewed','D-reviewed','E-privacy','D-confirm','A-confirm','E-privacy'],
          'review and third-party order')
    for k in SEATS:
        seat(k,states[k],previous[k],rows)
        for tag in ('before','offer','locked','after','final'):
            others = [e for e in states[k][tag]['world']['entities'].values() if e['kind']==3]
            check(len(others)==2, 'audience size')
            for other in SEATS.keys()-{k}:
                player = states[other][tag]['world']['player']
                check(sum(e['id']==player['entity_id'] and e['name']==player['name']
                          and e['cell']==MEET for e in others)==1, 'audience identity')
    for r,k in zip(records,'AD',strict=True):
        check((r['epoch'],r['entry']) == SEATS[k][1:3] and r['status']=='confirmed' and
              r['mine']==dict(items=[],gold=int(k=='A')) and
              r['theirs']==dict(items=[],gold=int(k=='D')), 'journal intent')
    report = reconcile_trade(*records,*(states[k]['final']['world'] for k in 'AD'),
                             independent_reentry=True)
    check(report['status']=='confirmed' and report['net_gold_loss']==0 and
          [(s['gold_delta'],s['pocket_changes'],s['equipment_changes']) for s in report['sides']]
          == [(-1,0,0),(1,0,0)], 'paired reconciliation')


def image(s):
    return dict(inventory=s['world']['inventory'], gold=s['world']['player']['gold'])


def frame_peaks(rows):
    # Ten-second buckets can include selection, logout, reload or first entry.
    # Keep the full measurement; label the edge-free subset separately.
    for k in SEATS:
        samples = [r for r in rows if r['seat']==k and r['kind']=='sample']
        edges = [r['stamp'] for r in samples if 'ready_edge' in r]
        frames = [r for r in samples if r.get('frames') and r['visible'] and r['ready'] and r['map']]
        clean = [r for r in frames if not any(r['stamp']-r['elapsed']<=t<=r['stamp'] for t in edges)]
        check(bool(clean), 'no stable samples')
        print(k, 'peak ms', round(max(r['max'] for r in frames),1),
              'without entry edges', len(clean), 'windows, peak ms', round(max(r['max'] for r in clean),1))


def audit():
    rows = [json.loads(line) for line in (ROOT/f'multi-{RUN}/timeline.ndjson').read_text().splitlines()]
    read_sources(rows)
    states = {k:{tag:snapshot(f'{RUN}/{k}-{tag}') for tag in tags(k)} for k in SEATS}
    previous = {k:snapshot(v[0]) for k,v in SEATS.items()}
    files = [p/'player-trade-journal.json' for p in (LOG_ROOT, LOG_ROOT/'client-7-10/founder/runtime')]
    records = [find_receipt(f,*SEATS[k][1:3],image(states[k]['before']),image(states[k]['after']))
               for f,k in zip(files,'AD')]
    verify(rows,states,previous,records)
    # A's prior 7e receipt must be in its own archive even after another exchange.
    old = find_receipt(files[0],1732,snapshot('7e-01/A-review')['entry_generation'],
                       image(snapshot('7e-01/A-review')),image(snapshot('7e-01/A-after')))
    archived = receipt_path(files[0],old)
    check(read_record(archived)==old and (archived.stat().st_mode & 0o777)==0o600 and
          archived.stem.endswith(sha256(archived.read_bytes()).hexdigest()),'old receipt not archived')
    previous_trade()
    players = {case[0]:check_seat(case) for case in CASES if case[0] not in SEATS}
    players.update({k:states[k]['final']['world']['player'] for k in SEATS})
    check(len({p['name'] for p in players.values()})==6 and players['A']['guild']['id'] and
          len({players[k]['guild']['id'] for k in 'ABC'})==1, 'role or guild')
    print('7aj-01 confirmed, GP -1/+1, no item or fee. Observer idle. Prior 7e-01 receipt verified.')
    print('Six historical characters checked. B and C used same-entry holds at the 7aj checkpoint.')
    return rows,states,previous,records

def controls(rows, states, previous, records):
    for case in range(12):
        r, s, journal = deepcopy((rows, states, records))
        if case == 0:
            r.append(next(v for v in r if v['kind']=='intent' and v['action']=='confirm'))
        elif case == 1:
            next(v for v in r if v['kind']=='reviewed')['incoming']=1
        elif case == 2:
            next(v for v in r if v['kind']=='privacy')['no_price']=False
        elif case == 3:
            s['E']['locked']['social']['offers']=True
        elif case == 4:
            s['E']['after']['packet_counts']['zone:receive:172']=1
        elif case == 5:
            s['A']['reload']['packet_counts']['zone:send:174']+=1
        elif case == 6:
            s['D']['after']['packet_counts']['zone:receive:190']-=1
        elif case == 7:
            s['A']['final']['world']['player']['gold']+=1
            s['D']['final']['world']['player']['gold']-=1
        elif case == 8:
            s['D']['last']['world']['inventory']['pocket'].clear()
        elif case == 9:
            s['D']['final']['epoch']=s['D']['after']['epoch']
        elif case == 10:
            s['A']['done']['pending']=True
        else:
            journal[0].update(status='unconfirmed',after=None)
        try:
            verify(r,s,previous,journal)
        except Mismatch:
            continue
        raise Mismatch('missed negative control')
    print('12 in-memory discrepancies detected')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path)
    args = parser.parse_args()
    try:
        data = audit()
        controls(*data)
        frame_peaks(data[0])
        if args.runtime:
            check(args.runtime.resolve()==LOG_ROOT.resolve(),'wrong runtime')
            check_runtime(args.runtime,dict(TAILS,A=1991,D=241,E=145))
            for folder, record in zip((LOG_ROOT,LOG_ROOT/'client-7-10/founder/runtime'),data[3],strict=True):
                check(read_record(folder/'player-trade-journal.json') == record,
                      'active receipt changed')
            check(not (LOG_ROOT/'client-7-10/outside/runtime/player-trade-journal.json').exists(),
                  'observer journal')
    except Mismatch as exc:
        sys.exit(f'History mismatch: {exc}')
    except (KeyError, IndexError, TypeError, OSError, ValueError, RecursionError, subprocess.SubprocessError):
        sys.exit('Missing or invalid local exchange evidence')
