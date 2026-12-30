"""S19D. Visit the six original town centers with one fresh character and no injected assets."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tests.e2e.items import read_ledger
from tests.e2e.items.controls import (
    bag, begin, cash, event, player, reconcile, save, stack, state, ui, world,
)
from tests.e2e.town import journey, recovery, rounds_audit as audit, rounds_visit as visit, scene
from tests.e2e.windows import dismiss


def first(p, book):
    visit.vault(p, '057', book)
    for i in (57, 33, 10, 80, 90, 32, 9, 91):
        visit.shop(p, i)
    visit.workshop(p, 'maker:48')
    visit.assistant(p, 17)
    visit.shop(p, 77)
    visit.assistant(p, 16)
    journey.journey(p, 283, '111')
    visit.shop(p, 56)
    visit.vault(p, '111', book)
    visit.assistant(p, 25)
    visit.shop(p, 66)
    visit.home(p, 75)
    journey.station(p, '057')
    # Set the north and south 057 agents on separate returns. Both must
    # change a non-057 home so the second one is not just a same-home refusal.
    visit.home(p, 3)


def coast(p, book):
    journey.journey(p, 283, '091')
    journey.journey(p, 282, '067')
    visit.shop(p, 61)
    visit.workshop(p, 'maker:50')
    for i in (82, 34, 14, 55):
        visit.shop(p, i)
    visit.vault(p, '067', book)
    visit.assistant(p, 21)
    visit.home(p, 7)
    journey.scroll(p, 431, audit.HOMES['057'])
    assert state(p)['game']['home'] == audit.HOMES['067']
    visit.home(p, 2)


def inland(p, book):
    for city in ('057', '003', '017'):
        journey.gate(p, city)
    for i in (58, 11, 29, 52):
        visit.shop(p, i)
    visit.assistant(p, 18)
    visit.workshop(p, 'maker:49')
    visit.vault(p, '059', book)
    visit.home(p, 4)
    for city in ('059', '023', '014', '025'):
        journey.gate(p, city)
    for i in (13, 31, 54, 60):
        visit.shop(p, i)
    visit.vault(p, '063', book)
    visit.assistant(p, 20)
    visit.home(p, 6)


def last(p, book):
    # The 052, 050 and 066 legs use the same intermediate waypoints as
    # the isolated s19b route. Any lost HP or combat receipt fails this run.
    for city in ('063', '052', '050', '066'):
        journey.gate(p, city)
    for i in (12, 30, 53):
        visit.shop(p, i)
    visit.vault(p, '060', book)
    visit.shop(p, 59)
    visit.assistant(p, 19)
    visit.home(p, 5)


def inventory(p, book):
    w = state(p)
    assert cash(w) == (414, 414) and not bag(w, vault=True) and not w['game']['pets']['list']
    assert journey.position(w) == w['game']['home'] == audit.HOMES['060']
    items = list(bag(w).values())
    assert all(i['bound'] for i in items) and len({i['kind'] for i in items}) == len(items)
    assert {r['kind']: r['qty'] for r in items} == {
        8344: 4, 3316: 1, 8593: 92, 8115: 10, 250: 1, 806: 1, 807: 1, 434: 1, 4366: 2, 4368: 2,
    }
    assert stack(w, 3316, True)['id'] == book
    pages = {b['quest'] for b in w['game']['pets']['books'] if b['read']}
    assert pages == {v[1] for v in audit.BOOKS.values()}


def checkpoint(p, label, start, book):
    inventory(p, book)
    snap = recovery.snapshot(p)
    save(label + '.json', [snap])
    cid = snap['hero']['id']
    ledger = reconcile([snap], 'before-ledger.json' if label == 'before' else 'ledger.json')
    assert list(ledger) == [cid]
    deaths, fees = read_ledger.settlements([cid]), recovery.revival_rows([cid])
    prefix = 'before-' if label == 'before' else ''
    save(prefix + 'deaths.json', deaths)
    save(prefix + 'revivals.json', fees)
    assert not deaths and not fees
    totals = audit.verify(world.events, ledger, start, book)
    event(label + ' restart', **totals)
    return snap, ledger, totals


def restart(p, start, book):
    snap, ledger, totals = checkpoint(p, 'before', start, book)
    subprocess.run(['server/s1', 'restart', 'e2e'], check=True, timeout=120)
    with p.expect_response(ui.BASE+'/api/state') as old:
        p.reload()
    assert old.value.status == 401
    ui.phase(p, 'offline')
    assert ui.login(p, 'A')[0] == snap['hero']
    world.enter(p, ui.NAMES[0], snap['hero']['id'], '060')
    restored, after, final = checkpoint(p, 'after', start, book)
    assert restored == snap and after == ledger and final == totals
    ui.shot(p, 'all-towns-relogin')
    ui.logout(p)
    for k in ('npc-text', 'npc-options', 'npc-quantity-name', 'bank-balance', 'vault-gold'):
        node = p.locator('#'+k)
        assert not node.text_content() and not node.get_attribute('title')
    assert not ui.errors, ui.errors
    event('rounds complete', statuses=[401], start=start, book=book)
    save('report.json', dict(events=world.events, saved=[restored], totals=totals))


def run(browser):
    begin('s19d')
    journey.sources()
    catalog = json.loads((ROOT/'server/content/v010.json').read_bytes())['catalog']
    audit.source_check(scene.people(), catalog)
    p = player(browser, 0, rabbit=False)
    origin = state(p)
    assert journey.position(origin) == origin['game']['home'] == audit.HOMES['057']
    start, book = origin['game']['version'], stack(origin, 3316, True)['id']
    event('rounds start', start=start, book=book)
    segments = [(first, '057', 31, 497), (coast, '057', 49, 487),
                (inland, '063', 73, 404), (last, '060', 83, 414)]
    for segment, city, receipts, bound in segments:
        segment(p, book)
        dismiss(p)
        w = state(p)
        assert w['player']['level'] == 1 and w['player']['stats'] == origin['player']['stats']
        assert w['player']['id'] == origin['player']['id'] and not w['game']['auto']
        assert journey.position(w) == w['game']['home'] == audit.HOMES[city]
        assert w['game']['version'] == start + receipts
        assert cash(w) == (bound, bound)
        event('round segment', segment=segment.__name__, map=w['map'], cell=w['player']['cell'],
              version=w['game']['version'], balance=cash(w))
    restart(p, start, book)


if __name__ == '__main__':
    world.main(run)
