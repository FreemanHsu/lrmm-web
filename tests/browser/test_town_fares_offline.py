"""Town fare previews via full offline snapshots, with the regular player HUD."""
from argparse import ArgumentParser

from experience_controls import front, SOURCE
from offline_page import run_page
from test_minimap_services_offline import load_town
from test_world_shell_offline import VIEWPORTS


def offer(s):
    forward=s['map']=='057'
    rid,cell=(229,[162,96]) if forward else (233,[93,169])
    w=s['world']
    w['player'].update(name='离线测试',gold=1500,status=0)
    w['entities']['5:6']=dict(id=6,kind=5,key='5:6',cell=cell,resource=rid,entry_generation=29,
                             budget=1,direction=0,level=1,status=0,received_ms=0)
    ring=dict(slot=8,item=170,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
    w['inventory']['pocket']={'8':ring}
    places=['贝赫鲁','黑尔斯波','米格瑞塔','鲁狄斯' if forward else '马吉利塔',
            'PK场','伊斯拉布湿地' if forward else '罗林克斯平原']
    options=[dict(id=i,text='传送至 '+n,text_encoding_valid=True) for i,n in enumerate(places,2)]
    text='离线测试：@    您好,欢迎您来到<<猎人mm单机版>>@@    我是传送师，可以让您传送到想去的地方，但您必须携带传送戒指，而且每次传送需要收取500GP的费用。'
    s['npc_capabilities']={str(rid):dict(open=True,choices=[])}
    s['npc_session']=dict(pending=None,uncertain=False,dialog=dict(npc=6,resource=rid,revision=3,
        request_id='offer',text=text,text_encoding_valid=True,options=options,
        items=[dict(id=0,text=text,text_encoding_valid=True)]+options))
    s['fare_candidate']=dict(epoch=s['epoch'],entry_generation=1,npc_key='5:6',resource=rid,revision=3,
        choice=5,gold=1500,price=500,ring_slot=8,ring=ring,destination='067' if forward else '057',
        layer=253,speaker_generation=29,menu_id='offer')


def verify(page, out, report):
    report.update(synthetic=True,player_time_seconds=0)
    page.set_default_timeout(6000)
    for town,cell,name in [('057',[158,97],'鲁狄斯'),('067',[97,165],'马吉利塔')]:
        load_town(page,town,cell,offer)
        front(page,'npc-panel')
        for width,height in VIEWPORTS:
            page.set_viewport_size(dict(width=width,height=height))
            assert page.evaluate('z=>worldPreview.liveWorld.map===z&&minimapUI.terrain.data.map===z',town)
            assert page.locator('#npc-name').inner_text()=='莫纳斯'
            buttons=page.locator('#npc-options button')
            assert buttons.count()==6 and [b.is_enabled() for b in buttons.all()]==[False]*3+[True,False,False]
            button=buttons.nth(3)
            assert button.inner_text()=='传送至 '+name
            button.hover()
            button.click()
            confirm=page.locator('#fare-confirm')
            cancel=page.locator('#fare-cancel')
            assert confirm.inner_text()=='支付 500 GP 并前往'+name
            assert '1500 → 1000 GP' in page.locator('#fare-details').inner_text()
            assert cancel.evaluate('c=>document.activeElement===c')
            confirm.click(trial=True)
            cancel.click(trial=True)
            assert page.evaluate('!scrollY && document.documentElement.scrollHeight<=innerHeight')
            page.screenshot(path=out/f'{town}-{width}.png')
            cancel.click()
            assert confirm.is_hidden() and button.is_enabled() and not page.evaluate('__offlineForbidden')
            report['checks'].append(dict(town=town,width=width,height=height,action='preview-cancel'))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'town-fares-',
        [__file__,SOURCE,'web/maps/067/world.json','tests/browser/test_minimap_services_offline.py',
         'tests/browser/test_skills_browser.py','tests/browser/test_world_shell_offline.py',
         'tests/fixtures/transition-entry-fixture.json','tests/fixtures/gameplay-fixture.json',
         'tests/fixtures/entry-packets.json'],verify))
