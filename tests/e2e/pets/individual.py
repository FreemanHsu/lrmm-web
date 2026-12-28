"""Two natural cores, one paid revival, one upgrade, and a cold restart."""
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.pets import chain
from tests.e2e.windows import dismiss, expose, walk_to

pets, battle, market, world, ui = chain.pets, chain.battle, chain.market, chain.world, chain.ui
command, record = battle.command, world.record
ART = ROOT/'var/individual/browser'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART


def depart(p):
    dismiss(p)
    world.nav(p,'003')
    world.wait(p,map='003',moving='false')
    walk_to(p,(57,211))
    dismiss(p)


def fight(p):
    if battle.health(p)[0] < 60:
        battle.rest(p)
    for cell in [(66,203),(52,177),(44,190),(63,210),(59,180),(31,179)]:
        if p.locator('#monster-list option[data-kind="1"]').count():
            break
        walk_to(p,cell)
    before = battle.xp(p)
    battle.victory(p,battle.attack(p,1))
    assert battle.xp(p)>before


def collect(p):
    start = time.monotonic()
    cores = []
    for n in range(1,51):
        fight(p)
        drop = p.locator('#drop-list option[data-kind="100001"][data-mine="true"]').first
        if not drop.count():
            continue
        key = drop.get_attribute('value')
        cell = tuple(map(int,re.search(r'格 \((\d+),(\d+)\)',drop.text_content()).groups()))
        ui.shot(p,'ground-'+str(len(cores)))
        walk_to(p,cell)
        expose(p,'#drop-list')
        p.locator('#drop-list').select_option(key)
        command(p,'drop-pickup')
        assert not p.locator(f'#drop-list option[value="{key}"]').count()
        core, = [r for r in pets.roster(p) if r['kind']=='1' and r['id'] not in cores]
        assert core['state']=='石化' and core['hp']==core['maxHp'] and core['mp']==core['maxMp']
        assert core['focus'] in ('力','敏','准','运') and core['sex'] in ('雄','雌') and core['origin']=='核心'
        record('core',drop=key,cell=cell,pet=core,kills=n,elapsed=round(time.monotonic()-start,2))
        cores.append(core['id'])
        if len(cores)==2:
            return cores
    raise AssertionError('missing second lakeside core')


def slot(p,uid):
    return p.locator(f'#pet-slots button[data-id="{uid}"]')


def wait_slot(p,uid,place,index):
    p.locator(f'#pet-slots-{place} button[data-slot="{index}"][data-id="{uid}"]').wait_for()


def overview(p):
    dismiss(p)
    p.keyboard.press('t')
    p.locator('#window-pets').wait_for()


def compare(p,one,two):
    p.set_viewport_size(dict(width=1024,height=768))
    overview(p)
    slot(p,one).dblclick()
    assert '复活' in p.locator('#pet-drop-note').text_content()
    assert pets.byid(p,one)['place']=='pocket'
    p.locator('#profile-pin').click()
    slot(p,two).click()
    assert p.locator('#pet-list').input_value()==two
    assert slot(p,one).get_attribute('data-reference') is not None
    assert p.locator('#profile-range').inner_text()=='001~026'
    assert p.locator('#profile-name').inner_text()=='['+pets.byid(p,two)['focus']+']泡泡龙'
    assert '石化' in p.locator('#profile-state').inner_text()
    for key,field in [('maxHp','hp'),('maxMp','mp'),('iv','potential')]:
        delta = int(pets.byid(p,two)[key])-int(pets.byid(p,one)[key])
        if delta:
            assert p.locator('#profile-'+field).inner_text().endswith(f'{delta:+d}')
    for width,height in [(1024,768),(1360,920)]:
        p.set_viewport_size(dict(width=width,height=height))
        p.wait_for_timeout(250)
        cells = p.locator('#pet-slots button').evaluate_all("""els=>els.map(n=>{
            const r=n.getBoundingClientRect();
            return [r.x,r.y,document.elementFromPoint(r.x+16,r.y+16)?.closest('button')===n]
        })""")
        assert len(cells)==23 and all(hit for _,_,hit in cells), cells
        assert len(set(x for x,_,_ in cells[:3]))==1 and len(set(x for x,_,_ in cells[3:]))==5
        assert len(set(y for _,y,_ in cells[3:]))==4
        assert p.locator('#profile-name').bounding_box()['y']>0
        ui.shot(p,'compare-'+str(width))
    slot(p,two).drag_to(slot(p,one))
    wait_slot(p,two,'pocket',0)
    wait_slot(p,one,'pocket',1)
    assert slot(p,one).get_attribute('data-reference') is not None
    p.locator('#profile-pin').click()
    record('comparison and swap',pets=pets.roster(p))


def check_ledger(cid,one,two):
    rows = chain.settlements(cid,ART)
    cores = [r for r in rows if r['picked']]
    events = [e for e in world.events if e['action']=='core']
    assert [r['drop'] for r in cores]==[e['drop'] for e in events]
    assert [r['pet'] for r in cores]==[one,two] and all(not r['ground'] for r in cores)
    assert len(rows)==sum(e['action']=='fight' for e in world.events)
    assert all(r['species']==1 and r['xp']>0 and one not in r['pet_xp'] for r in rows)
    assert all(r['pet_xp'].get(two)==2 for r in rows[events[-1]['kills']:])
    ledger = json.loads((ART/'ledger.json').read_text())[cid]
    assert sum(r['xp'] for r in rows)==int(ledger['experience'])
    changes = [r for r in ledger['pets'] if r['pet_id']==two]
    revivals = [r for r in changes if (r['prior'] or {}).get('petrified') and not r['current_state'].get('petrified')]
    revival, = revivals
    charge, = [r for r in ledger['gp'] if r['version']==revival['version']]
    assert charge['delta']==-30
    for key in ('iv','focus','sex','origin'):
        assert len({r['current_state'].get(key) for r in changes})==1


def run(browser):
    p = world.page(browser)
    assert ui.login(p,'A')==[]
    cid = ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    record('new hero',chrome=browser.version)
    market.starter(p,0)
    command(p,'game-auto')
    overview(p)
    assert p.locator('#pet-service').inner_text()=='领初宠'
    p.locator('#pet-service').click()
    command(p,'pet-grant-85')
    starter = pets.roster(p)[0]['id']
    pets.pet(p,starter,'team',0)
    overview(p)
    ui.shot(p,'starter')
    p.locator('#profile-gear').click()
    p.locator('#pet-top').click()
    p.locator('#profile-name').wait_for()
    p.locator('#pet-sources').click()
    p.locator('#dex-filter').fill('泡泡龙')
    p.locator('#dex-records li[data-key="1"] button').click()
    text = p.locator('#pet-lineage').inner_text()
    assert '160‰' in text and '普攻 2 格' in text and '至少得 2 经验' in text
    ui.shot(p,'source')
    depart(p)
    one,two = collect(p)
    compare(p,one,two)
    pets.home(p)
    chain.assistant(p)
    p.locator('#pet-list').select_option(two)
    balance = market.gold(p)
    # Deliver the same authorized local request twice, as with a lost ACK.
    # Forward only the replay, then independently verify the single ledger debit.
    def retry(route):
        first = route.fetch()
        again = route.fetch()
        assert first.status==again.status==200
        assert again.json()==dict(first.json(),replayed=True)
        route.fulfill(response=again)
    p.route(ui.BASE+'/api/game',retry,times=1)
    receipt = command(p,'pet-revive')
    assert receipt['replayed']
    assert balance-market.gold(p)==30 and pets.byid(p,two)['state']=='正常'
    assert pets.byid(p,one)['state']=='石化'
    record('revival',gp=market.gold(p),chosen=two)
    pets.pet(p,one,'vault',4)
    pets.pet(p,one,'pocket',1)
    overview(p)
    for place,index in [('team',1),('pocket',0),('team',1)]:
        slot(p,two).dblclick()
        wait_slot(p,two,place,index)
        assert not p.locator('#pet-list').input_value()
    prior = pets.byid(p,two)
    assert prior['level']=='1' and prior['xp']=='0'
    dismiss(p)
    p.locator(f'#battle-hud [data-id="{two}"]').first.click()
    p.locator('#window-pets').wait_for()
    assert p.locator('#pet-list').input_value()==two
    ui.shot(p,'revived')
    depart(p)
    start = time.monotonic()
    for n in range(1,21):
        fight(p)
        after = pets.byid(p,two)
        if after['level']!='1':
            break
    assert after['level']=='2' and int(after['maxHp'])>int(prior['maxHp'])
    assert pets.byid(p,one)['state']=='石化' and pets.byid(p,one)['xp']=='0'
    overview(p)
    slot(p,two).click()
    ui.shot(p,'level')
    record('upgrade',before=prior,after=after,kills=n,elapsed=round(time.monotonic()-start,2),
           gp=market.gold(p),potions=market.count(p,8344))
    pets.restart([p],[cid],ART)
    check_ledger(cid,one,two)


if __name__=='__main__':
    world.main(run)
