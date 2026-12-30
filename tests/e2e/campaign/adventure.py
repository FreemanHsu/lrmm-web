"""Seven-stage journal, representative casts and ordinary fusion."""
from tests.e2e.windows import dismiss, expose, walk_to
from tests.e2e.campaign.cores import reserve
from tests.e2e.campaign.campaign import (
    PATROLS, battle, farm, fight, level, mana, market, patrol, pets, quest, skill, submit, train, ui, use, world,
)

KEYS=('focus','stun','weaken','fireball','bite','nova','chorus','heal')
SUCCESS={'focus':'战意生效','heal':'治疗术 · 自身 +','chorus':'生命合唱 · 自身 +',
         'fireball':'火球术 · ','nova':'烈焰风暴 · ','stun':'被震慑 ','weaken':'陷入虚弱','bite':'宠物猛咬 · '}

# 017's Lv5 eagles now share their territory with Lv7 patrols. The old
# tutorial's fixed 100 XP eagle is gone. Earn the same levels in the field.
TRAINING=[(153,45),(139,44),(126,50),(124,62),(143,58),(150,69),(146,65),
          (134,62),(121,44),(114,40),(110,25),(126,18),(136,22),(151,25),
          (161,25),(174,26),(182,18),(172,36),(142,32),(138,40),(133,46)]

def nearby(p,kinds):
    x,y=map(int,world.state(p)['cell'].split(','))
    rows=p.locator('#monster-list option[data-kind]').evaluate_all(
        'ns=>ns.map(n=>[Number(n.dataset.kind),n.value,n.dataset.cell])')
    for kind,uid,cell in rows:
        if kind in kinds:
            u,v=map(int,cell.split(','))
            yield max(abs(x-u),abs(y-v)),kind,uid

def practice_target(p):
    for cell in [None,*TRAINING]:
        if cell:walk_to(p,cell)
        row=min(nearby(p,(189,245)),default=None)
        if row:return row[1]
    raise AssertionError(('no training patrol',world.state(p)))

def auto_pick(g,enabled):
    toggle=g.a.locator('#game-auto')
    desired=str(enabled).lower()
    if toggle.get_attribute('aria-pressed')!=desired:
        dismiss(g.a)
        g.cmd('game-auto')
        assert toggle.get_attribute('aria-pressed')==desired

def level_in_field(g,goal,limit):
    a=g.a
    if not hasattr(g,'drills'):g.drills={}
    trial=g.drills.setdefault(goal,dict(fights=0))
    # Count each attempt before starting it so resuming cannot reset the cap.
    while level(a)<goal or market.count(a,178)!=1:
        assert trial['fights']<limit,(goal,limit,battle.xp(a))
        if market.count(a,178)!=1:
            kind=53
        else:
            # Keep the pocket free for later quest and fusion cores.
            auto_pick(g,False)
            kind=practice_target(a)
        trial['fights']+=1
        fight(g,kind)
    auto_pick(g,True)
    assert level(a)>=goal and market.count(a,178)==1 and trial['fights']<=limit
    g.mark('field training',goal=goal,fights=trial['fights'],limit=limit,xp=battle.xp(a))

def spell_target(p,kind):
    dismiss(p,only=('skills','pets'))
    patrol(p,kind)
    uid=battle.choose(p,kind)
    distance=next(d for d,_,key in nearby(p,(kind,)) if key==uid)
    if distance>2:
        with p.expect_response(ui.BASE+'/api/move') as move:
            p.locator('#battle-approach').click()
        assert move.value.status==200
        p.wait_for_timeout(250)
        world.wait(p,moving='false')
        battle.choose(p,kind,uid)

def refuse_distant_stun(g):
    # Leave a margin for a moving patrol. A failed cast must debit nothing.
    a=g.a
    for cell in PATROLS[53]:
        walk_to(a,cell)
        far=next((uid for d,_,uid in nearby(a,(53,)) if 8<=d<=14),None)
        if not far:continue
        battle.choose(a,53,far)
        expose(a,'#skill-list')
        a.locator('#skill-list').select_option('stun')
        if not any(uid==far and d>6 for d,_,uid in nearby(a,(53,))):continue
        before=mana(a)[0]
        assert g.cmd('skill-cast',status=409)['code']=='INVALID_TARGET'
        assert mana(a)[0]==before and skill(a,'stun')['remaining']=='0'
        g.mark('range rejection',key='stun')
        return
    raise AssertionError('no distant eagle for stun refusal')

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
    if hostile:spell_target(a,kind)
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

def demonstrate_skills(g):
    a=g.a
    g.walk('017')
    level_in_field(g,6,120)
    for key in KEYS:train(g,key)
    train(g,'fireball',2)
    a.locator('#skill-list').select_option('focus')
    before=mana(a)[0]
    g.cmd('skill-cast')
    # The skill window sits on top of the battle HUD. Close it just as
    # a player would before interrupting the active 600 ms cast.
    assert a.locator('[data-casting="focus"]').count()
    dismiss(a,only=('skills',))
    g.cmd('battle-stop')
    assert not a.locator('[data-casting="focus"]').count()
    assert mana(a)[0]==before-7
    # A Playwright click would wait until enabled and cast again. Verify the
    # visible lockout here. The combat tests separately assert server denial.
    expose(a,'#skill-cast')
    cast_button=a.locator('#skill-cast')
    remaining=int(skill(a,'focus')['remaining'])
    assert remaining>0 and cast_button.is_disabled() and '冷却' in cast_button.inner_text()
    requests=ui.paths['/api/game']
    a.wait_for_timeout(200)
    assert ui.paths['/api/game']==requests and mana(a)[0]==before-7
    g.mark('stop during cast and cooldown',key='focus')
    refuse_distant_stun(g)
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

def finish_quest(g,n,lose=False):
    # A diagnosis can split the two receipts. Never repay a completed step.
    if quest(g.a,n)['state']=='0':submit(g,n)
    if quest(g.a,n)['state']=='1':submit(g,n,lose)
    assert quest(g.a,n)['state']=='2'

def rites(g):
    a=g.a
    if 10 not in getattr(g,'drills',{}):demonstrate_skills(g)
    assert g.hits==set(KEYS)
    if quest(a,104)['state']!='2':
        level_in_field(g,10,550)
        g.mark('all skill types',kinds=sorted(g.hits),level=level(a))
        finish_quest(g,104)
    if world.state(a)['map']!='057':pets.home(a)
    finish_quest(g,138)
    g.move(91,110)
    market.panel(a)
    market.choose(a,4417)
    market.panel(a,False)
    # Seven strength after the initial point, plus exactly eight here.
    if not hasattr(g,'guild_points'):g.guild_points=0
    assert battle.meter(a,'#stat-str')==[7+g.guild_points]
    while g.guild_points<8:
        g.cmd('stat-str')
        g.guild_points+=1
    assert battle.meter(a,'#stat-str')==[15]
    ui.shot(a,'guild')
    g.mark('skills and guild entry')

def gather_skins(g):
    a=g.a
    g.walk('025')
    g.move(162,222)
    def ready():
        if market.count(a,4418)<10:return False
        if level(a)>=15:return True
        # Long XP training can fill all twenty core slots. Finish the ten
        # skins first, then leave extra cores for the rest of the drill.
        auto_pick(g,False)
        return False
    farm(g,101,ready,1800)
    auto_pick(g,True)
    assert market.count(a,4418)>=10 and level(a)>=15
    g.mark('skins',count=market.count(a,4418),level=level(a))
    ui.shot(a,'skins')

def deeper(g):
    a=g.a
    if quest(a,105)['state']!='2':
        g.walk('014')
        g.move(154,219)
        farm(g,203,lambda:market.count(a,179)==1)
        finish_quest(g,105)
    if quest(a,106)['state']!='2':
        if not getattr(g,'skins_done',False):
            gather_skins(g)
            g.skins_done=True
        g.walk('002')
        g.move(133,226)
        farm(g,214,lambda:market.count(a,180)==1)
        finish_quest(g,106)
    if world.state(a)['map']!='057':pets.home(a)
    if quest(a,139)['state']!='2':
        # One prize core, then two simultaneous pocket slots for 2 + 85.
        reserve(g,3)
    finish_quest(g,139,True)
    assert pets.byid(a,g.reward_bird)['kind']=='101'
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
