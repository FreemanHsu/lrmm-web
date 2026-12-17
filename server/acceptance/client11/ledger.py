"""Check the completed three-page run against one read-only PG snapshot per query."""
import json
import re
import sys

from server.acceptance import audit
from .lab import Installation, ROOT, digest, owned


def verify(name, folder):
    inst = Installation(name)
    competition = bool(re.fullmatch(r'competition-'+re.escape(name)+r'-[a-z0-9_]{8}',folder))
    assert competition or re.fullmatch(r'party-[a-z0-9_]{8}', folder)
    src = owned(ROOT/'var/client11'/folder, directory=True, private=True)

    def read(file):
        return json.loads(owned(src/(file+'.json')).read_bytes())

    run, result = read('run'), read('result')
    assert run['sha256'] == inst.proof['package'] and run['root'] == str(inst.root)
    assert run['cluster'] == digest(inst.profile/'cluster.id')
    if competition:
        assert result['mode']=='competition'
        assert len(set(result['no_deals']+[result['deal']]))==4
    else:
        assert result['mode'] in ('ordinary','faults')
    ids = result['ids']
    assert len(set(ids.values())) == 3 and set(ids) == set('ABC')
    ledger = {r['id']:r for r in inst.query(audit.accounts_sql(list(ids.values()), recovered=True))}
    assert set(ledger) == set(ids.values())
    audit.check(ledger)
    rows = inst.query(f"""
      SELECT json_build_object('id',s.character_id::text,'request',s.request_id,'trade',s.trade_id,
          'gp',s.gp,'version',s.version,'result',r.result)
      FROM trade_sides s JOIN receipts r USING (account,request_id,character_id,version)
      WHERE s.character_id IN ({','.join(ids.values())})""")
    assert len(rows) == 2
    out = {}
    for k, gp in zip('AB', (3, 1)):
        cid = ids[k]
        r = ledger[cid]
        snap = read(k+'-returned')['assets']
        hero, state = snap['hero'], r['state']
        assert hero['id'] == cid and hero['gold'] == r['wallet']
        for field in ('experience','map','cell','level','stats','entry_layer'):
            assert hero[field] == r[field], field
        for field in ('gear','quests','points','version','pity'):
            assert snap[field] == state[field], field
        assert snap['bound'] == state.get('bound_gold',0)
        for field in ('bag','pets'):
            source = {item['id']:item for item in snap[field]}
            assert len(source) == len(snap[field]) == len(state[field])
            for item in state[field]:
                assert all(source[item['id']].get(key) == v for key,v in item.items()), field
        assert r['grants'].count('quest:401') == 1 and len(r['trades']) == 1
        trade = result['deal']
        assert dict(id=cid, request=result['confirmations'][k], trade=trade, gp=gp,
                    version=state['version'], result='交易完成 '+trade) in rows
        out[k] = dict(gp=int(r['wallet']), xp=int(r['experience']), receipts=r['receipts'],
                      picks=r['picks'], pets=len(state['pets']), map=r['map'])
    c = ledger[ids['C']]
    assert not c['trades'] and not c['receipts'] and not c['picks']
    detail = inst.query(f"""
      SELECT json_build_object('kill', s.kill_id,'id',s.character_id::text,'xp',s.hero_xp,
         'gp',s.gp,'species',s.species,'members',s.members,
         'shards',(SELECT count(*) FROM pickups p JOIN settlement_drops d USING(drop_id,kill_id,kind,qty)
             WHERE p.kill_id=s.kill_id AND p.picked_by=s.character_id AND d.owner_id=p.picked_by
               AND p.kind=376 AND d.zone='003'))
      FROM kill_settlements s WHERE character_id IN ({','.join(ids.values())})""")
    assert all(r['species']==5 and r['id'] in (ids['A'], ids['B']) for r in detail)
    for k in 'AB':
        own = [r for r in detail if r['id']==ids[k]]
        assert sum(r['shards'] for r in own) >= 1
        assert sum(r['xp'] for r in own)+12 == out[k]['xp']
        assert sum(r['gp'] for r in own)+1000+(-2 if k=='A' else 2) == out[k]['gp']
    shared = sum(sum(row['kill']==kid and row['gp']>0 for row in detail)==2
                 for kid in {r['kill'] for r in detail})
    assert shared == result['shared'] > 0
    inst.check()
    return dict(out, shared=shared, observer_frames=result['observer_frames'], mode=result['mode'])


if __name__ == '__main__':
    print(json.dumps(verify(*sys.argv[1:])))
