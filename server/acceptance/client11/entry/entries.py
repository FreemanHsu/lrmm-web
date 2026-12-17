"""Shared HTML split and fail-closed in-memory gateway preview. Never contacts a gateway."""
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

LEGACY = ('frontier-index.js', 'frontier.js', 'live-connection.js', 'battle-hud.js',
          'daily-route.js', 'minimap/maps.js', 'minimap-ui.js', 'map-bgm/map-bgm-assets.js',
          'map-bgm-ui.js', 'world-scene.js', 'world-player.js')
REMAKE = ('frontier-index.js', 'remake-frontier.js', 'map-bgm/map-bgm-assets.js',
          'map-bgm-ui.js', 'minimap/maps.js', 'minimap-ui.js', 'world-scene.js',
          'gameplay-assets.js', 'battle-hud.js', 'remake-collection.js', 'remake-assist.js',
          'remake-adventure.js', 'remake-game.js', 'remake-world.js', 'remake-community.js',
          'remake-connection.js', 'remake.js', 'world-player.js')


class Sources(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.items = []
        self.feed(html)
        self.close()
        assert self.items and len(self.items) == len(set(self.items))
        assert self.items[-1] == 'world-player.js'

    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            src = dict(attrs)['src']
            assert re.fullmatch(r'[\w/-]+\.js', src) and not src.startswith('/')
            self.items.append(src)


def verify(html, remake):
    scripts = Sources(html).items
    expected = REMAKE if remake else LEGACY
    assert tuple(x for x in scripts if x in expected) == expected
    if remake:
        assert not set(scripts).intersection(set(LEGACY)-set(REMAKE))
    else:
        assert not any(x.startswith('remake') for x in scripts)
    return scripts


def render(html):
    # Match server/internal/httpapi/assets.go, and compare the result byte for byte over HTTP.
    body, old = re.subn(r'<!-- legacy-begin -->.*?<!-- legacy-end -->', '', html, flags=re.S)
    body, new = re.subn(r'<!-- remake-assets(.*?)-->', r'\1', body, flags=re.S)
    assert (old, new) == (2, 1)
    verify(body, True)
    return body


def preview(browser, web):
    # Both origins are synthetic. Every request must terminate here, even on a miss.
    old = verify((web/'index.html').read_text(), False)
    ctx = browser.new_context(service_workers='block')
    errors, seen = [], set()
    origin = 'http://offline.invalid:18801'
    def serve(route):
        req = route.request
        path = urlsplit(req.url).path.lstrip('/') or 'index.html'
        f = (web/path).resolve()
        if (req.method != 'GET' or not req.url.startswith(origin+'/') or
                not f.is_relative_to(web) or path.startswith('api/') or not f.is_file()):
            errors.append('unexpected preview request: '+path)
            return route.abort()
        seen.add(path)
        route.fulfill(path=f)

    ctx.route('**/*', serve)
    p = ctx.new_page()
    p.on('pageerror', lambda e: errors.append(type(e).__name__))
    p.on('websocket', lambda _: errors.append('socket'))
    p.goto(origin+'/')
    p.wait_for_function('()=>window.worldPreview && window.minimapUI && window.mapBGMUI')
    assert p.evaluate('''()=>!worldPreview.liveMode && !worldPreview.live.ready &&
        !worldPreview.live.source && !window.startRemake && !window.RemakeConnection &&
        !document.cookie && !Object.keys(sessionStorage).some(k=>k.startsWith('lrmm.remake.'))''')
    assert set(old) <= seen
    p.goto(origin+'/?mode=remake')
    assert p.locator('main').inner_text() == '重制版请通过独立本机入口打开。'
    assert p.evaluate('()=>!window.worldPreview && !window.startRemake')
    p.goto('about:blank')  # pagehide and visibilitychange after wrong-origin teardown
    ctx.close()
    assert not errors, errors
    return dict(legacyScripts=old, previewFiles=len(seen), rejectedWrongOrigin=True)
