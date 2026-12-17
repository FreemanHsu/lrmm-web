"""11D02. Real operator controls. Never persist passwords, cookies or preview tokens."""
import json

from .evidence import PRESETS, history, revision
from server.acceptance.client11.lab import OPS, BASELINE, owned, save


def click(p, selector, action, expected=200):
    with p.expect_response(OPS+action) as event:
        p.locator(selector).click()
    r = event.value
    assert r.status==expected, (action, r.status, r.json().get('code'))
    return r.json()


def update(p, selector, action):
    with p.expect_response(OPS+'read') as event:
        result = click(p, selector, action)
    if action=='confirm':
        assert result['ok']
    assert event.value.status==200
    p.locator('#refresh:enabled').wait_for()
    return event.value.json()


def login(browser, site, role='maintainer'):
    entry, = (r for r in json.loads(owned(site.profile/'initial-access.json',private=True).read_bytes())
              if r['role']==r['name']==role)
    ctx = browser.new_context(service_workers='block')
    ctx.route('**/*', lambda r:r.continue_() if r.request.url.startswith(OPS) else r.abort())
    p = ctx.new_page()
    p.goto(OPS)
    p.locator('#login [name=name]').fill(role)
    p.locator('#login [name=password]').fill(entry['password'])
    state = update(p,'#login button','login')
    assert state['role']==role and state['build']['id']==site.proof['manifest']
    assert not state['test_world'] and state['presets']==PRESETS
    assert p.locator('[data-action=publish]').is_visible()==(role=='maintainer')
    return p,state


def preview(p, state, key):
    p.locator('#preset').select_option('standard' if key=='custom' else key)
    values = dict(PRESETS['standard'],market_percent=104) if key=='custom' else PRESETS[key]
    if key=='custom':
        p.locator('[name=market_percent]').fill('104')
        assert p.locator('#preset').input_value()=='custom'
    info = click(p,'[data-action=publish]','preview')
    p.locator('#preview[open] #confirm:enabled').wait_for()
    assert info['before_values']==state['current']['values'] and info['after_values']==values
    assert info['version']==state['current']['version'] and info['token']
    return values


def controls(browser, site, folder):
    rows = history(site)
    initial = site.baseline
    for role in ['operator','viewer']:
        p,state = login(browser,site,role)
        response = p.context.request.post(OPS+'preview',headers={'Origin':OPS[:-5],'X-LRMM-Admin':'1'},
            data={'action':'publish','values':state['presets']['casual']},max_redirects=0)
        assert response.status==403 and response.json()['code']=='OPERATOR_DENIED'
        assert click(p,'#logout','logout')['ok']
        p.context.close()
    a,state = login(browser,site)
    b,other = login(browser,site)
    assert state['current']==other['current']
    v = state['current']['version']
    assert state['current']['values']==state['presets']['standard']
    assert history(site)==rows and v==initial['rules_version']
    preview(b,other,'custom')
    for offset,key in enumerate(('casual','custom','standard'),1):
        values = preview(a,state,key)
        state = update(a,'#confirm','confirm')
        assert state['current']==dict(version=v+offset,values=values)
        assert state['data']['audit'][0]['action']=='publish'
        rows.append(revision(v+offset,site.proof['manifest'],values))
        assert history(site)==rows
        if offset==1:
            assert click(b,'#confirm','confirm',409)['code']=='STALE_RULES'
            b.context.close()
            assert history(site)==rows
    assert site.health()==site.pids
    site.baseline, = site.query(BASELINE)
    assert site.baseline==dict(initial,rules_version=v+3)
    save(folder/'rules.json',dict(viewer=403,operator=403,concurrent='STALE_RULES',
                                  history=rows,presets=['casual','custom market=104','standard'],versions=list(range(v,v+4))))
    preview(a,state,'casual')
    return a
