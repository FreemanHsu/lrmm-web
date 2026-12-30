"""S20C. One unseeded adventurer obtains the sample before accepting #144."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.core_story import fieldwork, ledger, rules
from tests.e2e.core_story.visits import visit
from tests.e2e.items import medicine
from tests.e2e.items.controls import (
    bag, begin, event, petmap, player, stack, state, ui, world,
)
from tests.e2e.story.durable import Run
from tests.e2e.windows import dismiss, expose


def run(browser):
    begin('s20c')
    sites = rules.sources()
    hunt = fieldwork.Hunts(sites)
    orders = Run()
    p = player(browser, 0, rabbit=False)
    w = state(p)
    assert not petmap(w) and not w['game']['auto'] and w['player']['experience'] == '0'
    assert not w['game']['quests']['states'] and not bag(w, vault=True)
    assert len(bag(w)) == 6
    visit(p, orders, 138, 'start')
    visit(p, orders, 143, 'start')
    fieldwork.travel(p, '003', '017', '059')
    visit(p, orders, 145, 'start')
    box = stack(state(p), 4423, True)['id']
    fieldwork.travel(p, '023', '014', '025', '063')
    assert stack(state(p), 4423, True)['id'] == box
    visit(p, orders, 145, 'finish')
    assert state(p)['player']['experience'] == '8000'
    fieldwork.train(p)

    fieldwork.travel(p, '025')
    hides = hunt.gather(p, 101)
    fieldwork.travel(p, '014', '023')
    bat = hunt.gather(p, 61)
    medicine.home(p)
    visit(p, orders, 143, 'finish', spent=bat)
    visit(p, orders, 144, 'start', underlevel=True)
    visit(p, orders, 138, 'finish')
    fieldwork.provision(p)

    fieldwork.travel(p, '003', '017', '059', '023', '014', '025', '063', '002')
    hunt.practice(p)
    fieldwork.travel(p, '063', '025', '015')
    sample = hunt.gather(p, 497)
    medicine.home(p)
    home = state(p)
    assert not petmap(home) and not home['game']['quests']['states'].get('144')
    assert stack(home, 4436, True)['id'] == sample
    assert stack(home, 4418, True)['id'] == hides
    visit(p, orders, 139, 'start')
    rabbit = visit(p, orders, 139, 'finish')
    assert state(p)['player']['level'] == 20
    visit(p, orders, 144, 'start')
    dragon = visit(p, orders, 144, 'finish')
    assert {rabbit, dragon} == set(petmap(state(p)))
    visit(p, orders, 109, 'start')
    trial = visit(p, orders, 109, 'finish', spent=dragon)
    final = state(p)
    assert {rabbit, trial} == set(petmap(final)) and dragon not in petmap(final)
    assert len({bat, rabbit, dragon, trial}) == 4
    event('story trial', sample=sample, bat=bat, hides=hides, rabbit=rabbit, dragon=dragon,
          trial=trial, species=petmap(final)[trial]['kind'], version=final['game']['version'])
    dismiss(p)
    expose(p, '#pet-list')
    p.locator('#pet-list').select_option(value=trial)
    assert p.locator('#pet-list').input_value() == trial
    assert not p.locator('#pet-list option[data-kind="29"]').count()
    assert rules.RANDOM[petmap(final)[trial]['kind']] in p.locator('#pet-list option:checked').text_content()
    ui.shot(p, 'after-trial')
    orders.restart([p], ledger.verify)


if __name__ == '__main__':
    world.main(run)
