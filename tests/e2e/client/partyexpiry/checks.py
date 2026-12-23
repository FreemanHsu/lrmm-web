"""Independent assertions for the actual invitation and its receipt."""
import re


def group(name):
    if not re.fullmatch(r'partyexpiry[1-9][0-9]*',name):
        raise ValueError('new numbered partyexpiry group required')
    return name


def invitation(sent,received,aid,bid,team,previous,start,finish):
    assert sent==received and sent['id'] and sent['id'] not in previous
    assert (sent['from'],sent['target'],sent['group'])==(aid,bid,team)
    assert start-5 <= sent['expires']-60000 <= finish+5
    return sent['id']


def expired(key,deadline,captured,released,elapsed,cmd,resubmitted,status,body):
    assert captured<deadline<=released and released-captured<12000
    assert elapsed>=60000
    assert cmd==resubmitted and cmd['request_id'] and cmd['action']=='accept'
    assert cmd['key']==key and cmd['party_version']==0
    assert status==409 and body==dict(code='PARTY_INVITE',committed=False)


def outside(view):
    party=view['party']
    assert not any((party['id'],party['leader'],party['members'],party['incoming'],party['outgoing'],
                    view['team'],view['team_scope']))
    assert not any(row['channel']=='team' for row in view['messages'])


def sequence(rows):
    expected=['create','invite','cancel','invite','reject','invite','accept','invite','accept','leave','leave']
    assert [r['action'] for r in rows]==expected
    assert [r['status'] for r in rows]==[200]*6+[409]+[200]*4
    assert [r['actor'] for r in rows]==list('AAAABABABBA')
    assert len({r['request_id'] for r in rows})==len(expected)
    assert len({rows[n]['key'] for n in [2,4,6,8]})==4
