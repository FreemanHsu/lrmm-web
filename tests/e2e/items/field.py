"""Walk published habitats, attack one live ID, and select only its own new drops."""
from collections import Counter
import time

from tests.e2e.items import checks
from tests.e2e.items.controls import (
    bag, battle, cash, count, event, petmap, rendered, select_item, state,
    submit, ui, world,
)
from tests.e2e.pets.field_order import field_order
from tests.e2e.windows import dismiss, expose, player_cell, walk_to


def travel(pages, *zones):
    for zone in zones:
        before = [cash(state(p)) for p in pages]
        for p in pages:
            dismiss(p)
            world.nav(p,zone)
        for p,amount in zip(pages,before):
            p.locator(f'#world[data-map="{zone}"][data-moving=false]').wait_for(timeout=130000)
            assert cash(state(p)) == amount
        event('free gate', zone=zone, cells=[player_cell(p) for p in pages])


def walk(pages, cell):
    """Move two independent browsers concurrently using displayed path controls."""
    x,y = cell
    for p in pages:
        if player_cell(p) == tuple(cell):
            continue
        expose(p,'#path-x')
        p.locator('#path-x').fill(str(x))
        p.locator('#path-y').fill(str(y))
        with p.expect_response(ui.BASE+'/api/move') as reply:
            p.locator('#path-go').click()
        assert reply.value.status == 200, (cell, reply.value.json().get('code'))
    for p in pages:
        p.locator(f'#world[data-moving=false][data-cell="{x},{y}"]').wait_for(timeout=120000)


def distance(a,b):
    return max(abs(x-y) for x,y in zip(a,b))


def patrol(p, kind):
    rows = p.locator(f'#monster-list option[data-kind="{kind}"]').evaluate_all(
        'ns=>ns.map(n=>[n.value,n.dataset.cell])')
    return {uid:tuple(map(int,xy.split(','))) for uid,xy in rows}


def locate(pages, sites, zone, kind):
    # Stay in the southern group of #249 homes. The northern #208s can
    # acquire passing players and would invalidate the isolated wound test.
    def safe(cell):
        return kind != 249 or cell[1] >= 90 and cell[0] <= 165

    p = pages[0]
    homes = [c for c in sites[zone,kind] if safe(c)]
    origin = player_cell(p)
    waypoints = []
    while homes:
        point = min(homes,key=lambda c:distance(origin,c))
        homes.remove(point)
        waypoints.append(point)
        origin = point
    for attempt in range(2*len(waypoints)+1):
        origin = player_cell(p)
        visible = patrol(p,kind)
        nearest = min((uid for uid,c in visible.items() if safe(c)),
                      key=lambda uid:distance(origin,visible[uid]), default=None)
        if nearest is None:
            if attempt == len(waypoints):
                p.wait_for_timeout(7000)
            walk(pages, waypoints[attempt % len(waypoints)])
            continue
        # While approaching, a patrol may roam. The lock is taken only
        # once the same live target is in reach for both clients.
        for _ in range(6):
            cells = patrol(p,kind)
            if nearest not in cells or not safe(cells[nearest]):
                break
            walk(pages,cells[nearest])
            positions = [patrol(q,kind).get(nearest) for q in pages]
            if all(c and distance(player_cell(q),c) <= 1 for q,c in zip(pages,positions)):
                return nearest
    raise AssertionError(('no live patrol',zone,kind,player_cell(p)))


def lock(p, kind, enemy, actor):
    battle.choose(p,kind,enemy)
    key = actor if actor in ('all','hero') else 'pet1'
    if p.locator('#battle-panel').get_attribute('data-fighter') != actor:
        p.locator('#field-'+key).click()
    assert p.locator('#battle-panel').get_attribute('data-fighter') == actor
    assert p.locator('#monster-list').input_value() == enemy


def attack(p, kind, enemy, actor):
    fields = dict(action='attack',target=enemy)
    if actor == 'hero':
        fields['action'] = 'hero_attack'
    elif actor != 'all':
        fields = dict(action='pet_attack',target=actor,other=enemy)
    def selected():
        return (p.locator('#monster-list').input_value() == enemy
                and p.locator('#battle-panel').get_attribute('data-fighter') == actor
                and p.locator('#battle-attack').is_enabled())
    for _ in range(5):
        assert selected()
        result = field_order(p,'battle-attack',fields,selected)
        assert result is not None
        if not result.get('code'):
            return result['version']
        assert result['code'] == 'INVALID_TARGET'
        # Pet/hero range and the patrol's position are both checked by Go.
        # Approach only after a definitive non-commit. Keep the same ID.
        with p.expect_response(ui.BASE+'/api/move') as move:
            p.locator('#battle-approach').click()
        assert move.value.status == 200
        p.wait_for_timeout(350)
        world.wait(p,moving='false')
        if actor not in ('all','hero'):
            p.wait_for_timeout(650)
        lock(p,kind,enemy,actor)
    raise AssertionError(('patrol escaped',kind,enemy,actor))


def emergency(p, enemy):
    """Old bound starter bottles are reserved for actual danger in 006."""
    w = state(p)
    if w['game']['target'] != enemy or w['player']['stats']['hp'] >= 48:
        return
    item, = [r for r in bag(w).values() if r['kind'] == 8344 and r.get('bound')]
    uid = item['id']
    select_item(p,uid)
    def needed():
        return (p.locator('#battle-panel').get_attribute('data-target') == enemy
                and battle.health(p)[0] < 48 and p.locator('#item-use').is_enabled()
                and p.locator(f'#game-bag li[data-id="{uid}"] button[aria-pressed=true]').count() == 1)
    if needed():
        result = field_order(p,'item-use',dict(action='use',target=uid),needed)
        if result:
            assert count(state(p),8344,True) == item['qty']-1
            event('consumed', cid=w['player']['id'], item=uid, version=result['version'],
                  kind=8344, prior=item['qty'])
    dismiss(p,only=('bag',))


def watch(pages, kind, enemy, zone, actor, attackers):
    lead = pages[0]
    timeout = time.monotonic()+75
    while enemy in patrol(lead,kind):
        assert time.monotonic() < timeout, ('no settlement',zone,kind,enemy)
        for p in pages:
            assert world.state(p)['map'] == zone and battle.health(p)[0] > 0
        if kind == 249 and battle.health(lead)[0] < 48:
            emergency(lead,enemy)
        if len(attackers) == 1 and lead.locator('#battle-panel').get_attribute('data-target') != enemy:
            # Do not conflate a lost sight line with victory. Reacquire
            # the initial instance if the server stopped a moving attack.
            lead.wait_for_timeout(300)
            if enemy in patrol(lead,kind) and not lead.locator('#battle-panel').get_attribute('data-target'):
                lock(lead,kind,enemy,actor)
                attack(lead,kind,enemy,actor)
                event('same target re-engaged', kill=enemy)
        lead.wait_for_timeout(180)
    for p in pages:
        battle.victory(p,enemy)
        world.wait(p,map=zone,moving='false')


def new_drops(pages, after, seen):
    ground = {}
    for p in pages:
        w = after[p]
        owner = w['player']['id']
        for d in w['drops']:
            uid = d['id']
            if uid in seen or not d['mine']:
                continue
            assert not d['locked'] and uid not in ground
            option = p.locator(f'#drop-list option[value="{uid}"]')
            option.wait_for(state='attached')
            attrs = option.evaluate('o=>({...o.dataset})')
            assert attrs['mine'] == 'true' and attrs['locked'] == 'false'
            assert all(int(attrs[k]) == d[k] for k in ('kind','qty','protected','expires'))
            assert tuple(map(int,attrs['cell'].split(','))) == tuple(d['cell'])
            ground[uid] = dict(owner=owner, **{k:d[k] for k in ('kind','qty','cell','protected','expires')})
    for w in after.values():
        assert {d['id'] for d in w['drops'] if d['id'] not in seen} == set(ground)
        for d in w['drops']:
            if d['id'] in ground:
                same = w['player']['id'] == ground[d['id']]['owner']
                assert d['mine'] == same and d['locked'] != same
    seen.update(ground)
    return ground


class Field:
    def __init__(self, sites, observers=None):
        self.sites = sites
        self.seen = set()
        self.trials = Counter()
        self.observers = observers or {}

    def hunt(self, pages, zone, kind, *, budget, actor='all', together=False, party=None):
        self.trials[zone,kind] += 1
        n = self.trials[zone,kind]
        assert n <= budget, ('budget exhausted',zone,kind,budget)
        event('attempt',zone=zone,kind=kind,n=n,budget=budget)
        for p in pages:
            dismiss(p)
            hp, limit = battle.health(p)
            if hp*5 < limit*4:
                battle.rest(p)
        enemy = locate(pages,self.sites,zone,kind)
        attackers = pages if together else pages[:1]
        for p in attackers:
            lock(p,kind,enemy,actor)
        if actor not in ('all','hero'):
            pages[0].wait_for_timeout(900)
        before = {p:state(p) for p in pages}
        for w in before.values():
            assert w['map'] == zone and not w['game']['auto'] and not w['game']['rest']
            assert not {d['id'] for d in w['drops']}-self.seen
        target_hp = {}
        if zone=='023':
            # Each observer sees a fresh, identical spawn before either order.
            for p,w in before.items():
                monster, = [r for r in w['monsters'] if r['id']==enemy]
                assert monster['kind']==kind and monster['hp']==monster['max_hp']
                shown = p.locator(f'#monster-list option[value="{enemy}"]').get_attribute('data-hp')
                assert int(shown)==monster['hp']
                target_hp[w['player']['id']] = monster['hp']
            assert len(target_hp)==2 and len(set(target_hp.values()))==1
        orders = {before[p]['player']['id']:attack(p,kind,enemy,actor) for p in attackers}
        watch(pages,kind,enemy,zone,actor,attackers)
        after = {p:state(p) for p in pages}
        changes = {}
        for p in pages:
            old, new = before[p], after[p]
            hero = old['player']
            cid = hero['id']
            assert new['player']['id'] == cid and new['map'] == zone
            deployed = [i for i,d in petmap(old).items() if d['place']=='team' and d['hp']>0]
            assert len(deployed) <= 1
            if deployed:
                assert petmap(new)[deployed[0]]['hp'] > 0
            data = dict(level=hero['level'], xp=int(new['player']['experience'])-int(hero['experience']),
                        gp=cash(new)[0]-cash(old)[0], pet=deployed[0] if deployed and actor!='hero' else '')
            assert cash(new)[1] == cash(old)[1] and data['xp'] >= 0 and data['gp'] >= 0
            changes[cid] = data
        eligible = [i for i,v in changes.items() if v['gp']]
        assert set(eligible) <= set(orders)
        assert sum(v['gp'] for v in changes.values()) == checks.SOURCES[zone,kind][3]
        assert 1 <= len(eligible) <= (2 if party and together else 1)
        hits = {before[p]['player']['id']:list(self.observers[p].hits.get(enemy,{}).values())
                for p in pages if p in self.observers}
        if together:
            assert all(hits[i] for i in eligible), ('missing own hit evidence',kind,enemy,hits)
            if party:
                assert set(eligible) == {i for i,rows in hits.items() if rows}
        ground = new_drops(pages,after,self.seen)
        event('quarry',zone=zone,kind=kind,n=n,kill=enemy,orders=orders,ground=ground,
              changes=changes,hits=hits,eligible=eligible,initial=target_hp,
              group=party['id'] if party else '',
              revision=party['version'] if party else 0, mode=party['mode'] if party else 'round')
        if zone=='023':
            checks.verify_strikes(world.events[-1])
        return world.events[-1]


def by_kind(fight, kind):
    return [uid for uid,d in fight['ground'].items() if d['kind']==kind]


def select_drop(p, uid, row):
    dismiss(p)
    walk_to(p,row['cell'])
    expose(p,'#drop-list')
    p.locator('#drop-list').select_option(uid)
    assert p.locator('#drop-list').input_value() == uid


def collected(p, before, fight, uid, version, *, race=False):
    after = state(p)
    d = fight['ground'][uid]
    kind, cid = d['kind'], before['player']['id']
    assert after['game']['version'] == version == before['game']['version']+1
    assert cash(after) == cash(before)
    assert not after['game']['auto'] and not any(r['id']==uid for r in after['drops'])
    assert not p.locator(f'#drop-list option[value="{uid}"]').count()
    if kind > 100000:
        assert bag(before) == bag(after)
        item, = set(petmap(after))-set(petmap(before))
        core = petmap(after)[item]
        assert core['petrified'] and core['kind'] == kind-100000 and core['place'] == 'pocket'
    else:
        assert petmap(before) == petmap(after)
        old, current = bag(before), bag(after)
        item, = [i for i,v in current.items() if old.get(i) != v]
        gained = current[item]
        bound = kind in checks.PERSONAL or kind == 8178
        assert gained['kind'] == kind and gained.get('bound',False) == bound
        if item in old:
            old[item] = dict(old[item],qty=old[item]['qty']+1)
        else:
            assert gained['qty'] == 1
            old[item] = gained
        assert old == current
        if kind == 8178:
            expires = gained['expires_at']
            assert before['game']['economy']['now_ms'] <= expires-86400000 <= after['game']['economy']['now_ms']
    event('claimed', cid=cid, drop=uid, kill=fight['kill'], kind=kind, version=version, item=item, race=race)
    return item


def collect(p, fight, uid, *, replay=False):
    d = fight['ground'][uid]
    select_drop(p,uid,d)
    before = state(p)
    assert before['player']['id'] == d['owner']
    ui.shot(p,f'pick-{d["kind"]}-{fight["n"]}')
    receipt = submit(p,'drop-pickup',action='pickup',target=uid,replay=replay)
    rendered(p,receipt['version'])
    return collected(p,before,fight,uid,receipt['version'])
