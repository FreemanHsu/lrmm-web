"""Offline verification of 9aa. No identity, event text or raw packet output."""
from collections import Counter
import json

from review_client_saves import ROOT, check, snapshot, persistent, Mismatch
from review_field_frames import summarize


def world(tag):
    s = snapshot('9aa-01/B-'+tag)
    check(s['phase']=='online' and not s['pending'] and
          s['world']['pets_snapshot_complete'] and not s['world']['pickup_pending'], 'checkpoint')
    return s['world']


def inspect_fight(w):
    dead, = [m for m in w['entities'].values() if m['kind']==4 and m['status']==1]
    check((dead['resource'],dead['hp'],dead['max_hp'])==(266,0,907),'target')
    hero = str(w['player']['entity_id'])
    events = w['combat']['events']
    outbound = [e for e in events if e['target']==dead['key']]
    check(Counter(e['source'] for e in outbound)==
          {'3:'+hero:4,'0:'+hero:7,'1:'+hero:6},'actors')
    check(all(e['target_entry_generation']==dead['entry_generation'] for e in outbound),'instance')
    check([e['damage'] for e in events if e.get('received_after_death')]==[62] and
          outbound[-1]==events[-1] and len(w['drops'])==1,'late hit')
    check(len(events)==22 and sum(e['target']=='3:'+hero and e['source']==dead['key']
                                 for e in events)==5,'counterattacks')


def assets(w):
    return {k:w[k] for k in ('inventory','skills','skill_points','quests','synthesis_techniques')}


def cleared(w):
    return {k:v for k,v in w['player'].items() if k not in ('entity_id','cell')}

def verify():
    rows=list(map(json.loads,(ROOT/'multi-9aa-01/timeline.ndjson').read_text().splitlines()))
    check({r['seat'] for r in rows}=={'B'} and rows[0]['kind']=='start'
          and rows[0]['epoch']==750,'session start')
    check(persistent(snapshot('10w-01/B-final'))==persistent(snapshot('9aa-01/B-start')),
          'previous save')
    audits=[r for r in rows if r['kind']=='audit']
    check([r['tag'] for r in audits]=='start leg1 landing stopped after checked synced town off saved out'.split(),
          'checkpoints')
    for audit in audits:
        state=snapshot('9aa-01/B-'+audit['tag'])
        check((state['epoch'],state['entry_generation'],state['phase'])==
              (audit['epoch'],audit['entry'],audit['phase']) and not audit['pending']
              and state['pending'] is None,'binding')
        if audit['tag'] in ('off','out'):
            check(audit['phase']=='offline' and audit['connections']==0 and
                  state['world']['player'] is None,'disconnect')
        if audit['tag']=='checked':
            check(audit['phase']=='entering' and state['epoch']==757,'intermediate')
    check([r['epoch'] for r in rows if r.get('ready_edge')]==list(range(751,763))+[764],
          'unexpected session')
    transitions, counts, frames = summarize(rows)
    check([m for m,_,_,_ in transitions]==
          '003 006 002 052 050 050 052 002 006 003 057'.split(),'route or login boundary')
    check(all(mark=='===' for m,epoch,entry,mark in counts if m),'bars mismatch')
    check(all(frames['050',756,9,mode][0]>0 for mode in ('pursuit','combat')),'frames')
    requests = [r['path'] for r in rows if r['kind']=='request']
    check(requests==[r['path'] for r in rows if r['kind']=='response' and r['status']==200]
          and not any(r['kind'] in {'pageerror','requestfailed'} for r in rows),'transport')
    cycle=['api/login','api/characters/select','api/logout']
    check([p for p in requests if p!='api/move']==cycle[:2]+['api/attack']*3+
          ['api/resync','api/logout']+cycle,'commands')
    before=world('start')
    after=world('after')
    inspect_fight(after)
    synced=world('synced')
    town=world('town')
    saved=world('saved')
    check(all(assets(w)==assets(before) for w in (after,synced,town,saved)),'inventory')
    check(town['map']==saved['map']==before['map']=='057','home')
    check(synced['player']['cell']==[119,148],'position')
    check(all(row['cell']==row['target']==[119,148] for row in snapshot('9aa-01/B-synced')['latest'])
          and len(snapshot('9aa-01/B-synced')['latest'])==4,'motion')
    check(saved['player']['cell']==[176,89] and saved['player']['guild']['rank']==10,'final state')
    check(all(w['pets']==saved['pets'] for w in (synced,town)),'saved pets')
    check(cleared(town)==cleared(saved),'saved hero')
    hero=cleared(before)
    check(int(hero['experience'])==3285641 and hero['gold']==281464760,'balance')
    hero.update(experience='3354741',gold=286955031)
    check(cleared(saved)==hero,'hero change')
    for w in (after,synced,town):
        check((w['player']['experience'],w['player']['gold'])==
              (hero['experience'],hero['gold']),'settlement')
    check(len(before['pets'])==len(saved['pets'])==18,'pet count')
    for slot,pet in before['pets'].items():
        new=saved['pets'][slot]
        if slot not in ('0:0','0:1'):
            check(new==pet,'other pet change')
            continue
        check(int(new['experience'])-int(pet['experience'])==69100,'growth')
        check({k for k in set(new)|set(pet) if pet.get(k)!=new.get(k)}
              <={'experience','origin','raw_hash','record_hex'},'pet fields')
    check(rows[-1]['kind']=='released' and rows[-1]['epoch']==765,'not released')


if __name__=='__main__':
    try:
        verify()
    except Mismatch as e:
        raise SystemExit('9aa mismatch: '+str(e))
    except (ValueError,KeyError,IndexError,TypeError,OSError):
        raise SystemExit('Missing or malformed 9aa evidence')
    print('9aa OK: three actors, one reward delta, 18 pets, independent login, release')
