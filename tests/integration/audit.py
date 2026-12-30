"""Read-only accounting for the isolated 19400 acceptance characters."""
from functools import lru_cache
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SOCKET = ROOT/'var/s1/e2e/socket'


def accounts_sql(ids, *, recovered=False):
    """Build the same read-only projection for either isolated test harness."""
    assert ids and all(type(i) is str and i.isascii() and i.isdecimal() for i in ids)
    database = "lrmm_s1_candidate" if recovered else "lrmm_s1_e2e"
    return f"""
    WITH scope AS (
        SELECT c.id,c.head,g.gold,g.experience,a.state,g.level,p.zone,p.x,p.y,p.entry_layer,
          json_build_object('hp',g.hp,'mp',g.mp,'str',g.str,'dex',g.dex,'aim',g.aim,'luck',g.luck) AS stats
        FROM characters c JOIN positions p ON p.character_id=c.id
        JOIN progress g ON g.character_id=c.id JOIN character_assets a ON a.character_id=c.id
        WHERE current_database()='{database}' AND c.id IN (%s)
    )
    SELECT json_build_object('id',id::text,'head',head,'wallet',gold::text,'bank',state->>'bank',
        'experience',experience::text,'state',state,'stats',stats,'level',level,
        'map',zone,'cell',json_build_array(x,y),'entry_layer',entry_layer,
        'gp',COALESCE((SELECT json_agg(to_jsonb(l)-'character_id' ORDER BY version)
            FROM gp_ledger l WHERE l.character_id=scope.id),'[]'),
        'items',COALESCE((SELECT json_agg(to_jsonb(e)-'character_id' ORDER BY version,item_id)
            FROM item_ledger e WHERE e.character_id=scope.id),'[]'),
        'pets',COALESCE((SELECT json_agg(to_jsonb(e)-'character_id' ORDER BY version,pet_id)
            FROM pet_ledger e WHERE e.character_id=scope.id),'[]'),
        'techniques',COALESCE((SELECT json_agg(json_build_object('version',version,'before',prior->'mix_xp',
            'after',current_state->'mix_xp') ORDER BY version) FROM collection_ledger e
            WHERE e.character_id=scope.id AND prior->'mix_xp' IS DISTINCT FROM current_state->'mix_xp'),'[]'),
        'pet_progress',COALESCE((SELECT json_agg(to_jsonb(e)-'character_id' ORDER BY version)
            FROM pet_progress_ledger e WHERE e.character_id=scope.id),'[]'),
        'adventure',COALESCE((SELECT json_agg(to_jsonb(e)-'character_id' ORDER BY version)
            FROM adventure_ledger e WHERE e.character_id=scope.id),'[]'),
        'rewards',COALESCE((SELECT json_agg(json_build_array(version,reward) ORDER BY version,reward)
            FROM reward_grants e WHERE e.character_id=scope.id),'[]'),
        'opening',(SELECT to_jsonb(b)-'character_id' FROM binding_openings b WHERE b.character_id=scope.id),
        'trades',COALESCE((SELECT json_agg(json_build_object(
          'id',s.trade_id,'version',s.version,'gp',s.gp,'peer',p.character_id::text,'other',p.gp,
          'peer_version',p.version,'moves',COALESCE((SELECT json_agg(to_jsonb(m) ORDER BY m.category,m.source_id)
            FROM trade_moves m WHERE m.trade_id=s.trade_id),'[]')) ORDER BY s.version)
          FROM trade_sides s JOIN trade_sides p USING(trade_id)
          WHERE s.character_id=scope.id AND p.character_id<>scope.id),'[]'),
        'operations',COALESCE((SELECT json_agg(json_build_array(version,result) ORDER BY version)
            FROM receipts e WHERE e.character_id=scope.id AND e.kind='game'),'[]'),
        'grants',COALESCE((SELECT json_agg(reward ORDER BY reward) FROM reward_grants r
            WHERE r.character_id=scope.id),'[]'),
        'receipts',(SELECT count(*) FROM receipts r WHERE r.character_id=scope.id AND r.kind='game'),
        'kills',(SELECT count(*) FROM kill_rewards k WHERE k.character_id=scope.id),
        'picks',(SELECT count(*) FROM pickups p WHERE p.picked_by=scope.id))
    FROM scope ORDER BY id
    """ % ','.join(ids)


def accounts(ids):
    sql = accounts_sql(ids)
    env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    env['PGOPTIONS'] = '-c default_transaction_read_only=on'
    result = subprocess.run(['psql','-XAt','-v','ON_ERROR_STOP=1','-w','-h',str(SOCKET),
        '-U','lrmm_s1','-p','55447','-d','lrmm_s1_e2e','-c',sql],env=env,check=True,text=True,capture_output=True)
    rows = {r['id']:r for r in map(json.loads,result.stdout.splitlines())}
    assert set(rows) == set(ids)
    return rows


def opening_bound(v):
    bound=dict(v,bound=True)
    if v.get('gear',{}).get('id'):
        bound['gear']=dict(v['gear'],bound=True)
    return bound


def ownership(events, identity, opening, seen, r):
    current = {}
    cut = opening['version'] if opening else -1
    for e in events:
        if cut>=0 and e['version']>cut:
            current={k:opening_bound(v) for k,v in current.items()}
            cut=-1
        key=e[identity]
        prior=e['prior']
        if prior and 'transfer_from' in prior:
            assert key not in current
            side=next(s for s in r['trades'] if s['version']==e['version'])
            assert prior['transfer_from']==side['peer'] and side['id']==prior['trade_id']
            assert any(mv['source_id']==key==mv['destination_id'] and str(mv['recipient'])==r['id'] for mv in side['moves'])
        else:
            assert current.get(key)==prior
            if prior is None:
                assert key not in seen
                seen.add(key)
        if e['current_state'] is None:
            del current[key]
        else:
            current[key]=e['current_state']
    return current if cut<0 else {k:opening_bound(v) for k,v in current.items()}


def adventure_record(value):
    # Before 014 this field was absent. A nil Go map in the journal is
    # JSON null, while an empty map in the asset snapshot is omitted.
    record = dict(value)
    if record.get('material_miss') is None:
        record['material_miss'] = {}
    assert type(record['material_miss']) is dict
    return record


@lru_cache(maxsize=1)
def passage_catalog():
    return json.loads((ROOT/'server/content/v010.json').read_bytes())['catalog']['passages']


def check(rows):
    seen = set()
    zones = json.loads((ROOT/'server/internal/maps/atlas.json').read_bytes())['zones']
    for r in rows.values():
        state = r['state']
        assert r['receipts']==state['version']
        assert [row[0] for row in r['operations']]==list(range(1,state['version']+1))
        journal=adventure_record({'skills':{},'quests':{},'flags':{}})
        for e in r['adventure']:
            assert journal==adventure_record(e['prior'])
            journal=adventure_record(e['current_state'])
            if e['reason']=='travel':
                assert e['destination'] in zones[e['origin']]['travel']
                assert e['origin'] in zones[e['destination']]['travel']
                delta=sum(g['delta'] for g in r['gp'] if g['version']==e['version'])
                assert delta==(-40 if e['origin']=='057' else 0)
            if e['reason']=='passage':
                route = passage_catalog()[e['origin']]
                dst, = [d for d in route['choices'] if d['map']==e['destination']]
                assert [e['cell_x'],e['cell_y']]==dst['cell']
                cost = 500 if route['item']==170 else 0
                assert route['cost']==cost
                assert [g['delta'] for g in r['gp'] if g['version']==e['version']]==([-cost] if cost else [])
                assert all(x['version']!=e['version'] for x in r['items'])
            if e['reason']=='quest_finish':
                rewards=[k for ver,k in r['rewards'] if ver==e['version']]
                assert len(rewards)==1 and rewards[0].startswith('quest:')
                assert journal['quests'][rewards[0].split(':')[1]]==2
        terminal=adventure_record(state)
        assert all(journal[key]==terminal[key] for key in journal)
        assert all(1<=v['version']<=r['receipts'] for table in ('gp','items','pets','pet_progress','adventure') for v in r[table])
        assert sorted(r['grants'])==sorted(k for k,v in state['grants'].items() if v)
        wallet = bank = 0
        for gp in r['gp']:
            assert (gp['balance_before'],gp['bank_before']) == (wallet,bank)
            assert gp['delta']+gp['counterpart']==0
            assert not gp['bank_delta'] or gp['delta']+gp['bank_delta']==0
            wallet += gp['delta']
            bank += gp['bank_delta']
            assert (wallet,bank)==(gp['balance_after'],gp['bank_after'])
        assert (str(wallet),str(bank))==(r['wallet'],r['bank'])

        opening=r.get('opening')
        bound=opening['wallet'] if opening else 0
        vault=int(opening['prior']['bank']) if opening else 0
        for gp in r['gp']:
            if opening and gp['version']<=opening['version']:
                assert gp['bound_before'] is None
                continue
            assert (bound,vault)==(gp['bound_before'],gp['bound_bank_before'])
            bound,vault=gp['bound_after'],gp['bound_bank_after']
            assert 0<=bound<=gp['balance_after'] and 0<=vault<=gp['bank_after']
        assert (bound,vault)==(state.get('bound_gold',0),state.get('bound_bank',0))
        for side in r.get('trades',[]):
            assert side['peer']!=r['id']
            assert sum(g['delta'] for g in r['gp'] if g['version']==side['version'])==side['other']-side['gp']
            if side['peer'] in rows:
                opposite=next(t for t in rows[side['peer']]['trades'] if t['id']==side['id'])
                assert opposite['gp']==side['other'] and opposite['version']==side['peer_version']
                assert opposite['moves']==side['moves']
        inventory=ownership(r['items'],'item_id',opening,seen,r)
        current = [dict(v,place=k) for k in ['bag','vault'] for v in state[k]]
        current.extend(dict(v,place=k) for k,v in state['gear'].items())
        roster=ownership(r['pets'],'pet_id',opening,seen,r)
        assert len(roster)==len(state['pets']) and roster=={p['id']:p for p in state['pets']}
        locations={(p['place'],p['slot']) for p in state['pets']}
        assert len(locations)==len(roster)
        current.extend(dict(p['gear'],place='pet:'+p['id']) for p in state['pets'] if p['gear']['id'])
        pity,skill={},0
        for e in r['pet_progress']:
            assert (pity,skill)==(e['pity_before'],e['mix_before'])
            pity,skill=e['pity_after'],e['mix_after']
        assert (pity,skill)==(state['pity'],state['mix_skill'])
        assert len(inventory)==len(current) and inventory=={v['id']:v for v in current}


@lru_cache(maxsize=1)
def companion_rules():
    return json.loads((ROOT/'server/content/v010.json').read_text())['catalog']['companions']


def projected_limits(pet, level):
    rules = companion_rules()
    _, _, hp, mp, _ = rules['growth'][str(pet['kind'])]
    iv = pet.get('iv', 0)
    assert type(iv) is int and abs(iv) <= rules['iv_bound']
    for key, base, weight in (('hp',44+6*level,hp),('mp',18+2*level,mp)):
        # Go truncates negative IV growth towards zero.
        adjustment = base * abs(iv) * weight // 10000
        yield key, base + (-adjustment if iv < 0 else adjustment)


def projected_traits(pet, level):
    # Default rules in the isolated acceptance world. These values
    # belong to rosterEntry, never to the durable store.Pet.
    rules = companion_rules()
    kind = str(pet['kind'])
    role, affinity, _, _, weight = rules['growth'][kind]
    rate, pity = rules['cores'].get(kind, (0, 0))
    iv = pet.get('iv', 0)
    magnitude = (3 + level // 2) * abs(iv) * weight // 10000
    bonus = -magnitude if iv < 0 else magnitude
    traits = dict(role=role, affinity=affinity, core_rate=rate, core_pity=pity, power_bonus=bonus)
    if 'innate' in pet or 'attributes' in pet:
        race = rules['pets'][kind][2]
        traits['innate'] = rules['innate'][race][min(6, pet['level'] // 15)]
        gear = 3 if pet.get('gear', {}).get('kind') == 1330 else 0
        lens = 7 if pet.get('gear', {}).get('kind') == 3306 else 0
        focus = pet.get('focus')
        n = 2 + level // 8
        base = rules['pets'][kind][1]
        state = '石化' if pet.get('petrified') else '正常' if pet['hp'] else '战死' if focus else '待复活'
        traits.update(race=race, state=state, base_level=base, normal_limit=min(200,base+25))
        reach, ms, _ = rules['combat'][kind]
        dex = 4 + level // 3 + (n if focus=='敏' else 0)
        power = 3 + level // 2
        traits['attributes'] = dict(power=power + pet.get('bonus', 0) + gear + bonus + (n if focus=='力' else 0),
                                    dex=dex, aim=5 + level // 3 + (n if focus=='准' else 0) + lens,
                                    luck=3 + level // 4 + (n if focus=='运' else 0), armor=level // 6,
                                    base=power + (1 + level//16 if focus=='力' else 0), spread=2,
                                    reach=reach, cooldown_ms=max(350 + 50*((ms-700)//500), ms - (dex-4)*50))
    return traits


def reconcile(summaries, path, *, read_accounts=accounts):
    rows=read_accounts([s['hero']['id'] for s in summaries])
    check(rows)
    for s in summaries:
        r=rows[s['hero']['id']]
        assert r['wallet']==s['hero']['gold'] and r['experience']==s['hero']['experience']
        if 'head' in r and 'head' in s['hero']:
            assert r['head']==s['hero']['head']
        for field in ('map','cell','entry_layer','stats','level'):
            assert r[field]==s['hero'][field],field
        for field in ('version','gear','bank','vault','grants','points','auto'):
            assert r['state'][field]==s[field],field
        if 'medicine_ready' in s:
            assert r['state'].get('medicine_ready',{})==s['medicine_ready']
        if 'techniques' in s:
            xp={}
            for step in r['techniques']:
                assert (step['before'] or {})==xp
                xp=step['after']
                assert any(g['version']==step['version'] and g['reason']=='pet_mix' for g in r['gp'])
            assert xp==r['state'].get('mix_xp',{})=={str(t['tier']):t['xp'] for t in s['techniques'] if t['xp']}
        if 'pets' in s:
            derived={'effective_level','effective_hp','effective_mp','effective_max_hp','effective_max_mp','next_xp'}
            persisted=[]
            for pet in s['pets']:
                if 'effective_level' in pet:
                    level=min(200,s['hero']['level']+2,pet['level'])
                    assert level==pet['effective_level']
                    for key,limit in projected_limits(pet,level):
                        actual=pet['max_'+key]
                        assert min(actual,limit)==pet['effective_max_'+key]
                        assert pet['effective_'+key]==(pet[key]*min(actual,limit)+actual-1)//actual
                traits = projected_traits(pet,level) if 'effective_level' in pet else {}
                if traits.keys() & pet.keys():
                    assert all(pet[key] == expected for key,expected in traits.items())
                persisted.append({k:v for k,v in pet.items() if k not in derived and k not in traits})
            assert r['state']['pets']==persisted
        for field in ('pity','mix_skill','skills','flags','quests'):
            if field in s:
                assert r['state'][field]==s[field],field
        assert r['state']['bag']==[{k:v for k,v in item.items() if k in ('id','kind','qty','slot','bound','worn_ms','expires_at','upgrade','misses')} for item in s['bag']]
    path.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    return rows
