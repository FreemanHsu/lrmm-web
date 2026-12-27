"""I19. Keep one ordinary document through all three logins."""
import argparse
from pathlib import Path
import platform
import subprocess
import tempfile
import traceback

from ..lab import BASE, PINS, ROOT, Installation
from ..party.main import OUTPUT, digest, log, save, ui
from ..panels.checks import category
from .checks import PLAYERS, group, mapping, sequence


def command(p, actor, rows, action, trigger):
    with p.expect_response(BASE+'/api/game') as event:
        trigger()
    response = event.value
    body, reply = response.request.post_data_json, response.json()
    assert response.status == 200 and body['action'] == action
    assert reply['request_id'] == body['request_id']
    value = body['target'] if action == 'grant' else body['key']
    assert value == ('gold' if action == 'grant' else PLAYERS[actor][2])
    if action == 'cast':
        _, _, _, _, name, mp = PLAYERS[actor]
        assert name in reply['result'] and f'{mp} MP' in reply['result']
    row = dict(actor=actor, action=action, value=value, request_id=reply['request_id'],
               version=reply['version'], epoch=body['epoch'], entry=body['entry_generation'])
    rows.append(row)
    log('command', **row)
    p.wait_for_function("v=>+document.querySelector('#battle-panel').dataset.version>=v", arg=reply['version'])


def read_bar(p, actor, trained, label):
    if trained:
        p.locator('#quick-'+PLAYERS[actor][2]+':enabled').wait_for()
    rows = p.locator('#skill-list').evaluate("""s=>{
      const buttons=document.querySelectorAll('#skill-quick button');
      if(s.options.length!==buttons.length)throw Error('bar length');
      return Array.from(s.options,(o,i)=>({
        key:o.value,name:o.textContent.split(' · ')[0],level:+o.dataset.level,mp:+o.dataset.mp,
        id:buttons[i].id,caption:buttons[i].textContent,title:buttons[i].title,
        disabled:buttons[i].disabled
      }));
    }""")
    mapping(actor, rows, trained)
    log('bar', label=label, actor=actor, rows=rows)
    return rows


def cleared(p):
    assert not p.locator('#skill-list option,#skill-quick button,#world[data-player]').count()
    for selector in ('#skill-detail', '#skill-status', '#skill-points', '#game-gold'):
        assert not p.locator(selector).text_content()
    assert not p.locator('#chat-text').input_value()


def exercise(site, browser):
    p = ui.open_page(browser)
    navigations, ids, commands, sessions = [], {}, [], []
    p.on('framenavigated', lambda frame: navigations.append(True) if frame == p.main_frame else None)
    for turn, actor in enumerate('ABA'):
        template, career, skill, digit, _, mp = PLAYERS[actor]
        other = 'B' if actor == 'A' else 'A'
        prior = ui.NAMES[PLAYERS[other][0]]
        name = ui.NAMES[template]
        label = str(turn+1)+'-'+actor
        start = len(commands)
        roles = ui.login(p, actor)
        assert prior not in p.content()
        if turn < 2:
            assert roles == []
            ids[actor] = ui.create(p, template)
        else:
            role, = roles
            assert (role['name'], role['type'], role['id'], role['gold']) == (name, template, ids[actor], '990')
        cid = ids[actor]
        assert len(set(ids.values())) == len(ids)
        slot, = p.locator('#character-selection label:has(input:not([hidden]))').all()
        assert slot.get_attribute('data-entry-type') == str(template)
        assert name in slot.inner_text() and prior not in p.content()
        slot.click()
        with p.expect_response(BASE+'/api/characters/select') as event:
            ui.click(p, '进入游戏')
        assert event.value.status == 202
        ui.phase(p, 'online')
        p.locator(f'#world[data-player="{cid}"][data-map="057"]').wait_for()
        p.locator('#social-toggle').wait_for()
        assert prior not in p.content() and name in p.locator('#battle-hud .party-card').first.inner_text()
        assert p.locator('#skill-list').input_value() == 'fireball'
        assert not p.locator('#chat-text').input_value()
        if turn < 2:
            read_bar(p, actor, False, label+'-fresh')
            assert p.locator('#game-gold').inner_text() == '0 GP'
            command(p, actor, commands, 'grant', p.locator('#grant-gold').click)
            p.locator('#skill-list').select_option(skill)
            command(p, actor, commands, 'learn', p.locator('#skill-learn').click)
        bar = read_bar(p, actor, True, label)
        assert p.locator('#game-gold').inner_text() == '990 GP'
        assert p.locator('#skill-panel').get_attribute('data-points') == '1'
        if turn == 2:
            assert bar == sessions[0]['bar']
        p.locator('#skill-list').select_option(career)
        p.locator('#skill-quick').scroll_into_view_if_needed()
        ui.shot(p, label+'-bar')
        meter = p.locator('#battle-hud .party-card').first.locator('.mp')
        initial = 50 if turn < 2 else sessions[0]['mp']
        assert meter.inner_text() == f'MP {initial} / 50'
        before = ui.paths['/api/game']
        p.locator('#social-toggle').click()
        field = p.locator('#chat-text')
        field.fill('草稿'+actor)
        field.press(digit)
        assert field.input_value() == '草稿'+actor+digit
        field.press('Escape')
        p.locator('#social-toggle:focus').wait_for()
        p.keyboard.press('F'+PLAYERS[other][3])
        p.keyboard.press('F9')
        p.wait_for_timeout(350)
        assert ui.paths['/api/game'] == before and not ui.paths['/api/social']
        command(p, actor, commands, 'cast', lambda: p.keyboard.press('F'+digit))
        meter.filter(has_text=f'MP {initial-mp} / 50').wait_for()
        p.locator('#skill-status[data-casting=""]').wait_for(state='attached')
        assert ui.paths['/api/game'] == before+1
        p.locator('#battle-hud').scroll_into_view_if_needed()
        ui.shot(p, label+'-cast')
        rows = commands[start:]
        epoch, = {r['epoch'] for r in rows}
        assert len({r['entry'] for r in rows}) == 1
        if turn == 2:
            assert epoch > sessions[0]['epoch']
        ui.logout(p)
        cleared(p)
        assert not navigations and p.context.pages == [p]
        sessions.append(dict(actor=actor, cid=cid, epoch=epoch, bar=bar, digit=digit, focus='social-toggle',
                             stale_commands=0, cleared=True, mp=initial-mp))
        log('logout-clean', actor=actor, epoch=epoch)
    sequence(commands)
    for endpoint, count in {'login':3,'characters/create':2,'characters/select':3,'logout':3,'game':7,
                            'move':0,'social':0,'party':0,'guild':0,'trade':0}.items():
        assert ui.paths['/api/'+endpoint] == count
    assert not ui.errors and not ui.paths['/live-connection.js']
    final = site.check()
    assert not final['active'] and final['characters'] == site.baseline['characters']+2
    assert final['gold'] == site.baseline['gold']+1980
    assert all(final[k] == site.baseline[k] for k in ('accounts', 'bank'))
    save('result', dict(sessions=sessions, commands=commands, pages=1, navigations=0, gold_delta=1980))
    print('Verified I19 A-B-A', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation', choices=['winpc2','winpc3','winpc4'])
    parser.add_argument('group', type=group)
    args = parser.parse_args()
    site = Installation(args.installation)
    assert site.proof['package'] == PINS['rc6' if args.installation == 'winpc2' else 'rc7'] and not site.baseline['active']
    ui.credentials = site.players(args.group)
    assert set(ui.credentials) == {'A','B'} and len({v[0] for v in ui.credentials.values()}) == 2
    assert OUTPUT.resolve() == OUTPUT
    OUTPUT.mkdir(parents=True, exist_ok=True)
    ui.BASE, ui.URL = BASE, BASE+'/?mode=remake'
    ui.ART = Path(tempfile.mkdtemp(prefix='switchkeys-', dir=OUTPUT))
    print(ui.ART, flush=True)
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        try:
            save('run', dict(site.proof, group=args.group, system_id=site.system_id,
                 platform=platform.platform(), chrome=browser.version,
                 scripts={f.name:digest(f) for f in [Path(__file__), Path(__file__).with_name('checks.py')]},
                 head=subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip()))
            exercise(site, browser)
        finally:
            browser.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name, frame.lineno, frame.name)
        raise SystemExit(type(exc).__name__+' '+category(exc)) from None
