"""Isolated headless Chrome regression. No listener or gateway, all static requests intercepted.
Run directly with the project Python after installing the panel icon cache.
"""
import argparse
import hashlib
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from offline_page import CHROME, GUARD, ROOT, request_kind, static_files
from test_world_shell_offline import ORIGIN, VIEWPORTS, assert_reachable, seed

OUTPUT = ROOT / 'var/world-loop/icons/verification'
ASSETS = ('gameplay/panel-icons.png', 'gameplay/skill-choice.png')
SOURCE = ('play-shell.css', 'skill-ui.js', 'quickbar-ui.js', 'self-evasion-ui.js')


def exercise(page, results):
    seed(page)
    # Match seed()'s historical learned rows to that fixture's own profiles.
    rows = json.loads((ROOT/'docs/evidence/t716-pet-heal-actual02/report.json').read_text())['steps']
    profiles = next(r['state']['self_effect_capabilities'] for r in rows if r['step']=='recovered')
    page.evaluate("""cap=>{
      const live=worldPreview.live;
      selfEvasionUI.sync({epoch:live.epoch,world:worldPreview.liveWorld,self_effect_capabilities:cap});
      quickbarIntegration.paint();
    }""",profiles)
    picker = page.locator('#quickbar-source')
    for i, skill in enumerate((1, 2, 7), 3):
        picker.select_option(f'skill:{skill}:0')
        assert picker.get_attribute('data-hero-icon') == str(skill)
        page.locator('#quickbar-target').select_option(str(i))
        page.locator('#quickbar-bind').click()
    picker.select_option('item:3704:0')
    assert not picker.get_attribute('data-hero-icon')
    picker.select_option('skill:8:0')
    assert picker.get_attribute('data-hero-icon') == '8'
    panel = page.locator('#skills-panel')
    slots = page.locator('#quickbar button[data-hero-icon]')
    def slot_ids():
        return slots.evaluate_all('ns=>ns.map(n=>Number(n.dataset.heroIcon))')
    assert slot_ids() == [8, 1, 2, 7]
    assert page.locator('#quickbar [data-item-icon]').count() == 2
    assert page.locator('#quickbar [data-item-icon][data-hero-icon]').count() == 0
    assert page.locator('#play-tools [aria-keyshortcuts]').count() == 6
    assert page.locator('#battle-fireball').evaluate("""b=>
        getComputedStyle(b,'::before').backgroundImage.includes('skill-choice.png')""")
    assert slots.evaluate_all("""ns=>ns.every(n=>
        getComputedStyle(n,'::before').backgroundPositionX===String((1-Number(n.dataset.heroIcon))*30)+'px'
        && getComputedStyle(n,'::before').backgroundImage.includes('panel-icons.png')
        && n.getAttribute('aria-label').includes(n.textContent))""")
    page.locator('#quickbar-flip').focus()
    page.keyboard.press('Tab')
    assert slot_ids() == []
    page.keyboard.press('Tab')
    assert slot_ids() == [8, 1, 2, 7]
    for w, h in VIEWPORTS:
        page.set_viewport_size({'width': w, 'height': h})
        page.screenshot(path=OUTPUT / f'skills-{w}x{h}.png')
        row = page.evaluate("""()=>{
          const $=id=>document.getElementById(id);
          const over=[...document.querySelectorAll('#quickbar button[data-hero-icon],#play-tools button')]
            .filter(n=>n.scrollWidth>n.clientWidth+1||n.scrollHeight>n.clientHeight+1);
          return {width:innerWidth,height:innerHeight,nav:$('play-tools').offsetHeight,
            map:$('world').offsetHeight,scroll:document.documentElement.scrollHeight,
            wide:document.documentElement.scrollWidth,clipped:over.map(n=>n.textContent)};
        }""")
        results['screens'].append(row)
        assert row['nav'] <= 32 and row['map'] >= 460 and row['scroll'] == h and row['wide'] == w, row
        assert not row['clipped'], row
        assert_reachable(page)
    page.set_viewport_size({'width':1280,'height':720})
    page.keyboard.press('i')
    assert panel.is_visible()
    page.locator('#skills-panel .window-title select').select_option('self-evasion-panel')
    choice = page.locator('#self-evasion-choice')
    for key in ('1:7', '2:7', '7:5'):
        choice.select_option(key)
        assert choice.get_attribute('data-hero-icon') == key.split(':')[0]
        assert choice.evaluate("""n=>getComputedStyle(n).backgroundImage.includes('skill-choice.png')
                                && parseInt(getComputedStyle(n).paddingLeft)>=30""")
    page.screenshot(path=OUTPUT / 'choice.png')
    page.locator('#skills-panel .window-title select').select_option('skills-list')
    for skill in (8,1,2,7):
        summary = panel.locator(f'details[data-skill="{skill}"] summary')
        assert summary.get_attribute('data-hero-icon') == str(skill)
        assert summary.evaluate("n=>getComputedStyle(n,'::before').backgroundImage.includes('panel-icons.png')")
    page.screenshot(path=OUTPUT / 'learned.png')
    page.locator('#skills-fold').click()
    page.keyboard.press('F3')
    assert page.locator('#battle-fireball-confirm').is_visible()
    page.locator('#battle-fireball-cancel').click()
    for key, skill in [('F4','1'),('F5','2'),('F6','7')]:
        page.keyboard.press(key)
        assert panel.is_visible() and choice.get_attribute('data-hero-icon') == skill
        assert page.evaluate('selfEvasionUI.preview?.profile.skill') == int(skill)
        page.locator('#skills-fold').click()
    page.locator('#play-help > summary').click()
    page.locator('#change-window-keys').check()
    page.keyboard.press('Escape')
    page.keyboard.press('s')
    assert panel.is_visible() and page.locator('#skills-toggle').get_attribute('aria-keyshortcuts') == 'S'
    page.keyboard.press('Escape')
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.locator('#quickbar').screenshot(path=OUTPUT / 'narrow.png')
    # Declared item and pet IDs, stale sources or non-catalog entries must not
    # be visually promoted to learned character skills, including saved bindings.
    reset = page.evaluate("""()=>{
      const test=document.createElement('button');
      for(const id of [8,'8',8.1,0,-1,14,19,32,3704,null]){
        SkillPanel.paintIcon(test,id);
        if(!!test.dataset.heroIcon!==(id===8))return ['invalid',id];
      }
      const ui=quickbarIntegration.ui,old=ui.getSources;
      ui.getSources=()=>[];ui.paint();
      if(document.querySelector('#quickbar [data-hero-icon]'))return ['stale binding'];
      ui.getSources=old;ui.paint();
      gameplay.world.skills_snapshot_complete=false;
      gameplay.paint();
      selfEvasionUI.clear();
      return [document.querySelectorAll('#skills-list [data-hero-icon]').length,
        document.querySelector('#self-evasion-choice').dataset.heroIcon || '',
        getComputedStyle(document.getElementById('battle-fireball'),'::before').content];
    }""")
    assert reset == [0,'','none'],reset
    results['checks'] = ['learned 8,1,2,7','source change','two pages','labels','menu layout','F3–6 preview only','alternate keys',
                         'mobile','incomplete snapshot','invalid IDs','no commands']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--overlay', type=Path, default=ROOT, help='Candidate root with web/ and assets-manifest.json')
    root = parser.parse_args().overlay
    OUTPUT.mkdir(parents=True, exist_ok=True)
    allowed = {'/' + str(path.relative_to(ROOT / 'web')):path for path in static_files()}
    result = dict(actual_server=False, synthetic=True, screens=[], blocked=[], errors=[], sha256={})
    manifest = json.loads((root/'assets-manifest.json').read_text())['files']
    for filename in SOURCE + ASSETS:
        path = root/'web'/filename
        raw = path.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        result['sha256'][filename] = sha
        if filename in ASSETS:
            assert manifest[filename] == {'bytes':len(raw),'sha256':sha}
        allowed['/'+filename] = path

    def route(r):
        req = r.request
        if request_kind(req.method, req.url, ORIGIN, allowed) == 'static':
            r.fulfill(path=allowed[req.url[len(ORIGIN):]])
        else:
            result['blocked'].append(req.resource_type)
            r.abort()

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                args=['--disable-background-networking','--disable-component-update','--no-first-run'])
            result['chrome'] = browser.version
            context = browser.new_context(service_workers='block',viewport={'width':1280,'height':720})
            context.route('**/*', route)
            context.route_web_socket('**/*',lambda ws:(result['blocked'].append('ws'),ws.close()))
            context.add_init_script(GUARD)
            page = context.new_page()
            page.set_default_timeout(6500)
            page.on('pageerror',lambda error:result['errors'].append(str(error)))
            page.goto(ORIGIN+'/index.html',wait_until='networkidle')
            page.wait_for_function('!!window.worldPreview && !!window.gameplay')
            exercise(page,result)
            result['forbidden'] = page.evaluate('__offlineForbidden')
            assert not result['forbidden'] and not result['blocked'] and not result['errors'],result
            browser.close()
            result['passed'] = True
    finally:
        report = OUTPUT/'report.json'
        report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(report)


if __name__ == '__main__':
    main()
