"""11B03. Visible Chrome controls on one verified client-11 installation."""
import argparse
import hashlib
import json
import re
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback
from urllib.parse import urlsplit

from server.acceptance.client11.lab import BASE, LAB, PINS, ROOT, Installation
from server.acceptance.client11.party import main as party
from server.acceptance.client11.progression.verify import MODES, compute, evidence, read, threshold, verify
from server.acceptance.client11.progression.proof import fresh_hero, saved_record
from server.acceptance.client11.extension.evidence import revision
from server.acceptance.s8e.run import ARCHIVE, digest, owned, save
from server.acceptance.v010.play.timing import Clock

OUTPUT = ROOT/'var/client11'


def restore_source(instance, folder):
    assert folder.parent==OUTPUT and re.fullmatch('progression-[a-z0-9_]{8}',folder.name)
    assert re.fullmatch('restore[1-9][0-9]*',instance.root.name)
    owned(folder, directory=True, private=True)
    prior = read(folder, 'run')
    assert prior['mode']=='seed' and read(folder, 'result')==verify(folder)
    marker = owned(LAB/(instance.root.name+'-source.json'), private=True)
    data = json.loads(marker.read_bytes())
    source = data['source']
    assert re.fullmatch('rc[1-9][0-9]*',source) and PINS[source]==data['package']
    assert source in PINS and source!=instance.root.name and LAB/source==Path(prior['installation'])
    assert data['package']==prior['package']==instance.proof['package']
    assert str(data['system_id'])==instance.system_id!=prior['system_id']
    assert ARCHIVE.fullmatch(data['archive'])
    backup = owned(LAB/source/'var/s1/candidate/backups'/data['archive'], directory=True)
    meta = json.loads(owned(backup/'metadata.json').read_bytes())
    assert data['sha256']==meta['sha256']==digest(owned(backup/'database.dump'))
    assert meta['name']==data['archive'] and meta['database']=='lrmm_s1_candidate'
    assert meta['rules_digest']==prior['rules_digest']==instance.baseline['rules_digest']
    assert meta['schema']==15 and meta['rules_version']==prior['rules_version']==instance.baseline['rules_version']
    assert meta['software_sha256']==instance.proof['binary'] and meta['manifest']==instance.proof['catalog']
    seed = read(folder, 'final')
    return dict(data, system_id=instance.system_id, source_system_id=prior['system_id'],
                seed_sha256=digest(owned(folder/'seal.json',private=True)),saved=seed['assets'], epoch=seed['epoch'], prior=folder.name)


class RouteClock(Clock):
    """Track the excluded pause before target selection without changing credit."""
    waiting = None
    waiting_seconds = 0.0
    waits = 0

    @Clock.phase.setter
    def phase(self, value):
        if value != self.phase:
            if value is None:
                self.waiting = time.monotonic()
            elif value == 'select' and self.waiting is not None:
                self.end_wait()
            else:
                self.waiting = None
        Clock.phase.fset(self, value)

    def end_wait(self):
        if self.waiting is not None:
            self.waiting_seconds += time.monotonic()-self.waiting
            self.waits += 1
            self.waiting = None


class Network:
    def __init__(self, folder):
        self.file = (folder/'network.jsonl').open('x', buffering=1)
        self.epochs = set()
        self.logins = 0
        self.bad = False

    def listen(self, p, player='primary'):
        def observe(req, event, status=None):
            if self.file.closed or not req.url.startswith(BASE+'/api/'):
                return
            path = urlsplit(req.url).path[5:]
            if path in ('social/view','config'):
                return
            # Do not read login bodies, request headers or cookies.
            data = req.post_data_json if path!='login' and req.method=='POST' else {}
            fields = {k:data[k] for k in ('action','epoch','entry_generation','request_id','asset_version','version','input_seq') if k in data}
            if player=='primary':
                if 'epoch' in fields:
                    self.epochs.add(fields['epoch'])
                if event=='request' and path=='login':
                    self.logins+=1
                if event=='failed' and path in ('move','game','party','characters/select','logout'):
                    self.bad=True
            self.file.write(json.dumps(dict(wall=time.time(), player=player, path=path, event=event,
                                            status=status, **fields))+'\n')
        p.on('request', lambda r: observe(r, 'request'))
        p.on('response', lambda r: observe(r.request, 'response', r.status))
        p.on('requestfailed', lambda r: observe(r, 'failed'))


def grouped(browser, p, route, folder, network, second):
    # s2 loaded its own instance of the s1 helper. Keep the guest's counters
    # distinct from the primary player's single-login clock.
    ui = party.ui
    assert ui is not route.ui
    ui.BASE, ui.URL = BASE, BASE+'/?mode=remake'
    ui.ART, ui.credentials = folder, {'B':second}
    b = ui.open_page(browser)
    network.listen(b, 'guest')
    assert ui.login(b,'B')==[]
    bid = ui.create(b,1)
    route.world.enter(b,ui.NAMES[1],bid)
    guest = party.refresh(b)
    assert guest['world']['player']['id']==bid
    aid = route.world.state(p)['player']
    for page in (p,b):
        page.locator('#world[data-peers="1"]').wait_for()
        page.locator('#party-toggle').click()
    party.click(p,'#party-body [data-action=create]','party')
    party.click(p,f'#party-body [data-action=invite][data-target="{bid}"]','party')
    party.click(b,'#party-body [data-action=accept]','party')
    for page in (p,b):
        page.locator('#party-title').filter(has_text='2 / 6').wait_for()
    group = party.social(p)['party']
    assert group['leader']==aid and {m['id'] for m in group['members']}=={aid,bid}
    route.ui.shot(p,'party')
    for page in (b,p):
        page.once('dialog', lambda d: d.accept() if d.message=='确认退出当前队伍？' else d.dismiss())
        if page==p:
            page.locator('#party-title').filter(has_text='1 / 6').wait_for()
        party.click(page,'#party-body [data-action=leave]','party')
        page.locator('#party-body [data-action=create]').wait_for()
        assert not party.social(page)['party']['id']
        page.locator('#party-close').click()
    ui.logout(b)
    b.context.close()
    assert not ui.errors and ui.paths['/api/login']==1
    save(folder/'party.json',dict(group=group['id'], leader=aid, guest=bid,
         guest_epoch=guest['epoch'], disbanded=True))


def connected(p, route, initial, folder):
    ui, world = route.ui, route.world
    started = time.time()
    prior = ui.paths['/api/events']
    again = world.reset(p)
    refresh = ui.paths['/api/events']-prior
    prior = ui.paths['/api/events']
    back = world.offline(p,1800)
    reconnect = ui.paths['/api/events']-prior
    for s in (again, back):
        assert s['epoch']==initial['epoch'] and party.assets(s)==party.assets(initial)
    assert ui.paths['/api/login']==1 and refresh>0 and reconnect>0
    save(folder/'connection.json',dict(epoch=initial['epoch'], login_count=1,
         refresh=refresh, reconnect=reconnect, started=started, ended=time.time()))


def play(p, route, mode, initial, folder, network, streams):
    clock = RouteClock(folder)
    ui = route.ui
    clock.listen(p)
    clock.begin(initial['world']['player']['id'])
    from ..calendarcheck.capture import MaterialCapture
    class Journey(MaterialCapture, route.Game):
        def mark(self, event, **data):
            if event=='anchor_retry':
                self.clock.end_wait()
            super().mark(event, **data)

    g = Journey(p,clock,folder)
    g.streams_before_login=streams
    finished = False
    try:
        g.mark('start', mode=mode, epoch=initial['epoch'])
        g.start()
        template = MODES[mode]
        if template:
            g.equip(5911+template)
        assert p.locator(f'#gear-list [data-kind="{5911+template}"]').count()
        while True:
            g.progress()
            assert not clock.bad and not network.bad and not ui.errors
            assert ui.paths['/api/login']==network.logins==1 and network.epochs=={initial['epoch']}
            if (folder/'STOP').exists():
                g.mark('stop')
                break
            if ((mode=='restored' and clock.active>=7200) or (mode=='lv50' and g.level>=50)
                    or (template and g.level>=3)):
                quests = {i:g.state(i) for i in route.QUESTS}
                team = sum(int(x['hp'])>0 for x in g.team())
                if threshold(mode, g.level, clock.active, quests, team):
                    finished = True
                    break
            g.step()
    finally:
        clock.stop()
        save(folder/'waits.json',dict(preselect_seconds=clock.waiting_seconds, selections=clock.waits))
        g.events.close()
        g.levels.close()
    return finished


def journey(browser, route, args, folder, network, proof, players):
    mode = args.mode
    ui, world = route.ui, route.world
    ui.ART, ui.BASE, ui.URL = folder, BASE, BASE+'/?mode=remake'
    template = MODES[mode]
    ui.credentials = {'A':players['ABCD'[template]]}
    p = ui.open_page(browser)
    network.listen(p)
    streams = ui.paths['/api/events']
    roles = ui.login(p,'A')
    if proof:
        role, = roles
        assert role==proof['saved']['hero']
        cid = role['id']
        name = role['name']
    else:
        assert roles==[]
        cid = ui.create(p,template)
        name = ui.NAMES[template]
    world.enter(p,name,cid)
    initial = world.reset(p)
    assert initial['world']['player']['id']==cid
    fresh_hero(initial['world']['player'],template)
    save(folder/'initial.json', party.compact(initial))
    if proof:
        assert initial['epoch']==proof['epoch']+1 and party.assets(initial)==proof['saved']
        grouped(browser,p,route,folder,network,players['B'])
    else:
        assert initial['epoch']==1 and initial['world']['game']['version']==0
    if mode=='seed':
        route.battle.command(p,'grant-gold')
        route.market.panel(p)
        route.battle.command(p,'grant-supplies')
        route.market.panel(p,False)
        completed=True
    else:
        connected(p,route,initial,folder)
        completed=play(p,route,mode,initial,folder,network,streams)
    ui.shot(p,'finish')
    end = world.reset(p)
    save(folder/'final.json', party.compact(end))
    assert end['epoch']==initial['epoch'] and end['world']['player']['id']==cid
    with p.expect_response(BASE+'/api/logout') as event:
        ui.logout(p)
    reply = event.value
    assert reply.status==200
    saved = saved_record(party.compact(end),end['version'],reply.request.post_data_json,reply.json())
    save(folder/'saved.json',saved)
    p.context.close()
    assert not ui.errors and not ui.paths['/live-connection.js']
    assert ui.paths['/api/login']==ui.paths['/api/characters/select']==ui.paths['/api/logout']==1
    return completed


def owner(player):
    return hashlib.sha256(player.encode()).hexdigest()


def account(site, player, *, prior=None):
    # Only the fingerprint enters SQL, never a password, cookie or account name.
    fp = owner(player)
    row, = site.query(f"""SELECT json_build_object(
        'epoch',l.epoch,'released',l.expires_at IS NULL,
        'actors',(SELECT count(*) FROM characters WHERE account=l.account),
        'cid',c.id::text,'assets',a.state->'version',
        'logout',(SELECT json_build_object('request_id',r.request_id,'saved_version',r.version)
                  FROM receipts r WHERE r.account=l.account AND r.epoch=l.epoch AND r.kind='logout'))
        FROM login_leases l LEFT JOIN characters c ON c.account=l.account
        LEFT JOIN character_assets a ON a.character_id=c.id
        WHERE NOT l.disabled AND encode(sha256(convert_to(l.account,'UTF8')),'hex')='{fp}'""")
    expected = dict(epoch=0,released=True,actors=0,cid=None,assets=None,logout=None)
    if prior:
        saved = read(prior,'saved')
        assert fp==read(prior,'run')['owner']
        expected.update(epoch=saved['epoch'],actors=1,cid=saved['cid'],assets=saved['asset_version'],
                        logout={k:saved[k] for k in ('request_id','saved_version')})
    assert row==expected,'wrong actor, prior login, unreleased lease or unconfirmed save'
    return fp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('installation')
    ap.add_argument('group')
    ap.add_argument('mode', choices=MODES)
    ap.add_argument('--prior', type=Path)
    args = ap.parse_args()
    assert bool(args.prior)==(args.mode=='restored')
    instance=Installation(args.installation)
    assert instance.baseline['rules_digest']==revision(instance.baseline['rules_version'],instance.proof['catalog'])['digest']
    assert re.fullmatch('[a-z][a-z0-9-]*',args.group) and not re.fullmatch('source|high[0-9]+|perf',args.group)
    if args.mode=='seed':
        assert re.fullmatch('rc[1-9][0-9]*',args.installation)
    proof=restore_source(instance,args.prior) if args.prior else None
    players=instance.players(args.group)
    assert set(players)==set('AB' if args.mode in ('seed','restored') else 'ABCD')
    assert len({pair[0] for pair in players.values()})==len(players)
    assert all(len(pair)==2 and all(isinstance(v,str) and v for v in pair) for pair in players.values())
    player = players['ABCD'[MODES[args.mode]]][0]
    identity = account(instance,player,prior=args.prior)
    if args.mode in ('seed','restored'):
        account(instance,players['B'][0])
    for k in list(os.environ):
        if k.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[k]
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='progression-'))
    print(folder,flush=True)
    from server.acceptance.v010.play import route
    with route.ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=route.ui.CHROME,headless=True,args=['--no-proxy-server'])
        network=Network(folder)
        try:
            save(folder/'run.json',dict(instance.proof, mode=args.mode, chrome=browser.version,
                platform=platform.platform(), script=digest(Path(__file__)), route=digest(Path(route.__file__)),
                owner=identity,rules_version=instance.baseline['rules_version'],
                rules_digest=instance.baseline['rules_digest'], system_id=instance.system_id,
                material_capture=digest(Path(__file__).parents[1]/'calendarcheck/capture.py'),
                scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')},
                head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            if proof:
                save(folder/'restore.json',proof)
            completed=journey(browser,route,args,folder,network,proof,players)
        except Exception:
            for i, context in enumerate(browser.contexts):
                for p in context.pages:
                    if not p.is_closed() and p.locator('#world').is_visible():
                        route.ui.shot(p,'failure-'+str(i))
            raise
        finally:
            network.file.close()
            browser.close()
    instance.check()
    assert account(instance,player,prior=folder)==identity
    save(folder/'confirmed.json', dict(instance.proof, system_id=instance.system_id))
    if completed:
        result=compute(folder)
        save(folder/'result.json', result)
        save(folder/'seal.json',evidence(folder))
        assert verify(folder)==result
        print(json.dumps(result,ensure_ascii=False),flush=True)
    else:
        save(folder/'stopped.json',dict(completed=False))
        print('stopped, no credit',flush=True)


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name, frame.lineno, frame.name)
        raise SystemExit(type(exc).__name__) from None
