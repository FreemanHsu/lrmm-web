"""A-side ordinary controls. The operator owns Chrome, native input and request counts."""
import re
import time

from server.acceptance.client11 import lab
from server.acceptance.client11.desktop import run as desktop
from server.acceptance.client11.party import main as party
from server.acceptance.s1 import browser as ui


def _balance(page):
    return dict(xp=desktop.meter(page, '#game-xp'), gp=desktop.meter(page, '#game-gold'))


def _before(seed):
    row = seed['before'][0]
    return dict(xp=int(row['experience']), gp=int(row['wallet']))


def _start(page, seed):
    desktop.arrive(page, '003', '40,187')
    assert page.locator('#world').get_attribute('data-player') == seed['ids'][0]
    assert _balance(page) == _before(seed)


def login(page, key, seed):
    """Leave an empty, focused nearby field for native composition and sending."""
    assert key == 'A' and page.url == ui.URL == lab.BASE+'/?mode=remake'
    assert ui.BASE == party.ORIGIN == lab.BASE
    assert len(seed['ids']) == len(seed['names']) == len(set(seed['ids'])) == len(set(seed['names'])) == 2
    ui.NAMES = seed['names']
    role, = ui.login(page, key)
    assert (role['id'], role['name']) == (seed['ids'][0], seed['names'][0])
    page.locator('#character-selection label').filter(has_text=role['name']).click()
    ui.click(page, '进入游戏')
    ui.phase(page, 'online')
    _start(page, seed)
    page.locator('#world[data-peers="1"]').wait_for()
    page.locator('#social-toggle').click()
    page.locator('#social-chat').click()
    page.locator('#social-channel').select_option('nearby')
    field = page.locator('#chat-text')
    field.click()
    assert not field.input_value() and field.evaluate('e=>document.activeElement===e')
    ui.shot(page, 'actor-ready')


def _check_open(opened, ids):
    assert opened['phase'] == 'open' and opened['id'] and not opened['history']
    assert opened['self'] == ids[0]
    assert sorted(s['character_id'] for s in opened['sides']) == sorted(ids)


def trade(page, seed):
    """Require a sent nearby greeting. Wait for acceptance before cancelling."""
    _start(page, seed)
    author = re.compile('附近 '+re.escape(seed['names'][0])+'$')
    chat = page.locator('#chat-messages li[data-channel=nearby]').filter(
        has=page.locator('small').filter(has_text=author)).locator('p').filter(has_text=re.compile('^你好$'))
    chat.wait_for()
    assert chat.count() == 1 and chat.inner_text() == '你好'
    ui.shot(page, 'actor-sent')
    page.locator('#social-close').click()
    party.panel(page)
    target = seed['ids'][1]
    invite = '#trade-body [data-action=invite]'
    page.locator(invite).wait_for()
    assert page.locator(invite).get_attribute('data-target') == target
    request = party.click(page, invite+f'[data-target="{target}"]', 'trade')
    assert request['action'] == 'invite' and request['target'] == target
    # Cancel is also rendered while an invitation is pending. Only open has an editor.
    page.locator('#trade-gp').wait_for(timeout=60000)
    opened = party.social(page)['trade']
    _check_open(opened, seed['ids'])
    ui.shot(page, 'actor-open')
    # Allow B to observe the next normal social poll and take its own screenshot.
    assert party.social(page)['trade']['id'] == opened['id']
    assert time.time()*1000 < opened['expires']
    cancel = party.click(page, '#trade-cancel', 'trade')
    assert cancel['action'] == 'cancel' and cancel['key'] == opened['id']
    party.idle(page)
    assert not page.locator('#trade-history details').count()
    ui.shot(page, 'actor-cancel')
    page.locator('#trade-close').click()
    page.locator('#world[data-peers="0"]').wait_for(timeout=60000)
    _start(page, seed)


def _check_refresh(world, seed, earned):
    hero = world['player']
    assert (hero['id'], hero['name']) == (seed['ids'][0], seed['names'][0])
    assert hero['map'] == '003'
    assert earned == dict(xp=int(hero['experience']), gp=int(hero['gold']))
    assert all(earned[k] > n for k, n in _before(seed).items())
    assert not any(d['mine'] for d in world['drops'] or [])


def finish(page, seed):
    """One ordinary attack order, then compare refreshed player and HUD before logout."""
    _start(page, seed)
    assert page.locator('#world').get_attribute('data-peers') == '0'
    desktop.move(page, '003', 41, 187)
    if page.locator('#game-auto').get_attribute('aria-pressed') == 'false':
        desktop.game(page, 'game-auto')
    page.locator('#game-auto[aria-pressed=true]').wait_for()
    target = desktop.amber(page)
    ui.shot(page, 'actor-target')
    attack = party.game(page, 'battle-attack')
    assert attack['action'] == 'attack' and attack['target'] == target
    page.locator(f'#monster-list option[value="{target}"]').wait_for(state='detached', timeout=60000)
    before = _before(seed)
    page.wait_for_function(r"""b => {
        const meter = id => Number(document.getElementById(id).textContent.match(/\d+/)[0]);
        return meter('game-xp') > b.xp && meter('game-gold') > b.gp;
    }""", arg=before)
    page.locator('#drop-list option[data-mine=true]').first.wait_for(state='detached')
    earned = _balance(page)
    ui.shot(page, 'actor-earned')
    world = party.refresh(page)['world']
    _check_refresh(world, seed, earned)
    desktop.arrive(page, '003')
    refreshed = _balance(page)
    assert refreshed == earned
    ui.shot(page, 'actor-refresh')
    ui.logout(page)
    summary = dict(before=before, earned=earned, refreshed=refreshed, auto=True,
                   owned_drops_remaining=0, same_character=True, logout=True)
    lab.save(ui.ART/'actor.json', summary)
    return summary
