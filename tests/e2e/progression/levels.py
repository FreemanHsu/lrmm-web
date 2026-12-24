"""S8-B and S8-C. Six synthetic characters, three isolated Chrome contexts, no time credit."""
import json
import os
from pathlib import Path
import secrets
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.windows import panels
from tests.integration import audit
from tests.e2e.pets import browser as pets
from tests.e2e.campaign import campaign, reconcile
from tests.e2e.social.browser import probe, view
from tests.e2e.party import browser as party
from tests.e2e.rewards.browser import settlements, balances


battle, market, ui, world = pets.battle, pets.market, pets.ui, pets.world
SKILLS = ('cleave', 'siphon', 'pierce', 'renewal')
PLAN = (
    ((30, 0, '082', 102, 212, 8368, 262), (70, 1, '087', 101, 218, 8413, 266),
     (125, 2, '074', 101, 421, 6253, 6245)),
    ((180, 3, '094', 102, 1911, 6287, 6300), (180, 0, '094', 102, 1911, 6284, 6300),
     (200, 1, '245', 102, 2035, 6307, 6300)),
)


def private_accounts(path):
    path = Path(path)
    assert path.is_absolute() and path.resolve(strict=True) == path
    assert path.is_relative_to(ROOT/'var/s8') and path.name == 'accounts.json'
    with os.fdopen(os.open(path, os.O_RDONLY|os.O_NOFOLLOW), 'rb') as f:
        st = os.fstat(f.fileno())
        assert stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600
        assert st.st_uid == os.getuid() and st.st_nlink == 1 and st.st_size < 4096
        data = json.load(f)
    assert len(data) == 3 and len({r['account'] for r in data}) == 3
    assert all(set(r) == {'account','password','ids'} and r['account'].startswith('high_')
               and len(r['ids']) == 2 and r['password'] for r in data)
    assert len({cid for r in data for cid in r['ids'] if cid.isascii() and cid.isdecimal()}) == 6
    return data


def snapshot(p):
    response = p.context.request.get(ui.BASE+'/api/state')
    assert response.status == 200
    return response.json()


def deny(p, action, target, expected):
    snap = snapshot(p)
    body = {k:snap[k] for k in ('epoch','version','entry_generation')}
    body.update(action=action, target=str(target), asset_version=snap['world']['game']['version'],
                request_id=secrets.token_hex(16))
    assert probe(p,'game',body,409)['code'] == expected
    assert snapshot(p)['world']['game']['version'] == body['asset_version']


def cmd(p, control, *, range_check=False):
    for _ in range(6):
        result = battle.command(p, control, None)
        code = result.get('code')
        if code == 'STALE_ASSETS':
            p.wait_for_timeout(250)
            continue
        if range_check and code == 'INVALID_TARGET':
            return False
        assert not code, (control, code)
        return True
    raise AssertionError('stale command '+control)


def arrive(p, zone, cell=None):
    target = f'#world[data-map="{zone}"][data-moving=false]'
    if cell:
        target += f'[data-cell="{cell[0]},{cell[1]}"]'
    p.locator(target).wait_for(timeout=240000)
    assert zone in p.locator('#position').inner_text()
    assert p.locator('#world').evaluate("""c=>new Set(new Uint32Array(
      c.getContext('2d').getImageData(0,0,c.width,c.height).data.buffer)).size>500""")
    world.record('arrival', zone=zone, layer=world.state(p)['layer'], cell=world.state(p)['cell'])


def go(p, zone):
    if world.state(p)['map'] != zone:
        world.nav(p, zone)
    arrive(p, zone)


def move(p, x, y):
    row = world.state(p)
    if row['cell'] == f'{x},{y}':
        return
    market.fill(p,'path-x',x)
    market.fill(p,'path-y',y)
    with p.expect_response(ui.BASE+'/api/move') as result:
        p.locator('#path-go').click()
    assert result.value.status == 200
    arrive(p, row['map'], (x,y))


def travel(p, dest):
    origin = world.state(p)['map']
    src = snapshot(p)['world']['travel']
    move(p, *src['cell'])
    before = market.gold(p)
    panels(p,'map')
    p.locator('#travel-list').select_option(dest)
    cmd(p, 'travel-submit')
    arrive(p, dest)
    assert market.gold(p) == before - src['cost']
    world.record('station', origin=origin, destination=dest, fare=src['cost'])


def shop(p, cell):
    move(p,*cell)
    if not panels(p, 'shop'):
        market.panel(p)
        p.locator('#shop-open').click()
    p.locator('#shop-tier').select_option('1')
    before = market.gold(p)
    counts = [market.count(p,k) for k in (4338,4339)]
    for slot in (6,7):
        market.fill(p,f'shop-buy input[data-slot="{slot}"]',2)
    cmd(p, 'buy-submit')
    assert [market.count(p,k) for k in (4338,4339)] == [n+2 for n in counts]
    assert market.gold(p) == before-180
    market.panel(p,False)
    world.record('field supplies', zone=world.state(p)['map'], cost=180)


def use(p, kind):
    market.panel(p)
    n = market.count(p,kind)
    market.choose(p,kind)
    cmd(p,'item-use')
    assert market.count(p,kind) == n-1
    market.panel(p,False)


def equip(p, spec):
    level, template, zone, layer, kind, weapon, armor = spec
    world.wait(p, map=zone, layer=layer, pets=3)
    assert campaign.level(p)==level
    assert len([q for q in pets.roster(p) if q['place']=='team' and int(q['level'])==level]) == 3
    assert market.gold(p)==25000 and p.locator('#game-auto').get_attribute('aria-pressed')=='false'
    market.panel(p)
    for k in (weapon, armor):
        market.choose(p,k)
        cmd(p,'item-equip')
    market.panel(p,False)
    cmd(p,'game-auto')
    panels(p,'skills')
    options = p.locator('#skill-list option').evaluate_all('a=>a.map(n=>n.value)')
    assert set(options).intersection(SKILLS) == {SKILLS[template]}
    for key, rank in [(SKILLS[template],1+(level>=60)+(level>=120)),('nova',1)]:
        p.locator('#skill-list').select_option(key)
        for i in range(1,rank+1):
            cmd(p,'skill-learn')
            assert int(campaign.skill(p,key)['level'])==i
    g = snapshot(p)['world']['game']
    assert (g['weapon'],g['armor'])==(weapon,armor)
    assert all(it['bound'] for it in g['economy']['gear'].values())
    world.record('boundary', level=level, template=template, skill=SKILLS[template], target=kind)
    ui.shot(p,f'level-{level}-{template}')
    panels(p)
    if zone=='094':
        p.locator('#minimap-toggle').click()
        p.locator('#minimap-canvas').wait_for()
        assert '094' in p.locator('#minimap-map-name').inner_text()
        ui.shot(p,'minimap-094')
        p.locator('#minimap-toggle').click()


class Characters:
    def __init__(self, pages, accounts, slot):
        self.pages = pages
        self.ids = [r['ids'][slot] for r in accounts]
        self.deaths = {}
        self.slot = slot
        self.group = ''
        for i,(p,spec) in enumerate(zip(pages,PLAN[slot])):
            chars = ui.login(p,'ABC'[i])
            assert len(chars)==2 and {c['id'] for c in chars}==set(accounts[i]['ids'])
            hero, = [c for c in chars if c['slot']==slot]
            assert hero['id']==self.ids[i] and hero['level']==spec[0] and hero['type']==spec[1]
            world.enter(p,hero['name'],hero['id'],spec[2])
        for p,spec in zip(pages,PLAN[slot]):
            equip(p,spec)
        assert not settlements(self.ids)


def run(browser,accounts):
    pages = [world.page(browser) for _ in accounts]
    assert len({p.context for p in pages})==3
    for slot in (0,1):
        group=Characters(pages,accounts,slot)
        for p,spec in zip(pages,PLAN[slot]):
            level,template,zone,layer,kind,weapon,armor=spec
            battle.choose(p,kind)
            assert campaign.level(p)==level
            rows=campaign.skill(p,SKILLS[template])
            assert int(rows['level'])==1+(level>=60)+(level>=120)
            assert market.gold(p)<25000
            assert snapshot(p)['world']['game']['quests']['states']=={}
        before=[reconcile.summary(p) for p in pages]
        audit.reconcile(before,ui.ART/f'ledger-{slot}.json')
        for p in pages:ui.logout(p)
    assert ui.paths['/api/login']==6 and not ui.errors and not ui.paths['/live-connection.js']
    reconcile.save(ui.ART/'report.json',dict(synthetic=True,net_time_credit=0,chrome=browser.version,
        levels=[s[0] for group in PLAN for s in group],events=world.events))

def main():
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('s8b requires one private fixture path and Python assertions')
    assert ROOT==Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web')
    assert ui.BASE=='http://[::1]:18972' and audit.SOCKET==ROOT/'var/s1/e2e/socket'
    path = Path(sys.argv[1])
    accounts = private_accounts(path)
    ui.ART = path.parent/'browser'
    ui.ART.mkdir(mode=0o700,exist_ok=False)
    ui.credentials = {k:(r['account'],r['password']) for k,r in zip('ABC',accounts)}
    with world.sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            run(chrome,accounts)
        finally:
            chrome.close()


if __name__=='__main__':
    main()
