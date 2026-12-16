"""Offline review of multi-8d. Export only non-identifying shape and observed amounts."""
import json

from review_client_saves import ROOT, check, persistent, snapshot
from review_guild_sessions import matching
from review_trial_menus import RUNTIME


def events(path, offset, epoch, first, last):
    with (path/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(offset)
        stream.readline()
        results = {}
        for line in stream:
            if b'"epoch":'+str(epoch).encode()+b',' not in line[:190]:
                continue
            event = json.loads(line)
            if event['epoch']!=epoch or event['id']<first:
                continue
            if event['id']>last:
                break
            check(event['id'] not in results,'repeated event')
            results[event['id']] = event
        return results


def pair(before, after, start, end, area):
    for state, i in ((before,start),(after,end)):
        check(state['epoch']==40 and state['last_event_id']==i,'session')
    a,b = persistent(before),persistent(after)
    check(a['player']['type']==2 and a['player']['hp']==(55 if area else 60)
          and b['player']['hp']==60,'actual HP')
    for player,mp in ((a['player'],70),(b['player'],2 if area else 0)):
        check(player['stats'][10:14]==[player['hp'],mp,60,70],'player vitals')
        player.pop('hp')
        del player['stats'][10:12]
    for state in (a,b):
        pet = state['pets']['0:1']
        check(pet['stats'][10:14]==[120,32,120,32] and pet['resource']==208,'full pet')
        if area:
            pet.pop('provenance')
            pet.pop('projection_revision')
    check(a==b,'unrelated changes')
    return (after['world']['player']['hp']-before['world']['player']['hp'],
            after['world']['pets']['0:1']['stats'][10]-before['world']['pets']['0:1']['stats'][10])


def verify_rows(op, world):
    owner = world['player']['entity_id']
    pet = world['pets']['0:1']
    own = dict(id=owner,kind=3,generation=0,resource=0)
    other = dict(id=owner,kind=1,generation=pet['generation'],resource=pet['resource'])
    check(op['target']==own and op['expected']==dict(mp=70,cost=70) and op['area_observed'] is True,'center')
    check([r['target'] for r in op['results']]==[other,own],'unique affected actors in order')
    for row in op['results']:
        check(row['id']==owner and row['kind']==row['target']['kind'] and row['raw_result']==1
              and row['hp_observed'] is True and row['value']==81,'nominal result')


def verify():
    with (ROOT/'multi-8d-01/timeline.ndjson').open() as f:
        log = list(map(json.loads,f))
    def state(key):
        return snapshot('8d-01/'+key)
    for kind in ('request','response'):
        check([(r['seat'],r['path']) for r in matching(log,kind) if r['path'].startswith('api/skill/')]
              ==[('C','api/skill/area-heal'),('C','api/skill/self-heal')],'skill traffic')
    cc = events(RUNTIME/'client-7-10/observer/runtime',50000000,40,101,177)
    # 117 is absent in the saved interval between the two actions. The cast
    # windows themselves must be contiguous, including both MP changes.
    check(set(range(101,113))<=cc.keys() and set(range(168,175))<=cc.keys(),'cast intervals')
    check([i for i,e in cc.items() if e['type']=='skill_operation']==[101,102,104,107,109,110,168,173],'receipt order')
    check([e['value'] for e in cc.values() if e['type']=='vitals' and e['index']==11
          and e['actor_kind']==3]==list(range(0,71,2))+[0,2,4,6],'debits and recovery')
    check([cc[i]['value'] for i in (106,169) if cc[i]['type']=='vitals' and cc[i]['index']==10]==[60,60],'owner HP')
    check(cc[103]['type']=='owner_pets' and cc[103]['pets']['0:1']==state('C-cast')['world']['pets']['0:1'],'pet HP event')
    ids = set()
    for numbers,skill,level,cooldown in [([101,102,104,107,109,110],12,1,6000),([168,173],6,5,4000)]:
        ops = [cc[i]['operation'] for i in numbers]
        check([o['status'] for o in ops]==['pending']*(len(ops)-1)+['confirmed'],'single terminal')
        final = ops[-1]
        check(final['request_id'] not in ids and all(
            (o['epoch'],o['skill'],o['level'],o['request_id'])==(40,skill,level,final['request_id']) for o in ops),'cast')
        ids.add(final['request_id'])
        check(final['mp_observed'] is True and final['raw_result']==1 and
              cc[numbers[-1]]['skill_cooldown_until']-final['started_ms']==cooldown,'cooldown')
    for tag,expected in [('cancel',(0,0,0)),('cast',(1,1,0)),('selfcancel',(1,1,0)),('once',(2,1,1))]:
        counts = state('C-'+tag)['packet_counts']
        check(tuple(counts.get('zone:'+key,0) for key in ('send:152','receive:149','receive:153'))==expected,'packets')
    check(pair(state('C-cancel'),state('C-cast'),100,112,True)==(5,0),'area HP')
    check(pair(state('C-selfcancel'),state('C-once'),167,174,False)==(0,0),'self HP')
    area = cc[110]['operation']
    check(area['kind']=='area_heal','area')
    verify_rows(area,state('C-cancel')['world'])
    heal = cc[173]['operation']
    check(heal['kind']=='self_heal' and heal['hp_observed'] and heal['success_observed']
          and cc[172]['type']=='skill_result' and cc[172]['skill']==6 and cc[172]['raw_result']==1,'self')
    left,right = state('B-beforeheal'),state('B-seen')
    check(right['packet_counts'].get('zone:receive:154',0)-
          left['packet_counts'].get('zone:receive:154',0)==1,'one observer event')
    check(left['epoch']==right['epoch']==315 and left['last_event_id']==208 and right['last_event_id']==209
          and persistent(left)==persistent(right),'observer assets')
    event = events(RUNTIME/'expansion/account/runtime',700000000,315,209,209)[209]
    owner = state('C-selfcancel')['world']['player']
    key = '3:'+str(owner['entity_id'])
    remote = left['world']['entities'][key]
    check(event['type']=='skill_broadcast' and event['entry_generation']==left['entry_generation'] and
          (event['skill'],event['level'],event['raw_result'])==(6,5,1) and remote['type']==2
          and remote['name']==owner['name'],'observer cast')
    for side in ('source','target'):
        check(event[side]==key and event[side+'_entry_generation']==remote['entry_generation'],'observer binding')
    check(persistent(snapshot('8a-01/C-finalf'))==persistent(snapshot('8d-02/C-restored')),'restored login')
    return [dict(kind=r['kind'],value=r['value'],raw_result=r['raw_result'],hp_observed=r['hp_observed'])
            for r in area['results']]


if __name__=='__main__':
    verify()
    print('8D. Area heal +5/+0, self heal +0, one bystander broadcast. Restored login matched.')
