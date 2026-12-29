"""Fresh-browser actions shared by the two item suites. No setup APIs."""
from contextlib import contextmanager
import json
from pathlib import Path
import secrets
import subprocess

from tests.e2e.items import checks, read_ledger
from tests.e2e.pets import browser as pets
from tests.e2e.social import browser as social
from tests.e2e.windows import dismiss, expose
from tests.integration import audit

ROOT = Path(__file__).resolve().parents[3]
market, battle, world, ui = pets.market, pets.battle, pets.world, pets.ui


def begin(name):
    ui.ART = ROOT/'var/items'/name
    ui.ART.mkdir(parents=True, exist_ok=True)
    # Interrupted or failed routes must not be silently appended to or resumed.
    (ui.ART/'progress.jsonl').touch(exist_ok=False)
    content = json.loads((ROOT/'server/content/v010.json').read_bytes())
    sites = checks.check_sources(content['catalog'])
    event('sources', sites={f'{z}/{k}':len(v) for (z,k),v in sites.items()})
    return sites


def save(name, data):
    (ui.ART/name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


def event(action, **values):
    world.record(action, **values)
    with (ui.ART/'progress.jsonl').open('a') as f:
        f.write(json.dumps(world.events[-1], ensure_ascii=False)+'\n')


def snapshot(p):
    res = p.context.request.get(ui.BASE+'/api/state')
    assert res.status == 200
    return res.json()


def state(p):
    return snapshot(p)['world']


def cash(w):
    return int(w['player']['gold']), w['game']['economy']['bound_gold']


def available(w):
    total, bound = cash(w)
    return total-bound


def charge(before, after, receipt, delta, bound_delta):
    total, bound = cash(before)
    assert (total+delta, bound+bound_delta) == cash(after)
    assert after['game']['version'] == receipt['version']
    event('charge', cid=before['player']['id'], version=receipt['version'], delta=delta,
          bound_delta=bound_delta, wallet=total+delta, bound=bound+bound_delta)


def bag(w, *, vault=False):
    g = w['game']
    items = g['economy']['vault'] if vault else g['bag']
    rows = {v['id']:v for v in items}
    assert len(items) == len(rows) == len({v['slot'] for v in items}) <= 80
    assert all(v['id'] and 0 <= v['slot'] < 80 and v['qty'] > 0 for v in items)
    return rows


def stacks(w, kind, bound=None, *, vault=False):
    return [v for v in bag(w, vault=vault).values() if v['kind'] == kind
            and (bound is None or v.get('bound', False) is bound)]


def stack(w, kind, bound=None, *, vault=False):
    row, = stacks(w,kind,bound,vault=vault)
    return row


def count(w, kind, bound=None):
    return sum(i['qty'] for i in stacks(w, kind, bound))


def petmap(w):
    return {v['id']:v for v in w['game']['pets']['list'] or []}


def select_item(p, uid):
    market.panel(p)
    row = p.locator(f'#game-bag li[data-id="{uid}"] button')
    row.click()
    assert row.get_attribute('aria-pressed') == 'true'
    return p.locator('#item-description').inner_text()


def stable(w):
    g, e = w['game'], w['game']['economy']
    return (w['player'], g['version'], g['grants'], g['auto'], bag(w), bag(w,vault=True),
            e['gear'], e['bank'], e['bound_gold'], e['bound_bank'], e['medicine_ready'], petmap(w))


@contextmanager
def preview(p, label):
    """A preview or cancellation may not send a command, even if it would fail."""
    before, actions = stable(state(p)), []
    def listen(request):
        if request.url == ui.BASE+'/api/game':
            actions.append(request.post_data_json['action'])
    p.on('request', listen)
    try:
        yield
    finally:
        p.remove_listener('request', listen)
    assert not actions and stable(state(p)) == before, (label, actions)
    event('no commit', step=label)


def rendered(p, version):
    p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",
                        arg=version, timeout=10000)


def reject(p, reason, **fields):
    """Only definitive 409s. The positive request always comes from the UI."""
    s = snapshot(p)
    w = s['world']
    ctx = {k:s[k] for k in ('epoch','entry_generation','version')}
    body = dict(ctx, asset_version=w['game']['version'], request_id=secrets.token_hex(16), **fields)
    assert social.probe(p, 'game', body, 409) == dict(code=reason, committed=False)
    assert stable(w) == stable(state(p))
    event('refused', operation=fields['action'], code=reason, version=body['asset_version'])


def submit(p, control, *, lost=False, replay=False, denied='', **fields):
    """Observe exact UI body and the receipt, never persist the original request."""
    assert not (lost and denied or replay and denied)
    if denied:
        before = stable(state(p))
    if lost:
        intercepted = []
        def lose(route):
            res = route.fetch()
            assert res.status == 200
            intercepted.append((route.request.post_data_json, res.json()))
            route.abort()
        expose(p,'#'+control)
        p.route(ui.BASE+'/api/game', lose, times=1)
        with p.expect_response(lambda r:'/api/operations/' in r.url) as check:
            p.locator('#'+control).click()
        assert check.value.status == 200
        (body, first), = intercepted
        result = check.value.json()
        assert result == dict(first, replayed=True)
        rendered(p,result['version'])
    else:
        with p.expect_response(ui.BASE+'/api/game') as ack:
            result = battle.command(p, control, 409 if denied else 200)
        body = ack.value.request.post_data_json
    for key, val in fields.items():
        assert body.get(key) == val, (control, key, body.get(key), val)
    if body['action'] in ('buy','sell','deposit','withdraw'):
        assert body['contact_revision'] > 0 and body['quote']
    if denied:
        assert result == dict(code=denied, committed=False)
        assert stable(state(p)) == before
        event('UI refused', operation=body['action'], code=denied, version=body['asset_version'])
        return result
    assert result['request_id'] == body['request_id']
    assert result['version'] == body['asset_version']+1
    if replay:
        saved = stable(state(p))
        assert social.probe(p, 'game', body) == dict(result, replayed=True)
        conflict = dict(body, amount=body.get('amount',0)+1)
        assert social.probe(p, 'game', conflict, 409) == dict(code='ID_CONFLICT', committed=False)
        assert stable(state(p)) == saved
    if replay or lost:
        event('one receipt', operation=body['action'], version=result['version'], replay=replay, loss=lost)
    return result


def consumed(w, after, uid, receipt):
    expected = bag(w)
    row = expected.pop(uid)
    if row['qty'] > 1:
        expected[uid] = dict(row, qty=row['qty']-1)
    assert bag(after) == expected and bag(w,vault=True) == bag(after,vault=True)
    assert cash(w) == cash(after)
    assert after['game']['version'] == receipt['version']
    event('consumed', cid=w['player']['id'], item=uid, version=receipt['version'],
          kind=row['kind'], prior=row['qty'])


def player(browser, index, *, rabbit, observers=None):
    if observers is None:
        p, cid = social.player(browser, index)
    else:
        p = world.page(browser)
        p.on('dialog', lambda d:d.accept())
        observers[p] = Damage(p)
        assert ui.login(p,'AB'[index]) == []
        cid = ui.create(p,index)
        world.enter(p,ui.NAMES[index],cid)
    market.starter(p, index)
    submit(p, 'game-auto', action='auto')
    w = state(p)
    assert not w['game']['auto'] and cash(w) == (1000,1000)
    assert w['player']['map'] == '057' and w['player']['cell'] == [91,110]
    assert {k:v['kind'] for k,v in w['game']['economy']['gear'].items()} == {
        'weapon':5911+index, 'armor':5905}
    assert all(r['bound'] for r in w['game']['economy']['gear'].values())
    assert {r['kind']:r['qty'] for r in bag(w).values() if r['bound']} == {8344:10,8345:10,431:1}
    submit(p,'grant-expedition',action='grant',target='expedition',replay=True)
    granted = state(p)
    expected = {8115:10,8593:99,3316:1}
    assert len(bag(granted)) == len(bag(w))+3
    assert {k:stack(granted,k,True)['qty'] for k in expected} == expected
    assert granted['game']['grants']['expedition'] and cash(granted) == (1000,1000)
    reject(p,'ALREADY_CLAIMED',action='grant',target='expedition')
    ui.shot(p, f'expedition-{index}')
    dismiss(p)
    if rabbit:
        submit(p,'pet-grant-85',action='pet_grant',target='85')
        pet, = petmap(state(p)).values()
        assert pet['kind'] == 85 and pet['bound'] and pet['place'] == 'pocket' and pet['hp'] > 0
        dismiss(p)
    event('new hero', cid=cid, rabbit=rabbit, expedition=expected)
    return p


class Damage:
    """Observe only the hero's private positive-hit facts for shared fights."""
    def __init__(self, p):
        self.hits = {}
        self.cdp = p.context.new_cdp_session(p)
        self.cdp.on('Network.eventSourceMessageReceived',self.receive)
        self.cdp.send('Network.enable')

    def receive(self, packet):
        w = json.loads(packet['data'])['state'].get('world') or {}
        for e in (w.get('game') or {}).get('combat_events') or []:
            if (e['kind'] == 'hit' and e['source'] == w['player']['id']
                    and e['target_kind'] == 'monster' and e['amount'] > 0):
                self.hits.setdefault(e['target'],{})[e['id']] = (e['version'],e['amount'])

    def close(self):
        self.cdp.detach()


def checkpoint(p):
    result = pets.summary(p)
    w = state(p)
    e = w['game']['economy']
    assert result['hero'] == w['player'] and result['version'] == w['game']['version']
    result.update({k:e[k] for k in ('bound_gold','bound_bank','medicine_ready')})
    return result


def reconcile(saved, name):
    rows = audit.reconcile(saved, ui.ART/name)
    for s in saved:
        source = rows[s['hero']['id']]['state']
        for k in ('bound_gold','bound_bank','medicine_ready'):
            assert source.get(k, {} if k == 'medicine_ready' else 0) == s[k]
    return rows


def restart(pages):
    ids = [world.state(p)['player'] for p in pages]
    saved = [checkpoint(p) for p in pages]
    save('before.json', saved)
    ledger = reconcile(saved, 'before-ledger.json')
    deaths = read_ledger.settlements(ids)
    save('before-deaths.json', deaths)
    checks.verify_run(world.events, deaths, ledger)
    subprocess.run(['server/s1','restart','e2e'], check=True, timeout=120)
    restored = []
    for i,p in enumerate(pages):
        with p.expect_response(ui.BASE+'/api/state') as expired:
            p.reload()
        assert expired.value.status == 401
        ui.phase(p,'offline')
        assert ui.login(p,'AB'[i])[0] == saved[i]['hero']
        world.enter(p,ui.NAMES[i],ids[i],saved[i]['hero']['map'])
        restored.append(checkpoint(p))
        ui.shot(p, f'relogin-{i}')
    save('after.json', restored)
    assert saved == restored
    assert reconcile(restored, 'after-ledger.json') == ledger
    event('same inventory, deadlines and ledger after restart', versions=[s['version'] for s in saved])


def finish(pages):
    final = [checkpoint(p) for p in pages]
    for p in pages:
        ui.logout(p)
        for key in ('medicine-title', 'medicine-roster', 'npc-quantity-name', 'npc-text', 'npc-options',
                    'item-review-detail', 'bank-balance', 'vault-gold'):
            node = p.locator('#'+key)
            assert not node.text_content() and not node.get_attribute('title'), key
        assert not p.locator('#hotbar-editor option').count()
    ledger = reconcile(final,'ledger.json')
    deaths = read_ledger.settlements(ledger)
    save('deaths.json', deaths)
    result = checks.verify_run(world.events, deaths, ledger)
    assert not ui.errors, ui.errors
    event('reconciled', **result)
    save('report.json', dict(events=world.events, saved=final, totals=result))
