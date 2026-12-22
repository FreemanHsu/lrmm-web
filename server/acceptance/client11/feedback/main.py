"""Ordinary Chrome feedback and a separate native-tab focus pass. See README.md."""
import argparse
import json
from pathlib import Path
import platform
import re
from shutil import which
import subprocess
import tempfile
import time
import traceback

from server.acceptance.client11 import lab
from server.acceptance.client11.performance import console
from server.acceptance.client11.compat.peer import ledger
from server.acceptance.client11.desktop import run as desktop
from server.acceptance.client11.party import main as flow

ui = flow.ui
DAMAGE = re.compile(r' -[1-9]\d*(?: |$)')
PICK = re.compile(r'拾取 .+ ×[1-9]\d*')


def battle(rows, tones):
    assert not any('拾取 ' in r['result'] for r in rows)
    hits = [r for r in rows if r['request_id'].startswith('tick-') and DAMAGE.search(r['result'])]
    assert hits and len(hits)==tones, (len(hits),tones)
    return hits


def pickup(rows, tones, cmd, answer):
    one, = rows
    assert tones==1 and cmd['action']=='pickup'
    assert cmd['request_id']==one['request_id']==answer['request_id']
    assert (one['result'],one['version'])==(answer['result'],answer['version'])
    assert PICK.fullmatch(one['result']) and not DAMAGE.search(one['result'])


def check_focus(data, cid):
    assert data['logins']==1 and data['closed'] and data['same_window']
    assert data['states']==['visible','hidden','visible']
    assert data['blur'] and data['focus'] and data['armed'] and not data['background']['focused']
    assert data['background']['hidden'] and not data['background']['armed']
    assert data['background']['target']==data['target'] and not data['after']['armed']
    assert data['after']['focused'] and not data['after']['hidden']
    assert data['before']['id']==data['after']['id']==cid
    assert data['after']['entry']==data['before']['entry']
    assert data['after']['version']>=data['before']['version']
    assert data['tones']>=2 and data['muted_events'] and not data['hidden_tones']
    assert data['stopped'] and not data['automatic'] and data['attacks']==1


def wait(p, read, timeout=6):
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        value = read()
        if value:
            return value
        p.wait_for_timeout(40)
    raise AssertionError('no matching projected state')


class Watch(flow.Run):
    def __init__(self, browser):
        super().__init__(browser)
        self.receipts = {}
        self.projections = dict(A=[],B=[])
        self.tones = []
        self.writes = []

    def frame(self, key, message):
        super().frame(key,message)
        state = self.latest.get(key)
        if not state:
            return
        w = state['world']
        if key=='A':
            for row in state['receipts']:
                if row['kind']=='game' and row['character_id']==w['player']['id']:
                    old = self.receipts.setdefault(row['version'],row)
                    if old!=row:
                        self.violations.append('conflicting receipt')
            actor = dict(target_id=w['game']['target'] if not w['game']['solo'] else '',
                         pets=w['pets'],cell=w['player']['cell'])
        else:
            try:
                flow.check_public(state)
            except (KeyError, AssertionError, TypeError):
                self.violations.append('public fields')
            actor = (w['entities'] or {}).get(self.cid)
        if actor and actor['pets']:
            pet, = actor['pets']
            data = dict(map=w['map'], cell=actor['cell'],owner=actor['target_id'],pet=pet['id'],
                        target=pet['target'],position=pet['cell'],moving=pet['moving'])
            rows = self.projections[key]
            if not rows or rows[-1]!=data:
                rows.append(data)

    def bind(self, p):
        cdp = p.context.new_cdp_session(p)
        def created(event):
            if 'oscillator' in event['node']['nodeType'].lower():
                self.tones.append(time.monotonic_ns())
        cdp.on('WebAudio.audioNodeCreated', created)
        cdp.send('WebAudio.enable')
        def request(r):
            if r.url in (lab.BASE+'/api/game',lab.BASE+'/api/move'):
                cmd = r.post_data_json
                self.writes.append((cmd['action'],cmd.get('mode','')))
        p.on('request',request)
        return cdp

    def mark(self):
        return {k:len(rows) for k,rows in self.projections.items()}

    def both(self, p, mark, **fields):
        def matches():
            return all(any(all(row[k]==v for k,v in fields.items()) for row in rows[mark[who]:])
                       for who,rows in self.projections.items())
        wait(p,matches)
        flow.log('matched-owner-and-observer', **fields)

    def start(self, p):
        p.wait_for_timeout(230)
        assert p.evaluate("!document.hidden") and not p.locator('#bgm-enabled').is_checked()
        return int(p.locator('#battle-panel').get_attribute('data-version')),len(self.tones)

    def finish(self, p, start, label):
        last, count = self.start(p)
        first, prior = start
        rows = [self.receipts[v] for v in range(first+1,last+1)]
        flow.log(label, first=first,last=last,tones=count-prior,rows=rows)
        return rows,count-prior


def volume(p, watch):
    enabled, slider = p.locator('#sound-enabled'),p.locator('#sound-volume')
    assert not enabled.is_checked() and not p.locator('#bgm-enabled').is_checked()
    assert p.locator('#minimap-panel').is_hidden()
    # A close gesture has its own sound and cannot change a game asset.
    for active,value,expected in [(False,0,0),(True,0,0),(True,.5,1),(False,.5,0),(True,.5,1)]:
        slider.press('Home')
        for _ in range(round(value/.05)):
            slider.press('ArrowRight')
        assert float(slider.input_value())==value
        enabled.set_checked(active)
        start = watch.start(p)
        p.locator('#minimap-toggle').click()
        p.locator('#minimap-panel').wait_for()
        p.locator('#minimap-toggle').click()
        rows,tones = watch.finish(p,start,'close-control')
        assert not rows and tones==expected and enabled.is_checked()==active
        flow.log('volume',active=active,value=value,tones=tones)


def manual(p, watch, pet):
    p.locator('#pet-list').select_option(pet)
    p.locator('#pet-move').click()
    p.locator('#world[data-pet-move]').wait_for()
    mark = len(watch.writes)
    p.keyboard.press('Escape')
    p.locator('#pet-move[aria-pressed=false]').wait_for()
    assert not p.locator('#world[data-pet-move]').count()
    field = p.locator('#path-x')
    field.focus()
    p.keyboard.press('Escape')
    p.wait_for_timeout(350)
    assert len(watch.writes)==mark
    p.locator('#center').click()
    p.locator('#pet-move').click()
    mark = watch.mark()
    x,y = p.locator('#world').evaluate('c=>[(.5+160/c.width)*c.clientWidth,(.5-80/c.height)*c.clientHeight]')
    with p.expect_response(lab.BASE+'/api/move') as ev:
        p.locator('#world').click(position=dict(x=x,y=y))
    req = ev.value.request.post_data_json
    assert ev.value.status==200 and (req['action'],req['target'],req['x'],req['y'])==('pet_move',pet,96,110)
    watch.both(p,mark,map='057',pet=pet,cell=[91,110],position=[96,110],moving=False)
    assert p.locator('#world').get_attribute('data-cell')=='91,110'
    ui.shot(p,'directed')
    game,reply = desktop.press(p,'#pet-follow','game')
    assert game['target']==pet and reply['result']=='宠物跟随'


def engage(p, solo):
    for _ in range(5):
        enemy = desktop.amber(p)
        with p.expect_response(lab.BASE+'/api/game') as event:
            p.locator('#pet-attack' if solo else '#battle-attack').click()
        r = event.value
        req,ans = r.request.post_data_json,r.json()
        assert req['action']==('pet_attack' if solo else 'attack')
        assert req['other' if solo else 'target']==enemy
        if r.status==200:
            assert ans['request_id']==req['request_id']
            return enemy,req
        assert r.status==409 and ans==dict(code='INVALID_TARGET', committed=False)
        desktop.press(p,'#battle-approach','move')
        p.wait_for_timeout(250)
        desktop.arrive(p,'003')
        if solo:
            desktop.game(p,'pet-follow')
            p.wait_for_timeout(800)
    raise AssertionError('no reachable amber')


def hunt(p, b, watch, pet):
    assert p.locator('#game-auto').get_attribute('aria-pressed')=='false'
    p.locator('#pet-list').select_option(pet)
    mark = watch.mark()
    enemy,req = engage(p,True)
    assert req['target']==pet
    watch.both(p,mark,map='003',pet=pet,owner='',target=enemy)
    wait(p,lambda:any(r['version']>req['asset_version'] and '宠1 · ' in r['result']
                      for r in watch.receipts.values()),9)
    ui.shot(b,'observer-solo')
    desktop.game(p,'pet-follow')
    p.wait_for_function("()=>!document.querySelector('#battle-panel').dataset.target")
    n = len(watch.writes)
    p.wait_for_timeout(1400)
    assert len(watch.writes)==n and not p.locator('#battle-panel').get_attribute('data-target')
    matched = False
    for turn in range(1,21):
        if desktop.meter(p,'#battle-hud .party-card:first-child .hp')<55:
            desktop.use(p,8344)
        start = watch.start(p)
        mark = watch.mark()
        xp = desktop.meter(p,'#game-xp')
        enemy,req = engage(p,False)
        watch.both(p,mark,map='003',pet=pet,owner=enemy,target=enemy)
        p.locator(f'#monster-list option[value="{enemy}"]').wait_for(state='detached',timeout=50000)
        p.wait_for_function("x=>parseInt(document.querySelector('#game-xp').textContent.match(/[0-9]+/)[0])>x",arg=xp)
        rows,count = watch.finish(p,start,'combat-only')
        hits = battle(rows,count)
        matched |= any('击败' in r['result'] for r in rows)
        assert not p.locator('#battle-panel').get_attribute('data-target')
        drops = p.locator('#drop-list option[data-mine=true]')
        if not drops.count():
            continue
        key = drops.first.get_attribute('value')
        p.locator('#drop-list').select_option(key)
        b.locator(f'#drop-list option[value="{key}"][data-mine=false]').wait_for(state='attached')
        assert matched and hits
        ui.shot(p,'before-pickup')
        start = watch.start(p)
        cmd,answer = desktop.press(p,'#drop-pickup','game')
        assert cmd['target']==key
        for page in (p,b):
            page.locator(f'#drop-list option[value="{key}"]').wait_for(state='detached')
        rows,count = watch.finish(p,start,'manual-pickup-only')
        pickup(rows,count,cmd,answer)
        ui.shot(p,'picked')
        return dict(kills=turn,final_combat_nodes=len(hits),pickup_nodes=count,
                    pickup_request=cmd['request_id'],pickup_receipt=answer['result'])
    raise AssertionError('no owned drop to verify')


def scene(site, group):
    with ui.sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ui.CHROME, headless=False, args=['--no-proxy-server'])
        other = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        watch = Watch(chrome)
        try:
            a,cid = watch.open('A')
            watch.cid = cid
            watch.browser = other
            b,bid = watch.open('B')
            assert cid!=bid
            flow.save('roles',dict(names=ui.NAMES[:2],ids=[cid,bid]))
            a.bring_to_front()
            cdp = watch.bind(a)
            volume(a,watch)
            desktop.game(a,'grant-gold')
            a.locator('#economy-toggle').click()
            desktop.game(a,'grant-supplies')
            a.locator('#economy-toggle').click()
            desktop.game(a,'pet-grant-2')
            desktop.deploy(a)
            pet, = desktop.pet_rows(a)
            assert pet['place']=='team' and pet['slot']=='0'
            b.locator('#world[data-peer-pets="1"]').wait_for()
            manual(a,watch,pet['id'])
            for p in (b,a):
                desktop.walk(p,'003')
                desktop.move(p,'003',40,187)
            b.locator('#world[data-peer-pets="1"]').wait_for()
            result = hunt(a,b,watch,pet['id'])
            assert not any(mode=='auto' for _,mode in watch.writes)
            assert not watch.violations and not ui.errors
            assert ui.paths['/api/login']==2 and ui.paths['/api/events']>=2
            cdp.detach()
            for p in (a,b):
                ui.logout(p)
                p.context.close()
            assert ui.paths['/api/logout']==2 and not ui.errors
            assert site.check()['active']==0
            own,observer = ledger(site,[cid,bid])
            assert own['kills']>=result['kills'] and own['picks']==1 and not own['trades']
            assert not observer['kills'] and not observer['picks'] and not observer['trades']
            assert observer['map']=='003' and observer['cell']==[40,187]
            assert int(observer['experience'])==int(observer['wallet'])==0
            flow.save('scene',dict(site.proof,cluster=site.system_id,group=group,chrome=chrome.version,ids=[cid,bid],
                                   own=own,observer=observer,**result))
        except Exception:
            watch.diagnostics()
            raise
        finally:
            flow.save('public-actions',dict(projections=watch.projections,requests=watch.writes,
                                            oscillator_ns=watch.tones))
            other.close()
            chrome.close()


def native(site, group, prior):
    assert re.fullmatch('feedback-[a-z0-9_]{8}',prior)
    folder = lab.owned(lab.LAB/prior,directory=True,private=True)
    saved = json.loads(lab.owned(folder/'scene.json',private=True).read_bytes())
    assert saved['group']==group and all(saved[k]==v for k,v in site.proof.items())
    assert saved['cluster']==site.system_id
    assert ledger(site,saved['ids'])==[saved['own'],saved['observer']]
    node = which('node')
    assert node
    cid = saved['ids'][1]
    with tempfile.TemporaryDirectory(prefix='c11-chrome-') as profile:
        proc = subprocess.run([node,Path(__file__).with_name('focus.cjs')],text=True,env=lab.restricted_env(),
                              input=json.dumps(dict(origin=lab.BASE,profile=profile,cid=cid,login=ui.credentials['B'])),
                              capture_output=True,timeout=150)
    if proc.returncode or proc.stderr:
        stage = proc.stderr.strip()
        if re.fullmatch(r'[a-zA-Z0-9#._ ="\[\]>-]{1,90}',stage):
            print('Stopped at',stage)
        raise SystemExit('native Chrome probe failed, check leases and receipts before retrying')
    data = json.loads(proc.stdout)
    flow.save('focus-observations',data)
    check_focus(data,cid)
    assert site.check()['active']==0
    own,observer = ledger(site,saved['ids'])
    assert own==saved['own'] and observer['receipts']>saved['observer']['receipts']
    assert not observer['trades'] and observer['map']=='003'
    flow.save('focus',dict(prior=prior,observer=observer,result=data))


# Keep the recovery source offline. Only the named loopback fixture may supplement it.
INSTALLATIONS = tuple(n for n in lab.PINS if re.fullmatch(r'rc\d+', n) or n == 'winpc4')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',choices=INSTALLATIONS)
    parser.add_argument('group')
    parser.add_argument('mode',choices=['scene','focus'])
    parser.add_argument('--prior')
    args = parser.parse_args()
    if bool(args.prior)!=(args.mode=='focus'):
        parser.error('--prior feedback-xxxxxxxx is required for focus only')
    assert re.fullmatch('feedback(?:-[a-z0-9]+)?',args.group) and lab.BASE==flow.ORIGIN
    if console.sample() != "open":
        parser.error("A visible, unlocked desktop is required for the feedback probe.")
    site = lab.Installation(args.installation)
    assert not site.baseline['active']
    ui.BASE,ui.URL = lab.BASE,lab.BASE+'/?mode=remake'
    ui.credentials = site.players(args.group)
    assert set(ui.credentials)==set('AB') and len({u for u,_ in ui.credentials.values()})==2
    ui.ART = Path(tempfile.mkdtemp(prefix='feedback-',dir=lab.LAB))
    print(ui.ART,flush=True)
    flow.save('run',dict(site.proof,cluster=site.system_id,platform=platform.platform(),group=args.group,
                         mode=args.mode,driver=lab.digest(Path(__file__)),pipe=lab.digest(Path(__file__).with_name('focus.cjs')),
                         evidence='WebAudio events, not an acoustic test'))
    if args.mode=='scene':
        scene(site,args.group)
    else:
        native(site,args.group,args.prior)
    print('finished',args.mode,flush=True)


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            print(Path(frame.filename).name,frame.lineno,frame.name,flush=True)
        raise SystemExit(type(exc).__name__) from None
