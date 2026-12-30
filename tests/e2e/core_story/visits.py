"""Interact with the actual actors and inspect the item or the individual on each receipt."""
from tests.e2e.core_story import rules
from tests.e2e.items.controls import (
    bag, cash, event, petmap, preview, reject, state, submit, ui,
)
from tests.e2e.story import dialogue
from tests.e2e.story.durable import record_order
from tests.e2e.story.rules import projection, same
from tests.e2e.town import scene
from tests.e2e.windows import dismiss, player_cell, walk_to


def open_review(p, q, mode):
    who, zone, foot, stand, counts, _ = rules.desk(q, mode)
    target = f'story:{q}:{who}'
    dismiss(p)
    walk_to(p, stand)
    dismiss(p)
    w = state(p)
    assert list(player_cell(p)) == stand == w['player']['cell'] and w['map'] == zone
    actor, = [v for v in w['game']['story'] if v['person'] == who]
    same([actor[k] for k in ('id', 'key', 'mode', 'cell', 'stand', 'near')],
         [q, target, mode, foot, stand, True])
    pages = actor['pages']
    assert len(pages) == counts[int(mode == 'finish')]
    with preview(p, target + ' ' + mode):
        first = dialogue.open_person(p, foot)
        assert first['target'] == ('quest:138' if who == 250 else target)
        revisions = [first['revision']]
        if who == 250:
            for legacy in ('quest:138', 'quest:139'):
                scene.option(p, legacy, 'quest').wait_for()
        choice = scene.option(p, target, 'page1')
        choice.wait_for()
        assert actor['label'] in choice.inner_text()
        for i, page in enumerate(pages, 1):
            now = scene.choose(p, target, 'page' + str(i))
            revisions.append(now['game']['contact']['revision'])
            branch = 'page' + str(i+1) if i < len(pages) else mode
            answer = scene.option(p, target, branch)
            answer.wait_for()
            dialogue.contains(p, '#npc-text', page['text'])
            assert page['answer'] and page['answer'] in answer.inner_text()
        ready = scene.choose(p, target, mode)
        revisions.append(ready['game']['contact']['revision'])
        assert revisions == sorted(set(revisions))
        p.locator(f'#story-review[data-target="{target}"][data-branch="{mode}"][data-confirm=false]').wait_for()
        row = projection(ready['game'])[q]
        dialogue.contains(p, '#story-cost', row['title'])
        if q == 109:
            for species in rules.RANDOM.values():
                dialogue.contains(p, '#story-cost', species)
        ui.shot(p, f'review-{q}-{mode}-{w["game"]["version"]}')
    dialogue.unchanged(w, ready)
    event('story review', number=q, cid=w['player']['id'], speaker=target, mode=mode, zone=zone,
          cell=stand, foot=foot, initial=first['target'], pages=len(pages), revisions=revisions,
          version=w['game']['version'])
    return ready


def select_core(p, w, q, uid):
    kind = rules.EXCHANGE[q]
    pet, = [v for v in petmap(w).values() if v['kind'] == kind]
    assert pet['id'] == uid and pet['petrified'] and pet['place'] == 'pocket' and pet['origin'] == '核心'
    assert not pet.get('protected') and not (pet.get('gear') or {}).get('kind')
    assert pet.get('bound', False) is (q == 109)
    slot = pet['slot']
    first = p.locator('#story-submit')
    selector = p.locator('#story-pet')
    with preview(p, 'inspect the exact core twice'):
        selector.wait_for()
        assert first.is_disabled() and selector.input_value() == ''
        values = selector.locator('option').evaluate_all(
            'ns=>ns.map(n=>[n.value,n.dataset.slot,n.disabled,n.textContent,n.title])')
        assert len(values) == 2
        _, opt = values
        same(opt[:3], [uid, str(slot), False])
        assert f'口袋 {slot+1} · ' in opt[3] and uid in opt[4]
        assert (' · 绑定' if q == 109 else ' · 未绑定') in opt[3]
        selector.select_option(value=uid)
        for back in (True, False):
            assert selector.input_value() == uid and first.is_enabled()
            dialogue.contains(p, '#story-cost', '个体 ' + uid)
            y = first.bounding_box()['y']
            first.click()
            p.locator('#story-review[data-confirm=true]').wait_for()
            confirm = p.locator('#story-confirm:enabled')
            confirm.wait_for()
            assert confirm.bounding_box()['y'] > y and not selector.count()
            dialogue.contains(p, '#story-cost', '个体 ' + uid)
            dialogue.contains(p, '#story-cost', '无法取回')
            if back:
                p.locator('#story-back').click()
                p.locator('#story-review[data-confirm=false]').wait_for()
                assert not confirm.count()
            else:
                ui.shot(p, f'surrender-{q}')
    dialogue.unchanged(w, state(p))
    fields = dict(dialogue.fields(w), key=uid, slot=slot)
    reject(p, 'QUEST_PET', **dict(fields, slot=(slot+1) % 20))
    reject(p, 'CONFIRM_QUEST', **dict(fields, confirm=False))
    dialogue.unchanged(w, state(p))
    event('story core', cid=w['player']['id'], number=q, pet=uid, slot=slot, kind=kind,
          bound=pet.get('bound', False), back=True, mismatch=True, version=w['game']['version'])
    return fields


def physical(old, new, q, mode, spent):
    same(cash(old), cash(new))
    same(dialogue.progress(new), rules.advance(*dialogue.progress(old), q, mode))
    same(bag(old, vault=True), bag(new, vault=True))
    prior, after = bag(old), bag(new)
    item, changed = None, rules.ITEMS.get((q, mode))
    if changed:
        kind, qty = changed
        pool = after if qty > 0 else prior
        item, = [v for v in pool.values() if v['kind'] == kind]
        assert item['bound'] and item['qty'] == abs(qty)
        del pool[item['id']]
    same(prior, after)
    a, b = petmap(old), petmap(new)
    if spent:
        assert a.pop(spent)['kind'] == rules.required(q, mode)
    reward = None
    options = rules.awarded(q, mode)
    if options:
        key, = set(b) - set(a)
        reward = b.pop(key)
        assert key != spent and reward['kind'] in options and reward['bound'] and reward['petrified']
        assert reward['origin'] == '核心' and reward['place'] == 'pocket'
        assert reward['slot'] == min(set(range(20)) - {v['slot'] for v in a.values()})
    same(a, b)
    raw = int(old['player']['experience']) + (rules.AWARDS[q] if mode == 'finish' else 0)
    assert int(new['player']['experience']) == raw and new['player']['level'] == rules.level(raw)
    change = rules.level(raw) - old['player']['level']
    assert new['game']['points'] == old['game']['points'] + 3 * change
    assert new['game']['skills']['points'] == old['game']['skills']['points'] + 2 * change
    return item and item['id'], reward


def visit(p, run, q, mode, *, spent=None, underlevel=False):
    w = open_review(p, q, mode)
    cid = w['player']['id']
    c = w['game']['contact']
    assert bool(spent) == bool(rules.required(q, mode))
    expected = select_core(p, w, q, spent) if spent else dialogue.fields(w)
    button = 'story-confirm' if spent else 'story-submit'
    if underlevel:
        assert (q, mode) == (144, 'start') and w['player']['level'] < 20
        submit(p, button, denied='LEVEL_LOW', **expected)
        p.locator('#story-result').wait_for()
        assert p.locator('#story-result').inner_text().strip()
        ui.shot(p, 'too-early-144')
        dialogue.unchanged(w, state(p))
        dialogue.cancel(p, w)
        event('story underlevel', cid=cid, number=q, version=w['game']['version'])
        return
    # Retain only in memory for the same request replay after the final cold start.
    with p.expect_request(ui.BASE+'/api/game') as req:
        receipt = submit(p, button, replay=True, **expected)
    body = req.value.post_data_json
    record_order(p, body, expected, w)
    p.locator('#window-npc').wait_for(state='hidden')
    scene.ended(p, c['revision'])
    now = state(p)
    assert receipt['result'] and receipt['version'] == now['game']['version'] == w['game']['version']+1
    item, reward = physical(w, now, q, mode, spent)
    if q == 109 and reward:
        assert rules.RANDOM[reward['kind']] in receipt['result']
    version = receipt['version']
    p.locator(f'#quest-list option[value="{q}"][data-state="{1 if mode == "start" else 2}"]').wait_for(
        state='attached')
    event('story order', cid=cid, number=q, mode=mode, operation=expected['action'], label=button,
          speaker=c['target'], revision=c['revision'], zone=w['map'], cell=w['player']['cell'],
          version=version, result=receipt['result'], xp=int(now['player']['experience']),
          item=item, spent=spent, received=reward and reward['id'], kind=reward and reward['kind'],
          slot=reward and reward['slot'], replay=True, conflict=True)
    run.pending.setdefault(cid, []).append((body, dict(receipt, replayed=True)))
    dismiss(p)
    return reward and reward['id']
