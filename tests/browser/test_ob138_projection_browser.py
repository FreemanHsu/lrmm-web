"""T303: offline Chrome acceptance of real 072 ob138 objects through index/world-player.

No server is started. Every browser request is intercepted; no passthrough.
Read-only T297 preview/web cache and explicit original AN/INA/XMP inputs.
Only var/t303/<new-run>/ is written. Not Windows or game-server acceptance.
"""
import argparse
import hashlib
import json
import math
import mimetypes
import os
from pathlib import Path
import struct

from PIL import Image
from playwright.sync_api import sync_playwright
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
PREVIEW = ROOT/'var/t297/preview'
PROFILE = 'ob138-enabled-tail-v1'
INA_SHA = '33c8862332db2be3d151b484f558bd1e0e56abffab28ad35a7b1e801df56eea3'
AN_SHA = 'f1a6b5c909f2f56444da25b5334cadf8fced79a3d706126d8d5357d7142e9d24'
XMP_SHA = '071d07bde13ce8685b614f855dba0e21dd13f517569ad490a1ea7d9a93de8b50'
SOURCES = ('web/index.html', 'web/world-player.js', 'web/map-object-renderer.js',
           'web/navigation.js', 'tools/build_world.py', 'tools/map_object_assets.py',
           'tools/ina_enabled_projection.py', 'tools/ina.py',
           'tests/browser/test_ob138_projection_browser.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def reference_frames(raw):
    """Independent ordinary AN header/RGB555 run reader; no production imports."""
    count, = struct.unpack_from('<I', raw)
    assert count == 48
    pos, result = 4, []
    for frame in range(count):
        dx, dy, w, h, size = struct.unpack_from('<hhHHI', raw, pos)
        pos += 12
        words = struct.unpack('<'+'H'*(size//2), raw[pos:pos+size])
        assert size % 2 == 0
        rgba = bytearray(w*h*4)
        i, x, y = 1, 0, 0
        while i < len(words):
            op = words[i]; i += 1
            if op == 0:
                x += words[i]; i += 1
                assert x <= w
            elif op == 65535:
                assert words[i] == x == w
                i += 1; x = 0; y += 1
            else:
                assert i+op <= len(words) and y < h and x+op <= w
                for color in words[i:i+op]:
                    off = 4*(y*w+x)
                    rgba[off:off+4] = bytes(((color>>10&31)*255//31,
                                          (color>>5&31)*255//31,
                                          (color&31)*255//31, 255))
                    x += 1
                i += op
        assert (x, y) == (0, h)
        pos += size
        result.append(dict(frame=frame, dx=dx, dy=dy, w=w, h=h, rgba=bytes(rgba)))
    assert pos == len(raw)
    return result


def composite(before, width, height, frame, x, y):
    """Binary alpha source-over, integer destination origin; no canvas helpers."""
    result = bytearray(before)
    for py in range(frame['h']):
        sy = y+py
        if not 0 <= sy < height:
            continue
        for px in range(frame['w']):
            sx = x+px
            if not 0 <= sx < width:
                continue
            src = 4*(py*frame['w']+px)
            if frame['rgba'][src+3]:
                dst = 4*(sy*width+sx)
                result[dst:dst+4] = frame['rgba'][src:src+4]
    return bytes(result)


def run(client, out):
    out.mkdir(parents=True, exist_ok=False)
    loaded = {}
    report = dict(status='running', offline=True, actual_game_server=False,
                  windows_validation=False, network_passthrough=False,
                  fulfilled=[], missing=[], forbidden=[], errors=[], pixels=[], scenes=[],
                  screenshots=[], browser_closed=False)
    def read(path):
        path = path.resolve(); raw = path.read_bytes(); key = str(path)
        if key in loaded:
            assert loaded[key] == sha(raw), 'changed input: '+key
        loaded[key] = sha(raw)
        return raw
    def sources():
        return {p:sha((ROOT/p).read_bytes()) for p in SOURCES}
    report['source_start'] = sources()
    try:
        raw = read(PREVIEW/'maps/072/world.json'); world = json.loads(raw)
        world_js = read(PREVIEW/'maps/072/world-data.js').decode()
        assert json.loads(world_js.split('window.MAP_WORLDS["072"] = ', 1)[1].rstrip(';\n ')) == world
        ina = read(client/'data/objects/ob138.ina')
        an = read(client/'data/objects/ob138.an')
        xmp = read(client/'data/map/072.xmp')
        assert (sha(ina), sha(an), sha(xmp)) == (INA_SHA, AN_SHA, XMP_SHA)
        diagnostic = world['ina_projections']['ob138']
        assert diagnostic['profile'] == PROFILE and diagnostic['source_incomplete'] is True
        assert diagnostic['disabled_tail_bytes_missing'] == 12
        assert (diagnostic['ina_sha256'], diagnostic['an_sha256']) == (INA_SHA, AN_SHA)
        frames = reference_frames(an)
        atlas_path = PREVIEW/'maps/072/objects-atlas.png'
        read(atlas_path)
        with Image.open(atlas_path) as image:
            atlas = image.convert('RGBA')
        textures = [t for t in world['textures'] if t['source'] == 'ob138.an']
        assert len(textures) == 47 and {t['frame'] for t in textures} == set(range(47))
        for t in textures:
            f = frames[t['frame']]
            assert all(t[k] == f[k] for k in ('dx','dy','w','h'))
            assert 'render_kind' not in t and t['mirror'] is False
            assert atlas.crop((t['sx'],t['sy'],t['sx']+t['w'],t['sy']+t['h'])).tobytes() == f['rgba']
        # Bind exported ids/positions/actions/categories to actual source records,
        # with an independently located XMP table rather than trusting offsets.
        width,height = struct.unpack_from('<II', xmp, 9)
        p = 21+width*height*5
        names_count, = struct.unpack_from('<I',xmp,p); p += 4
        names = [xmp[p+16*i:p+16*(i+1)].split(b'\0')[0] for i in range(names_count)]
        p += 16*names_count
        count, = struct.unpack_from('<I',xmp,p); p += 4
        assert count == len(world['objects']) == 1315
        selected = [o for o in world['objects'] if o['resource']=='ob138']
        source_ids = [i for i in range(count) if names[struct.unpack_from('<I', xmp,p+34*i+5)[0]]==b'mo138.XSR']
        assert [o['id'] for o in selected] == source_ids and len(selected)==522
        for o in selected:
            offset = p+34*o['id']; row = xmp[offset:offset+34]
            assert o['offset']==offset and o['raw']==list(row)
            assert (o['x'],o['y']) == struct.unpack_from('<ii',row,11)
            assert (o['action'],o['step'],o['speed']) == struct.unpack_from('<HHH',row,19)
            assert o['direction']==0 and o['visible'] is True
            assert o['category']==row[30] and o['fade_enabled']==bool(row[33]) is False
            assert world['textures'][o['texture']]['frame']==o['action']
        report['source_objects'] = dict(map='072', count=len(selected), total=count,
                                       ids=source_ids, actions=sorted({o['action'] for o in selected}),
                                       category_counts={str(c):sum(o['category']==c for o in selected) for c in (0,1,2)},
                                       projection=diagnostic)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
            try:
                report['browser_version'] = browser.version
                context = browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
                responses = []
                context.on('response',lambda response:responses.append(response))
                def route(r):
                    u = urlsplit(r.request.url); name = unquote(u.path).lstrip('/') or 'index.html'
                    if u.scheme!='http' or u.netloc!='t303.invalid' or r.request.method!='GET' or name.startswith('api/') or '..' in Path(name).parts:
                        report['forbidden'].append(dict(url=r.request.url,method=r.request.method)); r.abort(); return
                    path = PREVIEW/name if name.startswith('maps/072/') else ROOT/'web'/name
                    if not path.is_file():
                        report['missing'].append(r.request.url); r.fulfill(status=404,body='missing local fixture'); return
                    source = read(path); body = source
                    if name=='index.html':
                        needle=b'<script src="world-player.js">'
                        assert source.count(needle)==1
                        body=source.replace(needle,b'<script src="maps/072/world-data.js"></script>'+needle)
                    report['fulfilled'].append(dict(url=r.request.url,path=str(path.resolve()),source_sha256=sha(source),body_sha256=sha(body),dynamic_html=name=='index.html'))
                    r.fulfill(content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream',body=body)
                context.route('**/*',route)
                def websocket(ws):
                    report['forbidden'].append(dict(url=ws.url,method='WEBSOCKET')); ws.close()
                context.route_web_socket('**/*',websocket)
                page=context.new_page()
                page.on('pageerror',lambda error:report['errors'].append(str(error)))
                page.goto('http://t303.invalid/?map=072')
                page.wait_for_function('!!window.worldPreview && !!window.gameplay')
                initial=page.evaluate('''()=>{const w=worldPreview;w.setPaused(true);for(const id of ['anchors','paths','collision'])document.getElementById(id).checked=false;return {data:w.data,live:w.liveMode,canvas:[document.getElementById('world').width,document.getElementById('world').height]}}''')
                assert initial['data']==world and initial['live'] is False
                cw,ch=initial['canvas']
                # Browser-local atlas path with the original objects (no synthetic object).
                cases=[]
                for t in textures:
                    o=next(o for o in selected if world['textures'][o['texture']] == t)
                    for label,x,y in [('full',0,0),('left-top',-7,-9),('right-bottom',7,9),('offscreen',t['w']+1,t['h']+1),('fractional',-0.5,0.5)]:
                        camera={'x':o['x']+t['dx']-x,'y':o['y']+t['dy']-y}
                        before=bytes([31,67,109,255])*(t['w']*t['h'])
                        expected=composite(before,t['w'],t['h'],frames[t['frame']],math.floor(x+0.5),math.floor(y+0.5))
                        cases.append(dict(id=o['id'],frame=t['frame'],label=label,camera=camera,w=t['w'],h=t['h'],expected=sha(expected)))
                observed=page.evaluate('''async cases=>{const atlas=new Image();atlas.src=worldPreview.data.objects_atlas;await atlas.decode();const result=[];for(const c of cases){const o=worldPreview.data.objects.find(o=>o.id===c.id),t=worldPreview.data.textures[o.texture],canvas=document.createElement('canvas');canvas.width=c.w;canvas.height=c.h;const ctx=canvas.getContext('2d');ctx.fillStyle='rgb(31,67,109)';ctx.fillRect(0,0,c.w,c.h);MapObjectRenderer.draw(ctx,atlas,o,t,c.camera,1);result.push(Array.from(ctx.getImageData(0,0,c.w,c.h).data))}return result}''',cases)
                for case,pixels in zip(cases,observed):
                    assert sha(bytes(pixels))==case['expected'],case
                    report['pixels'].append(case)
                assert len(observed)==len(cases)==235
                page.evaluate('''()=>{window.t303={active:false};const draw=MapObjectRenderer.draw;MapObjectRenderer.draw=function(ctx,atlas,o,t,camera,opacity){if(!t303.active)return draw(ctx,atlas,o,t,camera,opacity);const x=Math.round(o.x+t.dx-camera.x),y=Math.round(o.y+t.dy-camera.y),left=Math.max(0,x),top=Math.max(0,y),right=Math.min(ctx.canvas.width,x+t.w),bottom=Math.min(ctx.canvas.height,y+t.h);const row={id:o.id,x,y,ySort:o.y,category:o.category,frame:t.frame,source:t.source,kind:t.render_kind||'ordinary',opacity};t303.trace.push(row);if(o.id!==t303.id)return draw(ctx,atlas,o,t,camera,opacity);const rect={x:left,y:top,w:right-left,h:bottom-top};t303.capture={rect,origin:{x,y},before:Array.from(ctx.getImageData(left,top,rect.w,rect.h).data)};const result=draw(ctx,atlas,o,t,camera,opacity);t303.capture.after=Array.from(ctx.getImageData(left,top,rect.w,rect.h).data);return result}}''')
                representatives=[next(o for o in selected if o['action']==i) for i in range(47)]
                representatives += [next(o for o in selected if o['category']==2)]
                scenes=[(o,'center') for o in representatives]
                scenes += [(representatives[0],mode) for mode in ('left-top','right-bottom','offscreen')]
                witnesses=[]; dispatched=set()
                for index,(o,mode) in enumerate(scenes):
                    t=world['textures'][o['texture']]
                    x,y={'center':(cw//2-t['w']//2,ch//2-t['h']//2), 'left-top':(-7,-9),'right-bottom':(cw-7,ch-9),'offscreen':(cw+1,ch+1)}[mode]
                    camera=dict(x=o['x']+t['dx']-x,y=o['y']+t['dy']-y)
                    scene=page.evaluate('''({id,camera})=>{const w=worldPreview,c=document.getElementById('world');w.sim.player.pos={x:camera.x+c.width/2,y:camera.y+c.height/2};t303.id=id;t303.trace=[];t303.capture=null;t303.active=true;w.render();t303.active=false;const capture=t303.capture;if(capture){const r=capture.rect;capture.final=Array.from(c.getContext('2d').getImageData(r.x,r.y,r.w,r.h).data)}return {camera:w.camera,trace:t303.trace,capture,order:w.drawOrder,live:w.liveMode}}''',dict(id=o['id'],camera=camera))
                    assert scene['camera']==camera and scene['live'] is False
                    visible=[v for v in world['objects'] if v['visible'] and v['x']+world['textures'][v['texture']]['dx']+world['textures'][v['texture']]['w']>=camera['x'] and v['x']+world['textures'][v['texture']]['dx']<=camera['x']+cw and v['y']+world['textures'][v['texture']]['dy']+world['textures'][v['texture']]['h']>=camera['y'] and v['y']+world['textures'][v['texture']]['dy']<=camera['y']+ch]
                    expected_order=sorted((v for v in visible if v['category']==2),key=lambda v:(v['y'],v['id']))+sorted((v for v in visible if v['category']==0),key=lambda v:v['y'])+[v for v in visible if v['category']==1]
                    assert [v['id'] for v in scene['trace']]==[v['id'] for v in expected_order]
                    expected_queue=sorted([dict(id=v['id'],y=v['y']) for v in visible if v['category']==0]+[v for v in scene['order'] if isinstance(v['id'],str)],key=lambda v:v['y'])
                    assert scene['order']==expected_queue
                    assert any(v['id']=='character' and v['y']==camera['y']+ch/2 for v in scene['order'])
                    for v in scene['trace']:
                        obj=world['objects'][v['id']]; tex=world['textures'][obj['texture']]
                        assert (v['x'],v['y'])==(math.floor(obj['x']+tex['dx']-camera['x']+0.5),math.floor(obj['y']+tex['dy']-camera['y']+0.5))
                        if obj['resource']=='ob138':
                            assert v['kind']=='ordinary' and v['opacity']==1 and v['frame']==obj['action']
                            dispatched.add(obj['id'])
                    capture=scene.pop('capture')
                    if mode=='offscreen':
                        assert capture is None and o['id'] not in [v['id'] for v in scene['trace']]
                    else:
                        assert capture is not None
                        r=capture['rect']; origin=capture['origin']
                        assert origin==dict(x=x,y=y)
                        before,after,final=(bytes(capture[k]) for k in ('before','after','final'))
                        expected=composite(before,r['w'],r['h'],frames[t['frame']],x-r['x'],y-r['y'])
                        assert after==expected,(o['id'],mode)
                        scene['pixels']=dict(rect=r,origin=origin,before_sha256=sha(before),after_sha256=sha(after),expected_sha256=sha(expected),final_sha256=sha(final))
                        # A nontransparent target pixel really overwritten by a later
                        # real ob138 object, whose source color remains in final output.
                        later=scene['trace'][next(i for i,v in enumerate(scene['trace']) if v['id']==o['id'])+1:]
                        for v in later:
                            if v['source']!='ob138.an':continue
                            f=frames[v['frame']]
                            found=False
                            for py in range(r['h']):
                                for px in range(r['w']):
                                    sx,sy=r['x']+px,r['y']+py
                                    ax,ay=sx-x,sy-y; bx,by=sx-v['x'],sy-v['y']
                                    if not(0<=ax<t['w'] and 0<=ay<t['h'] and 0<=bx<f['w'] and 0<=by<f['h']):continue
                                    a=frames[t['frame']]['rgba'][4*(ay*t['w']+ax):4*(ay*t['w']+ax)+4]
                                    b=f['rgba'][4*(by*f['w']+bx):4*(by*f['w']+bx)+4]; k=4*(py*r['w']+px)
                                    if a[3] and b[3] and a!=b and after[k:k+4]==a and final[k:k+4]==b:
                                        witnesses.append(dict(scene=index,behind=o['id'],front=v['id'],pixel=[sx,sy],behind_rgba=list(a),front_rgba=list(b)));found=True;break
                                if found:break
                            if found:break
                    scene.update(id=o['id'],frame=t['frame'],mode=mode)
                    report['scenes'].append(scene)
                    if index in (0,47,48,49):
                        path=out/f'scene-{index:02}-{mode}.png';page.locator('#world').screenshot(path=str(path))
                        report['screenshots'].append(dict(path=str(path),sha256=sha(path.read_bytes())))
                assert witnesses,'no real-object occlusion witness'
                report['occlusion_witnesses']=witnesses
                report['normal_dispatched_ob138_ids']=sorted(dispatched)
                assert {world['objects'][i]['action'] for i in dispatched}==set(range(47))
                assert {world['objects'][i]['category'] for i in dispatched}=={0,2}
                assert page.evaluate('worldPreview.data')==world, 'scene mutated actual map objects'
                page.wait_for_load_state('networkidle')
                report['responses']=[]
                for response in responses:
                    body=response.body()
                    record=next(v for v in report['fulfilled'] if v['url']==response.url)
                    assert response.status==200 and sha(body)==record['body_sha256']
                    report['responses'].append(dict(url=response.url,status=response.status,body_sha256=sha(body)))
                assert len(report['responses'])==len(report['fulfilled'])
                assert not report['errors'] and not report['forbidden'] and not report['missing']
                report['status']='passed'
            finally:
                browser.close();report['browser_closed']=not browser.is_connected()
    except BaseException as error:
        report['status']='failed';report['failure']=dict(type=type(error).__name__,message=str(error))
        raise
    finally:
        report['source_end']=sources();report['source_hashes_stable']=report['source_start']==report['source_end']
        report['loaded_file_start']=loaded
        report['loaded_file_end']={path:sha(Path(path).read_bytes()) for path in loaded}
        report['loaded_files_stable']=loaded==report['loaded_file_end']
        if not report['source_hashes_stable'] or not report['loaded_files_stable'] or not report['browser_closed']:
            report['status']='failed'
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    assert report['status']=='passed'
    print(json.dumps(dict(status=report['status'],browser=report['browser_version'],local_pixel_cases=len(report['pixels']),normal_scenes=len(report['scenes']),normal_ob138_ids=len(report['normal_dispatched_ob138_ids']),occlusion_witnesses=len(report['occlusion_witnesses']),responses=len(report['responses']),browser_closed=report['browser_closed'],report=str(out/'report.json'))))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root',required=True,type=Path)
    parser.add_argument('--run',default='run01')
    args=parser.parse_args()
    assert args.run and Path(args.run).name==args.run and args.run not in ('.','..')
    run(args.client_root,ROOT/'var/t303'/args.run)


if __name__=='__main__':main()
