"""T556 finite offline/synthetic NPC84/90 Chrome acceptance, executed by root.

Import and --help are inert. Only --output enables a bounded loopback static
server and Chrome; this tool has no game server or live-operation mode.
"""
import argparse
from datetime import datetime, timezone
import functools
import hashlib
import http.server
import json
from pathlib import Path
import threading
import time
import traceback
from urllib.parse import urlsplit

from test_hair_avatar_offline import (
    ROOT, CHROME, static_files, request_kind, MAX_REQUESTS, MAX_SECONDS,
    MAX_REPORT_BYTES, MAX_SCREENSHOT_BYTES,
)

SELF = Path(__file__).resolve()
EVIDENCE = ROOT/'docs/evidence/t555-service-npc-source.json'
EVIDENCE_SHA256 = '5fa3da6053e7f0d4a17b497c9288d1305c2834cf38451a8a5ff6679918e7be6b'
RESOURCES = (84, 90)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes():
    paths = [SELF, EVIDENCE, ROOT/'tests/browser/test_hair_avatar_offline.py',
             ROOT/'tests/unit/test_service_npc_browser_driver.py',
             ROOT/'docs/tasks/T556-service-npc-browser.md',
             ROOT/'docs/tasks/T555-service-npc-appearance.md',
             ROOT/'tools/build_npc_assets.py', *static_files()]
    return {str(path.relative_to(ROOT)): sha(path) for path in paths}


def fresh_output(value):
    output = (ROOT/Path(value)).resolve()
    if output.parent != ROOT/'var' or not output.name.startswith('t556-service-npc-browser-') or output.exists():
        raise ValueError('Expected fresh var/t556-service-npc-browser-* output')
    return output


def source_cases():
    """Reuse frozen T555 evidence; no resource decoding or exported clip clock."""
    if sha(EVIDENCE) != EVIDENCE_SHA256:
        raise ValueError('Frozen T555 source evidence changed')
    evidence = json.loads(EVIDENCE.read_text())
    cases = []
    for resource in RESOURCES:
        key = f'npc:{resource}'
        source = evidence['mappings'][key]
        refs = source['references']['0:0']
        an = 'np004' if resource == 84 else 'np044'
        frames = [ref['parts'][0]['frame'] for ref in refs]
        expected = ([frame for frame in range(4) for _ in range(4)] if resource == 84
                    else [0, 0]+[frame for frame in range(1, 8) for _ in range(3)])
        if frames != expected or source['ina']['directions'] != 1 or source['metadata']['loop_delay_flag'] != 5:
            raise ValueError('Unexpected original INA clock')
        if any(ref['parts'] != [dict(layer=0, order=0, frame=frame, mirror=False, an=an)]
               for ref, frame in zip(refs, frames)):
            raise ValueError('Unexpected original INA layer')
        active, cycle = len(frames)*50, len(frames)*50+3000
        # Every INA edge, including visually repeated frames, reset, hold and
        # wrap; deterministic elapsed values are not real wall-clock evidence.
        times = {24, 25, 49, 50, 51, 74, 75}
        for repeat in range(3):
            for edge in (*range(0, active+1, 50), cycle):
                times.update(repeat*cycle+edge+delta for delta in (-1, 0, 1)
                             if repeat*cycle+edge+delta >= 0)
            times.add(repeat*cycle+active+1500)
        checks = []
        for elapsed in sorted(times):
            phase = elapsed % cycle
            step = phase//50 if phase < active else 0
            checks.append(dict(elapsed=elapsed, source_step=step,
                               source_frame=frames[step], loop_hold=phase >= active))
        cases.append(dict(resource=resource, key=key, source=an,
                          name=source['metadata']['name'], frames=source['an_frames'],
                          ina_frames=frames, cycle_ms=cycle, checks=checks,
                          atlas_sha256=evidence['output_files'][f'npc/{resource}.png']['sha256']))
    return cases


PIXELS = """async(spec)=>{
 const check=(ok,label)=>{if(!ok)throw Error(label)};
 const digest=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
   b=>b.toString(16).padStart(2,'0')).join('');
 const result={resource:spec.resource,status:'running',checks:[],frames:[],errors:[],
   cycle_ms:spec.cycle_ms,ina_steps:spec.ina_frames.length,synthetic:true};
 try{
  const pack=window.NPC_ASSETS[spec.key];
  check(pack?.key===spec.key&&pack.resource===spec.resource,'resource_identity');
  check(pack.source===spec.source&&pack.name===spec.name&&pack.profile==='1707-npc-original-rgb555-v1','source_identity');
  check(pack.directions===1&&Object.keys(pack.clips).join()==='0:0','single_direction');
  check(pack.atlas===`npc/${spec.resource}.png`&&pack.textures.length===spec.frames.length,'atlas_and_frame_count');
  const clip=pack.clips['0:0'];
  check(clip.duration===spec.cycle_ms&&clip.ina_steps===spec.ina_frames.length&&clip.loop_delay_ms===3000,'clock_metadata');
  check(clip.steps.length===spec.ina_frames.length+1,'step_count');
  for(let i=0;i<spec.ina_frames.length;i++){
   const s=clip.steps[i];check(s.ms===50&&s.ina_step===i&&pack.textures[s.texture]?.parts[0]?.frame===spec.ina_frames[i],'ina_step_'+i);
  }
  const hold=clip.steps.at(-1);
  check(hold.ms===3000&&hold.hold==='loop_pause'&&pack.textures[hold.texture]?.parts[0]?.frame===0,'reset_hold');
  const im=new Image();im.src=pack.atlas;
  await Promise.race([im.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('atlas_timeout')),12000))]);
  check(im.naturalWidth>0&&im.naturalWidth<=2048&&im.naturalHeight>0&&im.naturalHeight<512,'atlas_size');
  const atlas=document.createElement('canvas');atlas.width=im.naturalWidth;atlas.height=im.naturalHeight;
  const ac=atlas.getContext('2d',{willReadFrequently:true});ac.drawImage(im,0,0);
  const textures=[];
  for(const [index,frame] of spec.frames.entries()){
   const found=pack.textures.filter(t=>t.parts.length===1&&t.parts[0].frame===index);
   check(frame.index===index&&found.length===1,'unique_source_frame');
   const t=found[0],p=t.parts[0],[x,y,w,h]=frame.bounds;
   check(p.an===spec.source&&p.layer===0&&p.order===0&&p.mirror===false,'original_layer');
   check(t.dx===x&&t.dy===y-7&&t.w===w&&t.h===h&&JSON.stringify(t.anchor)===JSON.stringify([-x,7-y]),'original_anchor');
   check([t.sx,t.sy].every(Number.isInteger)&&t.sx>=0&&t.sy>=0&&t.sx+w<=atlas.width&&t.sy+h<=atlas.height,'atlas_crop');
   const rgba=ac.getImageData(t.sx,t.sy,w,h).data,hash=await digest(rgba);
   check(hash===frame.rgba_sha256,'original_rgba_'+index);
   textures.push({t,rgba});result.frames.push({index,rgba_sha256:hash,bounds:frame.bounds,anchor:t.anchor});
  }
  const canvas=document.createElement('canvas');canvas.width=320;canvas.height=240;
  const ctx=canvas.getContext('2d',{willReadFrequently:true}),ui=Object.create(window.GameplayUI.prototype);
  Object.assign(ui,{actorAssets:{...window.GAMEPLAY_ASSETS,...window.NPC_ASSETS},images:{[spec.key]:im},
    ctx,v:{camera:{x:0,y:0}},attacks:new Map()});
  check(ui.actorResourceKey(spec.resource,5)===spec.key,'normal_npc_namespace');
  const section=document.createElement('section');section.id=`t556-offline-${spec.resource}`;
  section.style='background:#14272c;color:white;padding:16px;width:960px';
  const label=document.createElement('h2');label.textContent=`T556 OFFLINE / SYNTHETIC — ${spec.key} ${spec.name} — NO LIVE SERVER`;
  label.style='background:#8b2635;padding:8px;font:18px monospace';section.append(label);
  const note=document.createElement('p');note.textContent=`Original frames 0–${spec.frames.length-1}; each group: direction 0 / 7; ${spec.ina_frames.length} INA steps + 3000ms hold = ${spec.cycle_ms}ms`;
  section.append(note);
  const contact=document.createElement('canvas');contact.width=960;contact.height=Math.ceil(spec.frames.length/4)*480;
  section.append(contact);document.body.append(section);
  const cc=contact.getContext('2d');cc.fillStyle='white';cc.font='14px monospace';
  const drawn=new Set();
  for(const sample of spec.checks)for(const direction of [0,7]){
   const fractional=direction===7;
   ui.v.camera=fractional?{x:13.25,y:19.25}:{x:0,y:0};
   const pos=fractional?{x:150.45,y:175.45}:{x:150,y:175},base=fractional?[137,156]:[150,175];
   ctx.clearRect(0,0,320,240);
   check(ui.sprite(spec.resource,{pos,elapsed:sample.elapsed,direction},0,`5:${spec.resource}`,5),'production_sprite');
   const actual=ctx.getImageData(0,0,320,240).data,expected=new Uint8ClampedArray(actual.length);
   const {rgba}=textures[sample.source_frame],[x,y,w,h]=spec.frames[sample.source_frame].bounds;
   for(let row=0;row<h;row++)expected.set(rgba.subarray(row*w*4,(row+1)*w*4),((base[1]+y-7+row)*320+base[0]+x)*4);
   let different=0,opaque=0;
   for(let i=0;i<actual.length;i++){if(actual[i]!==expected[i])different++;if(i%4===3&&actual[i])opaque++;}
   result.checks.push({...sample,direction,placement:fractional?'fractional_camera':'integer',different_bytes:different,opaque_pixels:opaque});
   check(different===0,`pixels_${sample.elapsed}_dir_${direction}`);
   check(opaque===spec.frames[sample.source_frame].opaque_pixels,'original_opaque_count');
   const tile=`${sample.source_frame}:${direction}`;
   if(!drawn.has(tile)){
    drawn.add(tile);const col=sample.source_frame%4,row=Math.floor(sample.source_frame/4)*2+(fractional?1:0);
    cc.drawImage(canvas,30,0,240,240,col*240,row*240,240,240);
    cc.fillText(`frame ${sample.source_frame} / dir ${direction}`,col*240+12,row*240+225);
   }
  }
  check(drawn.size===spec.frames.length*2,'all_frames_in_screenshot');
  Object.assign(result,{status:'passed',check_count:result.checks.length,screenshot_tiles:drawn.size,
    atlas:pack.atlas,atlas_dimensions:[atlas.width,atlas.height]});
 }catch(error){result.status='failed';result.errors.push({name:error.name,message:error.message,stack:error.stack})}
 return result;
}"""


def failure(report, stage, error):
    report['status'] = 'failed'
    report['failures'].append(dict(stage=stage, error_type=type(error).__name__, message=str(error),
        frames=[dict(file=Path(f.filename).name, line=f.lineno) for f in traceback.extract_tb(error.__traceback__)]))


def run(output):
    output = fresh_output(output)
    output.mkdir(parents=True)
    report = dict(tool='T556', status='running', synthetic=True, actual_game_server=False,
        actual_browser=False, started_utc=datetime.now(timezone.utc).isoformat(), resources=[],
        screenshots=[], failures=[], blocked=[], websockets=[], page_errors=[], console_errors=[],
        response_errors=[], static_requests=[], cleanup={}, budget_exceeded=False,
        limitations=['Offline synthetic entities do not prove live presence, movement, service authorization or recovery.',
                     'T555 frozen original frame RGBA hashes and INA references; no new resource decode or Windows comparison.',
                     'Injected elapsed times prove selection boundaries, not initial phase, real wall-clock catch-up or tick wrap.',
                     'Browser request isolation is not an operating-system network audit.'])
    server = thread = browser = pw = None
    stage, started, requests = 'preflight', time.monotonic(), 0
    web = (ROOT/'web').resolve()
    try:
        report['source_sha256_start'] = source_hashes()
        cases = source_cases()
        allowed = {'/'+str(p.relative_to(web)) for p in static_files()} | {'/'}
        report['static_whitelist_sha256'] = hashlib.sha256('\n'.join(sorted(allowed)).encode()).hexdigest()
        report['atlas_sha256'] = {}
        for case in cases:
            actual = sha(web/f'npc/{case["resource"]}.png')
            report['atlas_sha256'][str(case['resource'])] = actual
            if actual != case['atlas_sha256']:
                raise ValueError(f'Unexpected NPC{case["resource"]} atlas fingerprint')

        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                target = Path(self.translate_path(self.path)).resolve()
                if request_kind('GET', origin+self.path, origin, allowed) == 'static' and target.is_relative_to(web):
                    super().do_GET()
                else:
                    self.do_POST()

            def do_POST(self):
                report['blocked'].append(dict(method=self.command, kind='server_non_static'))
                self.send_error(403)

            do_HEAD = do_PUT = do_DELETE = do_OPTIONS = do_PATCH = do_POST

        stage = 'static_server'
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(web)))
        if server.server_port == 18800:
            raise ValueError('Gateway port forbidden')
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        stage = 'playwright_start'
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        stage = 'launch_chrome'
        browser = pw.chromium.launch(executable_path=CHROME, headless=True,
            args=['--disable-background-networking', '--disable-component-update', '--no-first-run'])
        report.update(actual_browser=True, browser_version=browser.version)
        context = browser.new_context(viewport={'width':1280, 'height':1100}, service_workers='block')

        def route(r):
            nonlocal requests
            requests += 1
            report['budget_exceeded'] = (report['budget_exceeded'] or requests > MAX_REQUESTS
                                         or time.monotonic()-started > MAX_SECONDS)
            if not report['budget_exceeded'] and request_kind(r.request.method, r.request.url, origin, allowed) == 'static':
                report['static_requests'].append(urlsplit(r.request.url).path)
                r.continue_()
            else:
                report['blocked'].append(dict(method=r.request.method, kind='non_static_or_budget'))
                r.abort()

        def block_ws(ws):
            report['websockets'].append('blocked')
            ws.close()

        context.route('**/*', route)
        context.route_web_socket('**/*', block_ws)
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror', lambda e: report['page_errors'].append(str(e)))
        page.on('console', lambda m: report['console_errors'].append(m.text) if m.type == 'error' else None)
        page.on('response', lambda r: report['response_errors'].append(r.status) if r.status >= 400 else None)
        stage = 'normal_index'
        page.goto(origin+'/index.html', wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.GameplayUI && !!window.NPC_ASSETS')
        page.evaluate('worldPreview.setPaused(true)')
        for case in cases:
            stage = f'render_npc_{case["resource"]}'
            result = page.evaluate(PIXELS, case)
            report['resources'].append(result)
            if result['status'] != 'passed':
                raise AssertionError(f'NPC{case["resource"]} pixel failure; original errors retained in resources')
            if result['check_count'] != len(case['checks'])*2:
                raise AssertionError('Incomplete render samples')
            name = f'npc-{case["resource"]}-offline-synthetic.png'
            page.locator(f'#t556-offline-{case["resource"]}').screenshot(path=str(output/name))
            report['screenshots'].append(name)
            if (output/name).stat().st_size > MAX_SCREENSHOT_BYTES:
                raise ValueError('Screenshot budget exceeded')
        stage = 'final_checks'
        if (any(report[k] for k in ('blocked', 'websockets', 'page_errors', 'console_errors', 'response_errors'))
                or report['budget_exceeded'] or time.monotonic()-started > MAX_SECONDS
                or not all('/'+r['atlas'] in report['static_requests'] for r in report['resources'])):
            raise AssertionError('Isolation, browser or elapsed budget check failed')
        report['status'] = 'passed'
    except BaseException as error:
        failure(report, stage, error)
    finally:
        for name, resource, close in [('browser', browser, lambda: browser.close()),
                                      ('playwright', pw, lambda: pw.stop())]:
            try:
                if resource:
                    close()
                report['cleanup'][name] = 'closed' if resource else 'not_started'
                if name == 'browser' and browser and browser.is_connected():
                    raise RuntimeError('Browser remains connected')
            except BaseException as error:
                report['cleanup'][name] = 'failed'
                failure(report, name+'_cleanup', error)
        try:
            if server:
                if thread and thread.is_alive():
                    server.shutdown()
                server.server_close()
                if thread:
                    thread.join(timeout=5)
                if thread and thread.is_alive():
                    raise RuntimeError('Static server thread remains alive')
            report['cleanup']['server'] = 'closed' if server else 'not_started'
        except BaseException as error:
            report['cleanup']['server'] = 'failed'
            failure(report, 'server_cleanup', error)
        try:
            report['source_sha256_end'] = source_hashes()
            report['source_hashes_stable'] = report.get('source_sha256_start') == report['source_sha256_end']
            if not report['source_hashes_stable']:
                raise ValueError('Source hashes changed or initial hashes unavailable')
        except BaseException as error:
            report['source_hashes_stable'] = False
            failure(report, 'source_stability', error)
        report['screenshot_sha256'] = {name:sha(output/name) for name in report['screenshots']}
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        encoded = json.dumps(report, ensure_ascii=False, indent=2)+'\n'
        if len(encoded.encode()) > MAX_REPORT_BYTES:
            raise ValueError('Report budget exceeded')
        (output/'report.json').write_text(encoded)
    print(json.dumps({key:report[key] for key in ('status', 'failures', 'source_hashes_stable', 'cleanup')}))
    return 0 if report['status'] == 'passed' else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    try:
        output = fresh_output(args.output)
    except ValueError as error:
        parser.error(str(error))
    return run(output)


if __name__ == '__main__':
    raise SystemExit(main())
