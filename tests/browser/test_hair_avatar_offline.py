"""T198 finite actual-Chrome offline avatar acceptance; import is inert.

Root runs only after T197 rebuild. Serves normal index on random loopback,
blocks every API/external/WS request, and never touches gateway port 18800.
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
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
SELF = 'tests/browser/test_hair_avatar_offline.py'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
PROFILE = 'hair-layer4-v2'
CASES = ('0:9315:9001:8569', '0:9315:9001:65535', '0:0:0:8569')
# Frozen legacy sentinel PNG, independently retained by T197's asset checks.
SENTINEL_ATLAS_SHA256 = '14838db062b07d5d976ca5959b66173e7081a4fb83cb53c40dbf5f66801b9cc2'
MAX_REQUESTS = 512
MAX_FILES = 1024
# Local tree includes 22 route maps and 40 on-demand appearances.
MAX_STATIC_BYTES = 800 * 1024 * 1024
MAX_REPORT_BYTES = 2 * 1024 * 1024
MAX_SCREENSHOT_BYTES = 16 * 1024 * 1024
MAX_SECONDS = 180


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def static_files():
    web = (ROOT / 'web').resolve()
    files = [p for p in sorted(web.rglob('*')) if p.is_file() and p.resolve().is_relative_to(web)]
    if len(files) > MAX_FILES or sum(p.stat().st_size for p in files) > MAX_STATIC_BYTES:
        raise ValueError('Static input budget exceeded')
    return files


def hashes():
    sources = [SELF, 'tests/unit/test_hair_avatar_browser_harness.py',
               'tools/build_avatar.py', 'tools/build_supported_avatars.py']
    return {str(p.relative_to(ROOT)): sha(p) for p in [*(ROOT/s for s in sources), *static_files()]}


def fresh_output(value):
    out = (ROOT / value).resolve()
    if out.parent != ROOT/'var' or not out.name.startswith('t198-hair-avatar-browser-') or out.exists():
        raise ValueError('Fresh dedicated output required')
    return out


def request_kind(method, url, origin, allowed):
    """Only canonical self-origin allowlisted static GETs can continue."""
    try:
        owned, parsed = urlsplit(origin), urlsplit(url)
        if (owned.scheme != 'http' or owned.hostname != '127.0.0.1' or owned.port in (None, 18800)
                or owned.username or owned.password or owned.path or owned.query or owned.fragment):
            return 'blocked'
        if (parsed.scheme, parsed.netloc) != (owned.scheme, owned.netloc) or parsed.query or parsed.fragment:
            return 'blocked'
        path = parsed.path
        if unquote(path) != path or '..' in path.split('/') or '\\' in path or '//' in path:
            return 'blocked'
        if method == 'GET' and path in allowed and not path.startswith('/api'):
            return 'static'
    except ValueError:
        pass
    return 'blocked'


def synthetic_world(key):
    kind, weapon, armor, color = map(int, key.split(':'))
    equipment = {str(slot): {'item': item} for slot, item in ((1, weapon), (3, armor)) if item}
    return dict(player=dict(type=kind, color=color, name='OFFLINE SYNTHETIC'),
                inventory=dict(pocket={}, equipment=equipment), pets_snapshot_complete=True)


NEGATIVE_CHECKS = """async()=>{
 const clone=x=>JSON.parse(JSON.stringify(x)),key='0:0:0:8569';
 const full={player:{type:0,color:8569},inventory:{pocket:{},equipment:{}},pets_snapshot_complete:true};
 const variants=[['missing_inventory',{player:full.player,pets_snapshot_complete:true}],
 ['missing_equipment',{...clone(full),inventory:{pocket:{}}}],
 ['missing_pocket',{...clone(full),inventory:{equipment:{}}}],
 ['partial_snapshot',{...clone(full),pets_snapshot_complete:false}],
 ['missing_completion',(()=>{const v=clone(full);delete v.pets_snapshot_complete;return v})()],
 ['null_equipment',{...clone(full),inventory:{pocket:{},equipment:null}}],
 ['array_equipment',{...clone(full),inventory:{pocket:{},equipment:[]}}],
 ['invalid_zero_record',{...clone(full),inventory:{pocket:{},equipment:{1:{item:0}}}}],
 ['invalid_partial_record',{...clone(full),inventory:{pocket:{},equipment:{3:{}}}}]];
 const NativeImage=window.Image,results=[];let attempts=0;
 window.Image=function(){attempts++;return {set src(v){throw Error('Negative image construction forbidden')}}};
 try{
  for(const [name,world] of variants){
   const a=new AvatarRenderer(window.LRMM_AVATARS),before=attempts;await a.select(world);
   results.push({name,rejected:a.current===null&&a.image===null,image_attempts:attempts-before});
  }
  for(const version of ['body-layer1-v1',null]){
   const pack={...clone(window.LRMM_AVATARS[key]),render_profile:version},a=new AvatarRenderer({[key]:pack}),before=attempts;
   await a.select(clone(full));results.push({name:version?'old_version':'missing_version',rejected:a.current===null&&a.image===null,image_attempts:attempts-before});
  }
 }finally{window.Image=NativeImage}
 return results;
}"""


# Reference pixels come from a full, unscaled browser-decoded atlas. The oracle
# copies typed-array rows; it does not repeat renderer drawImage source/dest math.
RENDER = """async({key,world})=>{
 const check=(yes,msg)=>{if(!yes)throw Error(msg)};
 const pack=window.LRMM_AVATARS[key];check(pack?.supported&&pack.render_profile==='hair-layer4-v2','profile');
 check(pack.color_rendering.layer===4,'tint layer');
 check(pack.color_rendering.mode===(world.player.color===65535?'original_pixels':'hair_tint'),'color mode');
 const w=pack.tile_width,h=pack.tile_height,cols=pack.atlas_columns,anchor=pack.anchor;
 check([w,h,cols].every(Number.isInteger)&&w>0&&h>0&&w<=512&&h<=512&&cols>0&&cols<=32,'dimensions');
 check(anchor.length===2&&anchor.every(Number.isFinite)&&anchor[0]>=0&&anchor[0]<=w&&anchor[1]>=0&&anchor[1]<=h,'anchor');
 check(pack.clips.length===72&&new Set(pack.clips.map(c=>`${c.action}:${c.direction}`)).size===72,'clip coverage');
 const avatar=window.liveAvatar;await Promise.race([avatar.select(world),new Promise((_,reject)=>setTimeout(()=>reject(Error('Image timeout')),12000))]);
 check(avatar.current===pack&&avatar.image?.complete&&avatar.image.naturalWidth>0,'actual image required');
 const atlas=document.createElement('canvas'),image=avatar.image;
 check(image.naturalWidth===w*cols&&image.naturalHeight%h===0&&image.naturalWidth<=8192&&image.naturalHeight<=16384,'atlas size');
 atlas.width=image.naturalWidth;atlas.height=image.naturalHeight;atlas.getContext('2d').drawImage(image,0,0);
 const source=atlas.getContext('2d').getImageData(0,0,atlas.width,atlas.height).data;
 const section=document.createElement('section');section.id='t198-contact';section.style='background:#182127;color:white;width:max-content;padding:12px';
 const banner=document.createElement('div');banner.textContent=`T198 OFFLINE / SYNTHETIC — ${key} — hair-layer4-v2 — NO LIVE SERVER`;
 banner.style='background:#8b260b;padding:12px;font:bold 17px monospace';section.append(banner);
 const contact=document.createElement('canvas');contact.width=w*8;contact.height=h*9;section.append(contact);
 document.getElementById('t198-contact')?.remove();document.body.append(section);
 const target=document.createElement('canvas'),pad=7;target.width=w+pad*2;target.height=h+pad*2;
 const ctx=target.getContext('2d',{willReadFrequently:true}),contactCtx=contact.getContext('2d'),measurements=[];
 for(let action=0;action<9;action++)for(let direction=0;direction<8;direction++){
  const clip=pack.clips.find(c=>c.action===action&&c.direction===direction);
  check(clip&&clip.steps.length>0&&clip.steps.length<=64,'clip steps');
  check(clip.steps.every(s=>Number.isInteger(s.tile)&&s.tile>=0&&s.tile<cols*(atlas.height/h)&&Number.isFinite(s.ms)&&s.ms>0),'tile bounds');
  const sum=clip.steps.reduce((n,s)=>n+s.ms,0);check(Number.isFinite(clip.duration_ms)&&Math.abs(sum-clip.duration_ms)<0.001,'duration');
  const elapsed=clip.duration_ms/2;let cumulative=0;
  const chosen=clip.steps.findIndex(s=>(cumulative+=s.ms)>elapsed),step=clip.steps[chosen];check(!!step,'frame');
  const expected=new Uint8ClampedArray(target.width*target.height*4),column=step.tile%cols,row=(step.tile-column)/cols;
  for(let y=0;y<h;y++){
   const start=((row*h+y)*atlas.width+column*w)*4;
   expected.set(source.subarray(start,start+w*4),((y+pad)*target.width+pad)*4);
  }
  const opaque=expected.reduce((n,v,i)=>n+(i%4===3&&v>0?1:0),0);check(opaque>0,'nonempty atlas tile');
  ctx.clearRect(0,0,target.width,target.height);
  // Nonzero fractional camera tests anchor subtraction and integer placement.
  avatar.draw(ctx,{pos:{x:anchor[0]+pad+13.45,y:anchor[1]+pad+19.45},direction,elapsed},{x:13.25,y:19.25},action);
  const actual=ctx.getImageData(0,0,target.width,target.height).data;
  let different=0;for(let i=0;i<actual.length;i++)if(actual[i]!==expected[i])different++;
  check(different===0,'canvas bytes differ '+action+':'+direction);
  contactCtx.drawImage(target,pad,pad,w,h,direction*w,action*h,w,h);
  measurements.push({action,direction,step:chosen,tile:step.tile,opaque_pixels:opaque,different_bytes:different});
 }
 return {catalog_key:key,pack_key:pack.key,render_profile:pack.render_profile,color:pack.color,
  color_rendering:pack.color_rendering,width:w,height:h,anchor,atlas:pack.atlas,
  atlas_dimensions:[atlas.width,atlas.height],clip_count:measurements.length,measurements};
}"""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    try:
        out = fresh_output(args.output)
    except ValueError:
        parser.error('--output must be a fresh var/t198-hair-avatar-browser-* directory')
    out.mkdir(parents=True)
    report = dict(status='running', offline=True, synthetic=True, actual_server=False, actual_browser=False,
                  started_utc=datetime.now(timezone.utc).isoformat(), renders=[], screenshots=[],
                  static_requests=[], blocked_requests=0, api_attempts=0, websocket_attempts=0,
                  pageerrors=0, console_errors=0, response_errors=0, budget_exceeded=False,
                  cleanup=dict(browser_closed=False, server_closed=False), limits=[
                      'Synthetic equipment inputs are not a live initial snapshot or proof of new-character state.',
                      'Byte comparison proves renderer selection/cropping against exported atlas, not independent original AN composition.',
                      'One midpoint frame per each of 72 clips per profile; default clip timing is not accepted as original live timing.',
                      'Hair uses RGB565 tint while untinted layers retain legacy RGB555; no claim of complete display-mode fidelity.',
                      'No original Windows full-pixel/display-mode comparison; mounts/transformations/invisibility remain outside this test.',
                      'Page isolation does not audit all operating-system network traffic.'])
    server = thread = pw = browser = page = None
    stage = 'preflight'
    started = time.monotonic()
    web = (ROOT/'web').resolve()
    request_count = 0

    def budget():
        nonlocal request_count
        request_count += 1
        if request_count > MAX_REQUESTS or time.monotonic()-started > MAX_SECONDS:
            report['budget_exceeded'] = True
            return False
        return True

    try:
        report['source_sha256_start'] = hashes()
        allowed = {'/'+str(p.relative_to(web)) for p in static_files()} | {'/'}
        report['static_whitelist_sha256'] = hashlib.sha256('\n'.join(sorted(allowed)).encode()).hexdigest()

        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                target = Path(self.translate_path(self.path)).resolve()
                if (request_kind('GET', origin+self.path, origin, allowed) != 'static'
                        or not target.is_relative_to(web)):
                    report['blocked_requests'] += 1
                    self.send_error(403)
                    return
                super().do_GET()

            def do_POST(self):
                report['blocked_requests'] += 1
                self.send_error(403)

            do_HEAD = do_PUT = do_DELETE = do_OPTIONS = do_PATCH = do_POST

        stage = 'static_server'
        class StaticServer(http.server.ThreadingHTTPServer):
            request_queue_size = 128
        server = StaticServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(web)))
        assert server.server_port != 18800
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        stage = 'launch_chrome'
        browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                                    args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        report.update(actual_browser=True, browser_version=browser.version)
        context = browser.new_context(viewport={'width':1440,'height':1100}, service_workers='block')

        def route(r):
            if budget() and request_kind(r.request.method, r.request.url, origin, allowed) == 'static':
                report['static_requests'].append(urlsplit(r.request.url).path)
                r.continue_()
            else:
                report['blocked_requests'] += 1
                if urlsplit(r.request.url).path.startswith('/api'):
                    report['api_attempts'] += 1
                r.abort()

        def block_ws(ws):
            report['websocket_attempts'] += 1
            ws.close()

        context.route('**/*', route)
        context.route_web_socket('**/*', block_ws)
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on('pageerror', lambda e: report.update(pageerrors=report['pageerrors']+1))
        page.on('console', lambda m: report.update(console_errors=report['console_errors']+1) if m.type=='error' else None)
        page.on('response', lambda r: report.update(response_errors=report['response_errors']+1) if r.status>=400 else None)
        stage = 'normal_index'
        page.goto(origin+'/')
        page.wait_for_function('!!window.worldPreview && !!window.liveAvatar && !!window.LRMM_AVATARS')
        page.evaluate('worldPreview.setPaused(true)')
        report['normal_map_assets'] = page.evaluate("""()=>({map:worldPreview.data.map,
          required:['index.html','world-data.js','maps/111/world-data.js','maps/112/world-data.js','maps/130/world-data.js',
           worldPreview.data.ground_atlas,worldPreview.data.objects_atlas,INA_ANIMATIONS.actors.character.atlas,INA_ANIMATIONS.actors.pet.atlas]})""")
        stage = 'rejection_before_image'
        report['negative_checks'] = page.evaluate(NEGATIVE_CHECKS)
        assert len(report['negative_checks']) == 11
        assert all(r['rejected'] and r['image_attempts']==0 for r in report['negative_checks'])
        for index, key in enumerate(CASES):
            stage = f'render_{index}'
            result = page.evaluate(RENDER, dict(key=key, world=synthetic_world(key)))
            assert result['clip_count'] == 72 and result['render_profile'] == PROFILE
            report['renders'].append(result)
            assert page.locator('#t198-contact').is_visible()
            name = f'{index+1:02d}-offline-synthetic-{key.replace(":","-")}.png'
            page.locator('#t198-contact').screenshot(path=str(out/name))
            report['screenshots'].append(name)
            assert (out/name).stat().st_size <= MAX_SCREENSHOT_BYTES
        stage = 'final_checks'
        required = report['normal_map_assets']['required']
        assert all('/'+p in report['static_requests'] for p in required if p!='index.html')
        assert '/' in report['static_requests']
        assert all('/'+r['atlas'] in report['static_requests'] for r in report['renders'])
        report['avatar_cache_sha256'] = {str(p.relative_to(ROOT)):sha(p)
            for r in report['renders'] for p in (web/r['atlas'], web/r['atlas'].rsplit('/',1)[0]/'avatar.json')}
        sentinel = next(r for r in report['renders'] if r['catalog_key']==CASES[1])
        report['sentinel_atlas_unchanged'] = sha(web/sentinel['atlas']) == SENTINEL_ATLAS_SHA256
        assert report['sentinel_atlas_unchanged']
        assert all(report[k]==0 for k in ('blocked_requests','api_attempts','websocket_attempts','pageerrors','console_errors','response_errors'))
        assert not report['budget_exceeded'] and time.monotonic()-started<=MAX_SECONDS
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error_type=type(error).__name__,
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
            if thread:
                server.shutdown()
            server.server_close()
            if thread:
                thread.join(timeout=5)
            report['cleanup']['server_closed'] = thread is None or not thread.is_alive()
        try:
            report['source_sha256_end'] = hashes()
        except Exception:
            report['source_sha256_end'] = None
        report['source_hashes_stable'] = report.get('source_sha256_start') == report['source_sha256_end']
        if not report['source_hashes_stable']:
            report.update(status='failed', failed_stage='source_stability')
        report['screenshot_sha256'] = {name:sha(out/name) for name in report['screenshots']}
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        encoded = json.dumps(report,ensure_ascii=False,indent=2)+'\n'
        if len(encoded.encode()) > MAX_REPORT_BYTES:
            report = dict(status='failed', failed_stage='report_budget', cleanup=report['cleanup'])
            encoded = json.dumps(report)+'\n'
        (out/'report.json').write_text(encoded)
        print(json.dumps({k:report.get(k) for k in ('status','failed_stage','error_type','source_hashes_stable','cleanup')}))
    return 0 if report['status']=='passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
