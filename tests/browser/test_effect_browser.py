"""Offline real-browser pixels versus the independently checked Python RGB565 reference."""
import asyncio
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_effect import reference_frame, rgb565_to_rgb8

OUT = ROOT / 'var/effect-browser'
OUT.mkdir(parents=True, exist_ok=True)
pixels = json.loads((ROOT / 'var/effect-build/es017/pixels.json').read_text())
expected = {f'{background}:{index}': hashlib.sha256(reference_frame(frame, background).convert('RGBA').tobytes()).hexdigest()
            for background in (0x4208, 0xffff) for index, frame in enumerate(pixels['frames'])}


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT / 'web')))
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'), headless=True)
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.wait_for_function('!!window.EffectRenderer && !!window.LRMM_EFFECTS')
        backgrounds = {str(value): rgb565_to_rgb8(value) for value in (0x4208, 0xffff)}
        observed = page.evaluate('''async backgrounds=>{
          let time=0;const renderer=new EffectRenderer(LRMM_EFFECTS,()=>time),canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
          renderer.active(true);renderer.select(17);const result={};
          for(const [background,rgb] of Object.entries(backgrounds))for(let index=0;index<20;index++){
            time=index*100;const frame=renderer.frame();canvas.width=frame.width;canvas.height=frame.height;
            ctx.fillStyle=`rgb(${rgb.join(',')})`;ctx.fillRect(0,0,canvas.width,canvas.height);
            renderer.draw(ctx,{x:-frame.x,y:-frame.y-85},{x:0,y:0},0);
            const bytes=ctx.getImageData(0,0,canvas.width,canvas.height).data;
            const digest=await crypto.subtle.digest('SHA-256',bytes);
            result[`${background}:${index}`]=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');
          }
          return result;
        }''', backgrounds)
        assert observed == expected, [(key, observed.get(key), value) for key, value in expected.items() if observed.get(key) != value]
        assert not errors, errors
        report = {'actual_game_server': False, 'real_browser': True, 'status': 'passed',
                  'frames': 20, 'backgrounds565': [0x4208, 0xffff], 'pixel_hashes': observed,
                  'matches_python_rgb565_reference': True, 'js_errors': errors,
                  'source_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                                    for name in ['web/effects.js', 'tools/effect.py', 'tools/build_effect.py']},
                  'limits': ['reference comparison, not an original-client screenshot', 'es017 only; RGB555 mode unverified']}
        (OUT / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps({'status': 'passed', 'pixel_comparisons': len(observed), 'js_errors': errors}))
        browser.close()
finally:
    server.shutdown()
    server.server_close()
