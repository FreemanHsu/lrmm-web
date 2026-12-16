"""Private 9aj-01 city menu audit. No network, raw packet decoding or personal output."""
from hashlib import sha256
import json
import re
import sys

from review_client_saves import ROOT, Mismatch, check, compare, snapshot
from review_remote_appearances import digest
from review_town_fares import ROUTES
from review_trial_menus import RUNTIME

GOLD = 107905178
TARGETS = ('060','063','059','067')
MARKS = (('first',1819,4,116), ('view',1819,4,123), ('canceled',1819,4,123),
         ('refresh',1819,4,125), ('off',1820,5,None), ('saved',1821,9,245), ('done',1822,10,None))


def check_previews(rows):
    check([r['choice'] for r in rows]==[2,3,4,5] and
          all(r['epoch']==1819 and r['start']==r['end']==123 and
              all(r[k] is True for k in ('checked','closed','focus')) for r in rows),
          'selection, local cancellation or extra update')


def check_quotes(event, old, npc, generation, menu, revision):
    ring = dict(slot=8,item=170,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
    check(event['epoch']==1819 and event['fare_operation']==old and old['epoch']==1785 and
          old['resource']==233 and old['status']=='confirmed' and old['after_gold']==GOLD,
          'historical fare')
    offers = [*event['fare_alternatives'],event['fare_candidate']]
    check(len(offers)==4, 'offer count')
    for i,(offer,target) in enumerate(zip(offers,TARGETS,strict=True),2):
        expected = dict(epoch=1819,entry_generation=4,npc_key=f'5:{npc}',resource=229,
                        revision=revision,choice=i,gold=GOLD,price=500,ring_slot=8,ring=ring,
                        destination=target,layer=253,speaker_generation=generation,menu_id=menu)
        check(json.dumps(offer,sort_keys=True)==json.dumps(expected,sort_keys=True),'quote binding')


def events():
    with (RUNTIME/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(2745000000)  # Verified lower bound before this run.
        stream.readline()
        for line in stream:
            if not re.search(rb'"epoch":18(?:19|2[0-3])[,}]',line[:155]):
                continue
            if not re.search(rb'"type":"(?:fare_state|gold|npc_session|phase|protocol|map_leave)"',line[:90]):
                continue
            row = json.loads(line)
            if not 1819<=row['epoch']<=1823:
                continue
            if row['type']!='protocol' or row['opcode'] in (166,167,176,177):
                yield row
            if row['epoch']==1823 and row['type']=='phase':
                return
    raise Mismatch('shutdown')


def audit():
    with (ROOT/'multi-9aj-01/timeline.ndjson').open() as stream:
        rows = list(map(json.loads,stream))
    check({r['seat'] for r in rows}=={'A'} and rows[0]['kind']=='start' and rows[0]['epoch']==1818
          and rows[-1]['kind']=='released' and rows[-1]['epoch']==1822, 'seat')
    for path in ('gateway/npc_policy.py','gateway/fare_session.py','web/fare-ui.js','web/npc-ui.js',
                 'web/daily-route.js','web/world-player.js'):
        folder,file = path.split('/')
        check(rows[0][folder][file]==digest('edcbcf15',path),'build')
    cycle = ['api/login','api/characters/select','api/logout']
    paths = cycle[:2]+['api/npc/open','api/npc/close']+cycle[2:]+cycle
    check([r['path'] for r in rows if r['kind']=='request']==paths and
          [(r['path'],r['status']) for r in rows if r['kind']=='response']==[(p,200) for p in paths] and
          not any(r['kind'] in ('denied','requestfailed','pageerror') for r in rows),'read-only transport')
    check([r.get('tag',r['kind']) for r in rows if r['kind'] in ('audit','free_preview')]==
          ['first','view']+['free_preview']*4+['canceled','refresh','off','saved','done'],'order')
    check_previews([r for r in rows if r['kind']=='free_preview'])
    base = snapshot('7p-01/A-saved')
    for tag,epoch,entry,event_id in MARKS:
        state = snapshot('9aj-01/A-'+tag)
        check(state['epoch']==epoch and state['entry_generation']==entry,'epoch')
        if event_id is None:
            check(state['phase']=='offline' and not state['pending'],'offline')
            continue
        compare('A',base,state)
        w = state['world']
        check(w['player']['gold']==GOLD and state['last_event_id']==event_id and
              all(w[k]==base['world'][k] for k in ('synthesis_techniques','synthesis_techniques_complete')),
              'save')
        actor, = [m for m in state['latest'] if m.get('slot')==0]
        check(actor['position_valid'] is True and actor['cell']==actor['target']==[155,103],'stationary')
        count = int(tag in ('view','canceled','refresh'))
        check([state['packet_counts'].get('zone:'+k,0) for k in ('send:166','receive:167')]==[count]*2,
              'dialog counters')
        if tag!='saved':
            e, = [v for v in w['entities'].values() if v['kind']==5 and v['resource']==229]
            check(e['cell']==[162,96] and e['key']==f"5:{e['id']}",'origin')
            if tag=='first':
                npc,generation = e['id'],e['entry_generation']
            check((e['id'],e['entry_generation'])==(npc,generation),'speaker continuity')
    log = list(events())
    check([(e['epoch'],e['gold']) for e in log if e['type']=='gold']==[(1819,GOLD),(1821,GOLD)],'balances')
    check(log[0]['phase']=='login' and log[-1]['phase']=='offline' and log[-1]['epoch']==1823,'lifetime')
    interaction = [e for e in log if e['type'] not in ('phase','gold')]
    check([(e['id'],e['type']) for e in interaction]==[(117,'npc_session'),(119,'protocol'),
          (120,'protocol'),(121,'npc_session'),(122,'fare_state'),(124,'npc_session')],'dialog events')
    opened,sent,received,reply,quoted,closed = interaction
    check((sent['opcode'],sent['direction'],received['opcode'],received['direction'])==
          (166,'send',167,'receive') and not any(closed['state'].values()),'wire sequence')
    d = reply['state']['dialog']
    intent = dict(request_id=d['request_id'],npc=npc,resource=229,choice=1,
                  requested_revision=None,status='pending')
    check(opened['result']==intent and reply['result']==dict(intent,status='received'),'open only')
    prefix = base['world']['player']['name']+'：'
    check(d['npc']==npc and d['resource']==229 and d['text'].startswith(prefix) and d['text_encoding_valid']
          and d['items'][0]['text']==d['text'] and d['items'][1:]==d['options'] and
          all(i['text_encoding_valid'] for i in d['items']),'dialog')
    content = tuple((i['id'],i['text'] if n else i['text'][len(prefix):]) for n,i in enumerate(d['items']))
    check(sha256(repr(content).encode()).hexdigest()==ROUTES[229][3],'D025 page')
    old = json.loads((ROOT/'multi-9x-01/receipt-home.json').read_text())['operation']
    check_quotes(quoted,old,npc,generation,d['request_id'],d['revision'])


if __name__=='__main__':
    try:
        audit()
    except (Mismatch,ValueError,KeyError,TypeError,IndexError,OSError) as exc:
        sys.exit('9aj-01: '+(str(exc) if isinstance(exc,Mismatch) else type(exc).__name__))
    print('9aj-01 OK: four local previews canceled, historical receipt only, saved login unchanged')
