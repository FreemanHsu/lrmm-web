"""Three independent Chrome contexts. Natural owl encounters and read-only accounting."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.integration import audit
from tests.e2e.pets import browser as pets
from tests.e2e.party.browser import act, battle, check_roster, close, join, player, ui, view, world

ART = ROOT / 'var/s7/settlements'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART


def settlements_sql(ids, *, recovered=False):
    """Build the same read-only projection for either isolated test harness."""
    assert len(ids) == 3 and all(type(i) is str and i.isascii() and i.isdecimal() for i in ids)
    database = "lrmm_s1_candidate" if recovered else "lrmm_s1_e2e"
    return f"""
    SELECT json_build_object('id', k.kill_id, 'killer', k.character_id::text, 'version', k.version,
        'shares', COALESCE((SELECT json_agg(to_jsonb(s) ORDER BY s.character_id)
          FROM kill_settlements s WHERE s.kill_id=k.kill_id), '[]'),
        'drops', COALESCE((SELECT json_agg(json_build_object(
          'id',d.drop_id,'owner',d.owner_id::text,'kind',d.kind,'qty',d.qty,'zone',d.zone,
          'picked_by',p.picked_by::text,'picked_version',p.version,'picked_kind',p.kind,'picked_qty',p.qty,
          'picked_kill',p.kill_id,'picked_at',p.picked_at,'expires',d.expires,
          'on_ground',g.id IS NOT NULL) ORDER BY d.drop_id)
          FROM settlement_drops d LEFT JOIN pickups p ON p.drop_id=d.drop_id
          LEFT JOIN ground_drops g ON g.id=d.drop_id WHERE d.kill_id=k.kill_id), '[]'),
        'unclaimed', (SELECT count(*) FROM ground_drops g WHERE g.kill_id=k.kill_id),
        'picks', (SELECT count(*) FROM pickups p WHERE p.kill_id=k.kill_id))
    FROM kill_rewards k WHERE current_database()='{database}' AND
        (k.character_id IN (%s) OR EXISTS
         (SELECT 1 FROM kill_settlements s WHERE s.kill_id=k.kill_id AND s.character_id IN (%s)))
    ORDER BY k.kill_id
    """ % (','.join(ids), ','.join(ids))


def settlements(ids):
    sql = settlements_sql(ids)
    env = {k: v for k, v in os.environ.items() if not k.startswith('PG')}
    env['PGOPTIONS'] = '-c default_transaction_read_only=on'
    result = subprocess.run(['psql', '-XAt', '-v', 'ON_ERROR_STOP=1', '-w', '-h', str(audit.SOCKET),
        '-U', 'lrmm_s1', '-p', '55447', '-d', 'lrmm_s1_e2e', '-c', sql],
        env=env, check=True, text=True, capture_output=True, timeout=15)
    return [json.loads(line) for line in result.stdout.splitlines()]


def balances(pages):
    return [(battle.xp(p), pets.market.gold(p)) for p in pages]


def walk(pages, zone):
    for p in pages:
        world.nav(p, zone)
    for p in pages:
        p.locator(f'#world[data-map="{zone}"][data-moving="false"]').wait_for(timeout=120000)


def owl_base(before, eligible):
    # Standard rules, 023 tutorial owl. Below level 4 the authored 24 XP
    # doubles. At level 4 the standard tutorial cap is 4 * 2 before sharing.
    # Eight fresh encounters never approach the level 5 threshold.
    lowest = min(before[i][0] for i in eligible)
    assert 0 <= lowest < 290
    return 48 if lowest < 139 else 8


def fight(pages, ids, group):
    a, b, c = pages
    for p in (a, b):
        if battle.health(p)[0] < 75:
            battle.rest(p)
    current = check_roster(a, ids, ids[0], group)
    assert [m['map'] for m in current['members']] == ['023', '023', '057']
    before = balances(pages)
    enemy = battle.choose(a, 197)
    assert battle.choose(b, 197) == enemy
    # Both browsers target the same live instance before either begins attacking.
    # Actual eligible contributors are determined by the observed awards and SQL.
    for p in (a, b):
        assert battle.attack(p, 197) == enemy
    for p in (a, b):
        battle.victory(p, enemy)
        world.wait(p, map='023', moving='false')
        p.locator('#drop-list option[data-mine=true]').first.wait_for(state='detached')
    world.wait(c, map='057')
    delta = [(x-x0, g-g0) for (x, g), (x0, g0) in zip(balances(pages), before)]
    assert delta[2] == (0, 0) and sum(g for _, g in delta) == 40, delta
    eligible = [i for i, (x, g) in enumerate(delta) if x or g]
    assert len(eligible) in (1, 2)
    base = owl_base(before, eligible)
    assert sum(x for x, _ in delta) == base * (150 if len(eligible) == 2 else 100) // 100, delta
    world.record('owl death', mode=current['mode'], eligible=len(eligible), delta=delta)
    return enemy, dict(before=before, delta=delta, mode=current['mode'], version=current['version'])


def verify(ids, group, observed, ledger, deaths):
    assert len(deaths) == len(observed) == sum(r['kills'] for r in ledger.values())
    assert {d['id'] for d in deaths} == set(observed)
    by_owner = {i: Counter() for i in ids}
    totals = {i: [0, 0] for i in ids}
    shared = 0
    drop_ids = set()
    for d in deaths:
        event = observed[d['id']]
        shares = d['shares']
        members = [i for i, (xp, gp) in zip(ids, event['delta']) if xp or gp]
        assert len(shares) == len(members) and d['killer'] in members
        assert {str(s['character_id']) for s in shares} == set(members)
        assert len({s['settled_at'] for s in shares}) == 1
        shared += len(shares) == 2
        base = owl_base(event['before'], [ids.index(i) for i in members])
        assert sum(s['hero_xp'] for s in shares) == base * (150 if len(shares) == 2 else 100) // 100
        assert sum(s['gp'] for s in shares) == 40
        for s in shares:
            owner = str(s['character_id'])
            assert s['kill_id'] == d['id'] and s['species'] == 197
            assert s['team_id'] == group and s['team_version'] == event['version']
            assert s['mode'] == event['mode'] and s['members'] == shares[0]['members']
            assert sorted(s['members']) == sorted(members)
            assert s['share_cursor'] == shares[0]['share_cursor']
            assert (s['base_xp'], s['base_gp']) == (base, 40)
            assert not s['pet_xp'] and s['forfeit_gp'] == 0
            assert (s['hero_xp'], s['gp']) == tuple(event['delta'][ids.index(owner)])
            assert (s['hero_xp'], s['gp']) == ((base * 3 // 4, 20) if len(shares) == 2 else (base, 40))
            if owner == d['killer']:
                assert s['version'] == d['version']
            assert [g['delta'] for g in ledger[owner]['gp'] if g['version'] == s['version']] == [s['gp']]
            totals[owner][0] += s['hero_xp']
            totals[owner][1] += s['gp']
        assert not d['unclaimed'] and d['picks'] == len(d['drops'])
        for drop in d['drops']:
            assert drop['id'] not in drop_ids
            drop_ids.add(drop['id'])
            assert drop['owner'] in members and drop['picked_by'] == drop['owner']
            assert not drop['on_ground'] and drop['zone'] == '023'
            assert drop['picked_kill'] == d['id'] and drop['picked_at'] < drop['expires']
            assert (drop['picked_kind'], drop['picked_qty']) == (drop['kind'], drop['qty'])
            by_owner[drop['owner']][drop['kind']] += drop['qty']
    assert shared > 0, 'no death credited both attackers'
    for i in ids:
        r = ledger[i]
        assert totals[i] == [int(r['experience']), int(r['wallet'])]
        assert r['picks'] == sum(by_owner[i].values())
        actual = Counter()
        for item in r['state']['bag']:
            actual[item['kind']] += item['qty']
        for pet in r['state']['pets']:
            assert pet['place'] == 'pocket' and pet['petrified'] and pet['hp'] == pet['max_hp']
            actual[100000 + pet['kind']] += 1
        assert actual == by_owner[i], (actual, by_owner[i])
    assert not ledger[ids[2]]['state']['pity'] and not by_owner[ids[2]]
    return dict(kills=len(deaths), shared=shared, pickups=len(drop_ids),
                xp_gp=[totals[i] for i in ids], items=[dict(by_owner[i]) for i in ids],
                gloves=sum(bag[5917] for bag in by_owner.values()))


def run(browser):
    pairs = [player(browser, n) for n in range(3)]
    pages = [p for p, _ in pairs]
    ids = [cid for _, cid in pairs]
    a, b, c = pages
    assert len(set(ids)) == len({p.context for p in pages}) == 3
    world.wait(a, peers=2)
    act(a, 'create')
    group = view(a)['party']['id']
    assert group
    join(a, b, ids[1])
    join(a, c, ids[2])
    for p in pages:
        close(p)
        assert p.locator('#game-auto').get_attribute('aria-pressed') == 'false'
        battle.command(p, 'game-auto')
        p.locator('#game-auto[aria-pressed=true]').wait_for()
    assert balances(pages) == [(0, 0)] * 3
    walk([a, b], '023')
    world.wait(c, peers=0)
    # Stand by the spawn before combat to keep both owners inside pickup range.
    for p in (a, b):
        battle.choose(p, 197)
        with p.expect_response(ui.BASE + '/api/move') as move:
            p.locator('#battle-approach').click()
        assert move.value.status == 200
        p.wait_for_timeout(250)
        world.wait(p, map='023', moving='false', peers=1)
    observed = {}
    for n in range(8):
        if n == 1:
            act(a, 'mode', mode='random')
            close(a)
        enemy, event = fight(pages, ids, group)
        assert enemy not in observed
        observed[enemy] = event
        if n >= 1 and any(pets.market.count(p, 5917) for p in (a, b)) and any(
                row['delta'][:2] == [(36, 20), (36, 20)] for row in observed.values()):
            break
    ui.shot(a, 'settlement')
    walk([a, b], '057')
    check_roster(c, ids, ids[0], group)
    saved = [pets.summary(p) for p in pages]
    for p in pages:
        ui.logout(p)
    ledger = audit.reconcile(saved, ART / 'ledger.json')
    deaths = settlements(ids)
    (ART / 'deaths.json').write_text(json.dumps(deaths, indent=2) + '\n')
    result = verify(ids, group, observed, ledger, deaths)
    subprocess.run(["server/s1","restart","e2e"],check=True,timeout=120)
    for n, p in enumerate(pages):
        assert ui.login(p, 'ABC'[n])[0] == saved[n]['hero']
        world.enter(p, ui.NAMES[n], ids[n])
        assert pets.summary(p) == saved[n]
        ui.logout(p)
    assert audit.accounts(ids) == ledger and settlements(ids) == deaths
    assert not ui.errors and not ui.paths['/live-connection.js'], ui.errors
    world.record('return, logout, relogin and read-only settlement reconciliation', **result)
    (ART / 'report.json').write_text(json.dumps(dict(browser=browser.version, accounts=3,
        events=world.events, **result), indent=2) + '\n')


if __name__ == '__main__':
    world.main(run)
