"""T286 offline Chrome: real source pixels AND normal world-player dispatch.

Requires tests/assets/test_map_object_build.py outputs in var/t286. All URLs are
fulfilled from local files; no HTTP server, gateway, API, or game connection.
LRMM_T286_CACHE_ROOT may point to a read-only existing web cache for actors/UI.
"""
import hashlib
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import urlsplit, unquote
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'var/t286'
CACHE=Path(os.environ.get('LRMM_T286_CACHE_ROOT',str(ROOT/'web')))
SOURCES=('web/effects.js','web/map-object-renderer.js','web/world-player.js','web/index.html','tools/map_object_assets.py','tools/build_world.py','tests/browser/test_map_object_renderer_browser.py')

def source_hashes():
 return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCES}

def rgb(value):
 r,g,b=(value>>11)&31,(value>>5)&63,value&31
 return [(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2),255]

def expected(texture, background, canvas_w, canvas_h, x, y):
 data=bytearray(rgb(background)*(canvas_w*canvas_h))
 for px,py,k,c in texture['sparse_frame']['pixels']:
  sx,sy=x+px,y+py
  if not (0<=sx<canvas_w and 0<=sy<canvas_h):continue
  # Independent integer reference; no production JS/Python blend helper.
  d=[(background>>11)&31,(background>>6)&31,background&31]
  channels=[((c>>shift)&31)+v*k//30 for shift,v in zip((10,5,0),d)]
  value=(channels[0]<<11)|(channels[1]<<6)|channels[2]
  i=(sy*canvas_w+sx)*4;data[i:i+4]=bytes(rgb(value))
 return hashlib.sha256(data).hexdigest()

def main():
 world_bytes={mid:(OUT/'marked/maps'/mid/'world.json').read_bytes() for mid in ('039','103')}
 worlds={mid:json.loads(raw) for mid,raw in world_bytes.items()}
 textures={t['source']:t for world in worlds.values() for t in world['textures'] if 'render_kind' in t}
 assert set(textures)=={'ob881.an','ob900.an','ob901.an','ob902.an'}
 cases=[]
 for name,t in textures.items():
  for background in (0x4208,0xffff):
   w,h=max(t['w'],1),max(t['h'],1)
   for label,x,y,cw,ch in [('full',0,0,w,h),('left-top',-7,-9,w,h),('right-bottom',7,9,w,h),('offscreen',w+1,h+1,w,h)]:
    cases.append(dict(name=name,label=label,background=background,rgb=rgb(background),x=x,y=y,w=cw,h=ch,
                      expected=expected(t,background,cw,ch,x,y)))
 report=dict(status='running',offline=True,actual_game_server=False,network_passthrough=False,errors=[],forbidden=[],pixels=[],scenes=[],fulfilled=[],browser_closed=False,source_start=source_hashes())
 loaded={str((OUT/'marked/maps'/mid/'world.json').resolve()):hashlib.sha256(raw).hexdigest() for mid,raw in world_bytes.items()}
 report['test_inputs_sha256']=dict(loaded)
 def record_file(path, source, body, url, dynamic=False):
  digest=hashlib.sha256(source).hexdigest();key=str(path.resolve())
  if key in loaded:assert loaded[key]==digest, 'loaded file changed: '+key
  loaded[key]=digest
  report['fulfilled'].append(dict(url=url,path=key,source_sha256=digest,body_sha256=hashlib.sha256(body).hexdigest(),dynamic_html=dynamic))
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
   try:
    report['browser_version']=browser.version
    page=browser.new_page(viewport={'width':1440,'height':1100},service_workers='block')
    page.on('pageerror',lambda e:report['errors'].append(str(e)))
    def route(r):
     u=urlsplit(r.request.url);name=unquote(u.path).lstrip('/') or 'index.html'
     if u.netloc!='t286.invalid' or r.request.method!='GET' or name.startswith('api/') or '..' in Path(name).parts:
      report['forbidden'].append(r.request.url);r.abort();return
     if name=='index.html':
      path=ROOT/'web/index.html';source=path.read_bytes()
      html=source.decode().replace('<script src="world-player.js">','<script src="maps/039/world-data.js"></script><script src="maps/103/world-data.js"></script><script src="world-player.js">')
      body=html.encode();record_file(path,source,body,r.request.url,dynamic=True)
      r.fulfill(content_type='text/html',body=body);return
     for base in (ROOT/'web',OUT/'marked',OUT/'current',CACHE):
      path=base/name
      if path.is_file():
       body=path.read_bytes();record_file(path,body,body,r.request.url)
       r.fulfill(content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream',body=body);return
     r.fulfill(status=404,body='missing local T286 fixture')
    page.route('**/*',route)
    page.goto('http://t286.invalid/?map=039')
    page.wait_for_function('!!window.worldPreview && !!window.gameplay')
    page.evaluate('worldPreview.setPaused(true)')
    observed=page.evaluate('''({textures,cases})=>{
     const result=[];for(const c of cases){const canvas=document.createElement('canvas');canvas.width=c.w;canvas.height=c.h;const ctx=canvas.getContext('2d');ctx.fillStyle=`rgb(${c.rgb.slice(0,3).join(',')})`;ctx.fillRect(0,0,c.w,c.h);
      const t=textures[c.name],o={x:c.x-t.dx,y:c.y-t.dy,texture:0,fade_enabled:false};MapObjectRenderer.validateWorld({textures:[t],objects:[o]});MapObjectRenderer.draw(ctx,null,o,t,{x:0,y:0},1);
      result.push(Array.from(ctx.getImageData(0,0,c.w,c.h).data));}return result;
    }''',dict(textures=textures,cases=cases))
    for c,raw in zip(cases,observed):
     got=hashlib.sha256(bytes(raw)).hexdigest();assert got==c['expected'],c
     report['pixels'].append({k:c[k] for k in ('name','label','background','expected')})
    # Capture the actual normal renderer dispatch, preserving all real XMP objects.
    page.evaluate('''()=>{window.mapDrawTrace=[];const draw=MapObjectRenderer.draw;MapObjectRenderer.draw=(ctx,atlas,o,t,camera,opacity)=>{mapDrawTrace.push({id:o.id,y:o.y,category:o.category,source:t.source,kind:t.render_kind||'ordinary'});return draw(ctx,atlas,o,t,camera,opacity)}}''')
    for mid,world in worlds.items():
     page.evaluate('id=>worldPreview.switchMap(id)',mid)
     for name in {t['source'] for t in world['textures'] if 'render_kind' in t}:
      scene=page.evaluate('''name=>{const w=worldPreview,d=w.data,o=d.objects.find(o=>d.textures[o.texture].source===name),t=d.textures[o.texture];w.sim.player.pos={x:o.x+t.dx+t.w/2,y:o.y+t.dy+t.h/2};for(const id of ['anchors','paths','collision'])document.getElementById(id).checked=false;mapDrawTrace.length=0;w.render();return {map:d.map,source:name,id:o.id,trace:mapDrawTrace,order:w.drawOrder}}''',name)
      assert any(row['id']==scene['id'] and row['kind']=='marked-rgb565-v1' for row in scene['trace']),scene
      ranks=[{2:0,0:1,1:2}[r['category']] for r in scene['trace']];assert ranks==sorted(ranks)
      for cat in (0,2):
       subset=[r for r in scene['trace'] if r['category']==cat]
       assert [r['y'] for r in subset]==sorted(r['y'] for r in subset)
      assert all(a['y']<=b['y'] for a,b in zip(scene['order'],scene['order'][1:]))
      back=[r for r in scene['trace'] if r['category']==2]
      self_order=[(r['y'],r['id']) for r in back];assert self_order==sorted(self_order)
      drawn={r['id'] for r in scene['trace']}
      assert [r['id'] for r in scene['trace'] if r['category']==1]==[o['id'] for o in world['objects'] if o['category']==1 and o['id'] in drawn]
      assert [r['id'] for r in scene['trace'] if r['category']==0]==[o['id'] for o in scene['order'] if isinstance(o['id'],int)]
      report['scenes'].append(scene)
      page.locator('#world').screenshot(path=str(OUT/f'browser-{mid}-{name}.png'))
    # Invalid selected map must fail before replacing current data; no RAF error storm.
    rejected=page.evaluate('''async()=>{const before=worldPreview.data;MAP_WORLDS.bad=structuredClone(before);const t=MAP_WORLDS.bad.textures.find(t=>t.render_kind);t.mirror=true;try{await worldPreview.switchMap('bad');return false}catch(e){return worldPreview.data===before&&e.message.includes('marked mirror')}}''')
    assert rejected
    assert not report['errors'],report['errors']
    assert not report['forbidden'],report['forbidden']
    report['status']='passed';report['pixel_comparisons']=len(cases);report['invalid_map_preserved_current']=True
   finally:
    browser.close();report['browser_closed']=not browser.is_connected()
 except BaseException as error:
  report['status']='failed';report['failure']={'type':type(error).__name__,'message':str(error)}
  raise
 finally:
  report['source_end']=source_hashes()
  report['source_hashes_stable']=report['source_start']==report['source_end']
  report['loaded_file_end']={path:hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).is_file() else None for path in loaded}
  report['loaded_files_stable']=loaded==report['loaded_file_end']
  if not report['source_hashes_stable'] or not report['loaded_files_stable']:report['status']='failed'
  (OUT/'browser-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 assert report['source_hashes_stable'] and report['loaded_files_stable'] and report['browser_closed']
 print(json.dumps({k:report[k] for k in ('status','pixel_comparisons','invalid_map_preserved_current','browser_version','browser_closed','source_hashes_stable','loaded_files_stable','errors','forbidden')}))

if __name__=='__main__':main()
