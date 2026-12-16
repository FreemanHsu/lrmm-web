"""T329 actual Chrome, synthetic contract / movement / hydration recovery.

No live gateway, account, SQL or packet use. Static cache fallback is read-only.
All /api requests are forbidden; the movement POST method is an in-memory spy.
"""
import argparse
import hashlib
import http.server
import json
import os
from pathlib import Path
import threading
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from test_skills_browser import snapshot

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache-root', type=Path, default=ROOT/'web')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    cache = args.cache_root.resolve()
    out = ROOT/'var/t329-map-collision-browser'
    if args.output:
        out = (ROOT/args.output).resolve()
        if out.parent!=ROOT/'var' or not out.name.startswith('t329-map-collision-') or out.exists():
            parser.error('Fresh var/t329-map-collision-* output required')
    out.mkdir(parents=True, exist_ok=True)
    report = dict(offline=True, synthetic=True, actual_game_server=False,
                  status='running', errors=[], forbidden=[], checks=[], console=[],
                  source_sha256={name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ('web/map-collision.js','web/navigation.js','web/live-connection.js','web/world-player.js','web/index.html')})

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args): pass
        def translate_path(self, path):
            relative = urlsplit(path).path.lstrip('/') or 'index.html'
            local = (ROOT/'web'/relative).resolve()
            if not local.is_relative_to(ROOT/'web'):
                return str(ROOT/'web/__forbidden__')
            if local.is_file(): return str(local)
            fallback = (cache/relative).resolve()
            return str(fallback if fallback.is_relative_to(cache) else ROOT/'web/__forbidden__')
        def do_GET(self):
            if urlsplit(self.path).path.startswith('/api/'):
                report['forbidden'].append(self.path); self.send_error(403); return
            super().do_GET()
        def do_POST(self):
            report['forbidden'].append(self.path); self.send_error(403)

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'), headless=True)
            report['browser_version']=browser.version
            page = browser.new_page(viewport={'width': 1440, 'height': 1100}, service_workers='block')
            page.on('pageerror', lambda error: report['errors'].append(str(error)))
            page.on('console', lambda msg: report['console'].append(msg.text) if msg.type == 'error' else None)
            def route(r):
                if r.request.url.startswith(origin+'/') and not urlsplit(r.request.url).path.startswith('/api/') and r.request.method == 'GET':
                    r.continue_()
                else:
                    report['forbidden'].append(r.request.url); r.abort()
            page.route('**/*', route)
            page.goto(origin+'/')
            try: page.wait_for_function('!!window.worldPreview && !!window.gameplay', timeout=15000)
            except Exception:
                report['status']='failed'; report['page_status']=page.locator('#status').inner_text(); raise
            result = page.evaluate('''async ({seed,manifest})=>{
              const v=worldPreview,l=v.live,check=(ok,msg)=>{if(!ok)throw Error(msg)},checks=[];
              const mark=msg=>checks.push(msg),b64=a=>{let s='';for(const n of a)s+=String.fromCharCode(n);return btoa(s)};
              const blank=new Uint8Array(65536),attrs=new Uint8Array(131072);
              for(const [id,data] of Object.entries(MAP_WORLDS))data.region_metadata={schema:1,map:id,profile:MapCollision.PROFILE,static_label:0,scope:'region_geometry_and_static_label_only',source_sha256:{['map/'+id+'.xmp']:manifest.maps[id].sha256}};
              seed.epoch=329;seed.world.player.name='离线碰撞验证';seed.world.npc_block_centers=[];seed.world.entities={};
              seed.entry_generation=1;seed.latest[0].generation=0;seed.latest[0].motion_revision=0;
              const projection=(revision,extra={})=>({schema:1,status:'active',map:seed.map,epoch:329,entry_generation:1,revision,profile:MapCollision.PROFILE,map_sha256:manifest.maps[seed.map].sha256,width:256,height:256,flags_b64:b64(blank),metadata_b64:b64(attrs),initial_list_observed:false,complete:false,scope:MapCollision.SCOPE,...extra});
              seed.world.map_collision=projection(0);let eventId=0;window.moveSpy=[];
              l.post=async(path,body)=>{moveSpy.push({path,body});return {sent:true}};
              await l.sync(structuredClone(seed),l.generation);v.setPaused(true);
              const start={...v.sim.player.cell},target={x:start.x+1,y:start.y},blocked=blank.slice();blocked[target.x*256+target.y]=7;
              const emit=collision=>l.event({id:++eventId,type:'map_collision',epoch:329,collision});
              await emit(projection(1,{flags_b64:b64(blocked)}));
              v.render();
              check(v.command(target).status==='blocked','blocked normal command');check(moveSpy.length===0,'blocked sends nothing');
              check(document.getElementById('status').textContent.includes('不可通行'),'clear blocked feedback');
              await l.event({id:++eventId,type:'npc_blocks',epoch:329,centers:[[start.x,start.y]]});check(v.nav.walkable(start),'legacy centers do not overwrite full projection');
              await emit(projection(2));check(v.command(target).status==='ok','cleared target allowed');await Promise.resolve();
              check(moveSpy.length===1&&moveSpy[0].path==='/api/move','one normal move intent');check(v.sim.player.cell.x===start.x&&v.sim.player.cell.y===start.y,'no fake server coordinate');
              await emit(projection(3,{flags_b64:b64(blocked)}));check(moveSpy.length===1,'collision update never resends');
              mark('Blocked target feedback; unblocked normal move intent once; legacy overlay isolation; no invented position or resend');
              l.pending.clear();const select=liveAvatar.select.bind(liveAvatar);let release;
              liveAvatar.select=async()=>new Promise(r=>release=r);
              const hydrate=l.sync(structuredClone(seed),l.generation);for(let tries=0;!release&&tries<100;tries++)await new Promise(r=>setTimeout(r,10));check(!!release,'avatar hydration entered');
              await emit(projection(4,{flags_b64:b64(blocked)}));release();await hydrate;liveAvatar.select=select;v.setPaused(true);
              check(v.liveWorld.map_collision.revision===4&&!v.nav.walkable(target),'avatar await cannot roll back new projection');
              mark('Snapshot refresh while avatar pending keeps newer full projection');
              try{await emit(projection(5,{metadata_b64:'broken'}));throw Error('accepted malformed')}catch(error){check(error.message!=='accepted malformed','reject malformed')}
              check(!l.ready&&v.command(target).status==='offline','malformed pauses movement');check(moveSpy.length===1,'invalid never sends');
              await l.sync({...structuredClone(seed),world:{...structuredClone(seed.world),map_collision:projection(6)}},l.generation);v.setPaused(true);check(l.ready&&v.nav.walkable(target),'fresh snapshot restores');
              mark('Malformed current projection fails closed; valid full snapshot restores navigation');
              await l.event({id:++eventId,type:'phase',epoch:330,phase:'transitioning'});check(l.collision.current===null,'transition clears identity');
              const next=structuredClone(seed);next.epoch=330;next.entry_generation=2;next.map=seed.map==='057'?'111':'057';next.world.map=next.map;next.world.map_collision=projection(0,{map:next.map,epoch:330,entry_generation:2,map_sha256:manifest.maps[next.map].sha256});
              await l.sync(next,l.generation);v.setPaused(true);check(v.data.map===next.map,'map resources switched');
              await emit(projection(99,{flags_b64:b64(blocked)}));check(v.liveWorld.map_collision.revision===0,'old entry ignored');
              mark('Map switch and old entry isolation');
              next.world.map_collision.flags_b64=b64(blocked);next.world.map_collision.revision=1;
              await l.sync(next,l.generation);v.setPaused(true);v.render();
              const screen=v.screen(target),canvas=document.getElementById('world'),rect=canvas.getBoundingClientRect();
              return {checks,posts:moveSpy.length,start,target,click:{x:rect.left+screen.x*rect.width/canvas.width,y:rect.top+screen.y*rect.height/canvas.height}};
            }''', {'seed': snapshot(), 'manifest': json.loads((ROOT/'tools/map-registered-regions.json').read_text())})
            report.update(result)
            page.locator('#world').scroll_into_view_if_needed()
            # A snapshot refresh can clear a previous manual selection.
            # Re-select the current party using the normal game shortcut.
            page.locator('#world').focus()
            page.keyboard.press('Backquote')
            assert page.evaluate("memberSelectionUI.snapshot().mode==='all'")
            click = page.evaluate('''target=>{const p=worldPreview.screen(target),c=document.getElementById('world'),r=c.getBoundingClientRect();return {x:r.left+p.x*r.width/c.width,y:r.top+p.y*r.height/c.height}}''', result['target'])
            assert page.evaluate("p=>document.elementFromPoint(p.x,p.y)?.id==='world'", click)
            before = page.locator('#field-log li.status').count()
            page.mouse.click(click['x'], click['y'])
            page.wait_for_function("n=>document.querySelectorAll('#field-log li.status').length>n", arg=before,timeout=3000)
            observed = page.evaluate("""()=>({
                hit:document.getElementById('hover').textContent,
                status:document.getElementById('status').textContent,
                selection:memberSelectionUI.snapshot()?.mode,
                posts:moveSpy.length,ready:worldPreview.live.ready
            })""")
            assert observed['status']=='该目标不可通行', observed
            assert page.locator('#field-log li.status').count()>before, observed
            notice = page.locator('#field-log li.status').filter(has_text='该目标不可通行').last
            notice.wait_for(state='visible',timeout=3000)
            assert page.locator('#status').text_content() == notice.inner_text() == '该目标不可通行'
            assert page.evaluate('moveSpy.length') == 1
            report['checks'].append('Actual canvas mouse click rejects blocked cell with visible feedback and zero extra requests')
            page.evaluate('worldPreview.live.close()')
            assert page.evaluate('worldPreview.live.collision.context === null')
            report['checks'].append('Close clears collision identity')
            assert not report['errors'] and not report['forbidden'], report
            report['status'] = 'passed'
            page.evaluate('''const badge=document.createElement('div');badge.textContent='T329 离线合成验证 · 未连接游戏服务器';badge.style='position:fixed;top:0;left:0;z-index:9999;background:#742c16;color:white;padding:12px';document.body.append(badge)''' )
            page.screenshot(path=str(out/'offline.png'))
            browser.close()
    except Exception as error:
        report['status']='failed'; report['failure']=str(error); raise
    finally:
        server.shutdown(); server.server_close()
        (out/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(report, ensure_ascii=False))

if __name__ == '__main__': main()
