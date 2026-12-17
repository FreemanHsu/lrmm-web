"""Replay private measurements without starting a browser or contacting a service."""
from collections import Counter
import json
import math
from pathlib import Path


def stats(values):
    rows = sorted(values)
    if not rows:
        return {'n': 0}
    return {'n': len(rows), 'p50': rows[math.ceil(.5 * len(rows)) - 1],
            'p95': rows[math.ceil(.95 * len(rows)) - 1], 'max': rows[-1]}


def summary(folder):
    data = {k: [] for k in ('frames', 'inputs', 'events', 'long', 'resources', 'metrics')}
    for line in (folder/'samples.jsonl').read_text().splitlines():
        for key, values in json.loads(line).items():
            data[key].extend(values)
    frames, actions = data['frames'], data['inputs']
    times = [dt for _,dt,phase,mode in frames if phase == 'chase' and mode == 'ready']
    inputs = [v['ms'] for v in actions if v['phase'] == 'chase' and v['button'] == 'battle-approach'
              and v['mode'] == v['after'] == 'ready']
    paces, latency = stats(times), stats(inputs)
    events = data['events']
    network = [json.loads(line) for line in (folder/'network.jsonl').read_text().splitlines()]
    positions = [e for e in events if e['kind']=='position']
    usable = [e for e in events if e['kind']=='usable' and e['phase']=='travel']
    targets = [r for r in network if r['kind']=='approach']
    checks = [v for v in actions if v['phase']=='chase' and v['button'] in ('path-go','center')]
    metrics = data['metrics']
    samples = [e for e in events if e['kind']=='sample' and e['phase']=='chase']
    gaps = [e for e in events if e['kind']=='gap' and e['group'] not in ('hidden','unfocused')]
    phases = sorted({(p,m) for _,_,p,m in frames})
    return dict(ready_ms=sum(times), ready=paces, second_frame=latency,
                phases={p+'/'+m:stats(dt for _,dt,q,n in frames if (q,n)==(p,m)) for p,m in phases},
                interruptions=[e for e in events if e['phase']=='chase' and e['kind'] not in
                               ('sample','phase','gap','ready','position')],
                cells=len({r['cell'] for r in positions}), moving=sum(r.get('moving')=='true' for r in positions),
                usable=stats(e['ms'] for e in usable), usable_ms=[e['ms'] for e in usable],
                maps=[e['map'] for e in usable], approach_count=len(targets),
                species=dict(Counter(str(t['species']) for t in targets)),
                setup_moves=sum(e['kind']=='setup-position' for e in network),
                position_checks=len(checks), position_rate=len(checks)/len(targets) if targets else None,
                presence=dict(Counter('/'.join(str(r.get(k)) for k in ('pets','peers','peerPets')) for r in samples)),
                gaps=gaps, long_tasks=len(data['long']), samples=len(samples),
                resources=dict(Counter(r['phase'] for r in data['resources'])),
                cached=dict(Counter(r['phase'] for r in data['resources']
                                    if not r['transferred'] and r['decoded'])),
                metrics={k:dict(stats(r[k] for r in metrics),first=metrics[0][k],last=metrics[-1][k])
                         for k in metrics[0] if k not in ('phase','at')} if metrics else {})


def assess(result, mode, smoke):
    issues = []
    if smoke:
        issues.append('smoke only')
    if result['ready_ms'] < 600000 or result['interruptions']:
        issues.append('continuous foreground window')
    if not 15.5 <= result['ready'].get('p50',0) <= 17.8:
        issues.append('60 Hz not confirmed')
    if result['ready'].get('p95',math.inf) > 33.4 or result['second_frame'].get('p95',math.inf) > 100:
        issues.append('frame or response threshold')
    if result['maps'] != ['066','050']*3:
        issues.append('incomplete transition timing')
    if set(result['species']) != {'41','77'}:
        issues.append('missing chase target')
    if result['gaps']:
        issues.append('foreground freeze requires investigation')
    if result['cells'] < 2 or result['moving'] < 2 or result['second_frame']['n'] < 300:
        issues.append('insufficient movement')
    if set(result['presence']) != ({'3/1/3'} if mode=='pair' else {'3/0/0'}):
        issues.append('scene population drift')
    return issues


if __name__=='__main__':
    import sys
    print(json.dumps(summary(Path(sys.argv[1])), indent=2))
