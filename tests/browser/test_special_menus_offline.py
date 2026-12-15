"""Synthetic town dialogs in Chrome. No game connection, login or action."""
from argparse import ArgumentParser

from experience_controls import front, close
from offline_page import run_page
from test_social_scenes_offline import SOURCES, scene, visible, settle
from test_world_shell_offline import VIEWPORTS, seed


FIXTURE = """({resource, title, labels, first, zone='057', location})=>{
 const cell=location??(resource===201?[130,95]:resource===229?[162,96]:[71,90]),speaker={kind:5,key:'5:3',id:3,resource,cell,entry_generation:7};
 const world={...worldPreview.liveWorld,map:zone,entities:{'5:3':speaker}};
 const options=labels.map((text,i)=>({id:first+i,text,text_encoding_valid:true}));
 const dialog={npc:3,resource,speaker_generation:7,options,text:title,text_encoding_valid:true,revision:1,request_id:'local'};
 npcUI.sync({world,npc_session:{dialog},npc_capabilities:{229:{open:true,choices:[]},[resource]:{open:true,choices:resource===229?[]:[2,3,4]}}});
 npcUI.selected='5:3';npcUI.paint();
}"""


def verify(page,out,report):
    report.update(synthetic=True,player_time_seconds=0,scenes={})
    page.set_default_timeout(5000)
    seed(page)
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        settle(page)
        for rid,location,kind,first in [(742,[108,119],'原级',2),(981,[118,93],'升降',1000)]:
            for eligible in (False,True):
                labels=list('龙兽鸟魔虫植秘机') if eligible else []
                title='兑换须知' if eligible else '只对150级以上的猎人开放'
                page.evaluate(FIXTURE,dict(resource=rid,location=location,title=title,labels=labels,first=first))
                front(page,'npc-panel')
                assert page.locator('#npc-open').is_enabled()
                assert title in visible(page,'#npc-text',scroll=True).inner_text()
                buttons=page.locator('#npc-options button')
                assert buttons.all_inner_texts()==labels and all(b.is_disabled() for b in buttons.all())
                hint=visible(page,'#npc-route-hint',scroll=True)
                assert kind in hint.inner_text() and '150 级' in hint.inner_text() and '不会交宠' in hint.inner_text()
                assert hint.evaluate('n=>n.scrollWidth<=n.clientWidth+1 && !scrollY')
                visible(page,'#npc-close',scroll=True).hover()
                scene(page,report['scenes'],out,f'{width}x{height}-qualification-{rid}-{eligible}','#npc-panel')
                assert not page.evaluate('__offlineForbidden')
        # A return via a city menu and a return via the character's revive
        # point are separate scripts. Neither grants live access.
        for rid,zone,location in [(274,'070',[136,88]),(275,'071',[110,88]),(276,'071',[161,153])]:
            city=rid==274
            labels=['传送至 '+n for n in ('马吉利塔','米格瑞塔','黑尔斯波')] if city else ['[我要回到复活点]']
            page.evaluate(FIXTURE,dict(resource=rid,zone=zone,location=location,title='返程',labels=labels,first=2))
            front(page,'npc-panel')
            assert page.locator('#npc-open').is_disabled()
            buttons=page.locator('#npc-options button')
            assert buttons.all_inner_texts()==labels and all(b.is_disabled() for b in buttons.all())
            hint=visible(page,'#npc-route-hint',scroll=True)
            assert ('指定城镇' if city else '角色复活点') in hint.inner_text()
            assert '未核实' in hint.inner_text() and hint.evaluate('n=>n.scrollWidth<=n.clientWidth+1 && !scrollY')
            assert '返程尚未核实' in visible(page,'#npc-status',scroll=True).inner_text()
            visible(page,'#npc-close',scroll=True).hover()
            scene(page,report['scenes'],out,f'{width}x{height}-return-{rid}','#npc-panel')
            assert not page.evaluate('__offlineForbidden')
        for rid,labels,risk in [(1154,['兑换系统'],'哨兵'),(1155,['宠物兑换A'],'哨兵'),
                                (225,['GP足球场','GP训练场'],'等级资格'),
                                (721,['入场券','兑换','体验'],'5000 面国旗'),
                                (741,['入场券','兑换','体验'],'领取次数'),
                                (726,['马吉利塔','贝赫鲁','黑尔斯波','米格瑞塔','鲁狄斯','PK场'],'PK场')]:
            sky=rid in (1154,1155)
            page.evaluate(FIXTURE,dict(resource=rid,zone='104' if sky else '057',title='历史菜单',labels=labels,first=2))
            front(page,'npc-panel')
            assert page.locator('#npc-open').is_disabled()
            assert not page.locator('#npc-options button:enabled').count()
            hint=visible(page,'#npc-route-hint',scroll=True)
            assert risk in hint.inner_text()
            assert hint.evaluate('n=>n.scrollWidth<=n.clientWidth+1 && !scrollY')
            assert '未核实' in visible(page,'#npc-status',scroll=True).inner_text()
            group='sentry' if sky else 'football'
            scene(page,report['scenes'],out,f'{width}x{height}-{group}-{rid}','#npc-panel')
            assert not page.evaluate('__offlineForbidden')
        # Even an old capability and dialogue arriving together cannot authorize seasonal actions.
        for rid,risk in [(343,'消耗宠物'),(349,'跨区传送'),(1049,'限时传送'),(1061,'扣除金币'),(1595,'任务进度')]:
            page.evaluate(FIXTURE,dict(resource=rid,title='历史活动菜单',labels=['继续'],first=2))
            front(page,'npc-panel')
            assert page.locator('#npc-open').is_disabled()
            assert page.locator('#npc-options button').is_disabled()
            assert risk in page.locator('#npc-coverage').inner_text()
            hint=visible(page,'#npc-route-hint',scroll=True)
            assert risk in hint.inner_text() and '尚未确认' in hint.inner_text()
            assert '节日活动暂不能办理' in visible(page,'#npc-status',scroll=True).inner_text()
            assert hint.evaluate('n=>n.scrollWidth<=n.clientWidth+1 && !scrollY')
            visible(page,'#npc-close',scroll=True).hover()
            scene(page,report['scenes'],out,f'{width}x{height}-season-{rid}','#npc-panel')
            assert not page.evaluate('__offlineForbidden')
            close(page,'npc-panel')
        for tag,resource,title,labels,first in [
            ('travel',229,'目的地', ['传送至 '+n for n in ('贝赫鲁','黑尔斯波','米格瑞塔','鲁狄斯','PK场','伊斯拉布湿地')],2),
            ('categories',290,'我带来了好消息。我给你们带来了免费的装备',['体验道具'+n for n in '一二三'],2),
            ('skills',290,'请记住。每样物品，你只能领取一次！',['Q版'+n for n in
                ('技能术','智高无上','狂击','爆走','无敌','速攻','急攻','圣光')],12),
            ('armor',290,'请记住。每样物品，你只能领取一次！',['Q版['+n+']变身铠甲' for n in
                ('变异拳击兔','变异邦迪','变异博士鹰','绿苞子','泡泡龙','黑球球')],20)]:
            page.evaluate(FIXTURE,dict(resource=resource,title=title,labels=labels,first=first))
            front(page,'npc-panel')
            buttons=page.locator('#npc-options button')
            assert buttons.all_inner_texts()==labels
            assert '节日活动' not in page.locator('#npc-status').inner_text()
            hint=visible(page,'#npc-route-hint',scroll=True).inner_text()
            assert ('PK场资格与返程未核实' if tag=='travel' else '只读') in hint
            assert '返程尚未核实' not in page.locator('#npc-status').inner_text()
            for button in buttons.all():
                assert visible(page,button,scroll=True).is_enabled()==(tag=='categories')
                assert button.evaluate('n=>n.scrollWidth<=n.clientWidth+1')
            visible(page,'#npc-close',scroll=True).hover()
            scene(page,report['scenes'],out,f'{width}x{height}-{tag}','#npc-panel')
            if tag=='skills':
                page.evaluate("""()=>{
                 const live=worldPreview.live;
                 npcUI.flow.trial={status:'available',candidate:{epoch:live.epoch,
                  entry:live.entryGeneration,menu:'local',revision:1,npc:3,item:897,count:1,free:68}};
                 npcUI.paint();
                }""")
                visible(page,'#npc-trial-preview',scroll=True).click()
                visible(page,'#npc-trial-confirm',scroll=True).hover()
                assert '无法撤销' in page.locator('#npc-trial-note').inner_text()
                scene(page,report['scenes'],out,f'{width}x{height}-confirm','#npc-panel')
                visible(page,'#npc-trial-cancel',scroll=True).click()
                assert page.locator('#npc-trial-confirm').is_hidden()
                assert not page.evaluate('__offlineForbidden')
            close(page,'npc-panel')
        for rid,zone,x,y in ((291,'059',126,123),(292,'060',93,145),(293,'063',66,147),(294,'067',212,142)):
            args=dict(resource=rid,zone=zone,location=[x,y])
            page.evaluate(FIXTURE,dict(args,title='我带来了好消息。我给你们带来了免费的装备',
                                       labels=['体验道具'+n for n in '一二三'],first=2))
            front(page,'npc-panel')
            buttons=page.locator('#npc-options button')
            assert buttons.count()==3 and all(b.is_enabled() for b in buttons.all())
            assert '不提供领取' in visible(page,'#npc-route-hint',scroll=True).inner_text()
            page.evaluate("()=>{npcUI.world.entities['5:3'].entry_generation++;npcUI.paint()}")
            assert all(b.is_disabled() for b in buttons.all())
            page.evaluate(FIXTURE,dict(args,title='请记住。每样物品，你只能领取一次！',
                                       labels=['Q版技能术','Q版智高无上'],first=12))
            assert buttons.count()==2 and all(b.is_disabled() for b in buttons.all())
            assert page.locator('#npc-trial').is_hidden()
            visible(page,'#npc-close',scroll=True).hover()
            assert not page.evaluate('__offlineForbidden')
            close(page,'npc-panel')
        for choice,label in [(52,'我会找到它的'),(62,'是的，先生'),(82,'好的，谢谢')]:
            page.evaluate(FIXTURE,dict(resource=201,title='凯利的测试',labels=[label],first=choice))
            front(page,'npc-panel')
            page.evaluate("""choice=>{
             const live=worldPreview.live;
             npcUI.world.inventory={pocket:{5:{item:8019,count:1}}};
             npcUI.flow.kelly={status:'available',candidate:{epoch:live.epoch,
              entry:live.entryGeneration,menu:'local',revision:1,npc:3,choice,slot:choice===52?null:5}};
             npcUI.paint();
            }""",choice)
            assert page.locator('#npc-options button').is_disabled()
            visible(page,'#npc-kelly-preview',scroll=True).click()
            visible(page,'#npc-kelly-confirm',scroll=True).hover()
            assert {52:'不扣药水',62:'只出示',82:'永久交出'}[choice] in page.locator('#npc-kelly-note').inner_text()
            scene(page,report['scenes'],out,f'{width}x{height}-kelly-{choice}','#npc-panel')
            visible(page,'#npc-kelly-cancel',scroll=True).click()
            assert page.locator('#npc-kelly-confirm').is_hidden()
            assert not page.evaluate('__offlineForbidden')
            close(page,'npc-panel')
        report['checks'].append(dict(width=width,height=height,enabled_categories=3,award_or_transfer=0))


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'special-menus-',
        (*SOURCES,__file__,'tests/browser/test_social_scenes_offline.py'),verify))
