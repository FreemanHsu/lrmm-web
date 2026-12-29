"""Walk between patrols using the map controls and the displayed nearby list.

A level-one traveller cannot safely use the shortest itinerary across the
populated islands. The home cells are a planning aid only: ordinary patrols
move and their visible positions decide each successive mouse command.
"""
import base64
from collections import Counter
from functools import lru_cache
import heapq
import json
from pathlib import Path
import time

from tests.e2e.campaign.maps import ZONES
from tests.e2e.windows import expose

ROOT=Path(__file__).resolve().parents[3]
DIRECTIONS=[(x,y) for x in (-1,0,1) for y in (-1,0,1) if x or y]
BLOCK=10**8


def distance(a,b):
    return max(abs(a[0]-b[0]),abs(a[1]-b[1]))


@lru_cache(maxsize=1)
def patrols():
    records=json.loads((ROOT/'server/internal/combat/habitats.json').read_bytes())
    sights={}
    for r in records:
        if r['aggro']:
            zone=sights.setdefault(r['zone'],{})
            zone[r['kind']]=max(zone.get(r['kind'],0),min(8,r['sight']))
    rows=json.loads((ROOT/'server/content/v010.json').read_bytes())['catalog']['encounters']
    return sights,rows


@lru_cache(maxsize=3)
def field(zone):
    sights,rows=patrols()
    ground=base64.b64decode(ZONES[zone]['ground'])
    cells={(i//256,i%256) for i in range(65536) if ground[i//8]&(1<<(i%8))}
    risk=Counter()
    for r in rows:
        if r['Zone']!=zone or r['Kind'] not in sights.get(zone,{}):continue
        # A patrol can move four cells from its anchor. Prefer wider paths,
        # but don't assume the entire square is continuously occupied.
        radius=sights[zone][r['Kind']]+4
        a,b=r['Cell']
        for x in range(a-radius,a+radius+1):
            for y in range(b-radius,b+radius+1):
                d=max(abs(a-x),abs(b-y))
                risk[x,y]+=(1+radius-d)**3
    return cells,risk


def edges(cells,point,exit_cell):
    x,y=point
    for dx,dy in DIRECTIONS:
        q=x+dx,y+dy
        if q not in cells and q!=exit_cell:continue
        if dx and dy and ((x+dx,y) not in cells or (x,y+dy) not in cells):continue
        yield q,14 if dx and dy else 10


@lru_cache(maxsize=2)
def costs(zone,exit_cell):
    # Reverse shortest paths supply the lower bound for a new path after
    # every patrol update. No other gate may be used as a shortcut.
    cells,risk=field(zone)
    best={exit_cell:0}
    queue=[(0,exit_cell)]
    while queue:
        cost,q=heapq.heappop(queue)
        if cost!=best[q]:continue
        step=cost+risk.get(q,0)
        for p,d in edges(cells,q,exit_cell):
            alt=step+d
            if alt<best.get(p,float('inf')):
                best[p]=alt
                heapq.heappush(queue,(alt,p))
    return best


def danger(zone,monsters):
    # The visible list excludes corpses. Allow a buffer for one or two
    # patrol steps during a short walk. Never command a visible aggro tile.
    sight=patrols()[0][zone]
    area=Counter()
    for kind,x,y in monsters:
        if kind not in sight:continue
        radius=sight[kind]
        for i in range(-radius-3,radius+4):
            for j in range(-radius-3,radius+4):
                gap=max(abs(i),abs(j))-radius
                area[x+i,y+j]+=BLOCK if gap<=0 else (0,350,80,12)[gap]
    return area


def plan(zone,origin,exit_cell,area):
    cells,risk=field(zone)
    lower=costs(zone,exit_cell)
    assert origin in lower,('no ground route',zone,origin,exit_cell)
    prev={}
    best={origin:0}
    queue=[(lower[origin],0,origin)]
    while queue:
        _,cost,p=heapq.heappop(queue)
        if p==exit_cell:break
        if cost!=best[p]:continue
        for q,d in edges(cells,p,exit_cell):
            if q not in lower:continue
            price=cost+d+risk.get(q,0)+area.get(q,0)
            if price<best.get(q,float('inf')):
                prev[q]=p
                best[q]=price
                heapq.heappush(queue,(price+lower[q],price,q))
    path=[]
    q=exit_cell
    while q!=origin:
        path.append(q)
        q=prev[q]
    path.reverse()
    return path


def waypoint(zone,origin,path,area):
    # Click at most eight cells ahead. Only combine steps whose entire
    # shortest-path rectangle is clear. This covers all equal-cost paths
    # the normal UI or server could choose, including diagonal shoulders.
    cells,risk=field(zone)
    if not path or area[path[0]]>=BLOCK:return None
    goal=path[0]
    for n,p in enumerate(path[:8],1):
        if distance(p,origin)!=n or area[p]>=BLOCK:break
        left,right=sorted((origin[0],p[0]))
        top,bottom=sorted((origin[1],p[1]))
        rectangle=[(x,y) for x in range(left,right+1) for y in range(top,bottom+1)]
        if any(c!=p and c not in cells or area[c]>=BLOCK for c in rectangle if c!=origin):break
        if any(area[c]>=350 or risk.get(c,0)>64 for c in rectangle) and n>3:break
        goal=p
    return goal


def nearby(page):
    zone,loc,monsters=page.evaluate("""()=>{
        const d=document.querySelector('#world').dataset;
        return [d.map,d.cell,[...document.querySelector('#monster-list').options]
            .map(o=>[Number(o.dataset.kind),...o.dataset.cell.split(',').map(Number)])];
    }""")
    return zone,tuple(map(int,loc.split(','))),monsters


def approach(g,p,zone,exit_cell):
    """Leave the final gate activation to the original itinerary assertion."""
    if zone not in patrols()[0]:return
    exit_cell=tuple(exit_cell)
    start=time.monotonic()
    current,origin,_=nearby(p)
    assert current==zone,(current,zone)
    if distance(origin,exit_cell)<=4:return
    costs(zone,exit_cell)
    expose(p,'#path-x')
    steps=waits=0
    recent=Counter()
    while time.monotonic()-start<300:
        current,pos,mobs=nearby(p)
        assert current==zone,('unexpected return',zone,current,pos)
        area=danger(zone,mobs)
        # Two different sets of visible monsters must not make the player
        # alternate forever between opposite edges of the same clearing.
        recent[pos]+=1
        for cell,visits in recent.items():
            if visits>1:area[cell]+=min(6000,600*(visits-1))
        path=plan(zone,pos,exit_cell,area)
        goal=waypoint(zone,pos,path,area)
        if goal is None or recent[goal] and not area[pos] and waits<steps+2:
            waits+=1
            p.wait_for_timeout(300)
            continue
        if goal==exit_cell:
            g.mark('approach gate',zone=zone,start=origin,exit=exit_cell,at=pos,clicks=steps,waits=waits)
            return
        x,y=goal
        p.locator('#path-x').fill(str(x))
        p.locator('#path-y').fill(str(y))
        with p.expect_response('**/api/move') as r:
            p.locator('#path-go').click()
        assert r.value.status==200,(zone,pos,goal,r.value.status)
        p.wait_for_function("""([z,cell])=>{
            const d=document.querySelector('#world').dataset;
            return d.map!==z || (d.moving==='false' && d.cell===cell);
        }""",arg=[zone,f'{x},{y}'],timeout=10000)
        steps+=1
    raise AssertionError(('patrol crossing timeout',zone,origin,exit_cell,steps,waits))
