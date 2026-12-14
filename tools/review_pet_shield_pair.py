"""Check 8ab local observations and restored assets. No login, sends or raw output."""
from collections import Counter
from copy import deepcopy
import json
import sys

from review_client_saves import ROOT, check, compare, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest
from review_trial_menus import RUNTIME

sys.path.insert(0, str(ROOT.parent/'gateway'))
from storage_pet import matches_transfer_record


def evidence():
    runs = {}
    for run in ('01', '02'):
        with (ROOT/f'multi-8ab-{run}/timeline.ndjson').open() as stream:
            runs[run] = list(map(json.loads, stream))
    states = {(run, row['seat'], row['tag']):snapshot(f"8ab-{run}/{row['seat']}-{row['tag']}")
              for run, rows in runs.items() for row in matching(rows, 'audit')}
    vault = {}
    for tag in ('before', 'interim', 'restored', 'relog'):
        run = '01' if tag=='before' else '02'
        vault[tag] = json.loads((ROOT/f'multi-8ab-{run}/A-vault-{tag}.json').read_text())
    events = []
    with (RUNTIME/'standalone-events.ndjson').open('rb') as f:
        f.seek(2843000000)  # Local archive, before the first 1863 pet operation.
        f.readline()
        for line in f:
            if b'"epoch":186' not in line[:153]:
                continue
            e = json.loads(line)
            if e['epoch'] in (1863,1868) and e['type'] in (
                    'storage_pet_operation','pet_operation','pet_positive_operation','skill_result'):
                events.append(e)
    return runs, states, vault, events


def verify_session(rows, epochs, moves, extra):
    start = one(rows,'start')
    for file in ('remote-presence.js','pet-positive-presentation.js','gameplay-ui.js'):
        check(start['web'][file]==digest('6ea49aba','web/'+file),'source version')
    check(start['epoch']==epochs[0]-1 and one(rows,'released')['epoch']==epochs[1]+1,'gateway')
    requests = [r['path'] for r in matching(rows,'request')]
    expected = Counter({'api/login':2,'api/characters/select':2,'api/logout':2})
    if moves:
        expected['api/move'] = moves
    if extra:
        expected.update({'api/storage/open':extra[0], 'api/storage/pet_detail':extra[1],
                         'api/storage/close':extra[2], 'api/storage/pet':3,
                         'api/pets/summon':1, 'api/pets/recall':1})
        if extra[3]:
            expected['api/skill/pet-positive'] = 1
    check(Counter(requests)==expected,'request count')
    check(Counter((e['path'],e['status']) for e in matching(rows,'response'))==
          Counter((p,200) for p in requests),'http')
    check(not any(r['kind'] in ('denied','pageerror','requestfailed') for r in rows),'page')
    for r in matching(rows,'audit'):
        online = r['epoch'] in epochs
        check(not r['pending'] and r['connections']==int(online)
              and r['phase']==('online' if online else 'offline'),'pending or connection')


def verify_transfers(events, vault, states, *, epochs=(1863,1868)):
    first, second = epochs
    original = states['01','A','initial']['world']
    sources = iter((
        ('01','take','0:1'), ('01','recall','1:2'),
        ('02','end','0:1'), ('02','remove','1:6')))
    moves = []
    requests = set()
    active = None
    for event in events:
        if event['type'] not in ('storage_pet_operation','pet_operation'):
            continue
        op = event['operation']
        key = event['epoch'],op['kind'],op['request_id']
        check(op['epoch']==event['epoch'] and key not in requests and active in (None,key),
              'overlapping or reused request')
        if op['status']=='pending':
            active = key
            continue
        check(active==key and op['status']=='confirmed','transfer status')
        requests.add(key)
        active = None
        if op['kind']=='storage_pet':
            a,b = op['source_slot'],op['target_slot']
            moves.append((event['epoch'],op['direction'],a,b))
            deposit = op['direction']=='deposit'
            src,dst = op['expected_source_record_hex'],op['destination_record_hex']
            check(op['source_observed'] and op['destination_observed'] and
                  matches_transfer_record(src,dst,readdress=True),'two transfer receipts')
            pocket,stored = (src,dst) if deposit else (dst,src)
            i,j = (a,b) if deposit else (b,a)
            # F8 deposit echoes the pocket record inside the outer warehouse
            # slot. Only a subsequent detail read uses the storage address.
            check(bytes.fromhex(pocket)[:2]==bytes([1,i]) and
                  bytes.fromhex(stored)[:2]==(bytes([1,i]) if deposit else bytes([2,j])),'transfer slot')
            before = (vault['before']['pet_details']['2'] if j==2 else original['pets']['1:'+str(i)])
            check(matches_transfer_record(before['record_hex'],pocket,readdress=True),'pet identity')
        else:
            source = next(sources,None)
            check(source is not None,'extra move')
            run,tag,slot = source
            check(op['source_generation']==states[run,'A',tag]['world']['pets'][slot]['generation'],
                  'active pet generation')
            moves.append((event['epoch'],op['kind'],op['active_slot'],op['pocket_slot']))
    check(active is None,'unfinished transfer')
    check(moves==[(first,'deposit',2,3),(first,'deposit',6,4),(first,'withdraw',2,2),
                  (first,'pet_recall',1,6),(first,'pet_summon',1,2),(second,'pet_recall',1,2),
                  (second,'pet_summon',1,6),(second,'deposit',2,2),(second,'withdraw',3,2),
                  (second,'withdraw',4,6)],'transfer order')
    saved = vault['before']
    check(set(saved['catalog']['pets'])=={'0','1','2'} and
          set(vault['interim']['catalog']['pets'])=={'0','1','3','4'},'storage catalog')
    for key in ('restored','relog'):
        check(vault[key]['catalog']==saved['catalog'] and
              vault[key]['pet_details']['2']==saved['pet_details']['2'],'restored storage')


def verify_continuity(states):
    initial = states['01','A','initial']['world']['pets']
    deployed = states['01','A','deployed']['world']['pets']
    saved = states['01','A','verified']['world']['pets']
    loaded = states['02','A','initial']['world']['pets']
    check(len(initial)==23 and set(deployed)==set(saved)==set(loaded)==set(initial)-{'1:2'},'layout')
    for slot,pet in saved.items():
        new = loaded[slot]
        if slot not in ('0:1','1:6'):
            check(initial[slot]['record_hex']==deployed[slot]['record_hex']==pet['record_hex']
                  ==new['record_hex'],'untouched pet record')
        elif slot=='1:6':
            check(matches_transfer_record(pet['record_hex'],deployed[slot]['record_hex'])
                  and matches_transfer_record(pet['record_hex'],new['record_hex']),'recalled record')
        else:
            old_raw, new_raw = [bytes.fromhex(row['record_hex']) for row in (pet,new)]
            check(old_raw[:82]==new_raw[:82] and old_raw[84:]==new_raw[84:]
                  and int.from_bytes(old_raw[82:84],'little')==deployed[slot]['hp']==619
                  and int.from_bytes(new_raw[82:84],'little')==pet['hp']==new['hp']==634,'recovered HP')
        check(pet['stats']==new['stats'],'loaded stats')
    for slot,source in (('0:1',states['01','A','take']['world']['pets']['1:2']),
                        ('1:6',initial['0:1'])):
        check(all(source[key]==saved[slot][key] for key in (
            'resource','level','sex','variant','experience','synergy','equipment_slots',
            'equipment_items','equipment_durations')),'same companion')


def verify_observer(a, c):
    observer = c['world']['player']
    remote = a['world']['entities'].get('3:'+str(observer['entity_id']))
    check(a['world']['map']==c['world']['map']=='057' and remote and
          remote['name']==observer['name'] and remote['type']==observer['type'] and
          remote['entry_generation']==6 and remote['cell']==[73,76] and
          remote['target']==[73,78], 'observer last segment')


def verify_cast(rows, states, events):
    a,b = [states['02','A',tag] for tag in ('before','end')]
    c,d = [states['02','D',tag] for tag in ('bound','end')]
    verify_observer(a,c)
    verify_observer(b,d)
    check(c['last_event_id']==d['last_event_id']==207 and
          (a['last_event_id'],b['last_event_id'])==(110,117), 'cast interval')
    hero = a['world']['player']
    pet = a['world']['pets']['0:1']
    check((a['epoch'],c['epoch'])==(1868,131) and hero['cell']==[73,78] and
          (pet['resource'],pet['level'],pet['variant'])==(278,35,0) and
          pet['stats'][10:14]==[634,66,634,66], 'active caster')
    owner = c['world']['entities']['3:'+str(hero['entity_id'])]
    remote = c['world']['entities']['1:'+str(hero['entity_id'])]
    check(all(d['world']['entities'].get(k)==c['world']['entities'][k]
              for k in ('3:'+str(hero['entity_id']), '1:'+str(hero['entity_id']))) and
          owner['name']==hero['name'] and owner['type']==hero['type']==0 and
          remote['owner_entry_generation']==owner['entry_generation'] and
          remote['resource']==278 and remote['level']==35 and remote['cell']==owner['cell']==hero['cell'],
          'observer identity')
    check(persistent(a)==persistent(b) and persistent(c)==persistent(d),'no effect or debit')
    verify_failure(events,a,b,dict(kind=3,id=hero['entity_id'],entry_generation=a['entry_generation']))
    intent = one(rows,'intent',operation='cast')
    for seat,pre,post in [('A',a,b),('D',c,d)]:
        observations = [r for r in rows if r['seat']==seat]
        samples = matching(observations,'cast_samples')
        check([r['tag'] for r in samples]==['final','late'] and all(not s['rows'] for s in samples)
              and one(observations,'audit',tag='before' if seat=='A' else 'bound')['mono']
              < intent['mono'] < samples[0]['mono'] < samples[1]['mono']
              < one(observations,'audit',tag='end')['mono'],'observation')
        verify_counts(pre,post,cast=seat=='A')


def verify_failure(events, a, b, target):
    epoch = a['epoch']
    pet = a['world']['pets']['0:1']
    timeline = [e for e in events if e['type']=='pet_positive_operation']
    check([(e['epoch'],e['id']) for e in timeline]==[(epoch,a['last_event_id']+i) for i in (1,3,5)],
          'cast order')
    cast = [e['operation'] for e in timeline]
    check([o['status'] for o in cast]==['pending','pending','failed']
          and len({o['request_id'] for o in cast})==1,'single operation')
    op = cast[-1]
    check(all(o[key]==op[key] for o in cast[:-1] for key in
              ('epoch','skill','level','caster','target','expected')), 'cast identity changed')
    check(op['skill']==18 and op['level']==3 and op['epoch']==epoch and
          op['caster']==dict(slot=1,resource=278,level=35,generation=pet['generation']) and
          op['target']==target and
          op['expected']==dict(mp=66,cost=16,effect=5) and op['raw_result']==0 and op['result_observed']
          and not op['mp_observed'] and not op['effect_observed'],'failed result')
    results = [e for e in events if e['type']=='skill_result']
    check(len(results)==1,'result count')
    result = results[0]
    check((result['epoch'],result['skill'],result['caster_kind'],result['target_kind'],
           result['target_id'],result['raw_result'])==(epoch,18,1,target['kind'],target['id'],0)
          and a['last_event_id']<result['id']<=b['last_event_id'],'owner reply')


def verify_counts(pre, post, *, cast):
    for code in ('send:152','receive:153','receive:154','receive:69','receive:189'):
        key = 'zone:'+code
        expected = int(cast and code in ('send:152','receive:153'))
        check(post['packet_counts'].get(key,0)-pre['packet_counts'].get(key,0)==expected,'packet count')


def verify(runs,states,vault,events):
    verify_session(runs['01'],(1863,1865),14,(3,2,1,False))
    verify_session([e for e in runs['02'] if e['seat']=='A'],(1868,1870),0,(5,4,2,True))
    verify_session([e for e in runs['02'] if e['seat']=='D'],(131,133),8,None)
    original = states['01','A','initial']
    verify_continuity(states)
    verify_transfers(events,vault,states)
    verify_cast(runs['02'],states,events)
    for seat in ('A','D'):
        before = deepcopy(original if seat=='A' else states['02','D','initial'])
        before['world']['player']['cell'] = [73,78]
        for tag in (('saved','verified') if seat=='A' else ('saved',)):
            st = states['02',seat,tag]
            compare(seat,before,st)
            check(st['epoch']==(1870 if seat=='A' else 133),'independent login')
            if seat=='A':
                check(st['operations']['pet_positive_operation']=='failed','prior result preserved')


if __name__=='__main__':
    verify(*evidence())
    print('8ab: one failed cast, no observer broadcast, ten confirmed moves and restored saves OK')
