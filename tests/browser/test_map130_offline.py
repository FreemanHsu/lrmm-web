"""T192 bounded actual Chrome, offline map130 acceptance on normal index.

Import is inert. Only a new random loopback static server is used. ALL API,
external HTTP and WebSocket requests are blocked. No gateway, config, SQL, game,
Git, build or production mutation. Synthetic hydration is explicitly labeled.
"""
import argparse
import base64
from collections import Counter
from datetime import datetime, timezone
import functools
import hashlib
import http.server
import json
from pathlib import Path
import threading
import traceback
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
SELF = 'tests/browser/test_map130_offline.py'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def static_files():
    web = (ROOT / 'web').resolve()
    return [p for p in sorted(web.rglob('*')) if p.is_file() and p.resolve().is_relative_to(web)]


def hashes():
    return {str(p.relative_to(ROOT)): sha(p) for p in [ROOT / SELF, *static_files()]}


def fresh_output(value):
    out = (ROOT / value).resolve()
    if out.parent != ROOT / 'var' or not out.name.startswith('t192-map130-browser-') or out.exists():
        raise ValueError('Fresh dedicated output required')
    return out


def request_kind(method, url, origin, allowed):
    """The only continuation is a canonical, allowlisted self-origin static GET."""
    try:
        owned, parsed = urlsplit(origin), urlsplit(url)
        if (owned.scheme != 'http' or owned.hostname != '127.0.0.1' or owned.port in (None, 18800)
                or owned.username or owned.password or owned.path or owned.query or owned.fragment):
            return 'blocked'
        if (parsed.scheme, parsed.netloc) != (owned.scheme, owned.netloc) or parsed.query or parsed.fragment:
            return 'blocked'
        path = parsed.path
        if unquote(path) != path or '..' in path.split('/') or '\\' in path or '//' in path:
            return 'blocked'
        if method == 'GET' and path in allowed and not path.startswith('/api'):
            return 'static'
    except ValueError:
        pass
    return 'blocked'


def synthetic_state(cell):
    """Entirely constructed presentation input; not a parsed server snapshot."""
    player = dict(name='OFFLINE SYNTHETIC', entity_id=192, type=0, color=0,
                  level=1, cell=list(cell), budget=5, appearance=0, status=0,
                  hp=10, max_hp=10, gold=0, stats=[0]*10+[10,10,10,10])
    world = dict(map='130', player=player, pets={}, pet_roster_revision=0,
                 pets_snapshot_complete=True, entities={}, drops={}, pickup_pending={},
                 inventory=dict(pocket={}, equipment={}), inventory_operation=None,
                 npc_block_centers=[], skills=[], skill_points=0, skills_snapshot_complete=True,
                 clock=dict(server_tick=0, received_ms=0, rtt_ms=0, source='offline-synthetic'))
    latest = [dict(slot=0, generation=0, motion_revision=0, cell=list(cell), target=list(cell),
                   budget=5, deadline=0, received_ms=0, delay_ms=0, position_valid=True)]
    return dict(offline=True, synthetic=True, mode='offline-fixture', phase='online', ready=True,
                epoch=192, metrics=[], latest=latest, map='130', delay_ms=0,
                world=world, npc_session={}, npc_capabilities={})


MEASURE = """()=>{
 const v=worldPreview,d=v.data,c=document.getElementById('world');v.render();
 const b=Uint8Array.from(atob(d.flags_b64),x=>x.charCodeAt(0)),counts={};
 for(const x of b)counts[x]=(counts[x]||0)+1;
 const rgba=c.getContext('2d').getImageData(0,0,c.width,c.height).data,colors=new Set();
 for(let i=0;i<rgba.length;i+=400)colors.add(Array.from(rgba.slice(i,i+4)).join(','));
 return {map:d.map,width:d.width,height:d.height,spawn:d.spawn,pet_spawn:d.pet_spawn,
  preview:d.preview||null,flags_length:b.length,metadata_length:atob(d.metadata_b64).length,
  flags:counts,nav_matches:Array.from(v.nav.flags).every((x,i)=>x===b[i]),
  player:[v.sim.player.cell.x,v.sim.player.cell.y],pets:v.sim.pets.length,
  spawn_walkable:v.nav.walkable({x:d.spawn[0],y:d.spawn[1]}),
  pet_walkable:v.nav.walkable({x:d.pet_spawn[0],y:d.pet_spawn[1]}),
  route_length:v.sim.player.route.length,canvas:[c.width,c.height],sample_colors:colors.size,
  draw_order:v.drawOrder,ground_tiles:d.ground.length,objects:d.objects.length,
  title:document.getElementById('map-title').textContent,status:document.getElementById('status').textContent};
}"""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    try:
        out = fresh_output(args.output)
    except ValueError:
        parser.error('--output must be a fresh var/t192-map130-browser-* directory')
    out.mkdir(parents=True)
    report = dict(status='running', offline=True, synthetic_hydration=True, actual_game_server=False,
                  actual_browser=False, started_utc=datetime.now(timezone.utc).isoformat(),
                  source_sha256_start=hashes(), steps=[], measurements=[], screenshots=[],
                  static_requests=[], blocked_requests=0, api_attempts=0, websocket_attempts=0,
                  pageerrors=0, console_error_count=0, static_response_errors=0,
                  cleanup=dict(browser_closed=False, server_closed=False),
                  limits=['Normal index, production renderer and LiveConnection.sync remain unchanged.',
                          'All API requests are blocked; no real gateway, SSE, game, SQL or configuration.',
                          'Synthetic zero-pet state does not prove real entry, 0x66/0x69 or server barriers.',
                          'Preview coordinates are not a birth point; synthetic appearance may be a placeholder.',
                          'Page request isolation is not an audit of all operating-system network traffic.'])
    web = (ROOT / 'web').resolve()
    allowed = {'/' + str(p.relative_to(web)) for p in static_files()} | {'/'}
    report['static_whitelist_sha256'] = hashlib.sha256('\n'.join(sorted(allowed)).encode()).hexdigest()
    server = thread = pw = browser = page = None
    stage = 'preflight'

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            target = Path(self.translate_path(self.path)).resolve()
            if request_kind('GET', origin + self.path, origin, allowed) != 'static' or not target.is_relative_to(web):
                report['blocked_requests'] += 1
                self.send_error(403)
                return
            report['static_requests'].append(urlsplit(self.path).path)
            super().do_GET()

        def do_POST(self):
            report['blocked_requests'] += 1
            self.send_error(403)

        do_HEAD = do_POST
        do_PUT = do_POST
        do_DELETE = do_POST
        do_OPTIONS = do_POST
        do_PATCH = do_POST

    try:
        expected = json.loads((web / 'maps/130/world.json').read_text())
        flags = base64.b64decode(expected['flags_b64'], validate=True)
        assert expected['map'] == '130' and len(flags) == expected['width'] * expected['height']
        assert expected['preview']['purpose'] == 'offline preview only, not server spawn'
        report['map130_cache_sha256'] = {p.name: sha(p) for p in sorted((web/'maps/130').iterdir()) if p.is_file()}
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
            args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        report.update(actual_browser=True, browser_version=browser.version)
        context = browser.new_context(viewport={'width':1440,'height':1100}, service_workers='block')

        def route(r):
            if request_kind(r.request.method, r.request.url, origin, allowed) == 'static':
                r.continue_()
            else:
                report['blocked_requests'] += 1
                if urlsplit(r.request.url).path.startswith('/api'):
                    report['api_attempts'] += 1
                r.abort()

        def block_ws(ws):
            report['websocket_attempts'] += 1
            ws.close()

        context.route('**/*', route)
        context.route_web_socket('**/*', block_ws)
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror', lambda error: report.update(pageerrors=report['pageerrors']+1))
        page.on('console', lambda msg: report.update(console_error_count=report['console_error_count']+1) if msg.type=='error' else None)
        page.on('response', lambda response: report.update(static_response_errors=report['static_response_errors']+1) if response.status >= 400 else None)
        stage = 'normal_index'
        page.goto(origin + '/')
        page.wait_for_function('!!window.worldPreview?.live && !!window.gameplay')
        page.evaluate("""()=>{worldPreview.setPaused(true);const stage=document.querySelector('.stage');
          const badge=document.createElement('div');badge.id='t192-offline';
          badge.textContent='T192 · OFFLINE / SYNTHETIC · 无实服 · 预览点不是出生点';
          badge.style='position:absolute;top:0;left:0;z-index:100;background:#831f0b;color:white;padding:10px;font:bold 18px sans-serif';
          stage.append(badge)}""")

        def shot(name):
            assert page.locator('#t192-offline').is_visible()
            page.locator('.stage').screenshot(path=str(out/name))
            report['screenshots'].append(name)

        for index, map_id in enumerate(('057','130','111','130')):
            stage = f'dropdown_{index}_{map_id}'
            if index:
                page.locator('#map').select_option(map_id)
            page.wait_for_function('(id)=>worldPreview.data.map===id', arg=map_id)
            m = page.evaluate(MEASURE)
            assert m['map'] == map_id and m['player'] == m['spawn'] and m['route_length'] == 0
            assert m['nav_matches'] and m['spawn_walkable'] and m['pet_walkable']
            assert m['sample_colors'] > 30 and m['canvas'] == [1280,820]
            assert any(row['id'] == 'character' for row in m['draw_order'])
            if map_id == '130':
                assert m['flags'] == {str(k):v for k,v in Counter(flags).items()}
                assert m['metadata_length'] == len(flags)*2
                assert m['objects'] == len(expected['objects']) and m['ground_tiles'] == len(expected['ground'])
                assert m['spawn'] == expected['spawn'] and m['pet_spawn'] == expected['pet_spawn']
                assert '离线演示点' in m['status']
                assert any(isinstance(row['id'], int) for row in m['draw_order'])
                shot(f'{index:02d}-map130-offline-preview.png')
            report['measurements'].append(m)
        report['steps'].append('Normal dropdown 057 → 130 → 111 → 130; real canvas/grid/preview measured.')
        stage = 'texture_dimensions_and_ranges'
        textures = page.evaluate("""async()=>{const d=worldPreview.data;return Promise.all([d.ground_atlas,d.objects_atlas].map(src=>new Promise((resolve,reject)=>{
          const i=new Image();i.onload=()=>resolve({src,width:i.naturalWidth,height:i.naturalHeight,complete:i.complete});i.onerror=reject;i.src=src}))) }""")
        assert all(t['complete'] and t['width'] > 0 and t['height'] > 0 for t in textures)
        ground, objects = textures
        assert all((t % 16 + 1)*128 <= ground['width'] and (t//16+1)*64 <= ground['height'] for t in expected['ground'])
        assert all(t['sx'] >= 0 and t['sy'] >= 0 and t['w'] > 0 and t['h'] > 0 and t['sx']+t['w'] <= objects['width'] and t['sy']+t['h'] <= objects['height'] for t in expected['textures'])
        report['textures'] = textures
        stage = 'switch_generation_guards'
        guards = page.evaluate("""async()=>{const v=worldPreview,sim=v.sim;
          const denied=await v.switchMap('111',()=>false),cancelled=v.data.map==='130'&&v.sim===sim&&denied===undefined;
          const outcomes=await Promise.all([v.switchMap('111'),v.switchMap('130')]);
          return {cancelled,old_discarded:outcomes[0]===undefined,new_committed:outcomes[1]==='130',map:v.data.map}}""")
        assert guards == dict(cancelled=True, old_discarded=True, new_committed=True, map='130')
        report['switch_generation_guards'] = guards
        stage = 'synthetic_zero_pet_hydration'
        cell = next([x,y] for x in range(expected['width']) for y in range(expected['height'])
                    if [x,y] != expected['spawn'] and abs(x-expected['spawn'][0]) <= 2
                    and abs(y-expected['spawn'][1]) <= 2 and not flags[x*expected['height']+y]&7)
        state = synthetic_state(cell)
        report['synthetic_cell'] = cell
        page.evaluate('(s)=>worldPreview.live.sync(s,worldPreview.live.generation)', state)
        page.evaluate('worldPreview.setPaused(true)')
        m = page.evaluate(MEASURE)
        assert m['map'] == '130' and m['player'] == cell and m['player'] != m['spawn'] and m['pets'] == 0
        assert page.evaluate('worldPreview.live.ready && worldPreview.live.slots.length===1 && worldPreview.live.slots[0]===0')
        assert not any(str(row['id']).startswith('pet') for row in m['draw_order'])
        report['synthetic_hydration_measurement'] = m
        shot('04-map130-offline-synthetic-zero-pet.png')
        stage = 'synthetic_hydration_cancel'
        cancelled = page.evaluate("""async(s)=>{const v=worldPreview,sim=v.sim,g=v.live.generation;
          const work=v.live.sync(s,g);v.live.close();await work;
          return {sim_retained:v.sim===sim,ready:v.live.ready,generation_advanced:v.live.generation===g+1}}""", synthetic_state(expected['spawn']))
        assert cancelled == dict(sim_retained=True, ready=False, generation_advanced=True)
        report['synthetic_hydration_cancel'] = cancelled
        stage = 'missing_map_fail_closed'
        missing = synthetic_state(expected['spawn'])
        missing['map'] = '999'
        result = page.evaluate("""async(s)=>{const v=worldPreview,sim=v.sim;let rejected=false;
          try{await v.live.sync(s,v.live.generation)}catch(e){rejected=true}
          return {rejected,sim_retained:v.sim===sim,map:v.data.map,ready:v.live.ready}}""", missing)
        assert result == dict(rejected=True, sim_retained=True, map='130', ready=False)
        report['missing_map_fail_closed'] = result
        report['steps'].append('Original sync accepts constructed zero-pet state/cell; cancelled hydration and missing-map guard retain simulation.')
        stage = 'final_checks'
        assert all(report[key] == 0 for key in ('blocked_requests','api_attempts','websocket_attempts','pageerrors','console_error_count','static_response_errors'))
        assert all('/'+t['src'] in report['static_requests'] for t in textures)
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error_type=type(error).__name__,
                      error_frames=[dict(file=Path(f.filename).name,line=f.lineno) for f in traceback.extract_tb(error.__traceback__)])
        if page and not page.is_closed():
            try:
                if page.locator('#t192-offline').count():
                    page.locator('.stage').screenshot(path=str(out/'failure-offline-synthetic.png'))
                    report['screenshots'].append('failure-offline-synthetic.png')
            except Exception:
                pass
    finally:
        if browser:
            if browser.is_connected():
                browser.close()
            report['cleanup']['browser_closed'] = not browser.is_connected()
        if pw:
            pw.stop()
        if server:
            if thread:
                server.shutdown()
            server.server_close()
            if thread:
                thread.join(timeout=5)
            report['cleanup']['server_closed'] = thread is None or not thread.is_alive()
        report['source_sha256_end'] = hashes()
        report['source_hashes_stable'] = report['source_sha256_start'] == report['source_sha256_end']
        if not report['source_hashes_stable']:
            report.update(status='failed', failed_stage='source_stability')
        report['screenshot_sha256'] = {name:sha(out/name) for name in report['screenshots']}
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({k:report.get(k) for k in ('status','failed_stage','error_type','source_hashes_stable','cleanup')},ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
