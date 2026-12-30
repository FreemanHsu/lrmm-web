"""Follow visible targets, manual pickup, and the ordinary EXP curve. No spawn or roll controls."""
from collections import Counter
import time

from tests.e2e.core_story import rules
from tests.e2e.items import field
from tests.e2e.items.controls import (
    available, bag, battle, cash, charge, consumed, count, event, market, petmap,
    select_item, stack, state, submit, ui, world,
)
from tests.e2e.pets.field_order import field_order
from tests.e2e.story import dialogue
from tests.e2e.town import counter, scene
from tests.e2e.windows import dismiss, expose, player_cell


def travel(p, *zones):
    for zone in zones:
        old = state(p)
        src = old['map']
        assert (src, zone) in rules.GATES
        field.travel([p], zone)
        w = state(p)
        pos = w['player']
        rules.same(dict(map=w['map'], cell=pos['cell'], layer=pos['entry_layer']), rules.gate(src, zone))
        assert not w['game']['auto'] and w['game']['version'] == old['game']['version']
        assert cash(w) == cash(old) and bag(w) == bag(old) and petmap(w) == petmap(old)
        rules.same(dialogue.progress(old), dialogue.progress(w))
        event('story gate', cid=pos['id'], src=src, dest=zone, cell=pos['cell'],
              layer=pos['entry_layer'], version=w['game']['version'])


def improve(p):
    w = state(p)
    remaining = w['game']['points']
    if not remaining:
        return
    hero = w['player']
    assert hero['level'] >= 12
    stats = dict(hero['stats'])
    # 22 dexterity, then 9 accuracy. Equipment is included only in live combat.
    for _ in range(remaining):
        k = 'dex' if stats['dex'] < 27 else 'aim' if stats['aim'] < 14 else 'str'
        submit(p, 'stat-'+k, action='stat', target=k, amount=1)
        stats[k] += 1
    now = state(p)
    assert now['player']['stats'] == stats and cash(w) == cash(now) and now['game']['points'] == 0
    event('story level', lvl=hero['level'], xp=int(hero['experience']), points=remaining,
          version=now['game']['version'], hp=stats['hp'], attributes=[stats[k] for k in ('str', 'dex', 'aim')])
    dismiss(p)


def train(p):
    improve(p)
    for rank in (1, 2, 3):
        expose(p, '#skill-list')
        p.locator('#skill-list').select_option('focus')
        w = state(p)
        r = submit(p, 'skill-learn', action='learn', key='focus', replay=True)
        now = state(p)
        assert now['game']['skills']['levels'] == {'focus': rank}
        charge(w, now, r, -10*rank, -10*rank)
        event('story learn', rank=rank, version=r['version'], fee=10*rank)
    dismiss(p)
    assert cash(state(p)) == (940, 940)


def provision(p):
    """Ten hides pay at least 800 free GP. Leave bound starter bottles separate."""
    w = scene.visit(p, 'shop', 'buy')
    assert available(w) >= 800 and w['map'] == '057'
    draft = counter.counter(w)
    assert draft['npc'] == '57'
    market.basket(p, 0, 40)
    assert '800' in p.locator('#buy-total').inner_text().replace(',', '')
    ui.shot(p, 'training-kit')
    quote = draft.pop('quote')
    with p.expect_request(ui.BASE+'/api/game') as requested:
        r = submit(p, 'buy-submit', action='buy', price='800', lines=[dict(slot=0, price='20', qty=40)],
                   replay=True, **draft)
    assert requested.value.post_data_json['quote'] == quote
    now = state(p)
    charge(w, now, r, -800, 0)
    extra = stack(now, 8344, False)
    assert extra['qty'] == 40
    saved = bag(now)
    del saved[extra['id']]
    rules.same(saved, bag(w))
    event('story provision', item=extra['id'], qty=40, version=r['version'], speaker='shop',
          fee=800, revision=draft['contact_revision'])
    dismiss(p)


def drink(p, kind, *, enemy=None):
    w = state(p)
    rows = [v for v in bag(w).values() if v['kind'] == kind]
    if not rows:
        return False
    item = min(rows, key=lambda v: v['slot'])
    uid = item['id']
    select_item(p, uid)
    if enemy:
        def needed():
            return (p.locator('#battle-panel').get_attribute('data-target') == enemy
                    and battle.health(p)[0] < 110
                    and p.locator(f'#game-bag li[data-id="{uid}"] button[aria-pressed=true]').count() == 1
                    and p.locator('#item-use').is_enabled())
        if needed():
            result = field_order(p, 'item-use', dict(action='use', target=uid), needed)
        else:
            result = None
        if result:
            assert count(state(p), kind) == count(w, kind)-1
            event('consumed', cid=w['player']['id'], item=uid, version=result['version'],
                  kind=kind, prior=item['qty'])
    else:
        result = submit(p, 'item-use', action='use', target=uid, replay=True)
        consumed(w, state(p), uid, result)
    dismiss(p, only=('bag',))
    return bool(result)


def prepare(p, kind):
    improve(p)
    w = state(p)
    hp, limit = battle.health(p)
    # Keep a small reserve for 015. Rest works without any item or GP cost.
    if (kind == 497 and hp < limit) or hp <= limit-85:
        if kind != 497 and count(w, 8344) > 5:
            assert drink(p, 8344)
        else:
            dismiss(p)
            battle.rest(p)
    if kind != 61:
        w = state(p)
        row, = [r for r in w['game']['skills']['rows'] if r['key'] == 'focus']
        if not row['remaining']:
            if w['player']['stats']['mp'] < row['mp'] and count(w, 8345):
                assert drink(p, 8345)
            if state(p)['player']['stats']['mp'] >= row['mp']:
                expose(p, '#skill-list')
                p.locator('#skill-list').select_option('focus')
                p.locator('#skill-cast:enabled').wait_for()
                submit(p, 'skill-cast', action='cast', key='focus')
                p.wait_for_timeout(750)
    dismiss(p)


def wait_for_camp(p, n, defeated):
    """A single 015 spawn can take a full minute plus the corpse and interval."""
    field.walk([p], rules.CAMP)
    before = state(p)
    hero, game = before['player'], before['game']
    assert before['map'] == '015' and hero['entry_layer'] == 103
    assert tuple(hero['cell']) == rules.CAMP and not before['motion']['moving']
    assert hero['stats']['hp'] > 0 and not game['auto'] and not game['rest'] and not game['target']
    assert not petmap(before) and not game['quests']['states'].get('144') and not count(before, 4436)
    started = time.monotonic()
    while True:
        elapsed = time.monotonic() - started
        assert elapsed < 120, ('no live #497 at camp', n, rules.CAMP, elapsed)
        screen = world.state(p)
        assert screen['map'] == '015' and screen['layer'] == '103' and screen['player'] == hero['id']
        assert screen['moving'] == 'false' and tuple(map(int, screen['cell'].split(','))) == rules.CAMP
        assert battle.health(p)[0] == hero['stats']['hp']
        assert p.locator('#game-auto').get_attribute('aria-pressed') == 'false'
        assert not p.locator('#battle-panel').get_attribute('data-target')
        live = field.patrol(p, 497)
        if live:
            break
        p.wait_for_timeout(500)
    elapsed = time.monotonic() - started
    assert elapsed <= 120
    enemy, = live
    assert enemy not in defeated and field.distance(live[enemy], rules.CAMP) <= 8
    now = state(p)
    assert now['map'] == '015' and not now['motion']['moving']
    rules.same(now['player'], hero)
    assert now['game']['version'] == game['version'] and not now['game']['auto']
    assert not now['game']['target'] and not now['game']['rest']
    monster, = [m for m in now['monsters'] if m['kind'] == 497 and m['hp'] > 0]
    assert monster['id'] == enemy and monster['state'] == 'patrol'
    assert field.distance(monster['cell'], rules.CAMP) <= 8
    event('story camp', cid=hero['id'], zone='015', kind=497, n=n, anchor=list(rules.CAMP),
          cell=hero['cell'], layer=hero['entry_layer'], enemy=enemy, roam=monster['cell'],
          wait_ms=round(elapsed * 1000), version=game['version'], hp=hero['stats']['hp'])
    return enemy


def finish(p, kind, enemy, zone):
    if kind != 497:
        field.watch([p], kind, enemy, zone, 'all', [p])
        return
    end = time.monotonic()+100
    while enemy in field.patrol(p, kind):
        assert time.monotonic() < end and world.state(p)['map'] == zone
        if battle.health(p)[0] < 110:
            drink(p, 8344, enemy=enemy)
        if not p.locator('#battle-panel').get_attribute('data-target'):
            p.wait_for_timeout(300)
            if enemy in field.patrol(p, kind) and not p.locator('#battle-panel').get_attribute('data-target'):
                field.lock(p, kind, enemy, 'all')
                field.attack(p, kind, enemy, 'all')
                event('same target re-engaged', kill=enemy)
        p.wait_for_timeout(180)
    battle.victory(p, enemy)
    world.wait(p, map=zone, moving='false')


def claim(p, fight, uid):
    d = fight['ground'][uid]
    kind = d['kind']
    assert d['qty'] == 1 and d['protected'] == d['expires']
    field.select_drop(p, uid, d)
    w = state(p)
    assert d['owner'] == w['player']['id'] and not w['game']['auto']
    assert any(v['id'] == uid and v['kind'] == kind and v['mine'] for v in w['drops'])
    ui.shot(p, f'pick-{kind}-{fight["n"]}')
    result = submit(p, 'drop-pickup', action='pickup', target=uid, replay=True)
    now = state(p)
    assert result['version'] == now['game']['version'] == w['game']['version']+1
    assert not any(v['id'] == uid for v in now['drops']) and cash(w) == cash(now)
    assert not p.locator(f'#drop-list option[value="{uid}"]').count()
    if kind == 100061:
        assert bag(w) == bag(now) and not petmap(w)
        v, = petmap(now).values()
        assert v['petrified'] and not v.get('bound') and v['kind'] == 61 and v['slot'] == 0
        assert v['origin'] == '核心' and v['place'] == 'pocket'
    else:
        assert kind in (4418, 4436) and not petmap(w) and not petmap(now)
        prior = bag(w)
        v = stack(now, kind, True)
        assert v['qty'] == count(w, kind)+1 and not v.get('expires_at')
        if v['qty'] > 1:
            rules.same(v, dict(prior[v['id']], qty=v['qty']))
        prior[v['id']] = v
        rules.same(prior, bag(now))
    event('claimed', cid=d['owner'], drop=uid, kill=fight['kill'], kind=kind, item=v['id'],
          version=result['version'], race=False)
    return v['id']


class Hunts:
    def __init__(self, sites):
        self.sites, self.seen = sites, set()
        self.trials, self.last = Counter(), Counter()
        self.defeated = set()

    def fight(self, p, kind):
        zone, _, _, _, gp, _ = rules.FIELDS[kind]
        self.trials[kind] += 1
        n = self.trials[kind]
        assert n <= rules.LIMIT[kind]
        start = time.monotonic()
        # Confirm the replacement before spending the short-lived focus buff.
        expected = wait_for_camp(p, n, self.defeated) if kind == 497 else None
        prepare(p, kind)
        camps = self.sites if kind != 497 else {(zone, kind): [rules.CAMP]}
        enemy = field.locate([p], camps, zone, kind)
        approach = player_cell(p)
        if kind == 497:
            assert enemy == expected and enemy not in self.defeated
            assert field.distance(approach, rules.CAMP) <= 8
        field.lock(p, kind, enemy, 'all')
        before = state(p)
        assert not {v['id'] for v in before['drops']}-self.seen
        assert not before['game']['rest'] and not before['game']['auto'] and not petmap(before)
        assert before['map'] == zone and p.locator('#game-auto').get_attribute('aria-pressed') == 'false'
        if kind == 497:
            assert before['player']['stats']['hp'] == before['game']['max_hp']
            assert tuple(before['player']['cell']) == approach and not before['motion']['moving']
            assert before['player']['entry_layer'] == 103
            assert field.distance(field.patrol(p, kind)[enemy], rules.CAMP) <= 8
        lvl = before['player']['level']
        xp = int(before['player']['experience'])
        gain = rules.gain(kind, lvl)
        if n == 1 or n % 50 == 0:
            ui.shot(p, f'hunt-{kind}-{n}')
        version = field.attack(p, kind, enemy, 'all')
        finish(p, kind, enemy, zone)
        self.defeated.add(enemy)
        w = state(p)
        assert w['map'] == zone and w['player']['stats']['hp'] > 0 and not w['game']['auto']
        assert not petmap(w) and cash(w) == (cash(before)[0] + gp, cash(before)[1])
        assert int(w['player']['experience']) == xp + gain, (kind, lvl, xp, gain, w['player']['experience'])
        assert w['player']['level'] == rules.level(xp + gain)
        ground = field.new_drops([p], {p: w}, self.seen)
        event('story hunt', cid=w['player']['id'], zone=zone, n=n, kind=kind, approach=list(approach),
              kill=enemy, order=version, level=lvl, xp=gain, gp=gp, ground=ground,
              version=w['game']['version'], seconds=round(time.monotonic()-start, 3),
              total=xp+gain, hp=w['player']['stats']['hp'])
        fight = world.events[-1]
        # Never pick the ordinary dragons, even if a pity drop appears on this tile.
        hits = [key for key, d in ground.items() if d['kind'] == rules.GOODS.get(kind)]
        rules.ensure_limit(kind, n, self.last[kind], bool(hits))
        if hits:
            self.last[kind] = n
            uid, = hits
            return claim(p, fight, uid)
        return None

    def gather(self, p, kind):
        assert not self.trials[kind]
        if kind == 497:
            assert player_cell(p) == (164, 205)
            field.walk([p], rules.CAMP)
            assert player_cell(p) == rules.CAMP
            assert state(p)['game']['quests']['states'].get('144', 0) == 0
        received = []
        while len(received) < (10 if kind == 101 else 1):
            uid = self.fight(p, kind)
            if uid:
                received.append(uid)
        assert len(set(received)) == 1
        if kind == 497:
            assert stack(state(p), 4436, True)['id'] == received[0]
        return received[0]

    def practice(self, p):
        initial = state(p)
        assert not petmap(initial)
        while int(state(p)['player']['experience']) < rules.TARGET:
            assert not self.fight(p, 29)
        now = state(p)
        assert not petmap(now) and not now['game']['auto'] and now['player']['level'] == 19
        event('story practice', start=int(initial['player']['experience']), end=int(now['player']['experience']),
              count=self.trials[29], goal=rules.TARGET)
        dismiss(p)
