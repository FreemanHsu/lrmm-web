"""Two fresh Chrome players. One ordinary world, no spawned pets or injected rolls."""
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.pets import chain
from tests.e2e.windows import counter, dismiss, expose, walk_to

pets, battle, market = chain.pets, chain.battle, chain.market
world, ui, command, record = chain.world, chain.ui, chain.command, chain.record
ART = ROOT/'var/branches/browser'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART
PATROLS = {
    113: [(44,113),(48,109),(64,84),(70,73),(53,89),(78,80),(54,61),(98,41),(94,29)],
    197: [(178,134),(183,146),(179,173),(198,184),(219,166),(214,118),(204,96),(175,93)],
    193: [(117,71),(118,58),(101,47),(104,34),(124,37),(145,42),(131,53)],
    219: [(126,223),(152,205),(160,192),(137,201),(105,199),(139,189),(147,182),(168,187)],
}


@contextmanager
def patrol(kind):
    # No extra kills by another tester while the current player measures pity.
    with (ART/f'{kind}.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        yield


def travel(p, *zones):
    dismiss(p)
    for zone in zones:
        world.nav(p,zone)
        world.wait(p,map=zone,moving='false')
        record('arrival', zone=zone, cell=world.state(p)['cell'])


def notes(p):
    chain.assistant(p)
    p.locator('#pet-books').click()
    balance=market.gold(p)
    for k in range(3,10):
        p.locator('#dex-volumes').select_option(str(-k))
        command(p,'dex-read')
    assert market.gold(p)==balance and not pets.roster(p)
    p.locator('#dex-records li[data-key="197+193"] button').click()
    assert p.locator('#dex-follow button').count()==2
    ui.shot(p,'branches')
    p.locator('#dex-follow button').first.click()
    assert '可先合成' in p.locator('#pet-lineage').inner_text()
    assert not p.locator('#dex-records li[data-key="193+197"]').count()
    p.locator('#dex-product-source').click()
    p.wait_for_function("()=>document.querySelector('#pet-lineage').textContent.includes('核心 ')")
    ui.shot(p,'alternative')
    dismiss(p)


def pair(p, a, b, name):
    balance=market.gold(p)
    p.locator('#pet-books').click()
    p.locator('#dex-records li[data-key="197+193"] button').click()
    p.locator('#dex-pair').click()
    assert p.locator('#pet-main').input_value()==a and p.locator('#pet-sub').input_value()==b
    assert p.locator('#pet-review').is_hidden() and market.gold(p)==balance
    quote=p.locator('#pet-preview').inner_text()
    assert '技艺 2' in quote and '30%' in quote and '本次 200 GP' in quote
    ui.shot(p,name)
    record(name, quote=quote)
    dismiss(p,only=('collection',))
    return quote


def player(browser, role):
    folder=ART/role
    folder.mkdir(exist_ok=True)
    ui.ART=folder
    p=world.page(browser)
    assert ui.login(p,role)==[]
    cid=ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    record('new',role=role,chrome=browser.version)
    market.starter(p,0)
    command(p,'game-auto')
    counter(p)
    market.basket(p,2,1)
    command(p,'buy-submit')
    market.panel(p,False)
    notes(p)
    command(p,'pet-grant-85')
    starter=pets.roster(p)[0]['id']
    pets.pet(p,starter,'team',0)
    travel(p,'003')
    if role=='A':
        travel(p,'006')
        with patrol(213):
            sub=chain.hunt(p,213,starter)
    else:
        sub=chain.hunt(p,113,starter,zone='003',patrol=PATROLS[113])
        travel(p,'006')
    travel(p,'023')
    parents={}
    for k in ((197,193) if role=='A' else (193,197)):
        with patrol(k):
            parents[k]=chain.hunt(p,k,starter,zone='023',patrol=PATROLS[k])
    a,b=parents[197],parents[193]
    chain.return_to_town(p,[a,b,sub])
    assert '实际 Lv.21 ' in pair(p,a,b,'untrained')
    pets.pet(p,a,'team',1)
    pets.pet(p,b,'team',2)
    counter(p)
    market.basket(p,0,12)
    command(p,'buy-submit')
    market.panel(p,False)
    battle.rest(p)
    travel(p,'003','006')
    # Keep unneeded drops on the ground. Only bring home four cores.
    with patrol(213):
        route=chain.ROUTES[213]
        index=0
        while min(int(pets.byid(p,key)['level']) for key in (a,b))<=11 or market.gold(p)<1470:
            chain.prepare(p,213)
            while not p.locator('#monster-list option[data-kind="213"]').count():
                assert index<80, 'training patrol exhausted'
                walk_to(p,route[index%len(route)])
                index+=1
                p.wait_for_timeout(350)
            battle.victory(p,battle.attack(p,213))
    if role=='A':
        main=chain.hunt(p,208,starter)
    else:
        travel(p,'023','014')
        main=chain.hunt(p,219,starter,zone='014',patrol=PATROLS[219])
    chain.return_to_town(p,[main])
    record('trained',parents=[pets.byid(p,key) for key in (a,b)])
    for key in (a,b):
        assert int(pets.byid(p,key)['level'])>11
        p.locator('#pet-slot').fill('')
        pets.pet(p,key,'pocket')
    assert '实际 Lv.21 ' not in pair(p,a,b,'trained-quote')
    eagle=chain.mix(p,a,b,137,200,replay=True)
    assert int(pets.byid(p,eagle)['level'])>21
    if role=='A':
        other=chain.mix(p,main,sub,69,210,replay=True)
        final=chain.mix(p,other,eagle,77,380,replay=True)
    else:
        other=chain.mix(p,main,sub,222,220,replay=True)
        final=chain.mix(p,other,eagle,185,270,replay=True)
    assert pets.byid(p,final)['mixCount']=='2'
    attempts=[e for e in world.events if e['action']=='fusion']
    dismiss(p)
    p.keyboard.press('j')
    p.locator('#mix-tier-2').click()
    xp=int(p.locator('#mix-tier-2 span').nth(1).inner_text())
    assert xp==len(attempts)+3
    ui.shot(p,'technique')
    record('done',gp=market.gold(p),xp=xp,pet=pets.byid(p,final))
    ui.logout(p)
    assert not ui.errors
    (folder/'report.json').write_text(json.dumps(dict(events=world.events,cid=cid,name=ui.NAMES[0]),ensure_ascii=False,indent=2)+'\n')


def verify(browser):
    ids,pages=[],[]
    for i,role in enumerate('AB'):
        folder=ART/role
        info=json.loads((folder/'report.json').read_text())
        ui.NAMES[i]=info['name']
        p=world.page(browser)
        hero,=ui.login(p,role)
        assert hero['id']==info['cid']
        world.enter(p,ui.NAMES[i],hero['id'])
        pages.append(p)
        ids.append(hero['id'])
    pets.restart(pages,ids,ART)
    ledger=json.loads((ART/'ledger.json').read_text())
    for role,cid in zip('AB',ids):
        folder=ART/role
        events=json.loads((folder/'report.json').read_text())['events']
        rows=chain.settlements(cid,folder)
        cores=[r for r in rows if r['picked']]
        assert len(cores)==4 and len(rows)==sum(e['action']=='fight' for e in events)
        assert [r['pet'] for r in cores]==[e['core']['id'] for e in events if e['action']=='pocket']
        assert all(not r['ground'] and r['version']<r['picked']<r['retired'] for r in cores)
        log=ledger[cid]
        fused=[e for e in events if e['action']=='fusion']
        assert len(fused)==len(log['techniques'])
        for e,step in zip(fused,log['techniques']):
            fee,=[g for g in log['gp'] if g['version']==step['version']]
            assert fee['delta']==e['after']-e['before']
            assert step['after']['2']-(step['before'] or {}).get('2',0)==1+bool(e['product'])
            changes=[r for r in log['pets'] if r['version']==step['version']]
            if e['product']:
                assert {r['pet_id'] for r in changes if not r['current_state']}=={e['main'],e['sub']}
                assert [r['pet_id'] for r in changes if not r['prior']]==[e['product']['id']]
            else:
                assert not changes


if __name__=='__main__':
    if len(sys.argv)==2 and sys.argv[1] in ('A','B'):
        world.main(lambda chrome:player(chrome,sys.argv[1]))
    else:
        workers=[]
        for role in 'AB':
            env={k:v for k,v in os.environ.items() if not k.startswith(('S1_USER_','S1_PASS_')) or k.endswith('_'+role)}
            workers.append(subprocess.Popen([sys.executable,'-B',__file__,role],env=env))
        assert [w.wait() for w in workers]==[0,0]
        world.main(verify)
