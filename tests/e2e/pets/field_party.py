"""S17B. Train a fresh three-pet formation and observe its live field commands."""
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.pets import individual
from tests.e2e.windows import counter, dismiss, walk_to

chain = individual.chain
pets, battle, market, world, ui = chain.pets, chain.battle, chain.market, chain.world, chain.ui
command, record = battle.command, world.record
ART = ROOT/'var/field-party/browser'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART
LAKE = [(66, 203), (52, 177), (44, 190), (63, 210), (59, 180), (31, 179)]
MEADOW = [(115, 186), (107, 178), (118, 177), (130, 170), (140, 160), (148, 163), (99, 195)]


def observe(p, events):
    # Only owner combat facts, with the visible cells for reach checks.
    def receive(packet):
        w = json.loads(packet['data'])['state'].get('world') or {}
        for event in (w.get('game') or {}).get('combat_events') or []:
            units = [w['player'], *(w.get('pets') or []), *(w.get('monsters') or [])]
            cells = {v['id']: v['cell'] for v in units}
            a, b = cells.get(event['source']), cells.get(event['target'])
            distance = max(abs(x-y) for x, y in zip(a, b)) if a and b else None
            events[event['id']] = dict(event, tick=w['clock']['server_tick'], zone=w['map'],
                                       source_cell=a, target_cell=b, distance=distance)
    cdp = p.context.new_cdp_session(p)
    cdp.on('Network.eventSourceMessageReceived', receive)
    cdp.send('Network.enable')
    return cdp


def create_team(p):
    market.starter(p, 0)
    command(p, 'game-auto')
    counter(p)
    market.basket(p, 2, 1)
    command(p, 'buy-submit')
    market.panel(p, False)
    command(p, 'pet-grant-85')
    rabbit = pets.roster(p)[0]['id']
    pets.pet(p, rabbit, 'team', 0)
    individual.depart(p)
    dragon = chain.hunt(p, 1, rabbit, zone='003', patrol=LAKE)
    ball = chain.hunt(p, 2, rabbit, zone='003', patrol=pets.PATROLS[2])
    chain.return_to_town(p, [dragon, ball])
    pets.pet(p, dragon, 'team', 1)
    pets.pet(p, ball, 'team', 2)
    team = [rabbit, dragon, ball]
    assert [v['id'] for v in pets.roster(p)] == team
    record('team', pets=pets.roster(p))
    return team


def choose_team(p, team):
    dismiss(p)
    p.keyboard.press('7')
    panel = p.locator('#battle-panel[data-fighter="group"]')
    panel.wait_for(state='attached')
    assert panel.get_attribute('data-members') == ','.join(team)


def move_team(p, team):
    choose_team(p, team)
    assert world.state(p)['cell'] == '119,110'
    with p.expect_response(ui.BASE + '/api/move') as response:
        world.cell(p, 116, 110)
    body = response.value.request.post_data_json
    assert body['action'] == 'pet_group_move' and body['members'] == team
    for uid in team:
        p.locator(f'#pet-list option[value="{uid}"][data-cell="116,110"]').wait_for(state='attached')
    assert world.state(p)['cell'] == '119,110'
    ui.shot(p, 'three-moved')
    record('three moved', members=team, destination=[116, 110])
    p.keyboard.press('8')
    for uid in team:
        pets.pet(p, uid, 'follow')


def readiness(p, kind):
    while p.locator('#stat-str').is_enabled():
        command(p, 'stat-str')
    if battle.health(p)[0] < battle.health(p)[1]:
        battle.rest(p)
    route = MEADOW if kind == 257 else chain.ROUTES[kind]
    pets.find_patrol(p, kind, route[:])
    assert world.state(p)['map'] == '006'
    return battle.choose(p, kind)


def near(p, kind, enemy):
    for _ in range(4):
        option = p.locator(f'#monster-list option[value="{enemy}"]')
        distance = int(re.search(r'(\d+) 格', option.text_content())[1])
        if distance <= 2:
            return
        with p.expect_response(ui.BASE + '/api/move') as reply:
            p.locator('#battle-approach').click()
        assert reply.value.status == 200
        p.wait_for_timeout(250)
        world.wait(p, moving='false')
        battle.choose(p, kind, enemy)
    raise AssertionError(('patrol escaped', kind, enemy))


def reachable_controls(p):
    def check(width, mode, controls):
        for name in controls:
            covered = p.locator('#' + name).evaluate("""n=>{
                const r=n.getBoundingClientRect();
                const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                return n.contains(hit)?null:(hit?.id||hit?.tagName||'outside');
            }""")
            assert not covered, (name, width, mode, covered)
        # The combat strip fades when idle. Show it in the evidence too.
        p.locator('#game-rest').hover()
        ui.shot(p, f'{mode}-{width}')
        record('controls reachable', width=width, mode=mode, controls=list(controls))

    actions = ('game-rest', 'battle-stop')
    for width, height in [(1024, 768), (1360, 920)]:
        p.set_viewport_size(dict(width=width, height=height))
        p.wait_for_timeout(200)
        check(width, 'skill', actions + ('innate-1', 'innate-2', 'innate-3', 'skill-mode'))
        p.locator('#skill-mode').click()
        assert p.locator('#skill-list').is_visible()
        p.wait_for_timeout(100)
        check(width, 'skill-full', actions)
        p.locator('#skill-mode').click()
        assert not p.locator('#skill-list').is_visible()
    command(p, 'game-rest')
    assert p.locator('#game-rest').inner_text() == '起身'
    command(p, 'game-rest')
    record('rested with skill window open')


def cast(p, slot, uid, enemy=None):
    control = f'innate-{slot}'
    data = pets.byid(p, uid)
    with p.expect_response(lambda r: r.url == ui.BASE + '/api/game' and
                           r.request.post_data_json['action'] == 'cast') as response:
        receipt = command(p, control)
    body = response.value.request.post_data_json
    assert (body['key'], body['other'], body.get('target')) == ('innate', uid, enemy)
    after = pets.byid(p, uid)
    use = int(data['effectiveMp']) - int(after['effectiveMp'])
    assert use == (5, 10, 16)[int(data['level'])//15]
    assert p.locator('#window-skills').get_attribute('data-pet-only') == 'true'
    assert not p.locator('#skill-list').is_visible()
    clocks = p.context.request.get(ui.BASE + '/api/state').json()['world']['game']['skills']['innate_ms']
    assert 0 < clocks[uid] <= 5000 and p.locator('#' + control).is_disabled()
    record('cast', version=receipt['version'], pet=uid, kind=data['kind'], target=enemy, use=use, clocks=clocks)
    return clocks


def escort(p, team):
    # Recruit cores start at Lv.1. Build up their HP with the hero taking
    # aggro first, then test a separate target with only the three pets.
    for _ in range(2):
        enemy = readiness(p, 213)
        before = battle.xp(p)
        battle.victory(p, chain.field_attack(p, 213, enemy))
        assert battle.xp(p) > before and world.state(p)['map'] == '006'
        assert all(int(pets.byid(p, uid)['level']) > 1 for uid in team)
        record('escorted', enemy=enemy, pets=pets.roster(p))


def care(p):
    for pet in pets.roster(p):
        if pet['place'] != 'team':
            continue
        hp = int(pet['effectiveHp'])
        assert hp > 0, ('fallen during field test', pet)
        if hp >= 48:
            continue
        # The roster option exposes effective HP but only the unscaled maximum.
        state = p.context.request.get(ui.BASE + '/api/state').json()['world']
        active, = [v for v in state['game']['pets']['list'] if v['id'] == pet['id']]
        if active['effective_hp'] == active['effective_max_hp']:
            continue
        before = market.count(p, 8344)
        receipt = pets.pet(p, pet['id'], 'hp')
        assert '恢复' in receipt['result'] and market.count(p, 8344) == before - 1
        record('field potion', kind=pet['kind'], remaining=before-1, result=receipt['result'])


def finish(p, enemy):
    deadline = time.monotonic() + 45
    while p.locator(f'#monster-list option[value="{enemy}"]').count():
        assert time.monotonic() < deadline, ('timed out attacking', enemy)
        care(p)
        p.wait_for_timeout(150)
    battle.victory(p, enemy)


def spells_and_stop(p, team, effects):
    enemy = readiness(p, 213)
    near(p, 213, enemy)
    casts = [cast(p, i, uid, enemy if i > 1 else None) for i, uid in enumerate(team, 1)]
    for i, clocks in enumerate(casts, 1):
        assert {uid for uid in team if clocks[uid] > 0} == set(team[:i])
    p.wait_for_timeout(850)
    for actor in team:
        sequence = [e['kind'] for e in effects.values() if e['source'] == actor and e.get('skill') == 'innate']
        # Evades and guards are genuine paid casts with the same cooldown.
        expected = ('effect',) if actor == team[0] else ('hit', 'miss', 'guard')
        assert len(sequence) == 2 and sequence[0] == 'cast' and sequence[1] in expected, sequence
        record('cast outcome', pet=actor, outcome=sequence[1])
    reachable_controls(p)
    care(p)
    choose_team(p, team)
    with p.expect_response(lambda r: r.url == ui.BASE + '/api/game' and r.status == 200 and
                           r.request.post_data_json['action'] == 'group_attack') as ack:
        battle.attack(p, 213, enemy)
    assert ack.value.request.post_data_json['members'] == team
    p.wait_for_timeout(250)
    stop = command(p, 'battle-stop')
    p.wait_for_timeout(2000)
    assert not p.locator('#battle-panel').get_attribute('data-target')
    assert all(not pets.byid(p, uid)['target'] for uid in team)
    attacks = [e for e in effects.values() if e['kind'] == 'attack' and e['target'] == enemy]
    assert [e['source'] for e in attacks] == team
    assert not any(e['version'] > stop['version'] and e['source'] in team and e['kind'] in ('hit', 'miss')
                   for e in effects.values())
    record('group stopped', target=enemy, version=stop['version'], attacks=attacks)
    ui.shot(p, 'stopped')
    care(p)
    choose_team(p, team)
    before = battle.xp(p)
    finish(p, battle.attack(p, 213, enemy))
    assert battle.xp(p) > before
    hits = [e for e in effects.values() if e['kind'] == 'hit' and e['target'] == enemy and not e.get('skill')]
    assert hits[-1]['dead'] and all(e['source'] in team for e in hits)
    assert set(team) == {e['source'] for e in hits}
    record('party hunt', kind=213, target=enemy, hits=hits, pets=pets.roster(p))
    dismiss(p)
    p.keyboard.press('8')
    p.locator('#battle-panel[data-fighter=all]').wait_for(state='attached')


def ranged_patrol(p, dragon):
    # A patrol can cover two cells while opening the skill window and
    # casting. Watch it finish a stride and pause before aiming from afar.
    for cell in [None, *MEADOW]:
        if cell:
            walk_to(p, cell)
        p.wait_for_timeout(500)
        prior, moving = {}, set()
        for _ in range(16):
            w = p.context.request.get(ui.BASE + '/api/state').json()['world']
            pos, = [v['cell'] for v in w['pets'] if v['id'] == dragon]
            patrol = {v['id']: v['cell'] for v in w.get('monsters') or []
                      if v['kind'] == 257 and v['hp']}
            for uid, dst in patrol.items():
                distance = max(abs(x-y) for x, y in zip(pos, dst))
                if uid in moving and dst == prior[uid] and 4 <= distance <= 6:
                    record('ranged aim', target=uid, pet_cell=pos, monster_cell=dst, distance=distance)
                    return battle.choose(p, 257, uid)
            moving = {uid for uid in patrol if uid in prior and patrol[uid] != prior[uid]}
            prior = patrol
            p.wait_for_timeout(500)
    raise AssertionError('no paused ranged patrol in the meadow')


def watch_return_fire(p, dragon, effects):
    readiness(p, 257)
    enemy = ranged_patrol(p, dragon)
    cast(p, 2, dragon, enemy)
    p.wait_for_timeout(2200)
    incoming = [e for e in effects.values() if e['source'] == enemy and e['target'] == dragon
                and e['kind'] in ('hit', 'guard', 'miss')]
    assert incoming and 2 < incoming[0]['distance'] <= 8, incoming
    record('ranged reply', target=enemy, effects=incoming)
    ui.shot(p, 'ranged-reply')
    return enemy


def complete_hunt(p, kind, enemy, effects):
    xp, start = battle.xp(p), time.monotonic()
    assert p.locator('#battle-panel').get_attribute('data-fighter') == 'all'
    finish(p, chain.field_attack(p, kind, enemy))
    assert world.state(p)['map'] == '006' and battle.xp(p) > xp
    outgoing = [e for e in effects.values() if e['target'] == enemy and e['kind'] == 'hit']
    assert outgoing[-1].get('dead')
    assert any(e['source_kind'] == 'pet' and not e.get('skill') for e in outgoing)
    incoming = [e for e in effects.values() if e['source'] == enemy and e['kind'] in ('hit', 'miss', 'guard')]
    if kind == 208:
        assert incoming and all(e['distance'] <= 2 for e in incoming)
    record('party hunt', kind=kind, target=enemy, hits=outgoing, incoming=incoming,
           potions=market.count(p, 8344), elapsed=round(time.monotonic()-start, 3), pets=pets.roster(p))
    ui.shot(p, f'hunt-{kind}')


def reconcile(cid, team, effects):
    rows = chain.settlements(cid, ART)
    ledger = json.loads((ART/'ledger.json').read_text())[cid]
    assert ledger['kills'] == len(rows) == sum(e['action'] == 'fight' for e in world.events)
    assert int(ledger['experience']) == sum(r['xp'] for r in rows)
    assert int(ledger['wallet']) == 1000 + sum(r['gp'] for r in rows) - 30 - 60
    captures = [r for r in rows if r['picked']]
    assert [r['species'] for r in captures] == [1, 2]
    assert [r['pet'] for r in captures] == team[1:]
    for row in captures:
        assert row['zone'] == '003' and row['version'] < row['picked'] and not row['ground'] and not row['retired']
    hunts = [e for e in world.events if e['action'] == 'party hunt']
    assert [r['kill'] for r in rows[-5:-3]] == [e['enemy'] for e in world.events if e['action'] == 'escorted']
    assert [r['species'] for r in rows[-3:]] == [213, 257, 208] == [e['kind'] for e in hunts]
    for row, hunt in zip(rows[-3:], hunts):
        assert row['kill'] == hunt['target'] and row['version'] == hunt['hits'][-1]['version']
        assert set(row['pet_xp']) == set(team) and min(row['pet_xp'].values()) > 0
    for event in world.events:
        if event['action'] != 'cast':
            continue
        change, = [e for e in ledger['pets'] if e['version'] == event['version'] and e['pet_id'] == event['pet']]
        assert change['prior']['mp'] > change['current_state']['mp']
        assert any(e['source'] == event['pet'] and e['version'] == event['version'] and e['kind'] == 'cast'
                   for e in effects.values())
    record('field reconciled', kills=len(rows), wallet=ledger['wallet'], xp=ledger['experience'])


def run(browser):
    p = world.page(browser)
    effects = {}
    cdp = observe(p, effects)
    assert ui.login(p, 'A') == []
    cid = ui.create(p, 0)
    world.enter(p, ui.NAMES[0], cid)
    record('new hero', chrome=browser.version)
    team = create_team(p)
    move_team(p, team)
    chain.depart(p)
    escort(p, team)
    spells_and_stop(p, team, effects)
    enemy = watch_return_fire(p, team[1], effects)
    complete_hunt(p, 257, enemy, effects)
    enemy = readiness(p, 208)
    complete_hunt(p, 208, enemy, effects)
    pets.home(p)
    cdp.detach()
    (ART/'effects.json').write_text(json.dumps(list(effects.values()), indent=2) + '\n')
    pets.restart([p], [cid], ART)
    reconcile(cid, team, effects)


if __name__ == '__main__':
    world.main(run)
