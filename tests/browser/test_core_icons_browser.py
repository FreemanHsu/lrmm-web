"""Offline Chrome rendering of original core/portrait assets; no game traffic."""
import functools,http.server,threading,json,os,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/core-icons-browser';OUT.mkdir(parents=True,exist_ok=True)
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'web')))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
  page=browser.new_page(viewport={'width':1280,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{server.server_port}/');page.wait_for_function('window.gameplay?.coreIcons?.ready')
  page.evaluate('''()=>{
   gameplay.v={camera:worldPreview.camera,remoteActors:new Map(),live:{ready:true,epoch:7,pending:new Set()},sim:{player:{cell:{x:10,y:10},route:[]}}};
   const pets={};[[543,0],[419,1],[2034,1],[2035,0]].forEach(([resource,variant],slot)=>pets[`1:${slot}`]={storage:1,slot,resource,variant,record91:0,name:'测试核心',hp:100,max_hp:200});
   gameplay.sync({player:{hp:10,max_hp:10,entity_id:22},pets,pets_snapshot_complete:true,inventory:{pocket:{},equipment:{}},entities:{},drops:{},pickup_pending:{},inventory_operation:null,combat:{}});
  }''')
  assert page.locator('#pet-pocket-grid > *').count()==20
  assert page.locator('#pet-pocket-grid canvas').count()==4
  page.locator('#pet-pocket-grid [data-slot="1"]').click()
  assert page.locator('#pet-detail canvas').count()==1
  check=page.evaluate('''()=>{
   const pixels=selector=>{const c=document.querySelector(selector);return [...c.getContext('2d').getImageData(0,0,c.width,c.height).data].filter((_,i)=>i%4===3).filter(x=>x).length};
   const channel=selector=>{const c=document.querySelector(selector),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let rgb=[0,0,0];for(let i=0;i<d.length;i+=4)if(d[i+3])for(let j=0;j<3;j++)rgb[j]+=d[i+j];return rgb};
   return {pocket_pixels:pixels('#pet-pocket-grid [data-slot="1"] canvas'),portrait_pixels:pixels('#pet-detail canvas'),red:channel('#pet-pocket-grid [data-slot="1"] canvas'),blue:channel('#pet-pocket-grid [data-slot="2"] canvas'),cache:gameplay.coreIcons._cache.size,native_size:[...document.querySelectorAll('#pet-pocket-grid canvas,#pet-detail canvas')].every(c=>c.getBoundingClientRect().width===c.width&&c.getBoundingClientRect().height===c.height)};
  }''')
  assert check['native_size'], 'Global world canvas CSS must not stretch icons'
  assert check['pocket_pixels']>0 and check['portrait_pixels']>0
  assert check['red'][0]>0 and check['red'][1:]==[0,0]
  assert check['blue'][2]>0 and check['blue'][:2]==[0,0]
  page.locator('#pet-pocket-grid').screenshot(path=str(OUT/'pocket.png'))
  page.locator('#pet-detail').screenshot(path=str(OUT/'portrait.png'))
  for slot in (0,1,2,3)*5:page.locator(f'#pet-pocket-grid [data-slot="{slot}"]').click()
  assert page.evaluate('gameplay.petIconNodes.length')==5
  page.evaluate("gameplay.event({type:'phase',phase:'reconnecting',epoch:7})")
  assert page.locator('#pet-pocket-grid canvas').count()==0 and page.locator('#pet-detail canvas').count()==0
  assert not errors,errors
  result={'status':'passed','actual_game_server':False,'synthetic_pet_records':True,'original_resources':True,'real_browser':True,'checks':check,'old_world_cleared':True,'js_errors':errors,'limitations':['No Windows live screenshot comparison','Original random sequence/cadence unverified'],'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['web/core-icons.js','web/gameplay-ui.js','web/index.html',str(Path(__file__).relative_to(ROOT))]}}
  (OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result));browser.close()
finally:server.shutdown();server.server_close()
