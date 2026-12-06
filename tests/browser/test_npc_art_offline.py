"""T208 actual Chrome, normal page and synthetic NPC pixels; zero game API."""
import argparse
import functools
import hashlib
import http.server
import json
from pathlib import Path
import threading
from datetime import datetime, timezone
from test_hair_avatar_offline import ROOT, CHROME, static_files, request_kind

PIXELS = """async()=>{
 const pack=window.NPC_ASSETS['npc:383'],im=new Image();im.src=pack.atlas;await im.decode();
 const atlas=document.createElement('canvas');atlas.width=im.width;atlas.height=im.height;
 atlas.getContext('2d').drawImage(im,0,0);const pixels=atlas.getContext('2d').getImageData(0,0,im.width,im.height).data;
 const canvas=document.createElement('canvas');canvas.width=320;canvas.height=240;canvas.style='width:320px;height:240px;image-rendering:pixelated';
 const ctx=canvas.getContext('2d',{willReadFrequently:true});
 const ui=Object.create(window.GameplayUI.prototype);Object.assign(ui,{actorAssets:{'npc:383':pack},images:{'npc:383':im},ctx,v:{camera:{x:0,y:0}},attacks:new Map()});
 const checks=[];
 for(const elapsed of [0,149,150,299,300,449,450,599,600,3599,3600,3749,3750,7200])for(const direction of [0,7]){
  ctx.clearRect(0,0,320,240);if(!ui.sprite(383,{pos:{x:150,y:175},elapsed,direction},0,'5:0',5))throw Error('NPC failed to draw');
  const actual=ctx.getImageData(0,0,320,240).data,expected=new Uint8ClampedArray(actual.length);
  const t=elapsed%3600,index=t<600?Math.floor(t/150):0,texture=pack.textures.find(x=>x.parts[0].frame===index);
  for(let y=0;y<texture.h;y++)for(let x=0;x<texture.w;x++){
   const source=((texture.sy+y)*im.width+texture.sx+x)*4,target=((175+texture.dy+y)*320+150+texture.dx+x)*4;
   expected.set(pixels.subarray(source,source+4),target);
  }
  let different=0;for(let i=0;i<actual.length;i++)if(actual[i]!==expected[i])different++;
  if(different)throw Error('NPC pixels differ');checks.push({elapsed,direction,source_frame:index,different_bytes:different});
 }
 const section=document.createElement('section');section.id='t208-offline';section.style='background:#14272c;color:white;padding:16px';
 const label=document.createElement('h2');label.textContent='OFFLINE / SYNTHETIC — NPC383 原资源显示';label.style='background:#8b2635;padding:8px';section.append(label,canvas);document.body.append(section);
 return {checks,atlas_width:im.width,atlas_height:im.height,empty_pet_confirm_disabled:document.getElementById('pet-summon-confirm').disabled,npc_profile:pack.profile};
}"""

def run(output):
    output=Path(output).absolute()
    if output.parent != ROOT/'var' or output.exists() or not output.name.startswith('t208-npc-browser-'):
        raise ValueError('Expected fresh dedicated output')
    files=static_files();allowed={'/'+str(p.relative_to(ROOT/'web')) for p in files}|{'/'}
    sources=files+[Path(__file__).resolve(),ROOT/'tools/build_npc_assets.py',ROOT/'tools/research_npc_art.py',ROOT/'tests/browser/test_hair_avatar_offline.py']
    hashes=lambda:{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    report={'tool':'T208','status':'running','actual_game_server':False,'synthetic':True,'started_utc':datetime.now(timezone.utc).isoformat(),'source_sha256_start':hashes(),'blocked':[],'page_errors':[],'console_errors':[],'websockets':[]}
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=ROOT/'web'))
    if server.server_port==18800:server.server_close();raise ValueError('Gateway port forbidden')
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();origin=f'http://127.0.0.1:{server.server_port}'
    output.mkdir()
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=CHROME,headless=True)
            try:
                report['browser']=browser.version
                context=browser.new_context(viewport={'width':1280,'height':900},service_workers='block')
                def route(r):
                    if request_kind(r.request.method,r.request.url,origin,allowed)=='static':r.continue_()
                    else:report['blocked'].append({'method':r.request.method,'url_kind':'non-static'});r.abort()
                context.route('**/*',route)
                context.route_web_socket('**/*',lambda ws:(report['websockets'].append('blocked'),ws.close()))
                page=context.new_page();page.on('pageerror',lambda e:report['page_errors'].append(type(e).__name__))
                page.on('console',lambda m:report['console_errors'].append('error') if m.type=='error' else None)
                page.goto(origin+'/index.html',wait_until='networkidle');report['pixels']=page.evaluate(PIXELS)
                assert report['pixels']['empty_pet_confirm_disabled']
                page.locator('#t208-offline').screenshot(path=str(output/'npc-offline.png'))
                report['screenshot_sha256']=hashlib.sha256((output/'npc-offline.png').read_bytes()).hexdigest()
                assert not any(report[k] for k in ('blocked','page_errors','console_errors','websockets'))
                report['source_sha256_end']=hashes();assert report['source_sha256_start']==report['source_sha256_end']
                report['status']='passed'
            finally:browser.close()
    except Exception as error:
        report['status']='failed';report['error_type']=type(error).__name__
    finally:
        server.shutdown();server.server_close();thread.join(5)
        report['finished_utc']=datetime.now(timezone.utc).isoformat();report['local_server_closed']=not thread.is_alive()
        (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('status','blocked','page_errors','console_errors','local_server_closed')}))
    return 0 if report['status']=='passed' else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True)
    raise SystemExit(run(parser.parse_args().output))
