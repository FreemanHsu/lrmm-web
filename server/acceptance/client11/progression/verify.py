"""Offline verification for one login. No parent activity or prior durations are read."""
from collections import Counter
import json
from pathlib import Path
import sys

from server.acceptance.client11.lab import BASE, binary_for, CONTENT, PINS
from server.acceptance.v010.play.timing import replay, rows

MODES = {'seed':0, 'restored':0, 'lv50':0, 'sample1':1, 'sample2':2, 'sample3':3}


def read(folder, name):
    return json.loads((folder/(name+'.json')).read_bytes())


def seed_assets(x):
    assert x['hero']['template'] == '0' and x['hero']['map'] == '057'
    assert x['hero']['gold'] == '1000' and x['bound'] == 1000 and x['version'] == 2
    assert x['grants'] == {'gold':True, 'supplies':True}
    assert sorted((r['kind'], r['qty'], r.get('bound')) for r in x['bag']) == [
        (431, 1, True), (8344, 10, True), (8345, 10, True)]
    assert x['hero']['level'] == 1 and x['hero']['experience'] == '0'


def threshold(mode, level, active, quests, team):
    if mode == 'restored':
        return active >= 7200 and all(quests.get(n) == 2 for n in (1, 401))
    if mode == 'lv50':
        return level >= 50 and team == 3 and all(quests.get(n) == 2 for n in (1, 2, 401, 138, 139, 201, 202))
    assert mode in ('sample1', 'sample2', 'sample3')
    return level >= 3 and all(quests.get(n) == 2 for n in (1, 401))


def session(network, player, epoch, timed):
    own = [r for r in network if r['player']==player]
    assert {r['epoch'] for r in own if r.get('epoch') is not None} == {epoch}
    for path, status in [('login',200), ('characters/select',202), ('logout',200)]:
        assert [r['status'] for r in own if r['path']==path and r['event']=='response'] == [status]
        assert len([r for r in own if r['path']==path and r['event']=='request']) == 1
    assert not [r for r in own if r['event']=='failed' and r['path'] in ('game','move','login','logout','party')]
    streams = [r for r in own if r['event']=='response' and r['path']=='events' and r['status']==200]
    assert len(streams) >= (3 if timed else 1)
    return len(streams)


def verify(folder):
    if not __debug__:
        raise SystemExit('assertions required')
    meta = read(folder, 'run')
    mode = meta['mode']
    assert meta['origin']==BASE and meta['package']==PINS[Path(meta['installation']).name]
    assert meta['binary']==binary_for(meta['package']) and meta['catalog']==CONTENT and meta['schema']==15
    assert read(folder,'confirmed')['system_id']==meta['system_id']
    start, finish = read(folder,'initial'), read(folder,'final')
    epoch = start['epoch']
    initial, end = start['assets'], finish['assets']
    hero = end['hero']
    assert finish['epoch']==epoch and hero['template']==str(MODES[mode])
    assert hero['id']==initial['hero']['id'] and hero['name']==initial['hero']['name']
    network = list(rows(folder/'network.jsonl'))
    streams = session(network, 'primary', epoch, mode!='seed')
    result = dict(mode=mode, cid=hero['id'], epoch=epoch, streams=streams, logins=1,
                  version=end['version'], gp=int(hero['gold']), level=hero['level'])
    if mode != 'restored':
        assert initial['version']==0 and initial['hero']['level']==1 and not initial['bag']
        assert initial['hero']['gold']==initial['hero']['experience']=='0'
        assert not initial['grants'] and not initial['pets'] and not initial['quests']
    if mode == 'seed':
        seed_assets(end)
        return result
    if mode == 'restored':
        seed_assets(initial)
        restore = read(folder, 'restore')
        assert restore['saved']==initial and restore['epoch'] < epoch
        assert restore['source_system_id'] != meta['system_id'] == restore['system_id']
        team = read(folder, 'party')
        assert team['leader']==hero['id']!=team['guest'] and team['disbanded']
        session(network, 'guest', team['guest_epoch'], False)
    active = replay(folder)
    d = read(folder, 'duration')
    assert d['cid']==hero['id']
    connection = read(folder, 'connection')
    assert connection['epoch']==epoch and connection['login_count']==1
    assert connection['refresh'] and connection['reconnect']
    assert connection['ended']<=d['start_epoch_seconds']
    levels = list(rows(folder/'levels.jsonl'))
    assert [r['level'] for r in levels]==list(range(1, hero['level']+1))
    assert all(r['logins']==1 for r in levels)
    credits, clicks = [0], 0
    for sample in rows(folder/'activity.jsonl'):
        credits.append(sample['active'])
        if sample['sample']:
            clicks = sample['sample'][6]
    waits = read(folder, 'waits')
    assert 0 <= waits['preselect_seconds'] <= d['wall'] and clicks > 0
    assert all(r['active']==credits[r['samples']] for r in levels)
    quests, maps, actions = {}, Counter(), Counter()
    xp = kills = pickups = pet_growth = 0
    for r in rows(folder/'events.jsonl'):
        if r['event']=='command' and not r['code']:
            actions[r['control']] += 1
        if r['event'] not in ('kill','quest'):
            continue
        xp += r['reward']
        assert xp == r['xp']
        if r['event']=='kill':
            kills += 1
            maps[r['zone']] += 1
            assert r['gp']-r['prior_gp']==r['coins']
            pickups += sum(r['received'].values())
            pet_growth += r.get('pet_xp',0)
        else:
            q = r['quest']
            assert r['state']==quests.get(q,0)+1
            quests[q] = r['state']
            if q in (201,202) and r['state']==2:
                assert r['crystals_before']-r['crystals_after']=={201:3,202:5}[q]
    assert xp == int(hero['experience']) and pickups > 0 and maps['003']
    assert all(end['quests'][str(q)]==v for q,v in quests.items())
    assert actions['pet-team'] and actions['buy-submit']
    team = sum(x['place']=='team' and x['hp']>0 for x in end['pets'])
    assert threshold(mode, hero['level'], active, quests, team)
    if mode=='restored':
        assert pet_growth > 0 or any(p['xp']>0 for p in end['pets'])
        assert not actions['grant-gold'] and not actions['grant-supplies']
    return dict(result, active=active, wall=d['wall'], excluded=d['excluded'],
                by_action=d['by_action'], waits=waits, sampled_clicks=clicks, kills=kills, pickups=pickups, team=team,
                by_map=maps, quests=quests, actions=actions, xp=xp, observed_pet_xp=pet_growth)


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])), ensure_ascii=False))
