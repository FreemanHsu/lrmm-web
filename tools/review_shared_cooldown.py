"""Local 8AZ read-only paired cooldown audit, with no identities in output."""
from copy import deepcopy
from hashlib import sha256
import json
from math import ceil
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_evasion_pair import CAST, EFFECT, SESSION, digest, events, observer, one, packets

BUILD = 'a8883b9c7464a8dbc1ceb677d6fe6ada91429860'
PINS = {
    'before':'eb3771c38177e95b2fdd4f19543aa3efe54c58a42bacbde5c9f7ae2ad1480482',
    'refresh':'fe35b662f3d47d884bc282a3b8471fd1f7a3f83e8dea915c51c6dd84000ea321',
    'next':'aec251b231e8d0687f79ff650e1d41a4741cb955605bfa5c36d467e3b26d616a',
    'ready':'1860b545f590489f3660b9aecf252ba25d709ab28a46f3ac12b3215b48a39530',
}


def page(run, rows, who, epochs):
    seat = [r for r in rows if r['seat']==who]
    start = one(seat,'start')
    for folder,files in [('web',['skill-ui.js','self-evasion-ui.js','world-player.js','live-connection.js',
                                 'self-evasion-presentation.js','remote-presence.js']),
                         ('gateway',['self_evasion_session.py','standalone.py'])]:
        for f in files:
            check(start[folder][f]==digest(BUILD,folder+'/'+f),'served version')
    paths = SESSION*len(epochs)
    edges = [(epoch,value) for epoch in epochs for value in (True,False)]
    if run=='8az-02' and who=='A':
        paths.insert(2,CAST)
        edges.insert(1,(2031,True))
    check([(r['epoch'],r['ready_edge']) for r in seat if 'ready_edge' in r]==edges,'reload')
    check([r['path'] for r in seat if r['kind']=='request']==paths,'writes')
    check([(r['path'],r['status']) for r in seat if r['kind']=='response']==[(p,200) for p in paths],'responses')
    check(not any(r['kind'] in ('pageerror','requestfailed','denied') for r in seat),'page')
    one(seat,'released',epoch=epochs[-1]+1)
    base = snapshot('9bh-01/A-final' if who=='A' else '7ak-01/D-final')
    for tag,epoch in zip(('off','done'),epochs):
        one(seat,'audit',tag=tag,epoch=epoch+1,pending=False,connections=0)
        st = snapshot(f'{run}/{who}-{tag}')
        check(st['phase']=='offline' and not st['pending'] and st['epoch']==epoch+1,'exit')
    tags = ['initial']
    if who=='A':
        tags.append('cancel')
    if run=='8az-01':
        tags.append('stopped')
    else:
        tags.extend(['restored','final'])
        if who=='D':
            tags.append('observed')
    for tag in tags:
        st = snapshot(f'{run}/{who}-{tag}')
        check(st['epoch']==(epochs[-1] if tag=='final' else epochs[0]),'epoch')
        compare(who,base,st)
        if tag=='final' or tag=='stopped':
            check(not any(st['packet_counts'].get('zone:'+k) for k in
                          ('send:152','receive:153','receive:154','receive:69')),'no replay')
    if run=='8az-02':
        sample, = one(seat,'samples')['rows']
        check(sample['remote']==(who=='D') and sample['seen']==int(who=='A') and not sample['sounds'] and
              sample['frames']>=len(sample['ticks'])==38 and sample['steps']==list(range(20)), 'animation')
        if who=='D':
            for tag in ('late','relog'):
                check(one(seat,'cast_samples',tag=tag)['rows']==[sample],'observer replay')


def countdown(rows, started):
    marks = [r for r in rows if r['kind']=='deadline']
    check([r['tag'] for r in marks]==list(PINS),'order')
    reloads = [r['mono'] for r in rows if r['seat']=='A' and r.get('ready_edge') and r['epoch']==2031]
    check(len(reloads)==2 and reloads[0]<one(rows,'intent',operation='cast')['mono']<marks[0]['mono']
          <reloads[1]<marks[1]['mono']<marks[2]['mono']<marks[3]['mono']<one(rows,'cancelled')['mono'],'timeline')
    for r,seconds,mp in zip(marks,[5,3,0,0],[48,48,50,50],strict=True):
        check(r['seat']=='A' and r['epoch']==2031 and r['choice']=='3:1','other owner skill')
        check(r['started']==started and r['until']==started+4500,'same deadline')
        check(max(0,ceil((r['until']-r['bridge'])/1000))==r['remaining']==seconds,'clock')
        check(r['enabled'] is (seconds==0) and r['confirm'] is False,'stale preview')
        check(r['mp']==mp and r['effects']==([1] if seconds else []),'effects')


def audit():
    for run,a,d in [('8az-01',[2028],[252]),('8az-02',[2031,2033],[255,257])]:
        with (ROOT/f'multi-{run}/timeline.ndjson').open() as stream:
            rows = list(map(json.loads,stream))
        page(run,rows,'A',a)
        page(run,rows,'D',d)
    for tag,pin in PINS.items():
        check(sha256((ROOT/f'multi-8az-02/{tag}.png').read_bytes()).hexdigest()==pin,'capture')
    a,d = [snapshot('8az-02/'+who+'-initial') for who in 'AD']
    pair = one(rows,'pair')
    check(pair['caster']==a['entry_generation'] and pair['peer']==d['entry_generation'],'entry')
    for local,other in ((a,d),(d,a)):
        player = other['world']['player']
        visible = local['world']['entities']['3:'+str(player['entity_id'])]
        check(visible['name']==player['name'] and visible['type']==player['type'] and
              visible['cell']==player['cell']==[117,99] and visible['status']==0,'visible identity')
        if local is d:
            check(visible['entry_generation']==pair['remote'],'observer binding')
    packets(a,snapshot('8az-02/A-cancel'),(0,0,0,0,0))
    packets(a,snapshot('8az-02/A-restored'),(1,1,0,2,7))
    packets(d,snapshot('8az-02/D-restored'),(0,0,1,1,0))
    expected = deepcopy(persistent(a))
    expected['player']['stats'][11] = 48
    expected['player']['effects'] = [dict(kind=1,slot=1)]
    check(persistent(snapshot('8az-02/A-during'))==expected,'transient state')
    owner = list(events('A',2027,2035))
    peer = list(events('D',252,259))
    actor = a['world']['player']['entity_id']
    for history,epoch in ((owner,2031),(peer,255)):
        check(all(r['epoch']==epoch for r in history if r['type'] in (
            'skill_operation','skill_result','skill_effects','skill_broadcast','skill_effects_other')),'replay')
    check([(r['epoch'],r['reason']) for r in owner if r.get('phase')=='reconnecting']==[(2027,'LoginRejected')],
          'initial login')
    check([r['value'] for r in owner if r['type']=='vitals' and r['index']==11]==[48,50,52,54,56,58,60],'MP')
    check([r['state']['effects'] for r in owner if r['type']=='skill_effects']==[EFFECT,[]],'effect')
    result, = [r for r in owner if r['type']=='skill_result']
    check((result['skill'],result['raw_result'],result['target_id'])==(1,1,actor),'owner result')
    history = [r for r in peer if r['epoch']==255]
    broadcast, = [r for r in history if r['type']=='skill_broadcast']
    check(broadcast['entry_generation']==pair['peer'],'broadcast entry')
    observer(d['world'],actor,history,broadcast,True)
    delta, = [r for r in history if r['type']=='skill_effects_other']
    check(delta['event']==dict(kind=3,entity=actor,action=1,effects=EFFECT),'observer')
    changes = [r for r in owner if r['type']=='skill_operation']
    ops = [r['operation'] for r in changes]
    last = ops[-1]
    check([o['status'] for o in ops]==['pending']*4+['confirmed'] and all(last[k] is True for k in
          ('mp_observed','success_observed','effect_observed')),'receipt')
    check(last['request_id'] and all(o['request_id']==last['request_id'] and o['epoch']==2031 and
          (o['kind'],o['skill'],o['level'],o['target'])==('self_effect',1,2,'self') and
          o['expected']==dict(mp=60,cost=12,effect=1) for o in ops),'ownership')
    started = last['started_ms']
    check([r['skill_cooldown_until'] for r in changes]==[0]*3+[started+4500]*2,'gateway deadline')
    countdown(rows,started)
    for tag,key,value in [('before','choice','1:2'),('refresh','until',started+4000),
                          ('refresh','remaining',5),('refresh','enabled',True),('next','confirm',True),
                          ('ready','enabled',False),('ready','mp',40),('ready','effects',[3])]:
        changed = deepcopy(rows)
        one(changed,'deadline',tag=tag)[key] = value
        try:
            countdown(changed,started)
        except Mismatch:
            continue
        check(False,'accepted altered deadline')
    print('8AZ: first run stopped before cast. One evasion, 4500 ms across reload, two relogs. Eight negatives rejected.')


if __name__=='__main__':
    try:
        check(sys.argv[1:] in ([],['--runtime']),'arguments')
        audit()
        if sys.argv[1:]:
            from review_trade_history import TAILS
            from review_tree_survey import review
            review(True,tails=dict(TAILS,A=2035,D=259,E=150))
    except Mismatch as exc:
        sys.exit(f'Cooldown evidence mismatch: {exc}')
    except (OSError, KeyError, ValueError, IndexError, TypeError, subprocess.SubprocessError):
        sys.exit('Missing or inconsistent local cooldown evidence')
