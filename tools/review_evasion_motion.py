"""Read-only 8AN two-screen check of a confirmed spell followed by movement."""
from copy import deepcopy
import json

from review_client_saves import ROOT, check, compare, persistent, snapshot
from review_evasion_pair import CAST, EFFECT, SESSION, events, observer, packets
from review_guild_sessions import matching, one
from review_remote_appearances import digest


EPOCHS = {'A': (1921, 1923, 1925), 'D': (208, 210, 212)}
ORIGINS = {'A': '8ai-01/A-saved', 'D': '9at-02/D-final'}
TOWN, STEP = [141, 188], [139, 186]
MOVE = 'api/move'
VERSION = '2dc63356'


def trace(sample, remote):
    """First observed cancellation, not an exact interrupt time or server outcome."""
    ticks = sample['ticks']
    active, stopped = sample['active'], sample['stopped']
    check(sample['remote'] is remote and type(sample['seen']) is int and sample['seen'] == int(not remote)
          and sample['sounds']==0 and sample['frames'] >= len(ticks), 'renderer isolation')
    check(ticks and all(type(n) is int for n in ticks) and ticks == sorted(set(ticks))
          and ticks[0] == 0 and ticks[-1] == 40, 'effect observation')
    check(active and stopped and all(type(n) is int for n in active+stopped)
          and active+stopped == ticks and stopped[0] < 30, 'pose interrupted')
    check(sample['poses'] == sorted({n//2 for n in active}), 'pose sequence')
    steps = list(dict.fromkeys(0 if n == 40 else n//2 for n in ticks))
    check(sample['steps'] == steps and 19 in steps and len(steps) >= 15, 'effect continued')
    return stopped[0]


def browser(rows, label):
    rr = [r for r in rows if r['seat'] == label]
    first = one(rr, 'start')
    for group, folder, files in (
            ('web', 'web', ('remote-presence.js', 'world-player.js', 'self-evasion-presentation.js',
                            'gameplay-ui.js', 'self-evasion-ui.js')),
            ('gateway', 'gateway', ('standalone.py', 'self_evasion_session.py', 'gameplay.py',
                                    'skill_effect_session.py'))):
        for name in files:
            check(first[group][name] == digest(VERSION, folder+'/'+name), 'version')
    epochs = EPOCHS[label]
    paths = SESSION * 3
    if label == 'A':
        paths = SESSION[:2]+[MOVE]*14+['api/logout']+SESSION[:2]+[CAST,MOVE,'api/logout']+SESSION
        check(one(rr,'audit',tag='canceled')['mono'] < one(rr,'request',path=CAST)['mono']
              <= one(rr,'intent',operation='cast',epoch=epochs[1])['mono']
              < one(rr,'ground',target=STEP)['mono'] < one(rr,'audit',tag='after')['mono'], 'order')
    check([r['path'] for r in matching(rr,'request')] == paths, 'requests')
    check([(r['path'],r['status']) for r in matching(rr,'response')] == [(p,200) for p in paths],
          'responses')
    check(not any(r['kind'] in ('pageerror','denied','requestfailed') for r in rr), 'page')
    check([(r['epoch'],r['ready_edge']) for r in rr if 'ready_edge' in r] ==
          [(n,b) for n in epochs for b in (True,False)], 'entry')
    for epoch,tag in zip(epochs, ('arrived','exit','end')):
        one(rr,'audit',tag=tag,epoch=epoch+1,pending=False,connections=0)
    one(rr,'released',epoch=epochs[-1]+1)
    check(not one(rr,'cast_samples',tag='pre')['rows'], 'cancel')
    samples = one(rr,'cast_samples',tag='post')['rows']
    check(len(samples) == 1 and samples == one(rr,'cast_samples',tag='late')['rows'], 'one cast')
    return trace(samples[0], label == 'D')


def saved(label, tag):
    return snapshot('8an-01/'+label+'-'+tag)


def saves(label):
    baseline = deepcopy(snapshot(ORIGINS[label]))
    before, ready, final = (saved(label,t) for t in ('before','ready','final'))
    check(tuple(r['epoch'] for r in (before,ready,final)) == EPOCHS[label], 'saved epochs')
    compare(label,baseline,before)
    if label == 'A':
        near = saved(label,'near')
        compare(label,before,near)
        check(near['latest'][0]['target'] == TOWN, 'arrival')
        baseline['world']['player']['cell'] = TOWN
        compare(label,baseline,ready)
        canceled, after = saved(label,'canceled'), saved(label,'after')
        compare(label,ready,canceled)
        packets(ready,canceled,(0,0,0,0,0))
        during = deepcopy(persistent(ready))
        during['player']['stats'][11] = 50
        during['player']['effects'] = [dict(kind=1,slot=1)]
        check(persistent(after) == during and after['latest'][0]['target'] == STEP, 'in effect')
        baseline['world']['player']['cell'] = STEP
    else:
        compare(label,baseline,ready)
        compare(label,ready,saved(label,'after'))
    settled = saved(label,'saved')
    compare(label,ready,settled)
    packets(ready,settled,(1,1,0,2,7) if label=='A' else (0,0,1,1,0))
    compare(label,baseline,final)
    check(final['latest'][0]['target'] == settled['latest'][0]['target'] ==
          baseline['world']['player']['cell'], 'landing')
    return ready


def ordered(rows):
    check(all(x['id'] < y['id'] and x['bridge_ms'] <= y['bridge_ms']
              for x,y in zip(rows,rows[1:])), 'receive order')


def history(label):
    epochs = EPOCHS[label]
    all_rows = list(events(label,epochs[0],epochs[-1]))
    check([r['epoch'] for r in all_rows if r.get('phase')=='online'] == list(epochs), 'online')
    skills = [r for r in all_rows if r['type'] in ('skill_operation','skill_result','skill_effects',
                                                   'skill_broadcast','skill_effects_other')]
    check(all(r['epoch']==epochs[1] for r in skills), 'no replay')
    return [r for r in all_rows if r['epoch']==epochs[1]], skills


def owner(actor):
    log, skills = history('A')
    check([r['type'] for r in skills] == ['skill_operation']*3 + ['skill_result','skill_operation',
          'skill_effects','skill_operation','skill_effects'], 'owner stream')
    ops = [r['operation'] for r in skills if r['type']=='skill_operation']
    check(len({o['request_id'] for o in ops}) == 1 and
          [o['status'] for o in ops] == ['pending']*4+['confirmed'], 'one request')
    check(all(o['kind']=='self_effect' and o['expected']==dict(mp=60,cost=12,effect=1)
              and (o['skill'],o['level'],o['target'])==(1,2,'self') for o in ops), 'intent')
    check(all(ops[-1][f] is True for f in ('mp_observed','success_observed','effect_observed'))
          and skills[6]['skill_cooldown_until'] == ops[-1]['started_ms']+4500, 'receipt')
    reply = skills[3]
    check((reply['skill'],reply['raw_result'],reply['target_id'])==(1,1,actor), 'personal reply')
    check([skills[n]['state']['effects'] for n in (5,7)] == [EFFECT,[]], 'effect edges')
    mp = [r for r in log if r['type']=='vitals' and r['actor_kind']==3 and r['index']==11]
    # Owner BD is five bytes, with no entity ID. The session and actor kind
    # bind these deltas, while the separate 99 reply identifies the target.
    check([r['value'] for r in mp]==[48,50,52,54,56,58,60]
          and all(r['entity_id'] is None for r in mp), 'MP recovery')
    request, = [r for r in log if r['type']=='request']
    update, = [r for r in log if r['type']=='update' and r['slot']==0]
    check(request['targets'][0] == update['target'] == STEP and update['cell']==TOWN
          and update['position_valid'] is True, 'movement')
    ordered([*skills[:2],mp[0],*skills[2:7],request,update,mp[1],skills[7],*mp[2:]])


def observed_move(log, cast, end, key, generation):
    updates = [r for r in log if cast['id'] < r['id'] < end['id'] and
               (r.get('key')==key or r.get('entity',{}).get('key')==key)]
    check(len(updates)==1 and updates[0]['type']=='entity','one visible movement')
    moved = updates[0]['entity']
    check(moved['entry_generation']==generation and moved['cell']==TOWN and
          moved['target']==STEP and moved['status']==0, 'same remote identity')
    ordered([cast,updates[0],end])


def verify():
    with (ROOT/'multi-8an-01/timeline.ndjson').open() as stream:
        rows = list(map(json.loads,stream))
    a,d = saves('A'),saves('D')
    actor = a['world']['player']['entity_id']
    key = '3:'+str(actor)
    peer = d['world']['entities'][key]
    pair = one(rows,'pair')
    check(pair['caster']==a['entry_generation'] and pair['peer']==d['entry_generation']
          and peer['entry_generation']==pair['remote'] and peer['name']==a['world']['player']['name']
          and peer['type']==peer['status']==0, 'pair')
    owner(actor)
    log, (cast, end) = history('D')
    check(cast['type']=='skill_broadcast' and cast['entry_generation']==pair['peer']
          and end['type']=='skill_effects_other' and
          end['event']==dict(kind=3,entity=actor,action=1,effects=EFFECT), 'observation')
    observer(d['world'],actor,log,cast,True)
    observed_move(log,cast,end,key,pair['remote'])
    return tuple(browser(rows,k) for k in 'AD')


if __name__ == '__main__':
    print('8AN confirmed cast, pose stopped on sampled ticks, effect ended, saves matched:',verify())
