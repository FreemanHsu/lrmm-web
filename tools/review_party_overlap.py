"""Read-only 7t-01 audit of two simultaneous party invitations. No network or names."""
from copy import deepcopy
import json
from math import ceil

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest


# zone login and entry generations are observed, not derived from the click count.
SEATS = {
    'A': ('10ad-02/A-final', 2, (1885,9), (1887,14), 'invite', 'invalidated'),
    'D': ('9an-01/D-saved', 7, (154,12), (158,23), 'decline', 'sent_unconfirmed'),
    'E': ('10ad-02/E-final', 0, (136,7), (138,12), 'invite', 'sent_unconfirmed'),
}
OPEN = ('first','overlap','refreshed')


def check_sequence(rows):
    intents = matching(rows, 'intent')
    check([(r['seat'],r['action'],r['to']) for r in intents] ==
          [('A','invite','D'), ('E','invite','D'), ('D','decline','A')], 'intents')
    a,e,d = [r['mono'] for r in intents]
    marks = [one(rows, 'answer', seat='D', tag=t) for t in OPEN]
    edges = [r['mono'] for r in rows if r['seat']=='D' and r.get('ready_edge') is True
             and r['epoch']==154]
    check(len(edges)==2 and edges[0]<a<marks[0]['mono']<e<marks[1]['mono']<
          edges[1]<marks[2]['mono']<d<one(rows,'answer',seat='D',tag='answered')['mono'],
          'offer and refresh order')
    check(len({(r['ticket'],r['until'],r['revision']) for r in marks})==1 and
          type(marks[0]['ticket']) is int and marks[0]['revision']==intents[-1]['revision'],
          'one ticket')
    for r in marks:
        check(1 <= r['left'] <= 30 and r['left']==ceil((r['until']-r['bridge'])/1000)
              and r['buttons']==['accept','decline'], 'answer window')
    check(d*1000 < marks[0]['until'] < one(rows,'answer',seat='D',tag='past')['bridge'],
          'before and after local limit')


def verify(rows, load=snapshot):
    check(set(r['seat'] for r in rows)==set(SEATS), 'seats')
    check(not any(r['kind'] in ('denied','pageerror','requestfailed') for r in rows), 'browser')
    check_sequence(rows)
    for seat,(ref,moves,current,final,action,status) in SEATS.items():
        ev = [r for r in rows if r['seat']==seat]
        start = one(ev, 'start')
        for path in ('web/social-ui.js','web/world-player.js','gateway/social_party_session.py'):
            folder, name = path.split('/')
            check(start[folder][name]==digest('e1baa1f9',path), 'source')
        baseline = deepcopy(load(ref))
        check(start['epoch']==baseline['epoch']+2, 'prior logout')
        baseline['world']['player']['cell'] = [117,99]
        login = ['api/login','api/characters/select']
        walk = login + ['api/move']*moves + ['api/logout'] if moves else []
        paths = walk + login + ['api/party','api/logout'] + login + ['api/logout']
        check([r['path'] for r in matching(ev,'request')]==paths, 'request order')
        check([(r['path'],r['status']) for r in matching(ev,'response')]==[(p,200) for p in paths],
              'responses')
        one(ev,'released',epoch=final[0]+1)
        one(ev,'intent',epoch=current[0],entry=current[1],action=action)
        if moves:
            one(ev,'arrival',segments=moves,hit=True)
        tags = ['initial', *OPEN, 'answered'] if seat=='D' else ['initial','received']
        tags.extend(['past','final'])
        check([r['tag'] for r in matching(ev,'answer')]==tags, 'screen list')
        for tag in tags:
            screen = one(ev,'answer',tag=tag)
            epoch, entry = final if tag=='final' else current
            state = load(f'7t-01/{seat}-{tag}')
            one(ev,'audit',tag=tag,epoch=epoch,entry=entry,connections=1,pending=False)
            check((screen['epoch'],screen['entry'])==(epoch,entry) and
                  (state['epoch'],state['entry_generation'])==(epoch,entry), 'same session')
            check(screen['shown'] and not screen['overflow'] and screen['journals'] and
                  screen['seen']==sorted(set(SEATS)-{seat}), 'meeting')
            check(persistent(baseline)==persistent(state), 'assets')
            if tag in ('initial','final'):
                compare(seat,baseline,state)
            social = state['social']
            active = tag in OPEN
            check(not any(social[k] for k in ('party_messages','party_size','blocked','offers')) and
                  social['trade']=='idle' and social['party_op']==screen['status'] and
                  social['party_invite'] is active, 'party exclusivity')
            check(not screen['expired'] and not screen['fromE'] and
                  all(screen[k] is active for k in ('notice','pageInvite','fromA')), 'target')
            if not active:
                check(not screen['buttons'] and all(screen[k] is None for k in ('left','ticket','until')),
                      'no queued answer')
            result = tag in ('answered','received','past')
            check((screen['operation'],screen['status'])==((action,status) if result else (None,None))
                  and screen['rejected'] is (result and seat=='A')
                  and screen['declined'] is (result and seat=='D'), 'answer recipient')
            receive = (1 if tag=='first' else 2) if active else (
                {'A':1,'D':2,'E':0}[seat] if result else 0)
            counts = state['packet_counts']
            check(counts.get('zone:send:201',0)==int(result) and
                  counts.get('zone:receive:201',0)==receive==screen['recv'], 'C9 totals')
        exits = [('before',current[0]+1),('off',final[0]+1)]
        if moves:
            exits.append(('parked',current[0]-1))
        for tag,epoch in exits:
            state = load(f'7t-01/{seat}-{tag}')
            one(ev,'audit',tag=tag,epoch=epoch,connections=0,pending=False)
            check(state['phase']=='offline' and state['epoch']==epoch and state['pending'] is None,
                  'offline')


def controls(rows):
    for seat,tag,key,value in [
            ('D','overlap','ticket',None), ('D','refreshed','until',0),
            ('D','first','left',0), ('D','overlap','fromE',True),
            ('D','overlap','recv',1), ('D','past','buttons',['decline']),
            ('A','received','rejected',False), ('E','received','rejected',True),
            ('E','past','status','invalidated'), ('D','final','pageInvite',True)]:
        changed = deepcopy(rows)
        one(changed,'answer',seat=seat,tag=tag)[key] = value
        try:
            verify(changed)
        except Mismatch:
            continue
        raise Mismatch('negative control')


if __name__=='__main__':
    with (ROOT/'multi-7t-01/timeline.ndjson').open(encoding='utf8') as file:
        rows = list(map(json.loads,file))
    verify(rows)
    controls(rows)
    print('7t: 2 invitations, 1 manual refusal, 3 independent saves, 10 negative controls OK')
