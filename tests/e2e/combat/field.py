"""Walk both directions in Chrome. Sample dispatched SSE, never inject world state."""
from itertools import groupby
import json
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.combat import browser as battle
from tests.e2e.windows import canvas_point, dismiss, walk_to

world, ui = battle.world, battle.ui
ART = ROOT / 'var/field/browser'
ART.mkdir(exist_ok=True, parents=True)
ui.ART = ART
LAKE = (57, 211)


def observe(p, rows, calls):
    def message(event):
        w = json.loads(event['data'])['state'].get('world')
        if not w or not w.get('player'):
            return
        # Keep only public positions, clock and event size. No accounts, cookies,
        # chat, operation receipts or snapshots of another player's character.
        mobs = [(m['id'], m['kind'], *m['cell'], m['hp']) for m in w.get('monsters') or []]
        rows.append(dict(t=w['clock']['server_tick'], z=w['map'], cell=w['player']['cell'],
                         mobs=mobs, size=len(event['data'].encode())))
    def response(r):
        if r.url in (ui.BASE+'/api/move', ui.BASE+'/api/game'):
            body = r.request.post_data_json
            calls.append([body['action'], r.status, body.get('target')])
    cdp = p.context.new_cdp_session(p)
    cdp.on('Network.eventSourceMessageReceived', message)
    cdp.send('Network.enable')
    p.on('response', response)
    return cdp


def on_screen(row, canvas):
    a, b = row['cell']
    w, h = canvas
    return [m for m in row['mobs'] if m[4] and
            -w/2 <= (m[2]-a+m[3]-b)*32 < w/2 and -h/2 <= (m[3]-b-m[2]+a)*16 < h/2]


def segment(rows, canvas, zone):
    samples = [next(group) for _, group in groupby((r for r in rows if r['z']==zone), lambda r:r['cell'])]
    assert samples
    gaps = [max(abs(a-b) for a,b in zip(l['cell'], r['cell'])) for l,r in zip(samples,samples[1:])]
    def measure(groups):
        counts = [len(group) for group in groups]
        return dict(first=next((i for i,v in enumerate(counts) if v), None),
                    empty=max((len(list(g)) for seen,g in groupby(counts,bool) if not seen), default=0),
                    median=statistics.median(counts), peak=max(counts),
                    kinds=sorted({m[1] for group in groups for m in group}))
    return dict(cells=len(samples), skipped=sum(max(0,n-1) for n in gaps),
                server=measure([[m for m in r['mobs'] if m[4]] for r in samples]),
                screen=measure([on_screen(r,canvas) for r in samples]))


def hunt(p, rows, calls, canvas):
    # Use an opaque pixel on a reachable, distant, low-level monster.
    for _ in range(12):
        p.wait_for_timeout(350)
        row = rows[-1]
        a,b = row['cell']
        targets = []
        for uid,kind,x,y,_hp in on_screen(row,canvas):
            d = max(abs(x-a),abs(y-b))
            if kind in (1,2) and d>5 and abs(x+y-a-b)<14 and abs(y-x-b+a)<18:
                targets.append((d,uid,kind,x,y))
        if not targets:
            if row['cell'] != list(LAKE):
                walk_to(p, LAKE)
                dismiss(p)
            continue
        d,uid,kind,x,y = min(targets)
        point = canvas_point(p,(x,y),(0,-20))
        world.screen(p).hover(position=point)
        if world.state(p).get('aim') != 'attack':
            continue
        begin = len(calls)
        world.screen(p).click(position=point)
        for _ in range(30):
            p.wait_for_timeout(150)
            if any(op=='attack' and status==200 for op,status,_ in calls[begin:]):
                break
        if not any(op=='attack' and status==200 for op,status,_ in calls[begin:]):
            continue
        actions = calls[begin:]
        assert actions[0][:2] == ['move',200] and actions[-1] == ['attack',200,uid], actions
        world.record('click',distance=d,cell=[x,y],kind=kind,commands=[r[:2] for r in actions])
        ui.shot(p,'attack')
        battle.victory(p,uid)
        assert battle.xp(p)>0
        return uid,kind
    raise AssertionError(('no distant click', rows[-1], calls[-6:]))


def run(browser):
    p = world.page(browser)
    rows, calls = [], []
    cdp = observe(p, rows, calls)
    assert ui.login(p,'A') == []
    cid = ui.create(p,0)
    world.enter(p,ui.NAMES[0],cid)
    dismiss(p)
    canvas = world.screen(p).evaluate('c=>[c.width,c.height]')
    p.evaluate("""()=>{window.frameTimes=[];function f(t){frameTimes.push(t);requestAnimationFrame(f)}
                  requestAnimationFrame(f)}""")
    def go(zone):
        src = world.state(p)['map']
        start = len(rows)-1
        world.nav(p,zone)
        world.wait(p,map=zone,moving='false')
        p.wait_for_timeout(400)
        result = segment(rows[max(start,0):],canvas,src)
        assert rows[-1]['z']==zone
        if src=='057':
            assert not result['server']['peak']
        if src=='003' and result['cells']>100:
            assert result['server']['empty'] < 98
        world.record('walk',src=src,to=zone,arrival=rows[-1]['cell'],
                     near=len(rows[-1]['mobs']),projected=len(on_screen(rows[-1],canvas)),**result)
        ui.shot(p,src+'-'+zone)
    go('003')
    walk_to(p,LAKE)
    dismiss(p)
    p.wait_for_timeout(400)
    ui.shot(p,'lake')
    seen = on_screen(rows[-1],canvas)
    world.record('lake',near=len(rows[-1]['mobs']),projected=[m[1] for m in seen])
    assert {1,2}.issubset(m[1] for m in seen)
    uid,kind = hunt(p,rows,calls,canvas)
    dead = next(r['t'] for r in rows if any(m[0]==uid and not m[4] for m in r['mobs']))
    # Only one player and one kill so far. A serial above the entire initial
    # population identifies a replacement, even among overlapping patrols.
    population = json.loads((ROOT/'server/content/v010.json').read_bytes())['counts']['encounters']
    end = time.monotonic()+86
    gone = None
    while time.monotonic()<end:
        p.wait_for_timeout(200)
        if gone is None and not any(m[0]==uid for m in rows[-1]['mobs']):
            gone = rows[-1]['t']
        if any(m[1]==kind and int(m[0].rsplit('-',1)[1])>population for m in rows[-1]['mobs']):
            break
    else:
        raise AssertionError(('no replacement',rows[-1]))
    wait = rows[-1]['t']-dead
    assert gone and 4300<=gone-dead<=6700 and 14000<=wait<=82000, (dead,gone,wait)
    world.record('replacement',corpse_ms=gone-dead,respawn_ms=wait)
    # Kill another nearby patrol and actually leave, then return after the crossing.
    enemy = battle.attack(p,kind)
    battle.victory(p,enemy)
    assert battle.xp(p)>=4
    dismiss(p)
    walk_to(p,(24,182))
    go('006')
    go('023')
    walk_to(p,(45,161))
    go('006')
    go('003')
    go('057')
    go('003')
    walk_to(p,LAKE)
    p.wait_for_timeout(500)
    ui.shot(p,'lake-return')
    assert not any(m[0] in (uid,enemy) for m in rows[-1]['mobs'])
    assert {1,2}.issubset(m[1] for m in rows[-1]['mobs'])
    world.record('return',near=len(rows[-1]['mobs']),projected=len(on_screen(rows[-1],canvas)))
    go('017')
    walk_to(p,(53,164))
    go('003')
    go('057')
    go('160')
    walk_to(p,(43,96))
    go('057')
    assert not ui.errors, ui.errors
    frames = p.evaluate('()=>frameTimes')
    frame_ms = [round(b-a,2) for a,b in zip(frames,frames[1:])]
    def quantiles(ns):
        return dict(median=statistics.median(ns),p95=sorted(ns)[int(len(ns)*.95)],peak=max(ns))
    world.record('sample',chrome=browser.version,canvas=canvas,frames=len(frames),frame_ms=quantiles(frame_ms),
                 messages=len(rows),payload_bytes=quantiles([r['size'] for r in rows]))
    (ART/'report.json').write_text(json.dumps(world.events,ensure_ascii=False,indent=2)+'\n')
    (ART/'cells.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
    cdp.detach()
    ui.logout(p)


if __name__=='__main__':
    world.main(run)
