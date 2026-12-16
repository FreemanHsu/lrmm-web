"""Summarize a single foreground field observer. Never interpolate across map entries."""
from collections import defaultdict
import json
import math
from pathlib import Path
from review_multiplayer_session import stats


def summarize(rows):
    spans = defaultdict(list)
    transitions = []
    counts = defaultdict(int)
    series = 0
    previous = sync = None
    in_world = False
    rows = list(rows)
    # Batches are emitted after the last included frame. Use the browser's
    # request clock, not arrival order, to exclude logout through next login.
    resets = [r['stamp'] for r in rows if r['kind']=='timing' and r['path']=='api/login']
    for r in rows:
        if 'field' not in r:
            continue
        field = r['field']
        values = r['intervals']
        series += 1
        if (r['series']!=series or not 0<len(values)<=120 or
                any(not math.isfinite(x) or x<0 for x in (values if previous else values[1:])) or
                abs(sum(values[1:])-(r['to']-r['from']))>.61):
            raise ValueError('incomplete sample')
        if previous is not None and abs(previous['to']+values[0]-r['from'])>.01:
            raise ValueError('discontinuous time')
        old = previous and previous['field']
        previous = r
        key = (field['map'],field['epoch'],field['entry'])
        if not field['visible']:
            sync = None
            in_world = False
            continue
        mode = field['mode']
        if mode=='sync':
            if sync is None and in_world:
                sync=r['from']
        elif field['open'] and sync is not None:
            origin = r['stamp']-r['to']
            if not any(sync<=stamp-origin<=r['from'] for stamp in resets):
                transitions.append((*key,round(r['from']-sync,2)))
            sync=None
        if mode!='sync' and field['open']:
            in_world=True
        # A 120-frame split is just a buffer flush. Any actual state change
        # makes the first interval a boundary rather than a stable sample.
        spans[key+(mode,)].extend(values if old==field else values[1:])
        counts[key+(field['bars'],)]+=len(values)
    if not series:
        raise ValueError('missing field data')
    return transitions, dict(counts), {k:(len(v),stats(v)) for k,v in spans.items()}


if __name__ == '__main__':
    path=Path(__file__).resolve().parents[1]/'var/multi-9aa-01/timeline.ndjson'
    with path.open() as stream:
        transitions, counts, frame_stats = summarize(map(json.loads,stream))
    print('sync to controls', transitions)
    print('pet frames', counts)
    for key,values in frame_stats.items():
        print(*key,*values)
