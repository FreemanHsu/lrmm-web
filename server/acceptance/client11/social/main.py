"""11A18/22. Ordinary controls, private receipts and a delayed real guild write."""
import argparse
import json
from pathlib import Path
import platform
import secrets
import subprocess
import tempfile
import traceback

from server.acceptance.client11.lab import BASE, ROOT, Installation
from server.acceptance.client11.party.main import (
    OUTPUT, assets, check_public, digest, log, refresh, save, social, ui,
)


def dialog_allowed(message, name, names):
    return message in {
        f'确认拉黑「{names[0]}」？这会同时删除双方的好友关系和申请。',
        f'确认退出「{name}」？',
        f'确认将「{names[2]}」移出公会？',
        f'确认把「{name}」的会长转让给「{names[1]}」？',
    }


def request(p, selector, action, channel='social', error=None):
    with p.expect_response(BASE+'/api/'+channel) as event:
        p.locator(selector).click()
    reply = event.value
    body, result = reply.request.post_data_json, reply.json()
    assert body['action'] == action
    log('response', actor=p.locator('#world').get_attribute('data-player'),
        path=channel, action=action, code=result.get('code'), status=reply.status,
        request_id=body['request_id'])
    if error:
        assert reply.status == error[0] and result == dict(code=error[1], committed=False)
    else:
        assert reply.status == 200 and result['request_id'] == body['request_id']
    status = '#chat-status' if channel == 'social' else '#guild-status'
    p.locator(status).filter(has_text='正在提交').wait_for(state='hidden')
    return body


def close(p):
    for panel in ('social', 'guild'):
        button = p.locator('#'+panel+'-close')
        if button.is_visible():
            button.click()


def chat(p, tab='chat'):
    if not p.locator('#chat-panel').is_visible():
        close(p)
        p.locator('#social-toggle').click()
    p.locator('#social-'+tab).click()


def draft(p, channel, text, target=''):
    chat(p)
    p.locator(f'#social-channel option[value={channel}]:enabled').wait_for(state='attached')
    p.locator('#social-channel').select_option(channel)
    if target:
        p.locator('#chat-recipient').fill(target)
    p.locator('#chat-text').fill(text)


def send(p, channel, text, target='', denied=False):
    draft(p, channel, text, target)
    body = request(p, '#chat-send', 'send', error=(403, 'SOCIAL_DENIED') if denied else None)
    assert (body['text'], body['channel']) == (text, channel)
    return body


def seen(p, text):
    chat(p)
    node = p.locator('#chat-messages p').filter(has_text=text)
    node.wait_for()
    assert node.count() == 1 and node.inner_text() == text


def hidden(p, forbidden):
    v = social(p)
    for raw in (json.dumps(v, ensure_ascii=False), p.content()):
        assert all(t not in raw for t in forbidden)
    return v


def contact(group, name):
    return f'#social-list [data-group="{group}"][data-name="{name}"]'


def friendship(a, b, answer):
    chat(a, 'friends')
    a.locator('#social-name').fill(ui.NAMES[1])
    request(a, '#social-request', 'request')
    chat(b, 'friends')
    request(b, contact('incoming', ui.NAMES[0])+f' [data-action={answer}]', answer)
    if answer == 'accept':
        for p, name in zip((a, b), (ui.NAMES[1], ui.NAMES[0])):
            p.locator(contact('friends', name)).filter(has_text='在线').wait_for()
    else:
        a.locator(contact('outgoing', ui.NAMES[1])).wait_for(state='detached')
        assert not social(a)['friends']


def guild(p):
    if not p.locator('#guild-panel').is_visible():
        close(p)
        p.locator('#guild-toggle').click()
    g = social(p)['guild_view']['guild']
    version = g['version'] if g else 0
    p.locator(f'#guild-body[data-version="{version}"]').wait_for()
    return g


def act(p, action, key='', target='', error=None):
    guild(p)
    selector = f'#guild-body [data-action="{action}"]'
    if key:
        selector += f'[data-key="{key}"]'
    if target:
        selector += f'[data-target="{target}"]'
    return request(p, selector, action, 'guild', error)


def validate_roles(g, key, expected):
    assert g['id'] == key and len(g['members']) == len(expected)
    assert {m['id']: m['role'] for m in g['members']} == expected
    assert sum(m['role'] == 'leader' for m in g['members']) == 1


def roles(p, key, expected):
    g = guild(p)
    validate_roles(g, key, expected)
    for cid, role in expected.items():
        p.locator(f'#guild-body [data-member="{cid}"][data-role="{role}"]').wait_for()
    own = expected[p.locator('#world').get_attribute('data-player')]
    assert bool(p.locator('#guild-disband').count()) == (own == 'leader')
    assert bool(p.locator('#guild-notice-save').count()) == (own != 'member')
    assert bool(p.locator('#guild-invite').count()) == (own != 'member')
    return g


def revoke(a, c, key, cid, text):
    # Hold one real send in transit. Only the leader can remove this member.
    g = guild(a)
    assert g['id'] == key and any(m['id'] == cid for m in g['members'])
    draft(c, 'guild', text)
    held = []
    c.route(BASE+'/api/social', lambda route: held.append(route), times=1)
    with c.expect_request(BASE+'/api/social'):
        c.locator('#chat-send').click()
    for _ in range(30):
        if held:
            break
        c.wait_for_timeout(30)
    route, = held
    body = route.request.post_data_json
    assert body['text'] == text and body['channel'] == 'guild'
    button = f'#guild-body [data-action=kick][data-target="{cid}"][data-key="{key}"]'
    request(a, button, 'kick', 'guild')
    with c.expect_response(BASE+'/api/social') as event:
        route.continue_()
    result = event.value
    assert result.status == 403 and result.json() == dict(code='SOCIAL_DENIED', committed=False)
    log('revoked-in-flight', request_id=body['request_id'], status=result.status)
    c.locator('#social-channel option[value=guild]:disabled').wait_for(state='attached')
    assert c.locator('#chat-text').input_value() == ''
    assert c.locator('#social-channel').input_value() == 'nearby'


class Session:
    def __init__(self, browser):
        self.browser = browser
        self.pages, self.ids, self.initial = {}, {}, {}
        self.name = '远行'+secrets.token_hex(4)
        self.frames = 0
        self.errors = []
        self.token = secrets.token_hex(7)

    def frame(self, data):
        self.frames += 1
        if self.token in data:
            self.errors.append('chat or guild notice in world event')
        try:
            s = json.loads(data)['state']
            if s['ready']:
                check_public(s)
        except (AssertionError, ValueError, KeyError, TypeError):
            self.errors.append('unexpected event')

    def enter(self, k):
        p = self.pages[k] = ui.open_page(self.browser)
        cdp = p.context.new_cdp_session(p)
        cdp.send('Network.enable')
        cdp.on('Network.eventSourceMessageReceived', lambda e: self.frame(e['data']))
        p.on('dialog', lambda d: d.accept() if dialog_allowed(d.message, self.name, ui.NAMES) else d.dismiss())

        def observe(req):
            if req.url in (BASE+'/api/social', BASE+'/api/guild'):
                body = req.post_data_json
                log('submit', player=k, request_id=body['request_id'], action=body['action'],
                    channel=body.get('channel'), guild_version=body.get('guild_version'))

        p.on('request', observe)
        idx = 'ABC'.index(k)
        roles = ui.login(p, k)
        if k not in self.ids:
            assert not roles
            self.ids[k] = ui.create(p, idx)
        else:
            role, = roles
            assert role['id'] == self.ids[k] and role['name'] == ui.NAMES[idx]
        p.locator('#character-selection label').filter(has_text=ui.NAMES[idx]).click()
        with p.expect_response(BASE+'/api/characters/select') as event:
            ui.click(p, '进入游戏')
        assert event.value.status == 202
        ui.phase(p, 'online')
        s = refresh(p)
        assert s['world']['player']['id'] == self.ids[k] and s['world']['map'] == '057'
        assert assets(s) == self.initial.setdefault(k, assets(s))
        p.locator('#social-toggle').wait_for()
        log('entered', player=k, cid=self.ids[k], epoch=s['epoch'])
        return p

    def leave(self, k):
        p = self.pages[k]
        close(p)
        ui.logout(p)
        p.context.close()

    def friends(self):
        a, b, c = (self.pages[k] for k in 'ABC')
        an, bn = ui.NAMES[:2]
        denied, first, reply, blocked, offline, local = [s+self.token for s in
            ('陌生私聊', '约定地点', '已经到达', '屏蔽私聊', '离线留言', '附近招呼')]
        chat(b, 'friends')
        request(b, '#social-privacy', 'deny')
        send(a, 'private', denied, bn, True)
        friendship(a, b, 'reject')
        friendship(a, b, 'accept')
        send(a, 'private', first, bn)
        seen(b, first)
        send(b, 'private', reply, an)
        seen(a, reply)
        chat(b, 'friends')
        request(b, contact('friends', an)+' [data-action=block]', 'block')
        assert not hidden(b, [first])['friends']
        request(b, '#social-privacy', 'allow')
        send(a, 'private', blocked, bn, True)
        request(b, contact('blocked', an)+' [data-action=unblock]', 'unblock')
        seen(b, first)
        friendship(a, b, 'accept')
        self.leave('B')
        a.locator(contact('friends', bn)).filter(has_text='离线').wait_for()
        send(a, 'private', offline, bn)
        b = self.enter('B')
        seen(b, offline)
        chat(a, 'friends')
        a.locator(contact('friends', bn)).filter(has_text='在线').wait_for()
        send(a, 'nearby', local)
        seen(c, local)
        self.whispers = [denied, first, reply, blocked, offline]
        hidden(c, self.whispers)
        ui.shot(b, 'offline-mail')
        log('friends-block-reconnect')

    def guilds(self):
        a, b, c = (self.pages[k] for k in 'ABC')
        aid, bid, cid = (self.ids[k] for k in 'ABC')
        notice, old, gap, new, stale = [s+self.token for s in ('公告', '第一轮', '离会时', '第二轮', '失效消息')]
        assert not guild(a)
        a.locator('#guild-title').fill(self.name)
        a.locator('#guild-intro').fill('一起远行')
        act(a, 'create')
        g = guild(a)
        assert g['name'] == self.name
        key = g['id']
        assert not guild(b)
        b.locator('#guild-title').fill(self.name)
        act(b, 'create', error=(409, 'GUILD_NAME_TAKEN'))
        act(b, 'apply', key)
        act(a, 'reject', key, bid)
        act(b, 'apply', key)
        act(a, 'approve', key, bid)
        roles(b, key, {aid:'leader', bid:'member'})
        act(a, 'promote', key, bid)
        roles(b, key, {aid:'leader', bid:'deputy'})
        b.locator('#guild-notice').fill(notice)
        act(b, 'notice', key)
        assert guild(a)['notice'] == notice
        assert not hidden(c, [notice])['guild']
        for answer in ('decline', 'accept'):
            act(b, 'invite', key, cid)
            act(c, answer, key)
        roles(c, key, {aid:'leader', bid:'deputy', cid:'member'})
        log('guild-created', key=key)
        old_scope = send(c, 'guild', old)['scope']
        seen(a, old)
        act(c, 'leave', key)
        send(b, 'guild', gap)
        assert not hidden(c, [notice, old, gap])['guild']
        act(c, 'apply', key)
        act(b, 'approve', key, cid)
        v = hidden(c, [old, gap])
        assert v['guild_scope'] and v['guild_scope'] != old_scope
        revoke(a, c, key, cid, stale)
        assert not hidden(c, [old, gap, stale, notice])['guild']
        hidden(a, [stale])
        act(c, 'apply', key)
        act(b, 'approve', key, cid)
        fresh = send(c, 'guild', new)
        assert fresh['scope'] not in (v['guild_scope'], old_scope)
        seen(b, new)
        act(a, 'demote', key, bid)
        roles(b, key, {aid:'leader', bid:'member', cid:'member'})
        act(a, 'transfer', key, bid)
        expected = {aid:'member', bid:'leader', cid:'member'}
        scopes = {}
        for k in 'ABC':
            p = self.pages[k]
            assert roles(p, key, expected)['notice'] == notice
            scopes[k] = social(p)['guild_scope']
            ui.shot(p, k+'-role')
        log('transferred', key=key, roles=expected)
        for k in 'ABC':
            self.leave(k)
        for k in 'ABC':
            p = self.enter(k)
            assert roles(p, key, expected)['notice'] == notice
            seen(p, new)
            page = hidden(p, [stale]+([old, gap]+self.whispers if k == 'C' else []))
            assert page['guild_scope'] == scopes[k]
            assert [f['id'] for f in page['friends']] == {'A':[bid], 'B':[aid], 'C':[]}[k]
            save('returned-'+k, page)
            ui.shot(p, k+'-returned')
        for k in 'ABC':
            self.leave(k)
        assert self.frames > 0 and not self.errors and not ui.errors and not ui.paths['/live-connection.js']
        assert ui.paths['/api/login'] == ui.paths['/api/logout'] == 7
        return dict(ids=self.ids, guild=key, roles=expected, frames=self.frames)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation')
    parser.add_argument('group')
    args = parser.parse_args()
    instance = Installation(args.installation)
    ui.credentials = instance.players(args.group)
    assert set(ui.credentials) == set('ABC') and len({v[0] for v in ui.credentials.values()}) == 3
    ui.BASE, ui.URL = BASE, BASE+'/?mode=remake'
    assert OUTPUT.resolve() == OUTPUT
    OUTPUT.mkdir(parents=True, exist_ok=True)
    ui.ART = Path(tempfile.mkdtemp(prefix='social-', dir=OUTPUT))
    print(ui.ART, flush=True)
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        run = Session(browser)
        try:
            save('run', dict(instance.proof, platform=platform.platform(), chrome=browser.version,
                script=digest(Path(__file__)), head=subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip()))
            for key in 'ABC':
                run.enter(key)
            save('roles', dict(ids=run.ids, names=ui.NAMES[:3]))
            run.friends()
            result = run.guilds()
            instance.check()
            save('result', result)
            print('verified', flush=True)
        except Exception:
            for key, p in run.pages.items():
                if not p.is_closed() and p.locator('#world').is_visible():
                    ui.shot(p, 'failure-'+key)
            raise
        finally:
            browser.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name, frame.lineno, frame.name)
        raise SystemExit(type(exc).__name__) from None
