"""Local 10i-01 handoff review. Read only, no identities or raw payloads in output."""
from copy import deepcopy
from functools import lru_cache
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest
from review_trial_menus import RUNTIME

BUILD = '7f1f9c68'
UI = '1b7c9bcc1c793dd45a119e658bb84f6fd2e46dec5c4ba2b911880526efcec8d9'
EPOCHS = {'A':(1696,1698),'B':(556,558,560),'C':(243,245),'E':(19,)}
MOVES = dict(A=9,B=0,C=2,E=0)
BALANCE = dict(A=107906189,B=281971711,C=32993852,E=0)
TRANSFER = 'api/guild/transfer'
MEMBERS = 'api/guild/members'
version = lru_cache(None)(digest)


def tags(seat):
    if seat=='B':
        return ('start','after','relog','final','later','checked','stored','last','out')
    if seat=='E':
        return ('start','after','final','last','out')
    return ('start','after','relog','final','last','out')


def page(rows, seat, epochs, states):
    events = [r for r in rows if r['seat']==seat]
    start = one(events,'start')
    check(start['web']['social-ui.js']==UI,'original UI')
    for name in ('guild_transfer.py','bridge.py','guild_members.py'):
        check(start['gateway'][name]==version(BUILD,'gateway/'+name),'gateway version')
    paths = []
    for i in range(len(epochs)):
        paths.extend(['api/login','api/characters/select'])
        if not i:
            paths.extend(['api/move']*MOVES[seat])
        if seat!='E':
            paths.append(MEMBERS)
        if not i:
            paths.extend([TRANSFER]*dict(A=2,B=3,C=0,E=0)[seat])
        paths.append('api/logout')
    check([r['path'] for r in matching(events,'request')]==paths,'request sequence')
    check([(r['path'],r['status']) for r in matching(events,'response')]==[(p,200) for p in paths],'responses')
    check([(r['epoch'],r['ready_edge']) for r in events if 'ready_edge' in r]==
          [(epoch,ready) for epoch in epochs for ready in (True,False)],'entry boundaries')
    check(tuple(r['tag'] for r in matching(events,'audit'))==tags(seat),'snapshot sequence')
    one(events,'released',epoch=epochs[-1]+1)
    for tag in tags(seat):
        s = states[seat,tag]
        if tag=='out':
            one(events,'audit',tag=tag,epoch=epochs[-1]+1,phase='offline',connections=0,pending=False)
            check(s['phase']=='offline' and s['epoch']==epochs[-1]+1 and not s['pending'],'logout')
            continue
        i = (0 if tag in ('start','after') or seat=='E' else
             2 if seat=='B' and tag in ('checked','stored','last') else 1)
        one(events,'audit',tag=tag,epoch=epochs[i],entry=4+5*i,phase='online',connections=1,pending=False)
        check((s['epoch'],s['entry_generation'])==(epochs[i],4+5*i),'snapshot entry')
        expected = deepcopy(persistent(states[seat,'start']))
        player = expected['player']
        check(player['gold']==BALANCE[seat] and expected['map']=='057','balance/map')
        if i:
            player['cell'] = [94,109] if seat=='B' else [104,106]
            player['guild']['rank'] = 12 if seat=='A' else 10
        check(persistent(s)==expected,'independent save')
        # C8 is shared with other guild operations, including roster reads.
        sent = 0 if seat=='E' or tag in ('start','relog') else 2 if tag=='after' and seat in 'AB' else 1
        check(s['packet_counts'].get('zone:send:200',0)==sent,'guild sends')
        if seat=='E':
            check(not s['packet_counts'].get('zone:receive:200'),'outside guild traffic')


def evidence(rows,states,receipts):
    check(set(r['seat'] for r in rows)==set(EPOCHS) and
          not any(r['kind'] in ('denied','requestfailed','pageerror') for r in rows),'four seats')
    for seat,epochs in EPOCHS.items():
        page(rows,seat,epochs,states)
    requests = matching(rows,'request',path=TRANSFER)
    check([r['seat'] for r in requests]==list('BBBAA'),'transfer sequence')
    times = [r['mono'] for r in requests]
    check(all(0<b-a<30 for a,b in zip(times,times[1:])) and 8.9<times[-1]-times[2]<9,'elapsed')
    replies = matching(rows,'response',path=TRANSFER)
    for i,(request,reply) in enumerate(zip(requests,replies,strict=True)):
        check(reply['seat']==request['seat'] and request['mono']<reply['mono'] and
              (i==4 or reply['mono']<times[i+1]),'transfer reply order')
    for seat in EPOCHS:
        check(one(rows,'audit',seat=seat,tag='start')['mono']<times[0] and
              one(rows,'audit',seat=seat,tag='after')['mono']>times[-1],'same window')
    probes = matching(rows,'probe')
    check([p['events'] for p in probes]==[24,24,34] and all(p['seat']=='E' and p['tag']=='transfer'
          and p['stream_matches']==0 and p['snapshot'] is False and p['visible'] is False for p in probes),
          'outsider marker')
    players = {s:states[s,'start']['world']['player'] for s in EPOCHS}
    check(len({p['name'] for p in players.values()})==4,'distinct players')
    for seat,p in players.items():
        for tag in ('start','after'):
            entities = states[seat,tag]['world']['entities']
            for key,other in players.items():
                if key!=seat:
                    seen = entities['3:'+str(other['entity_id'])]
                    check(seen['name']==other['name'] and seen['entry_generation']>0,'mutual sight')
    a,b = receipts['A'],receipts['B']
    check(a['before']==b['before'] and a['token']!=b['token'],'independent ledger')
    before = a['before']
    check(len(before)==len({i for i,_,_ in before})==len({n for _,_,n in before})==4,'four members')
    ranks = {n:g for _,g,n in before}
    check(sorted(ranks.values())==[10,10,11,12] and players['E']['name'] not in ranks,'one leader')
    for seat,rank in zip('ABC',(11,12,10)):
        p = players[seat]
        check(p['guild']==dict(id=a['guild'],name=a['name'],rank=rank) and ranks[p['name']]==rank,'prior rank')
    check(players['E']['guild']==dict(id=0,name='',rank=0),'outsider')
    for seat,intent in [('A','accept'),('B','propose')]:
        r = receipts[seat]
        check(r['owner']==players[seat]['name'] and r['leader']==players['B']['name'] and
              r['successor']==players['A']['name'] and r['intent']==intent and r['entry']==4 and
              r['epoch']==EPOCHS[seat][0] and r['guild']==a['guild'] and r['name']==a['name'] and
              r['verified'] is True and type(r['result']) is int and r['result']==0,'verified receipt')


def audit():
    with (ROOT/'multi-10i-01/timeline.ndjson').open() as f:
        rows = list(map(json.loads,f))
    states = {(s,t):snapshot(f'10i-01/{s}-{t}') for s in EPOCHS for t in tags(s)}
    receipts = {s:json.loads((folder/'guild-transfer-journal.json').read_text())
                for s,folder in [('A',RUNTIME),('B',RUNTIME/'expansion/account/runtime')]}
    evidence(rows,states,receipts)
    probes = matching(rows,'probe')
    tests = [(probes[-1],'stream_matches',1),(probes[0],'visible',True),(probes[1],'snapshot',True),
             (receipts['A'],'verified',False),(receipts['B'],'result',None),
             (receipts['A'],'intent','propose'),(receipts['A'],'before',receipts['A']['before'][:-1]),
             (receipts['B'],'token',receipts['A']['token']),
             (matching(rows,'request',path=TRANSFER)[-1],'mono',rows[0]['mono']),
             (states['C','after']['packet_counts'],'zone:send:200',2),
             (states['B','stored']['world']['player']['guild'],'rank',12),
             (states['A','last']['world']['player'],'gold',BALANCE['A']-1)]
    for record,key,bad in tests:
        old = record[key]
        record[key] = bad
        try:
            evidence(rows,states,receipts)
        except Mismatch:
            continue
        finally:
            record[key] = old
        check(False,'accepted altered history')
    evidence(rows,states,receipts)


if __name__=='__main__':
    try:
        check(not sys.argv[1:],'arguments')
        audit()
        print('10i-01 verified: four seats, two verified receipts, three outsider probes, 12 negatives rejected.')
    except Mismatch as exc:
        sys.exit(f'Transfer evidence mismatch: {exc}')
    except (OSError, KeyError, ValueError, IndexError, TypeError, subprocess.SubprocessError):
        sys.exit('Missing or inconsistent local transfer evidence')
