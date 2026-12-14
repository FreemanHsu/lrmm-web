"""Check 7p-01 without loading private chats, configurations or raw packets."""
import json
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_remote_appearances import digest

STEPS = [('first',1814,4), ('refresh',1814,4), ('off',1815,5), ('saved',1816,9), ('done',1817,10)]
REQUESTS = ['api/login','api/characters/select','api/logout']*2


def views(rows):
    check(len(rows)==3 and [r['event'] for r in rows]==['chat_state','snapshot','chat_state'],
          'contact events')
    check(len({r['epoch'] for r in rows})==1 and rows[0]['mono']<rows[1]['mono']<rows[2]['mono'],
          'contact ordering')
    for n,r in enumerate(rows):
        complete = n==2
        check(r['friends_view']==('complete' if complete else 'waiting') and
              r['friends_known'] is complete and
              (type(r['friends']) is int and r['friends']==1 if complete else r['friends'] is None),
              'friend scope')
    return round(1000*(rows[2]['mono']-rows[0]['mono']),1)


def transport(rows):
    check({r['seat'] for r in rows}=={'A'} and
          not any(r['kind'] in ('pageerror','requestfailed','denied') for r in rows), 'seat or error')
    check([r['path'] for r in rows if r['kind']=='request']==REQUESTS and
          [(r['path'],r['status']) for r in rows if r['kind']=='response']==[(p,200) for p in REQUESTS],
          'non-read request or response')
    check([(r['epoch'],r['entry'],r['ready_edge']) for r in rows if 'ready_edge' in r]==
          [(1814,4,True),(1814,4,True),(1814,4,False),(1816,9,True),(1816,9,False)], 'entry sequence')
    events = [r for r in rows if r['kind']=='social']
    check([r['epoch'] for r in events]==[1814]*3+[1816]*3, 'social events')
    return [views(events[:3]),views(events[3:])]


def audit():
    with (ROOT/'multi-7p-01/timeline.ndjson').open() as stream:
        rows = [json.loads(line) for line in stream]
    delays = transport(rows)
    start, = [r for r in rows if r['kind']=='start']
    check(start['epoch']==1813 and rows[-1]['kind']=='released' and rows[-1]['epoch']==1817, 'release')
    for path in ('gateway/social_contacts.py','gateway/chat_session.py','web/chat-ui.js','web/social-contacts.js'):
        group, file = path.split('/')
        check(start[group][file]==digest('f1d1640f',path), 'build')
    marks = [r for r in rows if r['kind']=='audit']
    checks = [r for r in rows if r['kind']=='friend_read']
    check([(r['tag'],r['epoch'],r['entry']) for r in marks]==STEPS, 'audit sequence')
    check([(r['tag'],r['epoch'],r['entry']) for r in checks]==[STEPS[i] for i in (0,1,3)], 'page sequence')
    base = snapshot('10aa-01/A-saved')
    check(base['epoch']==1811 and base['social']['friends_known'] is False and
          base['social']['friends'] is None, 'previous scope')
    for mark,(tag,epoch,entry) in zip(marks,STEPS):
        state = snapshot('7p-01/A-'+tag)
        online = tag not in ('off','done')
        check(state['epoch']==epoch and state['entry_generation']==entry and
              state['phase']==mark['phase']==('online' if online else 'offline') and
              state['pending'] is None and mark['pending'] is False and mark['connections']==int(online),
              'checkpoint')
        counts = state['packet_counts']
        check({k:v for k,v in counts.items() if k.startswith('zone:send:')}==
              {'zone:send:100':1,'zone:send:105':1} and counts['zone:receive:246']==2, 'wire counts')
        if online:
            compare('A',base,state)
            check(state['social']['friends_view']=='complete' and
                  state['world']['synthesis_techniques']==base['world']['synthesis_techniques'], 'save scope')
            observation, = [r for r in checks if r['tag']==tag]
            check(observation['visible']==1 and observation['exact'] is True and observation['unchanged'] is True
                  and observation['mono']>=mark['mono'], 'visible match')
        else:
            check(state['social']['friends_view']=='absent' and state['social']['friends'] is None,
                  'logged-out privacy')
    return delays


if __name__=='__main__':
    try:
        print('7p-01: two logins, three visible matches, first roster delays (ms)', audit())
    except (Mismatch, ValueError, KeyError, TypeError, OSError):
        sys.exit('7p-01: evidence mismatch or local files unavailable.')
