"""T276 bounded offline browser check. All page traffic fulfilled from local files.

Synthetic state only; no gateway, login, movement POST, service POST or journal.
"""
import ast
import hashlib
import json
import mimetypes
import sys
from pathlib import Path
from urllib.parse import urlsplit, unquote
from playwright.sync_api import sync_playwright, TimeoutError as BrowserTimeout

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'var/t276-current-browser'
OUT.mkdir(exist_ok=True)
ORIGIN = 'http://127.0.0.1:18776'
CANDIDATE = True  # This regression now tests the integrated production source.
tree = ast.parse((ROOT/'tests/browser/test_pet_revive_offline.py').read_text())
constants = {n.targets[0].id:ast.literal_eval(n.value) for n in tree.body
             if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
             and n.targets[0].id in ('GUARD_JS','SETUP_JS')}
report = dict(synthetic=True, actual_game_server=False, actual_network=False,
              checks=[], blocked=[], page_errors=[], static_sha256={})

def route(r):
    u=urlsplit(r.request.url)
    p=(ROOT/'web'/('index.html' if u.path=='/' else unquote(u.path).lstrip('/'))).resolve()
    if r.request.method!='GET' or u.scheme+'://'+u.netloc!=ORIGIN or not p.is_relative_to(ROOT/'web') or not p.is_file() or p.suffix not in ('.html','.css','.js','.json','.png','.jpg','.webp','.wav'):
        report['blocked'].append(dict(method=r.request.method,path=u.path));r.abort();return
    raw=p.read_bytes()
    report['static_sha256'][str(p.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
    r.fulfill(status=200,body=raw,content_type=mimetypes.guess_type(p)[0] or 'application/octet-stream')

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
    try:
        context=browser.new_context(service_workers='block')
        context.route('**/*',route)
        context.route_web_socket('**/*',lambda ws:ws.close())
        context.add_init_script(constants['GUARD_JS'])
        page=context.new_page();page.set_default_timeout(10000)
        page.on('pageerror',lambda e:report['page_errors'].append(type(e).__name__))
        page.goto(ORIGIN+'/');page.wait_for_function('()=>!!window.petReviveUI&&!!window.gameplay&&!!window.worldPreview')
        page.evaluate(constants['SETUP_JS'],dict(tax=125))
        result=page.evaluate("""async()=>{
          const h=__t232, live=h.live, checks=[];
          const predicate=v=>petReviveUI.world===gameplay.world&&worldPreview.live.epoch===v.epoch&&petReviveUI.world.entities[v.key]?.resource===28;
          function sample(name,key='5:7'){
            const row={name,ready:live.ready,epoch:live.epoch,bound_epoch:petReviveUI.boundEpoch,
              revive_world:!!petReviveUI.world,gameplay_world:!!gameplay.world,
              shared_world:petReviveUI.world===gameplay.world,
              preview_world:petReviveUI.world===worldPreview.liveWorld,
              resource:petReviveUI.world?.entities?.[key]?.resource??null,
              predicate:!!predicate({epoch:live.epoch,key})};checks.push(row);return row;
          }
          await h.seed();h.check(sample('normal full snapshot').predicate,'snapshot predicate');
          // Snapshot without resource28, followed by production entity dispatch.
          const state=h.state(276);delete state.world.entities['5:7'];
          await h.snapshot(state);h.check(!sample('before delayed NPC').predicate,'absent NPC');
          await live.event({id:++h.eventId,epoch:276,type:'entity',entity:{key:'5:6',id:6,kind:5,resource:28,cell:[119,108]}});
          h.check(sample('delayed NPC production dispatch','5:6').predicate,'delayed predicate');
          // Production ACK dispatch only: no move command or network POST.
          for(const [i,cell,target] of [[1,[93,111],[99,108]],[2,[99,108],[105,108]],[3,[105,108],[107,108]]]){
            await live.event({id:++h.eventId,epoch:276,type:'update',slot:0,generation:0,motion_revision:i,cell,target,budget:4,deadline:0,received_ms:performance.now(),delay_ms:0});
          }
          h.check(sample('three synthetic ACKs','5:6').predicate,'ACK predicate');
          await live.event({id:++h.eventId,epoch:276,type:'phase',phase:'online'});
          h.check(sample('online phase after snapshot','5:6').predicate,'online phase predicate');
          await live.event({id:++h.eventId,epoch:275,type:'phase',phase:'transitioning'});
          h.check(sample('old phase ignored','5:6').predicate,'old phase predicate');
          return {checks,requests:h.requests,forbidden:__t232Forbidden};
        }""")
        page.wait_for_function('v=>petReviveUI.world===gameplay.world&&worldPreview.live.epoch===v.epoch&&petReviveUI.world.entities[v.key]?.resource===28',arg=dict(epoch=276,key='5:6'))
        result['exact_wait_for_function_passed']=True
        harness_tree=ast.parse((ROOT/'tests/browser/test_pet_revive_read_live.py').read_text())
        diagnostic=next(ast.literal_eval(n.value) for n in harness_tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='UI_BINDING_OBSERVATION')
        result['diagnostic_healthy']=page.evaluate(diagnostic,dict(epoch=276,key='5:6'))
        result['diagnostic_wrong_epoch']=page.evaluate(diagnostic,dict(epoch=275,key='5:6'))
        result['diagnostic_missing_entity']=page.evaluate(diagnostic,dict(epoch=276,key='5:63'))
        assert result['diagnostic_healthy']['revive_gameplay_same'] and result['diagnostic_healthy']['epoch_matches'] and result['diagnostic_healthy']['resource_matches']
        assert not result['diagnostic_wrong_epoch']['epoch_matches']
        assert not result['diagnostic_missing_entity']['resource_matches']
        assert result['diagnostic_missing_entity']['revive_gameplay_same']
        regression=page.evaluate("""async()=>{
          const h=__t232,live=h.live,node=document.getElementById('pet-revive-list');
          await live.sync(h.state(300),live.generation);worldPreview.setPaused(true);
          const afterReady={ready:live.ready,pending:live.pending.size,disabled:node.disabled,externalBusy:h.ui.externalBusy(),sameWorld:h.ui.world===gameplay.world};
          // Exercise the actual move method with an in-memory-only POST result.
          const posts=[];live.post=async(path,body)=>{h.check(path==='/api/move','only synthetic move');posts.push({path,body,synthetic:true});return {synthetic:true}};
          await live.move([[120,108]]);
          await live.event({id:++h.eventId,epoch:300,type:'entity',entity:{key:'5:7',id:7,kind:5,resource:28,cell:[119,108]}});
          const duringPending={pending:live.pending.size,disabled:node.disabled};
          await live.event({id:++h.eventId,epoch:300,type:'update',slot:0,generation:0,motion_revision:1,cell:[119,108],target:[120,108],budget:4,deadline:0,received_ms:performance.now(),delay_ms:0});
          const afterAck={ready:live.ready,pending:live.pending.size,disabled:node.disabled,externalBusy:h.ui.externalBusy(),sameWorld:h.ui.world===gameplay.world};
          h.check(duringPending.pending===1&&duringPending.disabled,'pending locked');
          return {afterReady,duringPending,afterAck,posts};
        }""")
        report['regression']=regression
        # StarterRewardUI's production paint wrapper already repaints on ready.
        assert regression['afterReady']['disabled'] is False
        assert regression['afterAck']['disabled'] is (not CANDIDATE)
        assert regression['afterAck']['pending']==0 and not regression['afterAck']['externalBusy']
        page.wait_for_function('v=>petReviveUI.world===gameplay.world&&worldPreview.live.epoch===v.epoch&&petReviveUI.world.entities[v.key]?.resource===28',arg=dict(epoch=300,key='5:7'))
        try:
            page.locator('#pet-revive-list').select_option('5:7',timeout=300)
            report['select_option']='passed'
        except BrowserTimeout:
            report['select_option']='timeout'
        assert report['select_option']==('passed' if CANDIDATE else 'timeout')
        report['regression']=regression
        report['candidate']=CANDIDATE
        report.update(result);report['browser']=browser.version
        assert report['blocked']==[] and report['page_errors']==[] and report['requests']==[] and report['forbidden']==[]
        report['status']='passed'
    except Exception as error:
        report['status']='failed';report['error_type']=type(error).__name__;raise
    finally:
        (OUT/('binding-candidate-results.json' if CANDIDATE else 'binding-results.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        browser.close()
print(json.dumps({k:v for k,v in report.items() if k!='static_sha256'},ensure_ascii=False,indent=2))
