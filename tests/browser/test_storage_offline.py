"""T468 actual Chrome, normal page warehouse controls, synthetic authority only."""
import argparse,hashlib,http.server,json,os,subprocess,threading,traceback
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from experience_controls import SOURCE,front,close
ROOT=Path(__file__).resolve().parents[2]

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();out=Path(args.output)
 if out.exists():raise ValueError('Output already exists')
 out.mkdir(parents=True)
 sources=['web/index.html','web/storage-ui.js','web/world-player.js','web/live-connection.js','tests/browser/test_storage_offline.py',SOURCE]
 report={'status':'running','actual_game_server':False,'synthetic_authority':True,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in sources},'checks':[],'errors':[],'requests':[],'http_sources':{}}
 class Handler(http.server.SimpleHTTPRequestHandler):
  def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT/'web'),**kw)
  def log_message(self,*a):pass
  def do_POST(self):self.send_error(403)
  def copyfile(self,source,target):
   data=source.read();report['http_sources'][urlsplit(self.path).path]=hashlib.sha256(data).hexdigest();target.write(data)
 class Server(http.server.ThreadingHTTPServer):
  request_queue_size=128
 server=Server(('127.0.0.1',0),Handler)
 if server.server_port==18800:
  server.server_close();raise RuntimeError('Forbidden gateway port')
 worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
 origin=f'http://127.0.0.1:{server.server_port}'
 report.update(actual_browser=False,cleanup={},synthetic_transport='Playwright routes fulfill only the five fixture requests')
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
   report.update(browser=browser.version,actual_browser=True)
   page=browser.new_page(viewport={'width':1440,'height':1000},service_workers='block');page.on('pageerror',lambda e:report['errors'].append(str(e)))
   page.route_web_socket('**/*',lambda ws:(report['errors'].append('Unexpected WebSocket'),ws.close()))
   page.on('console',lambda m:report['errors'].append(m.text[:1000]) if m.type=='error' and len(report['errors'])<20 else None)
   def route(r):
    path=urlsplit(r.request.url).path
    if r.request.url.startswith(origin+'/') and r.request.method=='GET' and not path.startswith('/api/'):
     r.continue_()
    elif r.request.url in {origin+'/api/storage/'+action for action in ('open','detail','quote','item','close')} and r.request.method=='POST':
     obj=r.request.post_data_json;report['requests'].append({'path':path,'body':obj});r.fulfill(status=200,content_type='application/json',body=json.dumps({'status':'pending','request_id':obj.get('request_id')}))
    else:report['errors'].append('Unexpected request '+r.request.method+' '+path);r.abort()
   page.route('**/*',route);page.goto(origin+'/',wait_until='domcontentloaded');page.wait_for_function('!!window.storageUI&&!!window.selfEvasionUI || document.getElementById("status").textContent.startsWith("资源加载失败")');report['startup_status']=page.locator('#status').inner_text();assert page.evaluate('!!window.selfEvasionUI') and not report['errors'],report['startup_status']
   page.evaluate('''async()=>{
    const banner=document.createElement('p');banner.textContent='T468 离线合成仓库状态 · 无真实游戏连接';document.getElementById('storage-panel').prepend(banner);
    const {live,data}=worldPreview,epoch=468,map='057',cell=[72,81],now=performance.now();
    const w={map,clock:{server_tick:1,received_ms:now,source:'map_entry'},
     player:{entity_id:9,type:0,name:'SYNTHETIC T468',level:7,hp:16,max_hp:20,mp:8,max_mp:12,appearance:0,budget:4,gold:9000},
     inventory:{pocket:{},equipment:{}},entities:{'5:7':{key:'5:7',kind:5,id:7,resource:84,cell:[72,82],budget:0}},
     drops:{},pickup_pending:{},combat:{target:null},pets:{},pet_roster_revision:1,pets_snapshot_complete:true,skills:[],skills_snapshot_complete:true,skill_points:0,
     map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,
      map_sha256:data.region_metadata.source_sha256['map/057.xmp'],width:data.width,height:data.height,
      flags_b64:data.flags_b64,metadata_b64:data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE}};
    await live.sync({map,world:w,epoch,entry_generation:1,ready:true,phase:'online',mode:'standalone',metrics:[],delay_ms:0,last_event_id:0,
     latest:[{slot:0,generation:0,motion_revision:0,position_valid:true,cell,target:cell,budget:4,deadline:0,received_ms:now}],
     storage_capabilities:{84:{map:'057',open:true,item_ids:[5904]}},storage_session:{closed:true}},live.generation);
    worldPreview.setPaused(true);
    window.storageFixture={session_id:'fixture',generation:1,npc_key:'5:7',resource:84,closed:false,pending:null,uncertain:false,state:{complete:true,revision:1,catalog:{unowned:0,item_capacity:20,pet_capacity:20,pets:{},items:{3:{slot:3,item:5904,count:1}},stored_gold:0},item_details:{}}};
   }''')
   front(page,'storage-panel');page.locator('#storage-list').select_option('5:7');page.locator('#storage-open').click()
   page.wait_for_function('storageUI.flight!==null');page.wait_for_timeout(100)
   assert len(report['requests'])==1 and report['requests'][0]['path']=='/api/storage/open'
   assert page.locator('#storage-open').is_disabled()
   report['checks'].append('Normal warehouse panel sends one open; pending HTTP cannot unlock')
   page.evaluate("storageFixture.session_id=storageUI.flight? 'fixture':'fixture';storageUI.event({type:'storage_session',epoch:468,state:storageFixture})")
   page.locator('#storage-items button').first.click();page.wait_for_timeout(100)
   assert report['requests'][-1]['path']=='/api/storage/detail' and report['requests'][-1]['body']['expected']=={'item':5904,'count':1}
   page.evaluate('''()=>{storageFixture.state.revision=2;storageFixture.state.item_details[3]={slot:3,item:5904,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};storageUI.event({type:'storage_session',epoch:468,state:storageFixture})}''')
   assert '详情已同步' in page.locator('#storage-items').inner_text();report['checks'].append('Summary selection requests current revision; full detail displayed only after authority')
   page.locator('#storage-quote').click();page.wait_for_timeout(100)
   assert report['requests'][-1]['path']=='/api/storage/quote'
   page.evaluate("storageFixture.quote={current_state:1,price:20000};storageUI.event({type:'storage_session',epoch:468,state:storageFixture})")
   assert '20000 GP' in page.locator('#storage-price').inner_text()
   page.screenshot(path=str(out/'warehouse.png'))
   before=len(report['requests']);page.locator('#storage-items button').last.click();assert page.locator('#storage-confirmation').is_visible();page.locator('#storage-cancel').click();assert len(report['requests'])==before
   page.locator('#storage-items button').last.click();page.locator('#storage-confirm').click();page.wait_for_timeout(100)
   request=report['requests'][-1];assert request['path']=='/api/storage/item' and request['body']['direction']=='withdraw' and request['body']['quantity']==1
   assert page.locator('#storage-items button').last.is_disabled()
   close(page,'storage-panel');front(page,'storage-panel')
   assert page.locator('#storage-items button').last.is_disabled() and len(report['requests'])==4
   report['checks'].append('Hiding and reopening via the system menu keeps the unresolved withdrawal locked and sends no duplicate request')
   page.evaluate('(id)=>storageUI.event({type:"storage_operation",epoch:468,operation:{kind:"storage_item",request_id:id,epoch:468,status:"confirmed"}})',request['body']['request_id'])
   assert '变更已确认' in page.locator('#storage-operation-status').inner_text()
   report['checks'].append('Actual withdraw controls: preview cancel zero POST, explicit confirm one POST, only synthetic receipt unlocks')
   page.locator('#storage-close').click();page.wait_for_timeout(100)
   assert report['requests'][-1]['path']=='/api/storage/close'
   page.evaluate("storageFixture.closed=true;storageUI.event({type:'storage_session',epoch:468,state:storageFixture})")
   assert page.locator('#storage-content').is_hidden();assert len(report['requests'])==5
   report['checks'].append('Quote displays server price; explicit close hides; one explicitly confirmed synthetic item request; no actual game connection')
   page.evaluate("storageUI.event({type:'phase',epoch:469,phase:'reconnecting'})")
   assert page.locator('#storage-content').is_hidden();assert not report['errors']
   report['checks'].append('Connection change clears interactive warehouse state')
   browser.close();report['cleanup']['browser_closed']=not browser.is_connected();report['status']='passed'
 except Exception:
  report['status']='failed';report['failure']=traceback.format_exc();raise
 finally:
  server.shutdown();server.server_close();worker.join(5);report['cleanup']['server_closed']=not worker.is_alive()
  report['source_hashes_stable']=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==digest for n,digest in report['source_sha256'].items())
  if not report['source_hashes_stable'] or not all(report['cleanup'].values()):report['status']='failed'
  (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 assert report['status']=='passed', 'Storage test source changed or cleanup failed'
 print(json.dumps({'status':report['status'],'checks':len(report['checks']),'output':str(out)},ensure_ascii=False))
if __name__=='__main__':main()
