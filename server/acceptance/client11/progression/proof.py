"""Private, offline evidence for one verified client-11 progression run."""
import json
import math
import re

from server.acceptance.client11.lab import digest, owned
from server.acceptance.v010.play.timing import rows

PHASES = {'walk','gear','starter','pets','stats','quest','supply','select','combat','chase'}
REQUEST_ID = re.compile('[a-zA-Z0-9_-]{1,80}')


def read(folder, name):
    return json.loads(owned(folder/(name+'.json'),private=True).read_bytes())


def evidence(folder):
    mode = read(folder,'run')['mode']
    files = ['run.json','confirmed.json','initial.json','final.json','saved.json','result.json','network.jsonl']
    if mode!='seed':
        files += ['activity.jsonl','events.jsonl','levels.jsonl','connection.json','duration.json','waits.json']
    if mode=='restored':
        files += ['restore.json','party.json']
    return {name:digest(owned(folder/name,private=True)) for name in files}


def logout_id(folder):
    row, = (r for r in rows(owned(folder/'network.jsonl',private=True))
            if (r['player'],r['path'],r['event'])==('primary','logout','request'))
    assert REQUEST_ID.fullmatch(row['request_id'])
    assert row['request_id']==read(folder,'saved')['request_id']
    return row['request_id']


def saved_record(final, version, command, response):
    # saved_version is a session version. Do not compare it to the game asset version.
    assert response==dict(phase='offline',revoked=True,saved_version=response['saved_version'])
    assert type(response['saved_version']) is int and response['saved_version']>=command['version']>=version>0
    assert command['entry_generation']==final['entry'] and command['epoch']==final['epoch']
    assert REQUEST_ID.fullmatch(command['request_id'])
    return dict(cid=final['assets']['hero']['id'],epoch=final['epoch'],session_version=version,
                asset_version=final['assets']['version'],request_id=command['request_id'],
                saved_version=response['saved_version'],revoked=True)


def timeline(network, player, mode, epoch, duration=None, connection=None):
    own = [r for r in network if r['player']==player]
    def single(path,event):
        row, = (r for r in own if r['path']==path and r['event']==event)
        return row
    def instant(path,event):
        return single(path,event)['wall']
    login = instant('login','response')
    selected = instant('characters/select','response')
    logout = instant('logout','request')
    assert instant('login','request')<=login<=instant('characters/select','request')<=selected<=logout
    logout_reply = instant('logout','response')
    assert logout<=logout_reply
    # Bind every persistent UI request to its response by identifier. The movement
    # protocol uses input_seq and never replays writes; it is checked separately.
    pending = {}
    moves = {}
    actions = []
    seen = set()
    for r in own:
        path = r['path']
        if path not in ('characters/create','characters/select','game','logout','party','move'):
            continue
        assert login<=r['wall']<=logout_reply and r['epoch']==epoch
        if path=='move':
            assert r['event'] in ('request','response') and selected<=r['wall']<=logout
            seq = (r['entry_generation'],r['input_seq'])
            if r['event']=='request':
                assert seq not in moves
                moves[seq] = r['action']
            else:
                assert r['status']==200 and moves.pop(seq)==r['action']
            continue
        rid = r['request_id']
        assert REQUEST_ID.fullmatch(rid)
        if r['event']=='request':
            assert rid not in seen
            seen.add(rid)
            pending[rid] = r
            if path=='party':
                actions.append(r['action'])
        else:
            assert r['event']=='response' and rid in pending
            sent = pending.pop(rid)
            assert sent['path']==path and sent['wall']<=r['wall']
            assert all(sent.get(k)==r.get(k) for k in ('action','epoch','entry_generation','asset_version','version'))
            if path=='game':
                assert r['status'] in (200,409)
            else:
                assert r['status']=={'characters/create':201,'characters/select':202,'logout':200,'party':200}[path]
        if path=='characters/create':
            assert r['wall']<=instant('characters/select','request')
        if path in ('party','game'):
            assert selected<=r['wall']<=logout
    assert not pending and not moves
    creates = [r for r in own if r['path']=='characters/create' and r['event']=='response']
    assert len(creates)==int(mode!='restored' or player=='guest')
    if mode=='restored':
        assert actions==(['create','invite','leave'] if player=='primary' else ['accept','leave'])
    else:
        assert not actions
    if duration:
        start,end = duration['start_epoch_seconds'],duration['end_epoch_seconds']
        assert selected<=connection['started']<=connection['ended']<=start<end
        if player=='guest':
            assert instant('logout','response')<=connection['started']
        else:
            assert end<=logout
            for r in own:
                if r['path']=='party':
                    assert r['wall']<=connection['started']
                if r['path'] in ('game','move'):
                    assert start<=r['wall']<=end
            # A refresh and a separate reconnection must both precede the credited page.
            for path in ('events','state'):
                assert sum(r['path']==path and r['event']=='response' and r['status']==200
                           and connection['started']<=r['wall']<=connection['ended'] for r in own)>=2
            assert any(r['path']=='state' and r['event']=='response' and r['status']==200
                       and end<=r['wall']<=logout for r in own)
    return single('logout','request')


def activity(samples,duration):
    start,end = duration['start_epoch_seconds'],duration['end_epoch_seconds']
    credits, clicks, gaps, unready = [0],0,0,0
    prev = None
    for row in samples:
        assert start<=row['wall']<=end and math.isfinite(row['wall'])
        assert abs((row['wall']-start)-row['t'])<2
        assert type(row['loss']) is int and row['loss']>=0
        assert row['phase'] in PHASES or row['phase'] is None
        assert set(row['windows'])<=PHASES
        if prev:
            assert prev['wall']<=row['wall']
            gaps += int(row['t']-prev['t']>2)
        unready += int(not row['sample'])
        if row['sample']:
            assert len(row['sample'])==12 and row['sample'][6]>=clicks
            clicks = row['sample'][6]
        credits.append(row['active'])
        prev = row
    assert gaps==duration['gaps'] and unready==duration['unready']
    assert len(credits)==duration['samples']+1 and credits[-1]==duration['active']
    assert math.isclose(duration['wall']-duration['active'],duration['excluded'],abs_tol=1e-6)
    assert math.isclose(sum(duration['by_action'].values()),duration['active'],abs_tol=1e-5)
    return credits,clicks


def fresh_hero(hero,template):
    stats = dict(str=5,dex=5,aim=5,luck=5,hp=100,mp=50)
    stats[('str','dex','aim','luck')[template]] += 1
    assert hero['stats']==stats and hero['type']==template and hero['template']==str(template)
    assert hero['head']==(8569,10719,5624,605)[template]
    assert (hero['map'],hero['cell'],hero['entry_layer'],hero['content_version'])==('057',[91,110],254,2)
