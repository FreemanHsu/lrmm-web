"""Abrupt shutdown of the verified e2e process only. Never signal Postgres."""
import json
import os
import runpy
import secrets
import signal
import time
from browser import ART, ROOT, ui, page, enter, state, nav, wait, sync_playwright


def run(browser, local):
    p = page(browser)
    assert ui.login(p, 'A') == []
    cid = ui.create(p, 0)
    enter(p, ui.NAMES[0], cid)
    # Record every displayed cell, including when the stored checkpoint was
    # passed. No database reads or forced positions are needed for this check.
    p.evaluate("""()=>{
        const c=document.querySelector('#world');
        window.path=[[c.dataset.cell,performance.now()]];
        new MutationObserver(()=>path.push([c.dataset.cell,performance.now()]))
            .observe(c,{attributes:true,attributeFilter:['data-cell']});
    }""")
    nav(p, '003')
    wait(p, moving='true')
    p.wait_for_timeout(3350)
    pid = local.running()
    assert pid and local.name == 'e2e' and local.port == 18802
    os.kill(pid, signal.SIGKILL)
    p.wait_for_timeout(150)
    path = p.evaluate('path')
    assert len(path) > 18
    for _ in range(100):
        if not local.running():
            break
        time.sleep(.05)
    assert not local.running()
    local.start()
    with p.expect_response(ui.BASE+'/api/state') as expired:
        p.reload()
    assert expired.value.status == 401
    ui.phase(p, 'offline')
    saved = ui.login(p, 'A')
    pos = enter(p, ui.NAMES[0], cid)
    assert state(p)['moving'] == 'false' and pos['cell'] == ','.join(map(str, saved[0]['cell']))
    i = [c for c, _ in path].index(pos['cell'])
    elapsed = path[-1][1]-path[i][1]
    assert i > 0 and len(path)-1-i <= 16 and elapsed <= 2100
    result = dict(displayed=path[-1][0], restored=pos['cell'], cells=len(path)-1-i,
                  ms=round(elapsed), expired=expired.value.status)
    print(result)
    (ART/'crash.json').write_text(json.dumps(result)+'\n')
    ui.logout(p)


if __name__ == '__main__':
    # Use the manager's exact argv/PID guard. The disposable account exists
    # only in this process and its browser context.
    manager = runpy.run_path(str(ROOT/'server/s1'))
    profile = manager['Local']('e2e')
    assert profile.running() and profile.healthy()
    user, password = 'web'+secrets.token_hex(6), secrets.token_urlsafe(20)
    profile.add(user, password)
    ui.credentials = {'A': (user, password)}
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        try:
            run(chrome, profile)
        finally:
            chrome.close()
