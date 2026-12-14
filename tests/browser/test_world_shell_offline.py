"""Run directly with the project Python. Intercept every request in memory.
No listener, game connection, configuration or account. The T716 fixture only
supplies historical world structure. Names, target, quickslots and chat are synthetic.
"""
import argparse
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from offline_page import GUARD, ROOT, CHROME, request_kind, static_files

ORIGIN = 'http://127.0.0.1:0'
OUT = ROOT / 'var/experience/ui'
VIEWPORTS = ((1280, 720), (1366, 768), (1440, 900), (1920, 1080))


def seed(page):
    fixture = ROOT / 'docs/evidence/t716-pet-heal-actual02/report.json'
    state = next(row['state'] for row in json.loads(fixture.read_text())['steps'] if row['step'] == 'recovered')
    state = {k: state[k] for k in ('world', 'map', 'latest', 'epoch', 'phase', 'ready', 'bridge_ms', 'delay_ms')}
    state.update(last_event_id=0, metrics=[], synthetic=True, offline=True,
                 chat=dict(epoch=state['epoch'], active=True, messages=[], request_count=0, request_limit=256, message_limit=128))
    world = state['world']
    world['player']['name'] = '离线测试'
    world.update(quests_snapshot_complete=True, quests={'104':1,'138':2,'139':1})
    world['player'].update(base_experience='9007199254740992', experience='9007199254740995',
                           next_experience='9007199254740996')
    for pet in world['pets'].values():
        pet['name'] = ''
    world.update(entities={}, drops={}, inventory_operation=None, skill_operation=None, combat={'target': None, 'events': []})
    page.evaluate("""async s=>{
      const w=s.world, c=s.latest[0].cell, live=worldPreview.live;
      live.post=live.get=()=>{__offlineForbidden.push('API');throw Error('Local interactions only')};
      w.clock.received_ms=performance.now();
      for(const m of s.latest)m.received_ms=performance.now();
      w.entities['4:23']={key:'4:23',kind:4,id:23,resource:197,level:19,entry_generation:900001,
        cell:[c[0]+2,c[1]],hp:90,max_hp:120,status:0,direction:0,budget:0,received_ms:performance.now()};
      w.consumable_capabilities={profiles:[3704,3705].map((item,i)=>({item,target:3,quantity:1,stat:i?'mp':'hp'}))};
      for(const [slot,item] of [[0,3704],[1,3705]])w.inventory.pocket[slot]={slot,item,count:3,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};
      const gear={...w.inventory.pocket[0],item:5917,count:1};
      w.inventory.pocket[79]={...gear,slot:79};
      w.inventory.equipment[6]={...gear,slot:6};
      s.equipment_capabilities={items:{5917:{item:5917,required_level:5,allowed_slots:[6],ordinary:true,can_equip_type:true}}};
      s.fireball_capability={skill:8,level:5,target:'monster',mp_cost:65,max_distance:8,cooldown_ms:3500};
      await live.sync(s,live.generation);worldPreview.setPaused(true);
      gameplay.selected='4:23';gameplay.paint();worldPreview.render();quickbarIntegration.paint();
      document.getElementById('network-status').textContent='离线合成场景 · 无游戏连接';
    }""", state)
    page.locator('[data-native-menu="system"]').click()
    for i, source in enumerate(('item:3704:0', 'item:3705:0', 'skill:8:0')):
        page.locator('#quickbar-source').select_option(source)
        page.locator('#quickbar-target').select_option(str(i))
        page.locator('#quickbar-bind').click()
    page.locator('[data-panel-close="system-panel"]').click()
    page.wait_for_load_state('networkidle')


def check_keys(page):
    settings = page.locator('#play-help > summary')
    layout = page.locator('#change-window-keys')
    panels = page.locator('#play-windows > .play-panel:visible')
    assert not layout.is_checked()
    for alternate in (False, True):
        page.keyboard.press('m')
        assert page.locator('#world-map-panel').is_hidden()
        page.locator('#entry-show-map').check()
        page.locator('#entry-show-map').blur()
        letters = 'chis' if alternate else 'ytui'
        for char in ('ytu' if alternate else 'chs'):
            page.keyboard.press(char)
        assert not panels.count()
        for char, panel in zip(letters + 'nqm', ('role', 'pets', 'bag', 'skills', 'minimap', 'quest', 'world-map')):
            button = page.locator(f'button[aria-keyshortcuts="{char.upper()}"]')
            assert button.get_attribute('aria-controls') == panel + '-panel'
            assert button.inner_text().endswith('（' + char.upper() + '）')
            page.keyboard.press(char)
            assert page.locator('#' + panel + '-panel').is_visible(), (char, panel)
            if char == 'm':
                for blocked in letters + 'q':
                    page.keyboard.press(blocked)
                assert page.locator('#world-map-panel:modal').count() == 1
            assert panels.count() == 1, (char, panels.evaluate_all('ps=>ps.map(p=>p.id)'))
            page.keyboard.press(char)
            assert not panels.count(), char
        page.locator('#bgm-volume').focus()
        for char in letters + 'nqm':
            page.keyboard.press(char)
        assert not panels.count()
        settings.click()
        layout.set_checked(not alternate)
        page.keyboard.press('i')
        assert not panels.count()
        assert ('背包 I' if not alternate else '技能 I') in page.locator('#window-keys-current').inner_text()
        if not alternate:
            page.screenshot(path=OUT/'alternate-keys.png')
        page.keyboard.press('Escape')
        assert layout.is_hidden() and settings.evaluate('el=>document.activeElement===el')
        assert not page.evaluate('__offlineForbidden')
        page.reload(wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.gameplay')
        assert layout.is_checked() == (not alternate)


def check(page, results, baseline):
    if not baseline:
        check_keys(page)
    seed(page)
    if not baseline:
        assert page.locator('#direct-scene').is_checked()
        assert page.locator('#minimap-panel').is_visible()
        page.locator('[data-panel-target="command-panel"]').click()
        bars = page.locator('#battle-hud .party-card:visible .xp')
        assert bars.count() == 4 and bars.first.inner_text() == 'EXP 75%'
        assert '升级还需 1 经验' in page.locator('.party-card').first.get_attribute('title')
        page.locator('[data-panel-close="command-panel"]').click()
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        page.screenshot(path=OUT / f'{"before" if baseline else "after"}-{width}x{height}.png')
        row = page.evaluate("""()=>{
          const rect=id=>document.getElementById(id).getBoundingClientRect().toJSON();
          return {width:innerWidth,height:innerHeight,scrollHeight:document.documentElement.scrollHeight,
            scrollWidth:document.documentElement.scrollWidth,map:rect('world'),bar:rect('quickbar')};
        }""")
        results['screens'].append(row)
        if baseline:
            continue
        assert row['scrollHeight'] == height and row['scrollWidth'] == width, row
        assert (row['map']['x'],row['map']['y'],row['map']['width'],row['map']['height']) == (0,0,width,height), row
        assert page.evaluate('[world.width,world.height]') == [width,height]
        assert row['bar']['width'] == 42 and row['bar']['height'] == 354
        assert row['bar']['bottom'] <= height
        # Include clipping by scroll ancestors and stacking, not just CSS visibility.
        assert_reachable(page)
        page.locator('[data-panel-target="pets-panel"]').click()
        row['roster'] = page.locator('#pets-panel').evaluate("""panel=>{
          const slots=[...panel.querySelectorAll('#pet-pocket-grid [data-slot], [data-summon-slot]')];
          const top=panel.querySelector('.window-title').getBoundingClientRect().bottom;
          const bottom=panel.getBoundingClientRect().bottom;
          const visible=slots.filter(slot=>{
            const r=slot.getBoundingClientRect();
            return r.top>=top&&r.bottom<=bottom&&slot.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
          });
          return {visible:visible.length,total:slots.length,scroll:panel.scrollTop};
        }""")
        if width == 1280:
            page.screenshot(path=OUT/'roster.png')
        assert row['roster'] == dict(visible=23, total=23, scroll=0), row['roster']
        page.locator('[data-panel-close="pets-panel"]').click()
    if baseline:
        return
    page.locator('[data-panel-target="command-panel"]').click()
    assert page.locator('#battle-hud .party-card:visible').count() == 4
    source = page.locator('#battle-aggressor')
    assert source.is_disabled()
    page.evaluate("""()=>{
      const g=gameplay,w=g.world;
      g.chooseMonster(null);
      g.event({type:'combat',source:'4:23',target:'3:'+w.player.entity_id,damage:0,epoch:g.v.live.epoch});
    }""")
    source.click()
    assert page.locator('#monster-list').input_value() == '4:23'
    page.evaluate("""()=>{
      const g=gameplay,m=g.world.entities['4:23'];
      m.entry_generation++;g.paint();
    }""")
    assert source.is_disabled()
    page.evaluate("""()=>{
      const g=gameplay,m=g.world.entities['4:23'];
      m.entry_generation--;g.incoming.until=performance.now()-1;g.chooseMonster(m.key);g.paint();
    }""")
    assert source.is_disabled()
    # Short 8F/conversion can retain old numbers. Hide them until a complete
    # current projection arrives. This synthetic projection never sends a POST.
    first_pet = page.locator('#battle-hud .party-card').nth(1)
    before_hp = first_pet.locator('.hp').inner_text()
    page.evaluate("""()=>{
      const row=gameplay.world.pets['0:0'];
      if(!row.stats_current)throw Error('Expected current synthetic pet stats');
      row.stats_current=false;
      gameplay.paint();battleHUD.paint();
    }""")
    badge=page.locator('.native-face .native-state').nth(1)
    assert badge.inner_text()=='同步中'
    assert first_pet.locator('.hp').inner_text() == 'HP 待同步'
    assert first_pet.locator('.mp').inner_text() == 'MP 待同步'
    assert '属性同步中' in first_pet.inner_text()
    assert first_pet.locator('.hp').evaluate("el=>el.style.getPropertyValue('--fill')==='0%'")
    page.evaluate("()=>{gameplay.world.pets['0:0'].stats_current=true;gameplay.paint();battleHUD.paint()}")
    assert first_pet.locator('.hp').inner_text() == before_hp
    assert page.evaluate("""()=>{
      const p=gameplay.world.pets['0:0'], hp=p.hp, badge=document.querySelectorAll('.native-state')[1];
      const owner=worldPreview.live.ownerPets?.['0:0'];
      const project=value=>{
        for(const row of [p,owner])if(row)row.hp=row.stats[10]=value;
        battleHUD.paint();
      };
      const test=(value,label,urgent)=>{
        project(value);
        return badge.textContent===label && badge.parentElement.classList.contains('urgent')===urgent;
      };
      p.hp=hp===1?2:1;battleHUD.paint();
      const ok=badge.textContent==='同步中'&&test(1,'低血量',true)&&test(0,'死亡',true);
      project(hp);
      return ok;
    }""")
    page.locator('[data-panel-close="command-panel"]').click()
    # Keep the physical mouse stationary as server projections move underneath.
    pos=page.evaluate('''()=>{
      const p=gameplay.pos('4:23'),c=worldPreview.camera;
      return [p.x-c.x,p.y-c.y-13];
    }''')
    page.mouse.move(*pos)
    label=page.locator('#field-hover')
    label.wait_for(state='visible',timeout=2500)
    assert 'Lv.19' in label.inner_text()
    page.evaluate('''()=>{
      const w=gameplay.world;
      w.entities['4:24']={...w.entities['4:23'],id:24,key:'4:24',entry_generation:900002};
    }''')
    page.wait_for_function("document.getElementById('field-hover').textContent.includes('目标重叠')")
    page.mouse.down()
    page.evaluate("delete gameplay.world.entities['4:24']")
    page.mouse.up()
    assert page.evaluate('!gameplay.sceneSelection && !combatApproachUI.intent && !__offlineForbidden.length')
    page.mouse.down()
    page.locator('#field-draft').focus()
    page.mouse.up()
    assert page.evaluate('!gameplay.sceneSelection && !combatApproachUI.intent && !__offlineForbidden.length')
    page.evaluate("window.offscreenActor=gameplay.world.entities['4:23'];delete gameplay.world.entities['4:23']")
    label.wait_for(state='hidden',timeout=2500)
    page.evaluate("gameplay.world.entities['4:23']=offscreenActor;delete window.offscreenActor")
    label.wait_for(state='visible',timeout=2500)
    page.mouse.move(400,200)
    results['scene_hit']=['stationary cursor','overlap on press','focus changed','actor removed and restored']
    check_pet_gestures(page, results)
    results['pet_vitals']=['stale bars cleared','current bars restored','inactive core with stored HP']
    assert page.locator('[data-item-icon]').count() == 2
    assert page.locator('.party-portrait').count() == 3
    assert page.locator('[data-quickbar-slot]').count() == 10
    assert page.evaluate('()=>{const ids=[...document.querySelectorAll("[id]")].map(n=>n.id);return new Set(ids).size===ids.length}')
    page.locator('#quickbar-flip').focus()
    page.keyboard.press('Tab')
    assert page.locator('[data-item-icon]').count() == 0
    page.keyboard.press('Tab')
    assert page.locator('[data-item-icon]').count() == 2
    assert page.locator('#target-health').evaluate("el=>el.style.getPropertyValue('--target-hp')==='75%'")
    page.evaluate("""()=>{
      const base={type:'player_growth',actor_kind:3,epoch:worldPreview.live.epoch};
      for(const experience of ['9007199254740996','9007199254740996','invalid','9007199254740997'])
        gameplay.event({...base,experience});
      gameplay.event({...base,epoch:base.epoch-1,experience:'9007199254740999'});
      worldPreview.render();
    }""")
    assert page.locator('#field-log .gain').all_text_contents()==['经验 +1','经验 +1']
    page.screenshot(path=OUT/'growth.png')
    page.set_viewport_size(dict(width=1280,height=720))
    tracker = page.locator('#tracked-quest')
    assert tracker.inner_text() == '祝福项链 0/1 · 莱皮恩的皮 0/10'
    tracker.click()
    journal = page.locator('#quest-journal')
    sheet = journal.locator('img')
    assert journal.locator('button').count() == 3
    assert '进行中 · 一般 #104' in journal.locator('button').first.inner_text()
    assert '1000 GP 在本服未启用' in journal.locator('figcaption').inner_text()
    for ident in (104, 138, 139):
        button = journal.locator(f'button[data-quest="{ident}"]')
        button.click()
        assert button.get_attribute('aria-pressed') == 'true'
        assert sheet.get_attribute('src') == f'quest-journal/{ident}.png'
        assert sheet.evaluate('async el=>{await el.decode();return el.naturalWidth===305&&el.naturalHeight===252}')
    assert '已完成' in journal.locator('button[data-quest="138"]').inner_text()
    assert '消耗 10 张' in journal.locator('figcaption').inner_text()
    assert sheet.evaluate('el=>el.getBoundingClientRect().bottom<=el.closest(".play-panel").getBoundingClientRect().bottom')
    page.screenshot(path=OUT/'objectives.png')
    preview = page.locator('#daily-route-preview')
    preview.evaluate("el=>{el.dataset.previews='0';el.addEventListener('click',()=>el.dataset.previews++)}")
    page.locator('#quest-routes button').first.click()
    assert preview.get_attribute('data-previews') == ('0' if preview.is_disabled() else '1')
    assert page.locator('#daily-destination').input_value() == 'flying-pig'
    assert page.locator('#npc-panel[data-front]').count() == 1
    # Shell projection only. No movement or game request in this fixture.
    page.evaluate("""()=>{
      document.getElementById('daily-route-stop').disabled=false;
      paintWalkStep('飞天猪活动区',1);
    }""")
    assert page.locator('#npc-panel').is_hidden() and page.locator('#quest-panel').is_hidden()
    page.screenshot(path=OUT/'walking.png')
    assert '第 1 段' in page.locator('#walk-details').inner_text()
    stop_box = page.locator('#walk-stop').bounding_box()
    page.evaluate("""()=>{
      const p=gameplay.world.player;
      window.savedWalkHp=[p.hp,p.max_hp];
      p.hp=42;p.max_hp=130;battleHUD.paint();
    }""")
    assert page.locator('#walk-health.danger').inner_text() == '主人生命 42/130'
    assert page.locator('#walk-health').is_visible() and page.locator('#walk-stop').bounding_box() == stop_box
    page.screenshot(path=OUT/'walking-injured.png')
    page.locator('#walk-stop').click()
    assert page.locator('#walk-stop').is_hidden()
    assert page.locator('#walk-health').is_hidden()
    page.evaluate("""()=>{
      const p=gameplay.world.player;
      [p.hp,p.max_hp]=window.savedWalkHp;battleHUD.paint();
    }""")
    assert '已停止后续导航' in page.locator('#walk-details').inner_text()
    page.locator('#walk-details').click()
    assert page.locator('#npc-panel[data-front]').count()
    page.locator('[data-panel-close="npc-panel"]').click()
    page.evaluate("""()=>{
      const w=questActionUI.world;
      Object.assign(w.inventory.pocket[0],{item:178,count:1});
      questActionUI.paint();
    }""")
    assert tracker.inner_text().startswith('祝福项链 1/1')
    tracker.click()
    assert '埃克特' in page.locator('#quest-routes button').first.inner_text()
    assert sheet.get_attribute('src') == 'quest-journal/139.png'
    page.locator('[data-panel-close="quest-panel"]').click()
    page.evaluate("""()=>{
      const w=questActionUI.world;
      Object.assign(w.inventory.pocket[0],{item:3704,count:3});
      w.quests_snapshot_complete=false;
      questActionUI.paint();
    }""")
    assert tracker.is_hidden()
    assert journal.is_hidden() and not journal.locator('button,img').count()
    results.setdefault('tracking', []).append('bag count, quest route selection, no walk, incomplete snapshot')
    page.keyboard.press('u')
    bag=page.locator('#bag-panel')
    assert bag.evaluate("""p=>['bag-grid','equipment-grid'].every(id=>{
      const r=document.getElementById(id).getBoundingClientRect(),b=p.getBoundingClientRect();
      return r.bottom<=b.bottom&&r.top>=b.top&&r.left>=b.left&&r.right<=b.right
    })""")
    slot=page.locator('#bag-grid [data-slot="79"]')
    worn=page.locator('#equipment-grid [data-slot="6"]')
    slot.click(button='right')
    assert '需要 5 级' in page.locator('#bag-inspect').inner_text()
    assert page.evaluate('!equipmentUI.choice && !gameplay.inventorySelection')
    page.screenshot(path=OUT/'bag.png')
    slot.dblclick()
    assert page.evaluate("equipmentUI.choice?.kind==='equip' && equipmentUI.choice.item.slot===79"),page.evaluate('equipmentUI.gate()')
    page.locator('#equipment-cancel').click()
    bag.locator('.window-title select').select_option('top')
    worn.dblclick()
    assert page.evaluate("equipmentUI.choice?.kind==='unequip' && equipmentUI.choice.item.slot===6")
    page.locator('#equipment-cancel').click()
    bag.locator('.window-title select').select_option('top')
    page.locator('#bag-grid [data-slot="0"]').dblclick()
    assert page.evaluate('!equipmentUI.choice && !__offlineForbidden.length')
    page.evaluate("""()=>{
      const live=worldPreview.live;
      window.gearCheck={post:live.post,calls:[],worn:equipmentUI.world.inventory.equipment[6]};
      live.post=async(path,b)=>{
        if(!path.startsWith('/api/equipment/'))return gearCheck.post(path,b);
        gearCheck.calls.push([path,b.equipment_slot,b.pocket_slot??null,b.expected_item.item]);
        throw Object.assign(Error('offline refusal'),{serverRejected:true});
      };
    }""")
    worn.drag_to(slot)
    assert not page.evaluate('gearCheck.calls.length')
    worn.drag_to(page.locator('#bag-grid [data-slot]:not([data-item])').last)
    assert page.evaluate('gearCheck.calls')==[['/api/equipment/unequip',6,None,5917]],page.evaluate('[equipmentUI.gate(),equipmentUI.stationary()]')
    page.evaluate("""()=>{
      delete equipmentUI.world.inventory.equipment[6];gameplay.paint();equipmentUI.paint();
      document.querySelector('#bag-grid [data-slot="79"]').addEventListener('click',()=>equipmentUI.serial++,{once:true});
    }""")
    slot.dblclick()
    assert page.evaluate('gearCheck.calls.length')==1
    if page.evaluate('!!equipmentUI.choice'):
        page.locator('#equipment-cancel').click()
        bag.locator('.window-title select').select_option('top')
    slot.dblclick()
    assert page.evaluate('gearCheck.calls.slice(1)')==[['/api/equipment/equip',6,79,5917]]
    page.evaluate("""()=>{
      worldPreview.live.post=gearCheck.post;equipmentUI.world.inventory.equipment[6]=gearCheck.worn;
      delete window.gearCheck;gameplay.paint();equipmentUI.paint();
    }""")
    results['bag']=['visible 80 + 15', 'inspect without selection', 'occupied slot preview only',
                    'no double-click potion','occupied drag blocked','stale double click blocked',
                    'direct unequip to first available','direct equip, synthetic refusal']
    page.locator('#bag-panel .window-title select').select_option('equipment-panel')
    assert page.locator('#bag-panel').evaluate('p=>p.scrollTop>0&&scrollY===0')
    page.screenshot(path=OUT/'bag-gear.png')
    page.keyboard.press('y')
    assert page.locator('#role-panel[data-front]').count()
    page.locator('[data-panel-target="bag-panel"]').click()
    assert page.locator('#bag-panel[data-front]').count()
    page.keyboard.press('Escape')
    assert page.locator('#bag-panel').is_hidden()
    assert page.locator('#role-panel[data-front]').count()
    page.keyboard.press('Escape')
    assert page.locator('#role-panel').is_hidden()
    assert page.evaluate('document.activeElement.dataset.panelTarget==="role-panel"')
    page.keyboard.press('t')
    page.keyboard.press('m')
    assert page.locator('#world-map-panel #minimap-canvas').is_visible()
    page.keyboard.press('n')
    assert page.locator('#minimap-canvas').is_hidden()
    page.keyboard.press('n')
    assert page.locator('#minimap-canvas').is_visible()
    page.keyboard.press('i')
    page.keyboard.press('u')
    assert page.locator('#world-map-panel:modal').count()
    assert page.locator('#skills-panel').is_hidden() and page.locator('#bag-panel').is_hidden()
    page.keyboard.press('Escape')
    assert page.locator('#world-map-panel').is_hidden() and page.locator('#pets-panel').is_visible()
    page.keyboard.press('Escape')
    page.keyboard.press('i')
    page.locator('#skills-panel .window-title select').select_option(label='火球术')
    assert page.locator('#fireball-select').evaluate('el=>{const b=el.getBoundingClientRect();return el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))}')
    page.locator('#skills-panel .window-title select').select_option('skills-list')
    page.screenshot(path=OUT/'skills.png')
    assert page.locator('#skills-panel').evaluate('p=>p.scrollTop>0&&scrollY===0')
    page.keyboard.press('Escape')
    assert page.locator('#skills-panel').is_hidden()
    page.locator('#world').focus()
    page.keyboard.press('Enter')
    draft=page.locator('#field-draft')
    assert draft.evaluate('n=>n===document.activeElement')
    draft.fill('私聊草稿')
    draft.dispatch_event('keydown',dict(key='Enter',isComposing=True,bubbles=True))
    assert page.locator('#chat-panel').is_hidden()
    assert page.locator('#chat-text').input_value()=='私聊草稿'
    draft.fill('')
    page.keyboard.press('Escape')
    assert page.locator('#world').evaluate('n=>n===document.activeElement')
    page.locator('[data-panel-target="chat-panel"]').click()
    page.locator('#chat-text').press_sequentially('itmyunqchs')
    assert page.locator('#chat-text').input_value()=='itmyunqchs'
    assert page.locator('#play-windows>.play-panel:visible:not(#minimap-panel)').count()==1
    page.locator('[data-panel-close="chat-panel"]').click()
    page.locator('[data-panel-target="chat-panel"]').click()
    assert page.locator('#chat-text').input_value()=='itmyunqchs'
    page.keyboard.press('Escape')
    page.locator('[data-native-menu="system"]').click()
    page.screenshot(path=OUT/'system.png')
    page.locator('#debug-tools>summary').click()
    assert page.locator('#movement-budget').is_visible()
    page.keyboard.press('Escape')
    assert page.locator('#movement-budget').is_hidden()
    page.locator('[data-panel-close="system-panel"]').click()
    assert page.locator('#minimap-canvas').is_visible()
    page.wait_for_function('''()=>{
        worldPreview.render();
        return !!minimapUI.terrain?.native && !minimapUI.canvas.hidden;
    }''')
    small = page.locator('#minimap-canvas')
    tip = page.locator('#minimap-tip')
    assert '出战宠物' in page.locator('#minimap-legend').inner_text()
    assert '象牙海岸' in page.locator('#minimap-legend').inner_text()
    # Locator hover waits for the floating window to settle after ResizeObserver.
    for width, height in (*VIEWPORTS, VIEWPORTS[0]):
        page.set_viewport_size(dict(width=width, height=height))
        box = small.bounding_box()
        small.hover(position=dict(x=182*box['width']/280, y=45*box['height']/140))
        assert tip.inner_text() == '原版提示 · 纯白海岸方向', (width, height, tip.inner_text())
        assert_reachable(page)
        if width == 1280:
            page.screenshot(path=OUT/'minimap.png')
        page.mouse.move(0, 0)
        assert tip.inner_text() == '悬停查看原版地点提示'
    page.keyboard.press('n')
    page.evaluate('worldPreview.render()')
    assert tip.text_content() == ''
    assert page.evaluate("""()=>{
        const observer=new MutationObserver(()=>{});
        for(const node of [minimapUI.panel,...document.querySelectorAll(
            '.hud,#live-coast,#live-travel,#live-talk,#performance,#network-status')])
            observer.observe(node,{attributes:true,childList:true,subtree:true});
        for(let i=0;i<5;i++)worldPreview.render();
        const count=observer.takeRecords().length;
        observer.disconnect();
        return count;
    }""") == 0
    for button in page.locator('#play-tools button[aria-controls]:not(#world-map-toggle)').all():
        panel_id=button.get_attribute('aria-controls')
        button.click()
        panel=page.locator('#'+panel_id)
        assert panel.is_visible() and button.get_attribute('aria-expanded')=='true',panel_id
        assert_reachable(page)
        assert panel.evaluate('el=>el.scrollWidth<=el.clientWidth+1'),panel_id
        if panel_id=='npc-panel':
            page.screenshot(path=OUT/'npc.png')
            page.evaluate("""()=>{
              const opt={id:999,text:'未核验分支',text_encoding_valid:true};
              window.__speakerTest=npcUI.flow;
              npcUI.flow={dialog:{npc:1,resource:263,revision:2,request_id:'offline',text_encoding_valid:true,
                text:'合成对话@去飞天猪附近找一找。@'+('离线长文本测试。'.repeat(80)),options:Array(10).fill(opt)}};
              npcUI.paint();
            }""")
            assert page.locator('#npc-name').inner_text()=='埃克特'
            assert not page.locator('#npc-routes').evaluate('n=>n.open')
            assert page.locator('#npc-options button:disabled').count()==10
            assert page.locator('#npc-figure').evaluate("n=>getComputedStyle(n).backgroundImage.includes('npc/263.png')")
            assert page.evaluate("""()=>['npc-text','npc-options'].every(id=>{
               const n=document.getElementById(id);return n.scrollHeight>n.clientHeight
            })""")
            assert panel.evaluate("""p=>document.getElementById('npc-close').getBoundingClientRect().bottom<=p.getBoundingClientRect().bottom""")
            page.wait_for_function('''()=>{
              const r=document.getElementById('npc-panel').getBoundingClientRect();
              const chat=document.getElementById('field-chat').getBoundingClientRect();
              return r.width===380 && r.height===438 && r.bottom<=chat.top;
            }''',timeout=2500)
            assert page.evaluate('''()=>{
              const body=document.getElementById('npc-text'),list=document.getElementById('npc-options');
              const b=list.firstElementChild;
              list.scrollTop=58;body.scrollTop=120;
              npcUI.paint();
              const same=b===list.firstElementChild && list.scrollTop===58 && body.scrollTop===120;
              npcUI.flow.dialog.revision++;
              npcUI.paint();
              return same && b!==list.firstElementChild && !list.scrollTop && !body.scrollTop;
            }''')
            page.screenshot(path=OUT/'npc-dialog.png')
            page.locator('#npc-routes summary').click()
            assert page.locator('#npc-list').is_visible()
            page.locator('#npc-routes summary').click()
            assert page.locator('#npc-text').is_visible()
            page.evaluate('npcUI.flow=window.__speakerTest;npcUI.paint()')
            assert page.locator('#npc-speaker').is_hidden()
            assert page.locator('#npc-routes').evaluate('n=>n.open')
        panel.locator('.panel-fold').click()
        assert panel.is_hidden(),panel_id
    page.set_viewport_size(dict(width=1440,height=900))
    page.keyboard.press('y')
    role=page.locator('#role-panel')
    title=role.locator('.window-title').bounding_box()
    page.mouse.move(title['x']+25,title['y']+13)
    page.mouse.down()
    page.mouse.move(1439,899,steps=8)
    page.mouse.up()
    page.screenshot(path=OUT/'role-drag.png')
    assert role.evaluate("""el=>{
        const pane=el.getBoundingClientRect(), area=el.parentElement.getBoundingClientRect();
        return Math.abs(pane.right-area.right)<1&&Math.abs(pane.bottom-area.bottom)<1;
    }""")
    page.set_viewport_size(dict(width=1280,height=720))
    page.wait_for_function("""()=>{
        const pane=document.querySelector('#role-panel').getBoundingClientRect(),area=document.querySelector('#play-area').getBoundingClientRect();
        return pane.right<=area.right+1&&pane.bottom<=area.bottom+1;
    }""")
    page.keyboard.press('Escape')
    assert_reachable(page)
    page.locator('[data-panel-target="shop-panel"]').click()
    page.evaluate("""()=>{
      document.querySelector('#shop-purchase-status').textContent='正在等待服务器确认';
      document.querySelector('#shop-catalog').hidden=false;
    }""")
    page.keyboard.press('Escape')
    page.locator('[data-panel-target="shop-panel"]').click()
    assert page.locator('#shop-purchase-status').inner_text()=='正在等待服务器确认'
    assert not page.locator('#shop-catalog').evaluate('el=>el.hidden')
    page.keyboard.press('Escape')
    # A long recovery notice or previous result cannot push the hotkeys out.
    page.evaluate('''()=>{
      for(const id of ['network-status','battle-status','quickbar-status','combat-log','status'])
        document.getElementById(id).textContent='离线回归：请等待服务器确认，勿重发。'.repeat(24);
    }''')
    assert_reachable(page)
    assert page.evaluate('document.documentElement.scrollHeight===innerHeight && window.scrollY===0')
    page.set_viewport_size(dict(width=390,height=844))
    page.keyboard.press('u')
    page.locator('#bag-panel .window-title select').select_option('top')
    page.screenshot(path=OUT/'narrow-bag.png')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.locator('[data-panel-close="bag-panel"]').click()
    results['checks']=['2 exclusive key layouts + reload','M/N/Q','focus guards','4 desktop sizes','4 party members','10 F slots','target HP','original item sprites',
        'panel stacking and scrolling','M modal isolation','Esc and focus','retained chat draft',
        'pending shop status','diagnostics','original minimap, party and hover at 4 sizes','resize after dragging','390px narrow window',
        'long recovery notices','Tab rotates original item sprites','pet portraits','skill jumps','unique IDs']


def check_pet_gestures(page, results):
    page.locator('[data-panel-target="pets-panel"]').click()
    core=page.locator('#pet-pocket-grid button[data-slot="3"]')
    assert '待复活' in core.get_attribute('aria-label') and '待复活' in core.get_attribute('data-pet-care')
    assert '核心待复活' in page.locator('#pet-summon-source option[value="3"]').text_content()
    assert '核心待复活' in page.locator('#pet-move-source option[value="3"]').text_content()
    core.click()
    detail=page.locator('#pet-detail').inner_text()
    assert '核心待复活' in detail and 'HP 5006' not in detail
    pet = page.locator('#pet-pocket-grid button[data-slot="0"]')
    confirm = page.locator('#pet-summon-confirm')
    # Synthetic HTTP refusal keeps this roster unchanged, and verifies that
    # ordinary gestures reach exactly one transport call without a preview.
    page.evaluate("""()=>{
      const live=worldPreview.live;
      window.petCheck={post:live.post,prior:petUI.world.pet_operation,calls:[]};
      live.post=async(path,b)=>{
        const recall=path==='/api/pets/recall';
        if(!recall&&path!=='/api/pets/summon')return petCheck.post(path,b);
        petCheck.calls.push([path,b.active_slot,b.pocket_slot??null]);
        return {kind:recall?'pet_recall':'pet_summon',status:'rejected',
          epoch:b.epoch,request_id:b.request_id,source_generation:b.expected_source.generation,
          active_slot:b.active_slot,pocket_slot:b.pocket_slot??petUI.firstPocket()};
      };
    }""")
    pet.dblclick()
    assert confirm.is_disabled() and not page.evaluate('petCheck.calls.length')  # full party
    recall = page.locator('#pet-recall-confirm')
    page.locator('[data-summon-slot="2"]').dblclick()
    assert page.locator('#pet-recall-source').input_value() == '2'
    assert page.evaluate('petCheck.calls') == [['/api/pets/recall', 2, None]]
    assert recall.is_disabled() and '拒绝' in page.locator('#pet-roster-result').inner_text()
    page.evaluate("""()=>{
      petCheck.removed=petUI.world.pets['0:1'];
      delete petUI.world.pets['0:1'];petUI.paint();
    }""")
    core.dblclick()
    assert confirm.is_disabled() and page.evaluate('petCheck.calls.length') == 1
    pet.dblclick()
    assert page.locator('#pet-summon-source').input_value() == '0'
    assert page.locator('#pet-summon-target').input_value() == '1'
    assert page.evaluate('petCheck.calls') == [['/api/pets/recall', 2, None], ['/api/pets/summon', 1, 0]]
    assert confirm.is_disabled() and '拒绝' in page.locator('#pet-roster-result').inner_text()
    page.locator('#pet-care button').first.click()
    assert confirm.is_enabled() and confirm.evaluate('el=>el===document.activeElement')
    page.locator('#pet-summon-cancel').click()
    assert confirm.is_disabled() and page.evaluate('petCheck.calls.length') == 2
    page.evaluate("""()=>{
      worldPreview.live.post=petCheck.post;petUI.world.pet_operation=petCheck.prior;
      petUI.world.pets['0:1']=petCheck.removed;delete window.petCheck;petUI.paint();
    }""")
    results['pet_double_click']=['full','direct recall slot 3','inactive','direct summon slot 2','synthetic refusal','cancel detail preview']
    page.locator('[data-panel-close="pets-panel"]').click()



def assert_reachable(page):
    covered=page.evaluate("""()=>{
      const selectors=['[data-quickbar-slot]','#quickbar-flip','#play-tools button[aria-controls]'];
      if(!document.querySelector('#play-windows [data-front]')){
        selectors.push('.native-face','#field-target','#field-draft');
      }
      return [...document.querySelectorAll(selectors.join(','))].filter(node=>{
        const b=node.getBoundingClientRect();
        return !node.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
      }).map(node=>node.id||node.textContent);
    }""")
    assert not covered, covered


def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true', help='Capture original geometry only')
    parser.add_argument('--output',type=Path,help='Fresh directory under var for an independent run')
    args = parser.parse_args()
    if args.output:
        OUT=args.output.resolve()
        if OUT.parent!=ROOT/'var' or OUT.exists():
            parser.error('A fresh directory under var/ is required')
    OUT.mkdir(parents=True, exist_ok=True)
    results = {'baseline':args.baseline, 'synthetic':True, 'actual_server':False, 'screens':[], 'errors':[], 'blocked':[]}
    allowed = {'/' + str(path.relative_to(ROOT / 'web')):path for path in static_files()}
    sources = [ROOT / 'web' / name for name in ('index.html', 'battle-hud.css', 'battle-hud.js', 'pet-ui.js',
                                                'play-shell.js', 'play-shell.css', 'skill-ui.js','experience.js','experience.css','native-skin.css','world-player.js')]
    sources.extend(ROOT / 'web' / name for name in ('native-windows.css','skill-art.js','native-entry.css','gameplay-ui.js','equipment-ui.js'))
    sources.append(ROOT / 'tests/browser/test_world_shell_offline.py')
    results['source_sha256'] = {
        str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in sources
    }

    def route(request):
        req = request.request
        if request_kind(req.method, req.url, ORIGIN, allowed) == 'static':
            request.fulfill(path=allowed[req.url[len(ORIGIN):]])
        else:
            results['blocked'].append(req.resource_type)
            request.abort()

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                args=['--disable-background-networking', '--disable-component-update', '--no-first-run'])
            results['chrome'] = browser.version
            context = browser.new_context(service_workers='block', viewport=dict(width=1280, height=720))
            context.route('**/*', route)
            context.route_web_socket('**/*', lambda ws:(results['blocked'].append('ws'), ws.close()))
            context.add_init_script(GUARD)
            page = context.new_page()
            page.set_default_timeout(7000)
            page.on('pageerror', lambda error:results['errors'].append(str(error)))
            page.goto(ORIGIN + '/index.html', wait_until='networkidle')
            page.wait_for_function('!!window.worldPreview && !!window.gameplay')
            if not args.baseline:
                assert page.evaluate('gameplay.actorImages.size') == 0
                results['startup'] = page.evaluate("""()=>({
                  scripts:performance.getEntriesByType('resource').filter(r=>r.name.endsWith('.js')).length,
                  heap:performance.memory?.usedJSHeapSize,dom_ms:performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd,
                  area:performance.getEntriesByType('resource').filter(r=>r.name.match(/area-(stun|heal|damage)-assets/)).length
                })""")
                assert results['startup']['area'] == 0
                assert page.evaluate('!window.areaStunPresentation && !window.areaHealPresentation && !window.areaDamagePresentation')
            check(page, results, args.baseline)
            if not args.baseline:
                count, total = page.evaluate('[gameplay.actorImages.size,Object.keys(gameplay.actorAssets).length]')
                assert 0 < count < total and page.evaluate('gameplay.images[197].naturalWidth > 0')
                results['actor_atlases'] = dict(before_entry=0, loaded=count, available=total)
            results['forbidden'] = page.evaluate('__offlineForbidden')
            assert not results['errors'] and not results['blocked'] and not results['forbidden'], results
            browser.close()
            results['passed'] = True
    finally:
        report = OUT / ('before.json' if args.baseline else 'after.json')
        report.write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n')
        print(report)


if __name__ == '__main__':
    main()
