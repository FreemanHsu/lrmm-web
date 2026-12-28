"""New character, no hunting. Exercise both J pages and the local library."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tests.e2e.pets import branches
from tests.e2e.windows import dismiss

world,ui=branches.world,branches.ui
ui.ART=ROOT/'var/journal/browser'
ui.ART.mkdir(exist_ok=True,parents=True)


def run(browser):
    p=world.page(browser)
    assert ui.login(p,'A')==[]
    cid=ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    branches.chain.journal(p)
    branches.notes(p)
    p.set_viewport_size(dict(width=1024,height=768))
    p.keyboard.press('t')
    p.keyboard.press('j')
    p.keyboard.press('j')
    grid=p.locator('#mix-grid button')
    assert grid.count()==7
    p.locator('#mix-race-3').click()
    assert grid.count()==1 and grid.first.get_attribute('data-key')=='197+193'
    ui.shot(p,'birds')
    grid.first.click()
    info=p.locator('#pet-lineage')
    assert '最多再付 300 GP' in info.inner_text()
    assert info.evaluate('n=>n.scrollHeight<=n.clientHeight')
    assert p.locator('#window-pets').is_visible()
    ui.shot(p,'forest-1024')
    p.locator('#dex-sub-source').click()
    p.wait_for_function("()=>document.querySelector('#pet-lineage').textContent.includes('023')")
    assert '40‰' in info.inner_text() and '25 次' in info.inner_text()
    ui.shot(p,'leaf')
    dismiss(p)
    ui.logout(p)
    assert not ui.errors


if __name__=='__main__':
    world.main(run)
