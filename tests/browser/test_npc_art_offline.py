"""T267 finite actual-Chrome offline NPC16/17/28/383 pixel acceptance.

Root runs after rebuilding shared assets. Import/help are inert; explicit run
serves only allowlisted static files on random loopback, never a game server.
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
EVIDENCE = ROOT / 'tests/fixtures/t265-npc-art/source-evidence.json'
EVIDENCE_SHA256 = '509fd62aa59e1b03fd395670380e5a90308cb8f6b63cb3664523fc11dd1d0b6f'
RESOURCES = (16, 17, 28, 383)
PROFILE = '1707-npc-original-rgb555-v1'
ATLAS_SHA256 = {
    16: 'b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c',
    17: 'b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c',
    28: 'b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c',
    383: 'ce754eb0d9924dd135d4071b95ff48c1de242f1fc1985916fdd3d8fdfe154ab1',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes():
    paths = static_files() + [SELF, EVIDENCE, ROOT/'docs/tasks/T265-revive-npc-art.md',
        ROOT/'tools/build_npc_assets.py', ROOT/'tools/research_npc_art.py',
        ROOT/'tests/browser/test_hair_avatar_offline.py']
    return {str(p.relative_to(ROOT)): sha(p) for p in paths}


def source_cases():
    """Original INA references and AN bounds, never the exported clip clock.

    T204/T265's ideal 25ms counter model advances an INA step every 50ms,
    then holds the reset step0 for 3000ms. Wall-clock phase is not an oracle.
    """
    if sha(EVIDENCE) != EVIDENCE_SHA256:
        raise ValueError('Frozen T265 source evidence changed')
    evidence = json.loads(EVIDENCE.read_text())
    cases = []
    for resource in RESOURCES:
        key = f'npc:{resource}'
        source = evidence['mappings'][key]
        an = source['names'][0]
        refs = source['references']['0:0']
        frames = [r['parts'][0]['frame'] for r in refs]
        dwell = 150 if resource == 383 else 200
        if frames != [f for f in range(4) for _ in range(dwell//50)]:
            raise ValueError('Unexpected original frame table')
        if source['directions'] != 1 or source['metadata']['loop_delay_flag'] != 5:
            raise ValueError('Unexpected original direction/loop flag')
        active = len(frames)*50
        cycle = active+3000
        # All visible frame transitions, reset/hold edges, and three cycles.
        times = {24, 25, 49, 50, 51, 74, 75, 99, 100, 101}
        for repeat in range(3):
            for edge in (0, dwell, dwell*2, dwell*3, active, cycle):
                times.update(t for d in (-1, 0, 1) if (t := repeat*cycle+edge+d) >= 0)
            times.add(repeat*cycle+active+1500)
        if resource == 383:
            times.update((0,149,150,299,300,449,450,599,600,3599,3600,3749,3750,7200))
        checks = []
        for elapsed in sorted(times):
            phase = elapsed % cycle
            step = phase//50 if phase < active else 0
            checks.append(dict(elapsed=elapsed, source_step=step,
                               source_frame=frames[step], loop_hold=phase >= active))
        cases.append(dict(resource=resource, key=key, source=an,
            name=source['metadata']['name'], frames=source['an_frames'][an],
            cycle_ms=cycle, frame_dwell_ms=dwell, ina_frames=frames,
            placement_offset=[0,-7], checks=checks, profile=PROFILE))
    return cases


PIXELS = """async(spec)=>{
 const result={resource:spec.resource,key:spec.key,status:'running',checks:[],errors:[],
  oracle:'T265 original INA references / AN bounds + ideal 50ms step / 3000ms hold',
  cycle_ms:spec.cycle_ms,frame_dwell_ms:spec.frame_dwell_ms,directions:[0,7]};
 const check=(ok,label)=>{if(!ok)throw Error(label)};
 try{
  const pack=window.NPC_ASSETS[spec.key];
  check(pack&&pack.key===spec.key&&pack.resource===spec.resource,'resource_identity');
  check(pack.source===spec.source&&pack.name===spec.name&&pack.profile===spec.profile,'source_identity');
  check(pack.directions===1&&Object.keys(pack.clips).join()==='0:0','single_direction');
  check(pack.atlas===`npc/${spec.resource}.png`,'independent_atlas_url');
  check(pack.textures.length===4,'four_textures');
  const clip=pack.clips['0:0'];
  check(clip.duration===spec.cycle_ms&&clip.ina_steps===spec.ina_frames.length&&clip.loop_delay_ms===3000,'original_clock_metadata');
  check(clip.steps.length===spec.ina_frames.length+1,'original_step_count');
  for(let i=0;i<spec.ina_frames.length;i++){
   const step=clip.steps[i];
   check(step.ms===50&&step.ina_step===i&&pack.textures[step.texture]?.parts[0]?.frame===spec.ina_frames[i],'original_ina_step');
  }
  const hold=clip.steps.at(-1);
  check(hold.ms===3000&&hold.hold==='loop_pause'&&pack.textures[hold.texture]?.parts[0]?.frame===0,'original_reset_hold');
  const im=new Image();im.src=pack.atlas;
  await Promise.race([im.decode(),new Promise((_,reject)=>setTimeout(()=>reject(Error('atlas_timeout')),12000))]);
  check(im.naturalWidth>0&&im.naturalWidth<2048&&im.naturalHeight<512,'atlas_size');
  const atlas=document.createElement('canvas');atlas.width=im.naturalWidth;atlas.height=im.naturalHeight;
  atlas.getContext('2d').drawImage(im,0,0);
  const pixels=atlas.getContext('2d').getImageData(0,0,atlas.width,atlas.height).data;
  const textures=spec.frames.map((frame,index)=>{
   const found=pack.textures.filter(t=>t.parts.length===1&&t.parts[0].frame===index);
   check(found.length===1,'unique_source_frame');const t=found[0],p=t.parts[0],[x,y,w,h]=frame.bounds;
   check(p.an===spec.source&&p.layer===0&&p.order===0&&p.mirror===false,'original_layer');
   check(t.dx===x&&t.dy===y-7&&t.w===w&&t.h===h,'original_bounds_and_offset');
   check(JSON.stringify(t.anchor)===JSON.stringify([-x,7-y]),'original_anchor');
   check([t.sx,t.sy].every(Number.isInteger)&&t.sx>=0&&t.sy>=0&&t.sx+w<=atlas.width&&t.sy+h<=atlas.height,'atlas_crop');
   return t;
  });
  const canvas=document.createElement('canvas');canvas.width=320;canvas.height=240;
  const ctx=canvas.getContext('2d',{willReadFrequently:true});
  const ui=Object.create(window.GameplayUI.prototype);
  // Production method and normal merged asset namespace; no test renderer.
  Object.assign(ui,{actorAssets:{...window.GAMEPLAY_ASSETS,...window.NPC_ASSETS},
   images:{[spec.key]:im},ctx,v:{camera:{x:0,y:0}},attacks:new Map()});
  check(ui.actorResourceKey(spec.resource,5)===spec.key,'npc_namespace');
  const section=document.createElement('section');section.id=`t267-offline-${spec.resource}`;
  section.style='background:#14272c;color:white;padding:16px;width:960px';
  const label=document.createElement('h2');
  label.textContent=`T267 OFFLINE / SYNTHETIC — ${spec.key} ${spec.name} — NO LIVE SERVER`;
  label.style='background:#8b2635;padding:8px;font:18px monospace';section.append(label);
  const detail=document.createElement('p');detail.textContent=`离线合成 / 原帧 0–3 / 上排方向0，下排方向7 / ${spec.frame_dwell_ms}ms 每帧，${spec.cycle_ms}ms 周期`;
  section.append(detail);
  const contact=document.createElement('canvas');contact.width=960;contact.height=480;
  contact.style='image-rendering:pixelated';section.append(contact);document.body.append(section);
  const contactCtx=contact.getContext('2d');contactCtx.fillStyle='white';contactCtx.font='14px monospace';
  for(const sample of spec.checks)for(const direction of [0,7]){
   const fractional=direction===7;
   ui.v.camera=fractional?{x:13.25,y:19.25}:{x:0,y:0};
   const pos=fractional?{x:150.45,y:175.45}:{x:150,y:175};
   // Expected base coordinates are fixed independently of exported dx/dy.
   const base=fractional?[137,156]:[150,175];
   ctx.clearRect(0,0,320,240);
   check(ui.sprite(spec.resource,{pos,elapsed:sample.elapsed,direction},0,`5:${spec.resource}`,5),'sprite_draw');
   const actual=ctx.getImageData(0,0,320,240).data,expected=new Uint8ClampedArray(actual.length);
   const t=textures[sample.source_frame],[x,y,w,h]=spec.frames[sample.source_frame].bounds;
   for(let row=0;row<h;row++){
    const start=((t.sy+row)*atlas.width+t.sx)*4;
    expected.set(pixels.subarray(start,start+w*4),((base[1]+y-7+row)*320+base[0]+x)*4);
   }
   let different=0,opaque=0;
   for(let i=0;i<actual.length;i++){if(actual[i]!==expected[i])different++;if(i%4===3&&actual[i])opaque++;}
   const measured={...sample,direction,placement:fractional?'fractional_camera':'integer',different_bytes:different,opaque_pixels:opaque};
   result.checks.push(measured);
   check(different===0,`pixels_at_${sample.elapsed}_direction_${direction}`);
   check(opaque===spec.frames[sample.source_frame].opaque_pixels,'original_opaque_count');
   if(sample.elapsed===sample.source_frame*spec.frame_dwell_ms){
    const column=sample.source_frame,row=direction===7?1:0;
    contactCtx.drawImage(canvas,30,0,240,240,column*240,row*240,240,240);
    contactCtx.fillText(`frame ${column} / dir ${direction}`,column*240+12,row*240+225);
   }
  }
  Object.assign(result,{status:'passed',atlas:pack.atlas,atlas_dimensions:[atlas.width,atlas.height],
   profile:pack.profile,source:pack.source,check_count:result.checks.length,
   empty_pet_confirm_disabled:document.getElementById('pet-summon-confirm').disabled});
 }catch(error){result.status='failed';result.errors.push(error.message)}
 return result;
}"""


def run(output):
    output = (ROOT/Path(output)).resolve()
    if output.parent != ROOT/'var' or output.exists() or not output.name.startswith('t267-npc-browser-'):
        raise ValueError('Expected fresh var/t267-npc-browser-* output')
    output.mkdir()
    report = dict(tool='T267',status='running',actual_game_server=False,synthetic=True,
        actual_browser=False,started_utc=datetime.now(timezone.utc).isoformat(),
        resources=[],screenshots=[],blocked=[],page_errors=[],console_errors=[],websockets=[],
        response_errors=[],static_requests=[],budget_exceeded=False,
        cleanup=dict(browser_closed=False,server_closed=False),
        limitations=[
            'Offline synthetic entities do not prove live NPC presence or service authorization.',
            'Timing/anchors use frozen T265 original evidence; pixel colors compare to exported RGB555 atlases.',
            'No Windows runtime/display-mode, initial phase, wall-clock catch-up or tick-wrap acceptance.',
            'Browser request isolation is not an operating-system network audit.'])
    server = thread = browser = pw = None
    stage = 'preflight'
    started = time.monotonic()
    request_count = 0
    web = (ROOT/'web').resolve()
    try:
        report['source_sha256_start'] = source_hashes()
        cases = source_cases()
        allowed = {'/'+str(p.relative_to(web)) for p in static_files()} | {'/'}
        report['static_whitelist_sha256'] = hashlib.sha256('\n'.join(sorted(allowed)).encode()).hexdigest()
        report['oracle_fixture_sha256'] = sha(EVIDENCE)
        report['atlas_sha256'] = {}
        for resource in RESOURCES:
            path = web/f'npc/{resource}.png'
            report['atlas_sha256'][str(resource)] = sha(path)
            if sha(path) != ATLAS_SHA256[resource]:
                raise ValueError('Unexpected atlas fingerprint')

        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                target = Path(self.translate_path(self.path)).resolve()
                if (request_kind('GET',origin+self.path,origin,allowed) != 'static'
                        or not target.is_relative_to(web)):
                    report['blocked'].append({'method':'GET','url_kind':'server_non_static'})
                    self.send_error(403)
                    return
                super().do_GET()

            def do_POST(self):
                report['blocked'].append({'method':self.command,'url_kind':'server_non_static'})
                self.send_error(403)

            do_HEAD = do_PUT = do_DELETE = do_OPTIONS = do_PATCH = do_POST

        stage = 'static_server'
        server = http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(web)))
        if server.server_port == 18800:
            raise ValueError('Gateway port forbidden')
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        stage = 'launch_chrome'
        browser = pw.chromium.launch(executable_path=CHROME,headless=True,
            args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        report.update(actual_browser=True,browser_version=browser.version)
        context = browser.new_context(viewport={'width':1280,'height':900},service_workers='block')

        def route(r):
            nonlocal request_count
            request_count += 1
            if request_count > MAX_REQUESTS or time.monotonic()-started > MAX_SECONDS:
                report['budget_exceeded'] = True
            if not report['budget_exceeded'] and request_kind(r.request.method,r.request.url,origin,allowed) == 'static':
                report['static_requests'].append(urlsplit(r.request.url).path)
                r.continue_()
            else:
                report['blocked'].append({'method':r.request.method,'url_kind':'non_static_or_budget'})
                r.abort()

        def block_ws(ws):
            report['websockets'].append('blocked')
            ws.close()

        context.route('**/*',route)
        context.route_web_socket('**/*',block_ws)
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror',lambda e:report['page_errors'].append(type(e).__name__))
        page.on('console',lambda m:report['console_errors'].append('error') if m.type=='error' else None)
        page.on('response',lambda r:report['response_errors'].append(r.status) if r.status>=400 else None)
        stage = 'normal_index'
        page.goto(origin+'/index.html',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.GameplayUI && !!window.NPC_ASSETS')
        page.evaluate('worldPreview.setPaused(true)')
        for case in cases:
            stage = f'render_npc_{case["resource"]}'
            result = page.evaluate(PIXELS,case)
            report['resources'].append(result)
            if result['status'] != 'passed':
                raise AssertionError('Resource pixel checks failed')
            assert result['empty_pet_confirm_disabled']
            assert result['check_count'] == len(case['checks'])*2
            name = f'npc-{case["resource"]}-offline-synthetic.png'
            page.locator(f'#t267-offline-{case["resource"]}').screenshot(path=str(output/name))
            report['screenshots'].append(name)
            assert (output/name).stat().st_size <= MAX_SCREENSHOT_BYTES
        stage = 'final_checks'
        assert len(report['resources']) == len(RESOURCES)
        assert all('/'+r['atlas'] in report['static_requests'] for r in report['resources'])
        assert not any(report[k] for k in ('blocked','page_errors','console_errors','websockets','response_errors'))
        assert not report['budget_exceeded'] and time.monotonic()-started <= MAX_SECONDS
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed',failed_stage=stage,error_type=type(error).__name__,
            error_frames=[dict(file=Path(f.filename).name,line=f.lineno) for f in traceback.extract_tb(error.__traceback__)])
    finally:
        if browser:
            try:
                browser.close()
                report['cleanup']['browser_closed'] = not browser.is_connected()
            except Exception:
                report.update(status='failed',failed_stage='browser_cleanup')
        if pw:
            try:
                pw.stop()
            except Exception:
                report.update(status='failed',failed_stage='playwright_cleanup')
        if server:
            if thread and thread.is_alive():
                server.shutdown()
            server.server_close()
            if thread:
                thread.join(timeout=5)
        report['cleanup']['server_closed'] = thread is None or not thread.is_alive()
        try:
            report['source_sha256_end'] = source_hashes()
        except Exception:
            report['source_sha256_end'] = None
        report['source_hashes_stable'] = (report.get('source_sha256_start') is not None
            and report['source_sha256_start'] == report['source_sha256_end'])
        if not report['source_hashes_stable']:
            report.update(status='failed',failed_stage='source_stability')
        if not report['cleanup']['server_closed']:
            report.update(status='failed',failed_stage='server_cleanup')
        report['screenshot_sha256'] = {name:sha(output/name) for name in report['screenshots']}
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        encoded = json.dumps(report,ensure_ascii=False,indent=2)+'\n'
        if len(encoded.encode()) > MAX_REPORT_BYTES:
            raise ValueError('Report budget exceeded')
        (output/'report.json').write_text(encoded)
    print(json.dumps({k:report.get(k) for k in ('status','failed_stage','error_type','source_hashes_stable','cleanup')}))
    return 0 if report['status'] == 'passed' else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args = parser.parse_args(argv)
    return run(args.output)


if __name__ == '__main__':
    raise SystemExit(main())
