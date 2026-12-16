"""Five private accounts, six independent saves. No game connections or writes."""
from copy import deepcopy
import sys

from review_client_saves import Mismatch, check, compare, snapshot
from review_east_coast import LOGIN, rows, runtime, session, timeline

RUN = 'joint-audit-04'
ORIGIN = {'A':'9bq-01/A-final','B':'8bu-01/B-final','C':'8bu-01/C-final','F':'10w-02/C-finnagain','D':'7ar-02/D-final','E':'7aq-01/E-relog'}
# Prior release, final release, fresh entry epochs and browser map generations.
WINDOWS = {
    'A':((2153,3395312183),(2158,3403233166),[(2154,4),(2156,9)]),
    'B':((871,1723427099),(876,1726387336),[(872,4),(874,9)]),
    'C':((436,743702473),(445,755673795),[(437,4),(439,9),(441,14),(443,19)]),
    'D':((279,492097317),(285,502528529),[(281,7),(283,12)]),
    'E':((171,319519473),(176,329938795),[(172,4),(174,9)]),
}


def verify_save(role, before, current):
    # This checkpoint needs no T373 exclusions, even for deployed pets.
    check(before['world']['synthesis_techniques']==current['world']['synthesis_techniques'] and
          before['operations']==current['operations'],'techniques and history')
    world = current['world']
    check(not world['pickup_pending'] and not world['combat']['target'],'field')
    owner, = [m for m in current['latest'] if m['slot']==0]
    check(owner['position_valid'] is True and not owner.get('position_requires_resync')
          and owner['cell']==owner['target']==world['player']['cell'],'position')
    return compare('Cf' if role=='F' else role,before,current)


def verify(seat):
    start,end,epochs = WINDOWS[seat]
    expected = LOGIN*len(epochs)
    if seat=='A':
        expected.insert(2,'api/guild/members')
    events,states = session(RUN,seat,start,end,expected,revision='7e367b62')
    pages = [r for r in timeline(RUN) if r['seat']==seat]
    check([(r['epoch'],r['entry']) for r in pages if r.get('ready_edge')]==epochs,'ready')
    check([(e['epoch'],e['map']) for e in rows(events,'entry')]==[(n,'057') for n,_ in epochs],'entries')
    check([e['epoch'] for e in rows(events,'phase') if e.get('reason')=='LoginRejected']==
          ([280] if seat=='D' else []),'lobby')
    exits = [r for r in rows(pages,'audit') if r['phase']=='offline']
    check([r['epoch'] for r in exits]==[n+1 for n,_ in epochs],'separate exits')
    for row in exits:
        saved = snapshot(RUN+'/'+seat+'-'+row['tag'])
        check(saved['epoch']==row['epoch'] and saved['phase']=='offline' and not saved['pending']
              and not saved['world']['player'],'offline')
    check([r['tag'] for r in rows(pages,'matched')]==list(states),'online audits')
    if seat=='A':
        roster, = rows(pages,'roster')
        check(roster['epoch']==2154 and roster['count']==roster['online']==3
              and roster['leaders']==1 and roster['matching'],'guild')
        verify_save('A',states['initial'],states['roster'])
    else:
        check(not rows(pages,'roster'),'no other lookup')
    guilds = {}
    for role,tags,visits in [(seat,('initial','final'),epochs[-2:])]+(
            [('F',('finn','finnagain'),epochs[:2])] if seat=='C' else []):
        prior = snapshot(ORIGIN[role])
        for tag,visit in zip(tags,visits,strict=True):
            state = states[tag]
            check((state['epoch'],state['entry_generation'])==visit and
                  prior['epoch']<state['epoch'],'independent selection')
            guilds[role] = verify_save(role,prior,state)
            prior = state
    return guilds


def audit():
    guilds = {}
    for seat in WINDOWS:
        guilds.update(verify(seat))
    check(len(guilds)==6 and guilds['A'] and guilds['A']==guilds['B']==guilds['C'],'guild scope')
    # A former member's stale guild number alone cannot authorize a lookup.
    final = snapshot(RUN+'/D-final')
    for path in [('world','player','gold'),('world','player','guild','rank'),
                 ('social','party_size'),('latest',0,'target',0),('epoch',)]:
        altered = deepcopy(final)
        obj = altered
        for key in path[:-1]:
            obj = obj[key]
        obj[path[-1]] += 1
        try:
            verify_save('D',final,altered)
        except Mismatch:
            continue
        raise Mismatch('modified checkpoint accepted')
    print('12 entries and exits, 6 saves, 1 leader and 3 members online. Five altered records rejected.')


if __name__=='__main__':
    check(sys.argv[1:] in ([],['--runtime']),'arguments')
    audit()
    if sys.argv[1:]:
        runtime({s:end[0] for s,(_,end,_) in WINDOWS.items()})
