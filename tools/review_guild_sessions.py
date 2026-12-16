"""Offline audit of 7j/7k and 10s. Never print private snapshots, names or chat bodies."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import groupby
import json
import subprocess
import sys

from review_client_saves import ROOT, ROLES, Mismatch, check, compare, snapshot

# Each tuple describes a login, the visible member checks in it and the logout.
# The number following a view is the number of messages in the current list.
VIEWS = {
    '10s-01': {
        **{s: ['roster:0', 'recheck:0'] for s in 'ABDE'},
        'C': ['roster:0', 'finn:0 finnreload:0', 'finnagain:0', 'recheck:0'],
    },
    '7j-01': {
        'A': ['roster:0 second:1 m2:1 beforelogout:2', 'fresh:0 stale:0 received:1'],
        'B': ['roster:0 second:1 still:2 m3:2', 'relog:0'],
        'C': ['roster:0 m1:0', 'finn:0 outsider:0 finnreload:0', 'back:0 relog:0 received:1', 'last:0'],
        'D': ['base:0', 'relog:0'],
        'E': ['base:0 end:0', 'relog:0'],
    },
    '7k-01': {
        'A': ['earlier:0 before:0 joined:0 warned:0 renewed:0 received:1', 'beforelist:0 final:0'],
        'B': ['earlier:0 warned:0 kept:0 still:0 renewed:0', 'final:0'],
        'C': ['active:0 stale:0 fresh:1', 'final:0'],
    },
}
# L = read list, M = send once, no other game requests permitted.
ACTIONS = {
    '10s-01': dict(A=['L','L'], B=['L','L'], C=['L','','','L'], D=['',''], E=['','']),
    '7j-01': dict(A=['LM','L'], B=['LM','L'], C=['LM','','L',''], D=['',''], E=['','']),
    '7k-01': dict(A=['LL','L'], B=['LL','L'], C=['LMM','L']),
}
MESSAGES = {
    '10s-01': [],
    '7j-01': [('first','m1','C','ABC'), ('second','m2','A','AB'), ('restored','m3','B','ABC')],
    '7k-01': [('first','stale','C','C'), ('new','fresh','C','AC')],
}
VERSIONS = {'7j-01':'010edd7e', '7k-01':'775c5be5', '10s-01':'8a69b955'}


@lru_cache(maxsize=None)
def source_hash(run, path):
    content = subprocess.check_output(['git','show',VERSIONS[run]+':'+path], cwd=ROOT.parent)
    return sha256(content).hexdigest()


def matching(rows, kind, **where):
    return [r for r in rows if r['kind']==kind and all(r[k]==v for k,v in where.items())]


def one(rows, kind, **where):
    result = matching(rows,kind,**where)
    check(len(result)==1, 'missing or repeated '+kind)
    return result[0]


def check_messages(run, rows):
    sends = matching(rows,'request',path='api/guild/chat')
    plan = MESSAGES[run]
    check([r['seat'] for r in sends]==[x[2] for x in plan], 'send order')
    compositions = matching(rows,'composition')
    order = {'7j-01':'CAB','7k-01':'ACC','10s-01':''}[run]
    check([r['seat'] for r in compositions]==list(order) and
          all(r['commit'] is True for r in compositions),'IME commits')
    if run=='7k-01':
        draft = compositions.pop(0)
        check(one(rows,'membership',seat='A',tag='earlier')['mono'] < draft['mono'] <
              one(rows,'membership',seat='A',tag='before')['mono'],'unsent draft')
    watches = {}
    for i, (tag,marker,sender,readers) in enumerate(plan):
        start = sends[i-1]['mono'] if i else 0
        sent = sends[i]['mono']
        check(start < compositions[i]['mono'] < sent,'composition before send')
        stop = sends[i+1]['mono'] if i+1<len(sends) else float('inf')
        check(start<one(rows,'membership',seat=sender,tag=marker)['mono']<sent,'sender list')
        for seat in VIEWS[run]:
            watches[seat,tag] = marker
            watch = one(rows,'watch',seat=seat,tag=tag,marker=marker)
            check(start<watch['mono']<sent,'capture before send')
            probes = matching(rows,'probe',seat=seat,tag=tag)
            # B also checked the first marker after manually refreshing at the end.
            extra = run=='7k-01' and seat=='B' and tag=='first'
            count = 2 if run=='7k-01' and seat in 'AB' and tag=='first' else (
                3 if run=='7j-01' and seat=='C' and tag=='second' else 1)
            check(len(probes)==count,'missing or repeated probe')
            for j,p in enumerate(probes):
                if extra and j==1:
                    check(stop<one(rows,'membership',seat='B',tag='renewed')['mono']<p['mono'],
                          'post-refresh history')
                else:
                    check(sent<p['mono']<stop,'capture after send')
                visible = seat in readers
                check(p['events']>0 and p['stream_matches']==int(visible)
                      and p['visible'] is visible and p['snapshot'] is visible,'delivery or privacy')
    if run=='7j-01':
        for tag,marker,enter,leave in [('residual','m1','finn','out2'), ('back1','m1','relog','out3'),
                                       ('back2','m2','relog','out3'), ('last','m3','last','offline')]:
            watches['C',tag] = marker
            watch = one(rows,'watch',seat='C',tag=tag,marker=marker)
            lower = one(rows,'membership',seat='C',tag=enter)['mono']
            upper = one(rows,'audit',seat='C',tag=leave)['mono']
            probes = matching(rows,'probe',seat='C',tag=tag)
            check(watch['mono']<lower and len(probes)==(2 if tag=='residual' else 1),'switch window')
            for p in probes:
                check(lower<p['mono']<upper and p['events']>0 and p['stream_matches']==0
                      and not p['snapshot'] and not p['visible'],'cross-slot history')
    check(Counter((r['seat'],r['tag'],r['marker']) for r in matching(rows,'watch'))==
          Counter((s,t,v) for (s,t),v in watches.items()),'watch list')
    check(all((r['seat'],r['tag']) in watches for r in matching(rows,'probe')),'untracked probe')


def check_view(run, seat, role, r, total):
    tag = r['tag']
    member = role in ('A','B','C')
    listed = member and tag not in ('back','beforelist')
    check(r['rank']==ROLES[role][1] and r['slot']==(2 if seat=='A' else int(role=='Cf')),'rank or slot')
    check(r['former']==(role in ('D','E')) and r['outsider']==(role=='Cf'),'outside membership')
    check(r['memberMeta']==r['canList']==member and r['status']==('available' if member else None),'list access')
    check(r['mode']==('member' if listed else None) and r['channel']==r['composer']==r['send']==listed
          and r['controls']==r['rendered']==r['count']==(3 if listed else 0),'channel controls')
    check(r['messages']==total,'message count')
    offline = (seat=='A' and tag in ('fresh','stale','received') or seat=='B' and tag=='relog')
    if run=='7k-01':
        offline = seat in 'AB' and tag in ('earlier','before','joined','warned','kept','still')
        warning = tag in ('warned','kept','still')
        draft = seat=='A' and tag in ('before','joined','warned')
        check(r['warning']==r['warnUI']==warning and r['draft']==r['typed']==draft,'notice and draft')
        check(r['listOffline']==int(offline) and r['listOnline']==r['count']-int(offline),'online labels')
    expected = [['A',True,True],['B',False,True],['C',False,not offline]] if listed else []
    check(r['roster']==expected,'leader, members or queried presence')


def check_seat(run, seat, events):
    start = one(events,'start')
    for path in ('web/index.html','web/guild-view.js','web/social-ui.js','web/world-player.js',
                 'gateway/guild_members.py','gateway/guild_view.py','gateway/standalone.py'):
        area,name = path.split('/')
        check(start[area][name]==source_hash(run,path),'source version')
    check(start['entry_script']=='gateway/standalone.py' and not matching(events,'pageerror')
          and not matching(events,'requestfailed'),'browser or gateway')
    if run=='10s-01':
        check(start['gateway']['guild_invitation.py']==source_hash(run,'gateway/guild_invitation.py'),
              'invitation source')
    paths = []
    for actions in ACTIONS[run][seat]:
        paths += ['login','characters/select'] + ['guild/members' if a=='L' else 'guild/chat' for a in actions] + ['logout']
    kinds = ('request','response','timing')
    actual = [(r['kind'],r['path']) for r in events if r['kind'] in kinds]
    check(actual==[(kind,'api/'+p) for p in paths for kind in kinds],'request or response sequence')
    check(all(r['status']==200 for r in matching(events,'response')),'HTTP status')
    logins = matching(events,'request',path='api/login')
    logouts = matching(events,'request',path='api/logout')
    epochs = []
    for i, spec in enumerate(VIEWS[run][seat]):
        other_slot = {'7j-01':(1,3), '7k-01':(), '10s-01':(1,2)}
        role = 'Cf' if seat=='C' and i in other_slot[run] else seat
        base = ('joint-audit-03/C-finnagain' if role=='Cf' else
                ('7h-01' if run=='7j-01' else '7j-01')+f'/{seat}-relog')
        if run=='10s-01':
            base = '7j-01/C-finn' if role=='Cf' else ('9t-01' if seat=='B' else '7l-01')+f'/{seat}-final'
        previous = snapshot(base)
        # The historical Finn export predates the ten technique columns.
        technique_base = snapshot('7j-01/C-finn') if role=='Cf' else previous
        check(technique_base['world']['synthesis_techniques_complete'] is True,'technique baseline')
        inside = [r for r in events if logins[i]['mono']<r['mono']<logouts[i]['mono']]
        audits = matching(inside,'audit')
        if run=='10s-01':
            tags = ['start ready roster', 'relog final']
            if seat=='C':
                tags[1:1] = ['finn finnreload', 'finnagain']
            check([a['tag'] for a in audits]==tags[i].split(),'missing checkpoint')
            # The first pass caught two clients before recovery. Never count them as ready.
            if not i and seat in 'DE':
                pre = audits.pop(0)
                early = snapshot(f'{run}/{seat}-start')
                expected = ('characters',78,10) if seat=='D' else ('reconnecting',84,8)
                for view, key in ((pre,'entry'),(early,'entry_generation')):
                    check((view['phase'],view['epoch'],view[key])==expected and not view['pending'],'pre-entry state')
                check(not pre['connections'] and early['world']['player'] is None,'premature player')
        active = matching(inside,'audit',phase='online')
        check(active and (len(audits)==len(active) or run=='7k-01' and seat=='C' and i==1 and
              [r['phase'] for r in audits]==['entering','online','online']),'online audits')
        epoch,entry = active[0]['epoch'],active[0]['entry']
        check(epoch>previous['epoch'] and (not epochs or epoch>epochs[-1]),'independent login')
        epochs.append(epoch)
        for a in audits:
            saved = snapshot(f"{run}/{seat}-{a['tag']}")
            check(not a['pending'] and a['connections']==1 and a['epoch']==saved['epoch']==epoch
                  and a['entry']==saved['entry_generation']==entry and saved['phase']==a['phase'],'entry binding')
            if a['phase']=='entering':
                check(saved['world']['player'] is None,'premature world')
                continue
            compare(role,previous,saved)
            if run=='10s-01' and a['tag'] in ('ready','roster','relog','final'):
                peers = [e['name'] for e in saved['world']['entities'].values() if e['kind']==3]
                names = [snapshot(f"{run}/{s}-{a['tag']}")['world']['player']['name'] for s in 'ABCDE' if s!=seat]
                check(len(set(names))==4 and sorted(peers)==sorted(names),'visible peers')
            w = saved['world']
            check(not w['pickup_pending'] and w['synthesis_techniques_complete'] is True and
                  w['synthesis_techniques']==technique_base['world']['synthesis_techniques']
                  and all(v=='confirmed' for v in saved['operations'].values()),'pending or techniques')
        views = matching(inside,'membership')
        check([r['tag'] for r in views]==[v.split(':')[0] for v in spec.split()],'view order')
        for view, token in zip(views,spec.split()):
            check(view['epoch']==epoch and view['entry']==entry,'view scope')
            check_view(run,seat,role,view,int(token.split(':')[1]))
        if run=='7k-01':
            expected = ([8,8,8,8,10,10] if seat=='A' else [8,8,8,8,10] if seat=='B' else [8,8,8])
            if i:
                expected = {'A':[16,18], 'B':[18], 'C':[20]}[seat]
            check([v['revision'] for v in views]==expected,'unexpected roster version')
        stop = logins[i+1]['mono'] if i+1<len(logins) else float('inf')
        leave = one([r for r in events if logouts[i]['mono']<r['mono']<stop],'audit')
        saved = snapshot(f"{run}/{seat}-{leave['tag']}")
        check(leave['epoch']==saved['epoch']>epoch and leave['phase']==saved['phase']=='offline'
              and not leave['connections'] and not leave['pending'] and saved['pending'] is None
              and saved['world']['player'] is None,'logout')
    release = one(events,'released')
    check(release['epoch']==leave['epoch'] and release['mono']>leave['mono'],'release')
    edges = [(r['epoch'],r['ready_edge']) for r in events if 'ready_edge' in r]
    check([k for k,_ in groupby(edges)]==[(e,b) for e in epochs for b in (True,False)],'ready transitions')


def verify(run, rows):
    check(all(a['mono']<=b['mono'] for a,b in zip(rows,rows[1:])),'timeline order')
    check(set(r['seat'] for r in rows)==set(VIEWS[run]),'seats')
    guilds = {snapshot(f'{run}/{seat}-start')['world']['player']['guild']['id'] for seat in 'ABC'}
    check(len(guilds)==1 and all(guilds),'member guild identity')
    check_messages(run,rows)
    if run=='7k-01':
        posts = matching(rows,'request',path='api/guild/chat')
        for seat in 'AB':
            def mark(tag):
                return one(rows,'membership',seat=seat,tag=tag)['mono']
            first,second = (r['mono'] for r in posts)
            check(mark('earlier')<first<mark('warned')<second,'notice timing')
            if seat=='A':
                check(mark('warned')<mark('renewed')<second<mark('received'),'recipient refresh')
            else:
                check(mark('warned')<mark('kept')<second<mark('still')<mark('renewed'),'observer refresh')
    for seat in VIEWS[run]:
        check_seat(run,seat,[r for r in rows if r['seat']==seat])


if __name__=='__main__':
    try:
        for key in VIEWS:
            with (ROOT/f'multi-{key}'/'timeline.ndjson').open(encoding='utf8') as stream:
                verify(key,list(map(json.loads,stream)))
            print(key, 'guild views, request history, relogins and releases OK')
    except Mismatch as e:
        sys.exit('Guild audit mismatch: '+str(e))
    except (KeyError,IndexError,TypeError,ValueError,OSError,subprocess.CalledProcessError):
        sys.exit('Missing or malformed local guild evidence')
