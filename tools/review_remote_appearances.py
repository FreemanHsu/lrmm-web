"""Audit the local five-client 057 appearance comparison. No live IO or identities."""
import json
from hashlib import sha256
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_guild_sessions import matching, one
from review_multiplayer_session import stats

SEATS = 'ABCDE'
RUN = '7l-01'
BUILDS = {'7j-01': '010edd7e', RUN: 'd79d3e03'}


def digest(build, path):
    return sha256(subprocess.check_output(['git', 'show', build+':'+path], cwd=ROOT.parent)).hexdigest()


def measurements(run, rows):
    """Use the same initial 40 seconds with all five connected, before any character swaps."""
    seats = [[r for r in rows if r['seat']==seat] for seat in SEATS]
    edges = [[r for r in events if 'ready_edge' in r] for events in seats]
    first = max(pair[0]['stamp'] for pair in edges)
    end = first + 40000
    for pair in edges:
        check(pair[0]['ready_edge'] and not pair[1]['ready_edge'] and pair[1]['stamp']>=end,
              'shared visibility interval')
    build = BUILDS[run]
    sources = {path:digest(build,'web/'+path) for path in ('avatar.js','remote-presence.js',
                                                         'world-player.js','map-object-renderer.js')}
    result = {}
    for seat, events, pair in zip(SEATS,seats,edges):
        start = one(events,'start')
        check(all(start['web'][k]==v for k,v in sources.items()),'web version')
        check(not matching(events,'pageerror') and not matching(events,'requestfailed'),'browser error')
        windows = [r for r in events if r.get('frames') and first<r['stamp']<=end]
        # Exclude the first partial sample. Bound each remaining window both by the
        # previous browser sample and by the reported animation frame duration.
        samples = [r for r in windows[1:] if r['stamp']-r['elapsed']>=first]
        check(len(samples)==3 and all(r['ready'] and r['visible'] and r['map']=='057' and
              10000<=r['elapsed']<11000 and r['frames']>0 and 0<r['p50']<=r['p95']<=r['max'] and
              r['epoch']==pair[0]['epoch'] and r['entry']==pair[0]['entry'] and
              r['stream']==1 and r['queue']==r['updates']==0 for r in windows),'frame window')
        result[seat] = dict(samples=len(samples),frames=sum(r['frames'] for r in samples),
                            p50=stats([r['p50'] for r in samples])[0],
                            p95=stats([r['p95'] for r in samples])[1],
                            peak=round(max(r['max'] for r in samples),1))
    return result


def audit(seat, events):
    member = seat in 'ABC'
    check(all(a['mono']<=b['mono'] for a,b in zip(events,events[1:])),'timeline order')
    one(events,'tabs')
    paths = ['api/login','api/characters/select'] + (['api/guild/members'] if member else []) + ['api/logout']
    kinds = ('request','response','timing')
    calls = [(r['kind'],r['path']) for r in events if r['kind'] in kinds]
    check(calls==[(k,p) for p in paths*2 for k in kinds] and
          all(r['status']==200 for r in matching(events,'response')),'HTTP history')
    phases = [r for r in events if 'ready_edge' in r]
    check([r['ready_edge'] for r in phases]==[True,False]*2 and
          phases[1]['mono']<one(events,'audit',tag='out')['mono']<phases[2]['mono'] and
          phases[3]['mono']<one(events,'audit',tag='offline')['mono'],'login sequence')
    previous = snapshot(('7k-01' if member else '7j-01')+'/'+seat+'-final')
    audits = matching(events,'audit')
    check([r['tag'] for r in audits]==['start','end','out','relog','final','offline'],'audit sequence')
    for i, row in enumerate(audits):
        state = snapshot(RUN+'/'+seat+'-'+row['tag'])
        check(row['phase']==state['phase'] and row['epoch']==state['epoch'] and
              row['entry']==state['entry_generation'] and not row['pending'] and state['pending'] is None,
              'snapshot binding')
        w = state['world']
        if i%3==2:
            check(row['phase']=='offline' and not row['connections'] and w['player'] is None and
                  row['epoch']>audits[i-1]['epoch'],'logout')
            continue
        entry, exit_event = phases[i//3*2:i//3*2+2]
        check(entry['mono']<row['mono']<exit_event['mono'] and row['connections']==1 and
              row['epoch']==entry['epoch']>previous['epoch'] and entry['entry']==row['entry'],'entry')
        if i==3:
            check(row['epoch']>audits[2]['epoch'],'independent login')
        compare(seat,previous,state)
        check(not w['pickup_pending'] and w['synthesis_techniques_complete'] and
              w['synthesis_techniques']==previous['world']['synthesis_techniques'] and
              all(s=='confirmed' for s in state['operations'].values()),'asset condition')
        if i in (0,3):
            others = list(w['entities'].values())
            check(sum(e['kind']==3 for e in others)==4 and
                  sum(e['kind']<3 for e in others)==(3 if seat in 'AB' else 6),'nearby entities')
    release = one(events,'released')
    check(release['epoch']==audits[-1]['epoch'] and release['mono']>audits[-1]['mono'],'lease release')
    scenes = matching(events,'scene')
    expected = ['trio','full','panels','reduced','relog'] if member else ['full','panels','relog']
    check([r['tag'] for r in scenes]==expected,'scene order')
    for scene in scenes:
        n = 2 if scene['tag'] in ('trio','reduced') else 4
        begin,finish = phases[2:] if scene['tag']=='relog' else phases[:2]
        check(begin['mono']<scene['mono']<finish['mono'] and scene['visible'] and scene['live'] and
              scene['map']=='057' and scene['local'] and scene['peers']==scene['loaded']==scene['strips']==n
              and 0<scene['pixels']<=n*8*32768,'visible remote clips')
    views = matching(events,'membership')
    expected = ['initial','listed','kept','final'] if member else ['initial','kept','final']
    check([r['tag'] for r in views]==expected,'membership order')
    for v in views:
        active = member and v['tag']!='initial'
        epoch = phases[2 if v['tag']=='final' else 0]
        check(epoch['mono']<v['mono']<phases[3 if v['tag']=='final' else 1]['mono'] and
              v['epoch']==epoch['epoch'] and v['entry']==epoch['entry'] and
              v['slot']==(2 if seat=='A' else 0) and v['rank']==previous['world']['player']['guild']['rank']
              and v['canList']==v['memberMeta']==member and v['former']==(not member)
              and v['mode']==('member' if active else None)
              and v['status']==('available' if member else None),'membership scope')
        check(v['channel']==v['composer']==v['send']==active and not v['messages'] and
              v['controls']==v['rendered']==v['count']==(3 if active else 0) and
              v['roster']==([['A',True,True],['B',False,True],['C',False,True]] if active else []),
              'guild visibility')


def review():
    for run in BUILDS:
        with (ROOT/f'multi-{run}'/'timeline.ndjson').open(encoding='utf8') as stream:
            rows = list(map(json.loads,stream))
        check(set(r['seat'] for r in rows)==set(SEATS),'seat set')
        summary = measurements(run,rows)
        if run==RUN:
            for seat in SEATS:
                audit(seat,[r for r in rows if r['seat']==seat])
        print(run,json.dumps(summary))


if __name__=='__main__':
    try:
        review()
    except Mismatch as e:
        sys.exit('Appearance audit mismatch: '+str(e))
    except (KeyError,IndexError,TypeError,ValueError,OSError,subprocess.CalledProcessError):
        sys.exit('Missing or malformed local appearance evidence')
