"""Exercise the native skin in isolated Chrome. No listener, world, account or JS client.
The lobby and on-server player flows have separate integration coverage.
"""
import io

from PIL import Image
from playwright.sync_api import sync_playwright
from offline_page import CHROME, ROOT

WEB = ROOT / 'web'
ORIGIN = 'https://hud.invalid/'


def fixture():
    index = (WEB / 'index.html').read_text()
    menu = index[index.index('<nav id="play-tools"'):index.index('<div id="field-tools">')]
    faces = ''.join(
        f'<button class="native-face"><img src="native-hud/hero-{i}.png" alt="">'
        f'<span class="native-hp" style="--fill:{p}%"></span>'
        f'<span class="native-mp" style="--fill:{100-p}%"></span>'
        f'<span class="native-exp" style="--fill:{p}%"></span><span class="native-level">Lv.27</span></button>'
        for i, p in enumerate((100, 80, 50, 0)))
    slots = ''.join(f'<button class="quickbar-slot" {mark}>F{i+1} · 测试</button>'
                    for i, mark in enumerate(('data-hero-icon="8" style="--skill-index:7"',
                                              'data-item-icon style="--item-pos:0 0"',
                                              'data-short="宠技"', *([''] * 7))))
    return index[:index.index('</style>')] + f'''</style>
    <link rel="stylesheet" href="play-shell.css"><link rel="stylesheet" href="battle-hud.css">
    <link rel="stylesheet" href="quickbar-ui.css"><link rel="stylesheet" href="experience.css">
    <link rel="stylesheet" href="native-skin.css">
    <style>body{{background:#6b8c4a}}</style>
    <main class="in-world">{menu}</nav>
    <section class="native-portraits">{faces}<button class="native-fold"></button></section>
    <section id="quickbar" class="native-quickbar">
     <button id="quickbar-flip" data-page="1">翻页</button>
     <button class="native-fold"></button><div class="quickbar-slots">{slots}</div>
    </section></main>'''


def check(page):
    buttons = page.locator('.native-menu button')
    assert buttons.count() == 9
    for w, h in ((1280, 720), (1366, 768), (1440, 900), (1920, 1080)):
        page.set_viewport_size({'width': w, 'height': h})
        page.mouse.move(10, 10)
        assert page.locator('.native-menu').bounding_box() == dict(x=w-385, y=h-46, width=383, height=44)
        assert page.evaluate("document.documentElement.scrollHeight === innerHeight")
        assert buttons.evaluate_all("""buttons=>buttons.every(b=>b.scrollWidth<=b.clientWidth &&
            b.scrollHeight<=b.clientHeight && getComputedStyle(b).whiteSpace==='nowrap')""")
        for i, dx in enumerate((0, 42, 86, 128, 172, 215, 259, 301, 347)):
            b = buttons.nth(i)
            rect = b.bounding_box()
            assert rect['x'] == w-385+dx and rect['height'] == (43 if i < 8 else 44), rect
            b.hover()
            assert b.evaluate("""n=>{
              const {x,y,width}=n.getBoundingClientRect(),style=getComputedStyle(n,'::after');
              return style.backgroundImage.includes('menu-raised.png')&&style.pointerEvents==='none'
                &&document.elementFromPoint(x+width/2,y+1)===n
                &&document.elementFromPoint(x+width/2,y-2)!==n
            }""")
        for i, dx in enumerate((0, 66, 132, 196)):
            rect = page.locator('.native-face').nth(i).bounding_box()
            assert rect == dict(x=w-282+dx, y=15, width=58, height=58), rect
        for i in range(10):
            slot = page.locator('.quickbar-slot').nth(i)
            assert slot.bounding_box() == dict(x=w-39, y=136+33*i, width=31, height=31)
            assert slot.evaluate("""n=>{
               const {x,y}=n.getBoundingClientRect();
               return document.elementFromPoint(x+25,y+27)===n
            }""")
    page.mouse.move(10, 10)
    page.evaluate("""()=>{
        const rule=document.createElement('style');
        rule.textContent='.native-menu::before { background:none!important }';
        document.head.append(rule);
    }""")
    fallback = Image.open(io.BytesIO(page.locator('.native-menu').screenshot())).convert('RGB')
    for i, x in enumerate((0, 42, 86, 128, 172, 215, 259, 301, 347)):
        text = fallback.crop((x, 26, x+(36 if i == 8 else 41), 41))
        pixels = text.get_flattened_data()
        assert (22, 69, 116) in pixels and any(min(c) > 200 for c in pixels)
    flip = page.locator('#quickbar-flip')
    for i in (1, 2):
        page.mouse.move(10, 10)
        flip.evaluate('(n,page)=>n.dataset.page=page', str(i))
        assert f'QSlotNum{i}.png' in flip.evaluate('n=>getComputedStyle(n).backgroundImage')
        flip.hover()
        assert f'QSlotNum{i}_up.png' in flip.evaluate('n=>getComputedStyle(n).backgroundImage')
    assert page.locator('.native-hp').nth(2).evaluate("n=>getComputedStyle(n).clipPath") == 'inset(50% 0px 0px)'
    for cls in ('native-portraits', 'native-quickbar'):
        page.locator('.'+cls).evaluate("n=>n.classList.add('folded')")
        assert page.locator('.'+cls+' .native-fold').is_visible()
    assert not page.locator('.native-face').first.is_visible()
    assert not page.locator('.quickbar-slot').first.is_visible()


def run():
    errors = []
    allowed = {'play-shell.css', 'battle-hud.css', 'quickbar-ui.css', 'experience.css', 'native-skin.css',
               'gameplay/panel-icons.png', 'gameplay/items.png'}
    allowed.update('native-hud/'+p.name for p in (WEB/'native-hud').glob('*.png'))

    def route(req):
        path = req.request.url.removeprefix(ORIGIN)
        if req.request.url == ORIGIN:
            req.fulfill(content_type='text/html', body=fixture())
        elif req.request.url.startswith(ORIGIN) and path in allowed:
            req.fulfill(path=WEB/path)
        else:
            errors.append(req.request.url)
            req.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                                     args=['--disable-background-networking', '--disable-component-update'])
        try:
            page = browser.new_page(service_workers='block', java_script_enabled=False)
            page.route('**/*', route)
            page.goto(ORIGIN)
            page.set_default_timeout(3000)
            check(page)
            assert not errors, errors
        finally:
            browser.close()
    print('Native desktop HUD geometric checks passed in isolated Chrome.')


if __name__ == '__main__':
    run()
