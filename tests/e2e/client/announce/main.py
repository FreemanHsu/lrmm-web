"""rc6/rc7 only. Three new synthetic players and one operator announcement."""
import argparse
import json
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import traceback

from ..lab import BASE, OPS, ROOT, Installation, owned
from ..party.main import OUTPUT, digest, log, refresh, save, social, ui
from ..social import main as s
from ..channelcheck.main import guard


def ledger(site):
    row, = site.query("""SELECT json_build_object(
        'audit',count(*),'receipts',count(r.request_id),
        'last',coalesce(max(a.sequence_no),0))
        FROM public.operator_audit a LEFT JOIN public.operator_requests r
        USING (operator_name,request_id) WHERE a.action='announce'""")
    return row


def publish(browser, site, text):
    guard(site)
    before = ledger(site)
    role, = [r for r in json.loads(owned(site.profile/'initial-access.json', private=True).read_bytes())
             if r['name'] == r['role'] == 'operator']
    ctx = browser.new_context(service_workers='block')
    ctx.route('**/*', lambda route: route.continue_() if route.request.url.startswith(OPS) else route.abort())
    p = ctx.new_page()
    p.set_default_timeout(15000)

    def click(selector, path):
        with p.expect_response(OPS+path) as event:
            p.locator(selector).click()
        assert event.value.status == 200
        return event.value.json()

    try:
        p.goto(OPS)
        p.locator('#login [name=name]').fill(role['name'])
        p.locator('#login [name=password]').fill(role['password'])
        with p.expect_response(OPS+'read') as initial:
            assert click('#login button', 'login')['role'] == 'operator'
        assert initial.value.status == 200
        p.locator('#announcement').fill(text)
        preview = click('[data-action=announce]', 'preview')
        assert preview['token'] and preview['summary'] == '向全服发布公告 · '+text
        assert ledger(site) == before
        guard(site)
        log('preview-verified')
        with p.expect_response(OPS+'read') as read:
            assert click('#confirm', 'confirm')['ok']
        audit = read.value.json()['data']['audit'][0]
        assert audit['action'] == 'announce' and audit['role'] == 'operator'
        assert audit['operator'] == 'operator' and audit['request_id']
        after = ledger(site)
        assert after['audit'] == before['audit']+1 and after['receipts'] == before['receipts']+1
        assert after['last'] > before['last']
        record, = site.query(f"""SELECT json_build_object('id',a.request_id)
            FROM public.operator_audit a JOIN public.operator_requests r USING(operator_name,request_id)
            WHERE a.action='announce' AND a.operator_name='operator' AND a.sequence_no={int(after['last'])}""")
        assert record['id'] == audit['request_id']
        log('announced', request_id=record['id'], before=before, after=after)
        p.locator('#logout').click()
        p.locator('#login:visible').wait_for()
        return after
    finally:
        ctx.close()


def one(page, text, channel, sender):
    s.seen(page, text)
    message, = [m for m in social(page)['messages'] if m['text'] == text]
    assert message['channel'] == channel and message['from'] == sender
    node = page.locator(f'#chat-messages li[data-channel="{channel}"][data-id="{message["id"]}"]')
    assert node.locator('p').inner_text() == text
    assert sender in node.locator('small').inner_text()
    return message['id']


def check_page(p, k, texts, stage):
    slash, spaced, private, notice = texts
    ids = [one(p, text, 'nearby', ui.NAMES[0]) for text in (slash, spaced)]
    if k == 'C':
        s.hidden(p, [private])
    else:
        one(p, private, 'private', ui.NAMES[0])
    ids.append(one(p, notice, 'announcement', '系统'))
    assert p.locator('#social-channel option[value=announcement]').is_disabled()
    assert '公告' in p.locator(f'#chat-messages li[data-id="{ids[-1]}"] small').inner_text()
    ui.shot(p, stage+'-'+k)
    log('checked', player=k, stage_name=stage, ids=ids, forbidden_private=k=='C')
    return ids


def guild(run):
    a, b, c = run.pages.values()
    aid, bid = run.ids['A'], run.ids['B']
    assert not s.guild(a)
    a.locator('#guild-title').fill(run.name)
    a.locator('#guild-intro').fill('合成复核')
    s.act(a, 'create')
    key = s.guild(a)['id']
    s.act(b, 'apply', key)
    a.locator(f'#guild-body [data-action=approve][data-target="{bid}"]').wait_for()
    s.act(a, 'approve', key, bid)
    s.act(a, 'promote', key, bid)
    s.roles(b, key, {aid:'leader', bid:'deputy'})
    internal = '仅会内'+run.token
    b.locator('#guild-notice').fill(internal)
    s.act(b, 'notice', key)
    assert s.guild(a)['notice'] == internal
    s.act(a, 'demote', key, bid)
    refresh(b)
    expected = {aid:'leader', bid:'member'}
    assert s.roles(b, key, expected)['notice'] == internal
    assert not s.hidden(c, [internal])['guild']
    log('demoted-refresh')
    return key, expected, internal


def verify_db(site, texts, ids, players):
    assert all(re.fullmatch(r'[\u4e00-\u9fffA-Za-z0-9/ ]+', text) for text in texts)
    found = []
    for text, channel in zip(texts, ('nearby', 'nearby', 'private', 'announcement')):
        row, = site.query(f"""SELECT json_build_object('id',m.id::text,'channel',m.channel,
            'sender',m.sender::text,'recipient',m.recipient::text,
            'audience',(SELECT coalesce(json_agg(actor::text),'[]'::json) FROM public.social_audience
            WHERE message_id=m.id)) FROM public.social_messages m WHERE body='{text}'""")
        assert row['channel'] == channel
        public = channel == 'announcement'
        assert row['sender'] == (None if public else players['A'])
        assert row['recipient'] == (players['B'] if channel == 'private' else None)
        audience = {'nearby':'ABC', 'private':'AB', 'announcement':''}[channel]
        assert set(row['audience']) == {players[k] for k in audience}
        found.append(row['id'])
    assert ids == [found[0], found[1], found[3]]
    log('database', ids=found)


def exercise(site, run):
    a, b, c = [run.enter(k) for k in 'ABC']
    save('roles', dict(ids=run.ids, names=ui.NAMES[:3]))
    guard(site)
    for p in (a, b, c):
        p.locator('#world[data-map="057"][data-peers="2"]').wait_for()
    s.friendship(a, b, 'accept')
    texts = ['/'+ui.NAMES[1]+' 甲'+run.token, '/w '+ui.NAMES[1]+' 乙'+run.token,
             '点名丙'+run.token, '隔离合成公告'+run.token]
    for text in texts[:2]:
        s.send(a, 'nearby', text)
        one(c, text, 'nearby', ui.NAMES[0])
    log('nearby-literal-visible-to-third')
    s.chat(a, 'friends')
    a.locator(s.contact('friends', ui.NAMES[1])+' [data-action=private]').click()
    assert a.locator('#social-channel').input_value() == 'private'
    assert a.locator('#chat-recipient').input_value() == ui.NAMES[1]
    a.locator('#chat-text').fill(texts[2])
    cmd = s.request(a, '#chat-send', 'send')
    assert cmd['target'] == ui.NAMES[1] and cmd['channel'] == 'private'
    one(b, texts[2], 'private', ui.NAMES[0])
    s.hidden(c, [texts[2]])
    audit = publish(run.browser, site, texts[3])
    ids = check_page(a, 'A', texts, 'initial')
    for k, p in run.pages.items():
        if k != 'A':
            assert ids == check_page(p, k, texts, 'initial')
        refresh(p)
        assert ids == check_page(p, k, texts, 'refresh')
    key, expected, internal = guild(run)
    s.chat(a, 'friends')
    run.leave('B')
    contact = a.locator(s.contact('friends', ui.NAMES[1]))
    contact.filter(has_text='离线').wait_for()
    run.enter('B')
    contact.filter(has_text='在线').wait_for()
    assert not social(c)['friends']
    log('friend-offline-online')
    for k in 'ABC':
        run.leave(k)
    for k in 'ABC':
        p = run.enter(k)
        assert ids == check_page(p, k, texts, 'relogin')
        if k == 'C':
            assert not s.hidden(p, [internal])['guild']
        else:
            assert s.roles(p, key, expected)['notice'] == internal
    guard(site)
    for k in 'ABC':
        run.leave(k)
    assert ledger(site) == audit
    verify_db(site, texts, ids, run.ids)
    final = site.check()
    assert not final['active'] and final['characters'] == site.baseline['characters']+3
    assert all(final[k] == site.baseline[k] for k in ('accounts','gold','bank'))
    assert run.frames and not run.errors and not ui.errors and not ui.paths['/live-connection.js']
    assert ui.paths['/api/login'] == ui.paths['/api/logout'] == 7
    save('result', dict(ids=ids, frames=run.frames, logins=7, operator_writes=1,
                        literal_nearby_visible_to_C=2, private_visible_to_C=False,
                        demotion_refresh=True, friend_transition=True, maps=['057']))
    print('Evidence recorded. Both slash forms were public nearby text.', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('installation', choices=['rc6high','rc7high', 'winpc2','winpc3','winpc4'])
    ap.add_argument('group')
    args = ap.parse_args()
    assert re.fullmatch(r'announce(?:[2-9]|[1-9][0-9])?', args.group)
    site = Installation(args.installation)
    assert site.baseline['active'] == 0
    ui.credentials = site.players(args.group)
    # Exercise an all-Han name in both slash forms.
    suffix = ''.join('甲乙丙丁戊己庚辛壬癸春夏秋冬日月'[int(x, 16)] for x in ui.SALT)
    ui.NAMES[1] = '夏树'+suffix
    assert set(ui.credentials) == set('ABC')
    assert OUTPUT.resolve() == OUTPUT
    OUTPUT.mkdir(parents=True, exist_ok=True)
    ui.BASE, ui.URL = BASE, BASE+'/?mode=remake'
    ui.ART = Path(tempfile.mkdtemp(prefix=args.group+'-', dir=OUTPUT))
    print(ui.ART, flush=True)
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        try:
            save('run', dict(site.proof, platform=platform.platform(), chrome=browser.version,
                             group=args.group, script=digest(Path(__file__)), system_id=site.system_id,
                             head=subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip()))
            exercise(site, s.Session(browser))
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
