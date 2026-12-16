"""Read-only 8BB/8BD owner, observer, and restoration checks. Never emit private fields."""
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_evasion_pair import SESSION, RUNTIME, digest, matching, one, remote_skill_observation

CAST = 'api/skill/area-heal'
BEFORE = '0a8af51d6275504ee1e8d8792c48def8538de2c4'
AFTER = '6c12bfd64ca9294e4209c370b258857ee1ff2c9d'
RUNS = {'8bb-01':(2036,151), '8bb-02':(2039,154), '8bb-03':(2042,158),
        '8bd-01':(2045,161), '8bd-02':(2048,164)}
PINS = {'8bb-02': ('af71449d9a6bd0bf','1d69ae0b7c2b6d0c','a751c474070a38df','e8d9df5c663553a1'),
        '8bd-01': ('600a80c8e0a10d23','894e190ce3754741','b9cf4ea81ba7a5bd','942782eee9d26e94')}
version = lru_cache(None)(digest)


def preparation(run):
    folder = ROOT/(run[:3]+'-prep')
    def read(tag):
        return json.loads((folder/f'main-{tag}.json').read_text())
    prior, = read('initial')
    check(min(prior[:2])>0 and prior[2:]==[0,1,1,0,0,57,117,99,0,6,5,5,5,16,15,0],'preimage')
    for tag in ['preimage','unchanged','returned']:
        check(read(tag)==[prior,[0,0]],'restoration')
    wanted = prior.copy()
    wanted[14:17] = [60,16,70]
    check(read('vitalsCheck')==[wanted,[0,0]],'vitals')
    skill = read('prepared')[1]
    check(len(skill)==6 and skill[:5]==[prior[0],0,12,1,15] and skill[5]>0,'temporary row')
    check(read('prepared')==[wanted,skill,[1,1]],'preparation')
    stopped = wanted.copy()
    stopped[15:17] = [18,14 if run=='8bb-02' else 20]
    check(read('stop')==[stopped,skill,[1,1]] and read('afterSkill')==[stopped,[0,0]],'removal')
    for tag in ['vitals','heal','undoHeal','undoVitals']:
        intent = json.loads((folder/(tag+'-intent')).read_text())
        check(intent['prior']==prior and intent['target']==wanted and intent['only_skill']==skill[:5]
              and read(tag+'Write')==[[88,1]],'single row')
    check(json.loads((folder/'cast-intent').read_text())==dict(epoch=RUNS[run][1],run=run),'intent')
    return prior


def temporary(base, state, hp, mp):
    expected = deepcopy(persistent(base))
    expected['skills'] = [dict(skill=12,level=1,allocated_sp=15)]
    player = expected['player']
    player.update(hp=hp,max_hp=18)
    player['stats'][4] = 60
    player['stats'][10:14] = [hp,mp,18,70]
    check(persistent(state)==expected,'temporary save')


def page(run, rows, seat, epoch):
    seq = [r for r in rows if r['seat']==seat]
    fixed = run.startswith('8bd')
    owner = seat=='E' and run in PINS
    trial = run in PINS or run=='8bb-01'
    start = one(seq,'start')
    for folder,files in [('web',['area-heal-ui.js','live-connection.js','remote-presence.js',
                                 'area-heal-presentation.js','world-player.js']),
                         ('gateway',['area_heal_session.py','area_heal_codec.py','standalone.py'])]:
        for f in files:
            check(start[folder][f]==version(AFTER if fixed else BEFORE,folder+'/'+f),'served code')
    paths = SESSION.copy()
    if owner:
        paths.insert(2,CAST)
    check([r['path'] for r in matching(seq,'request')]==paths,'unexpected write')
    check([(r['path'],r['status']) for r in matching(seq,'response')]==[(p,200) for p in paths],'responses')
    check(not any(r['kind'] in ('denied','pageerror','requestfailed') for r in seq),'page')
    edges = [r for r in seq if 'ready_edge' in r]
    flags = ([True,True,False] if fixed else [True,False,True,True,False]) if owner else [True,False]
    check([(r['epoch'],r['ready_edge']) for r in edges]==[(epoch,b) for b in flags],'session edges')
    if owner:
        intent = one(seq,'intent',operation='cast',epoch=epoch)
        check(one(seq,'audit',tag='cancel')['mono']<one(seq,'binding')['mono']<
              one(seq,'request',path=CAST)['mono']<=intent['mono']<one(seq,'response',path=CAST)['mono']
              <one(seq,'audit',tag='done')['mono']<edges[-2]['mono']<one(seq,'audit',tag='refresh')['mono'],
              'cancel, submit, reload')
        if not fixed:
            check(intent['mono']<edges[1]['mono']<edges[2]['mono']<one(seq,'audit',tag='done')['mono'],
                  'original stream loss')
    one(seq,'released',epoch=epoch+1)
    one(seq,'audit',tag='off',epoch=epoch+1,pending=False,connections=0)
    off = snapshot(f'{run}/{seat}-off')
    check(off['phase']=='offline' and not off['pending'] and off['epoch']==epoch+1,'exit')
    baseline = '8bb-03/'+seat+'-final' if fixed else ('8az-02/A-final' if seat=='A' else '7ak-01/E-final')
    base = snapshot(baseline)
    tags = ['initial'] if trial else ['final']
    if trial and seat=='E':
        tags.append('cancel')
    if run=='8bb-01':
        tags.append('stopped')
    if run in PINS:
        tags.extend(['done','refresh'])
    for tag in tags:
        s = snapshot(f'{run}/{seat}-{tag}')
        check(s['epoch']==epoch and not s['world']['pickup_pending'],'snapshot')
        after = tag in ('done','refresh')
        if trial and seat=='E':
            mp = {'done':4 if fixed else 2,'refresh':16 if fixed else 8}.get(tag,70)
            temporary(base,s,17 if fixed and not after else 18,mp)
        else:
            compare(seat,base,s)
        counts = s['packet_counts']
        check([counts.get('zone:'+k,0) for k in ('send:152','receive:149','receive:153','receive:154')]
              ==[int(owner and after),int(after),0,0],'skill traffic')


def history(seat, epoch):
    directory = RUNTIME if seat=='A' else RUNTIME/'client-7-10/outside/runtime'
    offset = {2039:3153214569,2045:3164290667,154:288239923,161:298669888}[epoch]
    with (directory/'standalone-events.ndjson').open('rb') as f:
        f.seek(offset)
        for row in map(json.loads,f):
            if row['epoch']!=epoch:
                break
            yield dict(row,kind=row['type'])


def sample(row, seat, fixed):
    local,remote = [],[]
    if seat=='A':
        remote.append(dict(ticks=list(range(52)),poses=list(range(20)),effects=0))
    elif fixed:
        local.append(dict(ticks=[0,*range(4,59)],poses=[0,*range(2,20)],effects=2))
    check(row['sample']==dict(local=local,remote=remote) and row['log']==len(remote)
          and row['seen']==len(local) and row['current']==0,'presentation')


def receipt(events, actor, fixed):
    ops = matching(events,'skill_operation')
    target = dict(kind=3,id=actor,generation=0,resource=0)
    last = ops[-1]['operation']
    for i,row in enumerate(ops):
        op = row['operation']
        check(op['request_id']==last['request_id'] and op['kind']=='area_heal' and op['target']==target and
              op['skill']==12 and op['level']==1 and op['expected']==dict(mp=70,cost=70) and
              op['mp_observed']==(i>=3) and op['area_observed']==(i==4) and
              op['status']==('confirmed' if i==4 else 'pending'),'operation')
    check(len(ops)==5 and last['raw_result']==1 and last['results']==[
        dict(kind=3,id=actor,raw_result=1,value=81,target=target,hp_observed=True)],'single result')
    vitals = matching(events,'vitals')
    pre = [(10,17),(10,18)] if fixed else []
    check([(r['index'],r['value']) for r in vitals]==pre+[(10,18)]+
          [(11,v) for v in range(0,21 if fixed else 15,2)],'vitals')
    hp,mp,regen = vitals[len(pre):len(pre)+3]
    check(ops[1]['id']<hp['id']<ops[2]['id']<mp['id']<ops[3]['id']<ops[4]['id']<regen['id'],
          'partial and final order')


def pair(run, rows):
    fixed = run=='8bd-01'
    states = {s:snapshot(f'{run}/{s}-done') for s in 'AE'}
    intent = one(rows,'intent')['mono']
    for seat,epoch in zip('AE',RUNS[run]):
        seq = [r for r in rows if r['seat']==seat]
        before,after = matching(seq,'area_samples')
        check(before['mono']<one(seq,'binding')['mono']<intent<after['mono'] and
              before['sample']==dict(local=[],remote=[]) and not any(before[k] for k in ('log','seen','current')),
              'no preview effects')
        sample(after,seat,fixed)
        s = states[seat]
        other = states['E' if seat=='A' else 'A']['world']['player']
        key = '3:'+str(other['entity_id'])
        entity = s['world']['entities'][key]
        generation = entity['entry_generation']
        one(seq,'binding',epoch=epoch,entry=s['entry_generation'],peer=generation)
        events = list(history(seat,epoch))
        last = one(events,'skill_area_broadcast')['id'] if seat=='A' else matching(events,'skill_operation')[-1]['id']
        check(entity['name']==other['name'] and entity['cell']==other['cell']==[117,99] and
              {r['entity']['entry_generation'] for r in matching(events,'entity') if r['entity']['key']==key and r['id']<last}
              =={generation} and not any(r['id']<=last for r in matching(events,'entity_removed',key=key)),'mutual first sight')
        if seat=='A':
            msg = one(events,'skill_area_broadcast',skill=12,level=1,raw_result=1)
            expected = remote_skill_observation(s['world'],{key:generation},msg)
            check(not matching(events,'skill_operation') and expected and
                  all(msg[k]==v for k,v in expected.items()) and msg['source']==msg['target']==key,'observer')
        else:
            check(not matching(events,'skill_area_broadcast'),'owner broadcast')
            receipt(events,s['world']['player']['entity_id'],fixed)
    for name,pin in zip(['initial','preview','observed','result'],PINS[run],strict=True):
        check(sha256((ROOT/f'multi-{run}/{name}.png').read_bytes()).hexdigest().startswith(pin),'capture')


def negatives(rows):
    def reject(fn, *args):
        try:
            fn(*args)
        except Mismatch:
            return
        check(False,'altered evidence accepted')

    seq = [r for r in rows if r['seat']=='E']
    duplicate = seq+[one(seq,'request',path=CAST)]
    reject(page,'8bd-01',duplicate,'E',161)
    reject(page,'8bd-01',seq+[dict(kind='sample',seat='E',ready_edge=False,epoch=161)],'E',161)
    for seat in 'AE':
        samples = matching([r for r in rows if r['seat']==seat],'area_samples')
        reject(sample,samples[0],seat,True)
        altered = deepcopy(samples[-1])
        instances = altered['sample']['remote' if seat=='A' else 'local']
        instances.append(instances[0])
        reject(sample,altered,seat,True)
    s = snapshot('8bd-01/E-done')
    actor = s['world']['player']['entity_id']
    ops = list(history('E',161))
    for key,value in [('mp_observed',False),('status','pending'),('results',[])]:
        edited = deepcopy(matching(ops,'skill_operation')+matching(ops,'vitals'))
        matching(edited,'skill_operation')[-1]['operation'][key] = value
        reject(receipt,edited,actor,True)
    s['world']['player']['gold'] += 1
    reject(temporary,snapshot('8bb-03/E-final'),s,18,4)


def audit():
    check(preparation('8bb-02')==preparation('8bd-01'),'same preimage')
    for run,epochs in RUNS.items():
        with (ROOT/f'multi-{run}/timeline.ndjson').open() as f:
            rows = list(map(json.loads,f))
        for seat,epoch in zip('AE',epochs):
            page(run,rows,seat,epoch)
        if run in PINS:
            pair(run,rows)
        if run=='8bd-01':
            negatives(rows)
    print('8BB/8BD verified: one cast per build. Observer 1/1, owner 0/1. Saves restored. Ten negatives rejected.')


if __name__=='__main__':
    try:
        check(sys.argv[1:] in ([],['--runtime']),'arguments')
        audit()
        if sys.argv[1:]:
            from review_trade_history import TAILS
            from review_tree_survey import review
            review(True,tails=dict(TAILS,A=2050,D=259,E=166))
    except Mismatch as exc:
        sys.exit(f'Area pair mismatch: {exc}')
    except (OSError, KeyError, ValueError, IndexError, TypeError, subprocess.SubprocessError):
        sys.exit('Missing or inconsistent local area evidence')
