"""T334 real Chrome layout checks; isolated static server, no game connection.

UI navigation is exercised through actual buttons. This is not live gameplay
or an original-client visual comparison. No API request is permitted.
"""
import argparse
import subprocess
import hashlib
import http.server
import json
import os
from pathlib import Path
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--panels', action='store_true', help='Add synthetic chat and ordinary MP item UI checks')
    parser.add_argument('--self-effects', action='store_true', help='Add synthetic normal self-effect family and archived NPC art checks')
    parser.add_argument('--minimap', action='store_true', help='Add explicitly synthetic minimap lifecycle checks')
    args = parser.parse_args()
    out = (args.output or ROOT / 'var/t334-play-shell-offline').resolve()
    if not out.is_relative_to((ROOT / 'var').resolve()) or out == (ROOT / 'var').resolve():
        parser.error('Output must be under repository var/')
    if args.output and out.exists():
        parser.error('Explicit output must be fresh')
    out.mkdir(parents=True, exist_ok=not bool(args.output))
    sources = ['web/index.html', 'web/world-player.js', 'web/play-shell.js',
               'web/play-shell.css', 'web/minimap-ui.js', 'web/minimap-ui.css',
               'web/world-map-ui.js', 'web/world-map-ui.css', 'web/world-map/world-map-assets.js',
               'web/live-connection.js', 'web/navigation.js', 'web/chat-ui.js', 'web/chat-ui.css',
               'web/gameplay-ui.js', 'gateway/stat_item_session.py', 'gateway/consumable_profiles.py', 'tests/browser/test_skills_browser.py',
               'tests/fixtures/transition-entry-fixture.json', 'tests/fixtures/gameplay-fixture.json',
               'tests/fixtures/entry-packets.json', 'tests/browser/test_play_shell_offline.py']
    if args.self_effects:
        sources += ['web/self-evasion-ui.js', 'web/self-evasion-presentation.js',
                    'gateway/self_effect_profiles.py', 'docs/evidence/t691-mp-actual03/report.json']
        sources += [str(p.relative_to(ROOT)) for p in (ROOT / 'web').glob('npc-*') if p.is_file()]
    source_hashes = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                     for p in sources if (ROOT / p).is_file()}
    report = dict(status='running', actual_game_server=False, synthetic_events=args.minimap or args.panels or args.self_effects,
                  commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  source_sha256=source_hashes, checks=[], errors=[], forbidden=[])

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT / 'web'), **kwargs)

        def log_message(self, *args):
            pass

        def do_POST(self):
            report['forbidden'].append(self.path)
            self.send_error(403)

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get(
                'LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
                headless=True)
            report['browser'] = browser.version
            page = browser.new_page(viewport={'width': 1440, 'height': 900},
                                    service_workers='block')
            page.on('pageerror', lambda e: report['errors'].append(str(e)))

            def route(r):
                if (r.request.url.startswith(origin + '/') and r.request.method == 'GET'
                        and not urlsplit(r.request.url).path.startswith('/api/')):
                    r.continue_()
                else:
                    report['forbidden'].append(r.request.url)
                    r.abort()

            page.route('**/*', route)
            page.goto(origin + '/')
            page.wait_for_function('!!window.worldPreview && !!window.gameplay')
            assert page.evaluate('''()=>{const ids=[...document.querySelectorAll('[id]')].map(n=>n.id);
              return ids.length===new Set(ids).size}'''), 'Duplicate DOM IDs'
            bounds = page.locator('#world').bounding_box()
            # T1462 exact dbf443d5/current comparison both start at y544.59.
            # Check useful visible canvas area, not the historical shorter toolbar offset.
            assert bounds and bounds['height'] >= 350 and bounds['y'] + 300 <= page.viewport_size['height'], bounds
            assert page.locator('#character-login').is_visible()
            assert page.locator('#center').is_hidden()
            page.locator('#entry-show-map').check()
            page.locator('#entry-show-map').blur()
            assert page.locator('[data-panel-target="bag-panel"]').is_visible()
            assert not page.locator('#live-fault').is_visible()
            assert not page.locator('#movement-budget').is_visible()
            assert not page.locator('#replay').is_visible()
            report['checks'].append('Desktop entry hides camera until in world, offline preview exposes menu, debug closed, unique IDs')
            report['desktop_canvas'] = bounds
            page.screenshot(path=str(out / 'desktop.png'))

            # Exercise the actual proportional canvas pointer path after CSS resizing.
            target = page.evaluate('''()=>{const v=worldPreview,c=v.sim.player.cell;
              const t=[{x:c.x+1,y:c.y},{x:c.x-1,y:c.y},{x:c.x,y:c.y+1}].find(t=>v.nav.walkable(t));
              if(!t)throw Error('No adjacent offline walkable cell');
              const p=v.screen(t),canvas=document.getElementById('world'),r=canvas.getBoundingClientRect();
              return {cell:t,x:r.left+p.x*r.width/canvas.width,y:r.top+p.y*r.height/canvas.height}}''')
            page.mouse.click(target['x'], target['y'])
            page.wait_for_function('t=>worldPreview.sim.player.cell.x===t.x&&worldPreview.sim.player.cell.y===t.y', arg=target['cell'])
            report['checks'].append('Actual resized canvas click moves offline actor to the selected cell; no game request')

            # SkillPanel owns this shortcut; wrapping it must not conceal its panel.
            page.locator('#world').focus()
            page.keyboard.press('i')
            assert page.locator('#skills-panel').is_visible(), 'I must reveal skills'
            page.keyboard.press('i')
            assert not page.locator('#skills-panel').is_visible()
            page.locator('#sound-volume').focus()
            assert page.locator('#sound-volume').evaluate('n=>n===document.activeElement')
            page.keyboard.press('i')
            assert not page.locator('#skills-panel').is_visible(), 'I inside input must not open skills'
            report['checks'].append('Existing I shortcut works and preserves input focus exclusion without API')

            # Every shell trigger must reveal its actual controlled container,
            # without bypassing the existing game action handlers.
            triggers = page.locator('[data-panel-target]')
            assert triggers.count() >= 3, 'Expected normal panel navigation'
            for i in range(triggers.count()):
                button = triggers.nth(i)
                controlled = button.get_attribute('aria-controls')
                assert controlled
                if button.evaluate("n=>!!n.closest('#service-actions')"):
                    from experience_controls import front
                    front(page,'system-panel')
                closer=button if controlled=='minimap-panel' else page.locator('[data-panel-close="' + controlled + '"]')
                if button.get_attribute('aria-expanded')=='true':
                    closer.click()
                button.click()
                assert page.locator('#' + controlled).is_visible(), controlled
                report['checks'].append('Panel navigation: ' + controlled)
                closer.click()
                assert not page.locator('#' + controlled).is_visible()
                assert button.get_attribute('aria-expanded') == 'false'

            if args.minimap or args.panels or args.self_effects:
                from test_skills_browser import snapshot
                seed = snapshot()
                seed['world']['player']['name'] = 'OFFLINE MINIMAP'
                await_sync = """async seed=>{const s=structuredClone(seed),d=MAP_WORLDS[s.map];
                  s.world.map_collision={schema:1,status:'active',map:s.map,epoch:s.epoch,entry_generation:1,revision:0,
                    profile:MapCollision.PROFILE,map_sha256:d.region_metadata.source_sha256['map/'+s.map+'.xmp'],
                    width:d.width,height:d.height,flags_b64:d.flags_b64,metadata_b64:d.metadata_b64,
                    initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
                  await worldPreview.live.sync(s,worldPreview.live.generation);worldPreview.setPaused(true);worldPreview.render()}"""
                page.locator('#minimap-toggle').click()
                assert not page.locator('#minimap-canvas').is_visible()
                page.evaluate(await_sync, seed)
                assert page.locator('#minimap-canvas').is_visible()
                before = page.locator('#minimap-position').inner_text()
                # Accepted-motion event, not a click/POST. Explicitly synthetic.
                page.evaluate("""async()=>{const v=worldPreview,l=v.live,c=v.sim.player.cell;
                    const t=[{x:c.x+1,y:c.y},{x:c.x-1,y:c.y},{x:c.x,y:c.y+1}].find(t=>v.nav.walkable(t));
                    if(!t)throw Error('No adjacent walkable synthetic cell');
                    await l.event({type:'update',id:l.lastId+1,epoch:l.epoch,slot:0,
                      cell:[c.x,c.y],target:[t.x,t.y],budget:5,deadline:l.serverNow()+5000,received_ms:l.bridgeNow(),delay_ms:0});v.advance(1000)}""")
                assert page.locator('#minimap-position').inner_text() != before
                page.locator('#minimap-panel').screenshot(path=str(out / 'minimap.png'))
                page.evaluate("async()=>{const l=worldPreview.live;await l.event({type:'phase',id:l.lastId+1,epoch:l.epoch+1,phase:'reconnecting'})}")
                assert not page.locator('#minimap-canvas').is_visible()
                assert page.locator('#minimap-position').inner_text() == '坐标：待同步'
                seed['epoch'] += 2
                page.evaluate(await_sync, seed)
                assert page.locator('#minimap-canvas').is_visible()
                # A map load clears its old location until a new world snapshot.
                next_map = '057' if seed['map'] != '057' else '111'
                page.evaluate("async id=>{await worldPreview.switchMap(id)}", next_map)
                assert not page.locator('#minimap-canvas').is_visible()
                seed['map'] = seed['world']['map'] = next_map
                seed['epoch'] += 1
                page.evaluate(await_sync, seed)
                assert next_map in page.locator('#minimap-map-name').inner_text()
                assert page.locator('#minimap-canvas').is_visible()
                page.locator('[data-panel-close="minimap-panel"]').click()
                page.keyboard.press('m')
                assert not page.locator('#minimap-panel').is_visible()
                assert page.locator('#world-map-panel').is_visible()
                page.keyboard.press('m')
                assert not page.locator('#world-map-panel').is_visible()
                if args.panels:
                    from stat_item_session import capabilities
                    seed['epoch'] += 1
                    seed['world']['consumable_capabilities'] = capabilities()
                    seed['world']['inventory']['pocket'] = {'18': dict(slot=18,item=3705,count=3,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)}
                    seed['world']['player']['stats'][11] = 0
                    seed['world']['player']['stats'][13] = 100
                    seed['chat'] = dict(epoch=seed['epoch'],active=True,messages=[],request_count=0,request_limit=256,message_limit=128)
                    page.evaluate(await_sync, seed)
                    page.evaluate("""()=>{window.panelSyntheticPosts=[];const l=worldPreview.live;
                      window.panelOriginalPost=l.post.bind(l);window.panelChat={epoch:l.epoch,active:true,messages:[],request_count:0,request_limit:256,message_limit:128};
                      const emit=e=>l.event({id:l.lastId+1,epoch:l.epoch,...e});
                      l.post=async(path,body)=>{panelSyntheticPosts.push({path,body:structuredClone(body),synthetic:true});
                        if(path==='/api/chat/whisper'){
                          const message={id:1,epoch:l.epoch,channel:'whisper',direction:'outgoing',request_id:body.request_id,recipient:body.recipient,text:body.text,status:'sent_unconfirmed'};
                          panelChat.messages=[message];panelChat.request_count=1;
                          await emit({type:'chat_state',chat:structuredClone(panelChat)});return {message,chat:structuredClone(panelChat)};
                        }
                        if(path==='/api/inventory/use-stat'){
                          const operation={kind:'use_stat',stat:'mp',request_id:body.request_id,source_slot:18,item:structuredClone(body.expected),status:'pending'};
                          await emit({type:'inventory_operation',operation});
                          await emit({type:'vitals',actor_kind:3,index:11,value:100});
                          await emit({type:'inventory_delta',slot:18,item:{...body.expected,count:2},before:body.expected});
                          await emit({type:'inventory_operation',operation:{...operation,status:'confirmed'}});return {...operation,status:'confirmed'};
                        }
                        throw Error('Unexpected synthetic panel command '+path);
                      };
                    }""")
                    page.locator('[data-panel-target="chat-panel"]').click()
                    page.locator('#chat-recipient').fill('OwnedTwo')
                    page.locator('#chat-text').fill('hello <b>literal</b>')
                    page.locator('#chat-text').press('i')
                    assert not page.locator('#skills-panel').is_visible()
                    page.locator('#chat-send').click()
                    page.wait_for_function("panelSyntheticPosts.length===1 && !chatUI.busy")
                    assert '未确认送达' in page.locator('#chat-messages').inner_text()
                    assert page.locator('#chat-messages b').count() == 0
                    page.evaluate("""async()=>{const l=worldPreview.live;panelChat.messages.push({id:2,epoch:l.epoch,channel:'whisper',direction:'incoming',status:'received',sender:'OwnedTwo',text:'reply <img src=x>'});await l.event({id:l.lastId+1,epoch:l.epoch,type:'chat_state',chat:structuredClone(panelChat)})}""")
                    assert '收到私聊' in page.locator('#chat-messages').inner_text()
                    assert page.locator('#chat-messages img').count() == 0
                    page.locator('#chat-text').fill('unsent')
                    page.locator('#chat-clear').click()
                    assert page.evaluate('panelSyntheticPosts.length') == 1
                    page.locator('#chat-panel').screenshot(path=str(out / 'chat.png'))
                    page.locator('[data-panel-close="chat-panel"]').click()
                    page.locator('[data-panel-target="bag-panel"]').click()
                    page.locator('#bag-grid [data-slot="18"]').click()
                    assert not page.locator('#inventory-use-hp').is_disabled()
                    page.locator('#inventory-use-hp').click()
                    page.wait_for_function("panelSyntheticPosts.length===2 && !gameplay.busy")
                    assert page.evaluate("worldPreview.liveWorld.inventory.pocket['18'].count") == 2
                    assert page.evaluate("worldPreview.liveWorld.player.stats[11]") == 100
                    assert 'MP已同步' in page.locator('#inventory-status').inner_text()
                    page.locator('#bag-panel').screenshot(path=str(out / 'mp-item.png'))
                    page.locator('[data-panel-close="bag-panel"]').click()
                    report['synthetic_panel_posts'] = page.evaluate('panelSyntheticPosts')
                    page.evaluate("()=>{worldPreview.live.post=panelOriginalPost}")
                    report['checks'].append('Synthetic normal panels: private send/no delivery ACK, incoming literal text/IME shortcut isolation/clear zero POST; MP source button/server-event quantity+stat projection; two mocked POSTs, zero network API')
                if args.self_effects:
                    from self_effect_profiles import profile
                    archived = json.loads((ROOT / 'docs/evidence/t691-mp-actual03/report.json').read_text())
                    seed = next(x['state'] for x in archived['steps'] if x['step'] == 'recovered')
                    seed['epoch'] = 4000
                    seed['last_event_id'] = page.evaluate('Math.max(worldPreview.live.lastId,selfEvasionUI.eventId)')
                    seed['self_effect_capabilities'] = {'profiles': [profile(2,4), profile(7,1)]}
                    seed['world']['player']['name'] = 'OFFLINE SELF EFFECT'
                    seed['world']['player']['stats'][11:14:2] = [80,100]
                    seed['world']['player']['effects'] = []
                    seed['world']['skills'] = [dict(skill=2,level=4,allocated_sp=24),dict(skill=7,level=1,allocated_sp=5)]
                    seed['world']['skill_operation'] = None
                    seed['world']['inventory_operation'] = None
                    seed['world']['skill_effects'] = dict(epoch=4000,kind=3,entity=seed['world']['player']['entity_id'],complete=True,effects=[],known_absent=[])
                    page.evaluate(await_sync, seed)
                    page.evaluate("""()=>{window.effectPosts=[];window.effectOriginalPost=worldPreview.live.post.bind(worldPreview.live);
                      const banner=document.createElement('p');banner.id='effect-offline-banner';banner.textContent='OFFLINE / SYNTHETIC · 技能和NPC历史场景回放，无实服操作';banner.style='color:#ffd166';document.getElementById('skills-panel').prepend(banner);
                      const l=worldPreview.live,emit=e=>l.event({id:l.lastId+1,epoch:l.epoch,...e});
                      l.post=async(path,body)=>{if(path!=='/api/skill/self-effect')throw Error('Unexpected synthetic effect POST');
                        effectPosts.push({path,body:structuredClone(body)});
                        const op={kind:'self_effect',request_id:body.request_id,epoch:l.epoch,skill:2,level:4,target:'self',status:'pending',expected:{mp:80,cost:26,effect:2},mp_observed:false,success_observed:false,effect_observed:false};
                        await emit({type:'skill_operation',operation:op});await emit({type:'vitals',actor_kind:3,index:11,value:54});
                        await emit({type:'skill_effects',state:{epoch:l.epoch,kind:3,entity:gameplay.world.player.entity_id,complete:true,effects:[{skill:2,effect:2}],known_absent:[]}});
                        const done={...op,status:'confirmed',mp_observed:true,success_observed:true,effect_observed:true,raw_result:1};await emit({type:'skill_operation',operation:done});return done;
                      };
                    }""")
                    page.keyboard.press('i')
                    assert page.locator('#skills-panel').is_visible()
                    report['effect_context'] = page.evaluate('() => ({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,family:selfEvasionUI.familyMode,profiles:selfEvasionUI.profiles,skills:selfEvasionUI.world?.skills,gate:selfEvasionUI.gate(),eventId:selfEvasionUI.eventId})')
                    page.locator('#self-evasion-choice').select_option('2:4')
                    page.locator('#self-evasion-select').click()
                    assert '80 → 54' in page.locator('#self-evasion-status').inner_text()
                    page.locator('#self-evasion-cancel').click()
                    assert page.evaluate('effectPosts.length') == 0
                    page.locator('#self-evasion-select').click()
                    page.locator('#skills-panel').screenshot(path=str(out / 'self-effect-preview.png'))
                    page.locator('#self-evasion-cast').click()
                    page.wait_for_function('effectPosts.length===1 && selfEvasionUI.operation?.status==="confirmed"')
                    assert page.evaluate('worldPreview.liveWorld.player.stats[11]') == 54
                    assert page.locator('#self-evasion-select').is_disabled()
                    assert '不支持覆盖' in page.locator('#self-evasion-status').inner_text()
                    page.locator('#skills-panel').screenshot(path=str(out / 'self-effect-confirmed.png'))
                    report['synthetic_effect_posts'] = page.evaluate('effectPosts')
                    assert report['synthetic_effect_posts'][0]['body']['expected'] == dict(skill=2,level=4,mp=80)
                    page.locator('#self-evasion-choice').select_option('7:1')
                    assert page.locator('#self-evasion-select').is_enabled()
                    page.evaluate('()=>{worldPreview.live.post=effectOriginalPost;worldPreview.render()}')
                    page.locator('#world').screenshot(path=str(out / 'archived-npc-original-art.png'))
                    report['checks'].append('Synthetic normal I panel: exact learned profiles,26MP preview,cancel zero POST,one family request,three-evidence receipt,occupied effect slot gate; archived057 NPCs use new art; zero real API')
                page.evaluate("window.dispatchEvent(new Event('pagehide'))")
                assert page.locator('#minimap-position').inner_text() == '坐标：待同步'
                report['checks'].append('Synthetic minimap: normal button, accepted movement, disconnect clear, fresh snapshot, map switch, pagehide clear; M opens separate world map; zero API')

            page.set_viewport_size({'width': 390, 'height': 844})
            page.evaluate('window.scrollTo(0,0)')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), 'Mobile page overflow'
            assert page.locator('#world').bounding_box()['width'] <= 390
            page.screenshot(path=str(out / 'mobile.png'))
            report['checks'].append('390px viewport has no page-wide overflow')
            assert not report['errors'] and not report['forbidden'], report
            assert all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h
                       for p, h in source_hashes.items())
            report['status'] = 'passed'
            browser.close()
    except Exception as e:
        report['status'] = 'failed'
        report['failure'] = str(e)
        raise
    finally:
        server.shutdown()
        server.server_close()
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
