"""Read-only evidence for the single interrupted gate in 8bk-01."""
from copy import deepcopy
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_gate_ready import motion_frames, roster, SLOTS, STATS
from review_multiplayer_session import review as measure, stats
from review_tree_survey import LOG_ROOT, review as prior, versions


RUN='8bk-01'
VERSION='609d92a8'
VISITS=[(2087,4,'057',[173,88],'first'),(2089,9,'003',[23,185],'north'),
        (2090,10,'057',[177,84],'town'),(2093,18,'057',[177,84],'final')]
CHECKS={'first':(2087,4,1),'north':(2089,9,1),'town':(2090,10,1),'refresh':(2090,10,1),
        'off':(2091,11,0),'final':(2093,18,1),'done':(2094,19,0)}


def read():
    pages=[json.loads(line) for line in (ROOT/f'multi-{RUN}/timeline.ndjson').read_text().splitlines()]
    start=pages[0]
    versions(start,VERSION)
    script='tests/browser/interrupt_exit.py'
    check(start['entry_script']==script and start['browser']=='159.0.8154.59','test entry')
    for path in (script,'web/live-connection.js','web/experience.js','web/daily-route.js','web/pet-ui.js',
                 'web/play-shell.js','gateway/owner_pet_session.py','gateway/client.py'):
        folder,name=path.split('/',1)
        data=subprocess.check_output(['git','show',VERSION+':'+path],cwd=ROOT.parent)
        check(sha256(data).hexdigest()==(start['entry_sha'] if path==script else start[folder][name]),'build')
    states={k:snapshot(f'{RUN}/A-{k}') for k in CHECKS}
    rows=[]
    with (LOG_ROOT/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(3253152736)
        for line in stream:
            e=json.loads(line)
            check(2087<=e['epoch']<=2095,'log window')
            if e['type'] in ('phase','entry','snapshot','map_leave','request','owner_pets','wire_update',
                             'update','combat','attack_requested','fault','pet_position_uncertain','login_status'):
                rows.append(e)
            if e['epoch']==2095 and e.get('phase')=='offline':
                break
    return pages,states,rows


def evidence(pages,states,log):
    cycle=['api/login','api/characters/select','api/logout']
    expected=cycle[:2]+['api/move','api/move']+cycle[2:]+cycle
    check(pages[0]['epoch']==2086 and pages[-1]['kind']=='released' and pages[-1]['epoch']==2094 and
          all(q['seat']=='A' and q['kind'] not in ('pageerror','requestfailed','denied') for q in pages),'run')
    check([q['path'] for q in pages if q['kind']=='request']==expected and
          [(q['path'],q['status']) for q in pages if q['kind']=='response']==[(p,200) for p in expected],'requests')
    check([q.get('tag') if q['kind']=='audit' else q.get('leg') if q['kind']=='departure' else 'send'
           for q in pages if q['kind'] in ('audit','departure') or q.get('path')=='api/move' and q['kind']=='request']
          ==['first','north','send','north','home','send','town','refresh','off','final','done'],'manual return')
    check([(q['tag'],q['epoch'],q['entry'],q['connections'],q['pending']) for q in pages if q['kind']=='audit']
          ==[(k,*v,False) for k,v in CHECKS.items()],'sessions')
    safety,=[q for q in pages if q['kind']=='safety']
    check(safety['same_journals'] and safety['segments']==2,'journals')
    edges=[q for q in pages if 'ready_edge' in q]
    check([(q['epoch'],q['entry'],q['ready_edge']) for q in edges]==[
          (2087,4,True),(2088,4,False),(2089,9,True),(2090,9,False),(2090,10,True),
          (2090,10,True),(2090,10,False),(2093,18,True),(2093,18,False)] and all(e['visible'] for e in edges),'edges')
    reads=[q for q in pages if q['kind']=='display']
    check([q['tag'] for q in reads]==['first','north','town','refresh','final'] and all(
          not q['issues'] and (q['epoch'],q['entry'])==CHECKS[q['tag']][:2] for q in reads),'display')
    town,final=reads[2],reads[-1]
    n=motion_frames(town,[(2087,4,'057',1),(2089,9,'003',[1,1,0,0]),(2090,10,'057',0)])
    n+=motion_frames(final,[(2090,10,'057',0),(2093,18,'057',0)])
    windows=town['edges']
    check([(windows[i]['n'],round(windows[i+1]['start']-windows[i]['start'],1),
            windows[i+1]['usable']==windows[i+1]['start']) for i in (2,4)]
          ==[(153,2617.7,True),(9,254.0,True)],'recovery')
    check([(e['id'],e['epoch'],e['action'],e['outage_ms']) for e in log if e['type']=='fault']
          ==[(143,2088,'test_disconnect_after_map_leave',1500)],'one departure interruption')
    check([(e['id'],e['previous_epoch'],e['epoch']) for e in log if e['type']=='map_leave']
          ==[(142,2087,2088),(263,2089,2090)],'gates')
    check([(e['id'],e['epoch'],e['reason']) for e in log if e.get('phase')=='reconnecting']
          ==[(148,2088,'ConnectionAbortedError'),(350,2092,'LoginRejected')],'cause')
    check([(e['epoch'],e['stage'],e['shape'],e['result']) for e in log if e['type']=='login_status']
          ==[(ep,'manager_auth','valid',code) for ep,code in [(2087,1),(2089,1),(2092,0),(2093,1)]],'manager result')
    check([e['epoch'] for e in log if e.get('phase')=='offline']==[2091,2094,2095]
          and log[-1].get('phase')=='offline' and not any(e['type'] in ('combat','attack_requested',
          'pet_position_uncertain') for e in log),'offline')
    ids=[q['id'] for q in log]
    check(ids==sorted(set(ids)),'ordered log')
    phases=[(e['id'],e['epoch'],e['phase']) for e in log if e['type']=='phase']
    check([row for row in phases if row[2] in ('transitioning','online','selecting','login')]==[
          (5,2087,'login'),(28,2087,'selecting'),(93,2087,'online'),(141,2088,'transitioning'),
          (155,2089,'login'),(230,2089,'online'),(262,2090,'transitioning'),(310,2090,'online'),
          (331,2092,'login'),(356,2093,'login'),(378,2093,'selecting'),(439,2093,'online')],'login boundaries')
    check([e['type'] for e in log if e['epoch']==2092]==['phase','phase','login_status','phase'],
          'no activity on rejection')
    times={e['id']:e['bridge_ms'] for e in log}
    check([round(times[b]-times[a],2) for a,b in [(141,230),(262,310),(350,356)]]==
          [2513.15,133.85,1040.98],'gateway intervals')
    check([round(edges[i+1]['stamp']-edges[i]['stamp'],1) for i in (1,3)]==[2616.5,252.7],
          'page intervals')
    roster(log,states,VISITS)
    base=snapshot('8bj-01/A-final')
    for k,(ep,g,online) in CHECKS.items():
        s=states[k]
        check((s['epoch'],s['entry_generation'])==(ep,g) and s['pending'] is None,'no pending')
        if not online:
            check(s['phase']=='offline' and not s['world']['map'] and not s['latest'],'offline state')
            continue
        _,_,zone,cell,_=next(v for v in VISITS if v[0]==ep)
        expected=deepcopy(base)
        expected['world']['player']['cell']=cell
        expected['world']['map']=zone
        if zone=='057':
            compare('A',expected,s)
        else:
            check(persistent(expected)==persistent(s),'003 save')
        w=s['world']
        check(w['synthesis_techniques_complete'] and w['synthesis_techniques']==base['world']['synthesis_techniques']
              and s['operations']=={'fare_operation':'confirmed'} and not w['pickup_pending'] and
              not w['combat']['target'],'persistent operations')
        check([(p['resource'],*p['stats'][10:14]) for p in
              (w['pets']['0:'+str(i)] for i in range(3))]==STATS,'values')
        check([s['packet_counts'].get('zone:'+t,0) for t in ('send:114','receive:117','receive:118','receive:103')]
              ==([1,1,1,46] if ep==2090 else [0,0,0,23]),'new connection counters')
    check(states['town']['latest']==states['refresh']['latest'],'refresh')
    return n


def legs(pages,states,rows):
    walks=[q for q in rows if q['type']=='request']
    wires=[q for q in rows if q['type']=='wire_update']
    updates=[q for q in rows if q['type']=='update']
    check([q['id'] for q in walks]==[113,246] and len(wires)==len(updates)==6,'only changed slots')
    routes=[q for q in pages if q['kind']=='route']
    targets=[[[179-i,86] for i in SLOTS],[[21,185],[22,185],[23,185],[23,185]]]
    for j,(walk,path,goals) in enumerate(zip(walks,routes,targets,strict=True)):
        ep,g,_,_,tag=VISITS[j]
        check(walk['epoch']==ep==path['epoch'] and walk['slots']==SLOTS and walk['targets']==goals and
              path['actors']==[dict(slot=i,generation=i,target=goals[i]) for i in SLOTS],'goals')
        origins=[m['target'] for m in states[tag]['latest']]
        changed=[i for i in SLOTS if origins[i]!=goals[i]]
        check(changed==([0,1] if j else SLOTS),'short return')
        index=lambda group:[q for q in group if q['request_id']==walk['id']]
        for i,wire,u in zip(changed,index(wires),index(updates),strict=True):
            check(walk['id']<wire['id']<u['id']<(262 if j else 141) and wire['epoch']==ep and
                  wire['entry_generation']==g and wire['slot']==wire['generation']==i and wire['motion_revision']==1 and
                  wire['cell']==origins[i] and wire['target']==goals[i] and wire['position_valid'] is (i==0) and
                  (i==0 or wire['position_source']=='wire_76'),'receipt')
            fields=lambda e:{k:v for k,v in e.items() if k not in ('type','id','bridge_ms','delivered_ms')}
            check(fields(wire)==fields(u) and not wire['position_requires_resync'] and
                  wire['received_ms']<=wire['bridge_ms']<=u['delivered_ms']<=u['bridge_ms'],'delivery')
    return stats([e['rtt_ms'] for e in wires])


def audit(runtime):
    data=read()
    print('8bk-01:',evidence(*data),'ready observations. Six changed slots, RTT ms',legs(*data))
    print(measure(data[0],'A'))
    for change in ('exit','repeat','reason','manager','waiting','phantom','lost','entry','target','relog',
                   'pending','gear','select','clock','stamp'):
        p,s,e=deepcopy(data)
        by_id={q['id']:q for q in e}
        panel=next(q for q in p if q.get('tag')=='town' and q['kind']=='display')
        if change=='exit':by_id[143]['outage_ms']=0
        if change=='repeat':p.append(next(q for q in p if q['kind']=='request'))
        if change=='reason':by_id[350]['reason']='ConnectionAbortedError'
        if change=='manager':by_id[345]['result']=1
        if change=='select':by_id[342]['phase']='selecting'
        if change=='clock':by_id[356]['bridge_ms']-=1000
        if change=='stamp':next(q for q in p if q.get('ready_edge') is False)['stamp']+=100
        if change=='waiting':panel['edges'][2]['waitingErrors']=1
        if change=='phantom':panel['changes'][-2][-1][2][1]=1
        if change=='lost':e.remove(by_id[253])
        if change=='entry':by_id[252]['entry_generation']=4
        if change=='target':by_id[246]['targets'][2]=[22,185]
        if change=='relog':s['final']['epoch']=2092
        if change=='pending':s['done']['pending']={'slots':[2]}
        if change=='gear':s['final']['world']['inventory']['equipment'].clear()
        try:
            evidence(p,s,e)
            legs(p,s,e)
        except Mismatch:
            continue
        raise Mismatch('alteration accepted: '+change)
    print('Fifteen changes rejected.')
    if runtime:
        check((LOG_ROOT/'fare-journal.json').read_bytes()==(ROOT/'multi-9bk-01/return-receipt.json').read_bytes(),
              'settled fare')
        prior(True,tails=dict(A=2095,B=772,C=332,D=259,E=166))


if __name__=='__main__':
    try:
        check(sys.argv[1:] in ([],['--runtime']),'arguments')
        audit(bool(sys.argv[1:]))
    except Mismatch as exc:
        sys.exit(f'Interrupted walk evidence mismatch: {exc}')
    except (KeyError,IndexError,OSError,ValueError,TypeError,StopIteration):
        sys.exit('Missing or malformed local evidence.')
