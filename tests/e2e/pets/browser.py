"""S5. Visible actions only, defaults and natural rolls on the isolated e2e origin."""
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tests.e2e.market import browser as market
from tests.e2e.windows import counter, dismiss, expose, panels, talk, walk_to
from tests.integration import audit

battle,world,ui=market.battle,market.world,market.ui
record,command=world.record,battle.command
ART=ROOT/'var/s5/browser'
ART.mkdir(parents=True,exist_ok=True)
ui.ART=ART

# Walk the ordinary patrol routes instead of waiting for a respawn at a gate.
# These are destinations, not assertions about the current position of a mob.
PATROLS = {
    85: [(74,43),(65,39),(58,47),(47,43),(39,34),(29,56),(28,73),(33,79),
         (40,99),(45,99),(50,76),(51,72),(87,70),(94,75),(98,47),(92,46),(93,33)],
    2: [(48,143),(55,148),(55,164),(49,166),(32,160),(35,174),
        (27,182),(41,194),(32,206),(41,205),(47,210),(64,199),(73,211),
        (72,199),(86,211),(89,198),(93,195)],
    149: [(201,32),(190,31),(211,46)],
    201: [(201,43),(189,37),(194,29)],
    252: [(89,114),(85,111)],
    216: [(220,191),(206,191),(197,202)],
}


def find_patrol(p,kind,route):
    if not route:
        return
    options=p.locator(f'#monster-list option[data-kind="{kind}"]')
    while not options.count() and route:
        walk_to(p,route.pop(0))
    assert options.count(),('no patrol on route',kind,world.state(p))


def roster(p):
    return p.locator('#pet-list option[data-kind]').evaluate_all(
        "nodes=>nodes.map(n=>({id:n.value,...n.dataset}))")


def byid(p,uid):
    return next(r for r in roster(p) if r['id']==uid)


def caretaker(p):
    if p.locator('#window-npc').count():
        walk_to(p, (91, 110))
        talk(p, 'pet', (91, 108))
    else:
        expose(p, '#pet-list')


def pet(p,uid,act,slot=None):
    transfer = act == 'vault' or (act in ('pocket', 'team') and byid(p,uid)['place'] == 'vault')
    if act in ('revive', 'read'):
        caretaker(p)
    elif transfer and p.locator('#window-npc').count():
        counter(p, 'storage')
        panels(p, 'storage', 'pets')
    expose(p,'#pet-list')
    p.locator('#pet-list').select_option(uid)
    if slot is not None:
        p.locator('#pet-slot').fill(str(slot+1))
    receipt = command(p,'pet-'+act)
    if transfer:
        # The warehouse covers the walking controls at the upper left.
        dismiss(p, only=('storage',))
    return receipt


def stock(p):
    counter(p)
    for slot,qty in [(2,3),(4,3),(5,1)]:
        market.basket(p,slot,qty)
    command(p,'buy-submit')
    assert market.count(p,434)==3 and market.count(p,1330)==1
    market.panel(p,False)


def home(p):
    market.panel(p)
    market.choose(p,431)
    command(p,'item-use')
    world.wait(p,map='057',cell='91,110')
    market.panel(p,False)


def summary(p):
    snap=world.reset(p)
    game=snap['world']['game']
    data=battle.summary(snap)
    for key in ('weapon','armor'):
        data[key]=game[key]
    for key in ('gear','vault','bank','effective'):
        data[key]=game['economy'][key]
    pets=game['pets']
    data.update(pets=pets['list'],pity=pets['pity'],mix_skill=pets['mix_skill'],techniques=pets['techniques'])
    return data


def solo(p,uid,kind):
    route=PATROLS.get(kind,[])[:]
    for _ in range(5):
        find_patrol(p,kind,route)
        target=battle.choose(p,kind)
        expose(p,'#pet-list')
        p.locator('#pet-list').select_option(uid)
        ans=command(p,'pet-attack',None)
        if 'code' not in ans:
            return target
        assert ans['code']=='INVALID_TARGET',ans
        with p.expect_response(ui.BASE+'/api/move'):
            expose(p,'#battle-approach')
            p.locator('#battle-approach').click()
        p.wait_for_timeout(200)
        world.wait(p,moving='false')
        pet(p,uid,'follow')
        p.wait_for_timeout(1000)
    raise AssertionError('no solo target')


def hunt(p,kind,limit=15):
    prior={r['id'] for r in roster(p)}
    route=PATROLS.get(kind,[])[:]
    for n in range(1,limit+1):
        if battle.health(p)[0]<60:
            battle.rest(p)
        find_patrol(p,kind,route)
        before=battle.xp(p)
        battle.victory(p,battle.attack(p,kind))
        assert battle.xp(p)>before,('uncredited fight',kind,n)
        p.wait_for_timeout(300)
        for r in roster(p):
            if int(r['kind'])==kind and r['id'] not in prior:
                assert r['place']=='pocket' and r['state']=='石化' and r['hp']==r['maxHp']
                record('wild core',species=kind,kills=n)
                return r['id']
    raise AssertionError(('missing core after pity',roster(p)))


def mix(p,x,y,lose=False):
    caretaker(p)
    main,sub=p.locator('#pet-main'),p.locator('#pet-sub')
    main.select_option(x)
    sub.select_option(y)
    preview=p.locator('#pet-preview').inner_text()
    before=roster(p)
    balance=market.gold(p)
    p.locator('#pet-mix').click()
    p.locator('#pet-cancel').click()
    assert before==roster(p) and market.gold(p)==balance
    p.locator('#pet-mix').click()
    ui.shot(p,'preview')
    if lose:
        def disconnect(route):
            response=route.fetch()
            assert response.status==200
            route.abort()
        p.route(ui.BASE+'/api/game',disconnect,times=1)
        with p.expect_response(lambda r:'/api/operations/' in r.url) as res:
            p.locator('#pet-confirm').click()
        receipt=res.value.json()
        assert receipt['replayed']
        p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",arg=receipt['version'])
    else:
        receipt=command(p,'pet-confirm')
    assert market.gold(p)==balance-(100 if lose else 25)
    after=roster(p)
    product=next((q for q in after if q['id'] not in {r['id'] for r in before}),None)
    if product:
        assert int(product['kind'])==53 and not {x,y}.intersection(q['id'] for q in after)
        assert len(after)==len(before)-1
    else:
        assert after==before
    record('mix',preview=preview,recovered=lose,result=receipt['result'],before=balance,after=market.gold(p))
    return product


def restart(pages,ids,art):
    saved=[summary(p) for p in pages]
    (art/'before.json').write_text(json.dumps(saved,ensure_ascii=False,indent=2)+'\n')
    subprocess.run(['server/s1','restart','e2e'],check=True,timeout=120)
    restored=[]
    for i,p in enumerate(pages):
        with p.expect_response(ui.BASE+'/api/state') as expired:
            p.reload()
        assert expired.value.status==401
        ui.phase(p,'offline')
        assert ui.login(p,'AB'[i])[0]==saved[i]['hero']
        world.enter(p,ui.NAMES[i],ids[i],saved[i]['hero']['map'])
        restored.append(summary(p))
        ui.shot(p,'relogin-'+str(i))
        ui.logout(p)
    (art/'after.json').write_text(json.dumps(restored,ensure_ascii=False,indent=2)+'\n')
    assert saved==restored
    audit.reconcile(saved,art/'ledger.json')
    assert not ui.errors,ui.errors
    record('restart reconciled')
    (art/'report.json').write_text(json.dumps(dict(events=world.events,saved=saved),ensure_ascii=False,indent=2)+'\n')


def run(browser):
    pages,ids=battle.new_pair(browser)
    a,b=pages
    market.starter(a,0)
    stock(a)
    walk_to(a,(91,110))
    dismiss(a)
    command(a,'pet-grant-2')
    starter=roster(a)[0]['id']
    record('starter pet')
    pet(a,starter,'team',0)
    pet(a,starter,'equip')
    assert market.count(a,1330)==0
    world.wait(b,**{'peer-pets':1})
    assert not roster(b)
    a.locator('#pet-move').click()
    world.cell(a,96,110)
    a.wait_for_function("""()=>document.querySelector('#pet-list option:checked').dataset.cell==='96,110'""")
    assert world.state(a)['cell']=='91,110'
    pet(a,starter,'follow')
    for p in pages:world.nav(p,'003')
    for p in pages:world.wait(p,map='003',moving='false',peers=1)
    enemy=solo(a,starter,2)
    ui.shot(a,'solo')
    battle.victory(a,enemy)
    assert battle.xp(a)==2 and battle.health(a)[0]==100
    record('solo',pet=byid(a,starter))
    starter_hp=int(byid(a,starter)['hp'])
    if 0<starter_hp<int(byid(a,starter)['maxHp']):
        pet(a,starter,'hp')
        assert int(byid(a,starter)['hp'])>starter_hp
    pet(a,starter,'follow')
    rabbit=hunt(a,85)
    pet(a,rabbit,'scroll')
    pet(a,rabbit,'team',1)
    ball=hunt(a,2)
    home(a)
    pet(a,ball,'revive')
    pet(a,ball,'team',2)
    pet(a,ball,'team',0)
    assert byid(a,starter)['slot']=='2' and byid(a,ball)['slot']=='0'
    pet(a,rabbit,'vault',4)
    assert byid(a,rabbit)['place']=='vault'
    pet(a,rabbit,'team',1)
    world.nav(a,'003')
    world.wait(a,map='003',moving='false',peers=1,pets=3)
    world.wait(b,**{'peer-pets':3})
    public=world.reset(b)
    world.check_public(public,ids[0])
    others=public['world']['entities'][ids[0]]['pets']
    assert len(others)==3 and all(set(r)=={'id','kind','slot','level','hp','max_hp','cell','target','moving'} for r in others)
    record('three pets',party=roster(a))
    ui.shot(a,'party')
    before=battle.xp(a)
    find_patrol(a,149,PATROLS[149][:])
    battle.victory(a,battle.attack(a,149))
    assert battle.xp(a)>before
    for kind in (201,252,149,2,85):
        if summary(a)['pity']:break
        find_patrol(a,kind,PATROLS[kind][:])
        battle.victory(a,battle.attack(a,kind))
    assert summary(a)['pity']
    world.nav(a,'006')
    world.wait(a,map='006',moving='false',pets=3)
    solo(a,ball,216)
    a.locator(f'#pet-list option[value="{ball}"][data-hp="0"]').wait_for(state='attached',timeout=45000)
    assert world.state(a)['map']=='006'
    ui.shot(a,'revive')
    pet(a,ball,'scroll')
    assert int(byid(a,ball)['hp'])>0
    record('pet death and revival')
    home(a)
    pet(a,ball,'pocket',1)
    pet(a,rabbit,'pocket',2)
    pet(a,starter,'unequip')
    pet(a,starter,'equip')
    product=mix(a,ball,rabbit,True)
    for _ in range(4):
        if product:break
        product=mix(a,ball,rabbit)
    assert product
    pet(a,product['id'],'team',0)
    world.nav(b,'057')
    world.wait(b,map='057',moving='false')
    restart(pages,ids,ART)


if __name__=='__main__':
    world.main(run)
