"""10w: read local evidence only. Never display identities or account data."""
from functools import lru_cache
from hashlib import sha256
from itertools import groupby
import json
import subprocess
import sys

from review_client_saves import ROOT, ROLES, Mismatch, check, compare, snapshot
from review_guild_sessions import matching, one

BASE={'A':'9x-01/A-saved','B':'10u-01/B-saved','C':'8v-01/C-relog',
      'Cf':'10s-01/C-finnagain','D':'10s-01/D-final','E':'10s-01/E-final'}
LOGINS={'A':[1791,1793],'B':[746,748],'C':[315,317],'D':[83,85],'E':[90,93]}


@lru_cache(None)
def source(name):
    return sha256(subprocess.check_output(['git','show','1ad9db81:'+name],
                  cwd=ROOT.parent,stderr=subprocess.DEVNULL)).hexdigest()


def guild(view,role,listed):
    member=role in ('A','B','C')
    check(view['slot']==(2 if role=='A' else int(role=='Cf')) and
          view['rank']==ROLES[role][1],'role')
    check(view['outsider']==(role=='Cf') and view['former']==(role in ('D','E')),'membership')
    check(view['canList']==view['memberMeta']==member and
          view['status']==('available' if member else None),'roster permission')
    check(not listed or member,'unauthorized roster')
    check(not any(view[k] for k in ('channel','composer','send','controls','messages','typed',
                                     'draft','warning','warnUI','listOffline')),'unexpected channel')
    expected=[['A',True,True],['B',False,True],['C',False,True]] if listed else []
    check(view['roster']==expected and view['mode']==('member' if listed else None)
          and view['listOnline']==view['rendered']==view['count']==len(expected),'query result')


def visible(worlds):
    names={w['player']['name']:s for s,w in worlds.items()}
    check(len(names)==5,'duplicate character')
    for s,w in worlds.items():
        peers=[names.get(r['name']) for r in w['entities'].values() if r['kind']==3]
        group='ABC' if s in 'ABC' else 'DE'
        check(len(peers)==len(group)-1 and set(peers)==set(group)-{s},'visible peer set')


def verify(run,rows):
    single=run=='10w-02'
    seats='C' if single else 'ABCDE'
    check(set(r['seat'] for r in rows)==set(seats),'participants')
    check(not any(r['kind'] in ('pageerror','requestfailed') for r in rows),'page error')
    check(all(a['mono']<=b['mono'] for a,b in zip(rows,rows[1:])),'clock')
    members=set()
    for s in seats:
        rr=[r for r in rows if r['seat']==s]
        init=one(rr,'start')
        epochs=[320,322,324] if single else LOGINS[s]
        check(init['epoch']==epochs[0]-1,'preflight')
        for name in ('web/quest-journal.js','web/world-player.js','web/guild-view.js','web/social-ui.js',
                     'gateway/standalone.py','gateway/guild_members.py'):
            folder,key=name.split('/')
            check(init[folder][key]==source(name),'source mismatch')
        paths=[]
        for i in range(len(epochs)):
            paths.extend(['api/login','api/characters/select'])
            if s in 'ABC' and not single and not i:
                paths.append('api/guild/members')
            paths.append('api/logout')
        for kind in ('request','response'):
            check([e['path'] for e in matching(rr,kind)]==paths,'action count or order')
        check(all(e['status']==200 for e in matching(rr,'response')),'HTTP status')
        opens=matching(rr,'request',path='api/login')
        selects=matching(rr,'request',path='api/characters/select')
        closes=matching(rr,'request',path='api/logout')
        edges=[(r['epoch'],r['ready_edge']) for r in rr if 'ready_edge' in r]
        check([p for p,_ in groupby(edges)]==[(n,v) for n in epochs for v in (True,False)],'login edges')
        tags=('finn finnreload out1 finnagain out2 back out' if single else
              'start roster out1 probe reentry final out' if s=='C' else 'start roster before final out')
        audits=matching(rr,'audit')
        check([r['tag'] for r in audits]==tags.split(),'checkpoints')
        login=0
        views=[]
        for audit in audits:
            tag=audit['tag']
            state=snapshot(run+'/'+s+'-'+tag)
            epoch=epochs[login]
            role='Cf' if single and login<2 else s
            leave=tag in ('out','out1','out2','before')
            phase='offline' if leave else 'selecting' if tag=='probe' else 'online'
            check(state['entry_generation']==audit['entry'] and
                  state['epoch']==audit['epoch']==epoch+int(leave) and
                  state['phase']==audit['phase']==phase and audit['connections']==int(phase=='online')
                  and state['pending'] is None and not audit['pending'],'checkpoint binding')
            w=state['world']
            left,right=(opens[login],selects[login]) if tag=='probe' else (
                (closes[login],opens[login+1] if login+1<len(epochs) else one(rr,'released')) if leave
                else (selects[login],closes[login]))
            check(left['mono']<audit['mono']<right['mono'],'checkpoint outside expected session')
            if phase!='online':
                check(w['player'] is None,'premature or retained player')
                login+=int(leave)
                continue
            before=snapshot(BASE[role])
            check(before['epoch']<epoch,'baseline order')
            group=compare(role,before,state)
            if role in ('A','B','C'):
                check(bool(group),'member identity')
                members.add(group)
            check(w['synthesis_techniques_complete'] is before['world']['synthesis_techniques_complete'] is True
                  and w['synthesis_techniques']==before['world']['synthesis_techniques']
                  and not w['pickup_pending'] and all(v=='confirmed' for v in state['operations'].values()),
                  'techniques or pending actions')
            if tag not in ('start','reentry'):
                label='beforelist' if tag in ('back','final') else 'inspect' if tag=='roster' and s=='A' else tag
                view=one(rr,'membership',tag=label)
                check(view['epoch']==epoch and view['entry']==audit['entry']
                      and left['mono']<view['mono']<audit['mono'],
                      'view binding')
                if tag=='roster' and s in 'ABC':
                    reply=one(rr,'response',path='api/guild/members')
                    check(left['mono']<reply['mono']<view['mono'],'roster timing')
                guild(view,role,tag=='roster' and s in 'ABC')
                views.append(view)
        check(views==matching(rr,'membership') and login==len(epochs),'stale view')
        stop=one(rr,'released')
        check(stop['epoch']==audits[-1]['epoch'] and stop['mono']>audits[-1]['mono'],'release')
    if not single:
        for tag in ('start','roster','final'):
            epoch_index=int(tag=='final')
            selected=[matching(rows,'request',seat=s,path='api/characters/select')[epoch_index] for s in seats]
            left=[matching(rows,'request',seat=s,path='api/logout')[epoch_index] for s in seats]
            moments=[one(rows,'audit',seat=s,tag=tag)['mono'] for s in seats]
            check(max(r['mono'] for r in selected)<min(moments)<=max(moments)<min(r['mono'] for r in left),
                  'five sessions not concurrent')
            visible({s:snapshot(run+'/'+s+'-'+tag)['world'] for s in seats})
    check(len(members)==1,'guild change')
    return members


if __name__=='__main__':
    try:
        groups=[]
        for run in ('10w-01','10w-02'):
            with (ROOT/f'multi-{run}'/'timeline.ndjson').open() as f:
                groups.append(verify(run,list(map(json.loads,f))))
        check(groups[0]==groups[1],'guild after slot change')
    except Mismatch as error:
        sys.exit('10w mismatch: '+str(error))
    except (OSError,TypeError,KeyError,IndexError,ValueError,subprocess.CalledProcessError):
        sys.exit('Missing or invalid local evidence')
    print('10w OK: six characters, thirteen logins, three lists, two visibility groups, releases')
