import re


def group_name(v):
    if not re.fullmatch('walkchecks[1-9][0-9]*',v):
        raise ValueError('expected a walkchecks group')
    return v


def visits(rows):
    assert [v['map'] for v in rows]==['057','003','057','003','057']
    for v in rows:
        assert v['draws'] and not v['wrong']
    assert rows[0]['atlas']==rows[2]['atlas']==rows[4]['atlas']
    assert rows[1]['atlas']==rows[3]['atlas']!=rows[0]['atlas']


def animation(rows,zone):
    assert len(rows)>1 and all(r['map']==zone for r in rows)
    duration=rows[-1]['at']-rows[0]['at']
    assert duration>=12000
    seq={}
    for frame in rows:
        for o in frame['objects']:
            assert o['speed']>0
            seq.setdefault(o['id'],[]).append((frame['at'],o))
    objects=[]
    for uid,history in seq.items():
        if len(history)!=len(rows):
            continue
        distinct=[]
        for t,o in history:
            key=[o['action'],o['step'],o['texture'],o['src']]
            if not distinct or distinct[-1][1]!=key:
                distinct.append((t,key))
        # Two full equal sequences of transitions back to the initial source.
        cycles=[]
        for n in range(2,(len(distinct)-1)//2+1):
            if all(distinct[i][1]==distinct[i+n][1] for i in range(n+1)):
                cycles=[distinct[i][0]-distinct[i-n][0] for i in (n,2*n)]
                break
        objects.append(dict(id=uid,initial=history[0][1],changes=len(distinct)-1,periods_ms=cycles,
                            pixel_variants=len({o['hash'] for _,o in history})))
    return dict(map=zone,frames=len(rows),duration_ms=duration,objects=objects,
                repeated=[o['id'] for o in objects if o['periods_ms']])


def trend(rows,phase):
    assert len(rows)>=7 and rows[-1]['t']-rows[0]['t']>=30
    assert all(r['uid']==rows[0]['uid'] and not r['target'] and r['rest']==(phase=='rest')
               and r['place']==('pocket' if phase=='pocket' else 'team') for r in rows)
    assert all(r['level']==rows[0]['level'] and r['max_hp']==rows[0]['max_hp'] and
               r['max_mp']==rows[0]['max_mp'] and r['hp']>0 for r in rows)
    return {k:dict(start=rows[0][k],end=rows[-1][k],cap=rows[0]['max_'+k],
                   depleted=rows[0][k]<rows[0]['max_'+k],values=[r[k] for r in rows]) for k in ('hp','mp')}


def movement(req,ack,uid,cell,status):
    assert req['action']=='pet_move' and req['target']==uid and [req['x'],req['y']]==list(cell)
    if status==200:
        assert req['input_seq']==ack['input_seq']
    else:
        assert status==422 and ack==dict(code='BLOCKED',committed=False)
