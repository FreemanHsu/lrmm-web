"""A6 controls and A1 paid travel, via ordinary Chrome actions on an isolated candidate."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from playwright.sync_api import sync_playwright

from server.acceptance.client11 import lab
from server.acceptance.client11.desktop.run import VIEWS, GEOMETRY, layout_issues, press
from server.acceptance.s1 import browser as ui
from .contracts import contracts, controls

API = lab.BASE+'/api/'
SELECTORS = ('button, [role="button"], a[href], summary, input:not([type="hidden"]), '
             'select, option, [data-action]')


def trace(label, **fields):
    with (ui.ART/'events.jsonl').open('a') as out:
        print(json.dumps(dict(check=label, **fields), ensure_ascii=False), file=out)
    print(label, flush=True)


def inspect_panel(p, label, selector):
    loc = p.locator(selector)
    loc.wait_for()
    # Include disabled and hidden controls. Don't collect typed names, chat or passwords.
    rows = loc.locator(SELECTORS).evaluate_all("""nodes=>nodes.map(n=>[
      n.id,n.dataset.action,n.getAttribute('aria-label'),n.title,n.placeholder,
      ['SELECT','INPUT'].includes(n.tagName)?'':n.textContent.trim()
    ].filter(Boolean).join(' ')).filter(Boolean)""")
    controls(rows)
    trace(label, elements=rows)
    ui.shot(p, label)


def interaction(p, phase, selectors):
    # Supplemental measurements only. Never change the desktop suite's 80-scene result.
    for width, height in VIEWS.items():
        p.set_viewport_size(dict(width=width, height=height))
        p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))')
        metrics = {}
        for selector in selectors:
            e = p.locator(selector).first
            e.wait_for()
            m = e.evaluate(GEOMETRY)
            m['issues'] = layout_issues((width,height), m)
            metrics[selector] = m
        trace('supplement-'+phase, width=width, metrics=metrics)
        ui.shot(p, f'{width}-{phase}')
    p.set_viewport_size(dict(width=1360, height=920))


def version(p):
    return int(p.locator('#battle-panel').get_attribute('data-version'))


def balance(p):
    return int(p.locator('#game-gold').inner_text().removesuffix(' GP'))


def identity(p, cid, zone='057'):
    ui.phase(p, 'online')
    cell = {'057': '91,110', '111': '131,114'}[zone]
    p.locator(f'#world[data-player="{cid}"][data-map="{zone}"][data-cell="{cell}"]').wait_for()
    p.locator('#social-toggle').wait_for()
    return int(p.locator('#world').get_attribute('data-entry'))


def enter(p, index, cid=None):
    roles = ui.login(p, 'AB'[index])
    if cid is None:
        assert not roles
        if index == 0:
            ui.click(p, '创建新角色')
            p.locator('button[data-template="0"]').wait_for()
            inspect_panel(p, 'creation', '#character-creation')
            interaction(p, 'creation', ['#remake-create','button[data-template="3"]'])
            ui.click(p, '返回选角')
        cid = ui.create(p, index)
        if index == 0:
            inspect_panel(p, 'selection', '#character-selection')
    else:
        c, = roles
        assert c['id'] == cid and c['name'] == ui.NAMES[index] and c['map'] == '057'
        assert c['gold'] == ('860' if index == 0 else '0')
    p.locator('#character-selection label').filter(has_text=ui.NAMES[index]).click()
    with p.expect_response(API+'characters/select') as event:
        ui.click(p, '进入游戏')
    assert event.value.status == 202
    identity(p, cid)
    return cid


def scope(p, peer):
    p.locator(f'#nearby-players [data-peer="{peer}"]').wait_for()
    p.locator('#world').click(button='right')
    p.locator('#player-menu strong').filter(has_text=ui.NAMES[1]).wait_for()
    assert set(p.locator('#player-menu button').all_inner_texts()) == {'关闭', '查看位置'}
    assert p.locator('#battle-attack').is_disabled()
    assert peer not in p.locator('#monster-list option').evaluate_all('rows=>rows.map(o=>o.value)')
    inspect_panel(p, 'peer-menu', '#player-menu')
    p.locator('#player-menu button').filter(has_text='关闭').click()
    for panel in ('guild', 'trade', 'party', 'social'):
        p.locator(f'#{panel}-toggle').click()
        if panel == 'social':
            assert p.locator('#social-channel option[value=announcement]').is_disabled()
        if panel == 'guild':
            p.locator('#guild-create').wait_for()
        inspect_panel(p, panel, '#chat-panel' if panel=='social' else '#'+panel+'-panel')
        p.locator(f'#{panel}-close').click()
    assert version(p) == 0 and balance(p) == 0


def game(p, selector, expected):
    before = version(p)
    req, result = press(p, '#'+selector, 'game')
    assert req['action'] == expected and version(p) == before+1
    trace(expected, version=version(p), result=result['result'], gp=balance(p))
    return req


def pet(p, uid, belt):
    p.locator('#pet-list').select_option(uid)
    o = p.locator('#pet-list option[data-id="'+uid+'"]')
    assert o.get_attribute('data-kind') == '2'
    assert o.get_attribute('data-gear') == ('1330' if belt else '0')
    assert o.get_attribute('data-gear-id') == belt
    if belt:
        assert '宠物腰带 +3 力量' in p.locator('#pet-vitals').inner_text()
        assert p.locator('#pet-equip').is_disabled() and p.locator('#pet-unequip').is_enabled()
        assert not p.locator('#game-bag li[data-kind="1330"]').count()


def prepare(p):
    game(p, 'grant-gold', 'grant')
    p.locator('#quest-list').select_option('401')
    assert game(p, 'quest-submit', 'quest_start')['target'] == '401'
    assert p.locator('#quest-submit').inner_text() == '交付任务'
    inspect_panel(p, 'accepted-quest', '#quest-panel')
    game(p, 'pet-grant-2', 'pet_grant')
    uid = p.locator('#pet-list option[data-kind="2"]').get_attribute('value')
    assert uid
    p.locator('#economy-toggle').click()
    p.locator('#shop-open').click()
    p.locator('#shop-quote').filter(has_text='报价有效').wait_for()
    p.locator('#shop-tier').select_option('1')
    item = p.locator('#shop-buy input[data-kind="1330"][data-slot="5"]')
    assert item.get_attribute('data-price') == '100'
    item.fill('1')
    inspect_panel(p, 'shop', '#economy-panel')
    game(p, 'buy-submit', 'buy')
    assert balance(p) == 900
    p.locator('#economy-toggle').click()
    bought = p.locator('#game-bag li[data-kind="1330"]')
    belt = bought.get_attribute('data-id')
    assert belt
    pet(p, uid, '')
    for i in range(2):
        game(p, 'pet-equip', 'pet_equip')
        pet(p, uid, belt)
        if i == 0:
            inspect_panel(p, 'worn', '#pet-panel')
            game(p, 'pet-unequip', 'pet_unequip')
            pet(p, uid, '')
            assert bought.count() == 1 and bought.get_attribute('data-id') == belt
    return uid, belt


def choose(p, dest, gp):
    p.locator('#travel-list').select_option(dest)
    btn = p.locator('#travel-submit')
    assert btn.inner_text() == f'出发 {dest} · {gp} GP' and btn.is_enabled()
    assert p.locator('#travel-cancel').is_enabled()


def empty(p):
    assert p.locator('#travel-list').input_value() == ''
    assert p.locator('#travel-submit').is_disabled() and p.locator('#travel-cancel').is_disabled()


def cancel_disconnect(p, cid, actions):
    before = version(p), balance(p), identity(p, cid), list(actions)
    empty(p)
    choose(p, '111', 40)
    p.locator('#travel-cancel').click()
    empty(p)
    assert before == (version(p), balance(p), identity(p, cid), actions)
    ui.shot(p, 'cancelled')
    trace('paid-route-cancel', version=before[0], gp=before[1])
    choose(p, '111', 40)
    try:
        p.context.set_offline(True)
        p.locator('main[data-sync=waiting]').wait_for()
        assert p.locator('#world').is_hidden() and p.locator('#travel-list option').count() == 0
        assert p.locator('#nearby-players button').count() == 0 and p.locator('#battle-panel').is_hidden()
    finally:
        p.context.set_offline(False)
    identity(p, cid)
    empty(p)
    assert before == (version(p), balance(p), identity(p, cid), actions)
    trace('draft-lost-on-disconnect', version=before[0], gp=before[1])


def paid(p, cid, actions):
    # Intercept only the HTTP response after the server processed the real page's single click.
    # No injected command, no tampered payload, no separate HTTP client.
    before = version(p), balance(p), identity(p, cid)
    choose(p, '111', 40)
    cdp = p.context.new_cdp_session(p)
    dropped = []
    def pause(event):
        dropped.append(event.get('responseStatusCode'))
        cdp.send('Fetch.failRequest', dict(requestId=event['requestId'], errorReason='Failed'))
    cdp.on('Fetch.requestPaused', pause)
    cdp.send('Fetch.enable', dict(patterns=[dict(urlPattern=API+'game', requestStage='Response')]))
    try:
        with p.expect_response(lambda r: r.url.startswith(API+'operations/')) as ack:
            p.locator('#travel-submit').click()
        response = ack.value
        assert response.status == 200 and dropped == [200]
        op = response.json()
        assert response.url == API+'operations/'+op['request_id']
        assert op['request_id'] == actions[-1][1] and '旅费 40 GP' in op['result']
    finally:
        cdp.detach()
    assert identity(p, cid, '111') == before[2]+1
    assert version(p) == before[0]+1 and balance(p) == before[1]-40 == 860
    assert [action for action, _ in actions].count('travel') == 1
    empty(p)
    ui.shot(p, 'paid')
    trace('paid-response-lost', status=dropped[0], receipt=op['result'], version=version(p), gp=balance(p))
    choose(p, '057', 0)
    assert game(p, 'travel-submit', 'travel')['price'] == '0'
    assert identity(p, cid) == before[2]+2 and balance(p) == 860
    return op['request_id']


def confirmed(s, cid, uid, belt, rid):
    w = s['world']
    assert s['ready'] and w['player']['id'] == cid and w['player']['gold'] == '860'
    assert w['player']['map'] == '057' and w['player']['cell'] == [91,110]
    g = w['game']
    actor, = g['pets']['list']
    assert actor['id'] == uid and actor['gear']['id'] == belt and actor['gear']['kind'] == 1330
    assert not any(it['kind'] == 1330 for it in g['bag'])
    assert g['quests']['states']['401'] == 1
    assert sum(op['request_id'] == rid for op in s['receipts']) == 1
    return g['version']


def journey(browser):
    a, b = [ui.open_page(browser) for _ in 'AB']
    actions, writes = [], Counter()
    def track(r):
        if r.method != 'POST':
            return
        path = r.url.removeprefix(API)
        writes[path] += 1
        if path == 'game':
            req = r.post_data_json
            actions.append((req['action'],req['request_id']))
    for p in (a,b):
        p.on('request', track)
    cid = enter(a, 0)
    peer = enter(b, 1)
    scope(a, peer)
    interaction(a, 'online', ['#world','#walk-start','#minimap-toggle','#live-disconnect','#guild-toggle'])
    uid, belt = prepare(a)
    cancel_disconnect(a, cid, actions)
    rid = paid(a, cid, actions)
    expected = version(a)
    for p in (a,b):
        ui.logout(p)
    for p, idx, role in ((a,0,cid),(b,1,peer)):
        enter(p,idx,role)
        if idx == 0:
            pet(a, uid, belt)
            with p.expect_response(API+'state') as state:
                p.reload()
            identity(a, cid)
            assert state.value.status == 200 and confirmed(state.value.json(), cid, uid, belt, rid) == expected
            trace('confirmed-after-relogin', version=expected, gp=balance(p), quest401=1, belt=1330)
        else:
            assert version(b) == 0 and balance(b) == 0
        ui.logout(p)
        p.context.close()
    assert [action for action, _ in actions] == ['grant','quest_start','pet_grant','buy','pet_equip',
        'pet_unequip','pet_equip','travel','travel']
    assert len({rid for _,rid in actions}) == len(actions)
    assert not ui.errors, ui.errors
    for path in ('social/view','characters/templates'):
        writes.pop(path,None)
    assert writes == Counter({'login':4,'logout':4,'characters/create':2,'characters/select':4,'game':9}), writes
    return dict(submissions=writes, browserActions=[x for x,_ in actions])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', choices=lab.PINS)
    parser.add_argument('--group', default='boundaries')
    args = parser.parse_args()
    checks = contracts()
    site = lab.Installation(args.candidate)
    assert site.baseline['active'] == 0
    ui.credentials = site.players(args.group)
    assert set(ui.credentials) == {'A','B'}
    ui.BASE, ui.URL = lab.BASE, lab.BASE+'/?mode=remake'
    ui.ART = Path(tempfile.mkdtemp(prefix='boundaries-'+args.candidate+'-', dir=lab.LAB))
    print(ui.ART, flush=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', args=['--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE ::1'])
        lab.save(ui.ART/'run.json', dict(site.proof, chrome=browser.version, headless=True,
                  system=site.system_id, before=site.baseline, source=checks))
        try:
            report = journey(browser)
        finally:
            browser.close()
    after = site.check()
    for key, delta in dict(active=0, characters=2, accounts=0, gold=860, bank=0).items():
        assert after[key]-site.baseline[key] == delta, key
    lab.save(ui.ART/'report.json', dict(report, after=after, controlsAndTravel=True))
    print('Boundary checks passed', flush=True)


if __name__ == '__main__':
    main()
