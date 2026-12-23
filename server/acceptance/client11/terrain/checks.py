"""Offline checks of observed rendering. No page or database access."""
import math
import re
from ..walking.checks import project, zone


def group_name(value):
    if not re.fullmatch(r'terrain(?:[1-9][0-9]*)?',value):
        raise ValueError('terrain group required')
    return value


def markers(rows, first, reverse, stop, end):
    assert first < reverse < stop
    counts = {first:0, reverse:0}
    correction = distinct = 0
    for f in rows:
        assert f['map']=='057' and f['native']
        x,y = f['pos']
        w,h = f['size']
        u,v = math.trunc(x*278/16384), math.trunc(y*139/8192)+68
        wanted = [(u-3)*w/280,(v-3)*h/140,7*w/280,7*h/140]
        assert all(abs(a-b)<1e-6 for a,b in zip(f['rect'],wanted,strict=True))
        assert f['rgb']==[0,255,0,255]
        a,b = f['cell']
        assert f'({a}, {b})' in f['label']
        if f['moving'] and f['seq'] in counts:
            counts[f['seq']]+=1
            i,j = project((a,b))
            distinct += (u,v)!=(math.trunc(i*278/16384),math.trunc(j*139/8192)+68)
        if f['seq'] in (reverse,stop) and 0<=f['dt']<100 and math.hypot(*f['offset'])>0:
            correction+=1
    last=rows[-1]
    assert not last['moving'] and last['seq']==stop and tuple(last['cell'])==end
    assert tuple(last['pos'])==project(end) and min(counts.values())>0 and distinct>0
    return dict(frames=len(rows),moving=counts,distinct_from_cell=distinct,correction_frames=correction,end=end)


def objects(visits):
    assert [v['map'] for v in visits]==['057','003','057']
    reports=[]
    for v in visits:
        samples=v['samples']
        assert len(samples)==16 and samples[-1]['dt']>=1500
        history={}
        for s in samples:
            layers=[]
            for o in s['objects']:
                assert o['atlas']==v['atlas']
                layers.append([2,0,1].index(o['layer']))
                history.setdefault(o['id'],[]).append(o)
            assert layers==sorted(layers)
        repeated=[seq for seq in history.values() if len(seq)==16]
        reports.append(dict(map=v['map'],first=len(samples[0]['objects']),repeated=len(repeated),
            speed_positive=sum((seq[0].get('speed') or 0)>0 for seq in repeated),
            changed=[seq[0]['id'] for seq in repeated if any(o!=seq[0] for o in seq)]))
    assert visits[0]['atlas']==visits[2]['atlas']!=visits[1]['atlas']
    return reports
