"""Seven isolated Chrome identities. Only stale, replay and denial probes use HTTP."""
import json
from pathlib import Path
import secrets
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from server.acceptance.s7a.browser import (
    add, battle, panel, player, probe, seen, send, travel, ui, view, world,
)

ART = ROOT / 'var/s7/party'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART


def close(p):
    for name in ('party', 'social'):
        control = p.locator('#' + name + '-close')
        if control.is_visible():
            control.click()


def roster(p):
    if p.locator('#chat-panel').is_visible():
        p.locator('#social-close').click()
    if not p.locator('#party-panel').is_visible():
        p.locator('#party-toggle').click()


def act(p, action, *, target='', key='', mode='', denied=''):
    roster(p)
    if action in ('invite', 'remove', 'transfer', 'leave', 'mode'):
        # An earlier click in a different browser may have advanced the version.
        # Wait for this player's visible roster rather than retrying a stale mutation.
        current = view(p)['party']
        p.locator('#party-title').filter(has_text=f"{len(current['members'])} / 6").wait_for()
        for member in current['members']:
            card = f'#party-body [data-member="{member["id"]}"][data-online=true]'
            role = '队长' if member['id'] == current['leader'] else '队员'
            p.locator(card).filter(has_text=role).wait_for()
    selector = f'#party-body button[data-action="{action}"]'
    for field, value in [('target', target), ('key', key), ('mode', mode)]:
        if value:
            selector += f'[data-{field}="{value}"]'
    with p.expect_response(ui.BASE + '/api/party') as response:
        p.locator(selector).click()
    reply = response.value
    result, body = reply.json(), reply.request.post_data_json
    assert body['action'] == action
    if denied:
        assert 400 <= reply.status < 500 and result.get('code') == denied, (action, reply.status, result.get('code'))
    else:
        assert reply.status == 200 and result['request_id'] == body['request_id'], (action, reply.status, result.get('code'))
    # Wait for the subsequent personal projection and the end of this button's flight.
    p.locator('#party-status').filter(has_text='正在提交').wait_for(state='hidden')
    return body


def invite(p, target):
    act(p, 'invite', target=target)
    invitations = [v for v in view(p)['party']['outgoing'] if v['target'] == target]
    assert len(invitations) == 1
    return invitations[0]['id']


def join(leader, guest, target):
    key = invite(leader, target)
    body = act(guest, 'accept', key=key)
    guest.locator(f'#party-body [data-member="{target}"]').wait_for()
    return body


def check_roster(p, ids, leader='', group=''):
    data = view(p)
    party = data['party']
    assert data['team'] == bool(ids)
    assert party['leader'] == leader and party['id'] == group
    assert [m['id'] for m in party['members']] == list(ids)
    assert all(m['online'] and m['level'] > 0 and 0 < m['hp'] <= m['max_hp']
               and 0 <= m['mp'] <= m['max_mp'] for m in party['members'])
    return party


def team_send(p, text):
    close(p)
    panel(p)
    p.locator('#social-channel option[value=team]:enabled').wait_for(state='attached')
    return send(p, 'team', text)


def restricted(p, forbidden, *, member=False):
    close(p)
    panel(p)
    option = '#social-channel option[value=team]' + (':enabled' if member else ':disabled')
    p.locator(option).wait_for(state='attached')
    for before in ('', '9223372036854775807'):
        page = view(p, before)
        assert page['team'] == member
        assert all(m['text'] not in forbidden for m in page['messages'])
        if not member:
            assert not page['party']['members'] and not page['party']['id']
    assert all(word not in p.content() for word in forbidden)
    if not member:
        assert not p.locator('#party-body [data-member]').count()
        state = p.context.request.get(ui.BASE + '/api/state').json()
        assert all(word not in json.dumps(state, ensure_ascii=False) for word in forbidden)
        probe(p, 'social', dict(action='send', channel='team', text='无权',
                                request_id=secrets.token_hex(8), epoch=state['epoch'],
                                entry_generation=state['entry_generation']), 403)


def reconnect(observer, guest, guest_id):
    # Check the 120s reservation through another browser while the guest's
    # transport really is disconnected. Deadline expiry is a separate Go test.
    roster(observer)
    close(guest)
    before = ui.paths.copy()
    guest.context.set_offline(True)
    try:
        guest.locator('main[data-sync="waiting"]').wait_for()
        card = f'#party-body [data-member="{guest_id}"]'
        observer.locator(card + '[data-online=false]').filter(has_text='席位保留').wait_for()
        offline = next(m for m in view(observer)['party']['members'] if m['id'] == guest_id)
        assert not offline['online'] and offline['until'] > 0
        assert not offline['map'] and offline['cell'] == [0, 0]
    finally:
        with guest.expect_response(ui.BASE + '/api/state') as recovered:
            guest.context.set_offline(False)
    assert recovered.value.status == 200 and ui.paths['/api/events'] > before['/api/events']
    assert ui.paths['/api/login'] == before['/api/login']
    ui.phase(guest, 'online')
    observer.locator(card + '[data-online=true]').wait_for()


def run(browser):
    pairs = [player(browser, i) for i in range(3)]
    (a, aid), (b, bid), (c, cid) = pairs
    marker = secrets.token_hex(6)
    prior, shared, absent, fresh = [prefix + marker for prefix in ('入队前', '同队', '离队后', '新成员期')]
    stream = c.context.new_cdp_session(c)
    stream.send('Network.enable')
    leaked = []
    frames = 0

    def inspect(event):
        nonlocal frames
        frames += 1
        if marker in event['data']:
            leaked.append(frames)

    stream.on('Network.eventSourceMessageReceived', inspect)
    world.reset(c)
    world.wait(c, peers=2)
    add(a, b)
    close(b)
    battle.command(b, 'grant-gold')
    travel(b, '130')
    world.wait(b, peers=0)
    act(a, 'create')
    group = view(a)['party']['id']
    assert group
    # Friends may authorize an invitation across maps.
    accepted = join(a, b, bid)
    assert probe(b, 'party', accepted)['replayed']
    repeated = dict(accepted, request_id=secrets.token_hex(16))
    assert probe(b, 'party', repeated, 409)['code'] == 'PARTY_INVITE'
    check_roster(a, [aid, bid], aid, group)
    roster(a)
    location = world.state(b)['cell']
    a.locator(f'#party-body [data-member="{bid}"]').filter(has_text='130 (' + location.replace(',', ', ') + ')').wait_for()
    member = view(a)['party']['members'][1]
    assert member['map'] == '130' and member['cell'] == list(map(int, location.split(',')))
    act(a, 'mode', mode='random')
    assert view(b)['party']['mode'] == 'random'
    act(a, 'mode', mode='round')
    body = team_send(a, prior)
    probe(a, 'social', body)
    close(b)
    seen(b, prior)
    restricted(c, [prior])
    world.record('two friends across maps, authorized position, equipment mode, invite and chat replay')

    first = invite(a, cid)
    act(a, 'cancel', key=first)
    second = invite(a, cid)
    act(c, 'reject', key=second)
    join(a, c, cid)
    check_roster(c, [aid, bid, cid], aid, group)
    restricted(c, [prior], member=True)
    original_scope = view(c)['team_scope']
    assert original_scope
    team_send(b, shared)
    seen(c, shared)
    close(b)
    travel(b, '057')
    world.wait(b, peers=2)
    roster(a)
    a.locator(f'#party-body [data-member="{bid}"]').filter(has_text='057 (').wait_for()
    check_roster(b, [aid, bid, cid], aid, group)
    reconnect(a, c, cid)
    check_roster(c, [aid, bid, cid], aid, group)
    seen(c, shared)
    assert view(c)['team_scope'] == original_scope
    act(c, 'leave')
    team_send(a, absent)
    seen(b, absent)
    restricted(c, [prior, shared, absent])
    world.reset(c)
    restricted(c, [prior, shared, absent])
    join(a, c, cid)
    restricted(c, [prior, shared, absent], member=True)
    assert view(c)['team_scope'] not in ('', original_scope)
    fresh_body = team_send(c, fresh)
    delayed = dict(fresh_body, scope=original_scope, request_id=secrets.token_hex(16))
    assert probe(c, 'social', delayed, 403)['code'] == 'SOCIAL_DENIED'
    seen(b, fresh)
    seen(c, fresh)
    assert sum(m['text'] == prior for m in view(b)['messages']) == 1
    assert frames > 0 and not leaked
    world.record('three members, revoke and reject, travel, offline reservation, rejoin and history isolation',
                 sse_frames=frames)

    act(a, 'transfer', target=bid)
    check_roster(b, [aid, bid, cid], bid, group)
    roster(a)
    a.locator('#party-body [data-action=transfer]').first.wait_for(state='detached')
    act(b, 'remove', target=cid)
    restricted(c, [prior, shared, absent, fresh])
    act(b, 'leave')
    check_roster(a, [aid], aid, group)
    act(a, 'leave')
    for p in (a, b, c):
        check_roster(p, [])
        close(p)
    world.record('leader transfer, removal, automatic succession and last departure')

    pairs.extend(player(browser, i) for i in range(3, 7))
    ids = [cid for _, cid in pairs]
    assert len(set(ids)) == len({p.context for p, _ in pairs}) == 7
    world.wait(a, peers=6)
    act(a, 'create')
    new_group = view(a)['party']['id']
    assert new_group and new_group != group
    for guest, target in pairs[1:5]:
        join(a, guest, target)
    # Both ordinary invitation buttons are available before the last slot fills.
    (f, fid), (g, gid) = pairs[5:]
    fk, gk = invite(a, fid), invite(a, gid)
    act(f, 'accept', key=fk)
    act(g, 'accept', key=gk, denied='PARTY_FULL')
    for p, _ in pairs[:6]:
        check_roster(p, ids[:6], aid, new_group)
    check_roster(g, [])
    a.locator('#party-body').filter(has_text='队伍已满').wait_for()
    ui.shot(a, 'full-party')
    act(a, 'cancel', key=gk)
    world.record('six simultaneous members, seventh acceptance rejected', accounts=7, code='PARTY_FULL')
    for p, _ in reversed(pairs[:6]):
        act(p, 'leave')
        check_roster(p, [])
    for p, _ in pairs:
        close(p)
        ui.logout(p)
    assert not leaked and not ui.errors and not ui.paths['/live-connection.js'], ui.errors
    world.record('all seven logged out, no roster or chat leak', sse_frames=frames)
    (ART / 'report.json').write_text(json.dumps(dict(browser=browser.version, accounts=7,
        max_party=6, sse_frames=frames, events=world.events), indent=2) + '\n')


if __name__ == '__main__':
    world.main(run)
