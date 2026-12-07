"""Actual offline Chrome on production quantity UI; synthetic profile/events only."""
import argparse
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from test_skills_browser import snapshot

ROOT=Path(__file__).resolve().parents[2]

def hashes():
    names=[p for p in (ROOT/'web').glob('*.js')]
    names += [ROOT/'web/index.html',Path(__file__),ROOT/'tests/browser/test_skills_browser.py']
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in names}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    out=args.output.resolve();assert out.is_relative_to(ROOT/'var') and not out.exists();out.mkdir()
    report=dict(status='running',offline=True,actual_browser=True,actual_game_server=False,synthetic=True,
        source_sha256_start=hashes(),commit_start=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        pageerrors=[],blocked_requests=[],api_network_requests=[],websocket_attempts=[],steps=[])
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            if urlsplit(self.path).path.startswith('/api/'):
                report['api_network_requests'].append(self.path);self.send_error(403)
            else:super().do_GET()
        def do_POST(self):report['api_network_requests'].append(self.path);self.send_error(403)
    class Server(http.server.ThreadingHTTPServer):request_queue_size=128
    server=Server(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'web')))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin=f'http://127.0.0.1:{server.server_port}'
    seed=snapshot();seed.update(epoch=547,map='111',shop_session=dict(pending=None,uncertain=False,catalog=dict(
        npc=2,mode=0,resource=66,revision=1,request_id='synthetic-catalog',tax_ratio=100,
        items=[dict(slot=0,kind=2,resource=3704,base_price=7),dict(slot=1,kind=2,resource=806,base_price=100),dict(slot=2,kind=2,resource=9999,base_price=10)])),
        shop_capabilities={'66':dict(open=True,map='111',name='离线合成商人',purchase_profiles={
            '3704':dict(item=3704,max_count=99,profile_id='TEST-ONLY-stack-v1',generation='ordinary-zero-v1'),
            '806':dict(item=806,max_count=1,profile_id='ordinary-806-v1',generation='ordinary-zero-v1')})})
    seed['world'].update(map='111',shop_operation=None,entities={'5:2':dict(key='5:2',id=2,kind=5,resource=66,cell=[175,120])})
    seed['world']['player'].update(name='OFFLINE / SYNTHETIC',gold=1000,cell=[176,116]);seed['latest'][0].update(cell=[176,116],target=[176,116])
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True,args=['--disable-background-networking','--disable-component-update','--no-first-run'])
            try:
                report['browser']=browser.version
                context=browser.new_context(viewport=dict(width=1440,height=1100),service_workers='block')
                def route(r):
                    if r.request.method=='GET' and r.request.url.startswith(origin+'/') and not urlsplit(r.request.url).path.startswith('/api/'):r.continue_()
                    else:report['blocked_requests'].append(dict(url=r.request.url,method=r.request.method));r.abort()
                context.route('**/*',route);context.route_web_socket('**/*',lambda ws:(report['websocket_attempts'].append(ws.url),ws.close()))
                page=context.new_page();page.on('pageerror',lambda e:report['pageerrors'].append(str(e)))
                page.goto(origin+'/');page.wait_for_function('!!window.shopUI && !!worldPreview.live && !!window.gameplay')
                page.evaluate('''async seed=>{
                  const d=MAP_WORLDS[seed.map];
                  seed.world.map_collision={schema:1,status:'active',map:seed.map,epoch:seed.epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:d.region_metadata.source_sha256['map/'+seed.map+'.xmp'],width:256,height:256,flags_b64:d.flags_b64,metadata_b64:d.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE};
                  window.syntheticPosts=[];window.syntheticRefreshes=0;window.syntheticMode='pending';window.seed=seed;
                  worldPreview.live.post=async(path,body)=>{syntheticPosts.push({path,body:structuredClone(body)});if(path!=='/api/shop/buy')throw Error('unexpected command');if(syntheticMode==='unknown')throw Error('offline synthetic disconnect');return {status:'pending'}};
                  worldPreview.live.refresh=async()=>{syntheticRefreshes++};
                  window.resetSynthetic=async()=>{await worldPreview.live.sync(structuredClone(seed),worldPreview.live.generation);worldPreview.setPaused(true)};
                  window.assetString=()=>JSON.stringify([gameplay.world.inventory,gameplay.world.player.gold]);
                  window.emitSynthetic=patch=>worldPreview.live.event({id:worldPreview.live.lastId+1,epoch:worldPreview.live.epoch,...patch});
                  await resetSynthetic();
                  const note=document.createElement('p');note.textContent='T547 OFFLINE / SYNTHETIC · 无游戏连接；堆叠商品仅测试fixture';document.getElementById('shop-panel').prepend(note);
                }''',seed)
                page.locator('[data-panel-target="shop-panel"]').click()
                initial=page.evaluate('assetString()')
                rows=page.locator('#shop-items > div');assert rows.count()==3 and page.locator('#shop-items button').count()==2
                assert '尚未开放' in rows.nth(2).inner_text()
                def choose(slot):rows.nth(slot).get_by_role('button',name='选择购买').click()
                choose(1);assert page.locator('#shop-buy-quantity').is_disabled();page.locator('#shop-buy-cancel').click()
                choose(0);q=page.locator('#shop-buy-quantity');q.fill('3');assert '费用21 GP' in page.locator('#shop-confirmation-detail').inner_text()
                page.locator('#shop-buy-cancel').click();assert page.evaluate('syntheticPosts.length')==0
                report['steps'].append('Production panel: unknown row unavailable, nonstack quantity fixed, stack quantity3 quote21GP; local cancel zero commands.')
                choose(0);q.fill('0');assert page.locator('#shop-buy-confirm').is_disabled();q.fill('100');assert page.locator('#shop-buy-confirm').is_disabled();q.fill('3')
                page.locator('#shop-panel').screenshot(path=str(out/'01-quantity-offline.png'))
                page.locator('#shop-buy-confirm').click();page.wait_for_function('syntheticPosts.length===1');assert page.locator('#shop-buy-confirm').is_disabled()
                command=page.evaluate('syntheticPosts[0]');body=command['body'];assert command['path']=='/api/shop/buy'
                assert body==dict(epoch=547,request_id=body['request_id'],npc_key='5:2',expected_resource=66,revision=1,slot=0,expected=dict(kind=2,resource=3704,base_price=7,tax_ratio=100,quantity=3,total=21,profile_id='TEST-ONLY-stack-v1'))
                assert page.evaluate('assetString()')==initial
                page.evaluate('''id=>emitSynthetic({type:'shop_operation',operation:{kind:'shop_purchase',request_id:id,item:3704,quantity:3,unit_price:7,total_price:21,profile_id:'TEST-ONLY-stack-v1',gold_before:1000,expected_gold_after:979,inventory_observed:true,gold_observed:true,gold_received:true,slot:0,status:'confirmed',epoch:547}})''',body['request_id'])
                assert '服务器已确认购买' in page.locator('#shop-purchase-status').inner_text()
                assert page.evaluate('assetString()')==initial
                report['steps'].append('One exact synthetic quantity3 request; pending and terminal receipt do not mutate projected inventory or gold.')
                page.evaluate('async()=>{await resetSynthetic()}');choose(0)
                page.evaluate("()=>{shopUI.world.inventory.pocket=Object.fromEntries(Array.from({length:80},(_,slot)=>[String(slot),{slot,item:3704,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}]));shopUI.paint()}")
                assert page.locator('#shop-buy-confirm').is_disabled() and page.evaluate('syntheticPosts.length')==1
                assert '至少一个空背包槽' in page.locator('#shop-quantity-status').inner_text()
                report['steps'].append('Native one-row checkout: full synthetic80-slot pocket disables purchase even with merge capacity; zero additional command.')
                page.evaluate("async()=>{await resetSynthetic();syntheticMode='unknown'}");choose(0);q.fill('2');page.locator('#shop-buy-confirm').click()
                page.wait_for_function('syntheticRefreshes===1 && shopUI.buyFlight===null')
                assert page.evaluate('syntheticPosts.length')==2 and page.evaluate('assetString()')==initial
                assert '不会自动重发' in page.locator('#shop-purchase-status').inner_text()
                page.locator('#shop-panel').screenshot(path=str(out/'02-unknown-offline.png'))
                report['steps'].append('Separate quantity2 synthetic unknown result triggers one read-only refresh, no retry and no local asset mutation.')
                report['synthetic_posts']=page.evaluate('syntheticPosts');report['synthetic_refreshes']=page.evaluate('syntheticRefreshes')
                assert not any(report[k] for k in ('pageerrors','blocked_requests','api_network_requests','websocket_attempts'))
                report['source_sha256_end']=hashes();assert report['source_sha256_start']==report['source_sha256_end']
                report['commit_end']=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();assert report['commit_start']==report['commit_end']
                report.update(status='passed',api_requests=0,source_hashes_stable=True,limits=['No live purchase, packet ACK, persistence or Windows visual-parity claim.','3704 capability and all receipts are synthetic fixtures, not production approval.'])
            finally:browser.close()
    except BaseException as e:
        report.update(status='failed',error=str(e));raise
    finally:
        server.shutdown();server.server_close();(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({k:report.get(k) for k in ('status','api_requests','error')},ensure_ascii=False))

if __name__=='__main__':main()
