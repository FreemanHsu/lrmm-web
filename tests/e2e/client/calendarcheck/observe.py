"""Read finished private browser runs. Never contact the service or extend the timer."""
import argparse
from collections import Counter
from hashlib import sha256
from datetime import datetime, time, timedelta
import json
import math
import os
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from .. import lab
from ..progression import verify as progression
from server.acceptance.v010.play.timing import credit
from server.acceptance.v010.web_audit import web_audit
from .rules import EXPECTED, book

ZONE = ZoneInfo('Asia/Shanghai')
OUTPUT = lab.ROOT/'var/client11'
CHAPTER = [401,402,404,405,405,406,501,502,502,503,505,506,506,507,509,510]


def local(t):
    assert math.isfinite(t)
    return datetime.fromtimestamp(t,ZONE)


def lines(folder,name):
    with lab.owned(folder/(name+'.jsonl'),private=True).open() as stream:
        return [json.loads(line) for line in stream]


def boundaries(start,end,samples,network,actor):
    assert start<end
    midnight = datetime.combine(local(start).date()+timedelta(days=1),time.min,ZONE)
    result = []
    while midnight.timestamp()<=end:
        cut = midnight.timestamp()
        left = [r for r in samples if r['wall']<cut]
        right = [r for r in samples if r['wall']>=cut]
        item = dict(date=midnight.date().isoformat(),continuous_ready=False,active_bracket=False,
                    action_bracket=False)
        if left and right:
            a,b = left[-1],right[0]
            item['continuous_ready'] = bool(a['sample'] and b['sample'] and
                a['sample'][0]==b['sample'][0]==actor and a['doc']==b['doc'] and a['loss']==b['loss']
                and 0<b['wall']-a['wall']<=2 and 0<b['t']-a['t']<=2 and 0<b['at']-a['at']<=2000)
            item['gap_seconds'] = round(b['wall']-a['wall'],3)
            # Intervals entirely on either side, never double-count a straddling interval.
            def active(rows):
                return any(abs(a['wall']-cut)<=60 and abs(b['wall']-cut)<=60 and
                           b['credit']>0 and credit(a,b)>0 for a,b in zip(rows,rows[1:]))
            item['active_bracket'] = active(left) and active(right)
        times = [r['wall'] for r in network if r['player']=='primary' and r['path'] in ('game','move')
                 and r['event']=='response' and r['status']==200]
        item['action_bracket'] = any(cut-60<=t<cut for t in times) and any(cut<=t<=cut+60 for t in times)
        item['observed'] = all(item[k] for k in ('continuous_ready','active_bracket','action_bracket'))
        result.append(item)
        midnight+=timedelta(days=1)
    return result


def costs(q,state,rows):
    expected = dict(q['materials'][state-1])
    actual = {}
    for kind,before,after in rows:
        assert kind not in actual and type(before) is type(after) is int and min(before,after)>=0
        need = expected.get(kind,0)
        reward = int(state==2 and q['item']==kind)
        assert before>=need and before-after==(need if q['consume'][state-1] else 0)-reward
        actual[kind] = [before,after]
    assert expected.keys()<=actual.keys()
    return [[k,*actual[k]] for k in actual]


def missions(events,network,player,quests,chapter=False):
    turns = [e for e in events if e['event']=='quest']
    calls = [r for r in network if r['path']=='game' and r['player']==player and
             r.get('action') in ('quest_start','quest_finish')]
    retries = sum(e['event']=='stale' and e['control']=='quest-submit' for e in events)
    assert len(calls)==2*(len(turns)+retries) and turns
    successful = []
    ids = set()
    pending = None
    for req,res in zip(calls[::2],calls[1::2],strict=True):
        assert req['request_id']==res['request_id'] and req['request_id'] not in ids
        ids.add(req['request_id'])
        assert req['event']=='request' and res['event']=='response' and req['wall']<=res['wall']
        assert req['epoch']==res['epoch']==calls[0]['epoch'] and req['action']==res['action']
        assert pending is None or pending==req['action']
        if res['status']==409:
            pending=req['action']
        else:
            assert res['status']==200
            successful.extend([req,res])
            pending=None
    assert pending is None and len(successful)==2*len(turns)
    calls=successful
    materials = {}
    for e in events:
        if e['event']=='material':
            key = e['quest'],e['state']
            assert key not in materials
            materials[key] = e
    result = []
    starts,paid = {},Counter()
    for t,req,reply in zip(turns,calls[::2],calls[1::2],strict=True):
        n,state = t['quest'],t['state']
        q = quests[n]
        assert state in (1,2)
        assert req['action']==reply['action']==('quest_start' if state==1 else 'quest_finish')
        assert t['reward']==(0 if state==1 else q['xp'])
        if state==1:
            assert n not in starts and (not paid[n] or q['repeat'])
            starts[n] = local(reply['wall']).date()
        else:
            assert n in starts
            paid[n]+=1
        start_day = starts[n]
        day = local(req['wall']).date()
        if state==2:
            del starts[n]
        row = dict(quest=n,state=state,paid=paid[n],xp=t['reward'],request_date=day.isoformat(),
                   response_date=local(reply['wall']).date().isoformat(),
                   held_across_date=state==2 and day>start_day)
        if chapter:
            assert t['version']==req['asset_version']+1 and t['zone']==q['map'] and t['round']==paid[n]
            assert t['title']==(q['title_reward'] if state==2 else '')
            observed = t['costs']
        else:
            material = materials.pop((n,state),None)
            observed = None
            if material:
                assert material['request_sha256']==sha256(req['request_id'].encode()).hexdigest()
                assert material['version']==req['asset_version']+1
                observed = material['costs']
                from .capture import ITEMS
                assert tuple(v[0] for v in observed)==ITEMS[n]
            if n in (201,202) and state==2:
                red = [8624,t['crystals_before'],t['crystals_after']]
                if observed is not None:
                    assert red in observed
                else:
                    observed = [red]
        if observed is not None:
            row['costs'] = costs(q,state,observed)
        elif q['materials'][state-1]:
            row['missing_counts'] = q['materials'][state-1]
        result.append(row)
    assert not materials
    return result


def chapter_sessions(network):
    transitions = []
    for i,r in enumerate(network):
        if r['path'] in ('login','characters/select','logout'):
            transitions.append((i,r))
    assert [(r['path'],r['event'],r['status']) for _,r in transitions]==[
        (path,event,status if event=='response' else None)
        for path,status in (('login',200),('characters/select',202),('logout',200))
        for event in ('request','response')]*2
    epochs=[]
    for offset in (0,6):
        select,selected,leave,released = [r for i,r in transitions[offset+2:offset+6]]
        assert select['request_id']==selected['request_id']!=leave['request_id']==released['request_id']
        assert select['epoch']==selected['epoch']==leave['epoch']==released['epoch']
        epochs.append(select['epoch'])
    assert epochs[1]==epochs[0]+1
    for i,r in enumerate(network):
        if r['path']=='game':
            assert transitions[3][0]<i<transitions[4][0] and r['epoch']==epochs[0]


def check_chapter(folder,run,events,network,quests):
    report = progression.read(folder,'report')
    assert all(report[k]==v for k,v in run.items())
    assert run['mode']=='chapter' and run['synthetic_levels'] is True and run['net_time_credit']==0
    assert report['logins']==2 and {r['player'] for r in network}=={'B'}
    chapter_sessions(network)
    assert not any(r['event']=='failed' and r['path'] in ('move','game','logout','characters/select') for r in network)
    sample, = report['samples']
    assert sample['quests']==CHAPTER and sample['paid']=={str(n):v for n,v in Counter(CHAPTER).items()}
    assert sample['title']==quests[510]['title_reward']
    persisted = sample['relogin']
    assert persisted['format']=='v010-web-1' and persisted['fields']==len(web_audit.FIELDS)
    assert re.fullmatch('[0-9a-f]{64}',persisted['digest'])
    rows = missions(events,network,'B',quests,True)
    assert [(r['quest'],r['state']) for r in rows]==[(n,s) for n in CHAPTER for s in (1,2)]
    # Each counter increase must be inside its own round, not merely present in the log.
    counter,paid = Counter(),Counter()
    current = None
    for e in events:
        if e['event']=='objective':
            n=e['quest']
            q=quests[n]
            assert current==n and e['round']==paid[n]+1 and e['kind']==(q['kill'] or q['boss'])
            assert e['previous']==counter[n] and e['total']==counter[n]+1
            counter[n]+=1
        if e['event']=='quest':
            n=e['quest']
            if e['state']==1:
                assert current is None
                current=n
            else:
                assert current==n
                current=None
                paid[n]+=1
                assert counter[n]==paid[n]*(quests[n]['kills'] or int(bool(quests[n]['boss'])))
    assert current is None and paid==Counter(CHAPTER)
    return dict(kind='prelevelled-browser',turns=rows,relogin='driver-reported-projection',
                rounds={n:paid[n] for n in paid if quests[n]['repeat']},boundaries=[])


def observe(folder):
    if not __debug__ or Path.cwd()!=lab.ROOT:
        raise SystemExit('run from checkout with assertions')
    assert folder.parent==OUTPUT and re.fullmatch(r'(progression|bands-chapter)-[a-z0-9_]{8}',folder.name)
    lab.owned(folder,directory=True,private=True)
    assert not os.path.lexists(folder/'STOP') and not os.path.lexists(folder/'stopped.json')
    chapter = folder.name.startswith('bands-')
    run = progression.read(folder,'run')
    instance = Path(run['installation'])
    assert instance.parent==lab.LAB and lab.PINS[instance.name]==run['package']
    assert run['binary']==lab.binary_for(run['package']) and run['origin']==lab.BASE
    assert run['schema']==15 and run['catalog']==lab.CONTENT and run['chrome']
    assert re.fullmatch(r'rc[1-9][0-9]*(?:high)?' if chapter else r'(?:rc|restore)[1-9][0-9]*',instance.name)
    if chapter:
        progression.read(folder,'report')
    else:
        actor=progression.verify(folder)
        assert actor['mode'] in ('lv50','restored') and actor['logins']==1
        assert instance.name.startswith('restore')==(actor['mode']=='restored')
    files = ['run.json','network.jsonl','events.jsonl','report.json' if chapter else 'seal.json']
    def hashes():
        return {k:lab.digest(lab.owned(folder/k,private=True)) for k in files}
    pins = hashes()
    quests = book()
    events,network = lines(folder,'events'),lines(folder,'network')
    assert all(a['wall']<=b['wall'] for a,b in zip(network,network[1:]))
    if chapter:
        report = check_chapter(folder,run,events,network,quests)
    else:
        duration = progression.read(folder,'duration')
        start,end = duration['start_epoch_seconds'],duration['end_epoch_seconds']
        assert abs((end-start)-duration['wall'])<2
        samples = lines(folder,'activity')
        cuts = boundaries(start,end,samples,network,actor['cid'])
        turns = missions(events,network,'primary',quests)
        if 'material_capture' in run:
            assert run['material_capture']==lab.digest(Path(__file__).with_name('capture.py'))
            assert sum(e['event']=='material' for e in events)==len(turns)
        assert progression.evidence(folder)==progression.read(folder,'seal')
        report = dict(kind=actor['mode']+'-browser',start=local(start).isoformat(),end=local(end).isoformat(),
                      boundaries=cuts,turns=turns)
    assert pins==hashes()
    observed = {(r['quest'],r['state'],k) for r in report['turns'] for k,_,_ in r.get('costs',[])}
    return dict(report,zone=ZONE.key,package=run['package'],inputs=pins,extra_time_credit=0,
                missing_A4_counts=sorted(EXPECTED.keys()-observed),
                natural_midnights=sum(r['observed'] for r in report['boundaries']),
                held_over_midnight=[r['quest'] for r in report['turns'] if r['held_across_date']])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    try:
        print(json.dumps(observe(args.folder),indent=2,ensure_ascii=False))
    except Exception as error:
        raise SystemExit(type(error).__name__) from None
