"""Pure checks for projections and observed browser actions."""
import re


def group_name(s):
    assert re.fullmatch(r'channelcheck(?:[2-9]|[1-9][0-9])?',s)
    return s


def nav(rows):
    assert [r['key'] for r in rows]==['battle-hud','game-gold','pet-panel','skill-panel','quest-panel']
    assert all(r['hit'] and r['focus'] for r in rows)


def channels(rows):
    assert len(rows)==6 and dict(rows)==dict(nearby=False,world=False,private=False,
                                               team=True,guild=True,announcement=True)


def peers(frames,path,absent=False):
    positions=[]
    for f in frames:
        hits=[r for r in f['images'] if r['path']==path]
        assert len(hits)<=1 and not (absent and hits)
        if hits:
            row=hits[0]
            assert row['alpha']==1
            positions.append((row['x']+80,row['y']+120))
    if absent:
        assert len(frames)>=2
        return len(frames)
    assert len(set(positions))>=4
    return dict(samples=len(positions),distinct=len(set(positions)),first=positions[0],last=positions[-1])


def audience(rows,token):
    assert len(rows)==3
    for i,row in enumerate(rows):
        wanted=[('nearby','近'+token)] if i<2 else []
        wanted.append(('world','远'+token))
        assert [(k,s) for k,s in row if s.endswith(token)]==wanted


def unique(rows):
    ids=[item['id'] for item in rows]
    assert ids and all(k.isdecimal() for k in ids) and list(map(int,ids))==sorted(set(map(int,ids)))


def held_page(page,first,old):
    unique(page['messages'])
    assert all(int(x['id'])<int(first) for x in page['messages'])
    assert sum(x['text']==old and x['channel']=='private' for x in page['messages'])==1
