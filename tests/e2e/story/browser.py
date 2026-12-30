"""S20. Two independent couriers, one legitimate full pack and two real cold starts."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tests.e2e.items import exchange, field
from tests.e2e.items.controls import (
    bag, begin, cash, event, player, snapshot, stack, state, ui, world,
)
from tests.e2e.story import delivery, dialogue, layout, rules
from tests.e2e.story.durable import Run
from tests.e2e.town import counter, journey, scene
from tests.e2e.windows import dismiss


def gates(pages, legs):
    for src in legs:
        dest, cell, layer = journey.GATES[src]
        before = [snapshot(p) for p in pages]
        field.travel(pages, dest)
        for p, s in zip(pages, before):
            old = s['world']
            assert old['map'] == src
            w = journey.arrive(p, dict(map=dest, cell=cell, layer=layer), s)
            assert w['player']['stats'] == old['player']['stats']
            assert bag(w) == bag(old) and bag(w, vault=True) == bag(old, vault=True)
            assert w['game']['version'] == old['game']['version']
            rules.same(dialogue.progress(w), dialogue.progress(old))
            assert cash(w) == (1000, 1000)
            event('story gate', cid=w['player']['id'], src=src, dest=dest, cell=cell, layer=layer,
                  version=w['game']['version'])


def destination(w, started):
    q = rules.projection(w['game'])[145]
    zone, foot, _ = rules.PLACES[205 if started else 206]
    assert (q['map'], q['cell'], q['state']) == (zone, foot, int(started))
    assert w['game']['points'] == 0 and w['player']['experience'] == '0'


def visit(p, start, label):
    w = dialogue.prompt(p, 145, 206 if start else 205, 'start' if start else 'finish')
    destination(w, not start)
    assert w['game']['quests']['rows'][-1]['near']
    text = p.locator('#story-cost').inner_text()
    assert '水果箱' in text and '8000' in text.replace(',', '')
    if start:
        assert '063' in text and '水果商贩' in text
    else:
        held = 1 if bag(w, vault=True) else 0
        assert f'包 {1-held} / 仓 {held}' in text
        assert ('请取出' in text) == bool(held)
    ui.shot(p, 'story-145-' + label)
    return w


def no_proxy(a, b, x, y):
    ca, cb = x['game']['contact'], y['game']['contact']
    assert ca['target'] == cb['target'] and ca['revision'] != cb['revision']
    for p, own, other in ((a, x, y), (b, y, x)):
        peer = other['player']['id']
        world.wait(p, peers=1)
        entity = state(p)['entities'][peer]
        assert not {'story', 'quests', 'flags', 'grants', 'bag', 'contact', 'vault'} & entity.keys()
        dialogue.refuse(p, 'STALE_NPC', 'other courier',
                        contact_revision=other['game']['contact']['revision'])
        dialogue.unchanged(own, state(p))


def hold(p, uid, *, withdraw):
    clerk = 'clerk:87' if withdraw else 'clerk:85'
    w = scene.visit(p, clerk, 'storage')
    assert stack(w, 4423, True, vault=withdraw)['id'] == uid
    counter.store(p, uid, take=withdraw)
    dismiss(p)
    now = state(p)
    assert stack(now, 4423, True, vault=not withdraw)['id'] == uid
    assert len(bag(now)) == (80 if withdraw else 79)
    rules.same(dialogue.progress(now), dialogue.progress(w))


def take_orders(run, a, b):
    for p in (a, b):
        destination(state(p), False)
    dialogue.card(a, 145, 'courier')
    exchange.full(a)
    full = visit(a, True, 'no-space')
    assert len(bag(full)) == 80
    layout.confirm(a, full)
    run.commit(a, full, denied='FULL')
    exchange.merge_one(a)
    assert len(bag(state(a))) == 79
    dialogue.cancel(b, visit(b, True, 'postpone'))
    x, y = visit(a, True, 'collect-a'), visit(b, True, 'collect-b')
    no_proxy(a, b, x, y)
    dialogue.refuse(a, 'CONFIRM_QUEST', 'missing confirmation', confirm=False)
    dialogue.refuse(b, 'NPC_REQUIRED', 'wrong branch', action='quest_finish')
    one = run.commit(a, x, lost=True)
    dialogue.unchanged(y, state(b))
    two = run.commit(b, y)
    boxes = []
    for w in (one, two):
        destination(w, True)
        assert dialogue.station(w, 145, 206)['mode'] == 'look'
        boxes.append(stack(w, 4423, True)['id'])
    assert len(bag(one)) == 80 and len(bag(two)) == 7
    assert boxes[0] != boxes[1]
    hold(a, boxes[0], withdraw=False)
    run.restart([a, b], delivery.verify, phase='enroute')
    for i, p in enumerate((a, b)):
        w = state(p)
        destination(w, True)
        assert stack(w, 4423, True, vault=i == 0)['id'] == boxes[i]
    dialogue.redirection(a)
    return boxes


def deliver(run, a, b, boxes):
    idle = state(b)
    missing = visit(a, False, 'stored')
    assert stack(missing, 4423, True, vault=True)['id'] == boxes[0]
    run.commit(a, missing, denied='QUEST_MATERIAL')
    dialogue.unchanged(idle, state(b))
    hold(a, boxes[0], withdraw=True)
    # Verify the exact box retrieved from the second clerk before any sorting.
    x, y = visit(a, False, 'handoff-a'), visit(b, False, 'handoff-b')
    no_proxy(a, b, x, y)
    dialogue.refuse(a, 'NPC_REQUIRED', 'wrong seller', npc='story:145:206')
    dialogue.refuse(b, 'CONFIRM_QUEST', 'missing confirmation', confirm=False)
    assert stack(x, 4423, True)['id'] == boxes[0] and stack(y, 4423, True)['id'] == boxes[1]
    two = run.commit(b, y)
    dialogue.unchanged(x, state(a))
    one = run.commit(a, x, lost=True)
    dialogue.unchanged(two, state(b))
    for i, (p, w) in enumerate(zip((a, b), (one, two))):
        assert dialogue.station(w, 145, 205)['mode'] == 'look'
        assert len(bag(w)) == (79 if i == 0 else 6)
        assert not bag(w, vault=True)
        dialogue.card(p, 145, 'delivered-' + str(i))
    run.restart([a, b], delivery.verify)


def run(browser):
    begin('s20')
    journey.sources()
    session = Run()
    a, b = pages = [player(browser, i, rabbit=False) for i in range(2)]
    assert state(a)['player']['id'] != state(b)['player']['id']
    for p in pages:
        w = state(p)
        assert len(bag(w)) == 6 and not bag(w, vault=True)
        assert dialogue.progress(w)[:2] == ({}, {})
    gates(pages, ('057', '003', '017'))
    boxes = take_orders(session, a, b)
    gates(pages, ('059', '023', '014', '025'))
    deliver(session, a, b, boxes)


if __name__ == '__main__':
    world.main(run)
