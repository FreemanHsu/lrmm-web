"""Town fare previews via full offline snapshots, with the regular player HUD."""
from argparse import ArgumentParser

from experience_controls import front, SOURCE
from offline_page import run_page
from test_minimap_services_offline import load_town
from test_world_shell_offline import VIEWPORTS


CITIES = {
    '057':(229,[162,96],[158,97],'伊斯拉布湿地'),
    '059':(230,[91,153],[86,156],'罗林克斯平原'),
    '060':(231,[75,74],[69,76],'马吉利塔西海岸'),
    '063':(232,[130,64],[125,66],'巴尔干入口'),
    '067':(233,[93,169],[97,165],'罗林克斯平原'),
}
NAMES = {'060':'贝赫鲁','063':'黑尔斯波','059':'米格瑞塔','067':'鲁狄斯','057':'马吉利塔'}


def destinations(town):
    return ['057' if zone==town else zone for zone in list(NAMES)[:4]]


def offer(s):
    targets=destinations(s['map'])
    rid,cell,_,field=CITIES[s['map']]
    w=s['world']
    w['player'].update(name='离线测试',gold=1500,status=0)
    w['entities']['5:6']=dict(id=6,kind=5,key='5:6',cell=cell,resource=rid,entry_generation=29,
                             budget=1,direction=0,level=1,status=0,received_ms=0)
    ring=dict(slot=8,item=170,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
    w['inventory']['pocket']={'8':ring}
    places=[NAMES[t] for t in targets]+[
            'PK场',field]
    options=[dict(id=i,text='传送至 '+n,text_encoding_valid=True) for i,n in enumerate(places,2)]
    text='离线测试：@    您好,欢迎您来到<<猎人mm单机版>>@@    我是传送师，可以让您传送到想去的地方，但您必须携带传送戒指，而且每次传送需要收取500GP的费用。'
    s['npc_capabilities']={str(rid):dict(open=True,choices=[])}
    s['npc_session']=dict(pending=None,uncertain=False,dialog=dict(npc=6,resource=rid,revision=3,
        request_id='offer',text=text,text_encoding_valid=True,options=options,
        items=[dict(id=0,text=text,text_encoding_valid=True)]+options))
    s['fare_candidate']=dict(epoch=s['epoch'],entry_generation=1,npc_key='5:6',resource=rid,revision=3,
        choice=5,gold=1500,price=500,ring_slot=8,ring=ring,destination=targets[3],
        layer=253,speaker_generation=29,menu_id='offer')
    s['fare_alternatives']=[dict(s['fare_candidate'],choice=i,destination=t)
                            for i,t in enumerate(targets[:3],2)]


def prior(s):
    # Revisit after 067 with a fresh session, never a stale 057 snapshot.
    s['epoch']+=100
    offer(s)
    s['world']['player']['gold']=499
    s['fare_candidate']=None
    del s['fare_alternatives']
    s['fare_operation']=dict(request_id='earlier',epoch=2,resource=233,status='confirmed',
        before_gold=1500,after_gold=1000,landed=True,charged=True,ring_unchanged=True)


def restored(s):
    prior(s)
    s['epoch']+=1


def low_balance(s):
    s['epoch']+=100
    offer(s)
    s['world']['player']['gold']=999
    for quote in [s['fare_candidate'],*s['fare_alternatives']]:
        quote['gold']=999


def verify(page, out, report):
    report.update(synthetic=True,player_time_seconds=0)
    page.set_default_timeout(6000)
    for town,(_,_,cell,_) in CITIES.items():
        load_town(page,town,cell,offer)
        front(page,'npc-panel')
        for width,height in VIEWPORTS:
            page.set_viewport_size(dict(width=width,height=height))
            assert page.evaluate('z=>worldPreview.liveWorld.map===z&&minimapUI.terrain.data.map===z',town)
            assert page.locator('#npc-name').inner_text()=='莫纳斯'
            buttons=page.locator('#npc-options button')
            assert buttons.count()==6 and [b.is_enabled() for b in buttons.all()]==[True]*4+[False,False],town
            for index,target in enumerate(destinations(town)):
                name=NAMES[target]
                button=buttons.nth(index)
                assert button.inner_text()=='传送至 '+name
                button.hover()
                button.click()
                confirm=page.locator('#fare-confirm')
                cancel=page.locator('#fare-cancel')
                assert confirm.inner_text()=='支付 500 GP 并前往'+name
                details=page.locator('#fare-details').inner_text()
                assert '1500 → 1000 GP' in details and NAMES[town]+' → '+name in details
                assert cancel.evaluate('c=>document.activeElement===c')
                confirm.click(trial=True)
                cancel.click(trial=True)
                assert page.evaluate('!scrollY && document.documentElement.scrollHeight<=innerHeight')
                if index==0:
                    page.screenshot(path=out/f'{town}-{width}.png')
                cancel.click()
                assert confirm.is_hidden() and button.is_enabled() and not page.evaluate('__offlineForbidden')
                report['checks'].append(dict(town=town,destination=target,width=width,height=height,action='preview-cancel'))
    for town,configure in [('057',prior),('057',restored),('059',low_balance)]:
        if configure==restored:
            page.evaluate("""()=>worldPreview.live.onEvent({type:'phase',phase:'reconnecting'})""")
            assert '当时余额' not in page.locator('#fare-status').text_content()
        load_town(page,town,CITIES[town][2],configure)
        front(page,'npc-panel')
        for width,height in VIEWPORTS:
            page.set_viewport_size(dict(width=width,height=height))
            buttons=page.locator('#npc-options button')
            if configure in (prior,restored):
                assert buttons.count()==6 and not page.locator('#npc-options button:enabled').count()
                status=page.locator('#fare-status').inner_text()
                assert '当前余额 499 GP，不足 500 GP' in status and '当时余额 1000 GP' in status,status
                assert page.locator('#fare-confirm').is_hidden()
                hint=page.locator('#npc-route-hint')
                assert hint.is_visible() and '当前余额 499 GP' in hint.inner_text()
                assert '当时余额 1000 GP' in hint.inner_text()
                assert hint.evaluate("""el=>{
                    const r=el.getBoundingClientRect();
                    return r.left>=0 && r.right<=innerWidth && r.top>=0 && r.bottom<=innerHeight &&
                      el.scrollWidth<=el.clientWidth && el.scrollHeight<=el.clientHeight &&
                      [r.top+3,r.bottom-3].every(y=>el.contains(document.elementFromPoint(r.left+30,y)));
                }""")
            else:
                buttons.nth(0).click()
                assert '余款不足返程' in page.locator('#fare-details').inner_text()
                page.locator('#fare-confirm').click(trial=True)
                page.locator('#fare-cancel').click(trial=True)
            assert page.evaluate('!scrollY && document.documentElement.scrollHeight<=innerHeight')
            page.screenshot(path=out/f'{configure.__name__}-{width}.png')
            if configure==low_balance:
                page.locator('#fare-cancel').click()
            report['checks'].append(dict(town=town,width=width,height=height,action=configure.__name__))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'town-fares-',
        [__file__,SOURCE,'web/maps/067/world.json','web/maps/060/world.json',
         'tests/browser/test_minimap_services_offline.py',
         'tests/browser/test_skills_browser.py','tests/browser/test_world_shell_offline.py',
         'tests/fixtures/transition-entry-fixture.json','tests/fixtures/gameplay-fixture.json',
         'tests/fixtures/entry-packets.json'],verify))
