"""T315: complete real-map offline Chrome dispatch and original AN pixel checks.

No server/passthrough/API/online action. Read-only web and var/t307 preview.
Only a new var/t315/<run>/ directory is written. Not Windows/live acceptance.
"""
import argparse
import base64
import hashlib
import json
import math
import mimetypes
import os
from pathlib import Path
import struct
from urllib.parse import unquote, urlsplit

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
PREVIEW = ROOT/'var/t307/preview'
MAPS = ('025', '055', '056', '061', '062')
PROFILE = 'xmp-initial-action-upper-bound-v1'
NO_WRITE = 'native-static-bounds-no-write-v1'
SOURCES = ('web/index.html', 'web/world-player.js', 'web/map-object-renderer.js',
           'web/navigation.js', 'tools/build_world.py', 'tools/map_object_assets.py',
           'tools/map_initial_reference.py', 'tools/map_initial_reference_manifest.json',
           'tests/browser/test_map_initial_reference_browser.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def reference_frames(raw):
    """Independent ordinary AN RGB555 run decoder, adapted from T303."""
    count, = struct.unpack_from('<I', raw)
    assert 0 < count < 10000
    pos, frames = 4, []
    for index in range(count):
        dx, dy, w, h, size = struct.unpack_from('<hhHHI', raw, pos)
        pos += 12
        assert size % 2 == 0
        words = struct.unpack('<'+'H'*(size//2), raw[pos:pos+size])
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
                    k = 4*(y*w+x)
                    rgba[k:k+4] = bytes(((color>>10&31)*255//31,
                                         (color>>5&31)*255//31,
                                         (color&31)*255//31, 255))
                    x += 1
                i += op
        assert (x, y) == (0, h)
        pos += size
        frames.append(dict(frame=index, dx=dx, dy=dy, w=w, h=h, rgba=bytes(rgba)))
    assert pos == len(raw)
    return frames


def composite(before, width, height, frame, x, y):
    # JSON can preserve JavaScript Math.round(-0.5) as floating negative zero.
    assert all(float(v).is_integer() for v in (width, height, x, y))
    width, height, x, y = map(int, (width, height, x, y))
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


INSTRUMENT = r'''()=>{
 window.t315={active:false};const original=MapObjectRenderer.draw;
 const encode=a=>{let s='';for(let i=0;i<a.length;i+=32768)s+=String.fromCharCode(...a.subarray(i,i+32768));return btoa(s)};
 MapObjectRenderer.draw=function(ctx,atlas,o,t,camera,opacity){
  if(!t315.active)return original(ctx,atlas,o,t,camera,opacity);
  const x=Math.round(o.x+t.dx-camera.x),y=Math.round(o.y+t.dy-camera.y);
  const rect={x:Math.max(0,x),y:Math.max(0,y)};
  rect.w=Math.max(0,Math.min(ctx.canvas.width,x+t.w)-rect.x);
  rect.h=Math.max(0,Math.min(ctx.canvas.height,y+t.h)-rect.y);
  const target=o.id===t315.id,noWrite=t.render_kind==='native-static-bounds-no-write-v1';
  const region=target&&noWrite?{x:0,y:0,w:ctx.canvas.width,h:ctx.canvas.height}:rect;
  const before=region.w&&region.h?ctx.getImageData(region.x,region.y,region.w,region.h).data:null;
  const ops={gets:0,sets:0,calls:[]};
  const proxy=new Proxy(ctx,{get(c,k){ops.gets++;const v=Reflect.get(c,k,c);return typeof v==='function'?function(...args){ops.calls.push(String(k));return v.apply(c,args)}:v},set(c,k,v){ops.sets++;return Reflect.set(c,k,v,c)}});
  const value=original(proxy,atlas,o,t,camera,opacity);
  const after=before?ctx.getImageData(region.x,region.y,region.w,region.h).data:null;
  let changed=0;if(before)for(let i=0;i<before.length;i++)if(before[i]!==after[i])changed++;
  const row={id:o.id,category:o.category,ySort:o.y,x,y,frame:t.frame,source:t.source,kind:t.render_kind||'ordinary',opacity,ops,changed_bytes:changed};
  t315.trace.push(row);
  if(target)t315.capture={rect:region,origin:{x,y},before:before?encode(before):'',after:after?encode(after):''};
  return value;
 };
}'''


def run(client, out):
    out.mkdir(parents=True, exist_ok=False)
    loaded = {}
    report = dict(status='running', offline=True, network_passthrough=False,
                  actual_game_server=False, windows_validation=False,
                  preview=str(PREVIEW), fulfilled=[], responses=[], missing=[], forbidden=[],
                  errors=[], worlds={}, atlas_pixels=[], pixels=[], scenes=[], screenshots=[],
                  browser_closed=False)
    def read(path):
        path = path.resolve(); raw = path.read_bytes(); key = str(path)
        if key in loaded:
            assert loaded[key] == sha(raw), 'changed input: '+key
        loaded[key] = sha(raw)
        return raw
    def sources():
        return {p: sha((ROOT/p).read_bytes()) for p in SOURCES}
    report['source_start'] = sources()
    try:
        manifest = json.loads(read(ROOT/'tools/map_initial_reference_manifest.json'))
        worlds, frames = {}, {}
        for mid in MAPS:
            folder = PREVIEW/'maps'/mid
            world = json.loads(read(folder/'world.json')); worlds[mid] = world
            js = read(folder/'world-data.js').decode()
            assert json.loads(js.split(f'window.MAP_WORLDS["{mid}"] = ', 1)[1].rstrip(';\n ')) == world
            projection = world['initial_reference_projection']
            assert projection['profile'] == PROFILE
            xmp = read(client/'data/map'/f'{mid}.xmp')
            assert sha(xmp) == projection['map_sha256']
            for name, digest in projection['source_sha256'].items():
                data = read(client/'data'/name)
                assert sha(data) == digest
                if name.endswith('.an'):
                    frames[Path(name).name] = reference_frames(data)
            width, height = struct.unpack_from('<II', xmp, 9)
            p = 21+width*height*5
            names_count, = struct.unpack_from('<I', xmp, p); p += 4+16*names_count
            count, = struct.unpack_from('<I', xmp, p); p += 4
            assert len(world['objects']) == count
            for oid, obj in enumerate(world['objects']):
                row = xmp[p+34*oid:p+34*(oid+1)]
                assert obj['id'] == oid and obj['offset'] == p+34*oid and obj['raw'] == list(row)
                assert (obj['x'], obj['y']) == struct.unpack_from('<ii', row, 11)
                assert (obj['action'],obj['step'],obj['speed']) == struct.unpack_from('<HHH', row, 19)
                assert obj['category'] == row[30] and obj['fade_enabled'] == bool(row[33])
            read(folder/'objects-atlas.png')
            with Image.open(folder/'objects-atlas.png') as image:
                atlas = image.convert('RGBA')
            targets = [o for o in world['objects'] if 'effective_action' in o]
            assert [o['id'] for o in targets] == projection['object_ids']
            for obj in targets:
                outcome = next(r for r in manifest['outcomes'] if r['map_id']==mid and r['object_id']==obj['id'])
                tex = world['textures'][obj['texture']]
                assert obj['source_action']==obj['action']==outcome['source_action']
                assert obj['effective_action']==outcome['effective_action'] and tex['frame']==outcome['frame']
                if tex.get('render_kind') == NO_WRITE:
                    assert mid=='056' and obj['id'] in (533,534)
                    assert (tex['frame'],tex['dimension_query_frame'],tex['dx'],tex['dy'],tex['w'],tex['h']) == (7,5,-10,-11,22,21)
                    assert not {'sx','sy','image','sparse_frame'} & tex.keys()
                    continue
                frame = frames[tex['source']][tex['frame']]
                assert all(tex[k] == frame[k] for k in ('dx','dy','w','h'))
                assert tex['mirror'] is False and 'render_kind' not in tex
                crop = atlas.crop((tex['sx'],tex['sy'],tex['sx']+tex['w'],tex['sy']+tex['h'])).tobytes()
                assert crop == frame['rgba']
                report['atlas_pixels'].append(dict(map=mid,id=obj['id'],frame=tex['frame'],rgba_sha256=sha(crop)))
            report['worlds'][mid] = dict(total_objects=count,target_ids=[o['id'] for o in targets],projection=projection)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
            try:
                report['browser_version'] = browser.version
                context = browser.new_context(viewport={'width':1440,'height':1100}, service_workers='block')
                responses=[]
                context.on('response', lambda response: responses.append(response))
                def route(r):
                    u=urlsplit(r.request.url); name=unquote(u.path).lstrip('/') or 'index.html'
                    if u.scheme!='http' or u.netloc!='t315.invalid' or r.request.method!='GET' or name.startswith('api/') or '..' in Path(name).parts:
                        report['forbidden'].append(dict(url=r.request.url,method=r.request.method)); r.abort(); return
                    path=PREVIEW/name if any(name.startswith(f'maps/{mid}/') for mid in MAPS) else ROOT/'web'/name
                    if not path.is_file():
                        report['missing'].append(r.request.url); r.fulfill(status=404,body='missing local fixture'); return
                    source=read(path); body=source
                    if name=='index.html':
                        needle=b'<script src="world-player.js">'; assert source.count(needle)==1
                        extra=''.join(f'<script src="maps/{mid}/world-data.js"></script>' for mid in MAPS).encode()
                        body=source.replace(needle,extra+needle)
                    report['fulfilled'].append(dict(url=r.request.url,path=str(path.resolve()),source_sha256=sha(source),body_sha256=sha(body),dynamic_html=name=='index.html'))
                    r.fulfill(content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream',body=body)
                context.route('**/*',route)
                def websocket(ws):
                    report['forbidden'].append(dict(url=ws.url,method='WEBSOCKET')); ws.close()
                context.route_web_socket('**/*',websocket)
                page=context.new_page(); page.on('pageerror', lambda error:report['errors'].append(str(error)))
                page.goto('http://t315.invalid/?map=025')
                page.wait_for_function('!!window.worldPreview && !!window.gameplay')
                cw,ch=page.evaluate("()=>{worldPreview.setPaused(true);for(const id of ['anchors','paths','collision'])document.getElementById(id).checked=false;const c=document.getElementById('world');return [c.width,c.height]}")
                page.evaluate(INSTRUMENT)
                dispatched = {mid:set() for mid in MAPS}
                for mid,world in worlds.items():
                    assert page.evaluate('(mid)=>worldPreview.switchMap(mid)',mid)==mid
                    assert page.evaluate('worldPreview.data')==world
                    targets=[o for o in world['objects'] if 'effective_action' in o]
                    # Seven original map/resource/action groups, plus category1 and both no-write IDs.
                    representatives={}
                    for o in targets:
                        key=(o['resource'],o['action'],o['category'],o['id'] if o['resource']=='ob016' else None)
                        representatives.setdefault(key,o)
                    planned=[(o,'center') for o in representatives.values()]
                    first=targets[0]
                    planned += [(first,m) for m in ('left-top','right-bottom','fractional','offscreen')]
                    if mid=='056':
                        for oid in (533,534):
                            planned += [(world['objects'][oid],m) for m in ('fade-on','fade-off','fade-left-edge','fade-top-edge','fade-bottom-edge')]
                        planned.append((world['objects'][681],'fade-impossible'))
                    cursor=0
                    while cursor<len(planned) or any(o['id'] not in dispatched[mid] for o in targets):
                        if cursor==len(planned):
                            planned.append((next(o for o in targets if o['id'] not in dispatched[mid]),'coverage-center'))
                        o,mode=planned[cursor]; cursor+=1
                        t=world['textures'][o['texture']]
                        x,y={'left-top':(-7,-9),'right-bottom':(cw-7,ch-9),'fractional':(-0.5,0.5),'offscreen':(cw+1,ch+1)}.get(mode,(cw//2-t['w']//2,ch//2-t['h']//2))
                        camera=dict(x=o['x']+t['dx']-x,y=o['y']+t['dy']-y)
                        if mode.startswith('fade-'):
                            player={'fade-on':(o['x'],o['y']-5),'fade-off':(o['x'],o['y']+1),'fade-left-edge':(o['x']+t['dx'],o['y']-5),'fade-top-edge':(o['x'],o['y']+t['dy']),'fade-bottom-edge':(o['x'],o['y']),'fade-impossible':(o['x']+10,o['y'])}[mode]
                            camera=dict(x=player[0]-cw/2,y=player[1]-ch/2)
                        scene=page.evaluate('''({id,camera})=>{const w=worldPreview,c=document.getElementById('world');w.sim.player.pos={x:camera.x+c.width/2,y:camera.y+c.height/2};t315.id=id;t315.trace=[];t315.capture=null;t315.active=true;try{w.render()}finally{t315.active=false}return {camera:w.camera,player:w.sim.player.pos,trace:t315.trace,capture:t315.capture,order:w.drawOrder,faded:w.fadedObjects,live:w.liveMode}}''',dict(id=o['id'],camera=camera))
                        assert scene['camera']==camera and scene['live'] is False
                        visible=[]
                        for v in world['objects']:
                            tex=world['textures'][v['texture']]
                            if v['visible'] and v['x']+tex['dx']+tex['w']>=camera['x'] and v['x']+tex['dx']<=camera['x']+cw and v['y']+tex['dy']+tex['h']>=camera['y'] and v['y']+tex['dy']<=camera['y']+ch:
                                visible.append(v)
                        expected_order=sorted((v for v in visible if v['category']==2),key=lambda v:(v['y'],v['id']))+sorted((v for v in visible if v['category']==0),key=lambda v:v['y'])+[v for v in visible if v['category']==1]
                        assert [v['id'] for v in scene['trace']]==[v['id'] for v in expected_order]
                        queue=sorted([dict(id=v['id'],y=v['y']) for v in visible if v['category']==0]+[v for v in scene['order'] if isinstance(v['id'],str)],key=lambda v:v['y'])
                        assert scene['order']==queue and any(v['id']=='character' and v['y']==scene['player']['y'] for v in queue)
                        expected_faded=[]
                        for v in scene['trace']:
                            obj=world['objects'][v['id']]; tex=world['textures'][obj['texture']]; p=scene['player']
                            expected_opacity=128/255 if obj['fade_enabled'] and p['x']>obj['x']+tex['dx'] and p['x']<obj['x']+tex['dx']+tex['w'] and p['y']>obj['y']+tex['dy'] and p['y']<obj['y'] else 1
                            assert v['opacity']==expected_opacity
                            if v['opacity']<1: expected_faded.append(v['id'])
                            assert (v['x'],v['y'])==(math.floor(obj['x']+tex['dx']-camera['x']+0.5),math.floor(obj['y']+tex['dy']-camera['y']+0.5))
                            if 'effective_action' in obj:
                                dispatched[mid].add(obj['id'])
                                if tex.get('render_kind')==NO_WRITE:
                                    assert v['ops']==dict(gets=0,sets=0,calls=[]) and v['changed_bytes']==0
                                else:
                                    assert v['kind']=='ordinary' and v['opacity']==1 and v['ops']['calls']==['drawImage']
                        assert scene['faded']==expected_faded
                        capture=scene.pop('capture')
                        if mode=='offscreen':
                            assert capture is None and o['id'] not in [v['id'] for v in scene['trace']]
                        else:
                            assert capture is not None
                            r=capture['rect']; origin=capture['origin']
                            before,after=(base64.b64decode(capture[k]) for k in ('before','after'))
                            if t.get('render_kind')==NO_WRITE:
                                assert r==dict(x=0,y=0,w=cw,h=ch) and len(before)==cw*ch*4 and before==after
                                assert any(v['id'] not in (533,534) and v['ops']['calls']==['drawImage'] and v['changed_bytes']>0 for v in scene['trace'])
                                expected=before
                            else:
                                expected=composite(before,r['w'],r['h'],frames[t['source']][t['frame']],origin['x']-r['x'],origin['y']-r['y'])
                                assert after==expected,(mid,o['id'],mode)
                            scene['pixels']=dict(rect=r,origin=origin,compared_bytes=len(after),before_sha256=sha(before),after_sha256=sha(after),expected_sha256=sha(expected))
                            report['pixels'].append(dict(map=mid,id=o['id'],mode=mode,kind=t.get('render_kind','ordinary'),**scene['pixels']))
                        scene.update(map=mid,id=o['id'],mode=mode,texture=t)
                        report['scenes'].append(scene)
                        if (mid,o['id'],mode) in [('025',1174,'center'),('055',298,'center'),('056',533,'fade-on'),('061',472,'center')]:
                            path=out/f'{mid}-{o["id"]}-{mode}.png';page.locator('#world').screenshot(path=str(path))
                            report['screenshots'].append(dict(path=str(path),sha256=sha(path.read_bytes())))
                    assert dispatched[mid]==set(report['worlds'][mid]['target_ids'])
                    assert page.evaluate('worldPreview.data')==world
                report['normal_dispatched_target_ids']={mid:sorted(ids) for mid,ids in dispatched.items()}
                assert sum(map(len,dispatched.values()))==70 and len(report['atlas_pixels'])==68
                page.wait_for_load_state('networkidle')
                for response in responses:
                    body=response.body(); record=next(v for v in report['fulfilled'] if v['url']==response.url)
                    assert response.status==200 and sha(body)==record['body_sha256']
                    report['responses'].append(dict(url=response.url,status=response.status,body_sha256=sha(body)))
                assert len(report['responses'])==len(report['fulfilled'])
                assert not report['errors'] and not report['missing'] and not report['forbidden']
                report['status']='passed'
            finally:
                browser.close(); report['browser_closed']=not browser.is_connected()
    except BaseException as error:
        report['status']='failed'; report['failure']=dict(type=type(error).__name__,message=str(error)); raise
    finally:
        report['source_end']=sources(); report['source_hashes_stable']=report['source_start']==report['source_end']
        report['loaded_file_start']=loaded
        report['loaded_file_end']={path:sha(Path(path).read_bytes()) for path in loaded}
        report['loaded_files_stable']=loaded==report['loaded_file_end']
        if not report['source_hashes_stable'] or not report['loaded_files_stable'] or not report['browser_closed']:
            report['status']='failed'
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    assert report['status']=='passed'
    print(json.dumps(dict(status=report['status'],browser=report['browser_version'],scenes=len(report['scenes']),pixel_cases=len(report['pixels']),target_ids=70,responses=len(report['responses']),browser_closed=report['browser_closed'],report=str(out/'report.json'))))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root',required=True,type=Path)
    parser.add_argument('--run',default='run01')
    args=parser.parse_args()
    assert args.run and Path(args.run).name==args.run and args.run not in ('.','..')
    run(args.client_root, ROOT/'var/t315'/args.run)


if __name__=='__main__':
    main()
