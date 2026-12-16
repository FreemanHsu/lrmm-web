"""Local 8w reconciliation. Read only the retained audits and the two settlement epochs."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

from review_client_saves import ROOT, snapshot
from review_synthesis_receipts import KINDS, check, strict_equal, verify
from pet_synthesis_journal import validate

LOG = Path('/Users/jun/Repos/lrmm-web/var/expansion/account/runtime/standalone-events.ndjson')
EXECUTE = 'api/pets/synthesis/execute'
PAIR = ((13,101,18),(9,29,20))
GEAR = (6111,6101,6102,5907,6103,5910,5941,5908,5942,6106)


def run(name, exit_epoch, requests):
    path = ROOT/f'multi-{name}'
    rows = list(map(json.loads,(path/'timeline.ndjson').read_text().splitlines()))
    check(all(r['seat']=='B' for r in rows) and rows[0]['kind']=='start'
          and rows[-1]['kind']=='released' and rows[-1]['epoch']==exit_epoch,'seat lifetime')
    for kind in ('request','response','requestfailed'):
        actual = Counter(r['path'] for r in rows if r['kind']==kind)
        expected = Counter(requests)
        failures = Counter({EXECUTE:1}) if EXECUTE in requests else Counter()
        check(actual==({'request':expected,'response':expected-failures,'requestfailed':failures}[kind]),kind)
    check(all(r['status']==200 for r in rows if r['kind']=='response'),'HTTP status')
    worlds={}
    for r in rows:
        if r['kind']!='audit':
            continue
        tag=r['tag']
        check(re.fullmatch('[a-z0-9-]+',tag) and tag not in worlds,'audit key')
        st=snapshot(name+'/B-'+tag)
        check((r['phase'],r['epoch'],r['entry'])==(st['phase'],st['epoch'],st['entry_generation'])
              and not r['pending'] and st['pending'] is None,'audit binding')
        if r['phase']=='online':
            w=st['world']
            check(w['map']==r['map']=='057' and w['pets_snapshot_complete'] is True
                  and w['synthesis_techniques_complete'] is True and not w['pickup_pending'],'entry')
            worlds[tag]=w
    return worlds


def events():
    epochs={714:[],716:[]}
    for_epoch=re.compile(rb'"epoch":(714|716)[,}]')
    with LOG.open('rb') as stream:
        for line in stream:
            if not for_epoch.search(line,0,160):
                continue
            row=json.loads(line)
            if row['epoch'] in epochs and row['type'] in KINDS|{'fault'}:
                epochs[row['epoch']].append(row)
    return epochs[714],epochs[716]


def receipt(rows,reload,journal,preview):
    validate(journal)
    check(len(journal['ids'])==1 and set(journal['slots'])=={'0'},'receipt count')
    row=journal['slots']['0']
    assets=deepcopy(row['assets'])
    player=deepcopy(preview['player'])
    check(player.pop('gold')==281468560 and strict_equal(assets['player'],player),'before')
    for k in ('inventory','quests','skills','skill_points','synthesis_techniques'):
        check(strict_equal(preview[k],assets[k]),'preimage '+k)
    for role,slot in [('main',13),('sub',9)]:
        check(strict_equal(row['intent']['expected_'+role],preview['pets'][f'1:{slot}']),'preimage pet')
    query=row['intent']['expected_query']
    check((query['base_rate'],query['effective_rate'],query['min_loss'],query['loss_span'])==
          (34,34,3,4),'original query')
    phases=[r for r in rows if r['type'] in ('fault','pet_synthesis_operation')]
    check([r['type'] for r in phases]==['pet_synthesis_operation','fault','pet_synthesis_operation']
          and phases[1]['action']=='test_drop_synthesis_browser' and phases[1]['streams']==1
          and phases[0]['id']<phases[1]['id']<phases[2]['id']
          and strict_equal(phases[2]['operation'],row['receipt']),'interruption and terminal receipt')
    verify([r for r in rows if r['type']!='fault'],reload,PAIR,3800,4,None)


def gear(before,after):
    expected=deepcopy(before['equipped']['inventory'])
    for slot,item in enumerate(GEAR,1):
        original=expected['equipment'].pop(str(slot))
        check(original['item']==item and str(slot+41) not in expected['pocket'],'gear before')
        expected['pocket'][str(slot+41)]=dict(original,slot=slot+41)
        check(strict_equal(expected,before['takeoff'+str(slot)]['inventory']),'unequip')
    for key in ('empty','preview','outcome','remixed'):
        check(strict_equal(expected,before[key]['inventory']),'gear during '+key)
    for slot in range(1,11):
        saved=expected['pocket'].pop(str(slot+41))
        expected['equipment'][str(slot)]=dict(saved,slot=slot)
        check(strict_equal(expected,before['wear'+str(slot)]['inventory']),'wear')
    check(strict_equal(expected,after['inventory']),'saved gear')


def review():
    first=run('8w-01',712,{'api/login':2,'api/characters/select':2,'api/logout':2,'api/move':3,
        'api/pets/revive/open':1,'api/pets/revive/close':1,'api/pets/revive/one':2,
        'api/pets/synthesis/open':1,'api/pets/synthesis/close':1})
    second=run('8w-02',721,{'api/login':4,'api/characters/select':4,'api/logout':4,
        'api/equipment/unequip':10,'api/equipment/equip':10,'api/pets/synthesis/open':1,
        'api/pets/synthesis/close':1,'api/pets/synthesis/query':1,EXECUTE:1})
    for tag,expected,variants in [('before',281471722,[1,1]),('rabbit',281470348,[0,1]),
                                  ('dragon',281468560,[0,0]),('alive',281468560,[0,0])]:
        w=first[tag]
        check(w['player']['gold']==expected and len(w['pets'])==20,'revive fee')
        for (slot,resource,level),variant in zip(PAIR,variants):
            pet=w['pets'][f'1:{slot}']
            check((pet['resource'],pet['level'],pet['variant'])==(resource,level,variant)
                  and not any(pet['equipment_items']) and not any(pet['equipment_durations']),'revive')
    journal=json.loads((ROOT/'multi-8w-02/B-receipt-private.json').read_text())
    receipt(*events(),journal,second['preview'])
    after=second['saved']
    gear(second,after)
    before=first['alive']
    for key in ('inventory','pets','player','quests','skills','skill_points','synthesis_techniques'):
        check(strict_equal(before[key],second['equipped'][key]),'independent entry '+key)
    for key in ('inventory','quests','skills','skill_points'):
        check(strict_equal(before[key],after[key]),'saved '+key)
    check(strict_equal(dict(before['player'],gold=281464760),after['player']),'saved player')
    check(before['synthesis_techniques']==[0,4]+8*[0] and
          after['synthesis_techniques']==[0,5]+8*[0],'saved skill')
    expected={k:v for k,v in before['pets'].items() if k not in ('1:13','1:9')}
    check(len(expected)==18 and expected.keys()==after['pets'].keys(),'saved pet slots')
    for key,pet in after['pets'].items():
        check(strict_equal(dict(expected[key],generation=pet['generation']),pet),'saved pet')
    return 'B 709/711 revivals, 714/716 failure and interruption, 720 gear and 18 pets verified'


if __name__=='__main__':
    try:
        print(review())
    except (ValueError,KeyError,IndexError,TypeError,OSError) as exc:
        sys.exit('Incomplete synthesis review: '+type(exc).__name__)
