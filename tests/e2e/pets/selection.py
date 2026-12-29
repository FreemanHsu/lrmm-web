"""S17. One fresh player chooses a wild parent, trains both, and hunts with the child."""
from contextlib import contextmanager
import json
from pathlib import Path
import re
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.pets import individual
from tests.e2e.windows import counter, dismiss, expose, walk_to

chain, slot = individual.chain, individual.slot
pets, battle, market, world, ui = chain.pets, chain.battle, chain.market, chain.world, chain.ui
command, record = battle.command, world.record
ART = ROOT / 'var/selection/browser'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART


@contextmanager
def no_payment(p):
    """Local selection, review and cancellation cannot submit an asset operation."""
    def state():
        return (ui.paths['/api/game'], p.locator('#battle-panel').get_attribute('data-version'),
                market.gold(p), pets.roster(p))
    before = state()
    yield
    p.wait_for_timeout(150)
    assert state() == before


def watch_hits(p, hits):
    # A pet can receive training XP without landing a hit. Observe actual owner
    # effects, and never write complete network frames, headers or tokens to disk.
    def receive(event):
        w = json.loads(event['data'])['state'].get('world') or {}
        for e in (w.get('game') or {}).get('combat_events') or []:
            if e['kind'] == 'hit' and e['source_kind'] in ('hero', 'pet') and e['target_kind'] == 'monster':
                hits[e['id']] = dict(e, tick=w['clock']['server_tick'])
    cdp = p.context.new_cdp_session(p)
    cdp.on('Network.eventSourceMessageReceived', receive)
    cdp.send('Network.enable')
    return cdp


def fight(p, kind):
    if battle.health(p)[0] < 65:
        battle.rest(p)
    pets.find_patrol(p, kind, pets.PATROLS[kind][:])
    xp = battle.xp(p)
    enemy = battle.attack(p, kind)
    battle.victory(p, enemy)
    assert battle.xp(p) > xp and world.state(p)['map'] == '003'
    return enemy


def collect(p):
    start = time.monotonic()
    ids = []
    for n in range(1, 31):
        enemy = fight(p, 2)
        drop = p.locator('#drop-list option[data-kind="100002"][data-mine="true"]').first
        if not drop.count():
            continue
        key = drop.get_attribute('value')
        cell = tuple(map(int, re.search(r'格 \((\d+),(\d+)\)', drop.text_content()).groups()))
        ui.shot(p, f'ground-{len(ids)+1}')
        walk_to(p, cell)
        expose(p, '#drop-list')
        p.locator('#drop-list').select_option(key)
        command(p, 'drop-pickup')
        assert not p.locator(f'#drop-list option[value="{key}"]').count()
        fresh, = [v for v in pets.roster(p) if v['kind'] == '2' and v['id'] not in ids]
        assert (fresh['state'], fresh['origin'], fresh['place'], fresh['level']) == ('石化', '核心', 'pocket', '1')
        assert fresh['hp'] == fresh['maxHp'] and fresh['mp'] == fresh['maxMp']
        ids.append(fresh['id'])
        record('core', enemy=enemy, drop=key, cell=cell, pet=fresh, kills=n, elapsed=round(time.monotonic()-start, 2))
        if len(ids) == 2:
            return ids
    raise AssertionError('two credited 15-kill runs did not supply both cores')


def comparison(p, current, fixed, label):
    p.locator('#profile-reference').click()
    table = p.locator('#pet-comparison')
    table.wait_for()
    grid = table.locator('tbody tr').evaluate_all("rows=>rows.map(r=>[...r.cells].map(c=>c.textContent))")
    rows = {key: (left, right) for key, left, right in grid}
    assert len(grid) == len(rows) == 19
    assert list(rows)[:-1] == [
        '宠物', '位置', '来历', '限制', '实际/有效', '解限主人', '实际 HP', '实际 MP', '出战 HP',
        '出战 MP', '成长', '力量/敏捷', '准确/幸运', '攻击底数', '护甲', '距离/间隔', '命中/回避', '天赋/耗魔',
    ]
    assert rows['装备'] == ('—', '—')
    private = p.context.request.get(ui.BASE + '/api/state').json()['world']['game']['pets']
    by_id = {v['id']: v for v in private['list']}
    for i, uid in enumerate((current, fixed)):
        pet = by_id[uid]
        expected = ('保护' if pet.get('protected') else '未保护') + (' · 绑定' if pet.get('bound') else ' · 未绑定')
        assert rows['限制'][i] == expected
        assert rows['实际/有效'][i] == f"{pet['level']} / {pet['effective_level']}"
        assert rows['解限主人'][i] == (f"Lv.{pet['level']-2}" if pet['level'] > pet['effective_level'] else '已解限')
        for key, prefix in (('实际', ''), ('出战', 'effective_')):
            for stat in ('hp', 'mp'):
                reading = f"{pet[prefix+stat]}/{pet[prefix+'max_'+stat]}"
                assert rows[key+' '+stat.upper()][i] == reading
    record(label, rows=rows)
    ui.shot(p, label)
    p.locator('#pet-top').click()


def compare(p, keep, main):
    individual.overview(p)
    with no_payment(p):
        slot(p, keep).dblclick()
        assert '复活' in p.locator('#pet-drop-note').text_content()
        p.locator('#profile-pin').click()
        slot(p, main).click()
        assert p.locator('#pet-list').input_value() == main
        assert slot(p, keep).get_attribute('data-reference') is not None
        a, b = pets.byid(p, main), pets.byid(p, keep)
        for attr, field in [('maxHp', 'hp'), ('maxMp', 'mp'), ('iv', 'potential')]:
            delta = int(a[attr]) - int(b[attr])
            if delta:
                assert p.locator('#profile-' + field).inner_text().endswith(f'{delta:+d}')
        for width, height in [(1024, 768), (1360, 920)]:
            p.set_viewport_size(dict(width=width, height=height))
            p.wait_for_timeout(250)
            cells = p.locator('#pet-slots button').evaluate_all("""nodes => nodes.map(n => {
                const r = n.getBoundingClientRect();
                return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest('button') === n;
            })""")
            assert len(cells) == 23 and all(cells), cells
            assert '黑球球' in p.locator('#profile-name').inner_text()
            assert '口袋' in p.locator('#profile-reference').inner_text()
            ui.shot(p, f'compare-{width}')
            comparison(p, main, keep, f'table-{width}')
    # The pin follows its instance across a swap. Keep the protected parent
    # earlier in slot order when the book eventually selects the first pair.
    for pos in (2, 1):
        slot(p, keep).drag_to(slot(p, main))
        individual.wait_slot(p, keep, 'pocket', pos)
        assert slot(p, keep).get_attribute('data-reference') is not None
    p.locator('#profile-pin').click()
    slot(p, keep).click()
    command(p, 'pet-protect')
    assert slot(p, keep).get_attribute('data-protected') == 'true'
    assert slot(p, keep).get_attribute('data-reference') is None
    with no_payment(p):
        p.locator('#pet-protect').click()
        p.locator('#pet-unprotect-cancel').click()
    p.locator('#pet-protect').click()
    p.route(ui.BASE + '/api/game', replay, times=1)
    result = command(p, 'pet-unprotect-confirm')
    assert result['replayed']
    assert slot(p, keep).get_attribute('data-protected') != 'true'
    command(p, 'pet-protect')
    ui.shot(p, 'protected')
    saved = world.reset(p)['world']['game']['pets']['list']
    assert {v['id'] for v in saved if v.get('protected')} == {keep}
    assert all(not v.get('bound') for v in saved if v['kind'] == 2)
    record('selected', kept=keep, parent=main, gp=market.gold(p))


def replay(route):
    first, again = route.fetch(), route.fetch()
    assert first.status == again.status == 200
    assert again.json() == dict(first.json(), replayed=True)
    route.fulfill(response=again)


def revive(p, uid):
    top = p.locator('#pet-top')
    if top.is_visible():
        top.click()
    with no_payment(p):
        slot(p, uid).dblclick()
        assert p.locator('#pet-list').input_value() == uid
        assert '30 GP' in p.locator('#pet-revive').inner_text()
        p.locator('#pet-care-cancel').click()
        slot(p, uid).dblclick()
        assert pets.byid(p, uid)['state'] == '石化'
    ui.shot(p, 'care-' + pets.byid(p, uid)['slot'])
    before = market.gold(p)
    p.route(ui.BASE + '/api/game', replay, times=1)
    result = command(p, 'pet-revive')
    assert result['replayed'] and before - market.gold(p) == 30
    assert pets.byid(p, uid)['state'] == '正常'
    record('revival', pet=uid, gp=market.gold(p), version=result['version'])


def parents(p):
    return tuple(p.locator('#pet-' + key).input_value() for key in ('main', 'sub'))


def check_training(a, b, recipe):
    # Independent integer calculation for black ball (base 1), rabbit (3)
    # and eagle (5). Rounding happens once per parent before combining.
    def born(x, y):
        training = (min(100, x*100//26) + min(100, y*100//28)) // 20
        return min(30, (x+y)//2 + training + 3)

    level = born(a, b)
    assert recipe['level'] == level
    goal = recipe['training']
    rank = 1 + level//15
    assert goal['rank'] == rank and goal['mp'] == (5, 10, 16)[rank-1]
    assert goal['owner_required'] == level-2
    assert goal['next_mp'] == (10, 16, 0)[rank-1]
    for key, target in [('next_level', level+1), ('next_rank', rank*15)]:
        for plan, u, v in [('main', 1, 0), ('sub', 0, 1), ('both', 1, 1)]:
            first = next((i for i in range(1, 201) if born(min(200, a+u*i), min(200, b+v*i)) >= target), 0)
            assert goal[key][plan] == first, (key, plan, first, goal)


def quote(p, keep, main, rabbit, label):
    assert int(pets.byid(p, keep)['slot']) < int(pets.byid(p, main)['slot'])
    assert all(v['place'] == 'pocket' and v['state'] == '正常' and v['gear'] == '0' for v in pets.roster(p))
    with no_payment(p):
        p.locator('#pet-books').click()
        p.locator('#dex-records li[data-key="2+85"] button').click()
        p.locator('#dex-pair').click()
        assert parents(p) == (main, rabbit) and p.locator('#pet-review').is_hidden()
        dismiss(p, only=('collection',))
        preview = p.locator('#pet-preview')
        preview.scroll_into_view_if_needed()
        text = preview.inner_text()
        assert all(t in text for t in ('奶嘴鹰', '技艺 1', '40%', '100 GP', '下一级', '天赋', '升阶', 'MP', '主人 Lv.'))
        snap = p.context.request.get(ui.BASE + '/api/state').json()['world']
        rows = snap['game']['pets']['previews']
        chosen, = [r for r in rows if (r['main'], r['sub']) == (main, rabbit)]
        assert chosen['allowed'] and chosen['bound'] and chosen['cost'] == 100
        assert not any(r['allowed'] and keep in (r['main'], r['sub']) for r in rows)
        assert f"实际 Lv.{chosen['level']} " in text
        assert chosen['effective_level'] == min(snap['player']['level'] + 2, chosen['level'])
        check_training(int(pets.byid(p, main)['level']), int(pets.byid(p, rabbit)['level']), chosen)
        guidance = chosen['training']
        assert f"主人 Lv.{guidance['owner_required']}" in text
        assert f"天赋 {guidance['rank']} 阶 · {guidance['mp']} MP" in text
        assert f"升阶 Lv.{guidance['rank']*15} · {guidance['next_mp']} MP" in text
        for key, title in [('next_level', '出生下一级'), ('next_rank', '升阶 Lv.')]:
            line, = [row for row in text.splitlines() if row.startswith(title)]
            for path, mark in [('main', '主'), ('sub', '副'), ('both', '双亲各')]:
                amount = guidance[key][path]
                assert amount > 0 and f"{mark}+{amount}级" in line
        ui.shot(p, label)
        record(label, main=main, sub=rabbit, level=chosen['level'], effective=chosen['effective_level'],
               training=chosen['training'], text=text)
    return chosen['level']


def train(p, main, rabbit):
    pets.pet(p, main, 'team', 0)
    pets.pet(p, rabbit, 'team', 1)
    individual.depart(p)
    p.keyboard.press('8')
    p.locator('#battle-panel[data-fighter=all]').wait_for(state='attached')
    for n in range(1, 16):
        fight(p, 85)
        a, b = pets.byid(p, main), pets.byid(p, rabbit)
        if int(a['level']) > 1 and int(b['level']) > 3:
            record('both trained', main=a, sub=b, kills=n)
            break
    else:
        raise AssertionError('both selected parents must advance before fusion')
    pets.home(p)
    pets.pet(p, main, 'pocket', 2)
    pets.pet(p, rabbit, 'pocket', 0)
    chain.assistant(p)


def drag_pair(p, keep, main, rabbit):
    top = p.locator('#pet-top')
    if top.is_visible():
        top.click()
    left, right = (p.locator('#pet-drop-' + pos) for pos in ('main', 'sub'))

    def check(a, b):
        assert parents(p) == (a, b)
        assert (left.get_attribute('data-id'), right.get_attribute('data-id')) == (a or None, b or None)

    with no_payment(p):
        check(main, rabbit)
        slot(p, keep).drag_to(left)
        check(main, rabbit)
        assert '已保护' in p.locator('#pet-drop-note').text_content()
        assert p.locator(f'#pet-main option[value="{keep}"]').is_disabled()
        p.locator('#pet-drop-clear').click()
        check('', '')
        slot(p, rabbit).drag_to(left)
        slot(p, main).drag_to(right)
        check(rabbit, main)
        assert p.locator('#pet-mix').is_disabled()
        p.locator('#pet-drop-clear').click()
        slot(p, main).drag_to(left)
        slot(p, rabbit).drag_to(right)
        check(main, rabbit)
        ui.shot(p, 'dragged')
        p.locator('#pet-mix').click()
        detail = p.locator('#pet-review-detail').inner_text()
        assert all(t in detail for t in ('主 · 口袋3', '副 · 口袋1', '奶嘴鹰', '产物绑定', '技艺 1', '100 GP'))
        ui.shot(p, 'review')
        p.locator('#pet-cancel').click()
        assert p.locator('#pet-review').is_hidden()
        check(main, rabbit)
        p.locator('#pet-mix').click()
        p.locator('#pet-review').wait_for()
        p.keyboard.press('Escape')
        p.locator('#pet-review').wait_for(state='hidden')
        check(main, rabbit)


def mix(p, keep, main, rabbit, level):
    for turn, (fee, rate) in enumerate([(100, 4000), (25, 4200), (25, 10000)], 1):
        assert parents(p) == (main, rabbit)
        before, gp = pets.roster(p), market.gold(p)
        text = p.locator('#pet-preview').inner_text()
        assert all(t in text for t in (f'实际 Lv.{level} ', f'本次 {fee} GP', f'成功率 {rate//100}%', '产物绑定'))
        if turn > 1:
            assert '继承此前绑定' in text
        if turn == 3:
            assert '本次必成' in text
        p.locator('#pet-mix').click()
        ui.shot(p, f'confirm-{turn}')

        def submit(route):
            body = route.request.post_data_json
            assert (body['action'], body['target'], body['other']) == ('pet_mix', main, rabbit)
            assert (body['price'], body['amount'], body['confirm']) == (str(fee), rate, True)
            if turn == 1:
                # Same owned pair with the protected twin instead. The real
                # unmodified command must still succeed at the same version.
                denied = route.fetch(post_data=dict(body, target=keep, request_id=secrets.token_hex(16)))
                assert denied.status == 409 and denied.json()['code'] == 'PET_PROTECTED'
                record('protected rejected', kept=keep, version=body['asset_version'])
            replay(route)

        p.route(ui.BASE + '/api/game', submit, times=1)
        result = command(p, 'pet-confirm')
        assert result['replayed'] and gp - market.gold(p) == fee
        after = pets.roster(p)
        child = next((v for v in after if v['id'] not in (keep, main, rabbit)), None)
        record('fusion', turn=turn, fee=fee, rate=rate, version=result['version'], result=result['result'],
               before=gp, after=market.gold(p), product=child, quote=text)
        if child:
            assert {v['id'] for v in after} == {keep, child['id']} and len(after) == 2
            assert (child['kind'], child['level'], child['slot'], child['place']) == ('53', str(level), '2', 'pocket')
            assert (child['mixCount'], child['bonus'], child['origin']) == ('1', '1', '合成')
            return child['id']
        assert after == before
    raise AssertionError('guaranteed third mix failed')


def use_child(p, child, keep, hits):
    pets.pet(p, child, 'team', 0)
    individual.depart(p)
    xp = battle.xp(p)
    enemy = pets.solo(p, child, 2)
    battle.victory(p, enemy)
    strikes = [e for e in hits.values() if e['target'] == enemy]
    assert strikes and strikes[-1].get('dead') and battle.xp(p) > xp
    assert all(e['source_kind'] == 'pet' and e['source'] == child and e['amount'] > 0 for e in strikes)
    record('child hunt', child=child, enemy=enemy, hits=strikes, pet=pets.byid(p, child))
    ui.shot(p, 'child-hunt')
    pets.home(p)
    individual.overview(p)
    slot(p, keep).click()
    p.locator('#profile-pin').click()
    slot(p, child).click()
    assert '奶嘴鹰' in p.locator('#profile-name').inner_text()
    assert '绑定' in p.locator('#profile-state').get_attribute('title')
    comparison(p, child, keep, 'child-table')
    assert slot(p, keep).get_attribute('data-reference') is not None
    ui.shot(p, 'child-and-kept')
    slot(p, keep).drag_to(slot(p, child))
    individual.wait_slot(p, keep, 'team', 0)
    individual.wait_slot(p, child, 'pocket', 1)
    assert slot(p, keep).get_attribute('data-protected') == 'true'
    record('reselected', gp=market.gold(p), pets=pets.roster(p), scrolls=market.count(p, 431))
    ui.shot(p, 'reselected')


def reconcile(rows, ledger, events, keep, main, rabbit, child):
    def by_action(action):
        return [e for e in events if e['action'] == action]

    def charge(version, cost):
        fee, = [g for g in ledger['gp'] if g['version'] == version]
        assert fee['delta'] == -cost
        return fee

    cores = by_action('core')
    first, second = cores
    assert first['kills'] <= 15 and second['kills'] - first['kills'] <= 15
    trained, = by_action('both trained')
    hunt, = by_action('child hunt')
    assert len(rows) == ledger['kills'] == len(by_action('fight'))
    assert [r['species'] for r in rows] == [2]*second['kills'] + [85]*trained['kills'] + [2]
    assert sum(r['xp'] for r in rows) == int(ledger['experience'])
    assert all(not r['pet_xp'] for r in rows[:second['kills']])
    for r in rows[second['kills']:-1]:
        assert set(r['pet_xp']) == {main, rabbit} and min(r['pet_xp'].values()) >= 6
    assert rows[-1]['pet_xp'] == {child: 2}
    assert rows[-1]['kill'] == hunt['enemy'] and rows[-1]['version'] == hunt['hits'][-1]['version']
    picked = [r for r in rows if r['picked']]
    assert len(picked) == ledger['picks'] == 2
    for row, event, uid in zip(picked, cores, (keep, main)):
        assert (row['kill'], row['drop'], row['pet']) == (event['enemy'], event['drop'], uid)
        assert row['zone'] == '003' and row['kind'] == 100002 and not row['ground']
        assert row['version'] < row['picked']

    entries = ledger['pets']
    for uid in (keep, main, rabbit, child):
        history = [r['current_state'] for r in entries if r['pet_id'] == uid and r['current_state']]
        for attr in ('origin', 'sex', 'focus', 'iv'):
            assert len({v.get(attr) for v in history}) == 1
    revived = [r for r in entries if (r['prior'] or {}).get('petrified')
               and r['current_state'] and not r['current_state'].get('petrified')]
    assert [r['pet_id'] for r in revived] == [keep, main]
    assert [r['version'] for r in revived] == [e['version'] for e in by_action('revival')]
    for entry in revived:
        fee = charge(entry['version'], 30)
        assert bool(entry['current_state'].get('bound')) == (fee['bound_before'] > fee['bound_after'])
    protections = [r for r in entries if bool((r['prior'] or {}).get('protected')) !=
                   bool((r['current_state'] or {}).get('protected'))]
    assert [r['pet_id'] for r in protections] == [keep]*3
    assert [bool(r['current_state'].get('protected')) for r in protections] == [True, False, True]
    attempts = by_action('fusion')
    assert len(attempts) == len(ledger['techniques']) <= 3
    assert not picked[0]['retired'] and picked[1]['retired'] == attempts[-1]['version']
    for e, step in zip(attempts, ledger['techniques']):
        assert e['version'] == step['version']
        assert step['after']['1'] - (step['before'] or {}).get('1', 0) == 1 + bool(e['product'])
        charge(e['version'], e['fee'])
        changes = [r for r in entries if r['version'] == e['version']]
        if e['product']:
            assert len(changes) == 3
            assert {r['pet_id'] for r in changes if r['current_state'] is None} == {main, rabbit}
            birth, = [r['current_state'] for r in changes if r['prior'] is None]
            assert birth['id'] == child and birth['bound'] and birth['slot'] == 2
        else:
            assert not changes
    state = ledger['state']
    assert not state.get('mix_miss') and not state.get('mix_bound') and state['mix_skill'] == 1
    final = {v['id']: v for v in state['pets']}
    assert set(final) == {keep, child} and final[keep]['protected'] and not final[child].get('protected')
    assert (final[keep]['place'], final[keep]['slot']) == ('team', 0)
    assert (final[child]['place'], final[child]['slot'], final[child]['bound']) == ('pocket', 1, True)
    fees = sum(e['fee'] for e in attempts)
    assert int(ledger['wallet']) == 1000 + sum(r['gp'] for r in rows) - 60 - 60 - fees
    return dict(kills=len(rows), captures=[first['kills'], second['kills']], training=trained['kills'],
                attempts=len(attempts), guaranteed=len(attempts)==3, mix_gp=fees, wallet=ledger['wallet'],
                owner_xp=ledger['experience'], child_hits=len(hunt['hits']), child_hp=final[child]['hp'])


def run(browser):
    p = world.page(browser)
    hits = {}
    cdp = watch_hits(p, hits)
    assert ui.login(p, 'A') == []
    cid = ui.create(p, 0)
    world.enter(p, ui.NAMES[0], cid)
    record('new hero', chrome=browser.version)
    market.starter(p, 0)
    command(p, 'game-auto')
    assert p.locator('#game-auto').get_attribute('aria-pressed') == 'false'
    counter(p)
    market.basket(p, 2, 2)
    command(p, 'buy-submit')
    market.panel(p, False)
    assert market.count(p, 431) == 3 and market.gold(p) == 940
    command(p, 'pet-grant-85')
    starter, = pets.roster(p)
    assert (starter['kind'], starter['level'], starter['place'], starter['slot']) == ('85', '3', 'pocket', '0')
    rabbit = starter['id']
    individual.depart(p)
    keep, main = collect(p)
    compare(p, keep, main)
    pets.home(p)
    chain.assistant(p)
    revive(p, keep)
    revive(p, main)
    initial = quote(p, keep, main, rabbit, 'untrained')
    assert initial == 5
    train(p, main, rabbit)
    level = quote(p, keep, main, rabbit, 'trained')
    assert level > 5
    drag_pair(p, keep, main, rabbit)
    child = mix(p, keep, main, rabbit, level)
    use_child(p, child, keep, hits)
    cdp.detach()
    assert market.count(p, 431) == 0
    pets.restart([p], [cid], ART)
    rows = chain.settlements(cid, ART)
    ledger = json.loads((ART/'ledger.json').read_text())[cid]
    result = reconcile(rows, ledger, world.events, keep, main, rabbit, child)
    (ART/'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    record('reconciled selection', **result)


if __name__ == '__main__':
    world.main(run)
