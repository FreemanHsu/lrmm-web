"""Read-only verifier. A short rehearsal can never satisfy candidate acceptance."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from server.acceptance.v010.play.timing import replay, rows


def read(folder,name):
    return json.loads((folder/(name+'.json')).read_text())


def verify(folder):
    assert __debug__
    meta = read(folder,'run')
    candidate = meta['origin']=='http://[::1]:18974'
    assert candidate or meta['origin']=='http://[::1]:18972'
    before, after = read(folder,'initial'), read(folder,'final')
    result = read(folder,'result')
    duration = read(folder,'duration')
    active = replay(folder)
    assert active == result['active'] and result['candidate']==candidate
    assert result['completed'] and active >= (14400 if candidate else meta['seconds'])
    assert result['cid']==before['cid']==after['cid']==duration['cid']
    assert result['epoch']==before['epoch']==after['epoch']
    assert after['version']>=before['version'] and after['xp']>=before['xp']
    network = list(rows(folder/'network.jsonl'))
    def count(path,status):
        return sum(r['path']==path and r['status']==status for r in network)
    assert count('/api/login',200)==count('/api/characters/select',202)==count('/api/logout',200)==1
    assert count('/api/events',200)>=1
    runs = [folder]
    prev = meta
    while prev['prior']:
        old = folder.parent/prev['prior']
        assert old.parent == folder.parent and old.resolve()==old
        assert old.name.startswith('play-') and old not in runs
        runs.append(old)
        prev = read(old,'run')
        prior = read(old,'initial')
        assert prev['installation']==meta['installation'] and prev['origin']==meta['origin']
        assert prior['cid']==before['cid'] and prior['epoch'] < before['epoch']
        before = prior
    assert before['level']==1 and before['xp']==before['gp']==before['version']==0
    assert not before['grants'] and not before['pets'] and not before['bag']
    levels, quests, kills = [], {}, 0
    for run in reversed(runs):
        for event in rows(run/'events.jsonl'):
            if event['event']=='kill':
                assert event['reward']>0 and event['coins']>=0
                kills += 1
            if event['event']=='quest':
                n, step = event['quest'], event['state']
                assert quests.get(n,0)+1 == step
                quests[n] = step
                if n in (201,202) and step==2:
                    assert event['crystals_before']-event['crystals_after']=={201:3,202:5}[n]
                    assert event['reward']>0
        for row in rows(run/'levels.jsonl'):
            assert row['logins']==1
            if levels:
                assert levels[-1] <= row['level']
            levels.append(row['level'])
    assert levels[0]==1 and levels[-1]==after['level']==result['level']
    if candidate:
        assert after['level']>=50 and kills > 0
        assert sum(r['place']=='team' for r in after['pets'])==3
        for n in (1,2,401,138,139,201,202):
            assert quests[n]==2 and after['quests'][str(n)]==2 and after['grants']['quest:'+str(n)]
    return dict(candidate=candidate, runs=len(runs), current_login_active=active,
                level=after['level'], quests=quests, kills=kills,
                streams_this_login=count('/api/events',200))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions are required')
    print(json.dumps(verify(Path(sys.argv[1]).resolve()),sort_keys=True))
