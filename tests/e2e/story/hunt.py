"""Fight live targets with the equipped starter weapon. Only pick up the requested material."""
from collections import Counter
import time

from tests.e2e.items import field
from tests.e2e.items.browser import strength
from tests.e2e.items.controls import (
    bag, battle, cash, event, petmap, stack, state, submit, ui, world,
)
from tests.e2e.story import wild
from tests.e2e.windows import dismiss, player_cell


def collect(p, fight, uid):
    d = fight['ground'][uid]
    field.select_drop(p, uid, d)
    before = state(p)
    cid, kind = before['player']['id'], d['kind']
    assert cid == d['owner'] and d['protected'] == d['expires'] and d['qty'] == 1
    assert kind in wild.MATERIALS[fight['kind']]
    ui.shot(p, f'story-pick-{kind}')
    receipt = submit(p, 'drop-pickup', action='pickup', target=uid, replay=True)
    now = state(p)
    assert now['game']['version'] == receipt['version'] == before['game']['version'] + 1
    assert not now['game']['auto'] and not any(r['id'] == uid for r in now['drops'])
    assert not p.locator(f'#drop-list option[value="{uid}"]').count()
    assert cash(now) == cash(before) and not petmap(now)
    current = bag(now)
    item = stack(now, kind, True)
    assert item['qty'] == 1 and not item.get('expires_at')
    assert current.pop(item['id']) == item and current == bag(before)
    event('claimed', cid=cid, drop=uid, kill=fight['kill'], kind=kind,
          version=receipt['version'], item=item['id'], race=False)
    return item['id']


def finish_fight(p, kind, enemy, zone):
    """The harmonica target needs the same emergency bottle check as the fruit target."""
    if kind != 194:
        field.watch([p], kind, enemy, zone, 'all', [p])
        return
    until = time.monotonic() + 75
    while enemy in field.patrol(p, kind):
        assert time.monotonic() < until and world.state(p)['map'] == zone and battle.health(p)[0] > 0
        if battle.health(p)[0] < 48:
            field.emergency(p, enemy)
        if not p.locator('#battle-panel').get_attribute('data-target'):
            p.wait_for_timeout(300)
            if enemy in field.patrol(p, kind) and not p.locator('#battle-panel').get_attribute('data-target'):
                field.lock(p, kind, enemy, 'all')
                field.attack(p, kind, enemy, 'all')
                event('same target re-engaged', kill=enemy)
        p.wait_for_timeout(180)
    battle.victory(p, enemy)
    world.wait(p, map=zone, moving='false')


def harmonica(p, homes):
    """Keep the #194 search in the same southern area as #249, including live patrols."""
    assert homes and all(map(wild.southern, homes))
    todo = set(homes)
    for attempt in range(2*len(homes)+1):
        origin = player_cell(p)
        uid = wild.closest(origin, field.patrol(p, 194))
        if uid is None:
            if not todo:
                todo = set(homes)
                p.wait_for_timeout(7000)
            dest = min(todo, key=lambda cell: (field.distance(origin, cell), cell))
            todo.remove(dest)
            field.walk([p], dest)
            continue
        for _ in range(6):
            cell = field.patrol(p, 194).get(uid)
            if not cell or not wild.southern(cell):
                break
            field.walk([p], cell)
            live = field.patrol(p, 194).get(uid)
            if live and wild.southern(live) and field.distance(player_cell(p), live) <= 1:
                return uid
    raise AssertionError(('no live southern harmonica patrol', player_cell(p)))


class Field:
    def __init__(self, sites):
        self.sites = sites
        self.seen = set()
        self.held = {}
        self.trials = Counter()

    def fight(self, p, kind):
        zone, _, _, _, gp, _ = wild.SITES[kind]
        self.trials[kind] += 1
        n = self.trials[kind]
        assert n <= (8 if kind == 244 else 5), ('unmet hunt guarantee', kind, self.held)
        event('story attempt', zone=zone, kind=kind, n=n)
        strength(p)
        dismiss(p)
        battle.rest(p)
        enemy = (harmonica(p, self.sites[zone, kind]) if kind == 194
                 else field.locate([p], self.sites, zone, kind))
        approach = player_cell(p)
        if zone == '006':
            assert player_cell(p)[1] >= 75 and wild.southern(approach)
        field.lock(p, kind, enemy, 'all')
        before = state(p)
        cid = before['player']['id']
        assert before['map'] == zone and not before['game']['auto'] and not before['game']['rest']
        assert not petmap(before) and not {d['id'] for d in before['drops']} - self.seen
        order = field.attack(p, kind, enemy, 'all')
        finish_fight(p, kind, enemy, zone)
        after = state(p)
        assert after['map'] == zone and after['player']['id'] == cid and after['player']['stats']['hp'] > 0
        assert not petmap(after) and not after['game']['auto']
        assert cash(after) == (cash(before)[0] + gp, cash(before)[1])
        xp = int(before['player']['experience'])
        level, reward = wild.earned(kind, xp)
        assert before['player']['level'] == level and int(after['player']['experience']) == xp + reward
        ground = field.new_drops([p], {p: after}, self.seen)
        event('story hunt', cid=cid, zone=zone, kind=kind, n=n, kill=enemy, order=order, approach=list(approach),
              level=level, xp=reward, gp=gp, ground=ground, version=after['game']['version'])
        fight = world.events[-1]
        for item in wild.MATERIALS.get(kind, ()):
            hits = field.by_kind(fight, item)
            if hits:
                uid, = hits
                assert item not in self.held
                self.held[item] = collect(p, fight, uid)

    def gather(self, p, kind):
        wanted = set(wild.MATERIALS[kind])
        assert not self.trials[kind] and not wanted & self.held.keys()
        while not wanted <= self.held.keys():
            self.fight(p, kind)
        w = state(p)
        for k in wanted:
            assert stack(w, k, True)['id'] == self.held[k]
        event('story obtained', cid=w['player']['id'], kind=kind, attempts=self.trials[kind],
              items={str(k): self.held[k] for k in sorted(wanted)})
