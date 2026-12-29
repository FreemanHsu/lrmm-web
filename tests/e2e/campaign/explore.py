"""Follow the published gates on foot. The island station is a paid UI action."""
from tests.e2e.campaign.itinerary import MAPS, GATES
from tests.e2e.campaign.maps import ROUTES, ZONES
from tests.e2e.campaign.campaign import PATROLS, fight, market, ui, world

FIELD_KINDS={'017':53,'023':197,'014':203,'025':101,'002':214,'003':2}

def zone(p):
    return world.state(p)['map']

def circuit(start,reverse=False):
    # All 88 ordinary exits have a reverse entrance in their component.
    # Hierholzer's traversal includes distinct exits to the same destination.
    routes={k:list(enumerate(v['portals'] or []))[::(-1 if reverse else 1)] for k,v in ZONES.items()}
    stack=[(start,None)]
    trail=[]
    while stack:
        src=stack[-1][0]
        if routes[src]:
            index,gate=routes[src].pop()
            stack.append((gate['to'],(src,index,gate)))
        else:
            _,via=stack.pop()
            if via:trail.append(via)
    trail.reverse()
    now=start
    for src,_,gate in trail:
        assert src==now
        now=gate['to']
    assert now==start
    return trail

def portal(g,p,gate):
    x,y=gate['exit']
    market.fill(p,'path-x',x)
    market.fill(p,'path-y',y)
    with p.expect_response(ui.BASE+'/api/move') as r:
        p.locator('#path-go').click()
    assert r.value.status==200,(gate['to'],r.value.json())

def normal(g,component,mode=0,both=False):
    legs=circuit(component,mode%2==1)
    ps=g.pages if both else [g.a]
    for index,(src,idx,gate) in enumerate(legs):
        key=f'{mode}.{component}.{index}'
        if key in g.crossed:continue
        dest=gate['to']
        arr=gate['arrival']
        for p in ps:
            if zone(p)==dest:continue
            assert zone(p)==src,(zone(p),src,gate)
            if mode%2 and next(i for i,k in enumerate(ZONES[src]['portals']) if k['to']==dest)==idx:
                world.nav(p,dest)
            else:
                portal(g,p,gate)
        for p in ps:
            row=g.arrive(p,dest,arr['cell'])
            assert int(row['layer'])==arr['layer']
        if both:
            world.wait(g.a,peers=1)
            world.wait(g.b,peers=1)
        g.crossed.add(key)
        g.gates.add((src,idx))
        g.mark('gate',origin=src,exit=gate['exit'],dest=dest,cell=arr['cell'],layer=arr['layer'],pair=both,mode=mode)
        if mode==0:
            ui.shot(g.a,'gate-'+src+'-'+str(idx))
        if mode>0 and dest in FIELD_KINDS and not both:
            k=FIELD_KINDS[dest]
            g.move(*PATROLS[k][0])
            fight(g,k)
        if mode>0 and g.clock.active>7220:
            return

def tour(g,name,both=True):
    for i,(action,dest,x,y) in enumerate(ROUTES[name]):
        key=(name,i)
        if key in g.toured:continue
        ps=g.pages if both else [g.a]
        for p in ps:
            if action=='navigate':
                if zone(p)!=dest:world.nav(p,dest)
            elif action=='travel':
                if zone(p)!=dest:g.travel(dest,p)
            elif action=='move':
                g.move(x,y,p)
        for p in ps:g.arrive(p,dest,(x,y))
        if both:
            world.wait(g.a,peers=1)
            world.wait(g.b,peers=1)
        if action=='move' and dest in ('031','038','130'):
            ui.shot(g.a,f'check-{dest}-{x}-{y}')
            if dest=='038':
                g.move(110,68,blocked=True)
                assert world.state(g.a)['cell']=='111,68'
                g.mark('038 verified obstruction')
        g.toured.add(key)
        g.mark('itinerary',route=name,index=i,action=action,zone=dest,cell=[x,y],both=both)

def island_crossings(g):
    # A diagnosis may split the pair's return. Do not send the first
    # passenger back to the island or collect the departure fare twice.
    if not getattr(g,'return_from_island',False):
        for p in g.pages:
            if zone(p)=='057':g.travel('111',p)
        normal(g,'111',both=True)
        g.return_from_island=True
    for p in g.pages:
        if zone(p)=='111':g.travel('057',p)
        g.arrive(p,'057',ZONES['057']['stop']['cell'])
    g.island_gates=True

def run(g):
    if not hasattr(g,'toured'):
        g.toured=set()
        g.crossed=set()
        g.gates=set()
        for p in g.pages:
            g.walk('057',p)
            g.move(91,110,p)
        world.check_public(g.snapshot(g.b),g.ids[0])
    for name in ('starter','islands','main'):tour(g,name)
    assert MAPS==g.visited
    g.mark('37 verified maps',visited=sorted(g.visited))
    if not getattr(g,'island_gates',False):
        island_crossings(g)
    normal(g,'057',both=False)
    assert g.gates==GATES
    g.mark('88 gate directions verified')
