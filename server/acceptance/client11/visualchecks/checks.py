"""Pure evidence classifiers. Keep unsupported visual features separate."""
import re


def group_name(value):
    if not re.fullmatch(r'visualchecks[1-9][0-9]*',value):
        raise ValueError('expected visualchecksN')
    return value


def cues(rows,owner,observer):
    assert len({r['v'] for r in rows})==len(rows)
    hits=[r['v'] for r in rows if r['id'].startswith('tick-') and
          re.search(r' -[1-9]\d*(?: |$)',r['result'])]
    assert not any('拾取 ' in r['result'] for r in rows)
    assert owner==len(hits) and observer==0
    return hits


def portrait(frames,pack,remote):
    lookup={}
    for clip in pack['clips']:
        for step in clip['steps']:
            lookup.setdefault(step['tile'],set()).add((clip['action'],clip['direction']))
    poses=[]
    for f in frames:
        assert f['visible'] and f['map']=='003'
        image,=[i for i in f['images'] if i['path']=='/'+pack['atlas']]
        w,h=pack['tile_width'],pack['tile_height']
        assert (image['w'],image['h'])==(image['dw'],image['dh'])==(w,h)
        assert image['alpha']==1 and not (image['sx']%w or image['sy']%h)
        tile=image['sy']//h*pack['atlas_columns']+image['sx']//w
        candidates=lookup[tile]
        active=f['peer' if remote else 'target']
        poses.append(dict(seq=f['seq'],tile=tile,target=active,options=sorted(candidates),
                          foot=[image['x']+pack['anchor'][0],image['y']+pack['anchor'][1]]))
    assert poses
    return poses


def unique(poses,action,target):
    return sorted({(p['options'][0][1],p['tile']) for p in poses
                   if p['target']==target and len(p['options'])==1 and p['options'][0][0]==action})


def rings(a,b,key):
    assert not any(f['rings'] or f['casting'] for f in b)
    assert not a[-1]['casting'] and not a[-1]['rings']
    lit=[f for f in a if f['rings']]
    assert all(f['casting']==key and '施法中' in f['status'] for f in lit)
    return dict(frames=len(lit),radii=len({round(r,2) for f in lit for r in f['rings']}),
                versions=sorted({f['v'] for f in lit}))
