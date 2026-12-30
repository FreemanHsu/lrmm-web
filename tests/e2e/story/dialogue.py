"""Physical visits and page turns. No direct navigation through the game's JS objects."""
from tests.e2e.items.controls import event, preview, reject, stable, state, ui
from tests.e2e.story import layout
from tests.e2e.story.rules import PLACES, meeting, projection, same
from tests.e2e.town import scene
from tests.e2e.windows import canvas_point, dismiss, panels, player_cell, walk_to


def progress(w):
    g = w['game']
    projection(g)
    return g['quests']['states'], g['quests']['flags'], g['grants']


def unchanged(old, new):
    same(progress(old), progress(new))
    assert stable(old) == stable(new) and old['game']['points'] == new['game']['points']


def station(w, q, who):
    zone, foot, _ = PLACES[who]
    key = f'story:{q}:{who}'
    site, = [s for s in w['game']['story'] if s['key'] == key]
    assert (site['id'], site['person']) == (q, who) and site['name'] and site['label']
    assert w['map'] == zone and site['cell'] == foot
    assert site['pages'] and all(r['text'].strip() and r['answer'].strip() for r in site['pages'])
    return site


def approach(p, who):
    zone, _, dest = PLACES[who]
    assert state(p)['map'] == zone
    dismiss(p)
    walk_to(p, dest)
    dismiss(p)
    assert list(player_cell(p)) == dest


def open_person(p, foot):
    p.wait_for_timeout(160)
    canvas = p.locator('#world')
    point = canvas_point(p, foot, (0, -30))
    canvas.hover(position=point)
    p.wait_for_function("()=>document.querySelector('#world').style.cursor==='pointer'")
    with scene.contact(p, 'open') as opening:
        canvas.click(position=point)
    response = opening.value
    assert response.status == 200, (foot, response.status)
    initial = response.json()
    assert initial['branch'] == '' and initial['near'] and initial['revision'] > 0
    p.locator('#window-npc').wait_for()
    return initial


def contains(p, selector, text):
    p.wait_for_function(r"""([selector, expected])=>{
        const compact=s=>s.replace(/\s/g,'');
        return compact(document.querySelector(selector)?.textContent||'').includes(compact(expected));
    }""", arg=[selector, text], timeout=10000)


def prompt(p, q, who, mode):
    """Following the actual answers changes the lease, never the hero."""
    approach(p, who)
    old = state(p)
    site = station(old, q, who)
    target = site['key']
    assert site['near'] and site['mode'] == mode, (target, site['mode'])
    if mode == 'step':
        assert site['step'] == 'ask'
    with preview(p, target + ' ' + mode):
        initial = open_person(p, site['cell'])
        same([target, initial['target'], len(site['pages'])], meeting(q, who, mode))
        first = scene.option(p, target, 'page1')
        first.wait_for()
        assert site['label'] in first.inner_text()
        revisions = [initial['revision']]
        for index, page in enumerate(site['pages'], 1):
            w = scene.choose(p, target, 'page' + str(index))
            c = w['game']['contact']
            assert c['revision'] > revisions[-1]
            revisions.append(c['revision'])
            branch = 'page' + str(index+1) if index < len(site['pages']) else mode
            answer = scene.option(p, target, branch)
            answer.wait_for()
            contains(p, '#npc-text', page['text'])
            assert page['answer'] in answer.inner_text(), (target, index)
        w = scene.choose(p, target, mode)
        c = w['game']['contact']
        assert c['revision'] > revisions[-1]
        revisions.append(c['revision'])
        if mode == 'look':
            p.locator('#story-cancel').wait_for()
            assert p.locator('#story-submit').count() == 0
        else:
            p.locator(f'#story-review[data-target="{target}"][data-branch="{mode}"]').wait_for()
            p.locator('#story-submit:enabled').wait_for()
    unchanged(old, w)
    cid = w['player']['id']
    event('story review', cid=cid, number=q, speaker=target, mode=mode,
          zone=w['map'], cell=w['player']['cell'], foot=site['cell'], initial=initial['target'],
          pages=len(site['pages']), revisions=revisions, version=w['game']['version'])
    return w


def fields(w):
    c = w['game']['contact']
    _, q, _ = c['target'].split(':')
    data = dict(action='quest_' + c['branch'], target=q, npc=c['target'],
                contact_revision=c['revision'], confirm=True)
    if c['branch'] == 'step':
        data['key'] = 'ask'
    return data


def refuse(p, code, case, **change):
    w = state(p)
    f = dict(fields(w), **change)
    reject(p, code, **f)
    unchanged(w, state(p))
    c = w['game']['contact']
    event('story probe', cid=w['player']['id'], case=case, code=code,
          version=w['game']['version'], sender=c['target'], revision=c['revision'],
          sent=f['contact_revision'], speaker=f['npc'], operation=f['action'])


def cancel(p, w):
    c = w['game']['contact']
    target, revision = c['target'], c['revision']
    with preview(p, 'cancel ' + target):
        with scene.contact(p, 'close', target) as response:
            p.locator('#story-cancel').click()
        assert response.value.status == 200 and response.value.json()['closed']
        p.locator('#window-npc').wait_for(state='hidden')
        scene.ended(p, revision)
    attempted = fields(w)
    if c['branch'] == 'look':
        assert c['target'] == 'story:2:251'
        attempted.update(action='quest_step', key='ask')
    reject(p, 'STALE_NPC', **attempted)
    unchanged(w, state(p))
    event('story cancelled', cid=w['player']['id'], speaker=target, revision=revision,
          version=w['game']['version'], stale=True)


def direction(p, old, row):
    """Use only the tracking strip to return to Q. A stale map default cannot pass."""
    follow = p.locator('#quest-follow')
    guide = p.locator('#guide-map')
    key = '#quest-track[aria-pressed="true"]'
    assert row['id'] == 145 and row['state'] in (0, 1) and old['map'] == '059'
    choices = []
    for step in range(3):
        dismiss(p)
        follow.wait_for()
        text = follow.inner_text()
        assert row['title'] in text and row['map'] in text and row['npc'] in text
        if step == 0:
            ui.shot(p, f"story-follow-{row['state']}-{p.viewport_size['width']}")
        follow.click()
        p.locator('#window-quest').wait_for()
        p.locator(key).wait_for()
        assert p.locator('#quest-list').input_value() == '145'
        if step == 2:
            break
        if step == 1:
            choices.append(guide.input_value())
            assert choices[-1] == '057'
        p.locator('#quest-locate').click()
        p.locator('#window-map').wait_for()
        guide.wait_for()
        choices.append(guide.input_value())
        assert choices[-1] == row['map']
        if step == 0:
            guide.select_option('057')
    event('story direction', cid=old['player']['id'], number=row['id'], state=row['state'],
          zone=old['map'], cell=row['cell'], npc=row['npc'], choices=choices, text=text,
          width=p.viewport_size['width'], height=p.viewport_size['height'])


def redirection(p):
    """After a cold restore the remote destination is 063 even with the box in the vault."""
    old = state(p)
    row = projection(old['game'])[145]
    assert row['state'] == 1
    with preview(p, 'courier destination after first cold start'):
        panels(p, 'quest')
        p.locator('#quest-tab-world').click()
        p.locator('#quest-index button[data-id="145"]').click()
        p.locator('#quest-track[aria-pressed="false"]').click()
        direction(p, old, row)
        p.locator('#quest-track[aria-pressed="true"]').click()
        dismiss(p)
        p.locator('#quest-follow').wait_for(state='hidden')
    unchanged(old, state(p))


def card(p, q, label):
    """World and General remain distinct even when the old list is selected."""
    old = state(p)
    with preview(p, 'quest card ' + label):
        panels(p, 'quest')
        sample = label == 'courier'
        initial = p.viewport_size
        sizes = layout.SIZES if sample else [(initial['width'], initial['height'])]
        for width, height in sizes:
            layout.advance(p, width, height)
            p.locator('#quest-tab-general').click()
            p.locator('#quest-index button[data-id="401"]').wait_for()
            assert not p.locator(f'#quest-index button[data-id="{q}"]:visible').count()
            p.locator('#quest-tab-world').click()
            entry = p.locator(f'#quest-index button[data-id="{q}"]')
            entry.click()
            assert p.locator('#quest-list').input_value() == str(q)
            option = p.locator(f'#quest-list option[value="{q}"]')
            row = projection(old['game'])[q]
            assert option.get_attribute('data-origin') == row['origin']
            assert option.get_attribute('data-state') == str(row['state'])
            if sample:
                layout.measure(p, old['player']['id'], 'index')
            track = p.locator('#quest-track')
            original = track.get_attribute('aria-pressed')
            assert original in ('true', 'false')
            for pressed in (original == 'false', original == 'true'):
                track.click()
                p.locator('#quest-track[aria-pressed="' + str(pressed).lower() + '"]').wait_for()
                if sample and pressed:
                    direction(p, old, row)
            p.locator('#quest-card').click()
            image = p.locator('#quest-card-image')
            image.wait_for()
            p.wait_for_function("""suffix=>{
                const img=document.querySelector('#quest-card-image');
                return img.complete && img.naturalWidth>0 && img.naturalHeight>0 &&
                    new URL(img.currentSrc).pathname.endsWith(suffix);
            }""", arg=f'/qu{q:04d}.png')
            if sample:
                layout.measure(p, old['player']['id'], 'card')
                text = p.locator('#quest-card-terms').inner_text()
                assert '8000' in text.replace(',', '') and '本服目标' in text and '本服奖励' in text
            if not sample or p.viewport_size == initial:
                ui.shot(p, 'story-card-' + label)
            p.locator('#quest-card-close').click()
            image.wait_for(state='hidden')
        layout.advance(p, **initial)
        dismiss(p)
    unchanged(old, state(p))
    event('story card', cid=old['player']['id'], number=q, origin=row['origin'], state=row['state'])
