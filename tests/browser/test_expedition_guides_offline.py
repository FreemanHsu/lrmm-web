"""Two expedition guides across three towns. Synthetic replies only, no destination is entered."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, close, SOURCE


def verify(page, out, report):
    seed(page)
    page.set_default_timeout(3300)
    page.evaluate("""()=>{
      window.calls=[];
      window.guide=([resource,map,x,y,pass])=>{
        const npc={id:6,key:'5:6',kind:5,cell:[x,y],resource,entry_generation:31};
        const other={id:7,key:'5:7',kind:5,cell:({323:[154,93],324:[99,166],325:[134,106],331:[162,105],332:[91,162],333:[129,73]})[resource],
          resource:resource+(resource<331?8:-8),entry_generation:32};
        const state={world:{...worldPreview.liveWorld,map,entities:{'5:6':npc,'5:7':other}},
          npc_capabilities:{[resource]:{open:true,choices:[]}}};
        npcUI.sync(state);
        npcUI.setWalking(true);
        worldPreview.live.post=async(path,body)=>{calls.push({path,body})};
        window.arrive=()=>npcUI.setWalking(false);
        window.reply=()=>{
          const island=resource===323;
          const labels=resource>=331?(pass?['当然,我要进去咯.']:[]):island?['[无人岛1传送]','[无人岛2传送]','[无人岛圣诞人区域1]','[无人岛圣诞人区域2]']:
            [60,80,100,120,175].map(n=>'流氓兔探险(LV.1~'+n+'级)区');
          const text=resource>=331?(pass?'你携带了[坎布地盘入场卷]':'你没有携带[坎布地盘入场卷]'):island?'圣诞人区域是一个高等级的怪物区域,进去可要小心了!':
            '探险前必须携带入场券。如果已经带好入场券，请先核对下方区域的等级限制。';
          const dialog={resource,npc:6,request_id:calls.at(-1).body.request_id,revision:1,text,
           text_encoding_valid:true,options:labels.map((text,i)=>({id:i+2,text,text_encoding_valid:true}))};
          npcUI.sync({...state,npc_session:{dialog}});
        };
      };
    }""")
    count = 0
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        front(page, 'npc-panel')
        for rid,zone,x,y in ((323,'057',162,105),(324,'059',91,162),(325,'063',129,73)):
            route = page.locator('#daily-destination option[value="expedition-'+zone+'"]')
            assert route.count()==1 and '流氓兔 探险队' in route.text_content()
            page.evaluate('guide', [rid,zone,x,y])
            names = page.locator('#npc-list option').all_text_contents()
            correct, = [n for n in names if n.startswith('流氓兔 探险队 · ')]
            other, = [n for n in names if n.startswith('坎布 探险队 · ')]
            page.locator('#npc-list').select_option(label=other)
            assert page.locator('#npc-open').is_disabled()
            page.locator('#npc-list').select_option(label=correct)
            button = page.locator('#npc-open')
            assert button.is_disabled() and '导航结束' in page.locator('#npc-coverage').inner_text()
            page.evaluate('arrive()')
            button.hover()
            button.click()
            count += 1
            call = page.evaluate('calls.at(-1)')
            assert call['path']=='/api/npc/open' and call['body']['expected_resource']==rid
            assert call['body']['npc_generation']==31 and 'choice' not in call['body']
            page.evaluate('reply()')
            hint = page.locator('#npc-route-hint')
            assert ('返程尚未核实' if rid==323 else '不会查票') in hint.inner_text()
            assert hint.evaluate('e=>e.scrollHeight<=e.clientHeight&&e.scrollWidth<=e.clientWidth')
            options = page.locator('#npc-options button')
            assert options.count()==(4 if rid==323 else 5)
            assert all(b.is_disabled() for b in options.all())
            options.last.hover()
            assert options.last.evaluate("""b=>{
                const r=b.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
                return b.contains(document.elementFromPoint(x,y))&&!scrollY;
            }""")
            page.locator('#npc-close').click(trial=True)
            assert page.evaluate('calls.length') == count
            assert page.evaluate('()=>!scrollY&&document.documentElement.scrollHeight<=innerHeight')
            if rid!=325:
                page.screenshot(path=out/f'menu-{rid}-{width}.png')
        for rid,zone,x,y in ((331,'057',154,93),(332,'059',99,166),(333,'063',134,106)):
            route = page.locator('#daily-destination option[value="kambu-'+zone+'"]')
            assert route.count()==1 and '坎布 探险队' in route.text_content()
            for ticket in (False,True):
                page.evaluate('guide',[rid,zone,x,y,ticket])
                names = page.locator('#npc-list option').all_text_contents()
                correct, = [n for n in names if n.startswith('坎布 探险队 · ')]
                page.locator('#npc-list').select_option(label=correct)
                button = page.locator('#npc-open')
                assert button.is_disabled()
                page.evaluate('arrive()')
                button.click()
                count += 1
                call = page.evaluate('calls.at(-1)')
                assert call['path']=='/api/npc/open' and call['body']['expected_resource']==rid
                assert call['body']['npc_generation']==31 and 'choice' not in call['body']
                page.evaluate('reply()')
                hint = page.locator('#npc-route-hint')
                assert '最低 51 级' in hint.inner_text()
                assert hint.evaluate('e=>e.scrollHeight<=e.clientHeight&&e.scrollWidth<=e.clientWidth')
                options = page.locator('#npc-options button')
                assert options.count()==int(ticket) and not page.locator('#npc-options button:enabled').count()
                if ticket:
                    options.last.hover()
                page.locator('#npc-close').click(trial=True)
                assert page.evaluate('calls.length')==count
                assert page.evaluate('()=>!scrollY&&document.documentElement.scrollHeight<=innerHeight')
                if rid==331:
                    page.screenshot(path=out/f'kambu-{int(ticket)}-{width}.png')
        close(page, 'npc-panel')
        report['checks'].append(f'{width}x{height} six routes, 14 destinations disabled, Kambu with and without ticket, no entry')
    report.update(synthetic=True,live=False)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'expedition-guides-', (__file__, SOURCE,
        'tests/browser/test_world_shell_offline.py', 'docs/evidence/t716-pet-heal-actual02/report.json'), verify))
