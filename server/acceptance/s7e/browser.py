"""One three-account journey. Real controls for play, read-only ledger checks,
and explicit probes for stale, repeated or unauthorized commands."""
import json
from pathlib import Path
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from server.acceptance import audit
from server.acceptance.s5 import browser as pets
from server.acceptance.s7a.browser import battle, panel, player, probe, seen, send, ui, view, world
from server.acceptance.s7b.browser import act, close, join
from server.acceptance.s7c import browser as rewards
from server.acceptance.s7d.browser import receipt, state, trade

ART = ROOT / 'var/s7/guild'


def guild(p):
    close(p)
    if not p.locator('#guild-panel').is_visible():
        p.locator('#guild-toggle').click()
    data = view(p)['guild_view']
    current = data.get('guild')
    version = current['version'] if current else 0
    p.locator(f'#guild-body[data-version="{version}"]').wait_for()
    assert (current or {}).get('id', '') == data['current']
    return current


def submit(p, action, key='', target='', error=''):
    guild(p)
    selector = f'#guild-body button[data-action="{action}"]'
    if key:
        selector += f'[data-key="{key}"]'
    if target:
        selector += f'[data-target="{target}"]'
    if action == 'invite' and not target:
        selector += ':not([data-target])'
    with p.expect_response(ui.BASE + '/api/guild') as response:
        p.locator(selector).click()
    reply = response.value
    result, body = reply.json(), reply.request.post_data_json
    assert body['action'] == action
    if error:
        assert 400 <= reply.status < 500 and result['code'] == error, (action, reply.status, result.get('code'))
    else:
        assert reply.status == 200 and result['request_id'] == body['request_id'], (action, reply.status, result.get('code'))
    p.locator('#guild-status').filter(has_text='正在提交').wait_for(state='hidden')
    return body


def refused(p, action, key, version, error, **fields):
    snap = state(p)
    body = dict(action=action, key=key, guild_version=version, epoch=snap['epoch'],
                entry_generation=snap['entry_generation'], request_id=secrets.token_hex(16), **fields)
    api = p.context.request
    headers = {'Origin': ui.BASE, 'X-CSRF-Token': api.get(ui.BASE + '/api/config').json()['csrf']}
    reply = api.post(ui.BASE + '/api/guild', data=body, headers=headers)
    assert 400 <= reply.status < 500 and reply.json()['code'] == error, (action, reply.status, reply.json().get('code'))


def roles(p, key, expected):
    g = guild(p)
    assert g['id'] == key and len(g['members']) == len(expected)
    assert {m['id']: m['role'] for m in g['members']} == expected
    assert sum(m['role'] == 'leader' for m in g['members']) == 1
    for cid, role in expected.items():
        p.locator(f'#guild-body [data-member="{cid}"][data-role="{role}"]').wait_for()
    return g


def chat(p, text=None):
    if p.locator('#guild-close').is_visible():
        p.locator('#guild-close').click()
    panel(p)
    p.locator('#social-channel option[value=guild]:enabled').wait_for(state='attached')
    if text:
        return send(p, 'guild', text)


def hidden(p, forbidden, joined=False):
    if p.locator('#guild-close').is_visible():
        p.locator('#guild-close').click()
    panel(p)
    option = '#social-channel option[value=guild]' + (':enabled' if joined else ':disabled')
    p.locator(option).wait_for(state='attached')
    for before in ('', '9223372036854775807'):
        page = view(p, before)
        assert page['guild'] == joined and bool(page.get('guild_scope')) == joined
        if not joined:
            assert not page['guild_view'].get('guild')
        assert all(m['text'] not in forbidden for m in page['messages'])
    assert all(word not in p.content() for word in forbidden)


def expedition(pages, ids):
    a, b, c = pages
    act(a, 'create')
    group = view(a)['party']['id']
    join(a, b, ids[1])
    join(a, c, ids[2])
    for p in pages:
        close(p)
        battle.command(p, 'game-auto')
    rewards.walk([a, b], '023')
    world.wait(c, peers=0)
    for p in (a, b):
        battle.choose(p, 197)
        with p.expect_response(ui.BASE + '/api/move') as move:
            p.locator('#battle-approach').click()
        assert move.value.status == 200
        p.wait_for_timeout(250)
        world.wait(p, map='023', moving='false', peers=1)
    observed = {}
    for _ in range(3):
        enemy, event = rewards.fight(pages, ids, group)
        assert enemy not in observed
        observed[enemy] = event
        if sum(row['delta'][:2] == [(36, 20), (36, 20)] for row in observed.values()) >= 2:
            break
    rewards.walk([a, b], '057')
    deaths = rewards.settlements(ids)
    result = rewards.verify(ids, group, observed, audit.accounts(ids), deaths)
    assert result['shared'] >= 2
    prior = rewards.balances(pages)
    record = trade(a, b)
    assert rewards.balances(pages) == [(xp, gp + delta) for (xp, gp), delta in zip(prior, (-2, 2, 0))]
    assert not view(c)['trade']['history']
    world.record('party hunt, drop reconciliation, town trade', shared=result['shared'], pickups=result['pickups'])
    return deaths, record


def run(browser):
    ART.mkdir(parents=True, exist_ok=True)
    ui.ART = ART
    pairs = [player(browser, i) for i in range(3)]
    a, b, c = pages = [p for p, _ in pairs]
    aid, bid, cid = ids = [cid for _, cid in pairs]
    assert len(set(ids)) == len({p.context for p in pages}) == 3
    world.wait(a, peers=2)
    deaths, record = expedition(pages, ids)
    token = secrets.token_hex(4)
    name = '远行' + token
    notice, first, absent, fresh = [suffix + token for suffix in ('集合', '出发', '休整', '归队')]

    assert not guild(a)
    a.locator('#guild-title').fill(name)
    a.locator('#guild-intro').fill('同行者')
    created = submit(a, 'create')
    key = guild(a)['id']
    assert key and guild(a)['name'] == name
    assert probe(a, 'guild', created)['request_id'] == created['request_id']
    assert not guild(b)
    b.locator('#guild-title').fill(name)
    submit(b, 'create', error='GUILD_NAME_TAKEN')
    submit(b, 'apply', key)
    submit(a, 'reject', key, bid)
    submit(b, 'apply', key)
    submit(a, 'approve', key, bid)
    roles(b, key, {aid:'leader', bid:'member'})
    previous = guild(a)['version']
    a.locator('#guild-intro').fill('并肩远行')
    submit(a, 'intro', key)
    refused(a, 'intro', key, previous, 'STALE_GUILD', text='旧菜单')
    assert guild(a)['intro'] == '并肩远行'
    submit(a, 'promote', key, bid)
    deputy = roles(b, key, {aid:'leader', bid:'deputy'})
    assert not b.locator('#guild-disband').count()
    refused(b, 'transfer', key, deputy['version'], 'GUILD_DENIED', target=aid)
    b.locator('#guild-notice').fill(notice)
    submit(b, 'notice', key)
    assert guild(a)['notice'] == notice
    assert notice not in json.dumps(view(c), ensure_ascii=False)
    world.record('unique creation, replay, application refusal, approval, deputy and stale menu')

    # C stayed at the spawn, outside the return portal's local view.
    for action in ('decline', 'accept'):
        guild(b)
        b.locator('#guild-name').fill(ui.NAMES[2])
        submit(b, 'invite', key)
        submit(c, action, key)
    current = roles(c, key, {aid:'leader', bid:'deputy', cid:'member'})
    assert not c.locator('#guild-notice-save, #guild-disband, #guild-invite').count()
    refused(c, 'notice', key, current['version'], 'GUILD_DENIED', text='越权')
    old = chat(c, first)
    chat(a)
    seen(a, first)
    assert old['scope'] == view(c)['guild_scope']
    submit(c, 'leave', key)
    chat(b, absent)
    hidden(c, [first, absent, notice])
    delayed = dict(old, request_id=secrets.token_hex(16))
    assert probe(c, 'social', delayed, 403)['code'] == 'SOCIAL_DENIED'
    submit(c, 'apply', key)
    submit(b, 'approve', key, cid)
    hidden(c, [first, absent], joined=True)
    assert view(c)['guild_scope'] != old['scope']
    assert probe(c, 'social', dict(delayed, request_id=secrets.token_hex(16)), 403)['code'] == 'SOCIAL_DENIED'
    chat(c, fresh)
    chat(b)
    seen(b, fresh)
    world.record('invitation refusal, member isolation, leave, re-admit and expired chat scope')

    submit(a, 'transfer', key, bid)
    expected = {aid:'member', bid:'leader', cid:'member'}
    for p in pages:
        assert roles(p, key, expected)['notice'] == notice
    ui.shot(b, 'leader')
    saved = [pets.summary(p) for p in pages]
    ledger = audit.reconcile(saved, ART / 'ledger.json')
    scopes = [view(p)['guild_scope'] for p in pages]
    subprocess.run(['server/s1', 'restart', 'e2e'], check=True, timeout=120)
    for i, p in enumerate(pages):
        assert p.context.request.get(ui.BASE + '/api/state').status == 401
        p.reload()
        ui.phase(p, 'offline')
        assert ui.login(p, 'ABC'[i])[0] == saved[i]['hero']
        world.enter(p, ui.NAMES[i], ids[i])
        assert pets.summary(p) == saved[i]
        assert view(p)['guild_scope'] == scopes[i]
        if i < 2:
            assert receipt(p, record['id']) == record
            p.locator('#trade-close').click()
        roles(p, key, expected)
        chat(p)
        seen(p, fresh)
    hidden(c, [first, absent], joined=True)
    assert audit.accounts(ids) == ledger and rewards.settlements(ids) == deaths
    world.record('new leader, restart, three independent logins and unchanged balances, drops and history')

    # The disband confirmation and the server command must both refer to
    # the exact guild created above. No pre-existing guild may be touched.
    g = roles(b, key, expected)
    assert g['name'] == name
    b.locator('#guild-disband').click()
    b.locator('#guild-review').filter(has_text=name).wait_for()
    b.locator('#guild-disband-cancel').click()
    assert guild(b)['version'] == g['version']
    b.locator('#guild-disband').click()
    disband = submit(b, 'disband', key)
    assert probe(b, 'guild', disband)['request_id'] == disband['request_id']
    for p in pages:
        assert not guild(p)
        hidden(p, [first, absent, fresh, notice])
        close(p)
        ui.logout(p)
    assert audit.accounts(ids) == ledger and not ui.errors and not ui.paths['/live-connection.js'], ui.errors
    world.record('isolated disband, repeat receipt, all scopes revoked')
    (ART / 'report.json').write_text(json.dumps(dict(browser=browser.version, accounts=3,
        events=world.events), indent=2) + '\n')


if __name__ == '__main__':
    world.main(run)
