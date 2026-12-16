"""Reduce local Chrome measurements without loading accounts, bodies or raw packets."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import re

LOCAL = timezone(timedelta(hours=8))
BOUNDARIES = {'api/login', 'api/logout', 'api/resync', 'api/fault'}
PREP = BOUNDARIES | {'api/characters/select', 'api/characters/create', 'api/characters/templates'}


def stats(values):
    values = sorted(values)
    if not values:
        return None
    return [round(values[math.ceil(p*len(values))-1], 2) for p in (.5, .95, 1)]


def window(rows):
    # One login per sample, never sum clients. Trust only visible intervals
    # bracketed by ready frames. Discard gaps instead of estimating activity.
    frames = [r for r in rows if 'frames' in r]
    edges = [(a['stamp'], b['stamp']) for a,b in zip(frames, frames[1:])
             if all(f['ready'] and f['visible'] and f['map'] for f in (a,b))
             and a['epoch'] == b['epoch'] and a['entry'] == b['entry']
             and 0 < b['stamp']-a['stamp'] <= 12000]
    samples = [r for r in rows if r.get('input') or
               (r['kind']=='timing' and r['path'] not in PREP)]
    points = sorted(set(r['stamp'] for r in samples))
    if len(points)<2:
        return None
    times = [(a,b) for a,b in zip(points,points[1:]) if b-a<=30000]
    net = sum(max(0,min(y,b)-max(x,a)) for x,y in edges for a,b in times)
    clock = lambda t:datetime.fromtimestamp(t/1000, LOCAL).strftime('%H:%M:%S')
    return dict(first=clock(points[0]),last=clock(points[-1]),net_s=round(net/1000,1),
                gaps_s=[round((b-a)/1000,1) for a,b in zip(points,points[1:]) if b-a>30000],
                maps=sorted({r['map'] for r in frames if r['ready'] and r['map']}))


def review(rows, seat):
    groups = []
    active = None
    for r in rows:
        if r['seat']!=seat:
            continue
        if r['kind']=='request' and r['path'] in BOUNDARIES:
            active = None if r['path']=='api/logout' else []
            if active is not None:
                groups.append(active)
        elif active is not None:
            active.append(r)
    all_rows = [r for g in groups for r in g]
    f = [r for r in all_rows if r.get('frames') and r['visible'] and r['ready'] and r['map']]
    requests = [r for r in all_rows if r['kind']=='timing' and r['path'] not in PREP and r['ms']>=0]
    painted = [r['input_frame_ms'] for r in all_rows if 'input_frame_ms' in r]
    return dict(windows=[w for group in groups if (w:=window(group)) and w['net_s']>0],
                samples=len(f),frames=sum(r['frames'] for r in f),
                median_window_p50=stats([r['p50'] for r in f])[0] if f else None,
                p95_window_p95=stats([r['p95'] for r in f])[1] if f else None,
                peak={k:max((r[k] for r in f if r.get(k) is not None),default=None)
                      for k in ('max','dom','heap','queue','updates')},
                n_http=len(requests),http_ms=stats([r['ms'] for r in requests]),
                n_input=len(painted),input_to_second_frame_ms=stats(painted),
                page_errors=sum(r['kind']=='pageerror' for r in rows if r['seat']==seat))


def boundaries(path, start, end, tail_bytes):
    """Count transitions by entity incarnation. Repeated updates are not spawns."""
    current = {}
    counts = Counter()
    with path.open('rb') as stream:
        offset = max(0, path.stat().st_size-tail_bytes)
        stream.seek(offset)
        if offset:
            stream.readline()
            if json.loads(stream.readline())['epoch']>=start:
                raise ValueError('Need a larger log window')
        for line in stream:
            if b'"entity"' not in line[:50] and b'"entity_removed"' not in line[:50]:
                continue
            event = json.loads(line)
            if not start<=event['epoch']<=end:
                continue
            data = event.get('entity') or event
            key = data['key']
            if key[0] not in '0123':
                continue
            kind = 'hero' if key[0]=='3' else 'pet'
            index = event['epoch'],key
            generation = data['entry_generation']
            if event['type']=='entity_removed':
                if current.pop(index,None)!=generation:
                    counts['wrong_exit']+=1
                counts[kind+'_exit']+=1
            elif current.get(index)==generation:
                counts[kind+'_update']+=1
            else:
                if index in current:
                    counts['unannounced_replace']+=1
                current[index] = generation
                counts[kind+'_enter']+=1
    return dict(counts)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    args = parser.parse_args()
    if not re.fullmatch('[a-z0-9-]+',args.run):
        parser.error('Expected a local run label')
    path = Path(__file__).resolve().parents[1]/'var'/('multi-'+args.run)/'timeline.ndjson'
    with path.open() as stream:
        rows = list(map(json.loads,stream))
    print(json.dumps({s:review(rows,s) for s in 'ABCDE' if any(r['seat']==s for r in rows)},ensure_ascii=False))
