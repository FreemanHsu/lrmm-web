"""S9-A increment through ordinary Chrome controls. No admin or database writes."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback

ROOT = Path(__file__).resolve().parents[4]
if not __debug__ or Path(__file__).resolve() != ROOT / 'server/acceptance/v010/admin/increment.py':
    raise SystemExit('Use the isolated tree with enabled assertions')
sys.path.insert(0, str(ROOT))
from server.acceptance.s8a import browser as ops
from server.acceptance.s7a.browser import probe
from server.acceptance.s8b.levels import deny, snapshot
from server.acceptance.s6 import campaign

battle, market, world, ui = campaign.battle, campaign.market, campaign.world, campaign.ui


def arrive(p, zone, cell=None):
    selector = f'#world[data-map="{zone}"][data-moving=false]'
    if cell:
        selector += f'[data-cell="{cell[0]},{cell[1]}"]'
    p.locator(selector).wait_for(timeout=120000)
    assert zone in p.locator('#position').inner_text()


def move_control(p, button):
    with p.expect_response(ui.BASE + '/api/move') as moved:
        p.locator('#' + button).click()
    assert moved.value.status == 200
    body = moved.value.request.post_data_json
    arrive(p, world.state(p)['map'], (body['x'], body['y']))


def inventory(p):
    return {'gp': market.gold(p), 'xp': battle.xp(p), 'level': campaign.level(p),
            'shards': market.count(p, 376), 'quest': int(campaign.quest(p, 401)['state']),
            'cores': p.locator('#pet-list option[data-kind="5"]').count(),
            'version': int(p.locator('#battle-panel').get_attribute('data-version'))}


def pickup(p, kind):
    row = p.locator(f'#drop-list option[data-mine=true][data-kind="{kind}"]')
    row.wait_for(state='attached', timeout=5000)
    assert row.get_attribute('data-qty') == '1'
    p.locator('#drop-list').select_option(row.get_attribute('value'))
    result = battle.command(p, 'drop-pickup', None)
    if result.get('code') == 'TOO_FAR':
        move_control(p, 'drop-approach')
        result = battle.command(p, 'drop-pickup')
    assert 'code' not in result
    row.wait_for(state='detached')


def run(browser):
    p = ui.open_page(browser)
    assert ui.login(p, 'A') == []
    cid = ui.create(p, 0)
    world.enter(p, ui.NAMES[0], cid)
    assert not campaign.pets.roster(p)
    assert inventory(p) == dict(gp=0, xp=0, level=1, shards=0, quest=0, cores=0, version=0)
    assert p.locator('#game-auto').get_attribute('aria-pressed') == 'false'
    # Observe only a successful draw on the visible world canvas. Do not rely
    # on a request for an atlas or a monster label to imply sprite rendering.
    world.screen(p).evaluate("""c => {
        const ctx = c.getContext('2d'), draw = ctx.drawImage;
        window.amberDraws = 0;
        ctx.drawImage = function(image, ...a) {
            const result = draw.call(this, image, ...a);
            if (image.currentSrc?.endsWith('/gameplay/5.png') && image.naturalWidth &&
                a.length === 8 && a[4] >= 0 && a[5] >= 0 && a[4]+a[6] <= c.width && a[5]+a[7] <= c.height)
                window.amberDraws++;
            return result;
        };
    }""")
    segments = []
    start = time.monotonic_ns()
    def mark(action, **details):
        end = (time.monotonic_ns() - start) // 1_000_000
        begin = segments[-1]['end_ms'] if segments else 0
        segments.append(dict(action=action, start_ms=begin, end_ms=end, elapsed_ms=end-begin, **details))

    battle.command(p, 'grant-gold')
    market.panel(p)
    battle.command(p, 'grant-equipment')
    battle.command(p, 'grant-supplies')
    mark('claim')
    for kind in (5911, 5905):
        market.choose(p, kind)
        battle.command(p, 'item-equip')
    market.panel(p, False)
    mark('equip')
    p.locator('#quest-list').select_option('401')
    assert '修灯人阿澜' in p.locator('#quest-npc').inner_text()
    assert '被风吹灭的灯' in p.locator('#quest-list option:checked').text_content()
    assert '12 XP' in p.locator('#quest-reward').inner_text()
    battle.command(p, 'quest-submit')
    assert campaign.quest(p, 401)['state'] == '1'
    mark('quest_start')
    assert battle.command(p, 'quest-submit', 409)['code'] == 'QUEST_MATERIAL'
    assert market.gold(p) == 1000 and battle.xp(p) == 0
    mark('check_missing', excluded=True)

    world.nav(p, '003')
    arrive(p, '003')
    mark('walk_out', zone='003')
    market.fill(p, 'path-x', 31)
    market.fill(p, 'path-y', 185)
    move_control(p, 'path-go')
    mark('walk_field', cell=[31, 185])
    enemy = battle.choose(p, 5)
    assert '琥珀球' in p.locator('#target-health').inner_text()
    mark('select', kind=5)
    move_control(p, 'battle-approach')
    mark('approach', kind=5)
    p.wait_for_function('window.amberDraws > 0', timeout=5000)
    assert p.locator('#monster-list').input_value() == enemy
    ui.shot(p, 'amber')
    mark('check_draw', excluded=True)
    battle.command(p, 'battle-attack')
    mark('attack')
    p.locator('#drop-list option[data-kind="376"][data-mine=true]').wait_for(state='attached', timeout=45000)
    mark('combat')
    assert not p.locator(f'#monster-list option[value="{enemy}"]').count()
    assert battle.xp(p) > 0 and market.gold(p) > 1000
    assert '碎玻璃片' in p.locator('#drop-list option[data-kind="376"]').text_content()
    mark('check_drop', excluded=True)
    pickup(p, 376)
    mark('pickup', kind=376)
    core = p.locator('#drop-list option[data-kind="100005"][data-mine=true]').count()
    if core:
        pickup(p, 100005)
        mark('pickup', kind=100005)
    market.panel(p)
    market.choose(p, 376)
    assert '碎玻璃片' in p.locator('#item-name').inner_text()
    assert '修灯人' in p.locator('#item-description').inner_text()
    ui.shot(p, 'shard')
    market.panel(p, False)
    loot = inventory(p)
    assert loot['shards'] == 1 and loot['cores'] == core and loot['quest'] == 1
    mark('check_item', excluded=True)

    world.nav(p, '057')
    arrive(p, '057')
    mark('walk_back', zone='057')
    p.locator('#quest-list').select_option('401')
    if campaign.quest(p, 401)['near'] != 'true':
        move_control(p, 'quest-go')
    mark('walk_npc', zone='057')
    with p.expect_response(ui.BASE + '/api/game') as accepted:
        receipt = battle.command(p, 'quest-submit')
    mark('quest_finish')
    result = inventory(p)
    assert result == dict(loot, shards=0, quest=2, version=loot['version']+1,
                          level=campaign.level(p), xp=loot['xp']+12)
    assert p.locator('#quest-submit').is_disabled()
    ui.shot(p, 'reward')
    # Separate idempotency and rejection probes; neither grants progress.
    replay = probe(p, 'game', accepted.value.request.post_data_json)
    assert replay == dict(receipt, replayed=True)
    deny(p, 'quest_finish', 401, 'ALREADY_CLAIMED')
    assert inventory(p) == result
    saved = snapshot(p)['world']['game']
    assert saved['grants']['quest:401']
    ui.logout(p)
    p.context.close()

    p = ui.open_page(browser)
    assert ui.login(p, 'A')[0]['id'] == cid
    world.enter(p, ui.NAMES[0], cid)
    p.locator('#quest-list').select_option('401')
    assert p.locator('#quest-submit').is_disabled() and inventory(p) == result
    loaded = snapshot(p)['world']['game']
    for key in ['version', 'bag', 'grants', 'armor', 'weapon', 'points']:
        assert loaded[key] == saved[key]
    assert loaded['pets']['list'] == saved['pets']['list']
    assert loaded['quests']['states'] == saved['quests']['states']
    ui.logout(p)
    assert not ui.errors and ui.paths['/api/login'] == 2 and not ui.paths['/live-connection.js']
    report = dict(chrome=browser.version, suite='s9a-play', quest=401, kind=5,
                  loot=loot, saved=result, replay=True, duplicate='ALREADY_CLAIMED',
                  fresh_login=True, rendered=True, segments=segments)
    data = json.dumps(report, sort_keys=True)
    (ui.ART / 'report.json').write_text(data + '\n', encoding='utf-8')
    print(ui.ART.relative_to(ROOT), data, flush=True)


def main():
    ops.guard()
    assert ops.ui is ui
    ui.credentials = {'A': (os.environ.pop('S1_USER_A'), os.environ.pop('S1_PASS_A'))}
    for key in list(os.environ):
        if key.startswith(('S1_', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            os.environ.pop(key)
    target = ROOT / 'var/v010'
    assert target.resolve() == target
    target.mkdir(parents=True, exist_ok=True)
    ui.ART = Path(tempfile.mkdtemp(prefix='increment-', dir=target))
    with ops.sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        try:
            run(chrome)
        finally:
            chrome.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name, frame.lineno)
        raise SystemExit(type(exc).__name__) from None
