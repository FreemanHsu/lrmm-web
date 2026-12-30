"""S19C. Hunt a real pass; visit every floating stone and both sentries on the same ticket."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.items import checks as items, field, journey as hunts, medicine, read_ledger
from tests.e2e.items.controls import (
    bag, begin, cash, count, event, petmap, player, preview, reconcile, reject,
    save, snapshot, stack, state, ui, world,
)
from tests.e2e.town import checks, counter, journey, recovery, scene
from tests.e2e.windows import dismiss

# Independent landing anchors, in source floor order. The return to 103 is
# a real eighth ride, not the initial transfer from the 057 guide.
CELLS = [(118, 129), (117, 128), (117, 129), (117, 130),
         (117, 130), (117, 131), (117, 131), (117, 131)]
CYCLE = [(1137+i, str(103+i), str(103+(i+1)%8), CELLS[(i+1)%8]) for i in range(8)]
SHELVES = {1188+i:size for i, size in enumerate((3,19,22,40,42,42,44,44))}
TO_TOWER = (283, '057', '103', CELLS[0])
TO_COURT = (283, '057', '096', (94, 55))
RETURN = (1150, '096', '035', (133, 192))
ENTER = (1149, '035', '096', (94, 55))
ROUTE = [TO_TOWER, TO_COURT, RETURN, TO_TOWER, *CYCLE, TO_COURT, RETURN, ENTER]


def pass_required(n):
    return 1137 <= n <= 1144 or n == 1149


def check_sources(people):
    for number, src, dest, cell in ROUTE:
        contact = people[f'guide:{number}']
        assert contact['map'] == src
        assert contact.get('item', 0) == (8178 if pass_required(number) else 0)
        route, = [d for d in contact['choices'] if d['map'] == dest]
        assert route['cell'] == list(cell) and route['layer'] == 254
        if 1137 <= number <= 1144:
            assert len(contact['choices']) == 7 and {d['map'] for d in contact['choices']} == {
                str(i) for i in range(103, 111)} - {src}
            shop = people[f'merchant:{number+51}']
            assert shop['map'] == src and len(shop['lines']) == SHELVES[number+51]
        if number == 283:
            assert [x['map'] for x in contact['choices']] == ['111', '103', '091', '095', '096', '099']


def assert_ticket(w, uid, deadline, stored=False):
    t = stack(w, 8178, True, vault=stored)
    assert uid == t['id'] and t['qty'] == 1 and deadline == t['expires_at'] > w['game']['economy']['now_ms']
    assert uid not in bag(w, vault=not stored)


def transfer(p, route, uid, deadline, *, stored=False):
    number, src, dest, cell = route
    target, branch = f'guide:{number}', 'to:'+dest
    key = uid if pass_required(number) else ''
    fields = dict(action='journey', npc=target, target=dest, key=key, price='0', confirm=True)
    w = scene.visit(p, target, branch)
    assert_ticket(w, uid, deadline, stored)
    assert w['map'] == src
    revision = w['game']['contact']['revision']
    with preview(p, f'{target} to {dest}'):
        text = p.locator('#npc-text').inner_text()
        assert dest in text and ','.join(map(str, cell)) in text and '0 GP' in text
        if key:
            assert '保留' in text and '通行证' in text
        p.locator('#journey-submit:enabled').wait_for()
        ui.shot(p, f'confirm-{number}-{dest}-'+str(revision))
        journey.cancel(p, target, revision)
    reject(p, 'STALE_NPC', contact_revision=revision, **fields)
    w = scene.visit(p, target, branch)
    rev = w['game']['contact']['revision']
    assert rev > revision
    if key:
        reject(p, 'PASS_REQUIRED', contact_revision=rev, **dict(fields, key=''))
        reject(p, 'PASS_REQUIRED', contact_revision=rev, **dict(fields, key=stack(w, 431, True)['id']))
    else:
        reject(p, 'INVALID_TARGET', contact_revision=rev, **dict(fields, key=uid))
    before = snapshot(p)
    ack = scene.write(p, 'journey-submit', proof=dict(destination=dest, ticket=key),
                      lost=number in (1144, 1149), **fields)
    now = journey.arrive(p, dict(map=dest, cell=list(cell), layer=254), before)
    assert dest in ack['result'] and '免费' in ack['result']
    assert ('保留通行证' in ack['result']) == bool(key)
    assert cash(w) == cash(now) and petmap(w) == petmap(now)
    assert bag(w) == bag(now) and bag(w, vault=True) == bag(now, vault=True)
    assert_ticket(now, uid, deadline, stored)


def no_departure(p, uid, deadline):
    n = 'guide:1137'
    w = scene.visit(p, n, 'to:104')
    assert_ticket(w, uid, deadline, True)
    rev = w['game']['contact']['revision']
    with preview(p, 'stored pass cannot travel'):
        assert '仓库' in p.locator('#npc-text').inner_text()
        assert not p.locator('#journey-submit').count()
        ui.shot(p, 'stored-pass')
    reject(p, 'PASS_REQUIRED', npc=n, action='journey', key=uid, contact_revision=rev,
           target='104', price='0', confirm=True)
    journey.cancel(p, n, rev)


def refused_at_gate(p, uid, deadline):
    target = 'guide:1149'
    opened = scene.menu(p, target)
    rev = opened['revision']
    assert_ticket(state(p), uid, deadline, True)
    with preview(p, 'the sentry cannot accept a stored pass'):
        with scene.contact(p, 'close', target) as close, scene.contact(p, 'choose', target) as choice:
            scene.option(p, target, 'to:096').click()
        assert choice.value.status == 409 and choice.value.json()['code'] == 'PASS_REQUIRED'
        assert choice.value.request.post_data_json['contact_revision'] == rev
        assert close.value.status == 200 and close.value.request.post_data_json['contact_revision'] == rev
        assert close.value.json()['closed']
        p.locator('#window-npc').wait_for(state='hidden')
        p.locator('#npc-notice').filter(has_text='通行证').wait_for()
        scene.ended(p, rev)
        ui.shot(p, 'sentry-refusal')
    reject(p, 'STALE_NPC', npc=target, action='journey', key=uid, contact_revision=rev,
           target='096', price='0', confirm=True)


def tower(p, uid, deadline):
    scene.visit(p, 'storage', 'storage')
    counter.store(p, uid)
    assert_ticket(state(p), uid, deadline, True)
    dismiss(p)
    transfer(p, TO_TOWER, uid, deadline, stored=True)
    no_departure(p, uid, deadline)
    medicine.home(p)
    transfer(p, TO_COURT, uid, deadline, stored=True)
    transfer(p, RETURN, uid, deadline, stored=True)
    refused_at_gate(p, uid, deadline)
    medicine.home(p)
    scene.visit(p, 'storage', 'storage')
    counter.store(p, uid, take=True)
    dismiss(p)
    transfer(p, TO_TOWER, uid, deadline)
    for route in CYCLE:
        npc = f'merchant:{route[0]+51}'
        w = scene.visit(p, npc, 'buy')
        with preview(p, npc):
            counter.shelf(p, npc)
            assert_ticket(w, uid, deadline)
            ui.shot(p, npc.replace(':', '-'))
            dismiss(p)
            assert p.locator('#window-shop').is_hidden()
        # Each merchant is immediately followed by that floor's stone.
        transfer(p, route, uid, deadline)
    medicine.home(p)
    for route in [TO_COURT, RETURN, ENTER]:
        transfer(p, route, uid, deadline)


def verify(events, ledger, deaths, uid, deadline):
    (cid, row), = ledger.items()
    counts = checks.verify_contacts(events, ledger)
    trips = [e for e in events if e['action'] == 'write' and e['operation'] == 'journey']
    assert len(trips) == len(ROUTE) == 15
    assert sum(bool(t['ticket']) for t in trips) == 9
    log = [a for a in row['adventure'] if a['reason'] == 'journey']
    assert len(log) == len(trips) and not any(a['reason'] in ('passage','travel') for a in row['adventure'])
    for route, order, db in zip(ROUTE, trips, log):
        number, origin, target, cell = route
        assert order['npc'] == f'guide:{number}'
        assert order['ticket'] == (uid if pass_required(number) else '')
        assert order['version'] == db['version'] and order['destination'] == db['destination'] == target
        assert db['origin'] == origin and (db['cell_x'], db['cell_y']) == cell
        assert db['prior'] == db['current_state']
        for section in ('gp','items','pets','pet_progress'):
            assert not checks.changes(row[section], order['version'])
    shops = [e for e in events if e['action'] == 'grid']
    assert [(e['npc'], e['length']) for e in shops] == [(f'merchant:{i}', size) for i,size in SHELVES.items()]
    fights = {e['kill']:e for e in events if e['action'] == 'journey hunt'}
    claimed, = [e for e in events if e['action'] == 'claimed']
    assert claimed['item'] == uid and claimed['kind'] == 8178
    assert len(fights) == row['kills'] == len(deaths) == len({d['id'] for d in deaths}) > 0
    assert row['picks'] == 1 and set(fights) == {r['id'] for r in deaths}
    seen = set()
    for death in deaths:
        hit = fights[death['id']]
        s, = death['shares']
        assert hit['zone'] == '023' and s['species'] == hit['kind'] == 125
        assert hit['cid'] == cid == death['killer'] == str(s['character_id'])
        assert s['members'] == [cid] and s['kill_id'] == hit['kill']
        assert not s['forfeit_gp'] and not s['forfeit_xp'] and not s['pet_xp'] and not s['team_id']
        assert s['version'] == death['version'] == hit['version'] >= hit['order']
        assert s['gp'] == s['base_gp'] == hit['gp'] == 26
        assert s['hero_xp'] == s['base_xp'] == hit['xp']
        items.verify_drops(hit, death, ledger, {claimed['drop']:claimed}, seen)
    assert claimed['drop'] in seen
    moves = [r for r in row['items'] if r['item_id'] == uid]
    assert [m['current_state']['place'] for m in moves] == ['bag','vault','bag']
    assert all(r['current_state']['expires_at'] == deadline and r['current_state']['bound'] for r in moves)
    assert sum(e['delta'] for e in row['gp']) == 1000+26*len(deaths)
    assert row['state']['bound_gold'] == 1000
    assert all(int(a['xp']) == sum(h['xp'] for h in fights.values()) for a in log)
    return dict(kills=len(fights), grids=len(shops), slots=256, transfers=len(trips), checks=9,
                gp=1000+26*len(deaths), fee=0, pickups=1, unchanged_deadline=deadline,
                writes=counts, receipts=row['receipts'])


def deliver(p, uid, deadline):
    saved = recovery.snapshot(p)
    assert saved['hero']['map'] == '096' and saved['home'] == checks.DEFAULT
    cid = saved['hero']['id']
    save('before.json', [saved])
    ledger = reconcile([saved], 'before-ledger.json')
    deaths = read_ledger.settlements([cid])
    save('before-deaths.json', deaths)
    totals = verify(world.events, ledger, deaths, uid, deadline)
    assert cash(state(p)) == (totals['gp'], 1000)
    assert not recovery.revival_rows([cid])
    event('before restart', **totals)
    subprocess.run(['server/s1','restart','e2e'], check=True, timeout=120)
    with p.expect_response(ui.BASE+'/api/state') as expired:
        p.reload()
    assert expired.value.status == 401
    ui.phase(p, 'offline')
    assert ui.login(p,'A')[0] == saved['hero']
    world.enter(p, ui.NAMES[0], cid, '096')
    after = recovery.snapshot(p)
    assert after == saved
    save('after.json', [after])
    assert_ticket(state(p), uid, deadline)
    assert reconcile([after], 'ledger.json') == ledger
    final = read_ledger.settlements([cid])
    save('deaths.json', final)
    assert totals == verify(world.events, ledger, final, uid, deadline)
    ui.shot(p, 'sentry-relogin')
    ui.logout(p)
    event('after restart', **totals)
    save('report.json', dict(saved=[after], events=world.events, totals=totals))


def run(browser):
    sites = begin('s19c')
    check_sources(scene.people())
    p = player(browser, 0, rabbit=False)
    field.travel([p], '003', '006', '023')
    uid = hunts.find(p, sites, set(), 125)
    deadline = bag(state(p))[uid]['expires_at']
    medicine.home(p)
    tower(p, uid, deadline)
    assert count(state(p), 8593, True) == 95
    deliver(p, uid, deadline)


if __name__ == '__main__':
    world.main(run)
