"""One expected rejection and a cancelled draft on a dedicated empty synthetic account."""
from pathlib import Path
import subprocess
import sys
import tempfile

from .main import ui, read, audit, sync_playwright, BASE, Installation, LAB, save


def main(name):
    site = Installation(name)
    assert not site.baseline['active']
    ui.credentials = site.players('draft')
    assert set(ui.credentials) == {'A'}
    ui.BASE, ui.URL = BASE, BASE+'/?mode=remake'
    ui.ART = Path(tempfile.mkdtemp(prefix='draft-'+name+'-', dir=LAB))
    print(ui.ART, flush=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', args=['--no-proxy-server'])
        try:
            save(ui.ART/'run.json', dict(site.proof, chrome=browser.version,
                head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            for first in (True, False):
                p = ui.open_page(browser)
                if first:
                    ui.login(p, 'A', expected=401)
                    assert not p.get_by_placeholder('密码').input_value()
                    assert not any(c['name'].endswith('_sid') for c in p.context.cookies(BASE+'/api/state'))
                assert ui.login(p, 'A') == []
                before = audit(read(p))
                if first:
                    ui.click(p, '创建新角色')
                    p.get_by_placeholder('输入角色名称').fill('草稿未创建')
                    ui.click(p, '返回选角')
                    p.locator('#character-selection').wait_for()
                    ui.click(p, '创建新角色')
                    p.get_by_placeholder('输入角色名称').wait_for()
                    assert not p.get_by_placeholder('输入角色名称').input_value()
                    ui.click(p, '返回选角')
                assert audit(read(p)) == before
                ui.click(p, '取消选角')
                ui.phase(p, 'offline')
                assert '已取消选角' in p.locator('#login-notice').inner_text()
                assert not any(c['name'].endswith('_sid') for c in p.context.cookies(BASE+'/api/state'))
                p.context.close()
        finally:
            browser.close()
    assert not ui.errors and ui.paths['/api/login'] == 3 and ui.paths['/api/characters/cancel'] == 2
    assert not ui.paths['/api/characters/create'] and site.check() == site.baseline
    save(ui.ART/'report.json', dict(rejected=401, drafts=2, creates=0, cancelled=2, ledger='unchanged'))


if __name__ == '__main__':
    main(*sys.argv[1:])
