"""Seven-stage journal, representative casts and ordinary fusion."""
from tests.e2e.windows import expose
from tests.e2e.campaign.campaign import (
    battle, farm, fight, level, mana, market, pets, quest, skill, submit, train, ui, use, world,
)

KEYS=('focus','stun','weaken','fireball','bite','nova','chorus','heal')
SUCCESS={'focus':'战意生效','heal':'治疗术 · 自身 +','chorus':'生命合唱 · 自身 +',
         'fireball':'火球术 · ','nova':'烈焰风暴 · ','stun':'被震慑 ','weaken':'陷入虚弱','bite':'宠物猛咬 · '}

def supply(g):
    a=g.a
    if mana(a)[0]<18:
        if market.count(a,8345):use(g,8345)
        else:
            g.cmd('game-rest')
            a.wait_for_function("""()=>{let [x,y]=document.querySelector('#battle-hud .party-card:first-child .mp').textContent.match(/[0-9]+/g);return x===y}""",timeout=65000)
            g.cmd('game-rest')

def cast(g,key,kind=53):
    a=g.a
    hostile=key not in ('focus','heal','chorus')
    a.locator(f'#skill-list option[value="{key}"][data-remaining="0"]').wait_for(state='attached',timeout=18000)
    if key=='bite':
        expose(a,'#pet-list')
        a.locator('#pet-list').select_option(g.starter)
        if int(pets.byid(a,g.starter)['effectiveMp'])<4:pets.pet(a,g.starter,'mp')
    else:supply(g)
    if hostile:battle.choose(a,kind)
    expose(a,'#skill-list')
    a.locator('#skill-list').select_option(key)
    receipt=g.cmd('skill-cast',status=None)
    if receipt.get('code')=='INVALID_TARGET':
        g.mark('range rejection',key=key)
        return False
    assert not receipt.get('code'),receipt
    a.wait_for_timeout(850)
    log=a.locator('#combat-log div').all_text_contents()
    outcome=' '.join(log[:next((i for i,t in enumerate(log) if '正在施放' in t),len(log))])
    g.mark('cast',key=key,admission=receipt['result'],result=outcome[:320],mp=mana(a)[0])
    return SUCCESS[key] in outcome

def rites(g):
    a=g.a
    g.walk('017')
    g.move(37,136)
    farm(g,53,lambda:level(a)>=6 and market.count(a,178)==1,120)
    for key in KEYS:train(g,key)
    train(g,'fireball',2)
    a.locator('#skill-list').select_option('focus')
    before=mana(a)[0]
    g.cmd('skill-cast')
    g.cmd('battle-stop')
    assert mana(a)[0]==before-7
    # A Playwright click would wait until enabled and cast again. Verify the
    # visible lockout here. The combat tests separately assert server denial.
    cast_button=a.locator('#skill-cast')
    remaining=int(skill(a,'focus')['remaining'])
    assert remaining>0 and cast_button.is_disabled() and '冷却' in cast_button.inner_text()
    requests=ui.paths['/api/game']
    a.wait_for_timeout(200)
    assert ui.paths['/api/game']==requests and mana(a)[0]==before-7
    g.mark('stop during cast and cooldown',key='focus')
    g.move(47,136)
    battle.choose(a,53)
    expose(a,'#skill-list')
    a.locator('#skill-list').select_option('stun')
    # A patrol may move closer. Step farther back to ensure a genuine refusal.
    for x in (47,48,49):
        g.move(x,136)
        battle.choose(a,53)
        pos=a.locator('#monster-list option:checked').get_attribute('data-cell')
        if abs(int(pos.split(',')[0])-x)>5:break
    assert g.cmd('skill-cast',status=409)['code']=='INVALID_TARGET'
    g.move(37,136)
    # Spend mana on normal casts, including a pet attack. The outcome of
    # each cast comes from the combat log, not from the admission receipt.
    g.hits=set()
    for turn in range(10):
        for key in KEYS:
            if key in g.hits:continue
            if battle.health(a)[0]<65:use(g,8344)
            if cast(g,key):g.hits.add(key)
            if key in ('stun','nova','chorus'):ui.shot(a,'skill-'+key)
        if len(g.hits)==len(KEYS):break
        fight(g,53)
    assert g.hits==set(KEYS),g.hits
    for _ in range(4):
        if battle.health(a)[0]>=battle.health(a)[1]:break
        fight(g,53)
        if battle.health(a)[0]>80:break
    farm(g,53,lambda:level(a)>=10,550)
    g.mark('all skill types',kinds=sorted(g.hits),level=level(a))
    submit(g,104)
    submit(g,104)
    pets.home(a)
    submit(g,138)
    submit(g,138)
    g.move(91,110)
    market.panel(a)
    market.choose(a,4417)
    market.panel(a,False)
    for _ in range(8):g.cmd('stat-str')
    ui.shot(a,'guild')
    g.mark('skills and guild entry')

def deeper(g):
    a=g.a
    g.walk('014')
    g.move(154,219)
    farm(g,203,lambda:market.count(a,179)==1)
    submit(g,105)
    submit(g,105)
    g.walk('025')
    g.move(162,222)
    farm(g,101,lambda:market.count(a,4418)>=10 and level(a)>=15,1800)
    g.mark('skins',count=market.count(a,4418),level=level(a))
    ui.shot(a,'skins')
    g.walk('002')
    g.move(133,226)
    farm(g,214,lambda:market.count(a,180)==1)
    submit(g,106)
    submit(g,106)
    pets.home(a)
    submit(g,139)
    submit(g,139,True)
    assert all(quest(a,q)['state']=='2' for q in (1,2,138,139,104,105,106))
    assert all(market.count(a,k)==1 for k in (178,179,180,4417))
    g.mark('seven quests complete')
    g.move(91,110)
    # Real network interruption, including the grace period. Verify that
    # resynchronisation did not authenticate again or change the results.
    before=g.snapshot()
    after=world.offline(a,6800)
    assert before['epoch']==after['epoch']==g.epoch[0]
    for k in ('version','bag','grants','pets','quests'):
        assert before['world']['game'][k]==after['world']['game'][k],k
    assert ui.paths['/api/login']==g.logins
    g.mark('stream recovered without login',state=after['world']['game']['quests']['states'])

def synthesis(g):
    a=g.a
    g.move(91,110)
    for uid in (g.ball,g.rabbit):
        if pets.byid(a,uid)['place']=='pocket':
            continue
        used={int(r['slot']) for r in pets.roster(a) if r['place']=='pocket'}
        free=next(i for i in reversed(range(20)) if i not in used)
        pets.pet(a,uid,'pocket',free)
    for attempt in range(10):
        product=pets.mix(a,g.ball,g.rabbit,attempt==0)
        g.mark('fusion',attempt=attempt+1,product=product,skill=a.locator('#pet-skill').inner_text())
        if product:break
    assert product
    pets.pet(a,product['id'],'team',0)
    bird=next(r for r in pets.roster(a) if r['id']==g.reward_bird)
    assert bird['kind']=='101' and bird['place']=='pocket'
    pets.pet(a,bird['id'],'revive')
    pets.pet(a,bird['id'],'team',1)
    pets.pet(a,g.starter,'unequip')
    pets.pet(a,product['id'],'equip')
    ui.shot(a,'fused')
    g.mark('new team',team=pets.roster(a))
    for key in KEYS:
        train(g,key,3)
        detail=a.locator('#skill-detail').inner_text()
        assert '已满级' in detail and 'Lv.0' not in detail
        assert a.locator('#skill-learn').is_disabled()
    g.mark('fully trained',points=a.locator('#skill-points').inner_text())

def run(g):
    for fn in (rites,deeper,synthesis):
        if getattr(g,fn.__name__,False):continue
        fn(g)
        setattr(g,fn.__name__,True)
