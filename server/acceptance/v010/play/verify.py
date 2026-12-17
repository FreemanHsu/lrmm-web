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
    if not __debug__:
        raise RuntimeError('Assertions are required')
    meta = read(folder,'run')
    candidate = meta['origin']=='http://[::1]:18974'
    if candidate:
        assert all(len(meta[k])==64 for k in ['package','catalog','binary'])
        assert read(folder,'confirmed')=={k:meta[k] for k in ('package','catalog','binary','installation','origin')}
    assert candidate or meta['origin']=='http://[::1]:18972'
    before, after = read(folder,'initial'), read(folder,'final')
    result = read(folder,'result')
    duration = read(folder,'duration')
    active = replay(folder)
    assert active == result['active'] and result['candidate']==candidate
    assert meta['seconds'] is None if candidate else meta['seconds'] > 0
    assert bool(meta['prior']) == result['resumed']
    assert before['role_sha256']==after['role_sha256'] and after['version']==result['version']
    assert result['completed'] and active >= (14400 if candidate else meta['seconds'])
    assert result['cid']==before['cid']==after['cid']==duration['cid']
    assert result['epoch']==before['epoch']==after['epoch']
    assert after['version']>=before['version'] and after['xp']>=before['xp']
    network = list(rows(folder/'network.jsonl'))
    def count(path,status):
        return sum(r['path']==path and r['status']==status for r in network)
    assert count('/api/login',200)==count('/api/characters/select',202)==count('/api/logout',200)==1
    assert count('/api/events',200)>=2
    reconnect=read(folder,'reconnect')
    assert reconnect['version']==after['version'] and reconnect['epoch']==after['epoch']
    assert reconnect['streams']>=1 and reconnect['logins']==1
    assert reconnect['end']>reconnect['start']>=duration['end_epoch_seconds']
    runs = [folder]
    prev = meta
    while prev['prior']:
        old = folder.parent/prev['prior']
        assert old.parent == folder.parent and old.resolve()==old
        assert old.name.startswith('play-') and old not in runs
        runs.append(old)
        prev = read(old,'run')
        prior = read(old,'initial')
        if candidate:
            assert all(prev[k]==meta[k] for k in ['package','catalog','binary'])
        assert prev['installation']==meta['installation'] and prev['origin']==meta['origin']
        assert prior['cid']==before['cid'] and prior['epoch'] < before['epoch']
        prior_end = read(old,'final') if (old/'final.json').is_file() else prior
        assert prior['epoch']==prior_end['epoch'] and prior['cid']==prior_end['cid']
        if 'role_sha256' in prior_end:
            assert prior_end['role_sha256']==after['role_sha256']
        assert prior['xp']<=prior_end['xp']<=before['xp']
        assert prior['version']<=prior_end['version']<=before['version']
        if prior_end['version']==before['version']:
            for k in ('quests','bag','gear','pets','points','gp','xp','grants'):
                assert prior_end[k]==before[k],k
        before = prior
    assert before['level']==1 and before['xp']==before['gp']==before['version']==0
    assert not before['grants'] and not before['pets'] and not before['bag']
    levels, quests, kills = [], {}, 0
    for run in reversed(runs):
        for event in rows(run/'events.jsonl'):
            if event['event']=='kill':
                assert event['reward']>0
                if 'prior_gp' in event:
                    assert event['gp']-event['prior_gp']==event['coins']
                if event['coins']<0 or 'gross_gp' in event:
                    fee = event['revive_fee']
                    assert event['gross_gp']>=0 and event['gross_gp']-fee==event['coins']
                    assert event['pet_xp']>=0 and fee>=0
                    if fee:
                        assert event['zone']!='057' and event['settled_zone']=='057'
                        assert fee==min(30,(event['gp']+fee)//2)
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
    assert result['kills']==sum(e['event']=='kill' for e in rows(folder/'events.jsonl'))
    assert levels[0]==1 and levels[-1]==after['level']==result['level']
    if candidate:
        assert after['level']>=50 and kills > 0
        assert sum(r['place']=='team' and r['hp']>0 for r in after['pets'])==3
        for n in (1,2,401,138,139,201,202):
            assert quests[n]==2 and after['quests'][str(n)]==2 and after['grants']['quest:'+str(n)]
    return dict(candidate=candidate, runs=len(runs), current_login_active=active,
                level=after['level'], quests=quests, kills=kills,
                streams_this_login=count('/api/events',200))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions are required')
    print(json.dumps(verify(Path(sys.argv[1]).resolve()),sort_keys=True))
