"""Three-end 10ab channel recheck. Reads only local, owner-authorized evidence."""
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest

BUILDS = {'10ab-01':'f62468bf','10ab-02':'3e72571a'}
BASE = {'A':'9aj-01/A-saved','D':'9ac-02/D-saved','E':'10w-01/E-final'}
SIZES = [(1280,720),(1366,768),(1440,900),(1920,1080)]


def permissions(row, seat, count):
    member = seat=='A'
    listed = member and count>0
    draft = member and row['tag'] in ('local','redraft')
    expected = dict(former=not member,memberMeta=member,listed=listed,canList=member and not listed,
                    journals=True,messages=0,overflow=False,other=0,controls=3 if listed else 0,
                    offlineRows=2 if listed else 0,rendered=3 if listed else 0,count=3 if listed else 0,
                    online=int(listed),onlineRows=int(listed),leaders=int(listed),
                    matching=listed,ownLeader=listed,channel=listed,composer=listed,send=listed,
                    draft=draft,typed=draft,enabled=draft)
    for field,value in expected.items():
        check(type(row[field]) is type(value) and row[field]==value, 'unexpected '+field)
    check((member and type(row['revision']) is int and row['revision']>0) or
          (not member and row['revision'] is None), 'permission revision')


def traffic(state,count):
    for direction in ('send','receive'):
        check(state['packet_counts'].get('zone:'+direction+':200',0)==count, 'C8 totals')


def screen_checks(rows,epoch,left,right):
    check([(r['width'],r['height']) for r in rows]==SIZES,'screen sizes')
    for r in rows:
        check(r['seat']=='A' and r['epoch']==epoch and r['draft'] is True and r['hit'] is True and
              left<r['mono']<right,'draft not visible in the right session')


def verify(run,rows):
    check(set(r['seat'] for r in rows)==set(BASE),'seats')
    check(not any(r['kind'] in ('pageerror','requestfailed','denied') for r in rows),'page or network')
    check(all(a['mono']<=b['mono'] for a,b in zip(rows,rows[1:])), 'clock')
    scopes=set()
    for seat,origin in BASE.items():
        baseline=snapshot(origin if run=='10ab-01' else '10ab-01/'+seat+'-final')
        events=[r for r in rows if r['seat']==seat]
        start=one(events,'start')
        check(start['epoch']==baseline['epoch']+2,'baseline epoch')
        for path in ('web/social-ui.js','web/guild-view.js','gateway/standalone.py',
                     'gateway/guild_members.py','gateway/guild_departure.py'):
            folder,key=path.split('/')
            check(start[folder][key]==digest(BUILDS[run],path),'source')
        stages=[['initial','members','local','cleared','redraft','refresh'] if seat=='A'
                else ['initial','local','refresh'], ['saved','final']]
        requests=matching(events,'request')
        replies=matching(events,'response')
        paths=[]
        for n in (2,1):
            paths+=['api/login','api/characters/select']+['api/guild/members']*(n if seat=='A' else 0)+['api/logout']
        check([r['path'] for r in requests]==[r['path'] for r in replies]==paths,'action sequence')
        check(all(q['mono']<r['mono'] and r['status']==200 for q,r in zip(requests,replies)), 'HTTP')
        login=matching(events,'request',path='api/login')
        selected=matching(events,'response',path='api/characters/select')
        exits=matching(events,'request',path='api/logout')
        queries=matching(events,'response',path='api/guild/members')
        if seat=='A' and run=='10ab-02':
            screen_checks(matching(rows,'fit'),start['epoch']+1,
                          one(events,'permission',tag='local')['mono'],
                          matching(events,'request',path='api/guild/members')[1]['mono'])
        expected_views=[]
        expected_audits=[]
        revisions=[]
        for n,tags in enumerate(stages):
            epoch=start['epoch']+1+2*n
            entry=(4,9)[n]
            left=selected[n]['mono']
            right=exits[n]['mono']
            check(login[n]['mono']<left<right,'selection')
            for tag in tags:
                view=one(events,'permission',tag=tag)
                audit=one(events,'audit',tag=tag)
                state=snapshot(run+'/'+seat+'-'+tag)
                expected_views.append(view)
                expected_audits.append(audit)
                check(left<view['mono']<audit['mono']<right,'active window')
                check(view['epoch']==audit['epoch']==state['epoch']==epoch and
                      view['entry']==audit['entry']==state['entry_generation']==entry and
                      audit['phase']=='online' and audit['connections']==1 and not audit['pending'],'binding')
                count=sum(left<r['mono']<view['mono'] for r in queries)
                expected={'members':1,'local':1,'cleared':2,'redraft':2,'refresh':2,'final':1}
                check(count==(expected.get(tag,0) if seat=='A' else 0),'list timing')
                permissions(view,seat,count)
                traffic(state,count)
                if seat=='A':
                    revisions.append(view['revision'])
                scopes.add(compare(seat,baseline,state))
                w=state['world']
                check(w['synthesis_techniques_complete'] is True and not w['pickup_pending'] and
                      w['synthesis_techniques']==baseline['world']['synthesis_techniques'] and
                      state['operations']==baseline['operations'] and
                      all(x=='confirmed' for x in state['operations'].values()),'asset scope')
            tag=('firstoff','off')[n]
            audit=one(events,'audit',tag=tag)
            expected_audits.append(audit)
            state=snapshot(run+'/'+seat+'-'+tag)
            check(state['epoch']==audit['epoch']==epoch+1 and state['phase']==audit['phase']=='offline'
                  and state['pending'] is None and not audit['connections'] and not audit['pending']
                  and right<audit['mono']<(login[1] if not n else one(events,'released'))['mono'],'logout')
            traffic(state, (2-n) if seat=='A' else 0)
        check(matching(events,'permission')==expected_views and matching(events,'audit')==expected_audits,
              'view sequence')
        if revisions:
            a,b,c,d,e,f,g,h=revisions
            check(a<b==c<d==e==f<g<h,'stale roster')
        check(one(events,'released')['epoch']==expected_audits[-1]['epoch'],'release')
    check(len(scopes)==1 and all(scopes),'guild identity')
    for index,tags in enumerate((('initial','local','refresh'),('saved','final'))):
        opens=[matching(rows,'response',seat=s,path='api/characters/select')[index]['mono'] for s in BASE]
        exits=[matching(rows,'request',seat=s,path='api/logout')[index]['mono'] for s in BASE]
        for tag in tags:
            for s in BASE:
                check(max(opens)<one(rows,'permission',seat=s,tag=tag)['mono']<min(exits),'concurrent check')


if __name__=='__main__':
    try:
        for run in BUILDS:
            verify(run,list(map(json.loads,(ROOT/('multi-'+run)/'timeline.ndjson').read_text().splitlines())))
    except Mismatch as err:
        sys.exit('10ab mismatch: '+str(err))
    except (OSError,ValueError,TypeError,KeyError,IndexError,subprocess.CalledProcessError):
        sys.exit('Missing or invalid local evidence')
    print('10ab-01/02 OK: 6 roster reads, 4 cleared drafts, 4 viewport checks, 2 former members, no chat, 12 clean logouts')
