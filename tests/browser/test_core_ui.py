"""Offline Chrome core UI projection only; synthetic authority, no game session."""
import functools,http.server,threading,json,os,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/core-ui';OUT.mkdir(parents=True,exist_ok=True)
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'web')))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
  page=browser.new_page(viewport={'width':1440,'height':1100});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{server.server_port}/');page.wait_for_function('!!window.gameplay')
  page.evaluate('''()=>{
   window.corePosts=[];gameplay.v={camera:worldPreview.camera,remoteActors:new Map(),live:{ready:true,epoch:7,pending:new Set(),motion:new Map([[0,{cell:[10,10],target:[10,10],position_valid:true}]]),post:async(path,obj)=>{corePosts.push({path,obj});return {kind:'pickup_core',request_id:obj.request_id,drop:obj.expected,status:'pending'}}},sim:{player:{cell:{x:10,y:10},route:[]}}};
   gameplay.sync({player:{hp:10,max_hp:10,entity_id:22},pets:{},pets_snapshot_complete:true,inventory:{pocket:{},equipment:{}},entities:{},drops:{4:{id:4,kind:1,resource:419,variant:0,cell:[10,10],generation:1,received_ms:0}},pickup_pending:{},inventory_operation:null,combat:{}});
  }''')
  page.select_option('#drop-list','4');assert page.locator('#drop-pickup').is_enabled();page.locator('#drop-pickup').click()
  page.wait_for_function('corePosts.length===1');posts=page.evaluate('corePosts')
  assert posts[0]['path']=='/api/core/pickup' and posts[0]['obj']['expected']['variant']==0
  assert page.locator('#pet-pocket-grid > *').count()==20
  assert page.locator('#pet-pocket-count').inner_text()=='宠物口袋 0/20（只读）'
  page.evaluate("gameplay.event({type:'pickup',drop_id:4,drop_kind:1,actor:'3:22'})")
  assert page.evaluate('gameplay.world.inventory_operation.status')=='pending'
  page.evaluate("gameplay.event({type:'pet',pet:{storage:1,slot:3,resource:419,name:'<img src=x onerror=alert(1)>',variant:0,hp:100,max_hp:100}})")
  assert page.locator('#pet-pocket-count').inner_text()=='宠物口袋 1/20（只读）'
  assert page.locator('#pet-pocket-grid img').count()==0
  page.evaluate("gameplay.event({type:'inventory_operation',operation:{...gameplay.world.inventory_operation,status:'confirmed'}})")
  assert '已确认取得核心' in page.locator('#battle-status').inner_text()
  page.locator('#pet-pocket-grid').screenshot(path=str(OUT/'pocket.png'))
  page.evaluate("gameplay.event({type:'phase',phase:'reconnecting'})")
  assert page.locator('#drop-pickup').is_disabled();assert len(page.evaluate('corePosts'))==1
  assert not errors,errors
  report={'status':'passed','actual_game_server':False,'synthetic_pet_record':True,'real_browser':True,'posts':posts,'twenty_readonly_slots':True,'raw87_does_not_confirm':True,'literal_pet_name_no_html':True,'phase_invalidates':True,'js_errors':errors,
   'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['web/gameplay-ui.js','web/index.html',str(Path(__file__).relative_to(ROOT))]}}
  (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:report[k] for k in ('status','actual_game_server','real_browser','raw87_does_not_confirm')}));browser.close()
finally:server.shutdown();server.server_close()
