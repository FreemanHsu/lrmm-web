"""Pure invariants for the isolated, three-character relations run."""
from collections import Counter
import re


def group_name(group):
    if not re.fullmatch(r'relations(?:[2-9]|[1-9][0-9]+)?',group):
        raise ValueError('expected relations or a new numbered group starting at relations2')
    return group


def fresh(group, players):
    assert group_name(group)==group and set(players)==set('ABC')
    assert all(len(row)==2 and row[0].startswith('c11_') and row[1] for row in players.values())
    assert len({v[0] for v in players.values()})==3


def roster(page,ids,leader,offline=()):
    party=page['party']
    assert page['team']==bool(ids) and bool(page['team_scope'])==bool(ids)
    assert bool(party['id'])==bool(ids) and party['leader']==leader
    assert len(ids)==len(set(ids))==len(party['members'])
    assert {m['id'] for m in party['members']}==set(ids)
    for m in party['members']:
        if m['id'] in offline:
            assert not m['online'] and m['until']>0
            assert not any(m.get(k) for k in ('hp','mp','max_hp','max_mp','map','level'))
            assert m['cell']==[0,0]
        else:
            assert m['online'] and m['map']=='057'
            assert 0<m['hp']<=m['max_hp'] and 0<=m['mp']<=m['max_mp']
    return party['id']


def transition(view,previous):
    party=view['party']
    assert party['version']>0 and party['id']
    if previous:
        prior=previous['party']
        assert prior['id']==party['id'] and party['version']>prior['version']


def reply_fields(sent_id,status,data):
    return dict(request_id=sent_id,status=status,received_id=data.get('request_id'),
                code=data.get('code'),committed=data.get('committed'))


def guild_guard(g,key,name,ids,leader):
    assert key and g['id']==key and g['name']==name and g['version']>0
    assert len(ids)==len(set(ids))==len(g['members'])==3 and leader in ids
    actual={m['id']:m['role'] for m in g['members']}
    assert actual=={uid:('leader' if uid==leader else 'member') for uid in ids}
    assert not g['applicants'] and not g['invited'] and all(m['online'] for m in g['members'])
    return g['version']


def reject(status,body,code):
    expected={'SOCIAL_STATE':409,'SOCIAL_DENIED':403,'STALE_GUILD':409,
              'GUILD_NAME_TAKEN':409,'RATE_LIMITED':429}
    assert status==expected[code] and body==dict(code=code,committed=False)


def prefix(before,after):
    assert before and len(after)>len(before) and after[-len(before):]==before
    assert len(set(after))==len(after) and list(map(int,after))==sorted(map(int,after))


def check_writes(sent,results):
    assert sent and Counter(sent)==Counter(results)
    assert len(set(sent))==len(sent)
