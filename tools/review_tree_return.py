"""9v-01 only. Reconcile two contacts, a failed approach, one dose and the return."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

from review_client_saves import ROOT, Mismatch, check, snapshot, persistent

ROUTE = ('057','003','006','002','063','015','021','033','031','057')
LOG = Path('/Users/jun/Repos/lrmm-web/var/expansion/account/runtime/standalone-events.ndjson')


def review():
    rows=list(map(json.loads,(ROOT/'multi-9v-01/timeline.ndjson').read_text().splitlines()))
    check(all(r['seat']=='B' for r in rows) and rows[0]['kind']=='start'
          and rows[-1]['kind']=='released' and rows[-1]['epoch']==707,'lease')
    expected={'api/login':2,'api/characters/select':2,'api/logout':2,'api/move':201,
              'api/npc/open':2,'api/npc/close':2,'api/player/revive':1,'api/inventory/use-stat':1}
    for kind in ('request','response'):
        check(Counter(r['path'] for r in rows if r['kind']==kind)==expected,kind)
    check(not any(r['kind']=='requestfailed' or r['kind']=='response' and r['status']!=200
                  for r in rows),'HTTP')
    maps={r['epoch']:r['map'] for r in rows if r['kind']=='audit' and r['phase']=='online'}
    check(maps==dict(zip(range(695,705),ROUTE))|{706:'057'},'route')
    arrivals = [('north',22,185),('coast3',53,219),('entry',124,228),('hells',45,194),
                ('m15',44,176),('gude',89,219),('balkan',165,222),('afterdose',32,95)]
    for epoch,(tag,x,y) in enumerate(arrivals,696):
        state=snapshot('9v-01/B-'+tag)
        owner,=[m for m in state['latest'] if m.get('slot')==0]
        check(state['epoch']==epoch and state['world']['map']==maps[epoch] and
              state['world']['player']['cell']==owner['cell']==owner['target']==[x,y],'arrival')
    sessions={tag:snapshot('9v-01/B-'+tag) for tag in
              ('start','manpis','preda','evahealth','revived','relog')}
    for tag,cell,target in [('manpis',[156,129],[164,127]),('preda',[197,196],[195,196]),
                            ('evahealth',[88,183],[92,187])]:
        owner,=[m for m in sessions[tag]['latest'] if m.get('slot')==0]
        check((owner['cell'],owner['target'])==(cell,target),'last reported move')
    for tag,epoch,rid,cell in [('manpis',700,224,[168,123]),('preda',701,314,[191,194]),
                              ('evahealth',703,266,[96,191])]:
        st=sessions[tag]
        check(st['epoch']==epoch and st['world']['map']==maps[epoch],'location')
        check(any(e['kind']==5 and e['resource']==rid and e['cell']==cell
                  for e in st['world']['entities'].values()),'visible speaker')
    clues,uses,returns=[],[],[]
    header=re.compile(rb'"epoch":70[0-4][,}]')
    with LOG.open('rb') as stream:
        for line in stream:
            if not header.search(line,0,150):
                continue
            e=json.loads(line)
            if e['type']=='npc_session' and e['state'].get('dialog'):
                d=e['state']['dialog']
                check(not d['options'] and d['text_encoding_valid'] is True,'terminal')
                clues.append((e['epoch'],d['resource'],d['inquiry_route']))
            if e['type']=='inventory_operation':
                o=e['operation']
                uses.append((e['epoch'],o['kind'],o['source_slot'],o['item']['item'],o['status'],o['request_id']))
            if e['type']=='hero_revival' and e['state']['operation']:
                op=e['state']['operation']
                returns.append((e['epoch'],op['status'],op['request_id']))
    check(clues==[(700,224,'shira'),(701,314,'elder')],'directions')
    check([t[:-1] for t in uses]==[(702,'use_stat',6,4370,s) for s in ('pending','confirmed')]
          and len({t[-1] for t in uses})==1,'potion')
    check([t[:2] for t in returns]==[(703,'pending'),(704,'transitioning'),(704,'confirmed')]
          and len({t[-1] for t in returns})==1,'revival')
    fallen=sessions['evahealth']['world']['player']
    check(fallen['hp']==0 and fallen['experience']=='3285641','death')
    expected=deepcopy(sessions['start'])
    w=expected['world']
    check(w['player']['experience']=='3321294' and w['player']['gold']==281471722
          and w['inventory']['pocket']['6']['count']==13,'start')
    w['inventory']['pocket']['6']['count']-=1
    w['player'].update(experience='3285641',cell=[94,113])
    actual=persistent(sessions['relog'])
    check(actual==persistent(expected) and actual==persistent(sessions['revived']),'saved assets')
    # The solo run did not request the contact list. Unknown is not an empty list.
    for tag in ('start','revived','relog'):
        social=sessions[tag]['social']
        check(social['epoch']==sessions[tag]['epoch'] and social['trade']=='idle'
              and not social['party_size'] and social['party_op'] is None
              and social['friends_known'] is False and social['friends'] is None,'solo state')
    check(len(actual['pets'])==20,'pet count')
    return '9v-01 contacts 224/314, visible 266, one potion, -35653 XP, revival and relogin verified'


if __name__=='__main__':
    try:
        print(review())
    except (Mismatch,ValueError,KeyError,TypeError,OSError) as exc:
        sys.exit('Incomplete route review: '+type(exc).__name__)
