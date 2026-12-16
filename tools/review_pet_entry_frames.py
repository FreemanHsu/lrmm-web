"""Read-only 8bf-01. Pair visible frames with entry and movement evidence locally."""
from copy import deepcopy
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_multiplayer_session import review as measure, stats
from review_tree_contacts import LOG_ROOT
from review_tree_survey import review as prior, versions

VERSION = '7bf813bfd16ce568e18890a974c47289163f645f'
RUN = '8bf-01'
TAGS = {'first':(2068,4), 'arrived':(2068,4), 'refresh':(2068,4),
        'off':(2069,5), 'final':(2070,9), 'done':(2071,10)}
TARGETS = [147,139,131,123,118,117]
MOTIONS = [119,137,163,187,208,234]
SLOTS = [0,1,2,3]
STATS = [(269,327,47,327,47),(208,425,85,425,85),(29,255,66,255,66)]


def events():
    # End of the previous session in A's append-only file. Private channels
    # do not go into that file. Never infer a complete stream from event IDs.
    with (LOG_ROOT/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(3205263265)
        for line in stream:
            e=json.loads(line)
            check(2068<=e['epoch']<=2072,'log window')
            if e['type'] in ('phase','owner_pets','snapshot','request','wire_update','update',
                             'attack_requested','combat','pet_position_uncertain'):
                yield e
            if e['epoch']==2072 and e['type']=='phase' and e['phase']=='offline':
                return
    raise Mismatch('missing shutdown')


def sources(start):
    versions(start,VERSION)
    for path in ('web/live-connection.js','web/pet-ui.js','web/gameplay-ui.js','web/battle-hud.js',
                 'web/experience.js','gateway/owner_pet_session.py','web/daily-route.js'):
        group,name=path.split('/')
        data=subprocess.check_output(['git','show',f'{VERSION}:{path}'],cwd=ROOT.parent)
        check(sha256(data).hexdigest()==start[group][name],'source version')


def saves(states,base):
    check(base['epoch']==2065 and len(base['world']['pets'])==23 and
          base['world']['player']['cell']==[155,99] and base['world']['player']['gold']==107904677,'before')
    for tag,(epoch,entry) in TAGS.items():
        s=states[tag]
        check((s['epoch'],s['entry_generation'])==(epoch,entry) and s['pending'] is None,'save entry')
        if tag in ('off','done'):
            check(s['phase']=='offline' and not s['latest'] and not s['world']['map'],'offline')
            continue
        w=s['world']
        expected=deepcopy(base)
        if tag=='final':
            expected['world']['player']['cell']=[117,99]
        compare('A',expected,s)
        check(w['synthesis_techniques']==base['world']['synthesis_techniques'] and
              w['synthesis_techniques_complete'] is True and not w['combat']['target'] and
              not w['pickup_pending'] and s['operations']=={'fare_operation':'confirmed'},'settled')
        moves=6 if tag in ('arrived','refresh') else 0
        check([s['packet_counts'].get('zone:'+k,0) for k in
               ('send:114','receive:117','receive:118','receive:103','send:122','send:166')]==
              [moves,moves,3*moves,23,0,0],'packet counts')
        check([(p['resource'],*p['stats'][10:14]) for p in
               (w['pets']['0:'+str(i)] for i in range(3))]==STATS,'four values')


def pages(rows):
    check(rows[0]['kind']=='start' and rows[0]['epoch']==2067 and rows[-1]['kind']=='released'
          and rows[-1]['epoch']==2071 and all(r['seat']=='A' for r in rows),'single gateway')
    cycle=['api/login','api/characters/select','api/logout']
    requests=cycle[:2]+['api/move']*6+cycle[2:]+cycle
    check([r['path'] for r in rows if r['kind']=='request']==requests and
          [(r['path'],r['status']) for r in rows if r['kind']=='response']==[(p,200) for p in requests]
          and not any(r['kind'] in ('requestfailed','pageerror','denied') for r in rows),'HTTP')
    check([(r['tag'],r['entry'],r['epoch'],r['pending'],r['connections']) for r in rows if r['kind']=='audit']
          ==[(tag,g,e,False,int(tag not in ('off','done'))) for tag,(e,g) in TAGS.items()],'audits')
    check([(r['epoch'],r['entry'],r['ready_edge']) for r in rows if 'ready_edge' in r]==
          [(2068,4,True)]*2+[(2068,4,False),(2070,9,True),(2070,9,False)],'ready edges')
    safety,=[r for r in rows if r['kind']=='safety']
    check(safety['same_journals'] is True and safety['segments']==6,'journals')
    readings=[r for r in rows if r['kind']=='display']
    check([r['tag'] for r in readings]==['first','arrived','refresh','final'],'display coverage')
    for r in readings:
        check((r['epoch'],r['entry'])==TAGS[r['tag']] and not r['issues'],'frame integrity')
        changes=r['changes']
        ticks=[tick for tick,_ in changes]
        check(ticks==sorted(set(ticks)) and ticks[0]==1 and ticks[-1]<=r['frames_checked'],'frame order')
        check(all([s for s,_ in v]==SLOTS for _,v in changes),'actor order')
        actual=[[n for _,n in vector] for _,vector in changes]
        if r['tag']=='arrived':
            # First the owner, then all three pets one rendered frame later.
            expected=[[0]*4]
            for n in range(1,7):
                expected.extend([[n,n-1,n-1,n-1],[n]*4])
            check(actual==expected and r['max_wait']==4 and
                  all(ticks[n+1]==ticks[n]+1 for n in range(1,13,2)),'six visible moves')
        elif r['tag']=='final':
            check(actual==[[6]*4,[0]*4] and r['max_wait']==0,'fresh motion revisions')
        else:
            check(actual==[[6 if r['tag']=='refresh' else 0]*4],'reload')
    # Each document accumulates frames. A refresh starts the second document.
    check(readings[0]['frames_checked']<readings[1]['changes'][1][0] and
          readings[2]['frames_checked']<readings[3]['changes'][-1][0],'sample windows')
    return [readings[1]['frames_checked'],readings[3]['changes'][-1][0]-1,
            readings[3]['frames_checked']-readings[3]['changes'][-1][0]+1]


def lifecycle(log,states):
    phases=['login','characters','selecting','entering','online']
    check([(e['epoch'],e['phase']) for e in log if e['type']=='phase']==
          [(epoch+int(p=='offline'),p) for epoch in (2068,2070) for p in phases+['offline']]+[(2072,'offline')],'logins')
    check(not any(e['type'] in ('attack_requested','combat','pet_position_uncertain') for e in log),'unexpected combat')
    check(len([e for e in log if e['type']=='owner_pets'])==46,'roster count')
    for tag in ('first','final'):
        a=states[tag]
        epoch,g=TAGS[tag]
        stream=[q for q in log if q['epoch']==epoch]
        snap,=[q for q in stream if q['type']=='snapshot']
        s=snap['state']
        w=s['world']
        check(s['ready'] and s['entry_generation']==w['map_collision']['entry_generation']==
              w['pet_roster_entry_generation']==g and w['pet_roster_revision']==23 and
              w['pets']==a['world']['pets'] and s['latest']==a['latest'],'frozen snapshot')
        check([m['slot'] for m in s['latest']]==SLOTS and
              all(m['generation']==m['slot'] and m['cell']==m['target']==w['player']['cell']
                  and m['position_valid'] is True for m in s['latest']),'stationary seed')
        records={}
        for n,e in enumerate((q for q in stream if q['type']=='owner_pets'),1):
            check(e['entry_generation']==g and e['revision']==n and e['opcode']==103 and
                  not e['actors_removed'] and not e['pending_cancelled_slots'] and e['id']<snap['id'],'67 envelope')
            key,=set(e['pets'])-records.keys()
            records[key]=w['pets'][key]
            check(e['pets']==records and e['actors_added']==([s['latest'][n]] if n<=3 else []),'67 prefix')
        check(records==w['pets'],'snapshot completeness')


def movement(log,rows,states):
    paths=[r for r in rows if r['kind']=='route']
    requests=[q for q in log if q['type']=='request']
    raw=[q for q in log if q['type']=='wire_update']
    updates=[q for q in log if q['type']=='update']
    check([q['id'] for q in requests]==MOTIONS and len(paths)==6 and len(raw)==len(updates)==24,'requests')
    latest=deepcopy(states['first']['latest'])
    for n,(path,req,x) in enumerate(zip(paths,requests,TARGETS,strict=True),1):
        goals=[[x+i,99] for i in SLOTS]
        check(req['source']=='standalone' and req['slots']==SLOTS and req['epoch']==path['epoch']==2068
              and req['targets']==goals and path['actors']==[dict(slot=i,generation=i,target=goals[i]) for i in SLOTS],
              'visible walk')
        stop=MOTIONS[n] if n<6 else states['arrived']['last_event_id']+1
        index=lambda group:[q for q in group if q.get('request_id')==req['id']]
        wires,delivered=index(raw),index(updates)
        check([q['slot'] for q in wires]==[q['slot'] for q in delivered]==SLOTS,'receipts')
        for i,(wire,u) in enumerate(zip(wires,delivered,strict=True)):
            check(req['id']<wire['id']<u['id']<stop and wire['epoch']==2068 and
                  wire['entry_generation']==4 and wire['generation']==i and wire['motion_revision']==n
                  and wire['cell']==latest[i]['target'] and wire['target']==goals[i],'motion context')
            check(wire['position_valid'] is (i==0) and (i==0 or wire['position_source']=='wire_76')
                  and wire['position_requires_resync'] is False,'position')
            strip=lambda e:{k:v for k,v in e.items() if k not in ('id','bridge_ms','type','delivered_ms')}
            check(strip(wire)==strip(u) and wire['received_ms']<=wire['bridge_ms']<=u['delivered_ms']<=u['bridge_ms'],
                  'delivery')
            latest[i]={k:v for k,v in strip(u).items() if k not in ('epoch','entry_generation')}
    check(latest==states['arrived']['latest']==states['refresh']['latest'],'refresh motion')
    return stats([e['rtt_ms'] for e in raw])


def verify(rows,states,log,base):
    saves(states,base)
    coverage=pages(rows)
    lifecycle(log,states)
    return coverage,movement(log,rows,states)


def audit(runtime):
    rows=[json.loads(line) for line in (ROOT/f'multi-{RUN}/timeline.ndjson').read_text().splitlines()]
    sources(rows[0])
    states={tag:snapshot(f'{RUN}/A-{tag}') for tag in TAGS}
    log=list(events())
    base=snapshot('9bk-01/A-final')
    coverage,rtt=verify(rows,states,log,base)
    bad=['pending','gear','pet','location','frames','bar','send','binding','prefix','request','wire','position','late','duplicate']
    for cause in bad:
        r,s,e=deepcopy((rows,states,log))
        displays=[x for x in r if x['kind']=='display']
        final=s['final']['world']
        pick=lambda name:next(x for x in e if x['type']==name)
        if cause=='pending':s['off']['pending']={'slots':[2]}
        if cause=='gear':final['inventory']['equipment'].clear()
        if cause=='pet':final['pets']['0:2']['stats'][11]-=1
        if cause=='location':final['player']['cell'][0]+=1
        if cause=='frames':displays[1]['changes'][3][1][1][1]+=1
        if cause=='bar':displays[2]['issues']=[[1,['slot2']]]
        if cause=='send':r.insert(-1,next(x for x in r if x['kind']=='request'))
        if cause=='binding':pick('snapshot')['state']['world']['pet_roster_entry_generation']=9
        if cause=='prefix':pick('owner_pets')['pets']['0:0']['hp']-=1
        if cause=='request':pick('request')['targets'][1][0]+=1
        if cause=='wire':pick('wire_update')['entry_generation']=9
        if cause=='position':next(x for x in e if x['type']=='wire_update' and x['slot']==1)['position_valid']=True
        if cause=='late':pick('update')['generation']+=1
        if cause=='duplicate':e.append(pick('update'))
        try:
            verify(r,s,e,base)
        except Mismatch:
            continue
        raise Mismatch('accepted change '+cause)
    print('8bf-01: frame windows',coverage,'RTT ms',rtt,'14 negatives rejected.')
    print(measure(rows,'A'))
    if runtime:
        check((LOG_ROOT/'fare-journal.json').read_bytes()==(ROOT/'multi-9bk-01/return-receipt.json').read_bytes(),
              'settled fare')
        prior(True,tails=dict(A=2072,B=772,C=332,D=259,E=166))


if __name__=='__main__':
    try:
        check(sys.argv[1:] in ([],['--runtime']),'arguments')
        audit(bool(sys.argv[1:]))
    except Mismatch as exc:
        sys.exit(f'Entry review failed: {exc}')
    except (KeyError,ValueError,IndexError,TypeError,OSError):
        sys.exit('Missing or malformed local entry evidence.')
