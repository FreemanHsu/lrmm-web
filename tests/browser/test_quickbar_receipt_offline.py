"""Synthetic F-key combat in isolated Chrome. No listener or real transport."""
from playwright.sync_api import sync_playwright
from offline_page import CHROME, GUARD, ROOT, request_kind, static_files
from test_world_shell_offline import ORIGIN, seed


def check(page):
    seed(page)
    page.evaluate("""()=>{
      const w=gameplay.world, live=worldPreview.live;
      for(const [n,p] of w.consumable_capabilities.profiles.entries()){
        Object.assign(p,{stat_index:10+n,amount:30,profile_id:'ordinary-character-stat-zero-delay-v1',client_delay_ms:0});
      }
      w.combat.target='4:23';
      window.posts=[];
      live.post=(path,body)=>new Promise((resolve,reject)=>posts.push({path,body,resolve,reject}));
      quickbarIntegration.paint();
      quickbarIntegration.ui.bind(3,{kind:'item',id:3704,caster:0});
      memberSelectionUI.choose(0);
    }""")
    status = page.locator('#quickbar-status')
    bag = page.locator('#bag-panel')
    role = page.locator('#role-panel')
    for n, key in enumerate(('F1','F2','F4')):
        if n == 1:
            page.keyboard.press('y')
            assert role.is_visible()
        if n == 2:
            page.keyboard.press('Escape')
            page.keyboard.press('u')
            assert bag.is_visible()
        page.keyboard.press(key)
        assert page.evaluate('posts.length') == n+1, (key, status.inner_text(),page.evaluate(
            '[worldPreview.memberContext().ready,memberSelectionUI.snapshot().mode,worldPreview.quickbarConsumableGate(),quickbarIntegration.ui.bindings[3]]'))
        assert bag.is_visible() == (n == 2)
        assert role.is_visible() == (n == 1)
        assert status.is_visible() and '等待服务器' in status.inner_text()
        assert page.evaluate("""()=>{
          const {path,body}=posts.at(-1);
          return path==='/api/inventory/use-stat'&&body.expected.item===(posts.length===2?3705:3704);
        }""")
        if n == 1:
            page.evaluate("posts.at(-1).reject(Object.assign(Error('模拟拒绝'),{serverRejected:true}))")
            page.wait_for_function("document.getElementById('quickbar-status').textContent.includes('未提交')")
        else:
            if n == 2:
                page.evaluate("posts.at(-1).resolve({status:'pending',request_id:posts.at(-1).body.request_id})")
                page.wait_for_function('!gameplay.busy && gameplay.statItemBusy')
                assert '服务器已确认' not in status.inner_text()
            page.evaluate("""()=>{
              const {body:r,resolve}=posts.at(-1),p=gameplay.world.consumable_capabilities.profiles[0];
              const operation={kind:'use_stat',epoch:r.epoch,request_id:r.request_id,source_slot:r.source_slot,
                item:r.expected,profile_id:p.profile_id,stat:p.stat,stat_index:p.stat_index,
                status:'confirmed',observed:{source:true,stat:true,value:gameplay.world.player.hp}};
              worldPreview.live.onEvent({type:'inventory_operation',id:posts.length,epoch:r.epoch,operation});
              if(posts.length===1)resolve({status:'pending',request_id:r.request_id});
            }""")
            page.wait_for_function("document.getElementById('quickbar-status').textContent.includes('服务器已确认')")
        assert bag.is_visible() == (n == 2)
        assert role.is_visible() == (n == 1)
        assert status.evaluate("""p=>{const r=p.getBoundingClientRect();return r.bottom<=innerHeight&&
            p.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}""")
        print(key,status.inner_text().split(' · ')[-1])
    page.keyboard.press('Escape')
    page.evaluate('gameplay.world.combat.target=null')
    page.locator('[data-quickbar-slot="0"]').click()
    assert bag.is_visible() and page.evaluate('posts.length') == 3


def main():
    allowed = {'/' + str(p.relative_to(ROOT / 'web')):p for p in static_files()}
    errors = []

    def route(r):
        req = r.request
        if request_kind(req.method,req.url,ORIGIN,allowed) == 'static':
            r.fulfill(path=allowed[req.url[len(ORIGIN):]])
        else:
            errors.append(req.resource_type)
            r.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME,headless=True,
            args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        for width,height in ((1280,720),(1440,900)):
            context = browser.new_context(service_workers='block',viewport=dict(width=width,height=height))
            context.route('**/*',route)
            context.route_web_socket('**/*',lambda ws:(errors.append('ws'),ws.close()))
            context.add_init_script(GUARD)
            page = context.new_page()
            page.set_default_timeout(6500)
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(ORIGIN+'/index.html',wait_until='networkidle')
            page.wait_for_function('!!window.worldPreview && !!window.gameplay')
            check(page)
            assert not errors and not page.evaluate('__offlineForbidden'),errors
            print(browser.version,width,height,'passed without external requests')
            context.close()
        browser.close()


if __name__ == '__main__':
    main()
