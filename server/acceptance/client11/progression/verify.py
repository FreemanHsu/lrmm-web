"""Offline verification for one login. No parent activity or prior durations are read."""
from collections import Counter
import json
import os
import re
from pathlib import Path
import sys

from server.acceptance.client11.lab import BASE, binary_for, CONTENT, PINS, LAB, ROOT, owned, digest
from server.acceptance.v010.play.timing import replay, rows
from server.acceptance.v010.web_audit.web_audit import curve
from server.acceptance.client11.extension.evidence import revision
from .proof import activity, evidence, fresh_hero, logout_id, read, saved_record, timeline

MODES = {'seed':0, 'restored':0, 'lv50':0, 'sample1':1, 'sample2':2, 'sample3':3}


def seed_assets(x):
    assert x['hero']['template'] == '0' and x['hero']['map'] == '057'
    assert x['hero']['gold'] == '1000' and x['bound'] == 1000 and x['version'] == 2
    assert x['grants'] == {'gold':True, 'supplies':True}
    assert sorted((r['kind'], r['qty'], r.get('bound')) for r in x['bag']) == [
        (431, 1, True), (8344, 10, True), (8345, 10, True)]
    assert x['hero']['level'] == 1 and x['hero']['experience'] == '0'


def threshold(mode, level, active, quests, team):
    if mode == 'restored':
        return active >= 7200 and team>=1 and all(quests.get(n) == 2 for n in (1, 401))
    if mode == 'lv50':
        return level >= 50 and team == 3 and all(quests.get(n) == 2 for n in (1, 2, 401, 138, 139, 201, 202))
    assert mode in ('sample1', 'sample2', 'sample3')
    return level >= 3 and team>=1 and all(quests.get(n) == 2 for n in (1, 401))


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


def compute(folder):
    if not __debug__:
        raise SystemExit('assertions required')
    meta = read(folder, 'run')
    mode = meta['mode']
    assert Path(meta['installation']).parent==LAB
    assert meta['rules_digest']==revision(meta['rules_version'],CONTENT)['digest']
    assert meta['origin']==BASE and meta['package']==PINS[Path(meta['installation']).name]
    assert meta['binary']==binary_for(meta['package']) and meta['catalog']==CONTENT and meta['schema']==15
    assert read(folder,'confirmed')=={k:meta[k] for k in
        ('system_id','package','catalog','binary','schema','installation','origin')}
    start, finish = read(folder,'initial'), read(folder,'final')
    epoch = start['epoch']
    initial, end = start['assets'], finish['assets']
    hero = end['hero']
    assert finish['epoch']==epoch and hero['template']==str(MODES[mode])
    assert hero['id']==initial['hero']['id'] and hero['name']==initial['hero']['name']
    fresh_hero(initial['hero'],MODES[mode])
    assert hero['type']==initial['hero']['type'] and hero['head']==initial['hero']['head']
    network = list(rows(folder/'network.jsonl'))
    allowed = {'primary','guest'} if mode=='restored' else {'primary'}
    assert {r['player'] for r in network}==allowed
    assert all(x['wall']<=y['wall'] for x,y in zip(network,network[1:]))
    duration = read(folder,'duration') if mode!='seed' else None
    connection = read(folder,'connection') if duration else None
    command = timeline(network,'primary',mode,epoch,duration,connection)
    saved = read(folder,'saved')
    assert saved==saved_record(finish,saved['session_version'],command,
        dict(revoked=True,phase='offline',saved_version=saved['saved_version']))
    assert logout_id(folder)==command['request_id']
    streams = session(network, 'primary', epoch, mode!='seed')
    result = dict(mode=mode, cid=hero['id'], epoch=epoch, streams=streams, logins=1,
                  version=end['version'], gp=int(hero['gold']), level=hero['level'])
    if mode != 'restored':
        assert epoch==1
        assert initial['version']==0 and initial['hero']['level']==1 and not initial['bag']
        assert initial['hero']['gold']==initial['hero']['experience']=='0'
        assert not initial['grants'] and not initial['pets'] and not initial['quests']
    if mode == 'seed':
        assert [r['action'] for r in network if r['path']=='game' and r['event']=='request']==['grant','grant']
        seed_assets(end)
        return result
    if mode == 'restored':
        seed_assets(initial)
        restore = read(folder, 'restore')
        assert restore['saved']==initial and restore['epoch']+1==epoch
        assert re.fullmatch(r'progression-[a-z0-9_]{8}',restore['prior'])
        prior = folder.parent/restore['prior']
        assert digest(owned(prior/'seal.json',private=True))==restore['seed_sha256']
        assert read(prior,'run')['mode']=='seed' and verify(prior)['epoch']==restore['epoch']
        assert read(prior,'final')['assets']==initial
        assert read(prior,'run')['owner']==meta['owner']
        assert restore['package']==meta['package'] and LAB/restore['source']==Path(read(prior,'run')['installation'])
        assert restore['source_system_id']==read(prior,'run')['system_id']!=meta['system_id']==restore['system_id']
        assert re.fullmatch('[a-f0-9]{64}',restore['sha256'])
        team = read(folder, 'party')
        assert team['leader']==hero['id']!=team['guest'] and team['disbanded']
        assert team['guest_epoch']==1
        session(network, 'guest', team['guest_epoch'], False)
        timeline(network,'guest',mode,team['guest_epoch'],duration,connection)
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
    credits, clicks = activity(rows(folder/'activity.jsonl'),d)
    waits = read(folder, 'waits')
    assert 0 <= waits['preselect_seconds'] <= d['excluded'] + .1 and clicks > 0
    assert all(r['active']==credits[r['samples']] for r in levels)
    thresholds = curve(ROOT/'server/internal/combat/catalog.go')
    assert 1<=hero['level']<=200
    for r in levels:
        observed = r['observed_level']
        assert r['level']<=observed<=hero['level'] and thresholds[observed-1]<=r['xp']
        assert observed==200 or r['xp']<thresholds[observed]
    assert thresholds[hero['level']-1]<=int(hero['experience'])
    assert hero['level']==200 or int(hero['experience'])<thresholds[hero['level']]
    quests, maps, actions = {}, Counter(), Counter()
    xp = kills = pickups = pet_growth = 0
    last = -1
    started = 0
    for r in rows(folder/'events.jsonl'):
        assert last<=r['t']<=d['wall'] and 0<=r['active']<=active and r['event']!='stop'
        if r['event']=='start':
            assert last<0 and r['mode']==mode and r['epoch']==epoch
            started+=1
        last=r['t']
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
    assert started==1 and kills>0 and actions['battle-attack']>0
    if mode=='restored':
        assert d['by_action'].get('combat',0)>0 and sum(v for k,v in d['by_action'].items() if k in ('walk','chase'))>0
    if MODES[mode]:
        assert end['gear']['weapon']['kind']==5911+MODES[mode] and end['gear']['armor']['kind']==5905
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


def verify(folder):
    if not __debug__:
        raise SystemExit('assertions required')
    owned(folder,directory=True,private=True)
    assert not os.path.lexists(folder/'stopped.json') and not os.path.lexists(folder/'STOP')
    assert evidence(folder)==read(folder,'seal')
    result = compute(folder)
    assert json.loads(json.dumps(result,allow_nan=False))==read(folder,'result')
    return result


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])), ensure_ascii=False))
