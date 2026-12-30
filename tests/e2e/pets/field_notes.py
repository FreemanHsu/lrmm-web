"""Read both new field notes, collect four natural cores and breed both ways home."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.pets import chain
from tests.e2e.windows import counter, dismiss

pets, battle, market, world, ui = chain.pets, chain.battle, chain.market, chain.world, chain.ui
command, record = battle.command, world.record
ART = ROOT / 'var/field-notes/browser'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART

ROUTES = {
    21: [(164, 213), (152, 191), (135, 220), (121, 223), (104, 199), (89, 187),
         (96, 179), (85, 172), (77, 210), (65, 222), (52, 206), (55, 197)],
    216: [(175, 204), (197, 202), (220, 191), (206, 191), (210, 204), (199, 222),
          (207, 176), (209, 159), (216, 150), (191, 167), (199, 157)],
    257: [(92, 213), (101, 210), (115, 201), (132, 197), (150, 187), (147, 181),
          (165, 173), (120, 179), (105, 167), (85, 184), (86, 168), (117, 161)],
}


def read_notes(p):
    chain.assistant(p)
    p.locator('#pet-books').click()
    before = market.gold(p)
    for key, main, sub, name, fee in [(-10, 208, 21, '马尔伊诺', 260), (-11, 257, 216, '牛牛龟', 300)]:
        p.locator('#dex-volumes').select_option(str(key))
        command(p, 'dex-read')
        p.locator(f'#dex-records li[data-key="{main}+{sub}"] button').click()
        assert not p.locator(f'#dex-records li[data-key="{sub}+{main}"]').count()
        assert p.locator('#dex-pair').is_disabled()
        text = p.locator('#pet-lineage').inner_text()
        assert name in text and str(fee) in text
        record('note', key=key, text=text)
        ui.shot(p, f'note-{main}')
    assert before == market.gold(p) and not pets.roster(p)
    dismiss(p)


def travel(p, zone):
    dismiss(p)
    world.nav(p, zone)
    world.wait(p, map=zone, moving='false')
    record('arrival', zone=zone, cell=world.state(p)['cell'])


def verify(cid, children):
    events = world.events
    rows = chain.settlements(cid, ART)
    ledger = json.loads((ART/'ledger.json').read_text())[cid]
    assert len(rows) == ledger['kills'] == sum(e['action']=='fight' for e in events)
    assert sum(r['xp'] for r in rows) == int(ledger['experience'])
    picked = [r for r in rows if r['picked']]
    assert [r['species'] for r in picked] == [257, 216, 21, 208]
    assert [r['zone'] for r in picked] == ['006','006','023','006']
    assert [e['drop'] for e in events if e['action']=='ground'] == [r['drop'] for r in picked]
    assert [e['core']['id'] for e in events if e['action']=='pocket'] == [r['pet'] for r in picked]
    assert all(r['version'] < r['picked'] < r['retired'] and not r['ground'] for r in picked)
    assert ledger['picks'] == 4
    attempts = [e for e in events if e['action']=='fusion']
    assert len(attempts) == len(ledger['techniques']) and all(e['replay'] for e in attempts)
    costs = 0
    result = {}
    for k, (i, j, fee) in enumerate([(0, 1, 300), (3, 2, 260)]):
        main, sub = picked[i]['pet'], picked[j]['pet']
        group = [e for e in attempts if e['main']==main]
        assert 1 <= len(group) <= 3 and [e['turn'] for e in group] == list(range(1, len(group)+1))
        assert all(e['sub']==sub and '技艺 2' in e['quote'] for e in group)
        assert all(not e['product'] for e in group[:-1]) and group[-1]['product']['id']==children[k]
        assert group[-1]['product']['kind']==str((259, 269)[k])
        assert group[-1]['product']['level']==str((25, 26)[k])
        assert [e['before']-e['after'] for e in group] == [fee]+[fee//4]*(len(group)-1)
        for e in group:
            charge = e['before'] - e['after']
            costs += charge
            origin = next(x for x in ledger['techniques'] if x['version'] in
                          {g['version'] for g in ledger['gp'] if g['delta']==-charge and g['balance_after']==e['after']})
            changes = [r for r in ledger['pets'] if r['version']==origin['version']]
            if e['product']:
                assert {r['pet_id'] for r in changes if r['current_state'] is None} == {main, sub}
                assert [r['pet_id'] for r in changes if r['prior'] is None] == [children[k]]
            else:
                assert not changes
        result[group[-1]['product']['kind']] = dict(attempts=len(group), total=fee+(len(group)-1)*fee//4)
    assert not ledger['state'].get('mix_miss')
    assert all(ledger['state']['recipe_dex'][key] for key in ('257+216','208+21'))
    assert sum(g['delta'] for g in ledger['gp'] if g['delta'] < 0)==-(costs+4*30+30+12*20)
    assert int(ledger['wallet']) == 1000+sum(r['gp'] for r in rows)-costs-4*30-30-12*20
    result.update(kills=len(rows), wallet=ledger['wallet'], charges=costs, xp=ledger['experience'])
    (ART/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    record('field notes reconciled', **result)


def run(browser):
    p = world.page(browser)
    assert ui.login(p, 'A') == []
    cid = ui.create(p, 0)
    world.enter(p, ui.NAMES[0], cid)
    record('new hero', chrome=browser.version)
    market.starter(p, 0)
    command(p, 'game-auto')
    counter(p)
    market.basket(p, 2, 1)
    command(p, 'buy-submit')
    market.panel(p, False)
    read_notes(p)
    command(p, 'pet-grant-85')
    starter = pets.roster(p)[0]['id']
    pets.pet(p, starter, 'team', 0)
    chain.depart(p)
    ranged = chain.hunt(p, 257, starter, patrol=ROUTES[257])
    dog = chain.hunt(p, 216, starter, patrol=ROUTES[216])
    chain.return_to_town(p, [ranged, dog])
    turtle = chain.mix(p, ranged, dog, 259, 300, replay=True)
    pets.pet(p, turtle, 'team', 1)
    counter(p)
    market.basket(p, 0, 12)
    command(p, 'buy-submit')
    market.panel(p, False)
    battle.rest(p)
    chain.depart(p)
    travel(p, '023')
    cat = chain.hunt(p, 21, starter, zone='023', patrol=ROUTES[21])
    travel(p, '006')
    bandit = chain.hunt(p, 208, starter)
    # Exceptionally early drops can leave too little GP for a third attempt.
    while market.gold(p)<450:
        chain.prepare(p, 208)
        pets.find_patrol(p, 208, chain.ROUTES[208][:])
        battle.victory(p, chain.field_attack(p, 208))
    chain.return_to_town(p, [bandit, cat])
    child = chain.mix(p, bandit, cat, 269, 260, replay=True)
    pets.pet(p, child, 'team', 2)
    assert {q['id'] for q in pets.roster(p) if q['place']=='team'} == {starter, turtle, child}
    ui.shot(p, 'both-children')
    pets.restart([p], [cid], ART)
    verify(cid, [turtle, child])


if __name__ == '__main__':
    world.main(run)
