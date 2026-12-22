"""Ordinary rc6/rc7 movement, observing rendered positions and two controlled delivery delays."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback

from ..lab import Installation, BASE, ROOT
from ..extension.evidence import revision
from ..progression.main import Network, account, OUTPUT
from ..workshop.main import Workshop, projected, save, digest
from ..storage.main import verify_save
from ..desktop import run as d
from .checks import group_name, followers, zone, examine, adjacent, scroll_check


def capture(p):
    p.evaluate('()=>{walkTrace.frames=[];walkTrace.capture=true}')


def finish(w,p,label,start,end):
    p.wait_for_timeout(300)
    rows=p.evaluate('()=>{walkTrace.capture=false;return walkTrace.frames}')
    save(w.out/(label+'.json'),rows)
    result=examine(rows,w.terrain,start,end)
    w.note(label,**result)
    return rows,result


def goal(p,x,y):
    p.locator('#path-x').fill(str(x))
    p.locator('#path-y').fill(str(y))
    req,ack=d.press(p,'#path-go','move')
    assert (req['x'],req['y'])==(x,y) and req['action']=='move' and ack['input_seq']==req['input_seq']
    return req


def here(p):
    return tuple(map(int,p.locator('#world').get_attribute('data-cell').split(',')))


def hover(p,x,y,valid):
    p.wait_for_timeout(200)
    a,b=here(p)
    target = p.locator('#world').evaluate("""(c,[dx,dy])=>{
      const box=c.getBoundingClientRect();
      return [box.x+box.width*(.5+32*(dx+dy)/c.width),box.y+box.height*(.5+16*(dy-dx)/c.height)];
    }""",[x-a,y-b])
    p.mouse.move(*target)
    p.wait_for_function('v=>JSON.stringify(walkTrace.hover)===JSON.stringify(v)',
                        arg=[x,y,'#fff9' if valid else '#ffa082'])


def wait_crew(p,ids,cells):
    targets={k:f'{x},{y}' for k,(x,y) in zip(ids,cells,strict=True)}
    p.wait_for_function("""expected=>{
      const actors=[...document.querySelectorAll('#pet-list option[data-place=team]')];
      return actors.length===3&&actors.every(o=>expected[o.value]===o.dataset.cell);
    }""",arg=targets)


def verify_crew(snapshot,ids,terrain,hero):
    w=snapshot['world']
    assert tuple(w['player']['cell'])==hero
    actors=sorted(w['pets'],key=lambda a:a['slot'])
    assert [a['id'] for a in actors]==ids and all(a['hp']>0 for a in actors)
    cells=[tuple(a['cell']) for a in actors]
    assert cells==followers(terrain,hero)
    return cells


class Walk(Workshop):
    def terrain_cases(self,p):
        w=self.r.world
        home=(91,110)
        assert (98,103) not in self.terrain[0] and (96,110) in self.terrain[0]
        hover(p,98,103,False)
        assert w.cell(p,98,103,422)==dict(code='BLOCKED',committed=False)
        p.locator('#status').filter(has_text='目标格受阻').wait_for()
        assert here(p)==home and not self.snapshot(p)['world']['motion']['moving']
        self.r.ui.shot(p,'blocked')
        hover(p,96,110,True)
        ack=w.cell(p,96,110)
        d.arrive(p,'057','96,110')
        assert self.snapshot(p)['world']['motion']['input_seq']==ack['input_seq']
        self.note('ground-click',blocked=[98,103],accepted=[96,110],seq=ack['input_seq'])
        self.r.market.panel(p)
        for key,x in [('shop',89),('storage',93)]:
            p.locator('#'+key+'-open').click()
            before=self.snapshot(p)['world']['game']['economy'][key]
            assert before['cell']==[x,110] and not before['near']
            req,ack=d.press(p,'#'+key+'-approach','move')
            assert [req['x'],req['y']]==before['cell'] and req['input_seq']==ack['input_seq']
            d.arrive(p,'057',f'{x},110')
            assert self.snapshot(p)['world']['game']['economy'][key]['near']
            assert p.locator('#'+key+'-approach').is_disabled()
            self.note('npc-stop',service=key,cell=before['cell'],near=True)
        self.r.market.panel(p,False)
        d.move(p,'057',97,103)
        p.wait_for_timeout(240)
        capture(p)
        goal(p,98,104)
        d.arrive(p,'057','98,104')
        _,corner=finish(self,p,'corner',(97,103),(98,104))
        assert corner['cells']==[(97,103),(97,104),(98,104)]
        d.move(p,'057',*home)
        p.wait_for_timeout(240)
        capture(p)
        move=goal(p,111,110)
        d.arrive(p,'057','111,110')
        rows,straight=finish(self,p,'straight',home,(111,110))
        assert straight['cells']==[(i,110) for i in range(91,112)]
        running=[f for f in rows if f['seq']==move['input_seq']]
        elapsed=next(f['t'] for f in running if not f['moving'])-running[0]['t']
        assert 2000<elapsed<3500 and straight['intermediate']>=10
        self.note('speed',steps=20,expected_ms=2500,observed_ms=elapsed)
        capture(p)
        first=goal(p,85,110)
        p.wait_for_function('()=>+document.querySelector("#world").dataset.cell.split(",")[0]<=105')
        second=goal(p,116,110)
        p.wait_for_function('v=>walkTrace.frames.some(f=>f.seq===v&&f.moving&&f.path[0][0]>=107)',
                            arg=second['input_seq'])
        stop,ack=d.press(p,'#walk-stop','move')
        assert stop['action']=='stop' and first['input_seq']<second['input_seq']<stop['input_seq']==ack['input_seq']
        d.arrive(p,'057')
        end=here(p)
        assert 85<end[0]<116 and end[1]==110
        _,corrected=finish(self,p,'retarget-stop',(111,110),end)
        assert corrected['max_offset_px']>0 and min(c[0] for c in corrected['cells'])<end[0]
        assert self.snapshot(p)['world']['motion']['input_seq']==stop['input_seq']
        d.move(p,'057',*home)
        return dict(elapsed_ms=elapsed,stop=end)

    def companions(self,p):
        d.prepare(p)
        p.wait_for_timeout(300)
        pets=sorted(self.snapshot(p)['world']['pets'],key=lambda a:a['slot'])
        ids=[a['id'] for a in pets]
        assert len(ids)==len(set(ids))==3
        home=(91,110)
        normal=followers(self.terrain,home)
        wait_crew(p,ids,normal)
        locations=list(normal)
        for index,cell in enumerate([(98,103),(86,107),(95,114),(89,115)]):
            i=max(0,index-1)
            p.locator('#pet-list').select_option(ids[i])
            p.locator('#pet-move').click()
            with p.expect_response(BASE+'/api/move') as event:
                reply=self.r.world.cell(p,*cell,status=200 if index else 422)
            req=event.value.request.post_data_json
            assert req['action']=='pet_move' and req['target']==ids[i]
            if not index:
                assert reply==dict(code='BLOCKED',committed=False)
            else:
                assert reply['input_seq']==req['input_seq']
                locations[i]=cell
            wait_crew(p,ids,locations)
            assert here(p)==home
            self.note('pet-ground',slot=i,cell=cell,blocked=not index,hero=home)
        self.r.ui.shot(p,'scattered')
        for i,key in enumerate(ids):
            p.locator('#pet-list').select_option(key)
            req,ack=d.press(p,'#pet-follow','game')
            assert req['action']=='pet_follow' and req['target']==key and ack['result']=='宠物跟随'
            locations[i]=normal[i]
            wait_crew(p,ids,locations)
        p.wait_for_timeout(250)
        capture(p)
        d.move(p,'057',110,99)
        wait_crew(p,ids,followers(self.terrain,(110,99)))
        rows,_=finish(self,p,'three-pets',home,(110,99))
        for key in ids:
            trail=[]
            for frame in rows:
                cell=tuple(map(int,dict(frame['pets'])[key].split(',')))
                assert cell in self.terrain[0]
                if not trail or cell!=trail[-1]:
                    trail.append(cell)
            assert len(trail)>3
            gaps=sum(b not in adjacent(self.terrain,a) for a,b in zip(trail,trail[1:]))
            self.note('pet-track',slot=ids.index(key),path=trail,unobserved_edges=gaps)
        verify_crew(self.snapshot(p),ids,self.terrain,(110,99))
        return ids

    def late_return(self,p,site,ids):
        prior=self.snapshot(p)
        assert prior['world']['map']=='057' and self.r.market.count(p,431)==1
        stops,uses=[],[]
        def game_request(req):
            if req.url==BASE+'/api/game':
                body=req.post_data_json
                uses.append({k:body[k] for k in ('action','request_id','entry_generation','asset_version','target') if k in body})
        p.on('request',game_request)
        url=BASE+'/maps/003/movement.bin'
        # Let the browser complete its original transfer. Only hold delivery
        # of the unmodified GET Response, independent of POST route changes.
        p.evaluate("""url=>{
          const native=window.fetch, t=window.walkTrace;
          t.seen=[]; t.arrived=false; t.delivered=false;
          const gate=new Promise(resolve=>{t.release=resolve});
          window.fetch=async function(...args){
            const pending=native.apply(this,args);
            if(typeof args[0]!=='string'||new URL(args[0],location.href).href!==url)return pending;
            window.fetch=native;
            const original=await pending;
            t.status=original.status;
            t.bytes=(await original.clone().arrayBuffer()).byteLength;
            t.arrived=true;
            await gate;
            t.delivered=true;
            return original;
          };
        }""",url)
        p.locator('#walk-destination').select_option('003')
        nav,ack=d.press(p,'#walk-start','move')
        assert nav['action']=='navigate' and nav['destination']=='003' and ack['input_seq']==nav['input_seq']
        p.locator('#world[data-moving=true]').wait_for()
        p.wait_for_function("""()=>{
          const c=document.querySelector('#world').dataset;
          return c.map==='057'&&+c.cell.split(',')[0]>=160;
        }""",timeout=60000)
        p.route(BASE+'/api/move',lambda route:stops.append(route),times=1)
        p.locator('#walk-stop').click()
        deadline=time.monotonic()+80
        while not stops or not p.evaluate('walkTrace.arrived'):
            assert time.monotonic()<deadline and not self.r.ui.errors
            p.wait_for_timeout(80)
        assert p.evaluate('[walkTrace.status,walkTrace.bytes,walkTrace.delivered]')==[200,65536,False]
        stale,=stops
        body=stale.request.post_data_json
        assert body['action']=='stop' and body['entry_generation']==prior['entry_generation']
        assert body['input_seq']>nav['input_seq']
        assert p.locator('#world').is_hidden() and not p.locator('#world[data-map]').count()
        assert not p.locator('#position').text_content() and not p.locator('#motion').text_content()
        assert not p.locator('#walk-destination option[value="003"]').count()
        assert p.locator('#walk-destination option[value="057"]').count()==1
        self.r.ui.shot(p,'gate-pending')
        with p.expect_response(BASE+'/api/move') as reply:
            stale.continue_()
        assert reply.value.status==409 and reply.value.json()==dict(code='STALE_ENTRY',committed=False)
        terrain=zone('003')
        wait_crew(p,ids,followers(terrain,(24,182)))
        old=self.snapshot(p)
        assert old['entry_generation']==prior['entry_generation']+1 and old['world']['player']['entry_layer']==103
        assert old['world']['motion']['input_seq']==nav['input_seq']
        assert not old['world']['motion']['moving']
        cells=verify_crew(old,ids,terrain,(24,182))
        self.note('gate-interrupted',stale='STALE_ENTRY',entry=old['entry_generation'],followers=cells,
                  status=p.locator('#status').text_content())
        self.r.market.panel(p)
        target=self.r.market.choose(p,431)
        assert target==next(row['id'] for row in old['world']['game']['bag'] if row['kind']==431)
        ack=self.confirm(p,'item-use','use',True)
        d.arrive(p,'057','91,110')
        wait_crew(p,ids,followers(self.terrain,(91,110)))
        assert p.locator('#world').get_attribute('data-layer')=='254'
        assert self.r.market.count(p,431)==0
        assert p.locator('#walk-destination option[value="003"]').count()==1
        assert not p.locator('#walk-destination option[value="057"]').count()
        assert p.evaluate('walkTrace.delivered') is False
        p.evaluate('()=>walkTrace.release()')
        p.wait_for_function('()=>walkTrace.delivered')
        p.wait_for_timeout(500)
        assert p.evaluate('walkTrace.seen')==['057']
        new=self.snapshot(p)
        assert p.locator('#world').get_attribute('data-entry')==str(new['entry_generation'])
        assert here(p)==(91,110) and '057' in p.locator('#position').inner_text()
        assert p.locator('#motion').inner_text()=='已停下'
        assert uses==[dict(action='use',request_id=ack['request_id'],entry_generation=old['entry_generation'],
                           asset_version=old['world']['game']['version'],target=target)]
        cid=int(new['world']['player']['id'])
        version=int(ack['version'])
        rows=site.query(f"""SELECT json_build_object('request_id',r.request_id,'result',r.result,
          'version',r.version,'item_id',i.item_id,'before',i.prior,'after',i.current_state)
          FROM receipts r JOIN item_ledger i USING(character_id,version)
          WHERE r.character_id={cid} AND r.kind='game' AND r.version={version}""")
        scroll_check(old,new,ack,rows)
        cells=verify_crew(new,ids,self.terrain,(91,110))
        self.note('late-map-discarded',bytes=65536,entry=new['entry_generation'],followers=cells,
                  request=ack['request_id'],version=ack['version'],before=1,after=0,ledger=len(rows))
        self.r.ui.shot(p,'late-resource-home')
        return new

    def run(self,site):
        from server.acceptance.s8b.levels import snapshot
        self.snapshot=snapshot
        self.terrain=zone('057')
        p=self.enter('A',0)
        p.evaluate(Path(__file__).with_name('observe.js').read_text())
        course=self.terrain_cases(p)
        ids=self.companions(p)
        end=self.late_return(p,site,ids)
        fades=p.evaluate('walkTrace.fades')
        assert all(not r['mismatch'] for r in fades.values())
        save(self.out/'opacity.json',fades)
        saved=verify_save(site,end)
        self.logout(p)
        p=self.enter('A',0,projected(end))
        wait_crew(p,ids,followers(self.terrain,(91,110)))
        again=snapshot(p)
        assert again['epoch']>end['epoch'] and verify_save(site,again)==saved
        assert self.r.market.count(p,431)==0 and here(p)==(91,110)
        verify_crew(again,ids,self.terrain,(91,110))
        self.r.ui.shot(p,'relogin')
        self.logout(p)
        return dict(mode='walking',course=course,scroll_debit=1,receipt_lookups=self.drops,
                    stale='STALE_ENTRY',faded_then_restored=sum(v['restored']>0 for v in fades.values()),
                    saved=saved,companions=len(ids),map='057',layer=254)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6','rc7'])
    parser.add_argument('group',type=group_name)
    args = parser.parse_args()
    for key in list(os.environ):
        if key.startswith(('PG','DEBUG','PWDEBUG','S1_','LRMM_')):
            del os.environ[key]
    site = Installation(args.installation)
    assert not site.baseline['active']
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    players = site.players(args.group)
    assert set(players)=={'A'}
    account(site,players['A'][0])
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=OUTPUT,prefix='walking-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui = route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials = out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        network = Network(out)
        w = Walk(browser,route,out,network)
        try:
            save(out/'run.json',dict(site.proof,group=args.group,system_id=site.system_id,
                 chrome=browser.version,platform=platform.platform(),rules=site.baseline['rules_digest'],
                 scripts={n:digest(Path(__file__).with_name(n)) for n in ('main.py','checks.py','observe.js')},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            result = w.run(site)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==2
            assert not site.check()['active']
            save(out/'result.json',result)
            print('verified walking',flush=True)
        finally:
            w.log.close()
            network.file.close()
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__) from None
