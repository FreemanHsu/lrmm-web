"""Follow the published gates on foot. The island station is a paid UI action."""
import json
import re
from collections import deque
from importlib import reload
from tests.e2e.campaign.itinerary import MAPS, GATES
from tests.e2e.campaign.maps import ROUTES, ZONES
from tests.e2e.campaign.campaign import PATROLS, battle, fight, market, ui, world
from tests.e2e.windows import dismiss, expose

FIELD_KINDS={'017':53,'023':197,'014':203,'025':101,'002':214,'003':2}

def zone(p):
    return world.state(p)['map']

def at_home(p):
    # A normal gate into 057 stops away from the recovery station.
    state=world.state(p)
    return state['map']=='057' and state['cell']=='91,110' and state['layer']=='254'

def version(p):
    return int(p.locator('#battle-panel').get_attribute('data-version'))

def navigation():
    from tests.e2e.campaign import safe_walk
    return safe_walk

def retrace(start,destination):
    queue=deque([(start,[])])
    seen={start}
    while queue:
        src,path=queue.popleft()
        if src==destination:return path
        for gate in ZONES[src]['portals'] or []:
            target=gate['to']
            # Only a recovery or practice walk can detour. The mandatory
            # itinerary and 88-gate circuit still cross the 006 north patrol.
            if {src,target}=={'006','002'}:continue
            if target in seen:continue
            queue.append((target,path+[(src,gate)]))
            seen.add(target)
    raise AssertionError(('no walking route',start,destination))

def recovery_location(g,p,seat):
    if p in getattr(g,'restoring',{}):return g.restoring[p]
    # A route already in flight during a diagnostic reload may predate
    # that cursor. Read its last confirmed landing from this pair's log.
    with open(g.events.name) as stream:
        for event in reversed([json.loads(line) for line in stream]):
            if event.get('seat')!=seat:continue
            if event['event']=='route restored':return event['dest']
            if event['event']=='field revival':break
    raise AssertionError(('missing recovery position',seat))

def check_rest_pair(g,p,state,v,lines,wallet,xp,hp):
    # The DOM omits silent operations. Never infer adjacent asset versions
    # from its two lines or search older text for a convenient revival.
    response=p.context.request.get(ui.BASE+'/api/state',max_redirects=0)
    assert response.status==200
    snap=response.json()
    assert all(type(n) is int and n>=0 for n in (v,wallet,xp,hp,g.epoch[0],snap['epoch'],
                                               snap['entry_generation'],snap['selection_id']))
    assert snap['phase']=='online' and snap['ready'] is True and snap['epoch']==g.epoch[0]
    assert str(snap['entry_generation'])==state['entry'] and state['moving']=='false'
    assert snap['world']['map']=='057' and snap['world']['motion']['moving'] is False
    player=snap['world']['player']
    assert player['id']==g.ids[0]==state['player']
    assert all(type(n) is int for n in (*player['cell'],player['entry_layer'],player['slot'],player['stats']['hp']))
    assert (player['map'],player['cell'],player['entry_layer'])==('057',[91,110],254)
    assert (player['gold'],player['experience'],player['stats']['hp'])==(str(wallet),str(xp),hp)
    game=snap['world']['game']
    assert type(game['version']) is int and type(game['max_hp']) is int
    assert game['version']==v and game['message']=='开始休息' and game['rest'] is True
    assert game['target']=='' and game['max_hp']==hp and p.locator('#game-rest').inner_text()=='起身'
    assert type(snap['receipts']) is list
    ops=snap['receipts'][:2]
    assert len(ops)==2 and len(lines)==2 and lines[0]=='开始休息'
    for i,op in enumerate(ops):
        assert all(type(op[k]) is int for k in ('version','slot','selection_id'))
        assert op['kind']=='game' and op['version']==v-i and op.get('result')==lines[i]
        assert op['character_id']==player['id'] and op['slot']==player['slot']
        assert op['selection_id']==snap['selection_id']
        assert type(op['request_id']) is str and op['request_id'] and op['request_id'].startswith('tick-')==(i==1)

def record_revival(g,p,src,dest):
    if not hasattr(g,'road_revivals'):g.road_revivals=[]
    seat=g.pages.index(p)
    shown=version(p)
    state=world.state(p)
    assert state['map']=='057' and state['cell']=='91,110' and int(state['layer'])==254
    prior=next((r for r in g.road_revivals if (r['seat'],r.get('rest_version',r['version']))==(seat,shown)),None)
    if prior:
        assert g.pending_routes.get(p) is prior
        return prior
    rows=p.locator('#combat-log div')
    pair=rows.all_text_contents()[:1]==['开始休息']
    v=shown-1 if pair else shown
    assert v>0 and all(r['seat']!=seat or r.get('rest_version',r['version'])<v for r in g.road_revivals)
    if pair:
        assert seat==0 and p is g.a and src==dest==getattr(g,'practice_field',None)=='025'
        assert p not in g.pending_routes and p not in getattr(g,'restoring',{})
    name=f'revival-{seat}-{v}'
    ui.shot(p,name+'-position')
    requests=ui.paths['/api/game']
    expose(p,'#combat-log')
    if pair:
        p.locator('#combat-log').scroll_into_view_if_needed()
        rows.first.scroll_into_view_if_needed()
        assert rows.evaluate_all("""rows=>rows.length>=2&&rows.slice(0,2).every(el=>{
          const r=el.getBoundingClientRect(),log=el.parentNode.getBoundingClientRect();
          return r.height>0&&r.top>=Math.max(0,log.top)&&r.bottom<=Math.min(innerHeight,log.bottom)
            &&[r.top+1,r.bottom-1].every(y=>el.contains(document.elementFromPoint(r.left+r.width/2,y)));
        })""")
    ui.shot(p,name+'-log')
    log=rows.all_text_contents()
    if pair:
        assert len(log)>=2 and log[0]=='开始休息'
        message=log[1]
    else:message=log[0] if log else ''
    fee=re.search(r'已在马吉利塔复活，支付 (\d+) GP，经验、物品与宠物保留',message)
    assert fee,(src,dest,seat,v,message)
    wallet=market.gold(p)
    cost=int(fee[1])
    assert cost==min(30,(wallet+cost)//2)
    hp,total=battle.health(p)
    assert hp==total
    row=dict(seat=seat,version=v,origin=src,dest=dest,fee=cost,gold=wallet,xp=battle.xp(p),result=message)
    if pair:
        assert fee.end()==len(message) and message.count('已在马吉利塔复活')==1
        check_rest_pair(g,p,state,shown,log[:2],wallet,row['xp'],hp)
        row.update(rest_version=shown)
    if p in g.pending_routes:
        row.update(origin=recovery_location(g,p,seat),resume=src)
    dismiss(p,only=('battle',))
    assert version(p)==shown and ui.paths['/api/game']==requests
    g.road_revivals.append(row)
    g.mark('field revival',**row)
    return row

def rejoin(g,ps,src,dest):
    # Capture both copies of the combat log before either player pays to
    # return. A trip can be retried only after a visible server revival.
    if src=='057':return
    if not hasattr(g,'pending_routes'):g.pending_routes={}
    if not hasattr(g,'restoring'):g.restoring={}
    home=[p for p in ps if at_home(p)]
    if home:
        # Inspecting a failed route is not play time.
        pause=g.clock.pause
        g.clock.pause=True
        g.clock.prev=None
        try:
            for p in home:
                g.pending_routes[p]=record_revival(g,p,src,dest)
        finally:
            g.clock.pause=pause
            g.clock.prev=None
    for p in ps:
        row=g.pending_routes.get(p)
        if not row:continue
        assert (row.get('resume',row['origin']),row['dest'])==(src,dest)
        hub=ZONES[src]['walk']
        if hub!='057' and 'fare_version' not in row:
            if zone(p)=='057':
                assert version(p)==row['version']
                g.travel(hub,p)
            # The departure can commit even when the local wait failed.
            # Demand the exact post-travel map, station, version and fee.
            assert zone(p)==hub
            g.arrive(p,hub,ZONES[hub]['stop']['cell'])
            assert market.gold(p)==row['gold']-40 and version(p)==row['version']+1
            row['fare_version']=version(p)
            g.mark('island reentry',seat=row['seat'],revival=row['version'],version=version(p),cost=40)
        for origin,gate in retrace(zone(p),src):
            g.restoring[p]=origin
            approach_gate(g,p,origin,gate)
            world.nav(p,gate['to'])
            expected=gate['arrival']
            arrived=arrival(g,p,origin,gate['to'],expected['cell'])
            assert int(arrived['layer'])==expected['layer']
            g.restoring[p]=gate['to']
            g.mark('route restored',seat=row['seat'],origin=origin,dest=gate['to'],
                   cell=expected['cell'],layer=expected['layer'])
        assert zone(p)==src and battle.xp(p)==row['xp']
        del g.pending_routes[p]
        g.restoring.pop(p,None)

def arrival(g,p,src,dest,cell):
    if src!='057' and not (dest=='057' and tuple(cell)==(91,110)):
        stop=f'#world[data-map="{dest}"][data-moving=false][data-cell="{cell[0]},{cell[1]}"]'
        p.locator(stop+',#world[data-map="057"][data-cell="91,110"][data-layer="254"]').wait_for(timeout=300000)
        if at_home(p):raise AssertionError(('field revival',src,dest,g.pages.index(p)))
    return g.arrive(p,dest,cell)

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

def approach_gate(g,p,src,gate):
    assert zone(p)==src,(zone(p),src,gate['to'])
    navigation().approach(g,p,src,tuple(gate['exit']))
    assert zone(p)==src,(zone(p),src,gate['to'])

def checkpoint(g,ps,zone_id,cell):
    rejoin(g,ps,zone_id,zone_id)
    target=f'{cell[0]},{cell[1]}'
    remaining=[p for p in ps if world.state(p)['cell']!=target]
    if not remaining:return
    if zone_id=='031' and cell==(38,150):
        navigation().simultaneous(g,remaining,zone_id,cell)
        return
    for p in remaining:
        assert zone(p)==zone_id
        navigation().approach(g,p,zone_id,cell,landing=True)
        assert zone(p)==zone_id
        if world.state(p)['cell']==target:continue
        market.fill(p,'path-x',cell[0])
        market.fill(p,'path-y',cell[1])
        with p.expect_response(ui.BASE+'/api/move') as move:
            p.locator('#path-go').click()
        assert move.value.status==200,(zone_id,cell,move.value.json())

def normal(g,component,mode=0,both=False):
    legs=circuit(component,mode%2==1)
    ps=g.pages if both else [g.a]
    for index,(src,idx,gate) in enumerate(legs):
        key=f'{mode}.{component}.{index}'
        if key in g.crossed:continue
        dest=gate['to']
        arr=gate['arrival']
        rejoin(g,ps,src,dest)
        for p in ps:
            if zone(p)==dest:continue
            assert zone(p)==src,(zone(p),src,gate)
            approach_gate(g,p,src,gate)
            if mode%2 and next(i for i,k in enumerate(ZONES[src]['portals']) if k['to']==dest)==idx:
                world.nav(p,dest)
            else:
                portal(g,p,gate)
        for p in ps:
            row=arrival(g,p,src,dest,arr['cell'])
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
        src=ROUTES[name][i-1][1] if i else '057'
        if action=='navigate':
            rejoin(g,ps,src,dest)
            if (src,dest)==('031','067'):navigation().leave_landing(g,ps)
        if action=='move':checkpoint(g,ps,dest,(x,y))
        for p in ps:
            if action=='navigate':
                if zone(p)!=dest:
                    gate=next(v for v in ZONES[src]['portals'] if v['to']==dest)
                    approach_gate(g,p,src,gate)
                    world.nav(p,dest)
            elif action=='travel':
                if zone(p)!=dest:g.travel(dest,p)
        for p in ps:arrival(g,p,src,dest,(x,y))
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
        if not getattr(g,'island_entered',False):
            for p in g.pages:
                if zone(p)=='057':g.travel('111',p)
            g.island_entered=True
        normal(g,'111',both=True)
        g.return_from_island=True
    for p in g.pages:
        if zone(p)=='111':g.travel('057',p)
        g.arrive(p,'057',ZONES['057']['stop']['cell'])
    g.island_gates=True

def run(g):
    if 'explore' in g.failures:reload(navigation())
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
