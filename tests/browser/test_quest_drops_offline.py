"""Synthetic field observations in the ordinary journal. No game/API access."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS
from test_chase_frames_offline import SAMPLE, entry, ENTER
from experience_controls import front, close, SOURCE


def enter(page, seq, zone):
    plain = zone=='050'
    state = entry(seq,zone,[83,229] if plain else [158,23])
    w = state['world']
    w.update(quests={'120':2,'121':1,'1':1},quests_snapshot_complete=True)
    w['player'].update(type=1,level=31,experience='165614',next_experience='193506')
    w['inventory']['pocket']={'7':dict(slot=7,item=4427,count=1,option=0,option_level=0,
                                        duration=0,synergy=0,synergy_level=0)}
    if plain:
        w['entities']['4:3'].update(resource=41,level=36,cell=[86,220],hp=431,max_hp=431)
    # The stream stays open. Snapshot IDs must include all previous field events.
    state['last_event_id'] = page.evaluate('worldPreview.live.lastId')
    scene = page.evaluate(ENTER,state)
    assert scene['ready'] and scene['map']==zone,(seq,zone,scene['map'])
    assert page.evaluate('()=>questActionUI.world===worldPreview.liveWorld&&questActionUI.bound()'),(seq,'binding')


def verify(page, out, report):
    page.set_default_timeout(3500)
    book = page.locator('#quest-journal')
    image, note = book.locator('img'), book.locator('figcaption')
    page.evaluate("""()=>{
      const live=worldPreview.live;
      const event=(type,data)=>live.event({type,...data,epoch:live.epoch,id:live.lastId+1});
      const stack={id:44,item:4432,count:1,kind:0,generation:2,cell:[86,220]};
      const bag=(slot,count,item=4432)=>event('inventory_delta',{slot,item:{slot,item,count,
        option:0,option_level:0,duration:0,synergy:0,synergy_level:0}});
      window.dropScene=async step=>{
        if(step==='over' || step==='restored'){
          const old=worldPreview.liveWorld.entities['4:3'];
          await event('entity',{entity:{...old,hp:step==='over'?432:431,max_hp:431}});
        }
        if(step==='death'){
          const old=worldPreview.liveWorld.entities['4:3'];
          await event('entity',{entity:{...old,status:1,hp:0}});
          await event('drop',{drop:{...stack,received_ms:performance.now()}});
        }
        if(step==='swap'){
          const old=worldPreview.liveWorld.entities['4:3'];
          await event('entity_removed',{key:old.key});
          await event('entity',{entity:{...old,entry_generation:old.entry_generation+1,
            status:0,resource:327,level:38,hp:635,max_hp:635}});
          await event('drop_removed',{drop_id:44});
          await event('drop',{drop:{...stack,generation:3,item:4411,received_ms:performance.now()}});
        }
        if(step==='nine'){await bag(0,8);await bag(79,1)}
        if(step==='ten')await bag(79,2);
        if(step==='complete')await event('quests_state',{quests:{120:2,121:2},complete:true});
        if(step==='beads'){
          await event('quests_state',{quests:{1:1},complete:true});
          for(let n=0;n<3;n++)await bag(n+2,1,354+n);
        }
        if(step==='tree')await event('quests_state',{quests:{1:2,2:1},complete:true});
        if(step==='leaf')await bag(6,1,357);
        if(step==='first')await event('quests_state',{quests:{138:1},complete:true});
        if(step==='certificate')await bag(8,1,4417);
        if(step==='hunt'){
          await event('quests_state',{quests:{138:2,139:1},complete:true});
          await bag(9,4,4418);await bag(10,5,4418);
        }
        if(step==='pet')await bag(10,6,4418);
        if(step==='extra')await bag(10,7,4418);
        if(step.startsWith('roy-')){
          const w=worldPreview.liveWorld;
          const pet=slot=>({resource:61,storage:1,slot,level:9,variant:1,sex:0,name:'达Q拉',
            generation:slot+1,projection_revision:1,origin:{raw_hash:'a'.repeat(64)},
            equipment_items:[0,0,0],equipment_durations:[0,0,0]});
          w.pet_roster_revision=30;w.pets_snapshot_complete=true;w.pets={};
          const second=step==='roy-sample'||step==='roy-more';
          if(second)await bag(15,step==='roy-more'?2:1,4436);
          else if(step!=='roy-missing')w.pets['1:0']=pet(0);
          if(step==='roy-duplicate')w.pets['1:1']=pet(1);
          await event('quests_state',{quests:second?{143:2,144:1}:{143:1},complete:true});
        }
        if(step.startsWith('demia-')){
          worldPreview.liveWorld.player.type=3;
          await bag(16,4,4410);
          await bag(17,step==='demia-ready'?2:step==='demia-extra'?3:1,4410);
          await event('quests_state',{quests:{132:1},complete:true});
        }
        if(step.startsWith('belle-')||step.startsWith('tite-')){
          const box=step.startsWith('tite-');
          if(box)await bag(19,step==='tite-ready'?1:2,4422);
          else await bag(18,step==='belle-ready'?10:step==='belle-extra'?11:9,4421);
          const quests=box?{138:2,139:2,140:2,141:2,142:1}:{138:2,139:2,140:1};
          await event('quests_state',{quests,complete:true});
        }
        if(step==='empty')await event('quests_state',{quests:{},complete:true});
        if(step==='restart'){
          await bag(8,1,4418);
          await event('quests_state',{quests:{138:1},complete:true});
          window.preRestartRoute=document.querySelector('#quest-routes button');
          if(!preRestartRoute||preRestartRoute.disabled)throw Error('Expected usable route');
          const operation={kind:'quest_action',epoch:live.epoch-1,request_id:'prior-138',
            prior_session:true,write_started:true,revision:7,npc:3,npc_key:'5:3',
            expected:{gold:0,quests:{138:1},inventory:{pocket:{},equipment:{}},
              hero:{name:'Plain',level:21,experience:'84800',next_experience:'102368'}},
            status:'unconfirmed',action:'submit',quest:138,observed:{quest:null,dialog:null,
              item:{slot:0,item:4417,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0},
              experience:null}};
          await event('quest_action',{state:{candidate:null,operation}});
        }
        worldPreview.render();
      };
    }""")
    for i,(width,height) in enumerate(VIEWPORTS):
        page.set_viewport_size(dict(width=width,height=height))
        enter(page,2*i+1,'050')
        front(page,'quest-panel')
        book.locator('[data-quest="1"]').click()
        assert all(name in note.inner_text() for name in ('天使蜜蜂','刺球','尖甲虫'))
        assert '可见' not in note.inner_text()
        assert note.inner_text().count('马吉利塔北部（003）')==1
        assert '图示 3000 GP 在本服未启用' in note.inner_text()
        assert image.evaluate('async el=>{await el.decode();return el.naturalWidth===305}')
        note.scroll_into_view_if_needed()
        assert note.evaluate('el=>el.scrollWidth<=el.clientWidth+1&&!scrollY')
        book.screenshot(path=out/f'{width}-beads.png')
        route=page.locator('#quest-routes button')
        assert '马吉利塔北部' in route.first.inner_text()
        book.locator('[data-quest="121"]').press('Enter')
        assert image.evaluate('async el=>{await el.decode();window.initialSheet=el;return el.naturalWidth===305}')
        for step,have,targets,stacks in [('start',0,1,False),('over',0,0,False),
                ('restored',0,1,False),('death',0,0,True),
                ('swap',0,0,False),('nine',9,0,False),('ten',10,None,False),('away',0,None,False)]:
            if step=='away':
                enter(page,2*i+2,'052')
                front(page,'quest-panel')
                book.locator('[data-quest="121"]').click()
            elif step!='start':
                page.evaluate('dropScene',step)
            text=note.inner_text()
            assert f'人龙的角（4432）{have} / 10' in text,(step,text)
            assert ('地面可见 1 堆，归属未定，未计入背包' in text)==stacks,(step,text)
            assert ('掉落线索' in text)==(have<10)
            assert ('人龙可见' in text)==(targets is not None)
            if targets is not None:
                assert f'人龙可见 {targets} 只' in text
            if step!='away':
                assert image.evaluate('el=>el===initialSheet')
            note.scroll_into_view_if_needed()
            assert note.evaluate("""el=>{
              const r=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
              return r.left>=p.left&&r.right<=p.right+1&&r.bottom<=p.bottom+1&&r.top>=p.top&&
                r.bottom<=innerHeight&&!scrollY&&el.scrollWidth<=el.clientWidth+1&&
                document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el;
            }"""),(width,step)
            if step in ('over','restored','death','ten'):
                page.screenshot(path=out/f'{width}-{step}.png')
        page.evaluate("dropScene('complete')")
        assert '已完成' in note.inner_text() and '掉落线索' not in note.inner_text(),('completion',note.inner_text())
        for step,goal,destination in [('beads','德比','debi-057'),('tree','米格瑞塔南部草原','023'),
                                      ('leaf','神树','tree')]:
            page.evaluate('dropScene',step)
            assert route.count()==1 and goal in route.inner_text(),(step,route.all_inner_texts())
            route.click()
            assert page.locator('#daily-destination').input_value()==destination
            close(page,'npc-panel')
            front(page,'quest-panel')
        for step,label,enabled in [('first','贝乐',True),('certificate','核对交付条件',False),
                                   ('hunt','拳击兔',True),('pet','核对交付条件',False),
                                   ('extra','核对交付条件',False)]:
            page.evaluate('dropScene',step)
            assert route.count()==1 and label in route.inner_text() and route.is_enabled()==enabled,(step,route.all_inner_texts())
            if enabled:
                route.evaluate('el=>window.earlierRoute=el')
            else:
                page.evaluate('earlierRoute.click()')
                assert page.locator('#quest-panel[data-front]').count()==1
            if step=='hunt':
                book.locator('[data-quest="139"]').click()
                assert '9 / 10' in note.inner_text()
            if step=='pet':
                assert '收回出战宠物' in page.locator('#quest-action-status').inner_text()
            if step=='extra':
                assert '恰好' in note.inner_text() and '11 / 10' in note.inner_text()
                route.scroll_into_view_if_needed()
                page.screenshot(path=out/f'{width}-belle.png')
        for step,goal,advice,enabled in [
                ('roy-missing','达Q拉','米格瑞塔南部草原',True),
                ('roy-ready','罗伊','永久交出唯一',True),
                ('roy-duplicate','核对交付条件','全部被移除',False),
                ('roy-sample','罗伊','领取飞天龙核心',True),
                ('roy-more','核对交付条件','恰好一份',False),
                ('demia-short','钳子怪','寻找钳子怪',True),
                ('demia-ready','狄默亚','已备齐控制装置固定板',True),
                ('demia-extra','核对交付条件','恰好 6 份',False),
                ('belle-short','香气之树','每次随机采得',True),
                ('belle-ready','贝乐','熟的香柚 10/10',True),
                ('belle-extra','核对交付条件','恰好 10 份',False),
                ('tite-ready','媞特','送到',True),
                ('tite-extra','核对交付条件','恰好 1 份',False)]:
            page.evaluate('dropScene',step)
            status=page.locator('#quest-action-status')
            assert advice in status.inner_text(),(step,status.inner_text())
            assert route.count()==1 and goal in route.inner_text() and route.is_enabled()==enabled,(step,route.all_inner_texts())
            if enabled:
                route.evaluate('el=>window.priorRoute=el')
            else:
                page.evaluate('priorRoute.click()')
                assert page.locator('#quest-panel[data-front]').count()==1
            if step.startswith(('demia-', 'belle-', 'tite-')):
                quest={'demia':132,'belle':140,'tite':142}[step.split('-')[0]]
                book.locator(f'[data-quest="{quest}"]').click()
                if not enabled:
                    assert advice in note.inner_text(),(step,note.inner_text())
                if step=='belle-ready':
                    assert '已集齐' in note.inner_text() and '采摘' not in note.inner_text()
            status.scroll_into_view_if_needed()
            assert status.evaluate('el=>el.scrollWidth<=el.clientWidth+1&&!scrollY')
            page.screenshot(path=out/f'{width}-{step}.png')
        page.evaluate("dropScene('empty')")
        assert book.is_hidden() and not book.locator('button,figcaption,img').count(),('empty',width)
        page.evaluate("dropScene('restart')")
        status=page.locator('#quest-action-status')
        text=status.inner_text()
        assert all(s in text for s in ('上次任务操作记录','未确认','不要再次提交')),text
        assert '交付已确认' not in text and page.locator('#quest-action-confirm').is_disabled()
        assert route.count()==1 and route.is_disabled() and '核对交付条件' in route.inner_text()
        page.evaluate("preRestartRoute.click()")
        assert page.locator('#quest-panel[data-front]').count()==1
        status.scroll_into_view_if_needed()
        assert status.evaluate('el=>el.scrollWidth<=el.clientWidth+1&&!scrollY')
        page.screenshot(path=out/f'{width}-restart.png')
        close(page,'quest-panel')
        assert not page.evaluate('__offlineForbidden')
        report['checks'].append(f'{width}x{height} split stacks, death, ID reuse, map, completed and empty logs, unresolved restart, Roy, Demia, Belle and Tite routes')
    report.update(synthetic=True,live=False)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'quest-drops-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','tests/browser/test_chase_frames_offline.py',
        'web/maps/050/world.json','web/maps/052/world.json',SAMPLE),verify))
