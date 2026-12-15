"""Historical 8z-01. Local projected events only. Never log names or credential material."""
from copy import deepcopy
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_tree_contacts import LOG_ROOT
from review_tree_survey import versions

BASE='5c1a549d'
VISITS={589:('start',4,'057',[117,99]),591:('arrival',9,'003',[26,186]),
        592:('town',10,'057',[176,88]),594:('relog',15,'057',[176,88])}
IDS=(130,152,176,192,220,247,265,281,300,324,560)
TARGETS=([125,97],[133,96],[134,96],[142,95],[150,95],[156,95],[163,94],[168,90],
         [176,86],[179,86],[21,186])
PETS=[[341,47,1051,85,1051,85],[327,47,992,78,992,78],[254,32,368,41,368,41]]
SLOTS=[0,1,2,3]


def read():
    rows=[]
    with (LOG_ROOT/'expansion/account/runtime/standalone-events.ndjson').open('rb') as stream:
        stream.seek(1259832020)
        for line in stream:
            q=json.loads(line)
            check(589<=q['epoch']<=596,'8z interval')
            if q['type'] in ('entry','phase','snapshot','owner_pets','wire_update','update','request',
                              'map_collision','map_leave','fault','combat','attack_requested'):
                rows.append(q)
            if q['epoch']==596 and q.get('phase')=='offline':
                break
    pages=[json.loads(line) for line in (ROOT/'multi-8z-01/timeline.ndjson').read_text().splitlines()]
    states={k:snapshot('8z-01/B-'+k) for k in ['start','arrival','refresh','town','relog','out']}
    return pages,states,rows


def provenance(start):
    versions(start,BASE)
    for path in ('tests/browser/interrupt_exit.py','web/live-connection.js','web/pet-ui.js',
                 'web/battle-hud.js','web/experience.js','gateway/owner_pet_session.py','web/gameplay-ui.js'):
        source=subprocess.check_output(['git','show',f'{BASE}:{path}'],cwd=ROOT.parent)
        group,name=path.split('/',1)
        actual=start['entry_sha'] if group=='tests' else start[group][name]
        check(sha256(source).hexdigest()==actual,'archive sources')


def check_pages(pages):
    check(pages[0]['entry_script']=='tests/browser/interrupt_exit.py' and pages[-1]['kind']=='released'
          and all(q['seat']=='B' and q['kind'] not in ('pageerror','denied','requestfailed') for q in pages),'run')
    cycle=['api/login','api/characters/select','api/logout']
    expected=cycle[:2]+['api/move']*11+cycle[2:]+cycle
    check([q['path'] for q in pages if q['kind']=='request']==expected and
          [(q['path'],q['status']) for q in pages if q['kind']=='response']==[(path,200) for path in expected],'HTTP')
    edges=[q for q in pages if 'ready_edge' in q]
    check([(x['epoch'],x['entry'],x['ready_edge']) for x in edges]==[
          (589,4,True),(590,4,False),(591,9,True),(591,9,True),(592,9,False),
          (592,10,True),(592,10,False),(594,15,True),(594,15,False)]
          and all(e['visible'] for e in edges),'entry edges')
    clocks=[(round(b['stamp']-a['stamp'],1),round((b['mono']-a['mono'])*1000,1))
            for a,b in ((edges[1],edges[2]),(edges[4],edges[5]))]
    check(clocks==[(2737.5,2832.2),(348.0,348.6)],'edge clocks')
    return clocks


def check_history(states,rows):
    check(rows[0]['id']==5 and rows[-1]['id']==760 and rows[-1]['epoch']==596,'record bounds')
    check(not any(q['type'] in ('attack_requested','combat') for q in rows),'combat')
    leave=[q for q in rows if q['type']=='map_leave']
    check([(q['id'],q['previous_epoch'],q['epoch'],q['from_map']) for q in leave]==
          [(347,589,590,'057'),(586,591,592,'003')],'departures')
    faults=[(e['id'],e['epoch'],e['action'],e['outage_ms']) for e in rows if e['type']=='fault']
    check(faults==[(348,590,'test_disconnect_after_map_leave',1500)] and
          [(q['id'],q['phase']) for q in rows if q['type']=='phase' and q['epoch']==590]==
          [(346,'transitioning'),(353,'reconnecting')],'one interruption')
    check([q['epoch'] for q in rows if q['type']=='snapshot']==list(VISITS),'four entries')
    check([q['id'] for q in rows if q['type']=='request']==list(IDS),'no repeated walk')
    check([sum(e['type']==t for e in rows) for t in ('owner_pets','wire_update','update')]==[80,44,44],'coverage')
    original=persistent(states['start'])
    check(len(original['pets'])==20 and original['player']['gold']==281971722,'before')
    for epoch,(tag,g,zone,cell) in VISITS.items():
        s=states[tag]
        events=[q for q in rows if q['epoch']==epoch]
        snap,=[q for q in events if q['type']=='snapshot']
        gate,=[q for q in events if q['type']=='entry']
        w=snap['state']['world']
        check(gate['cell']==cell and gate['map']==zone and gate['id']<snap['id']<s['last_event_id'] and
              s['entry_generation']==g==snap['state']['entry_generation'] and s['epoch']==epoch
              and w['map']==zone and w['pet_roster_revision']==20 and w['pets']==original['pets'],'entry projection')
        check([[p['resource'],p['level'],*p['stats'][10:14]] for p in
              (w['pets']['0:'+str(i)] for i in range(3))]==PETS,'three pets')
        check([m['slot'] for m in s['latest']]==SLOTS and s['latest']==snap['state']['latest'] and
              all(m['cell']==m['target']==cell and m['generation']==m['slot'] and m['position_valid'] is True
                  for m in s['latest']),'entry motion')
        expected=deepcopy(original)
        expected['player']['cell']=cell
        expected['map']=zone
        check(persistent(s)==expected,'persistent assets')
        records={}
        for i,e in enumerate((e for e in events if e['type']=='owner_pets'),1):
            check(e['opcode']==103 and e['revision']==i and gate['id']<e['id']<snap['id']
                  and not e['actors_removed'] and not e['pending_cancelled_slots'],'entry enumeration')
            key,=set(e['pets'])-records.keys()
            records[key]=w['pets'][key]
            check(e['pets']==records and e['actors_added']==([s['latest'][i]] if i<=3 else []),'entry prefix')
        check(records==original['pets'],'all twenty')
        end=next((q['id'] for q in leave if q['previous_epoch']==epoch),None)
        previous=[cell]*4
        for n,request in enumerate((q for q in events if q['type']=='request'),1):
            check(end and s['last_event_id']<request['id']<end and request['slots']==SLOTS and
                  request['targets'][0]==TARGETS[IDS.index(request['id'])],'walk request')
            for slot in SLOTS:
                wire,delivery=[q for q in events if q['type'] in ('wire_update','update') and
                               q['request_id']==request['id'] and q['slot']==slot]
                check(wire['type']=='wire_update' and delivery['type']=='update' and
                      request['id']<wire['id']<delivery['id']<end and wire['motion_revision']==n
                      and wire['generation']==slot and wire['cell']==previous[slot]
                      and wire['target']==request['targets'][slot] and wire['position_valid'] is (slot==0)
                      and (not slot or wire['position_source']=='wire_76'),'ordered movement')
                fields=lambda x:{k:v for k,v in x.items() if k not in ('bridge_ms','id','type','delivered_ms')}
                check(fields(wire)==fields(delivery),'received and delivered differ')
            previous=request['targets']
    refreshed=states['refresh']
    check(refreshed['epoch']==591 and refreshed['entry_generation']==9 and
          persistent(refreshed)==persistent(states['arrival']) and refreshed['latest']==states['arrival']['latest']
          and states['arrival']['last_event_id']<refreshed['last_event_id']<IDS[-1],'same login refresh')
    check(states['out']['phase']=='offline' and not states['out']['pending'],'exit')


def verify():
    pages,states,rows=read()
    provenance(pages[0])
    clocks=check_pages(pages)
    check_history(states,rows)
    for edit in ('healed','generation','wrong entry','fault','extra walk','lost pet','retimed',
                 'source','delivery','carried','ready','clock'):
        p,s,e=deepcopy((pages,states,rows))
        by_id={a['id']:a for a in e}
        if edit=='healed':s['refresh']['world']['pets']['0:1']['stats'][11]+=1
        if edit=='generation':by_id[137]['generation']=3
        if edit=='wrong entry':by_id[432]['state']['entry_generation']=4
        if edit=='fault':by_id[348]['outage_ms']=0
        if edit=='extra walk':e.append(by_id[560])
        if edit=='lost pet':e.remove(by_id[65])
        if edit=='retimed':by_id[138]['id']=347
        if edit=='source':by_id[137]['position_valid']=True
        if edit=='delivery':by_id[138]['target'][0]+=1
        if edit=='carried':s['town']['latest'][1]['cell']=[21,186]
        if edit=='ready':p.remove(next(q for q in p if q.get('ready_edge')))
        if edit=='clock':next(q for q in p if q.get('epoch')==590 and 'ready_edge' in q)['stamp']+=50
        try:
            check_pages(p)
            check_history(s,e)
        except Mismatch:
            continue
        raise Mismatch('change accepted: '+edit)
    print('8z-01: 4 map entries, 80 roster events, 11 requests, 44 movements, twelve negatives rejected.')
    print('Browser and recorder gaps (ms):',clocks)


if __name__=='__main__':
    try:
        verify()
    except Mismatch as exc:
        sys.exit(f'Exit evidence mismatch: {exc}')
    except (OSError, KeyError, IndexError, TypeError, ValueError):
        sys.exit('Local history unavailable or malformed.')
