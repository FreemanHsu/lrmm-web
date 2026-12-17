"""A5 isolated run. python -B -m server.acceptance.client11.competition.main rc4 competition

Use a fresh lab group A/B/C and an idle installation. All writes use real UI
requests, with selected requests or one response delayed in Playwright. Only
GET /operations/<id> is a separate API check, recorded as such. No replays.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import tempfile
import time
import traceback
import uuid

from server.acceptance.client11 import lab, ledger as pg
from server.acceptance.client11.party import main as flow

ui = flow.ui
TRADE = lab.BASE+'/api/trade'
PARTY = lab.BASE+'/api/party'


def ms():
    return time.time_ns() // 1_000_000


def hold(p, selector, action, url=TRADE):
    pending = []
    p.route(url, lambda route: pending.append(route), times=1)
    with p.expect_request(url):
        p.locator(selector).click()
    for _ in range(40):
        if pending:
            break
        p.wait_for_timeout(25)
    route, = pending
    cmd = route.request.post_data_json
    assert cmd['action'] == action and route.request.method == 'POST'
    return route, cmd


def response(r, cmd, code=None):
    assert r.request.post_data_json == cmd
    if code:
        assert r.status == 409 and r.json() == dict(code=code, committed=False)
    else:
        assert r.status == 200 and r.json() == dict(request_id=cmd['request_id'], replayed=False)


def reject(p, route, cmd, code='TRADE_STALE'):
    with p.expect_response(route.request.url) as reply:
        route.continue_()
    response(reply.value, cmd, code)
    flow.log('stale-ui', action=cmd['action'], request_id=cmd['request_id'], code=code)


def lookup(p, actor, request_id, expected=None):
    # Read-only, issuer-scoped lookup. No UI status is inferred from this GET.
    assert str(uuid.UUID(request_id)) == request_id
    r = p.context.request.get(lab.BASE+'/api/operations/'+request_id, max_redirects=0)
    try:
        answer = r.json()
        if expected is None:
            assert r.status == 404 and answer == dict(code='NOT_FOUND', committed=False)
        else:
            assert r.status == 200 and answer == dict(request_id=request_id, replayed=True,
                                                       result=expected['result'], version=expected['version'])
        flow.log('api-read-only', player=actor, request_id=request_id, status=r.status, answer=answer)
    finally:
        r.dispose()


def unchanged(run, before, commands):
    for k in 'AB':
        p = run.pages[k]
        flow.idle(p)
        state = flow.refresh(p)
        assert state['epoch'] == before[k]['epoch'] and flow.assets(state) == flow.assets(before[k])
        for owner, cmd in commands:
            rid = cmd['request_id']
            assert not any(r['request_id'] == rid for r in state['receipts'])
            if owner == k:
                lookup(p, k, rid)
    assert not run.settled and not run.violations


def terms(t, key, ids, amounts, locked=False):
    assert t['phase'] == 'open' and t['id'] == key and not t['history']
    assert len(t['sides']) == 2
    assert {s['character_id']: s['gp'] for s in t['sides']} == dict(zip((ids['A'],ids['B']),amounts))
    assert all(s['locked'] is locked and not s['confirmed'] and not s['items'] and not s['pets']
               for s in t['sides'])


def expired(run, a, b, ids, before):
    key = flow.order(run, a, b, ids['B'], True)
    run.third('quoted', 91)
    t = flow.social(a)['trade']
    terms(t, key, ids, (3,1), True)
    deadline = t['expires']
    start = ms()
    assert 5000 < deadline-start <= 180000
    flow.log('expiry-wait', key=key, expires=deadline, started=start, revision=t['revision'])
    a.wait_for_timeout(deadline-start-4500)
    route, cmd = hold(a, '#trade-confirm', 'confirm')
    sent = ms()
    assert cmd['key'] == key and cmd['trade_version'] == t['revision'] and sent < deadline
    a.wait_for_timeout(deadline-sent+800)
    released = ms()
    assert released >= deadline
    reject(a, route, cmd)
    unchanged(run, before, [('A',cmd)])
    flow.log('expired-open-quote', key=key, request_id=cmd['request_id'], expires=deadline,
             intercepted=sent, released=released)
    return key


def winner(cmds, statuses, key, revision):
    assert len({cmds[k]['request_id'] for k in 'AB'}) == 2
    for k, amount in zip('AB', (3,1)):
        cmd = cmds[k]
        assert cmd['key'] == key and cmd['trade_version'] == revision
        assert cmd['action'] == 'offer' and cmd['offer'] == dict(gp=amount, items=[], pets=[])
    assert sorted(statuses.values()) == [200,409]
    return next(k for k in 'AB' if statuses[k] == 200)


def race(run, a, b, ids, before):
    for p in (a,b):
        flow.panel(p)
    flow.click(a, f'#trade-body [data-action=invite][data-target="{ids["B"]}"]', 'trade')
    key = flow.click(b, '#trade-accept', 'trade')['key']
    run.private.add(key)
    initial = flow.social(a)['trade']
    terms(initial, key, ids, (0,0))
    routes, cmds = {}, {}
    for k, amount in zip('AB', (3,1)):
        p = run.pages[k]
        p.locator('#trade-gp').fill(str(amount))
        routes[k], cmds[k] = hold(p, '#trade-offer', 'offer')
    # Both UI requests have been issued against the same version. The server
    # serializes negotiation; no assumption about which side gets the lock.
    with a.expect_response(TRADE) as ra, b.expect_response(TRADE) as rb:
        start = ms()
        routes['A'].continue_()
        routes['B'].continue_()
        end = ms()
    replies = dict(A=ra.value, B=rb.value)
    statuses = {k:r.status for k,r in replies.items()}
    first = winner(cmds, statuses, key, initial['revision'])
    for k, r in replies.items():
        response(r, cmds[k], None if first == k else 'TRADE_STALE')
        current = flow.social(run.pages[k])['trade']
        terms(current, key, ids, (3,0) if first=='A' else (0,1))
        assert current['revision'] == initial['revision']+1
    run.third('race', 96)
    flow.click(a, '#trade-cancel', 'trade')
    unchanged(run, before, cmds.items())
    flow.log('parallel-drafts', key=key, revision=initial['revision'], release_ms=end-start,
             statuses=statuses, requests={k:c['request_id'] for k,c in cmds.items()}, winner=first)
    return key


def changed_price(run, a, b, ids, before):
    key = flow.order(run, a, b, ids['B'], True)
    first = flow.click(a, '#trade-confirm', 'trade')
    b.locator(f'#trade-body > .trade-sides [data-side="{ids["A"]}"]').filter(has_text='已最终确认').wait_for()
    route, old = hold(b, '#trade-confirm', 'confirm')
    a.locator('#trade-gp').fill('2')
    edit = flow.click(a, '#trade-offer', 'trade')
    assert all(c['key']==key and c['trade_version']==old['trade_version'] for c in (first,old,edit))
    assert edit['offer']['gp'] == 2
    reject(b, route, old)
    for p in (a,b):
        t = flow.social(p)['trade']
        assert t['revision'] == old['trade_version']+1
        terms(t, key, ids, (2,1))
        p.locator('#trade-confirm:disabled').wait_for()
    run.third('amended', 91)
    flow.click(b, '#trade-cancel', 'trade')
    unchanged(run, before, [('A',first), ('B',old), ('A',edit)])
    flow.log('revoked-confirmation', key=key, request_id=old['request_id'], revision=old['trade_version'])
    return key


def settle(run, a, b, ids, before):
    key = flow.order(run, a, b, ids['B'], True)
    run.third('locked', 96)
    first = flow.click(a, '#trade-confirm', 'trade')
    b.locator(f'#trade-body > .trade-sides [data-side="{ids["A"]}"]').filter(has_text='已最终确认').wait_for()
    route, last = hold(b, '#trade-confirm', 'confirm')
    final = dict(A=first, B=last)
    assert last['key'] == first['key'] == key and first['trade_version'] == last['trade_version']
    start = time.monotonic_ns()
    ack = route.fetch(max_redirects=0)
    seen = {}
    try:
        assert ack.status == 200 and ack.json() == dict(request_id=last['request_id'], replayed=False)
        for k, delta in zip('AB', (-2,2)):
            p, rid = run.pages[k], final[k]['request_id']
            gp = int(flow.assets(before[k])['hero']['gold'])+delta
            while time.monotonic_ns()-start < 8_000_000_000 and rid not in run.settled:
                p.wait_for_timeout(40)
            assert rid in run.settled
            p.wait_for_function("gp=>document.querySelector('#game-gold')?.textContent===gp+' GP'",
                                arg=gp, timeout=1500)
            state = run.latest[k]
            flow.check_deal(before[k], state, delta, rid, key)
            seen[k] = dict(request_id=rid, event=state['last_event_id'], gold=gp,
                           elapsed_ns=time.monotonic_ns()-start)
        assert '正在提交' in b.locator('#trade-status').text_content()
        assert not b.locator('#trade-history details').count()
    finally:
        release = time.monotonic_ns()-start
        with b.expect_response(TRADE) as result:
            route.fulfill(response=ack)
    response(result.value, last)
    assert 0 < max(x['elapsed_ns'] for x in seen.values()) < release < 12_000_000_000
    flow.log('both-streams-and-dom-before-B-http-response', key=key, seen=seen, release_ns=release)
    return key, final


def stale_menu(run, a, b, ids):
    for p in (a,b):
        if p.locator('#trade-panel').is_visible():
            p.locator('#trade-close').click()
        p.locator('#party-toggle').click()
        p.locator('#party-title').filter(has_text='2 / 6').wait_for()
    team = flow.social(a)['party']
    assert team['leader'] == ids['A']
    mode = 'round' if team['mode']=='random' else 'random'
    route, cmd = hold(a, f'#party-body [data-action=mode][data-mode={mode}]', 'mode', PARTY)
    assert (cmd['key'],cmd['party_version'],cmd['mode']) == (team['id'],team['version'],mode)
    run.leaving = 'B'
    try:
        flow.click(b, '#party-body [data-action=leave]', 'party')
    finally:
        run.leaving = None
    reject(a, route, cmd, 'PARTY_STALE')
    a.locator('#party-title').filter(has_text='1 / 6').wait_for()
    b.locator('#party-title').filter(has_text='组队').wait_for()
    now = flow.social(a)['party']
    assert now['id'] == team['id'] and now['version'] > team['version'] and now['mode']==team['mode']
    assert [m['id'] for m in now['members']] == [ids['A']]
    assert not flow.social(b)['team'] and not b.locator('#party-body [data-action=mode]').count()
    for p in (a,b):
        p.locator('#party-close').click()
    flow.log('stale-party-menu', request_id=cmd['request_id'], before=team['version'], after=now['version'])


def reconcile(k, p, ids, key, final, before, previous=None):
    state = flow.refresh(p)
    if previous is None:
        assert state['epoch'] == before['epoch']
    else:
        assert state['epoch'] > previous['epoch']
    rid = final[k]['request_id']
    flow.check_deal(before, state, -2 if k=='A' else 2, rid, key)
    receipt, = [r for r in state['receipts'] if r['request_id']==rid]
    lookup(p, k, rid, receipt)
    lookup(p, k, final['B' if k=='A' else 'A']['request_id'])
    flow.save(k+('-returned' if previous else '-refreshed'), flow.compact(state))
    return state, flow.history(p, key, ids)


def journey(run):
    roles = {k:run.open(k) for k in 'ABC'}
    ids = {k:v[1] for k,v in roles.items()}
    assert len(set(ids.values()))==3
    flow.save('roles', dict(ids=ids, names=ui.NAMES[:3]))
    a, b, c = [run.pages[k] for k in 'ABC']
    flow.group(run, a, b, c, ids)
    shared = flow.hunt(run, a, b, c)
    before = {k:flow.refresh(run.pages[k]) for k in 'AB'}
    flow.save('before', {k:flow.compact(v) for k,v in before.items()})
    failed = [stage(run,a,b,ids,before) for stage in (expired,race,changed_price)]
    key, final = settle(run,a,b,ids,before)
    assert len(set(failed+[key])) == 4
    assert run.settled == {cmd['request_id'] for cmd in final.values()}
    saved = {}
    reference = None
    for k in 'AB':
        p = run.pages[k]
        p.locator('#trade-toggle[data-active=false]').wait_for()
        record = flow.history(p,key,ids)
        assert reference is None or reference == record
        reference = record
        ui.shot(p,k+'-receipt')
        saved[k], refreshed = reconcile(k,p,ids,key,final,before[k])
        assert refreshed == record
    run.third('committed', 91)
    stale_menu(run,a,b,ids)
    run.third('left', 96)
    observer = flow.refresh(c)
    flow.check_public(observer)
    run.inspect_text(json.dumps(observer,ensure_ascii=False))
    assert observer['world']['player']['gold'] == observer['world']['player']['experience'] == '0'
    assert not observer['world']['game']['bag'] and not observer['world']['game']['pets']['list']
    for cmd in final.values():
        lookup(c,'C',cmd['request_id'])
    assert not run.violations and not ui.errors
    for p in (a,b,c):
        ui.logout(p)
        p.context.close()
    for k in 'AB':
        p, _ = run.open(k,ids[k])
        _, record = reconcile(k,p,ids,key,final,before[k],saved[k])
        assert record == reference
        ui.shot(p,k+'-returned')
        ui.logout(p)
        p.context.close()
    assert not ui.errors and not run.violations and not ui.paths['/live-connection.js']
    assert ui.paths['/api/login'] == ui.paths['/api/characters/select'] == ui.paths['/api/logout'] == 5
    return dict(ids=ids, mode='competition', shared=shared, no_deals=failed, deal=key, record=reference, observer_frames=run.frames,
                confirmations={k:cmd['request_id'] for k,cmd in final.items()},
                gold=sum(int(flow.assets(s)['hero']['gold']) for s in saved.values()))


def ledger(before, after, expected_gold):
    delta = {k:after[k]-before[k] for k in ('accounts','characters','active','gold','bank')}
    assert before['active']==0 and delta == dict(accounts=0,characters=3,active=0,gold=expected_gold,bank=0)
    return delta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation', choices=[n for n in lab.PINS if re.fullmatch(r'rc[1-9][0-9]*',n)])
    parser.add_argument('group')
    args = parser.parse_args()
    assert re.fullmatch(r'competition(?:[1-9][0-9]*)?',args.group)
    assert lab.BASE == flow.ORIGIN
    site = lab.Installation(args.installation)
    assert site.baseline['active']==0
    ui.credentials = site.players(args.group)
    assert set(ui.credentials)==set('ABC') and len({u for u,_ in ui.credentials.values()})==3
    assert all(u and p for u,p in ui.credentials.values())
    for name in list(os.environ):
        if name.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[name]
    ui.BASE, ui.URL = lab.BASE, lab.BASE+'/?mode=remake'
    assert flow.OUTPUT.resolve()==flow.OUTPUT
    flow.OUTPUT.mkdir(parents=True, exist_ok=True)
    ui.ART = Path(tempfile.mkdtemp(prefix='competition-'+args.installation+'-', dir=flow.OUTPUT))
    print(ui.ART, flush=True)
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        run = flow.Run(browser)
        try:
            flow.save('run', dict(site.proof, root=str(site.root),sha256=site.proof['package'],
                     cluster=flow.digest(site.profile/'cluster.id'),chrome=browser.version, platform=platform.platform(),
                     script=flow.digest(Path(__file__)), party=flow.digest(Path(flow.__file__)),
                     purpose='ordinary UI with held requests and response; separate read-only operation lookups'))
            result = journey(run)
            result['ledger'] = ledger(site.baseline, site.check(), result['gold'])
            flow.save('result', result)
            flow.save('accounting',pg.verify(args.installation,ui.ART.name))
            print('finished competition', flush=True)
        except Exception:
            try:
                run.diagnostics()
            except Exception:
                flow.log('diagnostics-incomplete')
            raise
        finally:
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            print(Path(frame.filename).name,frame.lineno,frame.name,flush=True)
        raise SystemExit(type(exc).__name__) from None
