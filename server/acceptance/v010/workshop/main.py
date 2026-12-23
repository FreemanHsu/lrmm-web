"""An isolated Chrome player. Only normal controls and owner read-backs."""
import json,os,sys,tempfile,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
assert ROOT==Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web') and __debug__
sys.path.insert(0,str(ROOT))
from server.acceptance.v010.high.early import Early,Journal
from tests.e2e.progression.levels import snapshot,travel,move,arrive
from server.acceptance.v010.play.route import ui,world,battle,market,pets,campaign

MAXIMUM = os.environ.pop('S1_MAXIMUM','')=='yes'
TARGET = 10 if MAXIMUM else 3

def book(p,n):
    head=p.locator('#compendium summary')
    if not p.locator('#compendium').evaluate('e=>e.open'):
        head.click()
    p.locator('#dex-volumes').select_option(str(n))
    if p.locator('#dex-read').is_enabled():
        battle.command(p,'dex-read')
    p.locator('#dex-view').select_option('recipes')
    assert p.locator('#dex-records li[data-key]').count()
    ui.shot(p,'volume-'+str(n))

def work(p,kind,action,key,drop=False):
    with p.expect_response(ui.BASE+'/api/workshop') as res:
        p.locator('#work-refresh').click()
    q=res.value.json()
    assert res.value.status==200 and q['near']
    p.locator('#work-mode').select_option(action)
    p.locator('#work-choice').select_option(key)
    offer=q[action][key]
    assert not offer['code'] and offer['kind']==kind
    fee=offer['fee']
    text=p.locator('#work-preview').inner_text()
    assert str(fee)+' GP' in text and str(offer['chance'])+'%' in text
    before=market.gold(p)
    p.locator('#work-review').click()
    p.locator('#work-cancel').click()
    assert before==market.gold(p)
    p.locator('#work-review').click()
    ui.shot(p,'review-'+str(offer['next']))
    if drop:
        def lose(r):
            response=r.fetch()
            assert response.status==200
            r.abort()
        p.route(ui.BASE+'/api/game',lose,times=1)
        with p.expect_response(lambda r:'/api/operations/' in r.url) as op:
            p.locator('#work-confirm').click()
        row=op.value.json()
        assert row['replayed']
        p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",arg=row['version'])
    else:
        row=battle.command(p,'work-confirm')
    assert before-fee==market.gold(p)
    assert '-'+str(fee)+' GP' in row['result']
    assert p.locator('#work-confirm').is_hidden()
    print('work',action,row['result'],flush=True)
    return offer,'失败' not in row['result']

def current(p):
    return snapshot(p)['world']['game']

def ready(p,g):
    g.start()
    book(p,0)
    while g.state(401)!=2:
        g.progress()
        g.step()
    while not any(r['kind']=='85' for r in pets.roster(p)):
        g.hunt('003',27,182,85)
        g.progress()
        g.train()
    g.go('057',91,110)
    book(p,401)
    g.progress()
    while g.level<5 or market.gold(p)<500:
        g.hunt('017',37,136,53)
        g.progress()
        g.train()
    g.go('057',91,110)
    for dest in ['130','001']:
        move(p,*snapshot(p)['world']['travel']['cell'])
        p.locator('#quest-list').select_option('403')
        before=market.gold(p)
        p.locator('#quest-go').click()
        assert p.locator('#travel-list').input_value()==dest and market.gold(p)==before
        battle.command(p,'travel-submit')
        arrive(p,dest)
    g.progress()
    while market.count(p,5407)<(84 if MAXIMUM else 5):
        g.hunt('001',59,178,21,232,177)
        g.progress()
        g.train()
        g.deploy()
        assert g.kills<500
    print('ore',market.count(p,5407),'kills',g.kills,flush=True)
    travel(p,'130')
    travel(p,'057')
    move(p,91,110)

def make(p):
    market.panel(p)
    p.locator('#shop-open').click()
    p.locator('#workshop summary').click()
    work(p,230,'craft','230',True)
    x=market.items(p,230).first.get_attribute('data-id')
    level=misses=tries=failures=0
    while level<TARGET:
        ore=market.count(p,5407)
        q,success=work(p,230,'enhance',x,tries==0 or level>=7)
        tries+=1
        assert q['next']==level+1 and q['misses']==misses
        assert q['needs']==[[5407,1+level//3]]
        assert market.count(p,5407)==ore-q['needs'][0][1]
        if success:
            level+=1
            misses=0
        else:
            assert 3<=level<10 and q['chance']<100
            failures+=1
            if level>=7:
                misses+=1
                assert misses<5
        item=market.items(p,230).first
        assert item.get_attribute('data-upgrade')==str(level)
        assert item.get_attribute('data-misses')==str(misses)
    (ui.ART/'upgrades.json').write_text(json.dumps(dict(tries=tries,failures=failures,level=level))+'\n')
    p.locator('#workshop summary').click()
    market.choose(p,230)
    battle.command(p,'item-equip')
    hat=current(p)['economy']['gear']['helmet']
    assert hat['upgrade']==TARGET and hat['id']==x
    ui.shot(p,'helmet')
    market.panel(p,False)

def run(browser):
    p=world.page(browser)
    assert not ui.login(p,'A')
    cid=ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    g=Early(p,Journal(),ui.ART)
    try:
        ready(p,g)
        make(p)
        roster=pets.roster(p)
        pair=[]
        for k in (2,85):
            r=next(r for r in roster if int(r['kind'])==k)
            uid=r['id']
            if r['gear']!='0':pets.pet(p,uid,'unequip')
            if r['place']=='team':
                p.locator('#pet-slot').fill('')
                pets.pet(p,uid,'pocket')
            if not int(r['hp']):pets.pet(p,uid,'revive')
            pair.append(uid)
        for i in range(3):
            product=pets.mix(p,*pair,lose=i==0)
            if product:break
        assert product and int(product['iv']) in range(-8,9)
        before=current(p)
        assert len(before['pets']['dex']['recipes'])>=3
        ui.logout(p)
        assert ui.login(p,'A')[0]['id']==cid
        world.enter(p,ui.NAMES[0],cid)
        after=current(p)
        for k in ('gear','vault','effective'):
            assert before['economy'][k]==after['economy'][k]
        for k in ('list','dex','mix_skill'):
            assert before['pets'][k]==after['pets'][k]
        assert before['bag']==after['bag']
        ui.logout(p)
        assert not ui.errors
        result=dict(level=g.level,logins=ui.paths['/api/login'],kills=g.kills,hat=230,upgrade=TARGET,product=53,iv=int(product['iv']),version=after['version'],dex=len(after['pets']['dex']['recipes']),attempts=i+1)
        print('PASS',result,flush=True)
        (ui.ART/'report.json').write_text(json.dumps(result)+'\n')
    except BaseException:
        if p.locator('#battle-panel').is_visible():ui.shot(p,'failure')
        raise
    finally:
        g.events.close()
        g.levels.close()

def main():
    os.umask(0o077)
    install=Path(sys.argv[1])
    assert install==install.resolve() and install.is_dir() and install.stat().st_uid==os.getuid()
    assert hashlib.sha256((install/'SHA256SUMS').read_bytes()).hexdigest()==sys.argv[2]
    profile=install/'var/s1/candidate'
    assert not (profile/'network.json').exists()
    pid=(profile/'server.pid').read_text().strip()
    assert pid.isdecimal() and int(pid)>1
    assert subprocess.check_output(['ps','-ww','-p',pid,'-o','command='],text=True).strip()==str(install/'lrmm')+' serve candidate'
    ui.BASE='http://[::1]:18974'
    ui.URL=ui.BASE+'/?mode=remake'
    ui.credentials={'A':(os.environ.pop('S1_USER_A'),os.environ.pop('S1_PASS_A'))}
    runner=run
    if os.environ.get('S1_WORK_REPORT'):
        from server.acceptance.v010.workshop.transfer import run as runner
        ui.credentials['B']=(os.environ.pop('S1_USER_B'),os.environ.pop('S1_PASS_B'))
    ui.ART=Path(tempfile.mkdtemp(dir=ROOT/'var/v010',prefix='workshop-'))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:runner(browser)
        finally:browser.close()
if __name__=='__main__':main()
