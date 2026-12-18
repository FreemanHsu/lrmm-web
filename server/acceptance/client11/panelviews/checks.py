"""Pure checks for the four ordinary journal views."""
import re

GROUPS = dict(main='主线',side='支线',challenge='挑战',bounty='悬赏')
FIELDS = ('npc','dialog','objective','reward','reason')


def group(value):
    if not re.fullmatch(r'panelviews[1-9][0-9]*',value):
        raise ValueError('fresh panelviews group required')
    return value


def sample(rows):
    by_id={q['id']:q for q in rows}
    assert len(by_id)==len(rows)==80 and 401 in by_id and 1 in by_id
    assert {q['category'] for q in rows}==set(GROUPS)
    longest=max(rows,key=lambda q:len(q['dialog']))['id']
    ids=[401,1,rows[0]['id'],rows[-1]['id']]
    for category in GROUPS:
        ids.append(next(q['id'] for q in rows if q['category']==category))
    ids.append(max(rows,key=lambda q:len(q['reward']))['id'])
    ids.append(next(q['id'] for q in rows if not q['allowed'] and q['reason']))
    return [i for i in dict.fromkeys(ids) if i!=longest]+[longest]


def issues(q,view):
    errors=[]
    name=f" · {GROUPS[q['category']]} {q['id']} {q['title']}"
    if view['id']!=str(q['id']) or not view['title'].endswith(name):
        errors.append('selection')
    if any(view['data'].get(k)!=str(q[k]).lower() for k in ('near','allowed','state','map')):
        errors.append('metadata')
    cell=','.join(map(str,q['cell']))
    expected={k:q[k] or '' for k in FIELDS}
    expected['npc']=f"{q['npc']} · {q['map']} ({cell})"
    end=None
    for k in FIELDS:
        m=view['fields'][k]
        if m['text']!=expected[k]:
            errors.append(k+'-text')
        if not expected[k]:
            continue
        if m['height']<=0 or m['overflow']:
            errors.append(k+'-clipped')
        if end is not None and m['top']<end-1:
            errors.append(k+'-overlap')
        end=m['bottom']
    if view['submit']!=['接取任务','交付任务','再次接取' if q['repeat'] else '已完成'][q['state']]:
        errors.append('action')
    if view['disabled']!=(not q['near'] or q['state']==2 and not q['repeat']):
        errors.append('distance')
    return errors


def coverage(reports):
    assert [r['view'] for r in reports]==[[1280,720],[1366,768],[1440,900],[1920,1080]]
    assert len({r['epoch'] for r in reports})==4
    for r in reports:
        assert set(r['categories'])==set(GROUPS)
        assert r['selected'][-1]==r['longest'] and r['selected'].count(401)>=1
        assert r['screenshot_count']>=6
    return [(r['view'][0],e) for r in reports for e in r['issues']]
