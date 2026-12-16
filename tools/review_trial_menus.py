"""Compare three trial NPCs with the earlier 057 menu without making any service requests."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_trial_contacts import placements

RUNTIME = Path('/Users/jun/Repos/lrmm-web/var')
OPTIONS = ([2,3,4],list(range(12,20)),list(range(20,26)),list(range(26,32)))


def dialogs(log, epochs):
    pattern = re.compile(rb'"epoch":(?:'+b'|'.join(str(k).encode() for k in epochs)+rb')[,}]')
    with log.open('rb') as stream:
        for line in stream:
            if b'"type":"npc_session"' not in line[:100] or not pattern.search(line,0,160):
                continue
            event = json.loads(line)
            if event['type']=='npc_session' and event['epoch'] in epochs:
                yield event


def content(d, number):
    check(d['text_encoding_valid'] is True and all(x['text_encoding_valid'] is True
          for x in d['options']), 'menu encoding')
    check([x['id'] for x in d['options']]==OPTIONS[number], 'menu order')
    return {field:d[field] for field in ('text','items','options')}


def reference():
    log=RUNTIME/'client-7-10/outside/runtime/standalone-events.ndjson'
    pages = [e['state']['dialog'] for e in dialogs(log,[53]) if
             (e['state']['dialog'] or {}).get('resource')==290]
    check(len(pages)==6, '10q-01 comparison')
    first = content(pages[0],0)
    check(all(content(d,0)==first for d in pages[2::2]), '10q-01 home consistency')
    return [first]+[content(d,n) for n,d in enumerate(pages[1::2],1)]


def check_pages(events, reference_pages, rid, speaker, generation, seen):
    check(len(events)==15,'three page lifetimes')
    for number in range(1,4):
        offset=(number-1)*5
        revision=None
        for n,i in [(0,offset),(number,offset+2)]:
            sent,received=events[i:i+2]
            result=sent['result']
            request=result['request_id']
            check(type(request) is str and request and request not in seen,'duplicate request')
            seen.add(request)
            check((result['npc'],result['resource'],result['choice'],result['requested_revision'],
                   result['status'])==(speaker,rid,n+1,revision,'pending'),'request binding')
            state=sent['state']
            check(state['pending']==dict(result,closed=False) and state['dialog'] is None
                  and not state['uncertain'],'pending dialog')
            check(received['result']==dict(result,status='received'),'reply binding')
            state=received['state']
            d=state['dialog']
            check(state['pending'] is None and not state['uncertain'] and
                  (d['request_id'],d['resource'],d['npc'])==(request,rid,speaker),'dialog binding')
            check(content(d,n)==reference_pages[n],'menu mismatch')
            if not n:
                check(d['speaker_generation']==generation,'speaker generation')
            else:
                check(d['revision']==revision+1,'menu revision')
            revision=d['revision']
        closed=events[offset+4]
        check(closed['result'] is None and not any(closed['state'].values()),'local close')

def anchor(audit, rid, site):
    z,x,y=site
    world=audit['world']
    check(world['map']==z and audit['pending'] is None and audit['phase']=='online','town state')
    merchant,=[e for e in world['entities'].values() if e['kind']==5 and e['resource']==rid]
    check(merchant['cell']==[x,y] and merchant['key']==f"5:{merchant['id']}",'town identity')
    player,=[m for m in audit['latest'] if m.get('slot')==0]
    tx,ty=player['target']
    check(max(abs(tx-x),abs(ty-y))<=4,'reported destination')
    return (merchant['id'],merchant['entry_generation'])


def reconcile(before, after, *, saved=False):
    expected=persistent(before)
    current=persistent(after)
    if not saved:
        expected['player']['cell']=current['player']['cell']
        expected['map']=current['map']
    check(current==expected,'character, inventory, pets, skills, quests')
    for field in ('synthesis_techniques','synthesis_techniques_complete'):
        check(before['world'][field]==after['world'][field],field)
    check(after['social']['trade']=='idle' and not after['social']['party_size'] and
          not after['social']['party_invite'] and after['social']['party_op'] is None,'solo state')


def timeline(rows, route, moves):
    check(rows[0]['kind']=='start' and rows[-1]['kind']=='released' and
          all(r['seat']=='B' for r in rows),'lifetime')
    check(not any(r['kind'] in ('pageerror','requestfailed') for r in rows),'request failure')
    ready=[(r['epoch'],r['map']) for r in rows if r.get('ready_edge')]
    check(ready==list(zip([*range(723,742),743],route,strict=True)),'sequence of maps')
    check(rows[0]['epoch']==722 and rows[-1]['epoch']==744,'login boundaries')
    check([(r['epoch'],r['connections']) for r in rows if r['kind']=='audit' and r['phase']=='offline']
          ==[(742,0),(744,0)],'offline snapshots')
    check([r['path'] for r in rows if r['kind']=='request' and
           r['path'] in ('api/login','api/characters/select','api/logout')]==
          ['api/login','api/characters/select','api/logout']*2,'independent login')
    check([r['tag'] for r in rows if r['kind']=='contact']==
          [city+' · 体验道具' for city in ('米格瑞塔','黑尔斯波','贝赫鲁') for _ in range(3)],'visible towns')
    expected={'api/login':2,'api/characters/select':2,'api/logout':2,'api/move':moves,
              'api/npc/open':9,'api/npc/select':9,'api/npc/close':9}
    for kind in ('request','response'):
        posts=[r for r in rows if r['kind']==kind]
        check(Counter(r['path'] for r in posts)==expected,'unexpected action')
        check([r['path'].split('/')[-1] for r in posts if r['path'].startswith('api/npc/')]
              ==['open','select','close']*9,'menu request sequence')
    check(all(r['status']==200 for r in rows if r['kind']=='response'),'HTTP status')
    check([(r['choice'],r['count'],r['readonly']) for r in rows if r['kind']=='category']
          ==[(1,8,True),(2,6,True),(3,6,True)]*3,'enabled item or incomplete category')
    for r in rows:
        if r['kind']=='audit':
            check(re.fullmatch('[a-z0-9-]+',r['tag']),'audit tag')
            a=snapshot('10u-01/B-'+r['tag'])
            check((r['epoch'],r['entry'],r['phase'],r['map'],r['pending'])==
                  (a['epoch'],a['entry_generation'],a['phase'],a['world']['map'],False)
                  and a['pending'] is None,'audit binding')

def review():
    rows=list(map(json.loads,(ROOT/'multi-10u-01/timeline.ndjson').read_text().splitlines()))
    route='057 003 017 059 023 006 002 063 052 050 066 060 066 050 052 002 006 003 057 057'.split()
    timeline(rows,route,447)
    begin=snapshot('10u-01/B-start')
    reconcile(snapshot('8w-02/B-saved'),begin,saved=True)
    contacts=placements()
    ref=reference()
    epochs={726:('west',291),730:('north',293),734:('snow',292)}
    log=RUNTIME/'expansion/account/runtime/standalone-events.ndjson'
    actual=list(dialogs(log,range(723,742)))
    check({e['epoch'] for e in actual}==epochs.keys(),'unexpected interaction')
    seen=set()
    for epoch,(tag,rid) in epochs.items():
        first,last=(snapshot('10u-01/B-'+tag+n) for n in ('1','3'))
        check(first['epoch']==epoch==last['epoch'],'visit epoch')
        contact=anchor(first,rid,contacts[rid])
        check(contact==anchor(last,rid,contacts[rid]),'changed speaker')
        check_pages([e for e in actual if e['epoch']==epoch],ref,rid,*contact,seen)
        reconcile(begin,first)
        reconcile(first,last,saved=True)
    town=snapshot('10u-01/B-town')
    saved=snapshot('10u-01/B-saved')
    check(town['world']['map']=='057' and saved['epoch']>town['epoch'],'return and relogin')
    reconcile(begin,town)
    reconcile(town,saved,saved=True)
    return '10u-01 B, 059/063/060, 9 categories, 60 disabled choices, assets and relogin verified'


if __name__=='__main__':
    try:
        print(review())
    except (Mismatch,ValueError,KeyError,TypeError,OSError) as exc:
        sys.exit('Incomplete trial review: '+(str(exc) if isinstance(exc,Mismatch) else type(exc).__name__))
