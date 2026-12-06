"""T086 actual offline Chrome; synthetic catalog/events, all API traffic blocked."""
import functools,hashlib,http.server,json,os,subprocess,threading
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from test_skills_browser import snapshot
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/shop-browser'
FILES=['web/shop-ui.js','web/live-connection.js','web/world-player.js','web/index.html','gateway/shop_session.py','gateway/standalone.py','tests/browser/test_shop_browser.py']
def main():
 OUT.mkdir(parents=True,exist_ok=True);hashes=lambda:{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in FILES}
 report={'status':'running','offline':True,'synthetic':True,'actual_game_server':False,'source_sha256':hashes(),'errors':[],'forbidden':[],'steps':[]}
 class Handler(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_GET(self):
   if urlsplit(self.path).path.startswith('/api/'):report['forbidden'].append(self.path);self.send_error(403)
   else:super().do_GET()
  def do_POST(self):report['forbidden'].append(self.path);self.send_error(403)
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'web')))
 threading.Thread(target=server.serve_forever,daemon=True).start();origin=f'http://127.0.0.1:{server.server_port}'
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
   try:
    page=browser.new_page(viewport={'width':1440,'height':1100});page.on('pageerror',lambda e:report['errors'].append(str(e)))
    def route(r):
     if r.request.method=='GET' and r.request.url.startswith(origin+'/') and not urlsplit(r.request.url).path.startswith('/api/'):r.continue_()
     else:report['forbidden'].append(r.request.url);r.abort()
    page.route('**/*',route);page.goto(origin+'/');page.wait_for_function('!!window.shopUI && !!worldPreview.live')
    seed=snapshot();seed['world']['map']=seed['map']='057';seed['world']['entities']={'5:7':{'key':'5:7','id':7,'kind':5,'resource':90,'cell':[100,104]}}
    seed['shop_capabilities']={'90':{'open':True,'map':'057','name':'普通道具商人'},'66':{'open':True,'map':'111','name':'杂货商人'}}
    seed['shop_session']={'pending':None,'catalog':None,'uncertain':False};seed['epoch']=86
    page.evaluate('''async seed=>{
     window.shopSeed=seed;await worldPreview.live.sync(seed,worldPreview.live.generation);worldPreview.setPaused(true);
     window.posts=[];worldPreview.live.post=async(path,obj)=>{posts.push({path,obj});return {status:'pending'}};
     window.emitShop=e=>worldPreview.live.event({id:worldPreview.live.lastId+1,epoch:86,...e});
     window.reply=()=>({npc:7,resource:90,mode:0,tax_ratio:137,revision:1,request_id:posts.at(-1).obj.request_id,items:[{slot:0,kind:2,resource:3704,base_price:5000},{slot:1,kind:255,resource:4294967295,base_price:4294967295}]});
     const badge=document.createElement('p');badge.textContent='T086 OFFLINE / SYNTHETIC · 本画面为离线合成目录，未连接游戏服务器';document.getElementById('shop-panel').prepend(badge);
    }''',seed)
    page.select_option('#shop-list','5:7');page.locator('#shop-open').click()
    assert page.evaluate("posts.length===1 && posts[0].path==='/api/shop/open' && posts[0].obj.expected_resource===90")
    page.evaluate("emitShop({type:'shop_session',state:{pending:{npc:7,resource:90,request_id:posts[0].obj.request_id,status:'pending',closed:false},catalog:null,uncertain:false},result:{status:'pending'}})")
    page.locator('#shop-close').click();assert page.evaluate("posts.length===2 && posts[1].path==='/api/shop/close'")
    page.evaluate("emitShop({type:'shop_session',state:{catalog:reply(),pending:null,uncertain:false},result:{request_id:posts[0].obj.request_id,status:'received'}})")
    assert page.locator('#shop-catalog').is_hidden()
    report['steps'].append('Actual buttons issue one synthetic read and local close; late received catalog cannot reopen hidden request')
    page.select_option('#shop-list','5:7');page.locator('#shop-open').click()
    page.evaluate("emitShop({type:'shop_session',state:{catalog:reply(),pending:null,uncertain:false},result:{request_id:posts[2].obj.request_id,status:'received'}})")
    assert page.locator('#shop-catalog').is_visible();assert page.locator('#shop-items').inner_text().find('4294967295')>=0
    assert page.locator('#shop-items div').count()==2
    page.evaluate("GAME_CATALOG.items[3704]={name:'<img src=x onerror=alert(1)>'};shopUI.paint()")
    assert page.locator('#shop-items img').count()==0
    assert '<img' in page.locator('#shop-items').inner_text()
    page.locator('#shop-panel').screenshot(path=str(OUT/'catalog-synthetic.png'))
    before=page.locator('#shop-items').inner_text()
    for epoch in (85,87):page.evaluate("epoch=>emitShop({type:'shop_session',epoch,state:{catalog:null,pending:null,uncertain:false}})",epoch)
    assert page.locator('#shop-items').inner_text()==before
    report['steps'].append('Current-stream catalog renders server rows, unknown kind and u32; text is literal; old/future epoch events ignored')
    page.locator('#shop-open').click();page.locator('#shop-close').click()
    assert page.evaluate('posts.length===5 && posts[3].obj.request_id===posts[4].obj.request_id')
    page.evaluate("emitShop({type:'shop_session',state:{catalog:reply(),pending:null,uncertain:false},result:{request_id:posts[3].obj.request_id,status:'received'}})")
    assert page.locator('#shop-catalog').is_hidden()
    report['steps'].append('T087 regression: replacing existing A with pending B then close before pending SSE binds B; late result stays hidden')
    page.evaluate("emitShop({type:'entity_removed',key:'5:7'})")
    assert page.locator('#shop-catalog').is_hidden();assert page.locator('#shop-open').is_disabled()
    page.evaluate("emitShop({type:'phase',phase:'reconnecting'})")
    assert page.locator('#shop-catalog').is_hidden()
    page.evaluate("async()=>{const seed=structuredClone(shopSeed);seed.epoch=87;await worldPreview.live.sync(seed,worldPreview.live.generation)}")
    assert page.evaluate('posts.length===5');assert page.locator('#shop-catalog').is_hidden()
    report['steps'].append('NPC removal hides invalid catalog; reconnect/new snapshot sends no automatic read or purchase')
    assert not report['errors'] and not report['forbidden'];assert hashes()==report['source_sha256']
    report.update(status='passed',browser=browser.version,api_requests=0,synthetic_posts=page.evaluate('posts'),source_hashes_stable=True)
   finally:browser.close()
 except BaseException as e:report.update(status='failed',error=str(e));raise
 finally:
  server.shutdown();server.server_close();report['limits']=['Synthetic directory only, not live9C or trade evidence','Original Windows shop rendering and native gestures not verified']
  (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:report.get(k) for k in ('status','api_requests','error')},ensure_ascii=False))
if __name__=='__main__':main()
