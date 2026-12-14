"""8AH private observations. Compare first sighting and recycled handle without replaying a write."""
from copy import deepcopy
import json
import sys

from review_client_saves import ROOT, check, compare, persistent, snapshot
from review_guild_sessions import matching, one
from review_owner_shield_pair import packets
from review_remote_appearances import digest
from review_trial_menus import RUNTIME

sys.path.insert(0, str(ROOT.parent/'gateway'))
from gameplay import remote_skill_observation

CAST = 'api/skill/self-effect'
SESSION = ['api/login','api/characters/select','api/logout']
EFFECT = [dict(skill=1,effect=1)]


def events(label, start, end):
    directory, offset = (RUNTIME,2910231180) if label=='A' else (RUNTIME/'client-7-10/founder/runtime',328217636)
    with (directory/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(offset)
        for line in stream:
            row = json.loads(line)
            if row['epoch']>end:
                break
            if row['epoch']>=start:
                yield row


def observer(world, actor, history, event, first):
    key = '3:'+str(actor)
    check((event['skill'],event['level'],event['raw_result'])==(1,2,1),'broadcast')
    sightings = [r['entity']['entry_generation'] for r in history
                 if r['type']=='entity' and r['entity']['key']==key and r['id']<event['id']]
    check(sightings and sightings[-1]==world['entities'][key]['entry_generation'] and
          (sightings[0]==sightings[-1]) is first, 'entry history')
    if not first:
        check(any(r['type']=='entity_removed' and r['key']==key and r['id']<event['id']
                  for r in history),'departure')
    expected = remote_skill_observation(world,{key:sightings[0]},event)
    check(bool(expected)==first,'binding decision')
    for side in ('source','target'):
        check(event[side+'_kind']==3 and event[side+'_id']==actor,'actor')
        for field in (side,side+'_entry_generation'):
            check((field in event)==first and event.get(field)==expected.get(field),'observer fields')


def browser(rows, label, epochs, first):
    rr = [r for r in rows if r['seat']==label]
    for name in ['remote-presence','self-evasion-presentation','gameplay-ui','self-evasion-ui','world-player']:
        file = name+'.js'
        check(one(rr,'start')['web'][file]==digest('6bf103cc','web/'+file),'served scripts')
    paths = SESSION*2
    if label=='A':
        paths.insert(2,CAST)
        if not first:
            paths = SESSION[:2]+['api/move']*9+['api/logout']+paths
        check(one(rr,'audit',tag='canceled')['mono'] < one(rr,'request',path=CAST)['mono'] <=
              one(rr,'intent',operation='cast')['mono'] < one(rr,'response',path=CAST)['mono'],'submit')
    check([r['path'] for r in matching(rr,'request')]==paths,'requests')
    check([(r['path'],r['status']) for r in matching(rr,'response')]==[(p,200) for p in paths],'responses')
    check([(r['epoch'],r['ready_edge']) for r in rr if 'ready_edge' in r]==
          [(n,b) for n in epochs for b in (True,False)],'login boundaries')
    one(rr,'released',epoch=epochs[-1]+1)
    check(not any(r['kind'] in ('denied','pageerror','requestfailed') for r in rr),'page')
    check(not one(rr,'cast_samples',tag='pre')['rows'],'cancelled preview')
    samples = one(rr,'cast_samples',tag='finished')['rows']
    check(samples==one(rr,'cast_samples',tag='late')['rows'] and
          len(samples)==int(label=='A' or first),'instance count')
    if samples:
        sample, = samples
        ticks = sample['ticks']
        check(sample['remote']==(label=='D') and sample['seen']==int(label=='A') and not sample['sounds']
              and ticks==sorted(set(ticks)) and ticks[0]==0 and ticks[-1]==40 and len(ticks)>=39
              and len(set(sample['poses']))>=19 and set(sample['steps'])==set(range(20)),'timeline')


def verify(first):
    run = '8ah-02' if first else '8ah-01'
    def saved(tag):
        return snapshot(run+'/'+tag)
    with (ROOT/('multi-'+run)/'timeline.ndjson').open() as stream:
        rows = list(map(json.loads,stream))
    a,d = saved('A-before'),saved('D-before')
    actor = a['world']['player']['entity_id']
    remote = d['world']['entities']['3:'+str(actor)]
    pair = one(rows,'pair')
    check(a['world']['player']['name']==remote['name'] and remote['type']==remote['status']==0
          and remote['entry_generation']==pair['remote'] and a['entry_generation']==pair['caster']
          and d['entry_generation']==pair['peer'],'visible pair')
    baseline = snapshot('8ah-01/A-final' if first else '8af-01/A-final')
    if not first:
        for tag in ('initial','near'):
            compare('A',baseline,saved('A-'+tag))
        check(saved('A-near')['latest'][0]['target']==[67,147],'walk')
        baseline['world']['player']['cell'] = [67,147]
    compare('A',baseline,a)
    compare('D',snapshot('8ah-01/D-final' if first else '9aq-02/D-final'),d)
    compare('D',d,saved('D-observed'))
    compare('A',a,saved('A-canceled'))
    packets(a,saved('A-canceled'),(0,0,0,0,0))
    restored = saved('A-full' if first else 'A-restored')
    compare('A',a,restored)
    packets(a,restored,(1,1,0,2,7))
    packets(d,saved('D-observed'),(0,0,1,int(not first),0))
    for tag,mp,effects in [('after',48 if first else 50,[dict(kind=1,slot=1)]),
                           ('restored' if first else 'recovered',58,[])]:
        expected = deepcopy(persistent(a))
        expected['player']['stats'][11] = mp
        expected['player']['effects'] = effects
        check(persistent(saved('A-'+tag))==expected,'transient vitals')
    for label, before, epochs in [('A',a,[1909,1911] if first else [1902,1904,1906]),
                                  ('D',d,[188,190] if first else [182,185])]:
        browser(rows,label,epochs,first)
        final = saved(label+'-final')
        compare(label,before,final)
        check(before['epoch']==epochs[-2] and final['epoch']==epochs[-1],'epochs')
        for tag,epoch in zip(('off','done'),epochs[-2:]):
            one(rows,'audit',tag=tag,seat=label,epoch=epoch+1,connections=0,pending=False)
        history = list(events(label,*epochs[-2:]))
        check([r['epoch'] for r in history if r.get('phase')=='online']==epochs[-2:],'online')
        skills = [r for r in history if r['type'] in ('skill_operation','skill_result','skill_effects',
                                                        'skill_broadcast','skill_effects_other')]
        check(all(r['epoch']==before['epoch'] for r in skills),'no replay')
        if label=='D':
            broadcast,delta = skills
            check(broadcast['type']=='skill_broadcast' and broadcast['entry_generation']==pair['peer']
                  and delta['type']=='skill_effects_other' and
                  delta['event']==dict(kind=3,entity=actor,action=1,effects=EFFECT),'observer events')
            observer(d['world'],actor,history,broadcast,first)
            continue
        ops = [r['operation'] for r in skills if r['type']=='skill_operation']
        check(len({o['request_id'] for o in ops})==1 and
              [o['status'] for o in ops]==['pending']*4+['confirmed'],'request')
        check(all(o['kind']=='self_effect' and o['expected']==dict(mp=60,cost=12,effect=1)
                  and (o['skill'],o['level'],o['target'])==(1,2,'self') for o in ops),'intent')
        check(all(ops[-1][k] is True for k in ('mp_observed','success_observed','effect_observed')),'proof')
        result, = [e for e in skills if e['type']=='skill_result']
        check((result['skill'],result['raw_result'],result['target_id'])==(1,1,actor),'personal result')
        check([r['state']['effects'] for r in skills if r['type']=='skill_effects']==[EFFECT,[]],'status')
        check([r['value'] for r in history if r['type']=='vitals' and r['actor_kind']==3
               and r['index']==11]==[48,50,52,54,56,58,60],'MP recovery')
    return ops[-1]['request_id']


if __name__=='__main__':
    check(verify(False)!=verify(True),'separate casts')
    print('8AH: two casts, recycled handle suppressed, first sighting bound, both saves verified.')
