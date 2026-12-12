"""Headless desktop entry checks with a synthetic roster. Local static files only."""
from playwright.sync_api import sync_playwright
from offline_page import CHROME, GUARD, ROOT

WEB = ROOT / 'web'
ORIGIN = 'https://entry.invalid/'
SIZES = [(981, 620), (1280, 720), (1366, 768), (1440, 900), (1920, 1080)]


def lobby(page):
    page.evaluate("""()=>{
        const $=id=>document.getElementById(id);
        window.attempts=[];
        window.selectUI=new CharacterSelectionUI({container:$('character-selection'),
            onSelect:b=>{attempts.push(b);return new Promise(()=>{})},
            onCancel:()=>{attempts.push('cancel');return Promise.resolve()}});
        window.createUI=new CharacterCreationUI({container:$('character-creation')});
        window.showRoster=rows=>{
            const state={phase:'selecting',epoch:3,character_selection:{
                epoch:3,selection_id:12,status:'waiting',characters:rows}};
            selectUI.setState(state);createUI.setState(state);
        };
        window.roster=[0,1,2].map((slot)=>({slot,name:'ExampleName'+slot,type:slot,
            level:27,stats:[1,2,3],status:0,status_time:0,pets:[]}));
    }""")


def run_checks(page):
    lobby(page)
    def accessible(selector):
        return page.locator(selector).evaluate_all("""nodes=>nodes.length>0&&nodes.every(n=>{
            const b=n.getBoundingClientRect();
            return b.width>0&&b.height>0&&b.top>=0&&b.bottom<=innerHeight&&b.left>=0&&b.right<=innerWidth
              &&n.contains(document.elementFromPoint(b.left+b.width/2,b.top+b.height/2));
        })""")

    for w, h in SIZES:
        page.set_viewport_size(dict(width=w, height=h))
        page.evaluate("document.getElementById('network-status').textContent='连接失败，未取得服务器列表。请核对本地网关连接后再试。'")
        assert page.locator('#field-tools').is_hidden()
        assert accessible('#character-login,#live-connect,#live-refresh,#entry-show-map,#network-status')
        page.evaluate("""()=>{
            const notice=document.getElementById('login-progress');
            notice.textContent='正在等待服务器返回角色列表…'; notice.hidden=false;
        }""")
        assert accessible('#login-progress,#entry-show-map')
        page.evaluate("document.getElementById('login-progress').hidden=true")
        page.locator('#debug-tools > summary').click()
        assert accessible('#map')
        page.locator('#debug-tools > summary').click()
        assert 'sky.png' in page.locator('main').evaluate("n=>getComputedStyle(n,'::after').backgroundImage")
    preview = page.locator('#entry-show-map')
    preview.check()
    assert page.locator('main').evaluate("n=>getComputedStyle(n,'::after').content==='none'")
    preview.uncheck()
    page.evaluate('showRoster(roster)')
    for w, h in SIZES:
        page.set_viewport_size(dict(width=w, height=h))
        assert accessible('#character-selection input,#character-selection button')
        assert page.evaluate("document.documentElement.scrollHeight===innerHeight")
        assert page.locator('#character-selection button').first.is_disabled()
        assert page.locator('.character-selection-slot label').evaluate_all("""nodes=>nodes.every((n,i)=>
            getComputedStyle(n,'::before').backgroundImage.includes('type'+i+'-head'))""")
        assert not page.evaluate('attempts.length')
    page.evaluate('showRoster([roster[2]])')
    assert page.locator('#character-selection input:visible').count() == 1
    assert not page.locator('.character-selection-slot label[data-entry-type="0"]').count()
    assert page.locator('#character-creation input[value="2"]').is_disabled()
    page.locator('#character-selection input[value="2"]').check()
    enter = page.locator('#character-selection').get_by_role('button', name='进入游戏')
    enter.click()
    assert enter.is_disabled() and '正在提交' in page.locator('.character-selection-panel p').inner_text()
    assert page.evaluate('attempts') == [dict(epoch=3, selection_id=12, slot=2, name='ExampleName2')]
    page.locator('#character-selection').get_by_role('button', name='取消选角').click()
    assert page.evaluate('attempts[1]') == 'cancel'
    assert not page.evaluate('__offlineForbidden')


def run():
    index = (WEB/'index.html').read_text()
    title = index[:index.index('<nav id="play-tools"')]
    assert 'native-entry.css' in title
    html = title + '</main><script src="character-selection-ui.js"></script><script src="character-creation-ui.js"></script>'
    allowed = {p.name for p in WEB.glob('*.css')} | {'character-selection-ui.js', 'character-creation-ui.js'}
    allowed.update(str(p.relative_to(WEB)) for d in ('character-creation', 'native-entry') for p in (WEB/d).glob('*.png'))
    errors = []

    def route(handler):
        url = handler.request.url
        if url == ORIGIN:
            handler.fulfill(body=html, content_type='text/html')
        elif url.startswith(ORIGIN) and url[len(ORIGIN):] in allowed:
            handler.fulfill(path=WEB/url[len(ORIGIN):])
        else:
            errors.append(url)
            handler.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                                     args=['--disable-background-networking', '--disable-component-update'])
        try:
            page = browser.new_page(service_workers='block')
            page.add_init_script(GUARD)
            page.route('**/*', route)
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(ORIGIN)
            page.set_default_timeout(3000)
            run_checks(page)
            assert not errors, errors
        finally:
            browser.close()
    print('Native entry, slot identity, pending and cancel checks passed in isolated Chrome.')


if __name__ == '__main__':
    run()
