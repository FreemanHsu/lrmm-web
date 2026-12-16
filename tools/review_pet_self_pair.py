"""Read private 8AI saves, independent gateway streams and browser samples. Never send."""
from copy import deepcopy
import json

from review_evasion_pair import events, remote_skill_observation
from review_pet_ally_pair import verify_session, verify_swap, verify_view
from review_pet_shield_pair import ROOT, check, matching, one, persistent, snapshot, verify_counts


LOCATION = (68,86)
EPOCHS = {'A': (1914,1916,1918), 'D': (193,195,198)}
RESULT = 'result_observed'


def evidence():
    folder = ROOT/'multi-8ai-01'
    with (folder/'timeline.ndjson').open() as stream:
        rows = list(map(json.loads,stream))
    states = {(r['seat'],r['tag']):snapshot(f"8ai-01/{r['seat']}-{r['tag']}")
              for r in matching(rows,'audit')}
    vault = {tag:json.loads((folder/f'A-vault-{tag}.json').read_text())
             for tag in ('before','interim','restored','relog')}
    history = {seat:list(events(seat,first,last+1)) for seat,(first,_,last) in EPOCHS.items()}
    return rows,states,vault,history


def only(history, kind):
    matches = [r for r in history if r['type']==kind]
    check(len(matches)==1,'missing or duplicate '+kind)
    return matches[0]


def verify_samples(samples, spectator):
    check([r['tag'] for r in samples]==['prior','after','late'] and samples[0]['rows']==[]
          and samples[1]['rows']==samples[2]['rows'] and len(samples[1]['rows'])==1,'one playback')
    row = samples[1]['rows'][0]
    check(row['observer'] is spectator and (row['resource'],row['level'])==(278,35)
          and row['frames']>=len(row['ticks'])>=50 and row['ticks']==sorted(set(row['ticks']))
          and row['ticks'][0]==row['first'] and row['ticks'][-1]>=56,'cast frames')
    check(row['poses']==sorted(set(t//2 for t in row['ticks'] if t<34))
          and len(row['poses'])>=15 and len(row['effects'])==1,'pose')
    effect = row['effects'][0]
    check(effect['resource']=='ef190' and len(effect['steps'])>=27
          and effect['steps']==sorted(set(t//2 for t in row['ticks'] if t<58)),'effect steps')


def verify_receipt(stream, actor, pet, entry):
    ops = [e for e in stream if e['type']=='pet_positive_operation' and e['operation']]
    check([(e['epoch'],e['id']) for e in ops]==[(1916,402),(1916,404),(1916,407),(1916,409),(1918,546)],
          'receipt order')
    saved = ops.pop()['operation']
    receipt = ops[-1]['operation']
    check(saved==dict(receipt,prior_session=True) and 'prior_session' not in receipt,'history')
    started = receipt['write_started_ms']
    check(receipt['request_id'] and 0<receipt['started_ms']<=started<=ops[1]['bridge_ms'],'write')
    for i,r in enumerate(ops):
        op = r['operation']
        check(op['kind']=='pet_positive_self' and op['request_id']==receipt['request_id']
              and op['epoch']==1916 and op['skill']==18 and op['level']==3
              and op['expected']==dict(mp=66,cost=16,effect=5)
              and op['target']==dict(kind=1,id=actor,entry_generation=entry,generation=pet['generation'])
              and op['caster']==dict(slot=1,resource=278,level=35,generation=pet['generation']),'identity')
        check(op['status']==(RESULT if i==3 else 'pending') and op['effect_observed'] is False
              and op['result_observed'] is (i==3) and op['mp_observed'] is (i>=2)
              and op['raw_result']==(1 if i==3 else None)
              and op['write_started_ms']==(started if i else None)
              and op['cooldown_until']==(started+5000 if i else 0),'proof order')
    reply = only(stream,'skill_result')
    check((reply['epoch'],reply['id'],reply['caster_kind'],reply['target_kind'],reply['target_id'],
           reply['raw_result'],reply['skill'])==(1916,411,1,1,actor,1,18),'personal reply')
    return started


def verify_mp(window, pet):
    samples = [e for e in window if e['type']=='owner_pets']
    check(pet['stats'][10:14]==[634,66,634,66] and
          [e['id'] for e in samples]==[406,412,413,415,416,417,418,419],'MP timeline')
    for e,mp in zip(samples,(50,53,56,56,59,62,65,66)):
        current = e['pets']['0:1']
        stats = list(pet['stats'])
        stats[11] = mp
        check(current['stats']==stats and all(current[k]==pet[k] for k in (
            'slot','resource','level','storage','variant','generation','synergy','stats_current')),
            'caster MP only')


def verify_broadcast(history, world, actor, generation):
    e = only(history,'skill_broadcast')
    check((e['epoch'],e['entry_generation'],e['id'],e['skill'],e['level'],e['raw_result'])==
          (195,9,311,18,3,1),'broadcast')
    first = {}
    for row in history:
        if row['epoch']==195 and row['id']<311 and row['type']=='entity':
            entity = row['entity']
            first.setdefault(entity['key'],entity['entry_generation'])
    binding = remote_skill_observation(world,first,e)
    for role in ('source','target'):
        check(e[role+'_kind']==1 and e[role+'_id']==actor
              and e[role]==binding.get(role)==f'1:{actor}'
              and e[role+'_entry_generation']==binding.get(role+'_entry_generation')==generation,
              'unbound self broadcast')


def verify(rows, states, vault, history):
    for seat,epochs in EPOCHS.items():
        verify_session(rows,states,seat,epochs,8,version='1c703c98',previous='8ah-02',
                       location=LOCATION,reads=(8,8),result=RESULT)
    verify_swap(states,vault,history['A'],epochs=(1914,1916),location=LOCATION,reentry='loaded')
    pair = one(rows,'pair')
    a,d = [states[k,'loaded'] for k in 'AD']
    for tag in ('loaded','result','observed'):
        verify_view(states['A',tag],states['D',tag],pair,location=LOCATION,self_cast=True)
    actor = a['world']['player']['entity_id']
    pet = a['world']['pets']['0:1']
    verify_counts(a,states['A','cancel'],cast=False)
    check([r['operation'] for r in matching(rows,'intent')]==[
        'stash2','stash6','take','recall','summon','cast','remove','restore','put','back2','back6'],
        'single skill request')
    started = verify_receipt(history['A'],actor,pet,a['entry_generation'])
    verify_broadcast(history['D'],d['world'],actor,pair['remote_source'])
    outcome = one(rows,'outcome')
    check(outcome['status']==RESULT and outcome['result'] and not outcome['effect'] and outcome['mp'],'UI receipt')
    for seat,bounds,delta in [('A',(401,425),(1,1,0,1,1,7)),('D',(310,312),(0,0,1,1,0,0))]:
        pre = states[seat,'loaded']
        post = states[seat,'recovered' if seat=='A' else 'observed']
        rr = [r for r in rows if r['seat']==seat]
        samples = matching(rr,'cast_samples')
        verify_samples(samples,seat=='D')
        check(one(rows,'audit',tag='cancel')['mono']<samples[0]['mono']<pair['mono']<
              one(rows,'intent',operation='cast')['mono']<outcome['mono']<samples[1]['mono']<samples[2]['mono'],
              'cancel and sampling order')
        check((pre['last_event_id'],post['last_event_id'])==bounds and
              pre['epoch']==post['epoch']==EPOCHS[seat][1],'window')
        window = [e for e in history[seat] if e['epoch']==pre['epoch'] and bounds[0]<e['id']<=bounds[1]]
        end = only(window,'skill_effects_other')
        check(end['event']==dict(kind=1,entity=actor,action=1,effects=[dict(skill=18,effect=5)])
              and 0<end['bridge_ms']-started<10000,'effect end only')
        for code,count in zip(('send:152','receive:153','receive:154','receive:69','receive:188','receive:189'),delta):
            key = 'zone:'+code
            check(post['packet_counts'].get(key,0)-pre['packet_counts'].get(key,0)==count,'packet counts')
        before,after = [deepcopy(persistent(st)) for st in (pre,post)]
        if seat=='A':
            verify_mp(window,pet)
            for state in (before,after):
                for field in ('projection_revision','provenance'):
                    state['pets']['0:1'].pop(field)
        else:
            check(not any(e['type'] in ('pet_positive_operation','skill_result') for e in history[seat]),
                  'private data on observer')
        check(before==after,'assets after recovery')


if __name__=='__main__':
    verify(*evidence())
    print('8AI: one self cast, two single visuals, both end notices, full MP and restored rosters OK')
