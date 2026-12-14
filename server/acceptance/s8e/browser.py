"""Import from the isolated restoration harness. No default service or database control."""
import json
from pathlib import Path
import secrets
import time
import sys
from importlib import reload
from types import SimpleNamespace
from unittest.mock import patch

from server.acceptance.s6 import adventure, campaign, explore, practice, reconcile
from server.acceptance.s6.browser import Play, world, ui, market, battle
from server.acceptance.s6.maps import ZONES
from server.acceptance.s7a import browser as social
from server.acceptance.s7b import browser as team
from server.acceptance.s7c import browser as rewards
from server.acceptance.s7d import browser as trading
from server.acceptance.s7e import browser as guild
from . import routes
from .timing import TripleClock, replay
from .verify import verify


class Journey(Play):
    def __init__(self, browser, folder, audit):
        self.folder, self.audit = folder, audit
        self.clock = TripleClock(folder)
        self.events = (folder/'events.jsonl').open('x', buffering=1)
        self.visited, self.counts, self.failures = set(), {}, []
        self.gates, self.crossed, self.toured = set(), set(), set()
        self.ids, self.epoch, self.contexts = [], [], []
        self.done = set()
        for i in range(3):
            p, cid = social.player(browser, i)
            self.contexts.append(p)
            self.ids.append(cid)
            self.clock.listen(p, i)
        assert len(set(self.ids)) == len({p.context for p in self.contexts}) == 3
        self.a, self.b, self.c = self.contexts
        self.pages = [self.a, self.b]  # S6 uses a pair. C stays in an independent context.
        self.logins = ui.paths['/api/login']
        assert self.logins == 3
        for i, p in enumerate(self.contexts):
            snap = world.reset(p)  # Install the observer on the first full document.
            assert snap['world']['game']['version'] == 0
            assert snap['world']['player']['id'] == self.ids[i]
            self.epoch.append(snap['epoch'])
        for p in self.contexts:
            world.wait(p, peers=2)
        self.clock.begin(self.ids)
        self.mark('fresh trio', ids=self.ids, epochs=self.epoch, chrome=browser.version)

    def snapshot(self, p=None):
        p = p or self.a
        with self.clock.excluded():
            snap = world.reset(p)
        i = self.contexts.index(p)
        assert snap['epoch'] == self.epoch[i] and snap['world']['player']['id'] == self.ids[i]
        assert ui.paths['/api/login'] == self.logins
        return snap

    def stage(self, name, fn, diagnose=None):
        if name in self.done:
            return
        while True:
            try:
                fn(self)
                assert not self.clock.bad and not ui.errors and ui.paths['/api/login'] == self.logins
            except Exception as exc:
                with self.clock.excluded():
                    self.failures.append(name)
                    self.mark('paused', stage=name, reason=type(exc).__name__)
                    if not diagnose or len(self.failures) > 15 or not diagnose(name, exc, self):
                        raise
                    fn = getattr(reload(sys.modules[fn.__module__]), fn.__name__)
                continue
            self.done.add(name)
            self.mark('stage passed', stage=name)
            return


def dismiss(p):
    for panel in ('trade', 'guild'):
        btn = p.locator('#'+panel+'-close')
        if btn.is_visible():
            btn.click()
    team.close(p)


def joint(g):
    a, b, c = g.contexts
    aid, bid, cid = g.ids
    # S7-E starts from zero, uses S7-B visible invitations, S7-C settlement
    # checks on two eligible attackers, and S7-D re-pricing after one signature.
    def observe(phase, trade):
        with g.clock.excluded():
            trading.isolated(c, [trade['id']])
            dismiss(c)
        g.mark('trade private', phase=phase)

    def trade(first, second):
        return trading.trade(first, second, inspect=observe)

    checks = SimpleNamespace(walk=rewards.walk, fight=rewards.fight, verify=rewards.verify,
                             balances=rewards.balances, settlements=g.audit.settlements)
    with patch.object(guild, 'trade', trade), patch.object(guild, 'audit', g.audit), \
            patch.object(guild, 'rewards', checks):
        deaths, record = guild.expedition(g.contexts, g.ids)
    g.record = record
    shared = [d for d in deaths if len(d['shares']) == 2]
    assert len(shared) >= 2
    g.mark('shared hunt and trade', shared=len(shared), receipts=2,
           pickups=sum(d['picks'] for d in deaths), history=record['id'])
    token = secrets.token_hex(5)
    g.team_message, g.notice, g.message = [s+token for s in ('同行', '集合', '启程')]
    team.act(c, 'leave')
    team.team_send(a, g.team_message)
    social.seen(b, g.team_message)
    with g.clock.excluded():
        team.restricted(c, [g.team_message])
    team.act(b, 'leave')
    team.act(a, 'leave')
    for p in g.contexts:
        dismiss(p)
    assert not guild.guild(a)
    a.locator('#guild-title').fill('远行'+token)
    a.locator('#guild-intro').fill('复验远行队')
    guild.submit(a, 'create')
    key = g.guild = guild.guild(a)['id']
    guild.submit(b, 'apply', key)
    guild.submit(a, 'approve', key, bid)
    guild.submit(a, 'promote', key, bid)
    g.roles = {aid:'leader', bid:'deputy'}
    guild.roles(b, key, g.roles)
    b.locator('#guild-notice').fill(g.notice)
    guild.submit(b, 'notice', key)
    guild.guild(b)
    b.locator('#guild-name').fill(ui.NAMES[2])
    guild.submit(b, 'invite', key)
    guild.submit(c, 'decline', key)
    guild.chat(a, g.message)
    guild.chat(b)
    social.seen(b, g.message)
    with g.clock.excluded():
        g.scope = permissions(g)
    g.mark('guild and isolation', roles=g.roles, outsider=cid)
    # C travels independently so S6's two-person public projection stays exact.
    g.cmd('grant-gold', c)
    g.travel('130', c)
    for p in (a, b):
        g.move(91, 110, p)
        battle.rest(p)
    g.starter_options = {i:dict(prior_gold=market.gold(p), auto=True)
                         for i, p in enumerate(g.pages)}
    g.mark('rested party', starter_balances=[o['prior_gold'] for o in g.starter_options.values()])


def permissions(g):
    scopes = []
    for p in g.pages:
        assert guild.roles(p, g.guild, g.roles)['notice'] == g.notice
        dismiss(p)
        assert trading.receipt(p, g.record['id']) == g.record
        dismiss(p)
        page = social.view(p)
        assert not page['team'] and page['guild'] and page['guild_scope']
        scopes.append(page['guild_scope'])
    guild.hidden(g.c, [g.message, g.notice, g.team_message])
    trading.isolated(g.c, [g.record['id']])
    assert not social.view(g.c)['team']
    dismiss(g.c)
    return scopes


def original_routes(g):
    for p in g.pages:
        g.walk('057', p)
        g.move(91, 110, p)
    world.check_public(g.snapshot(g.b), g.ids[0])
    # C is already visiting 130. Keep S6's pair checks for the other two circuits.
    explore.tour(g, 'starter', both=False)
    for name in ('islands', 'main'):
        explore.tour(g, name)
    if not getattr(g, 'island_gates', False):
        for p in g.pages:
            if explore.zone(p) == '057':
                g.travel('111', p)
        explore.normal(g, '111', both=True)
        for p in g.pages:
            g.travel('057', p)
        g.island_gates = True
    explore.normal(g, '057')
    required = {k for k, z in ZONES.items() if z['walk'] in ('057', '111', '130')}
    assert required <= g.visited
    assert {(k,i) for k in required for i,_ in enumerate(ZONES[k]['portals'] or [])} <= g.gates
    g.mark('base circuits', maps=len(required), exits=len(g.gates))


def frontier(g):
    """Default extension. Override with extra(g) for new level gates and quests."""
    for dest in ZONES['057']['travel']:
        if dest in ('111', '130') or dest in g.done:
            continue
        if explore.zone(g.a) == '057':
            g.travel(dest)
        explore.normal(g, dest)
        g.travel('057')
        g.done.add(dest)
    assert set(ZONES) == g.visited
    assert len(g.gates) == sum(len(z['portals'] or []) for z in ZONES.values())


def chapter_fight(g, zone, kind):
    """Fight one target, using real supplies. Never wait for a target back in town."""
    p = g.a
    before = battle.xp(p)
    started = time.monotonic()
    while time.monotonic() - started < 105:
        current = explore.zone(p)
        if current != zone:
            assert current == '057'
            g.mark('chapter return after defeat', zone=zone, xp=battle.xp(p))
            return False
        if battle.xp(p) > before:
            p.wait_for_timeout(380)
            g.counts[kind] = g.counts.get(kind,0)+1
            return True
        hp, cap = battle.health(p)
        if 0 < hp < cap*0.6 and market.count(p,4338):
            count = market.count(p,4338)
            campaign.use(g,4338)
            assert market.count(p,4338)==count-1
            g.mark('chapter potion', hp=hp, remaining=count-1)
        if not p.locator('#battle-panel').get_attribute('data-target'):
            option = p.locator(f'#monster-list option[data-kind="{kind}"]').first
            if option.count():
                battle.choose(p,kind)
                result = g.cmd('battle-attack',status=None)
                if result.get('code')=='INVALID_TARGET':
                    with p.expect_response(ui.BASE+'/api/move') as move:
                        p.locator('#battle-approach').click()
                    assert move.value.status==200
                    p.wait_for_timeout(260)
                    world.wait(p,moving='false')
                else:
                    assert not result.get('code'), result
        p.wait_for_timeout(350)
    raise AssertionError('chapter encounter timeout')


def chapter(g):
    """Optional progression on the timed character. Never wait for Lv21 or a drop."""
    p = g.a
    if campaign.level(p) < 21 or g.clock.active >= 7020 or getattr(g, 'chapter_attempted', False):
        return
    g.chapter_attempted = True
    g.walk('057')
    g.move(91,110)
    stock = market.count(p,4338)
    qty = min(20,max(0,(market.gold(p)-500)//100))
    assert qty >= 4
    campaign.buy(g,{6:qty})
    assert market.count(p,4338)==stock+qty
    g.mark('chapter supplies', count=qty, cost=100*qty)
    campaign.approach(g, 201)
    if campaign.quest(p,201)['state'] == '0':
        g.cmd('quest-submit')
    assert campaign.quest(p,201)['state'] == '1'
    if market.gold(p) >= int(campaign.skill(p,'cleave')['cost']):
        campaign.train(g,'cleave')
    zone,x,y,kind = routes.CHAPTER
    assert explore.zone(p) == zone
    g.move(x,y)
    battle.rest(p)
    if int(campaign.skill(p,'cleave')['level']):
        adventure.supply(g)
        battle.choose(p,kind)
        p.locator('#skill-list').select_option('cleave')
        result = g.cmd('skill-cast',status=None)
        assert result.get('code') in (None,'INVALID_TARGET'), result
        p.locator('#skill-status[data-casting=""]').wait_for(state='attached',timeout=4000)
        g.mark('career skill', key='cleave', action=result.get('code') or 'admitted')
    for _ in range(12):
        if g.clock.active >= 7190 or market.count(p,8624) >= 3:
            break
        if market.count(p,4338)<2 or not chapter_fight(g,zone,kind):
            break
    stock = market.count(p,8624)
    if stock >= 3 and explore.zone(p)==zone and g.clock.active < 7190:
        campaign.approach(g,201)
        xp = battle.xp(p)
        g.cmd('quest-submit')
        assert campaign.quest(p,201)['state'] == '2'
        assert market.count(p,8624) == stock-3 and battle.xp(p) > xp
    g.mark('chapter check', quest=201, state=int(campaign.quest(p,201)['state']),
           level=campaign.level(p), stock=stock, remaining=market.count(p,8624))


def late(g):
    for name, fn in [('fusion',practice.owls), ('storage',practice.service),
                     ('stations',practice.stations), ('cooldowns',practice.spell_practice)]:
        if name not in g.done:
            fn(g)
            g.done.add(name)
    a,b = g.pages
    index = 0
    while g.clock.active < 7200.1:
        chapter(g)
        if g.clock.active >= 7200.1:
            break
        start = g.clock.active
        zone,x,y,kind = routes.HUNTS[index % len(routes.HUNTS)]
        index += 1
        g.walk(zone)
        g.move(x,y)
        for _ in range(12):
            if g.clock.active >= 7200.1:
                break
            if a.locator('#quick-focus').is_enabled() and campaign.mana(a)[0] >= 7:
                g.cmd('quick-focus')
                a.locator('#skill-status[data-casting=""]').wait_for(state='attached',timeout=4000)
            campaign.fight(g,kind)
        assert g.clock.active > start and not g.clock.bad, 'no valid activity during a full hunt'
        g.mark('expedition',cycle=index,map=zone,level=campaign.level(a),xp=battle.xp(a))
        if index % len(routes.HUNTS) == 0 and g.clock.active < 7160:
            practice.service(g)
    for p in g.pages:
        g.walk('057',p)
        g.move(91,110,p)
        world.wait(p,moving='false')
    world.wait(b,peers=1,**{'peer-pets':3})
    world.check_public(g.snapshot(b),g.ids[0])
    world.check_public(g.snapshot(a),g.ids[1])
    g.mark('rendezvous',login_requests=ui.paths['/api/login'])
    ui.shot(a,'finish')


def restart_and_compare(g, restart):
    art = g.folder
    saved = [reconcile.summary(p) for p in g.contexts]
    reconcile.save(art/'before.json', saved)
    assert permissions(g) == g.scope
    rows = g.audit.reconcile(saved, art/'ledger-before.json')
    kills = g.audit.settlements(g.ids)
    assert sum(r['kills'] for r in rows.values()) == len(kills)
    assert sum(r['picks'] for r in rows.values()) > 0
    assert sum(len(d['shares']) >= 2 for d in kills) >= 2
    assert all(any(t['id'] == g.record['id'] for t in rows[cid]['trades']) for cid in g.ids[:2])
    assert not rows[g.ids[2]]['trades']
    reconcile.save(art/'kills-before.json', kills)
    assert ui.paths['/api/login'] == g.logins and not ui.errors
    old, new = restart()
    assert len(old) == len(new) == 2
    assert all(int(x) > 0 and int(y) > 0 and int(x) != int(y) for x,y in zip(old,new))
    g.mark('Go and PG restarted', before=old, after=new)
    for p in g.contexts:
        assert p.context.request.get(ui.BASE+'/api/state').status == 401
        p.reload()
        ui.phase(p, 'offline')
    restored = []
    for i,p in enumerate(g.contexts):
        assert ui.login(p, 'ABC'[i]) == [saved[i]['hero']]
        world.enter(p, ui.NAMES[i], g.ids[i], saved[i]['hero']['map'])
        restored.append(reconcile.summary(p))
        ui.shot(p, 'after-'+str(i))
        g.mark('independent login', id=g.ids[i], old_status=401)
    reconcile.save(art/'after.json', restored)
    assert restored == saved and ui.paths['/api/login'] == 6
    assert permissions(g) == g.scope
    assert rows == g.audit.reconcile(restored, art/'ledger-after.json')
    after = g.audit.settlements(g.ids)
    reconcile.save(art/'kills-after.json', after)
    assert after == kills
    for p in g.contexts:
        ui.logout(p)
    assert not ui.errors
    g.mark('balances and permissions matched', kills=len(kills))
    reconcile.save(art/'report.json', dict(visited=sorted(g.visited), exits=sorted(g.gates),
        skills=sorted(g.hits), counts=g.counts, paused=g.failures, errors=ui.errors,
        timed_logins=g.logins, relogins=ui.paths['/api/login']-g.logins))


def pause_for_review(name, exc, g):
    """Keep all three browsers on the same leases. Diagnostics never earn credit."""
    import traceback
    frames = [(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(exc.__traceback__)
              if f.filename.startswith(str(world.ROOT/'server'))]
    for i,p in enumerate(g.contexts):
        if world.screen(p).is_visible():
            ui.shot(p,f'paused-{len(g.failures)}-{i}')
    flag = g.folder/f'resume-{len(g.failures)}'
    g.mark('waiting for diagnosis', stage=name, frames=frames, flag=flag.name)
    while not flag.is_file():
        g.a.wait_for_timeout(1000)
    assert not flag.is_symlink() and flag.read_text().strip()==name
    assert ui.paths['/api/login']==g.logins and not g.clock.bad and not ui.errors
    for p in g.contexts:
        g.snapshot(p)
    return True


def run(browser, *, folder, audit, restart, extra=None, diagnose=None):
    g = Journey(browser, folder, audit)
    routes.visible(g, adventure.KEYS)
    transport = world.offline

    def offline(p, delay):
        # Avoid bridging any of the transport transition with earlier evidence.
        with g.clock.excluded():
            before = ui.paths['/api/events']
            result = transport(p, delay)
            g.mark('transport restored', delay_ms=delay, streams=ui.paths['/api/events']-before)
            return result

    with patch.object(world, 'offline', offline):
        for name, fn in [('joint', joint), ('campaign', campaign.run), ('adventure', adventure.run),
                         ('original routes', original_routes), ('new regions', extra or frontier),
                         ('practice', late)]:
            g.stage(name, fn, diagnose or pause_for_review)
    assert not ui.paths['/live-connection.js'] and not ui.errors
    assert ui.paths['/api/login'] == g.logins
    for p in g.contexts:
        g.snapshot(p)
    timing = g.clock.end(folder)
    g.mark('net time complete', duration=timing, checked=replay(folder, g.ids))
    restart_and_compare(g, restart)
    g.events.close()
    reconcile.save(folder/'verified.json', verify(folder, g.audit))


def main(*, folder, audit, restart, extra=None, diagnose=None):
    """The harness owns every process action. No fallback to server/s1 restart."""
    import os
    if not __debug__:
        raise RuntimeError('assertions are required')
    root = Path(world.ROOT).resolve()
    folder = Path(folder).resolve()
    socket = Path(audit.SOCKET).resolve(strict=True)
    assert socket.is_dir() and not socket.is_relative_to(root/'var/s1')
    assert not folder.is_relative_to(root/'var/s1') and not folder.is_relative_to(socket)
    assert all(callable(getattr(audit, k)) for k in ('accounts','reconcile','settlements','check'))
    assert callable(restart) and ui.BASE == 'http://[::1]:18874'
    assert ui.URL == ui.BASE+'/?mode=remake'
    routes.check()
    assert all(os.environ.get('S1_'+part+'_'+i) for part in ('USER','PASS') for i in 'ABC')
    assert len({os.environ['S1_USER_'+i] for i in 'ABC'}) == 3
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    ui.ART = folder
    world.main(lambda browser:run(browser, folder=folder, audit=audit, restart=restart,
                                   extra=extra, diagnose=diagnose))
