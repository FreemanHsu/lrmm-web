"""Late-game gathering, the second recipe and return trips on the same login."""
from tests.e2e.campaign.campaign import (PATROLS,ui,world,pets,market,battle,level,fight,farm,buy,use,mana,skill)
from tests.e2e.campaign.adventure import KEYS, spell_target
from tests.e2e.campaign.cores import reserve
from tests.e2e.campaign.explore import (FIELD_KINDS,normal,zone,arrival,approach_gate,
                                       rejoin,retrace,at_home)
from tests.e2e.windows import counter, expose, station

def finish_leg(g):
    p,origin,gate=g.practice_leg
    dest=gate['to']
    rejoin(g,[p],origin,dest)
    if zone(p)!=dest:
        approach_gate(g,p,origin,gate)
        world.nav(p,dest)
    expected=gate['arrival']
    state=arrival(g,p,origin,dest,expected['cell'])
    assert int(state['layer'])==expected['layer']
    g.mark('practice crossing',seat=g.pages.index(p),origin=origin,dest=dest,
           cell=expected['cell'],layer=expected['layer'])
    g.practice_leg=None

def walk(g,dest,p=None):
    # Normal walking-menu navigation can silently take the 006 north
    # shortcut. Inspect each published gate and its exact landing instead.
    p=p or g.a
    if getattr(g,'practice_leg',None):finish_leg(g)
    for origin,gate in retrace(zone(p),dest):
        g.practice_leg=(p,origin,gate)
        finish_leg(g)
    assert zone(p)==dest

def gather_owls(g):
    a=g.a
    if not getattr(g,'owl_space',False):
        walk(g,'057')
        g.move(91,110)
        reserve(g,2)
        g.owl_space=True
    walk(g,'023')
    g.practice_field='023'
    def find(kind):
        return next((p for p in pets.roster(a) if p['kind']==str(kind) and p['place']=='pocket'),None)
    for kind in [193,197]:
        # The old entry at (34,173) is more than a hundred cells from
        # today's habitats. Start on the published patrol when necessary.
        farm(g,kind,lambda:find(kind),25)
        g.mark('owl material',kind=kind,kills=g.counts.get(kind,0))
    main,sub=find(197),find(193)
    pets.home(a)
    g.practice_field=None
    g.owl_pair=(main['id'],sub['id'])
    g.owl_turn=1

def mix_owls(g):
    a=g.a
    main,sub=g.owl_pair
    turn=g.owl_turn
    assert 1<=turn<=3
    price=200 if turn==1 else 50
    if not getattr(g,'owl_receipt',None):
        a.locator('#pet-main').select_option(main)
        a.locator('#pet-sub').select_option(sub)
        preview=a.locator('#pet-preview').inner_text()
        assert f'本次 {price} GP' in preview and '技艺 2' in preview,preview
        if turn==3:assert '本次必成' in preview and '100%' in preview
        before=market.gold(a)
        prior=pets.roster(a)
        a.locator('#pet-mix').click()
        assert f'本次扣除 {price} GP' in a.locator('#pet-review-detail').inner_text()
        result=g.cmd('pet-confirm')['result']
        g.owl_receipt=(turn,price,preview,result,before,prior)
    # An interrupted postcondition check must verify the same receipt
    # before another attempt can be considered.
    attempt,cost,preview,result,before,prior=g.owl_receipt
    assert (attempt,cost)==(turn,price)
    assert market.gold(a)==before-price
    after=pets.roster(a)
    ids={r['id'] for r in prior}
    assert {main,sub}<=ids
    product=next((q for q in after if q['id'] not in ids),None)
    if product:
        assert int(product['kind'])==137 and len(after)==len(prior)-1
        assert {r['id'] for r in after}==(ids-{main,sub})|{product['id']}
        assert product['id'] not in (main,sub)
    else:
        assert after==prior and turn<3
    g.mark('advanced mix',preview=preview,result=result,attempt=turn,cost=price)
    g.owl_product=product
    g.owl_turn+=1
    g.owl_receipt=None

def owls(g):
    a=g.a
    if not hasattr(g,'owl_pair'):gather_owls(g)
    if not getattr(g,'owl_direction',False):
        main,sub=g.owl_pair
        for uid in g.owl_pair:
            if pets.byid(a,uid)['state']!='正常':pets.pet(a,uid,'revive')
        pets.caretaker(a)
        a.locator('#pet-main').select_option(sub)
        a.locator('#pet-sub').select_option(main)
        assert a.locator('#pet-mix').is_disabled()
        g.mark('reverse direction disabled',text=a.locator('#pet-preview').inner_text())
        g.owl_direction=True
    while not getattr(g,'owl_product',None):mix_owls(g)
    uid=g.owl_product['id']
    if pets.byid(a,uid)['place']!='vault':
        assert not any(row['place']=='vault' and int(row['slot'])==17 for row in pets.roster(a))
        pets.pet(a,uid,'vault',17)
    stored=pets.byid(a,uid)
    assert stored['place']=='vault' and int(stored['slot'])==17 and int(stored['kind'])==137
    ui.shot(a,'advanced')
    g.mark('advanced product stored',pet=uid)
    g.owl_stored=True

def service(g):
    a=g.a
    walk(g,'057')
    g.move(91,110)
    if not getattr(g,'shop_checked',False):
        if market.count(a,5917):market.shop(a)
        g.shop_checked=True
    if market.count(a,431)<4:buy(g,{2:8})
    # Retain room in the pocket for further core drops.
    pocket=[r for r in pets.roster(a) if r['place']=='pocket']
    used={int(r['slot']) for r in pets.roster(a) if r['place']=='vault'}
    for row in pocket[4:]:
        slot=next((x for x in range(80) if x!=17 and x not in used),None)
        if slot is None:break
        pets.pet(a,row['id'],'vault',slot)
        used.add(slot)
    if not getattr(g,'bank_paid',False):
        counter(a,'storage')
        market.fill(a,'bank-amount',500)
        g.cmd('bank-in')
        g.bank_paid=True
    market.panel(a,False)
    g.shop_checked=g.bank_paid=False

def stations(g):
    a=g.a
    def drop(route):
        response=route.fetch()
        assert response.status==200
        route.abort()
    if not hasattr(g,'fare_departure'):
        walk(g,'057')
        g.move(91,110)
        gold=market.gold(a)
        station(a)
        a.locator('#travel-list').select_option('130')
        a.route(ui.BASE+'/api/game',drop,times=1)
        with a.expect_response(lambda r:'/api/operations/' in r.url) as recovered:
            a.locator('#travel-submit').click()
        assert recovered.value.status==200 and recovered.value.json()['replayed']
        g.fare_departure=gold
    if not getattr(g,'fare_checked',False):
        g.arrive(a,'130',(133,158))
        assert market.gold(a)==g.fare_departure-40
        g.fare_checked=True
    if not hasattr(g,'merchants'):
        if zone(a)=='130':g.travel('057')
        g.arrive(a,'057',(91,110))
        assert market.gold(a)==g.fare_departure-40
        g.mark('recovered fare',before=g.fare_departure,after=market.gold(a))
        g.merchants=set()
    for dest,x,y in [('059',74,227),('063',46,191)]:
        if dest in g.merchants:continue
        walk(g,dest)
        g.practice_field=dest
        g.move(x,y)
        before=market.gold(a)
        doses=market.count(a,8345)
        buy(g,{1:5})
        assert market.count(a,8345)==doses+5 and market.gold(a)==before-100
        g.mark('field merchant',zone=dest,mp_doses=doses+5,balance=market.gold(a))
        g.merchants.add(dest)
        g.practice_field=None
        ui.shot(a,'merchant-'+dest)

def field_rest(p):
    """A recovery in 057 also fills HP and turns the button back to 休息."""
    pos=world.state(p)
    assert pos['map']=='025',('practice interrupted',pos['map'])
    entry=int(pos['entry'])
    same=f'#world[data-map="025"][data-entry="{entry}"]'
    hp,maximum=battle.health(p)
    if hp>=maximum:
        assert p.locator(same).count()==1
        return
    expose(p,'#game-rest')
    def toggle(label,result):
        # Bind the actual click to this visit and direction of the toggle.
        button=p.locator(f'body:has({same}) #game-rest:text-is("{label}")')
        assert button.count()==1,('practice rest interrupted',entry,label)
        with p.expect_response(ui.BASE+'/api/game') as r:
            button.click(timeout=3000)
        assert r.value.status==200
        op=r.value.json()
        assert op['result']==result
        p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",arg=op['version'])
    if p.locator('#game-rest').inner_text()=='休息':toggle('休息','开始休息')
    p.wait_for_function(r"""same=>{
      if(!document.querySelector(same))return true;
      const [h,m]=document.querySelector('#battle-hud .party-card:first-child .hp').textContent.match(/\d+/g);
      return h===m;
    }""",arg=same,timeout=max(30000,(maximum-hp)*100+6000))
    toggle('起身','结束休息')

def spell_practice(g):
    """Use the normal skill panel to check each cooldown and both random outcomes."""
    a=g.a
    walk(g,'025')
    g.practice_field='025'
    g.move(*PATROLS[101][0])
    checked=set()
    observed=set()
    for turn in range(12):
        for key in KEYS:
            if battle.health(a)[0]<125:use(g,8344)
            a.locator(f'#skill-list option[value="{key}"][data-remaining="0"]').wait_for(state='attached',timeout=18000)
            hostile=key not in ('heal','focus','chorus')
            if hostile:spell_target(a,101)
            if key=='bite':
                expose(a,'#pet-list')
                a.locator('#pet-list').select_option(g.starter)
            def pool():
                return int(pets.byid(a,g.starter)['effectiveMp']) if key=='bite' else mana(a)[0]
            expose(a,'#skill-list')
            a.locator('#skill-list').select_option(key)
            before=pool()
            cost=int(skill(a,key)['mp'])
            r=g.cmd('skill-cast',status=None)
            if r.get('code')=='INVALID_TARGET':
                assert pool()==before
                g.mark('range rejection',key=key)
                continue
            if before<cost:
                assert r['code']=='INSUFFICIENT_MP' and pool()==before
                assert skill(a,key)['remaining']=='0'
                observed.add('缺魔')
                g.mark('insufficient mana',key=key,mp=before,cost=cost)
                if key=='bite':pets.pet(a,g.starter,'mp')
                else:use(g,8345)
                continue
            assert not r.get('code') and pool()==before-cost,(key,r,before,pool())
            a.locator('#skill-status[data-casting=""]').wait_for(state='attached',timeout=4000)
            log=a.locator('#combat-log div').all_text_contents()
            outcome=' '.join(log[:next((i for i,t in enumerate(log) if '正在施放' in t),len(log))])
            for word in ('抵挡了','落空'):
                if word in outcome and word not in observed:
                    observed.add(word)
                    ui.shot(a,'resist' if word=='抵挡了' else 'miss')
            if key not in checked:
                # Never auto-wait a disabled control into a fresh cast. Leave
                # service denial to combat's direct cooldown tests.
                left=int(skill(a,key)['remaining'])
                if not left:continue
                assert a.locator('#quick-'+key).is_disabled()
                button=a.locator('#skill-cast')
                assert button.is_disabled() and '冷却' in button.inner_text()
                remaining=pool()
                requests=ui.paths['/api/game']
                a.wait_for_timeout(180)
                assert ui.paths['/api/game']==requests and pool()==remaining
                checked.add(key)
                g.mark('cooldown locked',key=key,mp=remaining,seconds=left,writes=0)
            g.mark('practice spell',key=key,result=outcome,mp=before,cost=cost)
        if len(checked)==len(KEYS) and len(observed)==3:break
    assert checked==set(KEYS) and '缺魔' in observed
    g.mark('skill boundaries',checks=sorted(checked),outcomes=sorted(observed))
    # Resolve the remaining encounter before the next walking route.
    for _ in range(3):fight(g,101)
    g.practice_field=None

def expedition(g,index):
    a=g.a
    locations=[(dest,k) for dest,k in FIELD_KINDS.items() if dest!='003']
    if index%2==0:locations.reverse()
    for dest,kind in locations:
        walk(g,dest)
        g.practice_field=dest
        g.move(*PATROLS[kind][0])
        for n in range(12):
            if g.clock.active>=7220:
                g.practice_field=None
                return
            if n%5==0:
                if battle.meter(a,'#battle-hud .party-card:first-child .mp')[0]<10 and market.count(a,8345):use(g,8345)
                if a.locator('#quick-focus').is_enabled():g.cmd('quick-focus',status=None)
            fight(g,kind)
        g.mark('expedition',cycle=index,map=dest,level=level(a),xp=battle.xp(a))
        g.practice_field=None
    service(g)

def run(g):
    a,b=g.pages
    if getattr(g,'practice_leg',None):finish_leg(g)
    field=getattr(g,'practice_field',None)
    if field and (at_home(a) or a in getattr(g,'pending_routes',{})):
        rejoin(g,[a],field,field)
    if not getattr(g,'advanced',False):
        if not getattr(g,'owl_stored',False):owls(g)
        service(g)
        g.advanced=True
    if not getattr(g,'stations_checked',False):
        stations(g)
        g.stations_checked=True
    if not getattr(g,'spells_checked',False):
        spell_practice(g)
        g.spells_checked=True
    if not hasattr(g,'cycle'):g.cycle=1
    while g.clock.active<7220:
        if g.cycle%2:
            expedition(g,g.cycle//2)
        else:
            # Walk and play in reverse order, testing repeat crossings after
            # growth. The second player stays connected in the same world.
            if not getattr(g,'repeat_circuit',False):
                walk(g,'057')
                g.repeat_circuit=True
            normal(g,'057',mode=g.cycle//2,both=False)
            g.repeat_circuit=False
        g.cycle+=1
        g.mark('leg complete',level=level(a),xp=battle.xp(a))
    for p in g.pages:
        walk(g,'057',p)
        g.move(91,110,p)
        world.wait(p,moving='false')
    world.wait(b,peers=1,**{'peer-pets':3})
    world.check_public(g.snapshot(b),g.ids[0])
    world.check_public(g.snapshot(a),g.ids[1])
    g.mark('rendezvous',login_requests=ui.paths['/api/login'])
    ui.shot(a,'finish')
