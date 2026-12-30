"""Normal play from an empty character. All actionable IDs come from controls."""
import re
from tests.e2e.windows import counter, expose, talk
from tests.e2e.pets import browser as pets

market,battle,world,ui=pets.market,pets.battle,pets.world,pets.ui

# Ordinary waypoints from the journal and published habitats. A section can
# be empty for a minute after a kill. Continue the walk instead of camping.
PATROLS={
    **pets.PATROLS,
    149: pets.PATROLS[149]+[(177,37),(158,28),(142,34),(132,24)],
    201: pets.PATROLS[201]+[(178,53),(156,51),(152,34),(137,40)],
    252: pets.PATROLS[252]+[(74,88),(90,76),(113,88),(141,150),(145,156),(156,167)],
    197: [(178,134),(183,146),(179,173),(198,184),(219,166),(214,118),(204,96),(175,93)],
    193: [(117,71),(118,58),(101,47),(104,34),(124,37),(145,42),(131,53)],
    53: [(183,23),(164,39),(149,34),(127,28),(117,45),(121,33),(145,40),(159,33),(182,29),(187,20)],
    203: [(153,218),(148,215),(131,191),(117,193),(115,213),(161,174),(174,192),(190,154)],
    101: [(134,166),(120,169),(98,157),(101,212),(88,211),(65,203),(48,217),(46,224),(70,149),
          (128,152),(137,138),(162,103),(184,110),(194,99),(184,72),(165,111),(149,165)],
    214: [(95,99),(102,125),(94,139),(64,134),(61,122),(68,106),(80,78),(97,59),(113,64),(126,92)],
}

def patrol(p,kind):
    options=p.locator(f'#monster-list option[data-kind="{kind}"]')
    if options.count() or kind not in PATROLS:return
    route=PATROLS[kind]
    x,y=map(int,world.state(p)['cell'].split(','))
    start=min(range(len(route)),key=lambda i:max(abs(x-route[i][0]),abs(y-route[i][1])))
    for cell in (route[start:]+route[:start])*3:
        pets.walk_to(p,cell)
        if options.count():return
    raise AssertionError(('no patrol on route',kind,world.state(p)))

def level(p):
    return int(re.search(r'等级\s*(\d+)',p.locator('#position').inner_text())[1])

def mana(p):
    return battle.meter(p,'#battle-hud .party-card:first-child .mp')

def skill(p,key):
    return p.locator(f'#skill-list option[value="{key}"]').evaluate('n=>({...n.dataset})')

def quest(p,n):
    return p.locator(f'#quest-list option[value="{n}"]').evaluate('n=>({...n.dataset})')

def buy(g,stock):
    p=g.a
    counter(p)
    for slot,qty in stock.items():
        market.basket(p,slot,qty)
    g.cmd('buy-submit')
    market.panel(p,False)

def use(g,kind):
    p=g.a
    market.panel(p)
    market.choose(p,kind)
    g.cmd('item-use')
    market.panel(p,False)

def train(g,key,rank=1):
    p=g.a
    expose(p,'#skill-list')
    p.locator('#skill-list').select_option(key)
    while int(skill(p,key)['level'])<rank:
        g.mark('learn',result=g.cmd('skill-learn')['result'])

def approach(g,n):
    p=g.a
    q=quest(p,n)
    expose(p,'#quest-list')
    p.locator('#quest-list').select_option(str(n))
    if world.state(p)['map']!=q['map']:
        with p.expect_response(ui.BASE+'/api/move') as r:
            expose(p,'#quest-go')
            p.locator('#quest-go').click()
        assert r.value.status==200
        g.arrive(p,q['map'])
        assert p.locator('#quest-list').input_value()==str(n)
    if quest(p,n)['near']!='true':
        with p.expect_response(ui.BASE+'/api/move') as r:
            expose(p,'#quest-go')
            p.locator('#quest-go').click()
        assert r.value.status==200
        g.arrive(p,q['map'],q['cell'].split(','))
    assert quest(p,n)['near']=='true'
    if p.locator('#window-npc').count():
        foot = (91,108) if n == 401 else tuple(map(int,q['cell'].split(',')))
        talk(p,'quest:'+str(n),foot)
        assert p.locator('#quest-list').input_value()==str(n)

def submit(g,n,lose=False):
    p=g.a
    approach(g,n)
    q=quest(p,n)
    step=int(q['state'])
    assert step<2 and q['allowed']=='true',(q,p.locator('#quest-reason').inner_text())
    label=p.locator('#quest-reward').inner_text()
    kinds=(354,355,356,357,178,179,180,4417,4418)
    def items():return [market.count(p,k) for k in kinds]
    old=items()
    xp,gp=battle.xp(p),market.gold(p)
    roster={r['id'] for r in pets.roster(p)}
    if lose:
        def drop(route):
            response=route.fetch()
            assert response.status==200
            route.abort()
        p.route(ui.BASE+'/api/game',drop,times=1)
        with p.expect_response(lambda r:'/api/operations/' in r.url) as res:
            p.locator('#quest-submit').click()
        receipt=res.value.json()
        assert res.value.status==200 and receipt['replayed']
        p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",arg=receipt['version'])
    else:
        receipt=g.cmd('quest-submit')
    assert int(quest(p,n)['state'])==step+1
    expected=old[:]
    if n==2:
        for i in ([3] if step else range(3)):expected[i]-=1
    if step and n==138:expected[7]+=1
    if step and n==139:
        expected[8]-=10
        fresh=[v for v in pets.roster(p) if v['id'] not in roster]
        assert len(fresh)==1 and fresh[0]['kind']=='101' and fresh[0]['state']=='石化'
        g.reward_bird=fresh[0]['id']
        assert '绑定' in p.locator(f'#pet-list option[value="{g.reward_bird}"]').text_content()
    assert expected==items() and market.gold(p)==gp
    assert battle.xp(p)-xp==({138:600,139:8000}.get(n,0) if step else 0)
    g.mark('quest',quest=n,state=step+1,before=old,after=expected,recovered=lose,
           gp=gp,xp=battle.xp(p),label=label,result=receipt['result'])
    if step:ui.shot(p,'quest-'+str(n))

def fight(g,kind):
    p=g.a
    if battle.health(p)[0]<60:
        if getattr(g,'practice_field',None)=='025':
            from tests.e2e.campaign.practice import field_rest
            field_rest(p)
        else:battle.rest(p)
    before=battle.xp(p)
    first={r['id'] for r in pets.roster(p)}
    ground=p.locator('#drop-list option').evaluate_all('rows => rows.map(o => o.value)')
    for _ in range(5):
        # Published habitats now cover much more than the area by a gate.
        # Walk the same visible patrols as S5 and close range before firing.
        patrol(p,kind)
        battle.attack(p,kind)
        p.wait_for_function(r"""x=>Number(document.querySelector('#game-xp').textContent.match(/\d+/)[0])>x ||
          !document.querySelector('#battle-panel').dataset.target""",arg=before,timeout=55000)
        if battle.xp(p)>before:break
    assert battle.xp(p)>before,(kind,world.state(p))
    p.wait_for_timeout(325)
    battle.wait_for_auto(p, ground)
    g.counts[kind]=g.counts.get(kind,0)+1
    if before<14<=battle.xp(p):g.mark('first level',xp=battle.xp(p))
    for v in pets.roster(p):
        if v['id'] not in first:g.mark('wild core',kind=v['kind'],kills=g.counts[kind])
    if g.counts[kind]%5==0:g.mark('hunt',kind=kind,n=g.counts[kind],level=level(p),xp=battle.xp(p))

def reserve_hunt(g,kind,limit):
    # Keep the count on the live session across diagnostic module reloads.
    # 197 has separate budgets for the quest and the later owl recipe.
    if not hasattr(g,'hunts'):g.hunts={}
    key=(kind,limit)
    used=g.hunts.get(key,0)
    assert used<limit,(kind,limit)
    g.hunts[key]=used+1

def farm(g,kind,until,limit=60):
    for _ in range(limit):
        if until():return
        reserve_hunt(g,kind,limit)
        fight(g,kind)
    assert until(),(kind,limit)

def prepare(g):
    a,b=g.pages
    for i,p in enumerate((a,b)):
        market.starter(p,i,**getattr(g,'starter_options',{}).get(i,{}))
    pets.stock(a)
    market.inventory(a)
    g.arrive(a,'057')
    approach(g,139)
    assert g.cmd('quest-submit',status=409)['code']=='QUEST_PREREQUISITE'
    submit(g,1)
    assert g.cmd('quest-submit',status=409)['code']=='QUEST_MATERIAL'
    train(g,'fireball')
    train(g,'heal')
    world.nav(b,'003')
    g.walk('003')

def start(g):
    a,b=g.pages
    # The diagnostic loop reloads this module, not the Chrome pages. The
    # first 003 arrival follows both grants, inventory checks and skill buys.
    if '003' not in g.visited:
        prepare(g)
    assert quest(a,1)['state']=='1'
    assert all(int(skill(a,key)['level'])>=1 for key in ('fireball','heal'))
    if not hasattr(g,'opening_fights'):
        world.wait(b,map='003',moving='false',peers=1)
        world.check_public(g.snapshot(b),g.ids[0])
        g.opening_fights=0
    for i in range(g.opening_fights,7):
        fight(g,(149,201,252)[i%3])
        g.opening_fights=i+1
    assert level(a)>=2
    # A resumed material hunt may have already assigned the first point.
    earned=3*(level(a)-1)
    if battle.meter(a,'#game-points')==[earned]:g.cmd('stat-str')
    assert battle.meter(a,'#game-points')==[earned-1]
    assert battle.meter(a,'#stat-str')==[7]
    for k,v in [(149,354),(201,355),(252,356)]:
        farm(g,k,lambda:market.count(a,v)>0)
    ui.shot(a,'pearls')
    g.walk('057')
    submit(g,1)
    g.move(91,110)
    world.nav(b,'057')
    g.mark('pearls verified')

PRICE={2:30,4:60,0:20,1:20}


def field_supplies(balance):
    # Wild drops can end the hunt early. Reserve enough for the next revival.
    for order in ({2:8,4:3,0:5,1:6},{2:4,4:1,0:2,1:3},{2:2,4:1,0:1,1:1}):
        if sum(PRICE[k]*v for k,v in order.items())+100<=balance:
            return order
    raise ValueError('insufficient field reserve')


def first_chain(g):
    a=g.a
    if quest(a,2)['state']=='0':
        submit(g,2)
        if not market.count(a,357):
            assert g.cmd('quest-submit',status=409)['code']=='QUEST_MATERIAL'
    if quest(a,2)['state']=='1':
        g.walk('023')
        g.move(178,134)
        farm(g,197,lambda:market.count(a,357) and market.count(a,5917))
        submit(g,2)
        g.mark('first quest chain complete')
    assert quest(a,1)['state']==quest(a,2)['state']=='2'
    if world.state(a)['map']!='057':pets.home(a)

def rare_sale(g):
    a=g.a
    # A paused unsubmitted draft can be discarded by an ordinary page
    # reload. Verify the same login, version, wallet and stock before retry.
    gold,stock=market.gold(a),market.count(a,5917)
    assert stock>0
    if 'campaign' in g.failures:
        version=a.locator('#battle-panel').get_attribute('data-version')
        g.snapshot()
        assert a.locator('#battle-panel').get_attribute('data-version')==version
        assert market.gold(a)==gold and market.count(a,5917)==stock
        g.mark('sale inventory verified on reload',version=version,gp=gold,qty=stock)
    counter(a,'shop','sell')
    slot=a.locator('#shop-sell input[data-kind="5917"]').first.get_attribute('data-slot')
    market.basket(a,slot,1,side='sell')
    requests=ui.paths['/api/game']
    a.locator('#sell-submit').click()
    dialog=a.locator('dialog[open] #rare-sale')
    dialog.wait_for()
    assert '55' in dialog.inner_text()
    for selector in ('#sell-cancel','#sell-confirm'):
        dialog.locator(selector).click(trial=True)
    ui.shot(a,'rare-sale-review')
    dialog.locator('#sell-cancel').click()
    dialog.wait_for(state='hidden')
    assert ui.paths['/api/game']==requests and market.gold(a)==gold and market.count(a,5917)==stock
    market.panel(a,False)
    # S4 independently re-quotes, cancels, sells and recovers a batch buy.
    market.shop(a)
    assert market.gold(a)==gold+55-125 and market.count(a,5917)==stock-1
    g.mark('sale and purchase reconciled',before=gold,after=market.gold(a),sold=1)

def supplies(g):
    a=g.a
    before=market.gold(a)
    order=field_supplies(before)
    buy(g,order)
    assert market.gold(a)==before-sum(PRICE[k]*v for k,v in order.items())
    g.mark('field supplies',budget=before,order=order,remaining=market.gold(a))

def starter_pet(g):
    a=g.a
    g.cmd('pet-grant-2')
    g.starter=next(v['id'] for v in pets.roster(a) if v['kind']=='2' and v['state']=='正常')
    g.mark('starter claimed')
    pets.pet(a,g.starter,'team',0)
    pets.pet(a,g.starter,'equip')

def solo_pet(g):
    a,b=g.pages
    world.nav(b,'003')
    g.walk('003')
    world.wait(b,map='003',peers=1,**{'peer-pets':1})
    world.check_public(g.snapshot(b),g.ids[0])
    hp=battle.health(a)
    target=pets.solo(a,g.starter,2)
    battle.victory(a,target)
    assert battle.health(a)[0]==hp[0] or battle.health(a)[0]==battle.health(a)[1]
    pets.pet(a,g.starter,'follow')
    g.mark('independent pet fight')

def three_pets(g):
    a,b=g.pages
    def find(kind):
        return next((r['id'] for r in pets.roster(a) if int(r['kind'])==kind and r['state']=='石化'),None)
    for kind,slot in [(85,1),(2,2)]:
        farm(g,kind,lambda:find(kind),15)
        uid=find(kind)
        if kind==85:g.rabbit=uid
        else:g.ball=uid
        if kind==2:
            pets.home(a)
            pets.pet(a,uid,'revive')
        else:pets.pet(a,uid,'scroll')
        pets.pet(a,uid,'team',slot)
    pets.pet(a,g.ball,'team',0)
    pets.pet(a,g.rabbit,'vault',2)
    pets.pet(a,g.rabbit,'team',1)
    g.walk('003')
    world.wait(b,**{'peer-pets':3})
    g.mark('three pets',roster=pets.roster(a))
    ui.shot(a,'team')
    fight(g,149)
    world.nav(b,'057')

def storage(g):
    market.storage(g.a)

def field(g):
    if not hasattr(g,'field_steps'):g.field_steps=set()
    for step in (first_chain,rare_sale,storage,supplies,starter_pet,solo_pet,three_pets):
        if step.__name__ in g.field_steps:continue
        step(g)
        g.field_steps.add(step.__name__)

def run(g):
    for fn in (start,field):
        if getattr(g,fn.__name__,False):continue
        fn(g)
        setattr(g,fn.__name__,True)
