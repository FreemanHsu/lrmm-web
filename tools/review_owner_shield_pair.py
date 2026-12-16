"""8AF and 8AU. Check the two private browser records against the saved gateway streams, offline."""
import json

from review_client_saves import ROOT, check, compare, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest
from review_trial_menus import RUNTIME


def archive(folder, offset, epoch):
    # Start before the first login, stop after both observed logins in this archive.
    with (folder/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(offset)
        stream.readline()
        for line in stream:
            event = json.loads(line)
            if event['epoch'] > epoch+2:
                break
            if event['epoch'] in (epoch,epoch+2):
                yield event


def session(rows, seat, epoch, baseline, *, counter):
    rr = [r for r in rows if r['seat']==seat]
    start = one(rr,'start')
    revision = '9f28ed3a' if counter else '200f3497'
    timeline = 'counter-presentation' if counter else 'owner-shield-presentation'
    run = '8au-01/' if counter else '8af-01/'
    for file in ('remote-presence',timeline,'gameplay-ui','self-evasion-ui','world-player'):
        check(start['web'][file+'.js']==digest(revision,'web/'+file+'.js'),'source version')
    check(start['epoch']==epoch-1 and one(rr,'released')['epoch']==epoch+3,'gateway')
    check([(r['epoch'],r['ready_edge']) for r in rr if 'ready_edge' in r]==
          [(n,b) for n in (epoch,epoch+2) for b in (True,False)],'login boundaries')
    expected = ['api/login','api/characters/select','api/logout']*2
    if seat=='A':
        expected.insert(2,'api/skill/self-effect')
        # Playwright emits request before the one-use route handler authorizes it.
        check(one(rr,'audit',tag='cancelled')['mono'] < one(rr,'pair')['mono']
              < one(rr,'request',path=expected[2])['mono'] <= one(rr,'intent',operation='cast')['mono']
              < one(rr,'response',path=expected[2])['mono'],'preview before submit')
    check([r['path'] for r in matching(rr,'request')]==expected,'requests')
    check([(r['path'],r['status']) for r in matching(rr,'response')]==[(p,200) for p in expected],'responses')
    check(not any(r['kind'] in ('denied','pageerror','requestfailed') for r in rr),'page')
    before = snapshot(baseline)
    for tag,offset in [('initial',0),('recovered',0),('firstoff',1),('final',2),('off',3)]:
        state = snapshot(run+seat+'-'+tag)
        row = one(rr,'audit',tag=tag)
        check(state['epoch']==epoch+offset==row['epoch'] and not state['pending']
              and row['connections']==int(offset%2==0),'connections')
        if offset%2:
            check(state['phase']=='offline' and state['world']['player'] is None,'logout')
        else:
            compare(seat,before,state)
    check(one(rr,'cast_samples',tag='pre')['rows']==[],'preview animation')
    samples = one(rr,'cast_samples',tag='finished')['rows']
    check(samples==one(rr,'cast_samples',tag='late')['rows'] and len(samples)==1,'single instance')
    sample = samples[0]
    ticks = sample['ticks']
    check(sample['remote']==(seat=='D') and sample['seen']==int(seat=='A') and not sample['sounds'],'observer isolation')
    check(ticks==sorted(set(ticks)) and len(sample['poses'])>=18,'clock or pose')
    if counter:
        check(samples==one(rr,'cast_samples',tag='relog')['rows'],'replayed')
        check(len(ticks)>=28 and (ticks[0],ticks[-1])==(0,30) and
              sample['steps']==list(range(15)),'EF414 timing')
    else:
        check((ticks[0],ticks[-1])==(0,58) and len(ticks)>=55 and len(sample['steps'])>=28,'shield timing')
    return snapshot(run+seat+'-initial')


def packets(before, after, expected):
    for code, count in zip(('send:152','receive:153','receive:154','receive:69','receive:189'), expected, strict=True):
        key = 'zone:'+code
        check(after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0)==count,'packet count')


def verify(*, counter=False):
    if counter:
        run = '8au-01/'
        skill, effect, mp, observations = 3, 3, 50, 1
        a_epoch, d_epoch = 2012, 242
        a_offset, d_offset = 3097827000, 418595000
        prior = ('9bg-01/A-final','7aj-01/D-final')
    else:
        run = '8af-01/'
        skill, effect, mp, observations = 7, 5, 52, 2
        a_epoch, d_epoch = 1897, 168
        a_offset, d_offset = 2905000000, 316000000
        prior = ('8ae-01/A-saved','8ae-01/D-final')
    with (ROOT/('multi-'+run+'timeline.ndjson')).open() as stream:
        rows = list(map(json.loads,stream))
    a = session(rows,'A',a_epoch,prior[0],counter=counter)
    d = session(rows,'D',d_epoch,prior[1],counter=counter)
    cancelled = snapshot(run+'A-cancelled')
    compare('A',a,cancelled)
    packets(a,cancelled,(0,0,0,0,0))
    packets(cancelled,snapshot(run+'A-after'),(1,1,0,1,observations))
    packets(d,snapshot(run+'D-recovered'),(0,0,1,1,0))
    after = persistent(snapshot(run+'A-after'))
    check(after['player']['stats'][11]==mp and after['player']['effects']==[dict(kind=skill,slot=effect)],'during effect')
    after['player']['stats'][11] = 60
    after['player']['effects'] = []
    check(after==persistent(a),'other fields')
    pair = one(rows,'pair')
    actor = a['world']['player']['entity_id']
    key = '3:'+str(actor)
    remote = d['world']['entities'][key]
    check(pair['caster']==a['entry_generation'] and pair['peer']==d['entry_generation'] and
          remote['name']==a['world']['player']['name'] and remote['entry_generation']==pair['remote']
          and remote['type']==remote['status']==0,'same visible actor')
    effects = [dict(skill=skill,effect=effect)]
    for seat,folder,offset,epoch in [('A',RUNTIME,a_offset,a_epoch),
                                     ('D',RUNTIME/'client-7-10/founder/runtime',d_offset,d_epoch)]:
        events = list(archive(folder,offset,epoch))
        check([e['epoch'] for e in events if e.get('phase')=='online']==[epoch,epoch+2],'archive coverage')
        selected = [e for e in events if e['type'] in (
            'skill_operation','skill_result','skill_effects','skill_broadcast','skill_effects_other')]
        check(all(e['epoch']==epoch for e in selected),'no relog replay')
        if seat=='D':
            check([e['type'] for e in selected]==['skill_broadcast','skill_effects_other'],'observer events')
            broadcast,delta = selected
            check(broadcast['entry_generation']==pair['peer'] and
                  (broadcast['skill'],broadcast['level'],broadcast['raw_result'])==(skill,1,1),'broadcast')
            for side in ('source','target'):
                check(broadcast[side]==key and broadcast[side+'_entry_generation']==pair['remote']
                      and broadcast[side+'_kind']==3 and broadcast[side+'_id']==actor,'observer binding')
            check(delta['event']==dict(kind=3,entity=actor,action=1,effects=effects),'observer effect')
            continue
        check([e['value'] for e in events if e['epoch']==epoch and e['type']=='vitals'
               and e['actor_kind']==3 and e['index']==11]==[50,52,54,56,58,60],'MP')
        ops = [e['operation'] for e in selected if e['type']=='skill_operation']
        check(len({op['request_id'] for op in ops})==1 and
              [op['status'] for op in ops]==['pending']*4+['confirmed'],'one receipt')
        final = ops[-1]
        check(all(op['epoch']==epoch and op['kind']==final['kind'] and op['target']==final['target']
                  and op['expected']==final['expected'] and op['skill']==skill and op['level']==1
                  for op in ops),'unchanged intent')
        check(final['kind']=='self_effect' and final['expected']==dict(mp=60,cost=10,effect=effect) and
              (final['target'],final['skill'],final['level'],final['raw_result'])==('self',skill,1,1),'intent')
        for field in ('mp_observed','success_observed','effect_observed'):
            check(final[field] is True and one(rows,'outcome')[field] is True,'proof')
        results = [e for e in selected if e['type']=='skill_result']
        check(len(results)==1 and results[0]['target_id']==actor and results[0]['raw_result']==1
              and results[0]['skill']==skill,'result')
        states = [e['state'] for e in selected if e['type']=='skill_effects']
        check([s['effects'] for s in states]==[effects,[]] and
              all(s['complete'] and s['entity']==actor for s in states),'effect end')
        check(len(selected)==len(ops)+3,'owner event scope')
    return rows


if __name__=='__main__':
    verify()
    print('8AF verified offline. One self cast, one observer broadcast, two independent relogs.')
