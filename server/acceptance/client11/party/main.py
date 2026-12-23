"""11.0: three ordinary Chrome contexts. No direct gameplay requests."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import secrets
import subprocess
import sys
import tempfile
import time
import traceback

ROOT = Path(__file__).resolve().parents[4]
LAB = Path('/Users/jun/Documents/lrmm/c11lab')
ORIGIN = 'http://[::1]:18974'
OUTPUT = ROOT/'var/client11'
sys.path.insert(0, str(ROOT))
from server.acceptance.s1 import browser as ui


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guard(root, sha):
    assert root.parent == LAB and re.fullmatch(r'base|rc[1-9]\d*', root.name)
    assert root.resolve(strict=True) == root
    profile = root/'var/s1/candidate'
    assert profile.resolve(strict=True) == profile and not (profile/'network.json').exists()
    assert digest(root/'SHA256SUMS') == sha
    subprocess.run(['shasum', '-a', '256', '-c', 'SHA256SUMS'], cwd=root,
                   check=True, stdout=subprocess.DEVNULL)
    pid = (profile/'server.pid').read_text().strip()
    assert pid.isdecimal() and int(pid) > 1
    cmd = subprocess.check_output(['ps', '-ww', '-p', pid, '-o', 'command='], text=True)
    assert cmd.strip() == f'{root}/lrmm serve candidate'
    return dict(root=str(root), sha256=sha, binary=digest(root/'lrmm'), origin=ORIGIN, pid=pid,
                cluster=digest(profile/'cluster.id'))


def save(name, data):
    path = ui.ART/(name+'.json')
    tmp = path.with_suffix('.new')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    tmp.replace(path)


def log(stage, **fields):
    with (ui.ART/'events.jsonl').open('a') as f:
        f.write(json.dumps(dict(time=time.time(), stage=stage, **fields), ensure_ascii=False)+'\n')
    if stage not in ('submit', 'response', 'stream'):
        print(stage, flush=True)


def verify_departure(key, trace):
    assert trace['same'] and not trace['closed']
    assert trace['states'] == ([False] if key == 'C' else [True, False]), (key, trace)


def check_public(state):
    w = state['world']
    for peer in (w['entities'] or {}).values():
        assert set(peer) == set('weapon armor hp max_hp target_id id name type head level cell moving direction pets preview'.split())
        for pet in peer['pets'] or []:
            assert set(pet) == set('id kind slot level hp max_hp cell target moving'.split())
    assert all(not r['character_id'] or r['character_id'] == w['player']['id'] for r in state['receipts'])


def assets(state):
    w = state['world']
    g = w['game']
    return dict(hero=w['player'], version=g['version'], bag=g['bag'], grants=g['grants'],
                bound=g['economy']['bound_gold'], points=g['points'], gear=g['economy']['gear'],
                pets=g['pets']['list'], pity=g['pets']['pity'], quests=g['quests']['states'])


def check_deal(before, after, delta, request_id, key):
    expected = assets(before)
    expected['hero'] = dict(expected['hero'], gold=str(int(expected['hero']['gold']) + delta))
    expected['version'] += 1
    assert assets(after) == expected
    receipt, = [r for r in after['receipts'] if r.get('result') == '交易完成 '+key]
    assert (receipt['request_id'], receipt['version'], receipt['character_id']) == (
        request_id, expected['version'], expected['hero']['id'])


def compact(s):
    return dict(epoch=s['epoch'], entry=s['entry_generation'], event=s['last_event_id'],
                receipts=s['receipts'], assets=assets(s))


def click(p, control, endpoint, status=200):
    with p.expect_response(ORIGIN+'/api/'+endpoint) as result:
        p.locator(control).click()
    r = result.value
    assert r.status == status, (control, r.status, r.json().get('code'))
    body = r.request.post_data_json
    if 'request_id' in body:
        assert r.json()['request_id'] == body['request_id']
    if endpoint == 'game':
        p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",
                            arg=r.json()['version'])
    if endpoint in ('party', 'trade'):
        p.locator('#'+endpoint+'-status').filter(has_text='正在提交').wait_for(state='hidden')
    return body


def game(p, control):
    return click(p, '#'+control, 'game')


def social(p):
    # Observe the client's next ordinary authorized poll. No separate POST.
    with p.expect_response(lambda r: r.url == ORIGIN+'/api/social/view' and r.status == 200) as res:
        pass
    return res.value.json()


def refresh(p):
    n = ui.paths['/api/login']
    with p.expect_response(ORIGIN+'/api/state') as result:
        p.reload()
    ui.phase(p, 'online')
    s = result.value.json()
    assert ui.paths['/api/login'] == n and s['ready']
    p.locator(f'#world[data-player="{s["world"]["player"]["id"]}"]').wait_for()
    return s


def offline(p):
    prior = ui.paths.copy()
    p.context.set_offline(True)
    p.locator('main[data-sync="waiting"]').wait_for()
    p.wait_for_timeout(1800)
    with p.expect_response(ORIGIN+'/api/state') as response:
        p.context.set_offline(False)
    ui.phase(p, 'online')
    assert ui.paths['/api/login'] == prior['/api/login']
    assert ui.paths['/api/events'] > prior['/api/events']
    return response.value.json()


def move(p, x, y):
    if p.locator('#world').get_attribute('data-cell') != f'{x},{y}':
        p.locator('#path-x').fill(str(x))
        p.locator('#path-y').fill(str(y))
        click(p, '#path-go', 'move')
    p.locator(f'#world[data-cell="{x},{y}"][data-moving=false]').wait_for(timeout=90000)


class Run:
    def __init__(self, browser, peer_map=False):
        self.peer_map = peer_map
        self.leaving = None
        self.map_checks = []
        self.browser = browser
        self.private = set()
        self.pages = {}
        self.frames = 0
        self.latest = {}
        self.violations = []
        self.settled = set()

    def inspect_text(self, raw):
        if any(value in raw for value in self.private):
            self.violations.append('private value in observer projection')

    def frame(self, key, message):
        raw = message['data']
        s = json.loads(raw)['state']
        if key == 'C':
            self.frames += 1
            self.inspect_text(raw)
            if s['ready']:
                try:
                    check_public(s)
                except (AssertionError, KeyError, TypeError):
                    self.violations.append('observer projection outside whitelist')
        if s['ready']:
            self.latest[key] = s
            for r in s['receipts']:
                if r.get('result', '').startswith('交易完成 ') and r['request_id'] not in self.settled:
                    self.settled.add(r['request_id'])
                    log('stream', player=key, receipt=r, event=s['last_event_id'])

    def open(self, key, expected=None):
        p = self.pages[key] = ui.open_page(self.browser)
        stream = p.context.new_cdp_session(p)
        stream.send('Network.enable')
        stream.on('Network.eventSourceMessageReceived', lambda e: self.frame(key, e))

        def track(r, response=None):
            path = r.url.removeprefix(ORIGIN+'/api/')
            if path not in ('trade', 'party', 'game', 'move', 'social', 'characters/select', 'logout'):
                return
            data = r.post_data_json
            if key != 'C' and data.get('request_id'):
                self.private.add(data['request_id'])
            fields = {k: data[k] for k in ('action', 'request_id', 'target', 'key', 'trade_version',
                      'offer', 'epoch', 'entry_generation', 'asset_version') if k in data}
            log('response' if response else 'submit', player=key, path=path,
                status=response.status if response else None, **fields)

        p.on('request', track)
        p.on('response', lambda r: track(r.request, r))
        def dialog(d):
            leave = self.leaving == key and d.message == '确认退出当前队伍？'
            if leave or d.message.startswith('最终确认本次交易？'):
                d.accept()
            else:
                d.dismiss()
        p.on('dialog', dialog)
        roles = ui.login(p, key)
        name = ui.NAMES['ABC'.index(key)]
        if expected is None:
            assert not roles
            cid = ui.create(p, 'ABC'.index(key))
        else:
            role, = roles
            assert role['id'] == expected and role['name'] == name
            cid = role['id']
        p.locator('#character-selection label').filter(has_text=name).click()
        with p.expect_response(ORIGIN+'/api/characters/select') as result:
            ui.click(p, '进入游戏')
        assert result.value.status == 202
        ui.phase(p, 'online')
        p.locator(f'#world[data-player="{cid}"]').wait_for()
        p.locator('#social-toggle').wait_for()
        log('entered', player=key, cid=cid)
        return p, cid

    def third(self, label, x):
        c = self.pages['C']
        start = self.frames
        move(c, x, 110)
        c.locator('#trade-toggle').click()
        c.locator('#trade-panel').wait_for()
        v = social(c)
        assert not v['party']['id'] and not v['party']['members'] and not v['team']
        t = v['trade']
        assert t['phase'] == 'idle' and not t['history'] and not t['sides']
        assert not c.locator('#trade-panel [data-side],#trade-history details,#party-body [data-member]').count()
        self.inspect_text(json.dumps(v, ensure_ascii=False))
        self.inspect_text(c.content())
        assert self.frames > start and not self.violations
        assert len(self.latest['C']['world']['entities']) == 2
        ui.shot(c, 'observer-'+label)
        c.locator('#trade-close').click()
        log('observer-'+label, frames=self.frames-start, checked=len(self.private))

    def markers(self, label, key, expected, zone='057'):
        if not self.peer_map:
            return
        p = self.pages[key]
        p.bring_to_front()
        p.locator(f'#world[data-map="{zone}"][data-moving=false]').wait_for()
        view = social(p)
        team = view['party']
        visible = set(p.locator('#nearby-players [data-peer]').evaluate_all('xs=>xs.map(x=>x.dataset.peer)'))
        allowed = {m['id'] for m in team['members'] if m['online'] and m['map']==zone
                   and m['id'] != team['self']} if view['team'] else set()
        assert visible & allowed == set(expected), (key,label,visible,allowed,expected)
        if key == 'C':
            self.inspect_text(json.dumps(view,ensure_ascii=False))
            assert not team['id'] and not team['members'] and not self.violations
        if label == 'left':
            assert p.locator('#minimap-panel').is_visible()
        elif p.locator('#minimap-panel').is_hidden():
            p.locator('#minimap-toggle').click()
        canvas = p.locator('#minimap-canvas')
        target = f'同屏队友 {len(expected)} 人'
        query = f'[aria-label*="{target}"]' if expected else ':not([aria-label*="同屏队友"])'
        p.locator('#minimap-canvas'+query).wait_for()
        legend = p.locator('#minimap-legend').inner_text()
        aria = canvas.get_attribute('aria-label')
        assert all((target in text if expected else '同屏队友' not in text) for text in (legend,aria))
        assert team['id'] == '' or team['id'] not in legend+aria
        # 057 native atlas, exact projection of (91,110) at the town meeting point.
        # Count only the new #63aeff strokes. Compare with the same scene before joining.
        blue = canvas.evaluate("""c=>{
            const x=Math.trunc((91+110+1)*32*278/16384)*c.width/280;
            const y=(Math.trunc((110-91+1)*16*139/8192)+68)*c.height/140;
            const bytes=c.getContext('2d').getImageData(x-12,y-12,25,25).data;
            let n=0;
            for(let i=0;i<bytes.length;i+=4)if(bytes[i]===99&&bytes[i+1]===174&&bytes[i+2]===255)n++;
            return n;
        }""") if zone == '057' else None
        if blue is not None:
            if label == 'before':
                self.blue[key] = blue
            if expected:
                assert blue > self.blue[key], (label,key,blue)
            else:
                assert blue <= self.blue[key], (label,key,blue)
        if key == 'C':
            self.inspect_text(p.content())
            assert not self.violations
        canvas.screenshot(path=ui.ART/f'map-{label}-{key}.png')
        if label == 'settled':
            p.evaluate("""()=>{
                const panel=document.querySelector('#minimap-panel'), c=document.querySelector('#minimap-canvas');
                const states=[], trace={closed:panel.hidden, states};
                function record(label) {
                    const value=label.includes('同屏队友');
                    if(states.at(-1)!==value) states.push(value);
                }
                record(c.getAttribute('aria-label'));
                const watch=new MutationObserver(records=>{
                    for(const r of records){
                        if(r.target===panel)trace.closed=true;
                        else record(r.oldValue || '');
                    }
                    record(c.getAttribute('aria-label') || '');
                });
                watch.observe(panel,{attributes:true,attributeFilter:['hidden']});
                watch.observe(c,{attributes:true,attributeFilter:['aria-label'],attributeOldValue:true});
                window.__w08End=()=>{
                    watch.disconnect();
                    trace.same=panel===document.querySelector('#minimap-panel') &&
                        c===document.querySelector('#minimap-canvas');
                    delete window.__w08End;
                    return trace;
                };
            }""")
        trace = p.evaluate('()=>window.__w08End()') if label=='left' else None
        if trace is not None:
            verify_departure(key, trace)
        self.map_checks.append(dict(label=label,player=key,zone=zone,visible=len(visible),
                                    eligible=len(expected),blue=blue,departure=trace))
        log('peer-map', **self.map_checks[-1])
        if label != 'settled':
            p.locator('#minimap-toggle').click()

    def roster_maps(self, label, ids, joined):
        if not self.peer_map:
            return
        if label == 'before':
            self.blue = {}
        for key in 'ABC':
            p = self.pages[key]
            if p.locator('#trade-panel').is_visible():
                p.locator('#trade-close').click()
            p.locator('#world[data-peers="2"]').wait_for()
            other = 'B' if key == 'A' else 'A'
            self.markers(label,key,[ids[other]] if joined and key != 'C' else [])

    def departure(self, ids, saved):
        if not self.peer_map:
            return
        self.roster_maps('settled',ids,True)
        b = self.pages['B']
        b.locator('#party-toggle').click()
        self.leaving = 'B'
        try:
            body = click(b, '#party-body [data-action=leave]', 'party')
            assert body['action']=='leave'
        finally:
            self.leaving = None
        b.locator('#party-title').filter(has_text='组队').wait_for()
        b.locator('#party-close').click()
        a = self.pages['A']
        a.locator('#party-toggle').click()
        a.locator('#party-title').filter(has_text='1 / 6').wait_for()
        a.locator('#party-close').click()
        self.roster_maps('left',ids,False)
        for k in 'AB':
            now = refresh(self.pages[k])
            assert now['epoch']==saved[k]['epoch'] and assets(now)==assets(saved[k])
        log('peer-map-left', unchanged=True)

    def diagnostics(self):
        for key, p in self.pages.items():
            if p.is_closed() or not p.locator('#world').is_visible():
                continue
            ui.shot(p, 'failure-'+key)
            if key in self.latest:
                save('failure-'+key, compact(self.latest[key]))


def group(run, a, b, c, ids):
    for p in (a, b, c):
        p.locator('#world[data-map="057"][data-peers="2"]').wait_for()
    run.roster_maps('before', ids, False)
    for p in (a, b):
        p.locator('#party-toggle').click()
    click(a, '#party-body [data-action=create]', 'party')
    click(a, f'#party-body [data-action=invite][data-target="{ids["B"]}"]', 'party')
    click(b, '#party-body [data-action=accept]', 'party')
    for p in (a, b):
        p.locator('#party-title').filter(has_text='2 / 6').wait_for()
        p.locator('#party-close').click()
    v = social(a)
    assert {m['id'] for m in v['party']['members']} == {ids['A'], ids['B']}
    run.private.add(v['party']['id'])
    for channel in ('team', 'private'):
        msg = '并肩出发'+secrets.token_hex(8)
        run.private.add(msg)
        for p in (a, b):
            p.locator('#social-toggle').click()
            p.locator('#social-chat').click()
        a.locator('#social-channel').select_option(channel)
        if channel == 'private':
            a.locator('#chat-recipient').fill(ui.NAMES[1])
        a.locator('#chat-text').fill(msg)
        click(a, '#chat-send', 'social')
        b.locator('#chat-messages p').filter(has_text=msg).wait_for()
        for p in (a, b):
            p.locator('#social-close').click()
    log('party', party=v['party']['id'])
    for p in (a, b):
        game(p, 'grant-gold')
        p.locator('#economy-toggle').click()
        game(p, 'grant-supplies')
        p.locator('#economy-toggle').click()
        game(p, 'game-auto')
        game(p, 'pet-grant-2')
        pet = p.locator('#pet-list option[data-kind="2"]').get_attribute('value')
        p.locator('#pet-list').select_option(pet)
        game(p, 'pet-team')
        p.locator('#pet-list option[data-place=team]').wait_for(state='attached')
        p.locator('#quest-list').select_option('401')
        assert game(p, 'quest-submit')['action'] == 'quest_start'
    for key in 'AB':
        run.private.update(i['id'] for i in assets(run.latest[key])['bag'])
    run.third('party', 96)
    run.roster_maps('joined', ids, True)


def shards(a):
    return sum(i['qty'] for i in a['bag'] if i['kind'] == 376)


def wallet(a):
    return int(a['hero']['gold']) - a['bound']


def hunt(run, a, b, c):
    for p in (a, b):
        p.locator('#walk-destination').select_option('003')
        click(p, '#walk-start', 'move')
    for p in (a, b):
        p.locator('#world[data-map="003"][data-moving=false]').wait_for(timeout=150000)
        move(p, 40, 187)
    c.locator('#world[data-peers="0"]').wait_for()
    assert not social(c)['nearby']
    shared = 0
    for turn in range(12):
        both = [a, b] if turn % 2 == 0 else [b, a]
        before = {k: assets(run.latest[k]) for k in 'AB'}
        option = '#monster-list option[data-kind="5"]'
        a.locator(option).first.wait_for(state='attached', timeout=22000)
        enemy = a.locator(option).first.get_attribute('value')
        for p in both:
            p.locator('#monster-list').select_option(enemy)
        for p in both:
            assert game(p, 'battle-attack')['target'] == enemy
        for p in both:
            p.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached', timeout=45000)
            p.locator('#drop-list option[data-mine=true]').first.wait_for(state='detached')
        a.wait_for_timeout(350)
        after = {k: assets(run.latest[k]) for k in 'AB'}
        gp = {k: wallet(after[k])-wallet(before[k]) for k in 'AB'}
        xp = {k: int(after[k]['hero']['experience'])-int(before[k]['hero']['experience']) for k in 'AB'}
        shared += min(gp.values()) > 0
        log('kill', enemy=enemy, gp=gp, xp=xp, shards={k: shards(after[k]) for k in 'AB'},
            pets={k: after[k]['pets'] for k in 'AB'})
        assert sum(gp.values()) > 0 and min(gp.values()) >= 0
        if shared and all(shards(x) and wallet(x) >= 3 and int(x['hero']['experience']) > 0
                          for x in after.values()):
            break
    else:
        raise AssertionError('no verified joint settlement or missing individual materials')
    for k, p in zip('AB', (a, b)):
        ui.shot(p, k+'-hunt')
        save(k+'-hunt', compact(run.latest[k]))
        p.locator('#economy-toggle').click()
        p.locator('#game-bag li[data-kind="431"] button').click()
        game(p, 'item-use')
        p.locator('#world[data-map="057"][data-cell="91,110"]').wait_for()
        if p.locator('#economy-panel').is_visible():
            p.locator('#economy-toggle').click()
        p.locator('#quest-list').select_option('401')
        cmd = game(p, 'quest-submit')
        assert cmd['action'] == 'quest_finish' and cmd['target'] == '401'
        done = assets(run.latest[k])
        assert done['quests']['401'] == 2 and done['grants']['quest:401']
        assert shards(done) == shards(after[k])-1
        assert int(done['hero']['experience']) == int(after[k]['hero']['experience'])+12
        assert wallet(done) == wallet(after[k])
        ui.shot(p, k+'-401')
        if k == 'A' and run.peer_map:
            a.locator('#world[data-peers="1"]').wait_for()
            b.locator('#world[data-peers="0"]').wait_for()
            run.markers('split','A',[])
            run.markers('split','B',[],'003')
    c.locator('#world[data-peers="2"]').wait_for()
    log('quest-401', kills=turn+1, shared=shared)
    return shared


def panel(p):
    if not p.locator('#trade-panel').is_visible():
        p.locator('#trade-toggle').click()
    p.locator('#trade-panel').wait_for()


def idle(p):
    p.locator('#trade-toggle[data-active=false]').wait_for()
    t = social(p)['trade']
    assert t['phase'] == 'idle' and not t['history']


def order(run, a, b, bid, lock):
    for p in (a, b):
        panel(p)
    click(a, f'#trade-body [data-action=invite][data-target="{bid}"]', 'trade')
    key = click(b, '#trade-accept', 'trade')['key']
    run.private.add(key)
    for p, amount in ((a, 3), (b, 1)):
        p.locator('#trade-gp').fill(str(amount))
        p.locator('#trade-items input[data-kind="8344"]:disabled').first.wait_for()
        offer = click(p, '#trade-offer', 'trade')
        assert offer['key'] == key and offer['offer'] == dict(gp=amount, items=[], pets=[])
        for other in (a, b):
            row = other.locator(f'#trade-body > .trade-sides [data-side="{p.locator("#world").get_attribute("data-player")}"] b')
            row.filter(has_text=f'{amount} GP').wait_for()
    if lock:
        for p in (a, b):
            click(p, '#trade-lock', 'trade')
        for p in (a, b):
            p.locator('#trade-confirm:enabled').wait_for()
    return key


def faults_before(run, a, b, bid, before):
    key = order(run, a, b, bid, True)
    snap = offline(b)
    assert assets(snap) == assets(before['B']) and snap['epoch'] == before['B']['epoch']
    for p in (a, b):
        idle(p)
    log('locked-disconnect', key=key)
    for p in (a, b):
        panel(p)
    click(a, f'#trade-body [data-action=invite][data-target="{bid}"]', 'trade')
    # Hold an authentic UI request beyond the server's 60 s invitation window.
    b.locator('#trade-accept').wait_for()
    b.wait_for_timeout(53500)
    def delay(route):
        time.sleep(8)
        route.continue_()
    b.route(ORIGIN+'/api/trade', delay, times=1)
    with b.expect_response(ORIGIN+'/api/trade', timeout=90000) as pending:
        b.locator('#trade-accept').click(timeout=90000)
    answer = pending.value
    assert answer.status == 409 and answer.json() == {'code': 'TRADE_STALE', 'committed': False}
    for k, p in zip('AB', (a, b)):
        idle(p)
        assert assets(refresh(p)) == assets(before[k])
    log('expired-invite', request_id=answer.request.post_data_json['request_id'])


def lose_ack(p):
    lost = []
    def drop(route):
        result = route.fetch(max_redirects=0)
        body = route.request.post_data_json
        lost.append((result.status, result.json(), body))
        route.abort()
    p.route(ORIGIN+'/api/trade', drop, times=1)
    with p.expect_event('requestfailed', predicate=lambda r: r.url == ORIGIN+'/api/trade'):
        p.locator('#trade-confirm').click()
    (code, ack, body), = lost
    assert code == 200 and ack['request_id'] == body['request_id'] and body['action'] == 'confirm'
    log('lost-confirmation', request_id=body['request_id'], status=code)
    return body


def history(p, key, ids):
    panel(p)
    item = p.locator(f'#trade-history > details[data-id="{key}"]')
    item.wait_for(state='attached')
    for node in (p.locator('#trade-history'), item):
        if not node.evaluate('n=>n.open'):
            node.locator(':scope > summary').click()
    assert p.locator('#trade-history > details').count() == 1
    for k, gp in zip('AB', (3, 1)):
        item.locator(f'[data-side="{ids[k]}"] b').filter(has_text=f'{gp} GP').wait_for()
    record, = social(p)['trade']['history']
    assert record['id'] == key and len(record['sides']) == 2
    assert all(not s['items'] and not s['pets'] for s in record['sides'])
    assert {s['character_id']: s['gp'] for s in record['sides']} == {ids['A']: 3, ids['B']: 1}
    return record


def journey(run, faults):
    pairs = {k: run.open(k) for k in 'ABC'}
    ids = {k: cid for k, (_, cid) in pairs.items()}
    assert len(set(ids.values())) == 3
    save('roles', dict(ids=ids, names=ui.NAMES[:3]))
    a, b, c = [p for p, _ in pairs.values()]
    group(run, a, b, c, ids)
    shared = hunt(run, a, b, c)
    before = {k: refresh(run.pages[k]) for k in 'AB'}
    save('before', {k: compact(v) for k, v in before.items()})
    cancel = order(run, a, b, ids['B'], False)
    run.third('quoted', 91)
    click(a, '#trade-cancel', 'trade')
    for k in 'AB':
        p = run.pages[k]
        idle(p)
        assert assets(refresh(p)) == assets(before[k])
    log('cancelled', key=cancel)
    if faults:
        faults_before(run, a, b, ids['B'], before)
        run.roster_maps('recovered',ids,True)
    key = order(run, a, b, ids['B'], True)
    assert key != cancel
    run.third('locked', 96)
    ui.shot(a, 'locked')
    final = {'A': click(a, '#trade-confirm', 'trade')}
    b.locator(f'#trade-body > .trade-sides [data-side="{ids["A"]}"]').filter(has_text='已最终确认').wait_for()
    final['B'] = lose_ack(b) if faults else click(b, '#trade-confirm', 'trade')
    assert all(cmd['key'] == key for cmd in final.values())
    reference = None
    saved = {}
    for k, delta in zip('AB', (-2, 2)):
        p = run.pages[k]
        p.locator('#trade-toggle[data-active=false]').wait_for()
        record = history(p, key, ids)
        assert reference is None or reference == record
        reference = record
        ui.shot(p, k+'-receipt')
        snap = refresh(p)
        assert snap['epoch'] == before[k]['epoch']
        check_deal(before[k], snap, delta, final[k]['request_id'], key)
        assert history(p, key, ids) == record
        saved[k] = snap
    assert run.settled == {cmd['request_id'] for cmd in final.values()}
    save('saved', {k: compact(v) for k, v in saved.items()})
    log('settled', key=key, record=record)
    run.third('settled', 91)
    run.departure(ids,saved)
    observer = refresh(c)
    check_public(observer)
    run.inspect_text(json.dumps(observer, ensure_ascii=False))
    assert not run.violations and not ui.errors
    assert observer['world']['player']['experience'] == observer['world']['player']['gold'] == '0'
    assert not observer['world']['game']['bag'] and not observer['world']['game']['pets']['list']
    for p in (a, b, c):
        ui.logout(p)
        p.context.close()
    for k, delta in zip('AB', (-2, 2)):
        p, _ = run.open(k, ids[k])
        now = refresh(p)
        save(k+'-returned', compact(now))
        assert now['epoch'] > saved[k]['epoch']
        check_deal(before[k], now, delta, final[k]['request_id'], key)
        assert history(p, key, ids) == reference
        quest, = [r for r in saved[k]['receipts'] if r.get('result') and r['kind']=='game'
                  and r['version'] == before[k]['world']['game']['version']]
        assert quest in now['receipts']
        ui.shot(p, k+'-returned')
        p.locator('#trade-close').click()
        p.locator('#quest-list').select_option('401')
        assert p.locator('#quest-submit').is_disabled()
        ui.logout(p)
        p.context.close()
        log('reconciled', player=k)
    assert not ui.errors and not ui.paths['/live-connection.js']
    assert ui.paths['/api/login'] == ui.paths['/api/characters/select'] == ui.paths['/api/logout'] == 5
    assert ui.paths['/api/game'] and not run.violations
    return dict(mode='faults' if faults else 'ordinary', ids=ids, shared=shared, deal=key,
                peer_map=run.map_checks, observer_frames=run.frames, confirmations={k: v['request_id'] for k, v in final.items()})


def inspect_prior(run, prior, meta):
    assert prior.parent == OUTPUT and prior.resolve(strict=True) == prior
    previous = json.loads((prior/'run.json').read_bytes())
    assert all(meta[k] == previous[k] for k in ('origin', 'root', 'sha256', 'binary', 'cluster'))
    roles = json.loads((prior/'roles.json').read_bytes())
    ui.NAMES[:3] = roles['names']
    for k in 'ABC':
        p, _ = run.open(k, roles['ids'][k])
        snap = refresh(p)
        trade = social(p)['trade']
        save('inspection-'+k, dict(snapshot=compact(snap), history=trade['history']))
        ui.logout(p)
        p.context.close()
    return dict(mode='inspection-only', prior=str(prior))


def main():
    if not __debug__ or ROOT != Path('/Users/jun/.codex/worktrees/client-11/lrmm-web') or Path.cwd()!=ROOT:
        raise SystemExit('isolated client-11 root required, assertions enabled')
    parser = argparse.ArgumentParser()
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--origin', choices=[ORIGIN], required=True)
    parser.add_argument('--peer-map', action='store_true', help='W08 on candidates with teammate markers')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--faults', action='store_true')
    mode.add_argument('--inspect', type=Path)
    args = parser.parse_args()
    if args.inspect and args.peer_map:
        parser.error('--inspect never runs W08 or issues new party commands')
    os.umask(0o077)
    ui.BASE, ui.URL = args.origin, args.origin+'/?mode=remake'
    ui.credentials = {k: (os.environ.pop('S1_USER_'+k), os.environ.pop('S1_PASS_'+k)) for k in 'ABC'}
    assert len({u for u, _ in ui.credentials.values()}) == 3 and all(u and p for u,p in ui.credentials.values())
    for name in list(os.environ):
        if name.startswith(('PG', 'S1_', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            del os.environ[name]
    meta = guard(args.package, args.sha256)
    assert OUTPUT.resolve() == OUTPUT
    OUTPUT.mkdir(parents=True, exist_ok=True)
    ui.ART = Path(tempfile.mkdtemp(prefix='party-', dir=OUTPUT))
    print(ui.ART, flush=True)
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        run = Run(browser,args.peer_map)
        try:
            save('run', dict(meta, chrome=browser.version, platform=platform.platform(),
                 head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                 script=digest(Path(__file__)), faults=args.faults, inspect=bool(args.inspect), peer_map=args.peer_map))
            result = inspect_prior(run, args.inspect, meta) if args.inspect else journey(run, args.faults)
            assert guard(args.package, args.sha256) == meta
            save('result', result)
            print('finished', result['mode'], flush=True)
        except Exception:
            try:
                run.diagnostics()
            except Exception:
                log('diagnostics-incomplete')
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
