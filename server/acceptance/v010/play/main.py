"""One ordinary Chrome login. Credentials and the isolated instance belong to the caller."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[4]
if not __debug__ or ROOT != Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web'):
    raise SystemExit('Run from the isolated worktree with assertions enabled')
sys.path.insert(0, str(ROOT))
from server.acceptance.v010.play.timing import Clock, replay
from server.acceptance.v010.play.route import Game, ui, world, campaign, market, battle, pets


def save(path, value):
    tmp = path.with_suffix('.new')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')
    tmp.replace(path)


def read(p):
    response = p.context.request.get(ui.BASE+'/api/state')
    assert response.status == 200
    body = response.json()
    assert len(body['characters']) == 1
    player, game = body['world']['player'], body['world']['game']
    return dict(cid=player['id'], epoch=body['epoch'], level=player['level'],
                role_sha256=hashlib.sha256(player['name'].encode()).hexdigest(),
                xp=int(player['experience']), gp=int(player['gold']), version=game['version'],
                zone=player['map'], cell=player['cell'], quests=game['quests']['states'],
                gear=game['economy']['gear'], bag=game['bag'], pets=game['pets']['list'],
                grants=game['grants'], points=game['points'])


def journey(browser, args, out, prior):
    clock = Clock(out)
    p = ui.open_page(browser)
    clock.listen(p)
    # open_page already made its anonymous, pre-login SSE probe.
    streams_before_login = ui.paths['/api/events']
    log = (out/'network.jsonl').open('x', buffering=1)
    def notice(r, status):
        path = urlsplit(r.url).path
        if path in ('/api/login', '/api/events', '/api/characters/select', '/api/logout') or status == 'failed':
            log.write(json.dumps(dict(epoch_seconds=time.time(), path=path, status=status))+'\n')
    p.on('response', lambda r: notice(r, r.status))
    def failed(r):
        ending = clock.file.closed and urlsplit(r.url).path=='/api/events'
        notice(r, 'closed_after_timer' if ending else 'failed')
    p.on('requestfailed', failed)
    chars = ui.login(p, 'A')
    if prior:
        assert len(chars) == 1 and chars[0]['id'] == prior['cid']
        cid = chars[0]['id']
        world.enter(p, chars[0]['name'], cid, chars[0]['map'])
    else:
        assert chars == []
        cid = ui.create(p, 0)
        world.enter(p, ui.NAMES[0], cid)
    before = read(p)
    assert cid == before['cid']
    if not prior:
        assert (before['level'], before['xp'], before['gp'], before['version']) == (1, 0, 0, 0)
        assert not before['pets'] and not before['bag'] and not before['grants']
    else:
        assert before['epoch'] > prior['epoch'] and before['version'] >= prior['version']
        assert before['xp'] >= prior['xp']
        if 'role_sha256' in prior:
            assert before['role_sha256']==prior['role_sha256']
        if before['version']==prior['version']:
            for key in ('quests','bag','gear','pets','points','gp','xp','grants'):
                assert before[key]==prior[key], key
    save(out/'initial.json', before)
    g = Game(p, clock, out)
    g.streams_before_login = streams_before_login
    clock.begin(cid)
    done = False
    try:
        g.mark('resume' if prior else 'fresh', epoch=before['epoch'])
        g.start()
        while True:
            g.progress()
            if (out/'STOP').exists():
                g.mark('stop')
                break
            if args.e2e and clock.active >= args.seconds:
                done = True
                break
            if not args.e2e and clock.active >= 14401 and g.complete():
                done = True
                break
            assert not clock.bad and ui.paths['/api/login'] == 1 and not ui.errors
            g.step()
    finally:
        clock.stop()
    after = read(p)
    save(out/'final.json', after)
    assert after['cid'] == cid and after['epoch'] == before['epoch']
    assert after['role_sha256']==before['role_sha256']
    assert (after['xp'], after['gp'], after['level']) == (battle.xp(p), market.gold(p), campaign.level(p))
    ui.shot(p, 'finish')
    if done:
        # Force a real transport loss outside the measured interval. Recovery
        # must use the same session and must not award any idle progress.
        before_streams=ui.paths['/api/events']
        before_loss=time.time()
        recovered=world.offline(p,1800)
        restored=read(p)
        assert recovered['epoch']==before['epoch'] and restored==after
        save(out/'reconnect.json',dict(start=before_loss,end=time.time(),epoch=after['epoch'],
             version=after['version'],streams=ui.paths['/api/events']-before_streams,logins=ui.paths['/api/login']))
    ui.logout(p)
    p.context.close()
    log.close()
    assert ui.paths['/api/login'] == ui.paths['/api/characters/select'] == 1
    assert ui.paths['/api/logout'] == 1 and not ui.paths['/live-connection.js'] and not ui.errors
    active = replay(out)
    result = dict(completed=done, candidate=not args.e2e, cid=cid, level=after['level'],
                  active=active, logins=1, streams=ui.paths['/api/events']-streams_before_login, resumed=bool(prior),
                  kills=g.kills, epoch=after['epoch'], version=after['version'])
    save(out/'result.json', result)
    print(json.dumps(result), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation', type=Path)
    parser.add_argument('--e2e', action='store_true')
    parser.add_argument('--seconds', type=int)
    parser.add_argument('--resume', type=Path)
    args = parser.parse_args()
    assert args.installation.is_dir() and args.installation.resolve() == args.installation
    if args.e2e:
        assert args.seconds and args.seconds > 0 and args.installation == ROOT
    else:
        assert args.seconds is None and args.installation != ROOT
        ui.BASE = 'http://[::1]:18974'
        ui.URL = ui.BASE+'/?mode=remake'
    os.umask(0o077)
    ui.credentials = {'A': (os.environ.pop('S1_USER_A'), os.environ.pop('S1_PASS_A'))}
    for key in list(os.environ):
        if key.startswith(('PG', 'S1_', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            del os.environ[key]
    base = ROOT/'var/v010'
    assert base.resolve() == base
    base.mkdir(parents=True, exist_ok=True)
    prior = None
    meta = dict(installation=str(args.installation), origin=ui.BASE)
    if not args.e2e:
        from server.acceptance.v010.recovery.observe import Guard
        catalog=json.loads((ROOT/'server/content/v010.json').read_bytes())
        package=hashlib.sha256((args.installation/'SHA256SUMS').read_bytes()).hexdigest()
        guard=Guard(args.installation,package,catalog)
        meta.update(package=package,catalog=catalog['id'],binary=guard.sig['lrmm'])
    if args.resume:
        src = args.resume
        assert src.resolve() == src and src.parent == base and src.name.startswith('play-')
        info = json.loads((src/'run.json').read_text())
        assert all(info[k] == v for k,v in meta.items())
        prior = json.loads((src/'initial.json').read_text())
        if (src/'final.json').is_file():
            prior = json.loads((src/'final.json').read_text())
    ui.ART = out = Path(tempfile.mkdtemp(prefix='play-', dir=base))
    print(out, flush=True)
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=True, args=['--no-proxy-server'])
        save(out/'run.json', dict(meta, prior=args.resume.name if args.resume else None,
                                  chrome=browser.version, pid=os.getpid(), seconds=args.seconds))
        try:
            journey(browser, args, out, prior)
            if not args.e2e:
                guard.check()
                save(out/'confirmed.json',meta)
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
