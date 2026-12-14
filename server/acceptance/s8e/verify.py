"""Offline verifier. No Playwright, accounts, sockets or service commands."""
from collections import Counter
import json
from pathlib import Path
from server.acceptance.s6.maps import ROUTES, ZONES
from . import routes
from .awards import check as check_awards
from .timing import replay, rows


def verify(folder, audit):
    folder = Path(folder)
    read = lambda name:json.loads((folder/(name+'.json')).read_bytes())
    events = list(rows(folder/'events.jsonl'))
    assert events[0]['event'] == 'fresh trio'
    ids = events[0]['ids']
    timing = replay(folder, ids)
    by = lambda name:[e for e in events if e['event'] == name]
    controls, = by('published controls')
    assert controls['careers'] == ['cleave','siphon','pierce']
    assert all(controls[k]==v for k,v in routes.check().items())
    for chapter in by('chapter check'):
        assert chapter['level']>=21 and chapter['quest']==201 and chapter['state'] in (1,2)
        if chapter['state']==2:
            assert chapter['remaining']==chapter['stock']-3
    report = read('report')
    assert not report['errors'] and report['timed_logins'] == report['relogins'] == 3
    assert report['paused'] == [e['stage'] for e in by('paused')]
    assert {e['stage'] for e in by('stage passed')} >= {
        'joint', 'campaign', 'adventure', 'original routes', 'new regions', 'practice'}
    assert {e['phase'] for e in by('trade private')} == {'open', 'locked'}
    joint, = by('shared hunt and trade')
    guild, = by('guild and isolation')
    assert joint['shared'] >= 2 and joint['receipts'] == 2
    assert guild['roles'] == {ids[0]:'leader',ids[1]:'deputy'} and guild['outsider'] == ids[2]
    assert {e['quest'] for e in by('quest') if e['state']==2} >= {1,2,104,105,106,138,139}
    assert any(e['recovered'] for e in by('quest'))
    assert by('stream recovered without login')
    assert any(e['delay_ms'] >= 6800 and e['streams'] > 0 for e in by('transport restored'))
    assert any(e['product'] and int(e['product']['kind']) == 53 for e in by('fusion'))
    assert by('advanced product stored') and by('three pets') and by('fully trained')
    assert {e['zone'] for e in by('field merchant')} >= {'059','063'}
    assert set(report['skills']) == {'focus','stun','weaken','fireball','bite','nova','chorus','heal'}
    visits = {e['zone'] for e in by('new map')}
    assert visits == set(report['visited'])
    for name, steps in ROUTES.items():
        actual = [e for e in by('itinerary') if e['route']==name]
        assert [e['index'] for e in actual] == list(range(len(steps)))
        assert [(e['action'],e['zone'],*e['cell']) for e in actual] == steps
        assert all(e['both'] == (name!='starter') for e in actual)
    assert by('038 verified obstruction') and by('rendezvous')
    gates = set()
    for e in by('gate'):
        k = e['origin']
        i,p = next((i,p) for i,p in enumerate(ZONES[k]['portals']) if p['exit'] == e['exit'])
        assert (p['to'],p['arrival']['cell'],p['arrival']['layer']) == (e['dest'],e['cell'],e['layer'])
        gates.add((k,i))
    assert gates == set(map(tuple, report['exits']))
    assert visits == set(ZONES)
    assert gates == {(k,i) for k,z in ZONES.items() for i,_ in enumerate(z['portals'] or [])}
    timer, = by('net time complete')
    restart, = by('Go and PG restarted')
    assert timer['duration'] == read('duration') and timer['checked'] == timing
    assert events.index(timer) < events.index(restart)
    assert all(int(a) != int(b) for a,b in zip(restart['before'], restart['after'], strict=True))
    assert {e['id'] for e in by('independent login') if e['old_status'] == 401} == set(ids)
    assert events[-1]['event'] == 'balances and permissions matched'
    assert read('before') == read('after')
    ledger = read('ledger-after')
    assert set(ledger) == set(ids) and ledger == read('ledger-before')
    audit.check(ledger)
    kills = read('kills-after')
    assert kills == read('kills-before') and len(kills) == sum(r['kills'] for r in ledger.values())
    assert len({d['id'] for d in kills}) == len(kills)
    hero_xp = Counter()
    pickups = Counter()
    shared = 0
    for d in kills:
        owners = {str(s['character_id']) for s in d['shares']}
        assert owners <= set(ids) and d['killer'] in owners and len(owners) == len(d['shares'])
        assert all(s['kill_id']==d['id'] and set(s['members'])==owners for s in d['shares'])
        for share in d['shares']:
            hero_xp[str(share['character_id'])] += share['hero_xp']
        shared += owners == set(ids[:2])
        for drop in d['drops']:
            if drop['picked_by'] is not None:
                assert drop['owner'] == drop['picked_by'] and drop['picked_kill'] == d['id']
                assert drop['picked_kind']==drop['kind'] and drop['picked_qty']==drop['qty']
                pickups[drop['owner']] += 1
    assert shared >= 2 and sum(pickups.values()) > 0
    for i,cid in enumerate(ids):
        assert ledger[cid]['picks'] == pickups[cid]
        # Default quest rate. Quest 201 awards four base Lv21 kills.
        prizes = {'quest:138':600,'quest:139':8000,'quest:201':4*((102368-81751)//44)}
        awards = sum(prizes.get(k,0) for _,k in ledger[cid]['rewards'])
        assert int(ledger[cid]['experience']) == hero_xp[cid]+awards
        assert any(t['id'] == joint['history'] for t in ledger[cid]['trades']) == (i < 2)
    return dict(**timing, awards=check_awards(ledger,kills), kills=len(kills), shared=shared, pickups=sum(pickups.values()),
                maps=len(visits), gates=len(gates), accounts=len(ids))
