"""S20b. Start with Derby, hand the same pearls to the tree, deliver fruit, reach Eva."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tests.e2e.items import field, medicine
from tests.e2e.items.controls import (
    bag, begin, cash, event, player, preview, snapshot, stack, state, ui, world,
)
from tests.e2e.story import dialogue, hunt, tree_ledger, wild
from tests.e2e.story.durable import Run
from tests.e2e.story.rules import FRUIT, PEARLS, PLACES, same
from tests.e2e.town import counter, journey, scene
from tests.e2e.windows import dismiss, player_cell, talk, walk_to


def legacy(p, q):
    # The old tree shares its approach with the first blessing mission.
    # Opening the wrong person's dialog must not count as visiting the tree.
    target = 'quest:' + str(q)
    zone, foot, dest = PLACES[210] if q == 1 else ('017', [33, 134], [34, 136])
    dismiss(p)
    walk_to(p, dest)
    w = state(p)
    assert w['map'] == zone
    if q == 2:
        assert all(r['near'] for r in w['game']['quests']['rows'] if r['id'] in (2, 104))
    with preview(p, 'old entrance ' + target):
        talk(p, target, foot)
        assert p.locator('#quest-list').input_value() == str(q)
        now = scene.selected(p, target, 'quest')
    dialogue.unchanged(w, now)
    ui.shot(p, 'story-old-' + target[-1] + '-' + str(w['game']['version']))
    return now


def pearls(p, run, fights):
    dialogue.card(p, 1, 'prologue')
    run.commit(p, legacy(p, 1), legacy=True)
    field.travel([p], '003')
    for kind in (149, 201, 252):
        fights.gather(p, kind)
    medicine.home(p)
    checked = run.commit(p, legacy(p, 1), legacy=True)
    for k in PEARLS:
        assert stack(checked, k, True)['id'] == fights.held[k]
    offer = dialogue.prompt(p, 3, 210, 'start')
    assert '代递' in p.locator('#npc-text').inner_text() or '代递' in dialogue.station(offer, 3, 210)['label']
    run.commit(p, offer)
    field.travel([p], '003', '017')
    paid = run.commit(p, legacy(p, 2), lost=True, legacy=True)
    assert not {fights.held[k] for k in PEARLS} & bag(paid).keys()
    assert dialogue.station(paid, 2, 251)['mode'] == 'finish'
    run.restart([p], tree_ledger.verify, phase='paid')


def collect_materials(p, run, fights):
    none = dialogue.prompt(p, 2, 251, 'finish')
    run.commit(p, none, denied='QUEST_MATERIAL')
    # Minimum Lv3 for the first owl fight. No pet share or unrelated errands.
    while state(p)['player']['level'] < 3:
        fights.fight(p, 244)
    field.travel([p], '059', '023')
    fights.gather(p, 197)
    field.travel([p], '059', '017')
    leaf = dialogue.prompt(p, 2, 251, 'finish')
    assert stack(leaf, 357, True)['id'] == fights.held[357]
    ui.shot(p, 'story-leaf')
    grown = run.commit(p, leaf)
    assert dialogue.station(grown, 2, 251)['step'] == 'ask'
    assert '10' not in grown['game']['quests']['flags']
    field.travel([p], '003', '006')
    for kind in (249, 194):
        fights.gather(p, kind)
    medicine.home(p)
    fruit = dialogue.prompt(p, 3, 210, 'finish')
    for k in (*FRUIT, 362):
        assert stack(fruit, k, True)['id'] == fights.held[k]
    run.commit(p, fruit, denied='QUEST_PREREQUISITE')
    scene.visit(p, 'storage', 'storage')
    counter.store(p, fights.held[358])
    dismiss(p)


def commission(p, run, fights):
    field.travel([p], '003', '017')
    dialogue.cancel(p, dialogue.prompt(p, 2, 251, 'step'))
    agreed = dialogue.prompt(p, 2, 251, 'step')
    assert '再问' in p.locator('#story-submit').inner_text()
    ui.shot(p, 'story-tree-ask')
    told = run.commit(p, agreed, lost=True)
    assert dialogue.station(told, 2, 251)['mode'] == 'look'
    dialogue.cancel(p, dialogue.prompt(p, 2, 251, 'look'))
    medicine.home(p)
    short = dialogue.prompt(p, 3, 210, 'finish')
    assert stack(short, 358, True, vault=True)['id'] == fights.held[358]
    assert '请取出' in p.locator('#story-cost').inner_text()
    run.commit(p, short, denied='QUEST_MATERIAL')
    scene.visit(p, 'storage', 'storage')
    counter.store(p, fights.held[358], take=True)
    dismiss(p)
    w = dialogue.prompt(p, 3, 210, 'finish')
    dialogue.refuse(p, 'CONFIRM_QUEST', 'unconfirmed fruit', confirm=False)
    ui.shot(p, 'story-three-fruits')
    done = run.commit(p, w)
    assert stack(done, 362, True)['id'] == fights.held[362]
    dialogue.card(p, 3, 'fruit')
    run.restart([p], tree_ledger.verify, phase='flute')


def sail(p, person, dest):
    origin, _, cell, layer = journey.GUIDES[person, dest]
    key = f'guide:{person}'
    w = scene.visit(p, key, 'to:' + dest)
    assert w['map'] == origin
    before = snapshot(p)
    scene.write(p, 'journey-submit', action='journey', npc=key, target=dest, key='',
                price='0', confirm=True, proof=dict(destination=dest))
    after = journey.arrive(p, dict(map=dest, cell=cell, layer=layer), before)
    assert cash(w) == cash(after) and bag(w) == bag(after)
    same(dialogue.progress(w), dialogue.progress(after))


def eva(p, run, fights):
    sail(p, 283, '091')
    sail(p, 282, '067')
    field.travel([p], '031')
    before = state(p)
    assert before['player']['entry_layer'] == 101 and player_cell(p) == wild.EVA[0]
    steps = wild.passage()
    for cell in wild.EVA[1:]:
        walk_to(p, cell)
        assert player_cell(p) == cell
        dialogue.unchanged(dict(before, player=dict(before['player'], cell=list(cell))), state(p))
        event('story walk', cid=before['player']['id'], zone='031', cell=cell)
    dismiss(p)
    ui.shot(p, 'story-eva-approach')
    event('story reached', cid=before['player']['id'], person=266, steps=steps, layer=101)
    run.commit(p, dialogue.prompt(p, 4, 266, 'start'))
    w = dialogue.prompt(p, 4, 266, 'finish')
    assert stack(w, 362, True)['id'] == fights.held[362]
    ui.shot(p, 'story-harmonica')
    now = run.commit(p, w)
    assert stack(now, 361, True)['qty'] == 1 and fights.held[362] not in bag(now)
    dialogue.card(p, 4, 'eva')
    run.restart([p], tree_ledger.verify)


def run(browser):
    begin('s20b')
    journey.sources()
    fights = hunt.Field(wild.sites())
    event('story routes', eva=wild.passage(), targets=sorted(wild.SITES))
    p = player(browser, 0, rabbit=False)
    session = Run()
    pearls(p, session, fights)
    collect_materials(p, session, fights)
    commission(p, session, fights)
    eva(p, session, fights)


if __name__ == '__main__':
    world.main(run)
