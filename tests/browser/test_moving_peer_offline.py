"""Exercise the live right-click menu across synthetic same-map movements."""
from argparse import ArgumentParser

from offline_page import ROOT, run_page
from test_social_scenes_offline import FIXTURE, SOURCES, VIEWPORTS, close, scene, seed, settle, tab, visible


MOTION="""async ()=>{
 const v=worldPreview,l=v.live,w=v.liveWorld;
 const e=Object.values(w.entities).find(e=>e.kind===3&&e.name==='East');
 const actor=v.remoteActors.get(e.key).player;
 await l.event({type:'entity',epoch:l.epoch,id:l.lastId+1,entity:{
   ...structuredClone(e),target:[e.cell[0]+3,e.cell[1]],received_ms:performance.now()}});
 const next=w.entities[e.key];
 if(next===e||next.entry_generation!==e.entry_generation||actor!==v.remoteActors.get(e.key).player)
  throw Error('not a same-appearance motion');
 return {key:next.key,name:next.name,entry_generation:next.entry_generation};
}"""


def check_pending(page,out,report,width):
    page.evaluate('socialFixture.reset()')
    start=page.evaluate('socialFixture.posts.length')
    page.evaluate("socialFixture.party('invitation')")
    page.locator('#social-notice').click()
    panel=page.locator('#social-party')
    panel.wait_for(state='visible')
    decline=panel.locator('[data-party-action="decline"]')
    decline.focus()
    page.keyboard.down('Space')
    page.evaluate("""()=>{
      const l=worldPreview.live;
      l.movementUncertain={epoch:l.epoch};l.movingPost={epoch:l.epoch};
      worldPreview.render();
    }""")
    page.keyboard.up('Space')
    assert decline.is_disabled() and '正在发送移动' in panel.inner_text()
    page.evaluate('worldPreview.live.movingPost=null')
    settle(page)
    assert '移动结果待核对' in panel.inner_text() and '本地答复还剩' in panel.inner_text()
    assert panel.locator('[data-party-action]:disabled').count()==2
    assert not page.evaluate('socialUI.uncertain || socialUI.flight')
    scene(page,report['scenes'],out,f'{width}-blocked-party')
    page.evaluate("socialFixture.party('repeat')")
    assert decline.is_disabled()
    # Start another independent offline projection with a draft in progress.
    page.evaluate("""async ()=>{
      worldPreview.live.movementUncertain=null;
      socialFixture.reset();await socialFixture.trade('open',5);
    }""")
    tab(page,'trade')
    gold=page.locator('#trade-gold')
    gold.fill('7')
    page.evaluate("""()=>{
      const l=worldPreview.live;
      l.movingPost={epoch:l.epoch};l.movementUncertain={epoch:l.epoch};worldPreview.render();
    }""")
    update=page.locator('[data-trade-action="gold"]')
    assert update.is_disabled() and gold.input_value()=='7'
    scene(page,report['scenes'],out,f'{width}-blocked-trade')
    page.evaluate("""()=>{
      const l=worldPreview.live;
      l.movingPost=null;l.movementUncertain=null;worldPreview.render();
    }""")
    assert update.is_enabled() and gold.input_value()=='7'
    assert page.evaluate('socialFixture.posts.length')==start
    close(page,'chat-panel')
    report['checks'].append(dict(width=width,mode='movement',posts=0))


def verify(page,out,report):
    report.update(synthetic=True,actual_accounts=0,player_time_seconds=0,scenes={})
    page.set_default_timeout(4000)
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text())
    page.evaluate("""()=>{
       const l=worldPreview.live;
       l.post=async (path,body)=>{
         if(!['/api/party','/api/chat/contact'].includes(path))throw Error('unexpected channel');
         socialFixture.posts.push({path,body});
         // Simulate a missing receipt, never a success or invitation response.
         return {};
       };
    }""")
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        check_pending(page,out,report,width)
        for mode,title in [('party','邀请组队'),('friend','添加好友'),('block','屏蔽私聊'),
                           ('replaced','邀请组队'),('revoked','邀请组队'),('trade','交换')]:
            page.evaluate('socialFixture.reset()')
            settle(page)
            start=page.evaluate('socialFixture.posts.length')
            page.locator('#world').click(position=page.evaluate('socialFixture.heroPoint()'),button='right')
            menu=page.locator('#scene-menu')
            menu.wait_for(state='visible')
            east=menu.get_by_role('button',name='其他玩家 · East',exact=True)
            if east.count():
                east.click()
            button=visible(page,menu.get_by_role('button',name=title,exact=True),scroll=True)
            assert button.is_enabled()
            keyboard=mode in ('party','block','replaced')
            if keyboard:
                button.focus()
                page.keyboard.down('Space')
            else:
                button.hover()
                page.mouse.down()
            peer=page.evaluate(MOTION)
            settle(page)
            assert menu.get_by_role('button',name='交换（请重新选择）',exact=True).is_disabled()
            if mode=='replaced':
                page.evaluate('socialFixture.guildAppearance()')
                assert menu.is_hidden()
            elif mode=='revoked':
                page.evaluate("socialFixture.party('full')")
                settle(page)
                assert menu.is_hidden()
            else:
                scene(page,report['scenes'],out,f'{width}-{mode}','#scene-menu')
            if keyboard:
                page.keyboard.up('Space')
            else:
                page.mouse.up()
            settle(page)
            calls=page.evaluate('start=>socialFixture.posts.slice(start)',start)
            if mode in ('replaced','revoked','trade'):
                assert not calls,mode
            else:
                call,=calls
                body=call['body']
                assert body['action']==('block' if mode=='block' else 'invite') and body['request_id']
                if mode=='party':
                    assert call['path']=='/api/party' and body['target']==peer
                else:
                    assert call['path']=='/api/chat/contact' and body['name']==peer['name']
                    if mode=='friend':
                        assert body['key']==peer['key'] and body['generation']==peer['entry_generation']
            if menu.is_visible():
                menu.get_by_role('button',name='关闭',exact=True).click()
            close(page,'chat-panel')
            assert not page.evaluate('__offlineForbidden')
            report['checks'].append(dict(width=width,mode=mode,posts=len(calls)))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'moving-peer-',(__file__,*SOURCES),verify))
