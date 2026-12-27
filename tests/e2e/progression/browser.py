"""Unseeded progression entry and field shops. No time credit."""
from pathlib import Path
import json
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tests.e2e.campaign.explore import circuit, portal, world, ui, market
from tests.e2e.campaign.maps import ZONES
from tests.e2e.combat.browser import new_pair, command
from tests.e2e.windows import counter, expose, station
ui.ART=ROOT/'var/s8/frontier'
ui.ART.mkdir(exist_ok=True,parents=True)

def arrive(p,zone,pos):
    x,y=pos['cell']
    p.locator(f'#world[data-map="{zone}"][data-cell="{x},{y}"][data-moving=false]').wait_for(timeout=240000)
    assert world.state(p)['layer']==str(pos['layer'])
    assert zone in p.locator('#position').inner_text()
    assert p.locator('#world').evaluate("""c=>new Set(new Uint32Array(
      c.getContext('2d').getImageData(0,0,c.width,c.height).data.buffer)).size>500""")
    world.record('arrival',zone=zone,cell=pos['cell'],layer=pos['layer'])
    ui.shot(p,'field-'+zone)

def travel(p,target):
    src=world.state(p)
    here=src['map']
    stop=ZONES[here]['stop']
    x,y=stop['cell']
    if src['cell']!=f'{x},{y}':
        market.fill(p,'path-x',x)
        market.fill(p,'path-y',y)
        with p.expect_response(ui.BASE+'/api/move') as r:
            p.locator('#path-go').click()
        assert r.value.status==200
        arrive(p,here,dict(stop,layer=int(src['layer'])))
    before=market.gold(p)
    station(p)
    p.locator('#travel-list').select_option(target)
    command(p,'travel-submit')
    arrive(p,target,ZONES[target]['stop'])
    assert market.gold(p)==before-(40 if here=='057' else 0)

def run(browser):
    pages,_=new_pair(browser)
    for i,p in enumerate(pages):
        market.starter(p,i)
        assert p.locator('#quest-list option').count()==len(json.loads((ROOT/"server/content/v010.json").read_bytes())["catalog"]["quests"])
        keys=p.locator('#skill-list option').evaluate_all('a=>a.map(n=>n.value)')
        assert len(keys)==9 and keys[-1]==('cleave','siphon')[i]
        expose(p,'#skill-list')
        p.locator('#skill-list').select_option(keys[-1])
        assert 'Lv.21' in p.locator('#skill-detail').inner_text()
        assert command(p,'skill-learn',409)['code']=='LEVEL_LOW'
        assert market.gold(p)==1000
    a,b=pages
    done=set()
    for station in ['244','091','072']:
        travel(a,station)
        world.wait(b,map='057',peers=0)
        counter(a)
        a.locator('#shop-tier').select_option('1')
        assert a.locator('#shop-buy input').count()==62
        before=market.gold(a)
        n=market.count(a,4338)
        market.basket(a,6,1)
        command(a,'buy-submit')
        assert market.count(a,4338)==n+1 and market.gold(a)==before-45
        market.panel(a,False)
        for src,idx,gate in circuit(station):
            assert world.state(a)['map']==src
            portal(None,a,gate)
            arrive(a,gate['to'],gate['arrival'])
            done.add((src,idx))
            world.record('gate',src=src,index=idx,to=gate['to'])
        travel(a,'057')
        world.wait(a,peers=1)
    assert len(done)==18 and market.gold(a)==580 and market.gold(b)==1000
    world.record('field services and return',gates=len(done),gp=market.gold(a))
    assert not ui.errors,ui.errors
    for p in pages:ui.logout(p)
    (ui.ART/'verified.json').write_text(json.dumps(world.events,ensure_ascii=False,indent=2))

if __name__=='__main__':world.main(run)
