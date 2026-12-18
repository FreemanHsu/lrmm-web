"""Read-only secondary checks on the frozen 11B02 format. No live imports."""
from collections import Counter
from itertools import pairwise
import math

from ..report import stats


def intervals(points):
    return [round(b-a,3) for a,b in pairwise(points)]


def span(events,phase,end):
    begin,=[e['at'] for e in events if e['kind']=='phase' and e['phase']==phase]
    finish,=[e['at'] for e in events if e['kind']=='phase' and e['phase']==end]
    assert finish>begin
    return begin,finish


def continuous(frames,events,review):
    """Use the browser's time axis, splitting even for a blur between two frames."""
    start,end=span(events,'chase','warmup')
    active='unknown'
    breaks=[]
    for e in events:
        if e['kind'] not in ('ready','hidden','unfocused','sync','loading'):
            continue
        if e['at']<start:
            active=e['kind']
        elif e['phase']=='chase' and e['kind']!='ready':
            breaks.append(e['at'])
    if active!='ready':
        review.add('chase not ready at entry')
    rows=[r for r in frames if r[2]=='chase']
    if not rows:
        raise ValueError('no chase frames')
    runs=[]
    segment=None
    last=None
    for i,(at,dt,_,mode) in enumerate(rows):
        assert math.isfinite(at) and math.isfinite(dt) and dt>=0
        if i and (at<last or abs(at-last-dt)>.021):
            review.add('frame clock discontinuity')
            segment=None
        if mode!='ready' or dt>1000 or any(at-dt-.01<t<=at+.01 for t in breaks):
            if i or mode!='transition':
                review.add('chase frame interruption')
            segment=None
        elif segment is None:
            segment=max(start,at-dt)
            runs.append([segment,at])
        else:
            runs[-1][1]=at
        last=at
    longest=max((b-a for a,b in runs),default=0)
    if longest<600000 or breaks:
        review.add('continuous foreground <600s or interrupted')
    if rows[0][0]<start-.01 or last>end+.01 or max(rows[0][0]-start,end-last)>1000:
        review.add('chase frame edges')
    return dict(start=start,end=end,elapsed_ms=end-start,initial=active,
                longest_ms=round(longest,3),runs=len(runs),interruptions=breaks,
                frame_count=len(rows),first_frame=rows[0][0],last_frame=last)


def chase(data,network,mode,review):
    events=data['events']
    timing=continuous(data['frames'],events,review)
    start,end=timing['start'],timing['end']
    rows=[e for e in events if e['phase']=='chase']
    samples=[e for e in rows if e['kind']=='sample']
    entries={s.get('entry') for s in samples}
    expected=('3','1','3') if mode=='pair' else ('3','0','0')
    if not samples or len(entries)!=1 or None in entries or any(
            s.get('map')!='050' or
            tuple(s.get(k) for k in ('pets','peers','peerPets'))!=expected for s in samples):
        review.add('population, map or entry drift')
    if any(s['mode']!='ready' for s in samples):
        review.add('non-ready chase sample')
    spacing=intervals([start]+[s['at'] for s in samples]+[end])
    if min(spacing)<0 or max(spacing)>2000:
        review.add('one-second sampling gap')
    positions=[e for e in rows if e['kind']=='position']
    changed=[q['at'] for p,q in pairwise(positions) if p['cell']!=q['cell']]
    pauses=intervals([start,*changed,end])
    cells=len({e['cell'] for e in positions})
    if cells<=2 or max(pauses)>5000 or not any(r.get('moving')=='true' for r in positions):
        review.add('sparse movement')
    orders=[r for r in network if r['kind']=='approach']
    buttons=[x for x in data['inputs'] if x['phase']=='chase']
    clicks=[x for x in buttons if x['button']=='battle-approach']
    rhythm=intervals([start]+[x['start'] for x in clicks]+[end])
    if not orders or any(t['species']!=(41,77)[i%2] for i,t in enumerate(orders)):
        review.add('target alternation')
    if len(orders)!=len(clicks) or any(x['mode']!='ready' or x['after']!='ready' for x in clicks):
        review.add('approach / ready click count')
    if max(rhythm)>2000 or min(rhythm)<-1:
        review.add('approach cadence')
    checks=[x['start'] for x in buttons if x['button'] in ('path-go','center')]
    goals={str(k):len({tuple(t['goal']) for t in orders if t['species']==k}) for k in (41,77)}
    if len({tuple(t['goal']) for t in orders})<2:
        review.add('no distinct chase goals')
    return dict(timing=timing,samples=len(samples),sampling_ms=stats(spacing),
                entry=next(iter(entries)) if len(entries)==1 else None,
                cells=cells,changes=len(changed),position_gap_ms=stats(pauses),
                orders=len(orders),goals=goals,clicks=len(clicks),click_gap_ms=stats(rhythm),
                manual_check_times=checks)


def travel(data,entry,review):
    events=data['events']
    start,end=span(events,'travel','offline')
    rows=[r for r in events if r['phase']=='travel']
    phase=[r for r in data['frames'] if r[2]=='travel']
    clicks=[x['start'] for x in data['inputs'] if x['phase']=='travel' and x['button']=='walk-start']
    usable=[r for r in rows if r['kind']=='usable']
    focus=[e['at'] for e in rows if e['kind'] in ('unfocused','hidden')]
    focus.extend(t for t,_,_,m in phase if m in ('unfocused','hidden'))
    focus.extend(e['at'] for e in rows if e['kind']=='sample' and e['mode'] in ('unfocused','hidden'))
    prev=next((e['kind'] for e in reversed(events) if e['at']<start and
               e['kind'] in ('ready','sync','loading','unfocused','hidden')),None)
    if prev in ('unfocused','hidden'):
        focus.append(start)
    if focus or not phase:
        review.add('travel focus or missing frames')
    if len(clicks)!=6 or [r['map'] for r in usable]!=['066','050']*3:
        review.add('travel route or clicks')
    legs=[]
    for i,r in enumerate(usable):
        lo=r['at']-r['ms']
        click=clicks[i] if i<len(clicks) else None
        if not entry or int(r['entry'])!=int(entry)+i+1:
            review.add('travel generation')
        if click is None or not start<=click<=lo<=r['at']<=end or i and click<=usable[i-1]['at']:
            review.add('travel timing order')
        legs.append(dict(map=r['map'],entry=r['entry'],usable_ms=r['ms'],
                         click_to_usable_ms=None if click is None else round(r['at']-click,3),
                         focus_loss=any((click if click is not None else lo)<=t<=r['at'] for t in focus)))
    return dict(legs=legs,focus_events_or_frames=len(focus))


def network_checks(log,count,review):
    def nr(rows,kind,path):
        return sum(r['kind']==kind and r.get('path')=='/api/'+path for r in rows)

    def successful(rows,path):
        return sum(r['kind']=='response' and r['path']=='/api/'+path and 200<=r['status']<300
                   for r in rows)

    def indices(kind):
        return [i for i,r in enumerate(log) if r['kind']==kind]

    travel_marks=indices('travel')
    recovered=indices('recovered')
    approach=indices('approach')
    setup=len(indices('setup-position'))
    moves=nr(log,'request','move')
    if setup>1 or moves!=count+6+setup or successful(log,'move')!=moves or nr(log,'failed','move'):
        review.add('move count or failure')
    if nr(log,'request','game'):
        review.add('unexpected game request')
    for path in ('login','characters/select','logout'):
        if nr(log,'request',path)!=1 or successful(log,path)!=1:
            review.add('session requests: '+path)
    if [log[i]['destination'] for i in travel_marks]!=['066','050']*3 or len(recovered)!=2:
        review.add('network travel or recovery count')
    if not approach or not travel_marks or approach[-1]>=travel_marks[0]:
        review.add('network chase order')
    prior=0
    for i,mark in enumerate(approach+travel_marks):
        if nr(log[prior:mark],'request','move')!=1+(setup if i==0 else 0):
            review.add('movement attribution')
        prior=mark+1
    if approach and nr(log[approach[0]:prior],'request','events'):
        review.add('SSE reopened before fault')
    windows=[]
    for idx in recovered:
        if idx<=prior:
            review.add('network recovery order')
        window=log[prior:idx]
        successes=successful(window,'events')
        opened=next((i for i,r in enumerate(window) if r['kind']=='response' and
                     r['path']=='/api/events' and r['status']==200),len(window))
        states=successful(window[opened:],'state')
        sse=nr(window,'request','events')
        failures=Counter(r['path'] if r['path'] in ('/api/events','/api/state','/api/config')
                         else 'other' for r in window if r['kind']=='failed')
        if sse!=1 or successes!=1 or states!=1 or log[idx]['streams']!=1:
            review.add('reconnect subscription or state')
        if nr(window,'request','move') or nr(window,'request','game'):
            review.add('command during recovery')
        windows.append(dict(check_ms=log[idx]['ms'],subscriptions=sse,open=log[idx]['streams'],
                            sse_ok=successes,state_ok=states,failed=dict(failures)))
        prior=idx+1
    if nr(log[prior:],'request','events') or nr(log[prior:],'request','move'):
        review.add('request after final recovery')
    pending=[r['pending'] for r in log if 'pending' in r]
    if not pending or pending[-1]:
        review.add('HTTP not drained')
    return dict(moves=moves,move_ok=successful(log,'move'),setup=setup,recovery=windows,
                requests_sse=nr(log,'request','events'),pending_peak=max(pending,default=None))


def resources(data,review):
    rows=[r for r in data['metrics'] if r['phase']=='chase']
    if not rows or any(r['streams']!=1 for r in rows):
        review.add('missing metrics or abnormal chase SSE')
    if rows and all(r['http']>0 for r in rows):
        review.add('persistent HTTP in flight')
    result={}
    for k in ('JSHeapUsedSize','Nodes','JSEventListeners','Documents','http','streams','dom'):
        source=rows if k!='dom' else [e for e in data['events'] if e['phase']=='chase' and e['kind']=='sample']
        vals=[r[k] for r in source if k in r]
        if not vals or len(vals)!=len(source):
            review.add('missing '+k)
            continue
        result[k]=dict(**stats(vals),first=vals[0],last=vals[-1])
        if len(vals)>=4 and all(b>a for a,b in pairwise(vals)):
            review.add('monotone '+k+'; check retention')
    return result


def audit(data,log,mode):
    assert mode in ('solo','pair')
    review=set()
    track=chase(data,log,mode,review)
    trip=travel(data,track['entry'],review)
    network=network_checks(log,track['orders'],review)
    measurements=resources(data,review)
    return dict(chase=track,travel=trip,network=network,metrics=measurements,review=sorted(review))
