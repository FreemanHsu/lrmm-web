"""T561 finite normal-index offline map003 check. Import is inert.

Root alone runs Chrome. No hydration, live server, credentials, build or cache writes.
"""
import argparse
from datetime import datetime, timezone
import functools
import hashlib
import http.server
import json
from pathlib import Path
import threading
import time
import traceback
from urllib.parse import urlsplit

# These pure helpers retain their own ROOT; never monkey-patch the legacy runner.
from test_hair_avatar_offline import (
    CHROME, MAX_REQUESTS, MAX_REPORT_BYTES, MAX_SCREENSHOT_BYTES, MAX_SECONDS,
    request_kind, sha, static_files,
)

ROOT = Path(__file__).resolve().parents[2]
SELF = 'tests/browser/test_map003_offline.py'
EVIDENCE = 'docs/evidence/t559-map003-source.json'
SOURCES = (SELF, EVIDENCE, 'tests/browser/test_hair_avatar_offline.py',
           'tests/unit/test_map003_browser_driver.py')
ARTIFACTS = {'ground-atlas.png', 'objects-atlas.png', 'world.json',
             'world-data.js', 'world-validation.json'}
MAP_SEQUENCE = ('057', '003', '111', '003')


def fresh_output(value):
    out = (ROOT / value).resolve()
    if out.parent != ROOT / 'var' or not out.name.startswith('t561-map003-browser-') or out.exists():
        raise ValueError('Fresh dedicated output required')
    return out


def hashes():
    return {str(p.relative_to(ROOT)): sha(p) for p in [*(ROOT / s for s in SOURCES), *static_files()]}


def artifact_fingerprints(web, evidence):
    expected = evidence['output_sha256']
    if set(expected) != ARTIFACTS:
        raise ValueError('T559 must identify exactly five map003 artifacts')
    actual = {name: sha(web / 'maps/003' / name) for name in sorted(ARTIFACTS)}
    if actual != expected:
        raise ValueError('Map003 artifacts differ from T559')
    return actual


MEASURE = """expected=>{
 const v=worldPreview,d=v.data,c=document.getElementById('world');v.render();
 const b=Uint8Array.from(atob(d.flags_b64),x=>x.charCodeAt(0)),counts={};
 for(const x of b)counts[x]=(counts[x]||0)+1;
 const rgba=c.getContext('2d').getImageData(0,0,c.width,c.height).data,colors=new Set();
 for(let i=0;i<rgba.length;i+=400)colors.add(Array.from(rgba.slice(i,i+4)).join(','));
 return {map:d.map,width:d.width,height:d.height,spawn:d.spawn,pet_spawn:d.pet_spawn,
  preview:d.preview||null,flags_length:b.length,metadata_length:atob(d.metadata_b64).length,
  flags:counts,nav_matches:v.nav.flags.length===b.length&&Array.from(v.nav.flags).every((x,i)=>x===b[i]),
  source_matches:!expected||(d.flags_b64===expected.flags_b64&&d.metadata_b64===expected.metadata_b64),
  player:[v.sim.player.cell.x,v.sim.player.cell.y],pets:v.sim.pets.map(a=>[a.cell.x,a.cell.y]),
  preview_walkable:[v.sim.player,...v.sim.pets].every(a=>v.nav.walkable(a.cell)),
  stationary:[v.sim.player,...v.sim.pets].every(a=>a.route.length===0),
  offline:!v.liveMode&&v.liveWorld===null&&!v.live.ready,
  canvas:[c.width,c.height],sample_colors:colors.size,draw_order:v.drawOrder,
  ground_tiles:d.ground.length,objects:d.objects.length,
  title:document.getElementById('map-title').textContent,label:d.label,
  status:document.getElementById('status').textContent};
}"""


def validate_measurement(m, map_id, expected=None, evidence=None):
    assert m['map'] == map_id and m['offline']
    assert m['player'] == m['spawn'] and len(m['pets']) == 3 and m['pets'][0] == m['pet_spawn']
    assert m['stationary'] and m['preview_walkable'] and m['nav_matches'] and m['source_matches']
    assert m['flags_length'] == m['width'] * m['height'] and m['metadata_length'] == m['flags_length'] * 2
    assert m['title'] == m['label'] and m['sample_colors'] > 30 and m['canvas'] == [1280, 820]
    assert {'character', 'pet', 'pet-2', 'pet-3'} <= {row['id'] for row in m['draw_order']}
    if map_id == '003':
        assert [m['width'], m['height']] == [256, 256]
        assert m['title'] == expected['label'] == '马吉利塔北部' and '离线演示点' in m['status']
        assert m['preview'] == evidence['preview']['preview'] == expected['preview']
        assert m['preview']['purpose'] == 'offline preview only, not server spawn'
        assert m['spawn'] == expected['spawn'] and m['pet_spawn'] == expected['pet_spawn']
        assert m['flags'] == evidence['export_summary']['flags']
        assert m['objects'] == len(expected['objects']) == evidence['export_summary']['objects'] == 498
        assert m['ground_tiles'] == len(expected['ground']) == evidence['export_summary']['ground_tiles'] == 16384
        assert any(isinstance(row['id'], int) for row in m['draw_order'])


TEXTURES = """async()=>{const d=worldPreview.data;
 return Promise.all([d.ground_atlas,d.objects_atlas].map(src=>new Promise((resolve,reject)=>{
  const i=new Image();i.onload=()=>resolve({src,width:i.naturalWidth,height:i.naturalHeight,complete:i.complete});
  i.onerror=()=>reject(Error('Atlas load failed'));i.src=src})));}
"""


def validate_textures(textures, expected):
    ground, objects = textures
    assert [t['src'] for t in textures] == [expected['ground_atlas'], expected['objects_atlas']]
    assert all(t['complete'] and 0 < t['width'] <= 16384 and 0 < t['height'] <= 16384 for t in textures)
    assert all(t >= 0 and (t % 16 + 1)*128 <= ground['width'] and (t//16 + 1)*64 <= ground['height'] for t in expected['ground'])
    assert all(t['sx'] >= 0 and t['sy'] >= 0 and t['w'] > 0 and t['h'] > 0 and
               t['sx']+t['w'] <= objects['width'] and t['sy']+t['h'] <= objects['height'] for t in expected['textures'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    try:
        out = fresh_output(args.output)
    except ValueError:
        parser.error('--output must be a fresh var/t561-map003-browser-* directory')
    out.mkdir(parents=True)
    report = dict(status='running', offline=True, synthetic_hydration=False, actual_game_server=False,
                  actual_browser=False, started_utc=datetime.now(timezone.utc).isoformat(),
                  measurements=[], screenshots=[], static_requests=[], blocked_requests=0,
                  api_attempts=0, websocket_attempts=0, pageerrors=0, console_errors=0,
                  response_errors=0, budget_exceeded=False, cleanup={},
                  limits=['Normal offline preview only; no real entry, movement, recovery or task completion.',
                          'T559 source/pixel and navigation evidence reused, not rerun here.',
                          'Preview actors/coordinates are not server state or spawn points.',
                          'Page isolation is not an audit of all operating-system network traffic.'])
    server = thread = pw = browser = page = None
    stage, started, requests = 'preflight', time.monotonic(), 0
    web = (ROOT / 'web').resolve()

    def shot(name):
        assert page.locator('#t561-offline').is_visible()
        page.locator('.stage').screenshot(path=str(out / name))
        report['screenshots'].append(name)
        assert (out / name).stat().st_size <= MAX_SCREENSHOT_BYTES

    try:
        report['source_sha256_start'] = hashes()
        evidence = json.loads((ROOT / EVIDENCE).read_text())
        report['map003_artifact_sha256'] = artifact_fingerprints(web, evidence)
        expected = json.loads((web / 'maps/003/world.json').read_text())
        allowed = {'/' + str(p.relative_to(web)) for p in static_files()} | {'/'}
        report['static_whitelist_sha256'] = hashlib.sha256('\n'.join(sorted(allowed)).encode()).hexdigest()

        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                target = Path(self.translate_path(self.path)).resolve()
                if request_kind('GET', origin+self.path, origin, allowed) != 'static' or not target.is_relative_to(web):
                    self.do_POST()
                    return
                super().do_GET()

            def do_POST(self):
                report['blocked_requests'] += 1
                self.send_error(403)

            do_HEAD = do_PUT = do_DELETE = do_OPTIONS = do_PATCH = do_POST

        stage = 'static_server'
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(web)))
        assert server.server_port != 18800
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        stage = 'launch_chrome'
        browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                                    args=['--disable-background-networking', '--disable-component-update', '--no-first-run'])
        report.update(actual_browser=True, browser_version=browser.version)
        context = browser.new_context(viewport={'width':1440, 'height':1100}, service_workers='block')

        def route(r):
            nonlocal requests
            requests += 1
            if requests > MAX_REQUESTS or time.monotonic()-started > MAX_SECONDS:
                report['budget_exceeded'] = True
            if not report['budget_exceeded'] and request_kind(r.request.method, r.request.url, origin, allowed) == 'static':
                report['static_requests'].append(urlsplit(r.request.url).path)
                r.continue_()
            else:
                report['blocked_requests'] += 1
                report['api_attempts'] += int(urlsplit(r.request.url).path.startswith('/api'))
                r.abort()

        def block_ws(ws):
            report['websocket_attempts'] += 1
            ws.close()

        context.route('**/*', route)
        context.route_web_socket('**/*', block_ws)
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror', lambda e: report.update(pageerrors=report['pageerrors']+1))
        page.on('console', lambda m: report.update(console_errors=report['console_errors']+1) if m.type == 'error' else None)
        page.on('response', lambda r: report.update(response_errors=report['response_errors']+1) if r.status >= 400 else None)
        stage = 'normal_index'
        page.goto(origin + '/')
        page.wait_for_function('!!window.worldPreview?.live && !!window.gameplay')
        page.evaluate("""()=>{worldPreview.setPaused(true);const badge=document.createElement('div');
          badge.id='t561-offline';badge.textContent='T561 · OFFLINE · 无实服 · 离线演示点不是出生点';
          badge.style='position:absolute;top:0;left:0;z-index:100;background:#831f0b;color:white;padding:10px;font:bold 18px sans-serif';
          document.querySelector('.stage').append(badge)}""")
        page.locator('#debug-tools > summary').click()
        for index, map_id in enumerate(MAP_SEQUENCE):
            stage = f'dropdown_{index}_{map_id}'
            if index:
                page.locator('#map').select_option(map_id)
            page.wait_for_function('(id)=>worldPreview.data.map===id', arg=map_id)
            measurement = page.evaluate(MEASURE, expected if map_id == '003' else None)
            report['measurements'].append(measurement)
            validate_measurement(measurement, map_id, expected, evidence)
            shot(f'{index:02d}-map{map_id}-offline.png')
        stage = 'atlas_dimensions'
        report['textures'] = page.evaluate(TEXTURES)
        validate_textures(report['textures'], expected)
        stage = 'final_checks'
        assert {'/', '/maps/003/world-data.js', '/' + expected['ground_atlas'], '/' + expected['objects_atlas']} <= set(report['static_requests'])
        assert all(report[k] == 0 for k in ('blocked_requests', 'api_attempts', 'websocket_attempts',
                                          'pageerrors', 'console_errors', 'response_errors'))
        assert not report['budget_exceeded'] and time.monotonic()-started <= MAX_SECONDS
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error_type=type(error).__name__)
        (out / 'failure.txt').write_text(traceback.format_exc())
        if page and not page.is_closed():
            try:
                shot('failure-offline.png')
            except Exception:
                pass
    finally:
        # Independent cleanup: one failed close must not suppress the others or the report.
        actions = [('browser_closed', lambda: browser.close()), ('playwright_stopped', lambda: pw.stop()),
                   ('server_closed', lambda: (server.shutdown() if thread and thread.is_alive() else None,
                                              server.server_close(), thread.join(timeout=5) if thread else None))]
        for (name, action), resource in zip(actions, (browser, pw, server)):
            try:
                if resource:
                    action()
                report['cleanup'][name] = True
            except Exception:
                report['cleanup'][name] = False
        if thread and thread.is_alive():
            report['cleanup']['server_closed'] = False
        try:
            report['source_sha256_end'] = hashes()
        except Exception:
            report['source_sha256_end'] = None
        report['source_hashes_stable'] = bool(report.get('source_sha256_start')) and report.get('source_sha256_start') == report['source_sha256_end']
        if not report['source_hashes_stable'] or not all(report['cleanup'].values()):
            report.update(status='failed', finalization_failed=True)
        report['screenshot_sha256'] = {name:sha(out/name) for name in report['screenshots']}
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        encoded = json.dumps(report, ensure_ascii=False, indent=2)+'\n'
        if len(encoded.encode()) > MAX_REPORT_BYTES:
            report = dict(status='failed', failed_stage='report_budget',
                          original_failed_stage=report.get('failed_stage'),
                          source_hashes_stable=report['source_hashes_stable'],
                          cleanup=report['cleanup'], screenshots=report['screenshots'])
            encoded = json.dumps(report, ensure_ascii=False)+'\n'
        (out / 'report.json').write_text(encoded)
        print(json.dumps({k:report.get(k) for k in ('status', 'failed_stage', 'source_hashes_stable', 'cleanup')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
