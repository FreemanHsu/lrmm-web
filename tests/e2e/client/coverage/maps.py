"""Unmodified static JS, intercepted requests and a synthetic map-entry fixture in local Chrome."""
from base64 import b64decode
from hashlib import sha256
import json
import subprocess

from playwright.sync_api import sync_playwright
from .run import HERE, ROOT, CAT

WEB = ROOT/'web'


def local(name):
    return (WEB if name.startswith('src/') else WEB/'assets') / name


ORIGIN = 'https://client11.invalid/'
FILES = ('src/world/frontier.js remake-frontier.js map-bgm/map-bgm-assets.js src/ui/music.js minimap/maps.js '
         'src/ui/minimap.js src/world/navigation.js src/world/scene.js src/world/effects.js src/world/objects.js src/gameplay/adventure.js src/world/view.js').split()
DOC = '''<!DOCTYPE html><meta charset="utf-8"><link rel="icon" href="data:,">
<input id="bgm-enabled" type="checkbox"><input id="bgm-volume"><input id="bgm-loop" type="checkbox">
<button id="bgm-replay"></button><p id="bgm-status"></p><div id="minimap-panel">
<canvas id="minimap-canvas" width="560" height="280"></canvas><p id="minimap-map-name"></p>
<p id="minimap-position"></p><p id="minimap-status"></p><p id="minimap-legend"></p></div>
<canvas id="world" width="640" height="400"></canvas>'''


def check_maps(folder):
    zones = json.loads((ROOT/'server/internal/maps/atlas.json').read_bytes())['zones']
    publication = json.loads(CAT.read_bytes())['catalog']
    grids = json.loads((folder/'grids.json').read_bytes())
    assert len(zones)==len(grids)==81
    allowed = set(FILES)|{'minimap/atlas.png'}
    for z in zones.values():
        allowed.update(z['assets'])
    assert all(local(k).resolve(strict=True)==local(k) for k in allowed)
    report,errors,seen = [],[],set()
    observed = {}
    def respond(route):
        url = route.request.url
        name = url.removeprefix(ORIGIN)
        if url.startswith(ORIGIN) and route.request.method=='GET':
            if not name:
                return route.fulfill(body=DOC,content_type='text/html')
            if name in allowed:
                seen.add(name)
                raw = local(name).read_bytes()
                digest = sha256(raw).hexdigest()
                assert observed.setdefault(name,digest)==digest,name
                mime = 'text/javascript' if name.endswith('.js') else 'image/png'
                return route.fulfill(body=raw,content_type=mime)
            if '/'+name in grids:
                seen.add(name)
                return route.fulfill(body=b64decode(grids['/'+name]),content_type='application/octet-stream')
        errors.append('unexpected resource')
        route.abort()
    with (folder/'node.log').open('w') as log:
        subprocess.run(['node','--test','tests/js/test_world_maps.js'],check=True,cwd=ROOT,stdout=log)
    assert 'skipped 0' in (folder/'node.log').read_text()
    js = (HERE/'maps.js').read_text()
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(channel='chrome',args=['--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND'])
        ctx = chrome.new_context(service_workers='block')
        ctx.route('**/*',respond)
        page = ctx.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)[:150]))
        page.goto(ORIGIN)
        for file in FILES:
            page.add_script_tag(url=ORIGIN+file)
        for i,(name,z) in enumerate(sorted(zones.items()),1):
            entry = z.get('stop') or next(g['arrival'] for other in zones.values() for g in other['portals'] if g['to']==name)
            tasks = [q for q in publication['quests'] if q['map']==name]
            row = page.evaluate(js,dict(map=name,zone=dict(portals=z['portals'],bgm=z['bgm']),
                                        cell=entry['cell'],entry=i,quests=tasks))
            assert row['map']==name and row['gates']==len(z['portals']) and not errors,errors
            row['grid_sha256'] = sha256(b64decode(grids[f'/maps/{name}/movement.bin'])).hexdigest()
            report.append(row)
            if i%10==0:
                print('Offline maps',i,flush=True)
        (folder/'chrome.json').write_text(json.dumps(dict(version=chrome.version,offline=True,
                    synthetic=True,files=dict(sorted(observed.items()))))+'\n')
        chrome.close()
    assert observed=={k:sha256(local(k).read_bytes()).hexdigest() for k in allowed}
    assert seen==allowed|{k[1:] for k in grids} and not errors,(allowed-seen,errors)
    assert sum(r['gates'] for r in report)==106 and sum(len(r['quests']) for r in report)==80
    return report
