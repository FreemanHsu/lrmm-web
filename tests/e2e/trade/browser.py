"""S7-D. Fresh Chrome identities, visible trading, denial and replay probes."""
import json
from pathlib import Path
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.integration import audit
from tests.e2e.pets import browser as pets
from tests.e2e.social.browser import battle, player, probe, ui, view, world
from tests.e2e.party.browser import close
from tests.e2e.trade import stock
from tests.e2e.windows import counter, dismiss, walk_to

ART = ROOT / 'var/s7/trade'


def open_trade(p):
    close(p)
    if not p.locator('#trade-panel').is_visible():
        p.locator('#trade-toggle').click()


def submit(p, action, target=''):
    button = f'#trade-panel [data-action=invite][data-target="{target}"]' if target else '#trade-' + action
    with p.expect_response(ui.BASE + '/api/trade') as response:
        p.locator(button).click()
    answer = response.value
    payload, result = answer.request.post_data_json, answer.json()
    assert payload['action'] == action
    assert answer.status == 200 and result['request_id'] == payload['request_id'], (action, answer.status, result.get('code'))
    p.locator('#trade-status').filter(has_text='正在提交').wait_for(state='hidden')
    return payload


def quote(p, gp, items, companions):
    p.locator('#trade-gp').fill(str(gp))
    for uid, qty in items:
        p.locator(f'#trade-items input[data-id="{uid}"]').fill(str(qty))
    for uid in companions:
        p.locator(f'#trade-pets input[data-id="{uid}"]').check()
    return submit(p, 'offer')


def synchronized(a, b):
    current = view(a)['trade']
    assert current['phase'] == 'open'
    for p in (a, b):
        p.locator('#trade-body > .trade-row strong').filter(has_text='版本 ' + str(current['revision'])).first.wait_for()
        for side in current['sides']:
            row = p.locator(f'#trade-body > .trade-sides [data-side="{side["character_id"]}"]')
            row.locator('b').filter(has_text=str(side['gp']) + ' GP').wait_for()
            state = '已最终确认' if side.get('confirmed') else '已锁定' if side.get('locked') else '未锁定'
            row.locator('small').filter(has_text=state).wait_for()
    return current


def receipt(p, key):
    open_trade(p)
    history = p.locator('#trade-history')
    if not history.evaluate('node=>node.open'):
        history.locator(':scope > summary').click()
    row = history.locator(f'details[data-id="{key}"]')
    row.wait_for()
    if not row.evaluate('node=>node.open'):
        row.locator(':scope > summary').click()
    row.locator('small').filter(has_text=key).wait_for()
    assert row.locator('[data-side]').count() == 2
    matches = [v for v in view(p)['trade']['history'] if v['id'] == key]
    assert len(matches) == 1
    return matches[0]


def trade(a, b, *, a_gp=3, b_gp=1, a_items=(), b_items=(), a_pets=(), b_pets=(), inspect=None):
    """Reusable for two ready, adjacent players with confirm dialogs enabled.

    GP is transferable GP. Items are (instance_id, quantity) pairs. Both
    players must have at least the stated funds, a_gp >= 2 and b_gp >= 1.
    """
    assert a_gp >= 2 and b_gp >= 1
    for p in (a, b):
        open_trade(p)
    aid, bid = (world.state(p)['player'] for p in (a, b))
    submit(a, 'invite', bid)
    submit(b, 'accept')
    initial = synchronized(a, b)
    key = initial['id']
    if inspect:
        inspect('open', initial)
    quote(a, a_gp - 1, a_items, a_pets)
    synchronized(a, b)
    quote(b, b_gp, b_items, b_pets)
    synchronized(a, b)
    for p in (a, b):
        submit(p, 'lock')
        synchronized(a, b)
    submit(a, 'confirm')
    locked = synchronized(a, b)
    assert all(s['locked'] for s in locked['sides'])
    assert [s['character_id'] for s in locked['sides'] if s.get('confirmed')] == [aid]
    if inspect:
        inspect('locked', locked)
    # Re-price after one final confirmation. The old quote may not settle.
    quote(a, a_gp, a_items, a_pets)
    changed = synchronized(a, b)
    assert changed['revision'] > locked['revision']
    assert not any(s.get('locked') or s.get('confirmed') for s in changed['sides'])
    assert all(p.locator('#trade-confirm').is_disabled() for p in (a, b))
    for p in (a, b):
        submit(p, 'lock')
        synchronized(a, b)
    submit(a, 'confirm')
    synchronized(a, b)
    final = submit(b, 'confirm')
    assert probe(b, 'trade', final)['request_id'] == final['request_id']
    record = receipt(a, key)
    assert receipt(b, key) == record
    assert len(record['sides']) == 2
    expected = {aid: (a_gp, a_items, a_pets), bid: (b_gp, b_items, b_pets)}
    assert {s['character_id'] for s in record['sides']} == set(expected)
    for s in record['sides']:
        gp, items, companions = expected[s['character_id']]
        assert s['gp'] == gp
        assert sorted((x['id'], x['qty']) for x in s['items'] or []) == sorted(items)
        assert sorted(x['id'] for x in s['pets'] or []) == sorted(companions)
    for p in (a, b):
        p.locator('#trade-close').click()
    return record


def state(p):
    return p.context.request.get(ui.BASE + '/api/state').json()


def denied(p, current, action, codes, **kwargs):
    snap = state(p)
    args = dict(epoch=snap['epoch'], entry_generation=snap['entry_generation'],
                request_id=secrets.token_hex(16), key=current['id'], trade_version=current['revision'],
                action=action, **kwargs)
    result = probe(p, 'trade', args, 409)
    assert result['code'] in codes, result['code']


def store_hunt(p, extra):
    stored = []
    if extra:
        counter(p, 'storage')
        for item in extra:
            prior = state(p)['world']
            tile = p.locator(f'#vault-right button[data-id="{item["id"]}"]')
            assert int(tile.get_attribute('data-qty')) == item['qty']
            with p.expect_response(ui.BASE + '/api/game') as reply:
                pets.market.quantity(p, tile, item['qty'], transfer=True)
            response = reply.value
            assert response.status == 200
            move = stock.deposited(prior, state(p)['world'], item,
                                   response.request.post_data_json, response.json())
            stored.append(move)
            world.record('wild medicine moved to vault', **move)
        pets.market.panel(p, False)
    return stored


def prepare(a, b):
    for p in (a, b):
        battle.command(p, 'grant-gold')
        pets.market.panel(p)
        battle.command(p, 'grant-supplies')
        pets.market.panel(p, False)
        battle.command(p, 'pet-grant-2')
        if p is a:
            battle.command(p, 'game-auto')
        world.nav(p, '003')
    for p in (a, b):
        world.wait(p, map='003', peers=1, moving='false')
    # The town gate is no longer a fixed spawn. Earn tradeable GP on the
    # actual patrols and guarantee that the trade exercises a real pet ID.
    for kind in (149, 201):
        pets.find_patrol(b, kind, pets.PATROLS[kind][:])
        battle.victory(b, battle.attack(b, kind))
    start = len(world.events)
    rabbit = pets.hunt(a, 85)
    kills = sum(e['action']=='fight' for e in world.events[start:])
    if kills == 1:
        pets.find_patrol(a, 85, pets.PATROLS[85][:])
        battle.victory(a, battle.attack(a, 85))
        kills += 1
    a.locator('#drop-list option[data-mine=true]').first.wait_for(state='detached', timeout=5000)
    hunt = dict(kills=kills, stored=[])
    offers = []
    for slot, p in enumerate((a, b)):
        earned = 14 * (kills if slot == 0 else 2)
        assert pets.market.gold(p) == 1000 + earned
        extra = stock.wild_stacks(state(p)['world']['game'], kills if slot == 0 else 2, auto=p is a)
        pets.home(p)
        if p is a:
            hunt['stored'] = store_hunt(p, extra)
            world.record('rabbit hunt before purchase', kills=kills,
                         stored_units=sum(x['qty'] for x in extra))
        counter(p)
        pets.market.basket(p, slot, 1)
        battle.command(p, 'buy-submit')
        pets.market.panel(p, False)
        walk_to(p, (91, 110))
        dismiss(p)
        snap = state(p)['world']
        assert int(snap['player']['gold']) == 1000 + earned - 20 and snap['game']['economy']['bound_gold'] == 1000
        stacks = [v for v in snap['game']['bag'] if v['kind'] == 8344 + slot]
        assert sorted((v.get('bound', False), v['qty']) for v in stacks) == [(False, 1), (True, 10)]
        offers.append(next(v['id'] for v in stacks if not v.get('bound')))
    return offers[0], offers[1], rabbit, hunt


def isolated(c, private):
    open_trade(c)
    current = view(c)['trade']
    assert current['phase'] == 'idle' and not current.get('sides') and not current.get('history')
    assert not c.locator('#trade-panel [data-side], #trade-history details').count()
    for value in (c.content(), state(c), view(c), view(c, '9223372036854775807')):
        raw = json.dumps(value, ensure_ascii=False)
        assert all(key not in raw for key in private)


def run(browser):
    from tests.e2e.rewards.browser import settlements

    ART.mkdir(parents=True, exist_ok=True)
    ui.ART = ART
    pairs = [player(browser, i) for i in range(3)]
    a, b, c = pages = [p for p, _ in pairs]
    ids = [cid for _, cid in pairs]
    assert len(set(ids)) == len({p.context for p in pages}) == 3
    left, right, rabbit, hunt = prepare(a, b)
    private = {left, right}
    private.update(move['item']['id'] for move in hunt['stored'])
    frames = 0
    leaked = []

    def inspect_frame(event):
        nonlocal frames
        frames += 1
        if any(key in event['data'] for key in private):
            leaked.append(frames)

    stream = c.context.new_cdp_session(c)
    stream.send('Network.enable')
    stream.on('Network.eventSourceMessageReceived', inspect_frame)
    world.reset(c)
    world.wait(c, peers=2)
    before = [state(p)['world'] for p in pages]
    starter = next(v['id'] for v in before[0]['game']['pets']['list'] if v.get('bound'))
    supply = next(v['id'] for v in before[0]['game']['bag'] if v.get('bound'))
    cores = [v['id'] for v in before[0]['game']['pets']['list'] if not v.get('bound')]
    assert rabbit in cores
    private.update([starter, supply, *cores])
    opening = [int(s['player']['gold']) for s in before]
    excess = opening[0] - 1000 + 1

    def inspect(stage, current):
        private.add(current['id'])
        # Stationary peers need not receive world events. Move the observer
        # in both phases to exercise its actual stream while quotes exist.
        if c.locator('#trade-panel').is_visible():
            c.locator('#trade-close').click()
        x = 96 if stage == 'open' else 91
        start = frames
        world.cell(c, x, 110)
        world.wait(c, cell=f'{x},110', moving='false')
        assert frames > start and not leaked, (stage, frames, leaked)
        isolated(c, private)
        denied(c, current, 'confirm', {'TRADE_STALE'})
        if stage == 'open':
            assert a.locator(f'#trade-items input[data-id="{supply}"]').is_disabled()
            assert a.locator(f'#trade-pets input[data-id="{starter}"]').is_disabled()
            a.locator('#trade-gp').fill(str(excess))
            assert a.locator('#trade-offer').is_disabled()
            for gp, items, companions in ((excess, [], []), (0, [dict(id=supply, qty=1)], []), (0, [], [starter])):
                denied(a, current, 'offer', {'BOUND_ASSET', 'INSUFFICIENT_GOLD'} if gp else {'BOUND_ASSET'},
                       offer=dict(gp=gp, items=items, pets=companions))
        for p, snap in zip(pages, before):
            assert state(p)['world']['game']['version'] == snap['game']['version']
        world.record('private quote and unchanged assets', phase=stage)

    # A declined invitation must not consume any assets or create a receipt.
    for p in (a, b):
        open_trade(p)
    submit(a, 'invite', ids[1])
    submit(b, 'cancel')
    for p in (a, b):
        p.locator('#trade-toggle[data-active=false]').wait_for()
        assert not view(p)['trade']['history']
    record = trade(a, b, a_items=[(left, 1)], b_items=[(right, 1)], a_pets=cores, inspect=inspect)
    isolated(c, private)
    assert frames > 0 and not leaked
    saved = [pets.summary(p) for p in pages]
    balances = [opening[0] - 2, 1010, 0]
    assert [int(s['hero']['gold']) for s in saved] == balances
    for i, s in enumerate(saved):
        assert s['version'] == before[i]['game']['version'] + int(i < 2)
        assert {v['id'] for v in s['bag'] if not v.get('bound')} == [{right}, {left}, set()][i]
        old = before[i]['game']
        assert s['vault'] == old['economy']['vault']
        assert [v for v in s['bag'] if v.get('bound')] == [v for v in old['bag'] if v.get('bound')]
        assert [v for v in s['pets'] if v.get('bound')] == [v for v in old['pets']['list'] if v.get('bound')]
        assert {v['id'] for v in s['pets'] if not v.get('bound')} == (
            set() if i != 1 else set(cores) | {v['id'] for v in before[1]['game']['pets']['list'] if not v.get('bound')})
    ledger = audit.reconcile(saved, ART / 'ledger.json')
    deaths = settlements(ids)
    (ART / 'hunt.json').write_text(json.dumps(dict(hunt=hunt, deaths=deaths), indent=2) + '\n')
    stock.verify_stock(ids, hunt, cores, ledger, deaths)
    for i, cid in enumerate(ids):
        rows = [g for g in ledger[cid]['gp'] if g['reason'] == 'trade']
        assert [g['delta'] for g in rows] == [[-2], [2], []][i]
        assert ledger[cid]['state'].get('bound_gold', 0) == (1000 if i < 2 else 0)
    world.record('re-price, relock, final confirmation and replay', gp=balances, items=2, cores=len(cores))
    subprocess.run(['server/s1', 'restart', 'e2e'], check=True, timeout=120)
    for i, p in enumerate(pages):
        assert p.context.request.get(ui.BASE + '/api/state').status == 401
        p.reload()
        ui.phase(p, 'offline')
        assert ui.login(p, 'ABC'[i])[0] == saved[i]['hero']
        world.enter(p, ui.NAMES[i], ids[i])
        assert pets.summary(p) == saved[i]
        if i < 2:
            assert receipt(p, record['id']) == record
        else:
            isolated(p, private)
        p.locator('#trade-close').click()
        ui.logout(p)
    assert audit.accounts(ids) == ledger and not leaked
    assert not ui.errors and not ui.paths['/live-connection.js'], ui.errors
    world.record('restart, independent logins, receipt privacy and ledgers', sse_frames=frames)
    (ART / 'report.json').write_text(json.dumps(dict(browser=browser.version, accounts=3,
        events=world.events), indent=2) + '\n')


if __name__ == '__main__':
    world.main(run)
