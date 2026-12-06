"""Avatar render checks. Default is offline; --live logs in and faults owned session."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import functools
import http.server
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--live', action='store_true')
args = parser.parse_args()
OUT = ROOT / 'var' / ('avatar-live' if args.live else 'avatar-browser')
OUT.mkdir(parents=True, exist_ok=True)
CHROME = os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
server = None
if not args.live:
    class StaticHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(StaticHandler, directory=str(ROOT / 'web')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 1100})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    report = {'actual_server': args.live, 'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'source_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                                for name in ['web/avatar.js', 'web/world-player.js', 'tools/build_supported_avatars.py', 'tools/build_avatar.py']}}
    page.goto('http://127.0.0.1:18800/' if args.live else f'http://127.0.0.1:{server.server_port}/')
    page.wait_for_function('!!window.worldPreview && !!window.liveAvatar')
    if args.live:
        page.locator('#live-connect').click()
        page.wait_for_function('worldPreview.live.ready && !!liveAvatar.current', timeout=40000)
        before = page.evaluate('worldPreview.live.get("/api/state")')
        selected = page.evaluate('({key:liveAvatar.current.key,equipment:liveAvatar.current.equipment,anchor:liveAvatar.current.anchor,width:liveAvatar.current.tile_width,color:liveAvatar.current.color,effect:liveEffects.current?.pack.profile})')
        assert selected['color'] == before['world']['player']['color']
        assert selected['effect'] == 'es017-rgb565-v1'
        assert selected['equipment']['weapon']['item'] == before['world']['inventory']['equipment']['1']['item']
        assert selected['equipment']['armor']['item'] == before['world']['inventory']['equipment']['3']['item']
        page.locator('#world').screenshot(path=str(OUT / 'actual-outfit.png'))
        page.locator('#live-fault').click()
        page.wait_for_function('(epoch)=>worldPreview.live.ready && worldPreview.live.epoch>epoch && !!liveAvatar.current', arg=before['epoch'], timeout=40000)
        after = page.evaluate('worldPreview.live.get("/api/state")')
        assert after['world']['player']['cell'] == before['world']['player']['cell']
        for kind in ('pocket', 'equipment'):
            def norm(state):
                return sorted((int(slot), item['item'], item['count']) for slot, item in state['world']['inventory'][kind].items())
            assert norm(before) == norm(after)
        report.update(selected=selected, real_player_type=before['world']['player']['type'],
                      appearance_effect_id=before['world']['player']['appearance'],
                      map=after['world']['map'], cell=after['world']['player']['cell'],
                      recovery_epochs=[before['epoch'], after['epoch']], inventory_unchanged=True)
        page.locator('#live-disconnect').click()
        page.wait_for_function('!worldPreview.liveMode')
        report['ended_offline'] = True
    else:
        report['renders'] = page.evaluate('''async()=>{
          const avatar=liveAvatar;
          await avatar.select({player:{type:0,color:8569},inventory:{equipment:{1:{item:9315},3:{item:9001}}}});
          const canvas=document.createElement('canvas');canvas.width=164*8;canvas.height=160*9;document.body.append(canvas);
          const ctx=canvas.getContext('2d');let count=0;
          for(const clip of avatar.current.clips){
            const x=clip.direction*164,y=clip.action*160;
            avatar.draw(ctx,{pos:{x:x+82,y:y+120},direction:clip.direction,elapsed:clip.duration_ms/2},{x:0,y:0},clip.action);
            const data=ctx.getImageData(x,y,164,160).data;if(!data.some((v,i)=>i%4===3&&v>0))throw Error('Empty rendered clip');count++;
          }
          canvas.id='avatar-contact';return {count,key:avatar.current.key,width:avatar.current.tile_width,anchor:avatar.current.anchor};
        }''')
        assert report['renders']['count'] == 72
        page.locator('#avatar-contact').screenshot(path=str(OUT / 'all-directions.png'))
    assert not errors, errors
    report.update(status='passed', js_errors=errors,
                  limits=['hair layer4 tint mapped to RGB565; untinted layers retain legacy RGB555; native full-display fidelity not accepted', 'effect reference verified separately; mounts and attack timing not accepted',
                          'no new original-client screenshot comparison'])
    (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False))
    browser.close()
if server:
    server.shutdown()
    server.server_close()
