"""Real desktop DOM and synthetic T716 state. Intercept every load in Chrome."""
from playwright.sync_api import sync_playwright

from offline_page import CHROME, GUARD, ROOT, request_kind, static_files
from test_world_shell_offline import ORIGIN, VIEWPORTS, seed

PANELS = {'bag': 'item', 'pets': 'core', 'role': 'master', 'skills': 'skill',
          'quest': 'quest', 'system': 'system'}


def accessible(locator, count):
    assert locator.count() == count
    missed = locator.evaluate_all("""nodes=>nodes.filter(node=>{
      const r=node.getBoundingClientRect(),el=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
      const panel=node.closest('.play-panel');
      return !node.contains(el)||r.top<panel.querySelector('.window-title').getBoundingClientRect().bottom
             ||r.bottom>panel.getBoundingClientRect().bottom
    }).map(n=>n.id||n.dataset.slot)""")
    assert not missed, missed


def in_bounds(panel):
    rect = panel.evaluate("""p=>{
      const r=p.getBoundingClientRect(),box=p.parentNode.getBoundingClientRect();
      return {x:r.x,y:r.y,w:r.width,h:r.height,dx:box.right-r.right,dy:box.bottom-r.bottom,
        overflow:p.scrollWidth-p.clientWidth};
    }""")
    assert min(rect[k] for k in ('x', 'y', 'dx', 'dy')) >= -0.5 and rect['overflow'] <= 1, rect
    return rect


def readable_text(node):
    """Check WCAG text contrast on the nearest solid fallback colour."""
    def luminance(rgb):
        channels = (v / 255 for v in rgb)
        linear = (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels)
        return sum(weight * value for weight, value in zip((.2126, .7152, .0722), linear))

    colours = node.evaluate(r"""n=>{
        const rgb=s=>s.match(/\d+/g).slice(0,3).map(Number);
        for(let p=n;p;p=p.parentElement){
            const bg=getComputedStyle(p).backgroundColor;
            if(bg.startsWith('rgb('))return [rgb(getComputedStyle(n).color),rgb(bg)];
        }
    }""")
    dark, light = sorted(map(luminance, colours))
    assert (light + .05) / (dark + .05) >= 4.5, colours


def check(page, capture):
    seed(page)
    for w, h in VIEWPORTS:
        page.set_viewport_size(dict(width=w, height=h))
        npc = page.locator('#npc-panel')
        page.locator('[data-panel-target="npc-panel"]').click()
        for key, menu in PANELS.items():
            page.locator('[data-native-menu="'+menu+'"]').click()
            panel = page.locator('#'+key+'-panel')
            title = panel.locator('.window-title')
            assert panel.is_visible() and npc.is_visible()
            assert title.evaluate("n=>getComputedStyle(n,'::before').backgroundImage.includes('window-crest.png')")
            assert npc.bounding_box()['x']+npc.bounding_box()['width'] <= panel.bounding_box()['x']
            bounds = in_bounds(panel)
            if key == 'bag':
                assert bounds['w'] < 700
                accessible(panel.locator('#bag-grid [data-slot]'), 80)
                accessible(panel.locator('#equipment-grid [data-slot]'), 15)
                panel.locator('#bag-grid [data-slot="79"]').focus()
                assert page.evaluate("document.activeElement.matches('#bag-grid [data-slot=\"79\"]')")
            elif key == 'pets':
                accessible(panel.locator('#pet-pocket-grid [data-slot], [data-summon-slot]'), 23)
                readable_text(panel.locator('#pet-pocket-grid button.bag-slot').first)
            elif key == 'system':
                readable_text(panel.locator('.server-name strong'))
            elif key == 'skills':
                jump = title.locator('select')
                jump.select_option(label='火球术')
                accessible(panel.locator('#fireball-select'), 1)
                assert panel.evaluate('p=>p.scrollTop>0&&scrollY===0')
                jump.select_option('top')
                assert panel.evaluate('p=>p.scrollTop===0&&document.activeElement===p')
            if w == 1280:
                capture(key, panel)
            title.locator('button.panel-fold').click()
            assert panel.is_hidden() and npc.is_visible()
        npc.locator('.panel-fold').click()
        assert page.evaluate('document.documentElement.scrollHeight===innerHeight&&scrollY===0')

    # Stress both corners, then shrink the viewport while still open.
    page.locator('[data-native-menu="master"]').click()
    role = page.locator('#role-panel')
    for x, y in ((1, 1), (1919, 1079)):
        rect = role.locator('.window-title').bounding_box()
        page.mouse.move(rect['x']+65, rect['y']+14)
        page.mouse.down()
        page.mouse.move(x, y, steps=5)
        page.mouse.up()
        bounds = in_bounds(role)
        if x == 1:
            assert bounds['x'] == 0 and bounds['y'] == 0, bounds
        else:
            assert bounds['dx'] == 0 and bounds['dy'] == 0, bounds
    page.set_viewport_size(dict(width=1280, height=720))
    page.wait_for_function("document.querySelector('#role-panel').getBoundingClientRect().right<=innerWidth")
    in_bounds(role)
    page.keyboard.press('Escape')
    assert role.is_hidden()
    page.locator('[data-native-menu="item"]').click()
    bag = page.locator('#bag-panel')
    page.set_viewport_size(dict(width=390, height=844))
    assert bag.evaluate("p=>!getComputedStyle(p).borderImageSource.includes('window-rim.png')")
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert page.evaluate('!__offlineForbidden.length')


def check_missing_decoration(page):
    page.set_viewport_size(dict(width=1280, height=720))
    missing = set()

    def unavailable(route):
        missing.add(route.request.url.split('/')[-1])
        route.fulfill(status=404, body='')

    page.route(ORIGIN+'/native-hud/window-*.png', unavailable)
    page.reload(wait_until='networkidle')
    page.wait_for_function('!!window.worldPreview && !!window.gameplay')
    seed(page)
    page.locator('[data-native-menu="item"]').click()
    page.wait_for_load_state('networkidle')
    panel = page.locator('#bag-panel')
    accessible(panel.locator('#bag-grid [data-slot]'), 80)
    accessible(panel.locator('#equipment-grid [data-slot]'), 15)
    assert '背包' in panel.locator('.window-title h2').inner_text()
    assert '金币' in panel.locator('#gold-balance').inner_text()
    readable_text(panel.locator('.window-title h2'))
    readable_text(panel.locator('#gold-balance'))
    panel.locator('.panel-fold').click()
    assert panel.is_hidden() and not page.evaluate('__offlineForbidden')
    assert missing == {'window-'+name+'.png' for name in ('coin','crest','rim','section','slot','title')}, missing


def run(capture=lambda name, panel: None):
    allowed = {'/'+str(p.relative_to(ROOT/'web')): p for p in static_files()}
    errors = []

    def route(handler):
        req = handler.request
        if request_kind(req.method, req.url, ORIGIN, allowed) == 'static':
            handler.fulfill(path=allowed[req.url[len(ORIGIN):]])
        else:
            errors.append(req.resource_type)
            handler.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                                     args=['--disable-background-networking', '--disable-component-update'])
        try:
            context = browser.new_context(service_workers='block', viewport=dict(width=1280, height=720))
            context.route('**/*', route)
            context.route_web_socket('**/*', lambda ws:(errors.append('ws'), ws.close()))
            context.add_init_script(GUARD)
            page = context.new_page()
            page.on('pageerror', lambda e:errors.append(str(e)))
            page.set_default_timeout(5000)
            page.goto(ORIGIN+'/index.html', wait_until='networkidle')
            page.wait_for_function('!!window.worldPreview && !!window.gameplay')
            check(page, capture)
            check_missing_decoration(page)
            assert not errors, errors
        finally:
            browser.close()
    print('Six desktop panels, 95 item slots, 23 pet slots, drag, narrow and asset fallback passed.')


if __name__ == '__main__':
    run()
