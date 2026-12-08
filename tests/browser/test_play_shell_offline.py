"""T334 real Chrome layout checks; isolated static server, no game connection.

UI navigation is exercised through actual buttons. This is not live gameplay
or an original-client visual comparison. No API request is permitted.
"""
import argparse
import subprocess
import hashlib
import http.server
import json
import os
from pathlib import Path
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--minimap', action='store_true', help='Add explicitly synthetic minimap lifecycle checks')
    args = parser.parse_args()
    out = (args.output or ROOT / 'var/t334-play-shell-offline').resolve()
    if not out.is_relative_to((ROOT / 'var').resolve()) or out == (ROOT / 'var').resolve():
        parser.error('Output must be under repository var/')
    if args.output and out.exists():
        parser.error('Explicit output must be fresh')
    out.mkdir(parents=True, exist_ok=not bool(args.output))
    sources = ['web/index.html', 'web/world-player.js', 'web/play-shell.js',
               'web/play-shell.css', 'web/minimap-ui.js', 'web/minimap-ui.css',
               'web/live-connection.js', 'web/navigation.js', 'tests/browser/test_skills_browser.py',
               'tests/fixtures/transition-entry-fixture.json', 'tests/fixtures/gameplay-fixture.json',
               'tests/fixtures/entry-packets.json', 'tests/browser/test_play_shell_offline.py']
    source_hashes = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                     for p in sources if (ROOT / p).is_file()}
    report = dict(status='running', actual_game_server=False, synthetic_events=args.minimap,
                  commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  source_sha256=source_hashes, checks=[], errors=[], forbidden=[])

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT / 'web'), **kwargs)

        def log_message(self, *args):
            pass

        def do_POST(self):
            report['forbidden'].append(self.path)
            self.send_error(403)

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get(
                'LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
                headless=True)
            report['browser'] = browser.version
            page = browser.new_page(viewport={'width': 1440, 'height': 900},
                                    service_workers='block')
            page.on('pageerror', lambda e: report['errors'].append(str(e)))

            def route(r):
                if (r.request.url.startswith(origin + '/') and r.request.method == 'GET'
                        and not urlsplit(r.request.url).path.startswith('/api/')):
                    r.continue_()
                else:
                    report['forbidden'].append(r.request.url)
                    r.abort()

            page.route('**/*', route)
            page.goto(origin + '/')
            page.wait_for_function('!!window.worldPreview && !!window.gameplay')
            assert page.evaluate('''()=>{const ids=[...document.querySelectorAll('[id]')].map(n=>n.id);
              return ids.length===new Set(ids).size}'''), 'Duplicate DOM IDs'
            bounds = page.locator('#world').bounding_box()
            assert bounds and bounds['y'] < 350 and bounds['height'] >= 350, bounds
            assert page.locator('#character-login').is_visible()
            assert page.locator('#center').is_visible()
            assert not page.locator('#live-fault').is_visible()
            assert not page.locator('#movement-budget').is_visible()
            assert not page.locator('#replay').is_visible()
            report['checks'].append('Desktop map visible first; login/camera present; debug closed; unique IDs')
            report['desktop_canvas'] = bounds
            page.screenshot(path=str(out / 'desktop.png'))

            # Exercise the actual proportional canvas pointer path after CSS resizing.
            target = page.evaluate('''()=>{const v=worldPreview,c=v.sim.player.cell;
              const t=[{x:c.x+1,y:c.y},{x:c.x-1,y:c.y},{x:c.x,y:c.y+1}].find(t=>v.nav.walkable(t));
              if(!t)throw Error('No adjacent offline walkable cell');
              const p=v.screen(t),canvas=document.getElementById('world'),r=canvas.getBoundingClientRect();
              return {cell:t,x:r.left+p.x*r.width/canvas.width,y:r.top+p.y*r.height/canvas.height}}''')
            page.mouse.click(target['x'], target['y'])
            page.wait_for_function('t=>worldPreview.sim.player.cell.x===t.x&&worldPreview.sim.player.cell.y===t.y', arg=target['cell'])
            report['checks'].append('Actual resized canvas click moves offline actor to the selected cell; no game request')

            # SkillPanel owns this shortcut; wrapping it must not conceal its panel.
            page.locator('body').click(position={'x': 5, 'y': 5})
            page.keyboard.press('i')
            assert page.locator('#skills-panel').is_visible(), 'I must reveal skills'
            page.keyboard.press('i')
            assert not page.locator('#skills-panel').is_visible()
            page.locator('#sound-volume').focus()
            page.keyboard.press('i')
            assert not page.locator('#skills-panel').is_visible(), 'I inside input must not open skills'
            report['checks'].append('Existing I shortcut works and preserves input focus exclusion without API')

            # Every shell trigger must reveal its actual controlled container,
            # without bypassing the existing game action handlers.
            triggers = page.locator('[data-panel-target]')
            assert triggers.count() >= 3, 'Expected normal panel navigation'
            for i in range(triggers.count()):
                button = triggers.nth(i)
                controlled = button.get_attribute('aria-controls')
                assert controlled
                button.click()
                assert page.locator('#' + controlled).is_visible(), controlled
                report['checks'].append('Panel navigation: ' + controlled)
                page.locator('[data-panel-close="' + controlled + '"]').click()
                assert not page.locator('#' + controlled).is_visible()
                assert button.get_attribute('aria-expanded') == 'false'

            if args.minimap:
                from test_skills_browser import snapshot
                seed = snapshot()
                seed['world']['player']['name'] = 'OFFLINE MINIMAP'
                await_sync = """async seed=>{const s=structuredClone(seed),d=MAP_WORLDS[s.map];
                  s.world.map_collision={schema:1,status:'active',map:s.map,epoch:s.epoch,entry_generation:1,revision:0,
                    profile:MapCollision.PROFILE,map_sha256:d.region_metadata.source_sha256['map/'+s.map+'.xmp'],
                    width:d.width,height:d.height,flags_b64:d.flags_b64,metadata_b64:d.metadata_b64,
                    initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
                  await worldPreview.live.sync(s,worldPreview.live.generation);worldPreview.setPaused(true);worldPreview.render()}"""
                page.locator('#minimap-toggle').click()
                assert not page.locator('#minimap-canvas').is_visible()
                page.evaluate(await_sync, seed)
                assert page.locator('#minimap-canvas').is_visible()
                before = page.locator('#minimap-position').inner_text()
                # Accepted-motion event, not a click/POST. Explicitly synthetic.
                page.evaluate("""async()=>{const v=worldPreview,l=v.live,c=v.sim.player.cell;
                    const t=[{x:c.x+1,y:c.y},{x:c.x-1,y:c.y},{x:c.x,y:c.y+1}].find(t=>v.nav.walkable(t));
                    if(!t)throw Error('No adjacent walkable synthetic cell');
                    await l.event({type:'update',id:l.lastId+1,epoch:l.epoch,slot:0,
                      cell:[c.x,c.y],target:[t.x,t.y],budget:5,deadline:l.serverNow()+5000,received_ms:l.bridgeNow(),delay_ms:0});v.advance(1000)}""")
                assert page.locator('#minimap-position').inner_text() != before
                page.locator('#minimap-panel').screenshot(path=str(out / 'minimap.png'))
                page.evaluate("async()=>{const l=worldPreview.live;await l.event({type:'phase',id:l.lastId+1,epoch:l.epoch+1,phase:'reconnecting'})}")
                assert not page.locator('#minimap-canvas').is_visible()
                assert page.locator('#minimap-position').inner_text() == '坐标：待同步'
                seed['epoch'] += 2
                page.evaluate(await_sync, seed)
                assert page.locator('#minimap-canvas').is_visible()
                # A map load clears its old location until a new world snapshot.
                next_map = '057' if seed['map'] != '057' else '111'
                page.evaluate("async id=>{await worldPreview.switchMap(id)}", next_map)
                assert not page.locator('#minimap-canvas').is_visible()
                seed['map'] = seed['world']['map'] = next_map
                seed['epoch'] += 1
                page.evaluate(await_sync, seed)
                assert next_map in page.locator('#minimap-map-name').inner_text()
                assert page.locator('#minimap-canvas').is_visible()
                page.locator('[data-panel-close="minimap-panel"]').click()
                page.keyboard.press('m')
                assert not page.locator('#minimap-panel').is_visible()
                page.evaluate("window.dispatchEvent(new Event('pagehide'))")
                assert page.locator('#minimap-position').inner_text() == '坐标：待同步'
                report['checks'].append('Synthetic minimap: normal button, accepted movement, disconnect clear, fresh snapshot, map switch, pagehide clear; M unchanged; zero API')

            page.set_viewport_size({'width': 390, 'height': 844})
            page.evaluate('window.scrollTo(0,0)')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), 'Mobile page overflow'
            assert page.locator('#world').bounding_box()['width'] <= 390
            page.screenshot(path=str(out / 'mobile.png'))
            report['checks'].append('390px viewport has no page-wide overflow')
            assert not report['errors'] and not report['forbidden'], report
            assert all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h
                       for p, h in source_hashes.items())
            report['status'] = 'passed'
            browser.close()
    except Exception as e:
        report['status'] = 'failed'
        report['failure'] = str(e)
        raise
    finally:
        server.shutdown()
        server.server_close()
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
