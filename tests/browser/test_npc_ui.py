"""Offline Chrome UI projection test; synthetic menu data, no game connection."""
import functools,http.server,threading,json,os,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/npc-ui';OUT.mkdir(parents=True,exist_ok=True)
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'web')))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
  page=browser.new_page(viewport={'width':1440,'height':1200});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{server.server_port}/');page.wait_for_function('!!window.npcUI')
  page.evaluate('''()=>{
   window.npcPosts=[];
   npcUI.v={live:{ready:true,epoch:7,post:async(path,obj)=>{npcPosts.push({path,obj});return {status:'pending'}}}};
   npcUI.sync({world:{entities:{'5:3':{key:'5:3',kind:5,id:3,resource:281,cell:[12,13]}}},npc_capabilities:{281:{open:true,choices:[]}},npc_session:{}});
  }''')
  page.select_option('#npc-list','5:3');page.locator('#npc-open').click()
  posts=page.evaluate('npcPosts');assert len(posts)==1 and posts[0]['obj']['npc_key']=='5:3' and posts[0]['obj']['expected_resource']==281
  page.evaluate('''()=>npcUI.event({type:'npc_session',state:{dialog:{npc:3,resource:281,revision:1,request_id:'npc-test',text:'<img src=x onerror=alert(1)>@@正文',text_encoding_valid:true,options:[{id:256,text:'下一页@仍是同一选项',text_encoding_valid:true},{id:0,text:'未确认分支'}]},pending:null},result:{status:'received'}})''')
  assert page.locator('#npc-text').inner_text()=='<img src=x onerror=alert(1)>\n\n正文'
  assert page.locator('#npc-text img').count()==0
  assert page.locator('#npc-options button').nth(0).inner_text()=='下一页\n仍是同一选项'
  assert page.locator('#npc-options button').count()==2
  assert page.locator('#npc-options button').nth(0).is_disabled() and page.locator('#npc-options button').nth(1).is_disabled()
  page.locator('#npc-close').click();posts=page.evaluate('npcPosts')
  assert posts[-1]['path']=='/api/npc/close' and posts[-1]['obj']['request_id']=='npc-test'
  # A synthetic approved branch verifies ID projection, without modifying real policy.
  page.evaluate('npcUI.capabilities[281].choices=[256];npcUI.paint()')
  page.locator('#npc-options [data-choice="256"]').click();posts=page.evaluate('npcPosts')
  assert posts[-1]['obj']['choice']==256 and posts[-1]['obj']['revision']==1
  page.locator('#npc-dialog').screenshot(path=str(OUT/'menu.png'))
  page.evaluate("npcUI.event({type:'phase',phase:'reconnecting'})")
  assert page.locator('#npc-dialog').is_hidden() and page.locator('#npc-open').is_disabled()
  assert not errors,errors
  report={'status':'passed','actual_game_server':False,'real_browser':True,'synthetic_post_intents':posts,'literal_text_no_html':True,'unreviewed_choices_disabled':True,'phase_clears_menu':True,'js_errors':errors,
          'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['web/npc-ui.js','web/world-player.js','web/index.html']}}
  (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','actual_game_server','real_browser','literal_text_no_html','unreviewed_choices_disabled','phase_clears_menu']}))
  browser.close()
finally:server.shutdown();server.server_close()
