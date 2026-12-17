"""Additional 11D01 trial after independent recovery and checkpoint comparison."""
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from server.acceptance.v010.recovery.observe import Guard
from server.acceptance.v010.workshop.main import (
    Early, Journal, current, ui, world, battle, market, pets)


def run(browser, guard):
    p = world.page(browser)
    ui.login(p, 'A', 401)
    assert ui.login(p, 'A') == []
    cid = ui.create(p, 0)
    world.enter(p, ui.NAMES[0], cid)
    assert not pets.roster(p) and not market.gold(p) and not battle.xp(p)
    g = Early(p, Journal(), ui.ART)
    try:
        g.start()
        g.submit(401)
        assert g.state(401) == 1 and market.count(p, 376) == 0
        while not any(r['kind']=='5' for r in pets.roster(p)):
            g.progress()
            assert g.kills < 25 and not ui.errors
            g.hunt('003', 40, 187, 5)
        kills = g.kills
        assert g.counts[5] == kills and market.count(p, 376) > 0
        egg, = [r for r in current(p)['pets']['list'] if r['kind']==5]
        assert not egg.get('bound') and egg['place']=='pocket'
        g.deploy()
        assert pets.byid(p, egg['id'])['place']=='team'
        ui.shot(p, 'amber-team')
        for _ in range(24):
            g.progress()
            g.hunt('003', 27, 182, 85, 149, 201, 252)
            pet, = [r for r in current(p)['pets']['list'] if r['id']==egg['id']]
            if (pet['level'],pet['xp']) > (egg['level'],egg['xp']):
                break
        else:
            raise AssertionError('no pet growth')
        g.go('057',91,110)
        shards = market.count(p,376)
        before = battle.xp(p)
        g.submit(401)
        assert market.count(p,376) == shards-1 and battle.xp(p) == before+12
        saved = current(p)
        assert g.state(401) == 2 and saved['grants']['quest:401']
        assert any(r['kind']==5 for r in saved['pets']['dex']['pets'])
        assert pet.get('iv',0)==egg.get('iv',0)
        ui.logout(p)
        p.context.close()
        guard.check()
        p = world.page(browser)
        role, = ui.login(p, 'A')
        assert role['id']==cid
        world.enter(p, ui.NAMES[0], cid)
        loaded = current(p)
        for k in ('version','grants','bag','points'):
            assert loaded[k]==saved[k]
        for k in ('dex','list','pity'):
            assert loaded['pets'][k]==saved['pets'][k]
        p.locator('#quest-list').select_option('401')
        assert p.locator('#quest-submit').is_disabled() and p.locator('#grant-gold').is_disabled()
        assert pets.byid(p, egg['id'])['place']=='team'
        ui.shot(p, 'returned')
        ui.logout(p)
        assert not ui.errors
        return dict(amber_kills=kills, other_kills=g.kills-kills, shards=shards, paid=1,
                    pet_xp_before=egg['xp'], pet_xp_after=pet['xp'], iv=pet.get('iv',0),
                    pet_level_before=egg['level'], pet_level_after=pet['level'],
                    version=loaded['version'], binary=guard.sig['lrmm'])
    finally:
        g.events.close()
        g.levels.close()


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('requires assertions')
    os.umask(0o077)
    root = Path(sys.argv[1])
    assert re.fullmatch(r'/private/tmp/lrmm-recovery-[a-zA-Z0-9_-]{8}',str(root))
    package = sys.argv[2]
    guard = Guard(root,package,json.loads((ROOT/'server/content/v010.json').read_bytes()))
    ui.BASE='http://[::1]:18974'
    ui.URL=ui.BASE+'/?mode=remake'
    ui.credentials={'A': (os.environ.pop('S1_USER_A'),os.environ.pop('S1_PASS_A'))}
    ui.ART=Path(tempfile.mkdtemp(prefix='amber-',dir=ROOT/'var/v010'))
    print(ui.ART, flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            result = run(browser,guard)
        finally:
            browser.close()
    guard.check()
    result['package']=package
    (ui.ART/'report.json').write_text(json.dumps(result)+'\n')
    print(result,flush=True)
