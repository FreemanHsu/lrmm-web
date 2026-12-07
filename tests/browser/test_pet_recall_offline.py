"""T282 finite Chrome check: normal production page, in-memory transport only.

All URL requests are route.fulfill from local public web files; no HTTP server.
Missing generated resources may be read from an explicit --resource-root/web.
No gateway/login/game/SQL/journal access. Import and --help do not launch Chrome.
"""
import argparse
import ast
import hashlib
import json
import mimetypes
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = 'http://127.0.0.1:18782'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--resource-root', type=Path)
    args = parser.parse_args(argv)
    out = Path(args.output).resolve()
    if out.exists() or not out.name.startswith('t282-pet-recall-browser-'):
        parser.error('output must be a fresh t282-pet-recall-browser-* directory')
    out.mkdir(parents=True)
    tree = ast.parse((ROOT/'tests/browser/test_pet_summon_offline.py').read_text())
    constants = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
                 if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                 and n.targets[0].id in ('GUARD_JS', 'SETUP_JS')}
    report = dict(synthetic=True, actual_network=False, actual_game_server=False,
                  checks=[], blocked=[], page_errors=[], static_files={}, screenshots=[],
                  browser_closed=False, status='running')
    roots = [(ROOT/'web').resolve()]
    if args.resource_root:
        roots.append((args.resource_root/'web').resolve())
    hashes = {}

    def route(r):
        u = urlsplit(r.request.url)
        relative = 'index.html' if u.path == '/' else unquote(u.path).lstrip('/')
        candidate = None
        if (r.request.method == 'GET' and u.scheme+'://'+u.netloc == ORIGIN
                and not u.query and not u.fragment and '..' not in Path(relative).parts):
            for base in roots:
                p = (base/relative).resolve()
                if (p.is_relative_to(base) and p.is_file()
                        and p.suffix in ('.html', '.css', '.js', '.json', '.png', '.jpg', '.webp', '.wav')):
                    candidate = p
                    break
        if candidate is None:
            report['blocked'].append(dict(method=r.request.method, path=u.path))
            r.abort()
            return
        raw = candidate.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if candidate in hashes:
            assert hashes[candidate] == digest
        hashes[candidate] = digest
        report['static_files'][relative] = dict(path=str(candidate), sha256=digest,
                                               fallback=not candidate.is_relative_to(roots[0]))
        r.fulfill(status=200, body=raw,
                  content_type=mimetypes.guess_type(candidate)[0] or 'application/octet-stream')

    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=CHROME, headless=True, timeout=15000,
                                         args=['--disable-background-networking'])
            try:
                report['browser'] = browser.version
                context = browser.new_context(service_workers='block')
                context.route('**/*', route)
                context.route_web_socket('**/*', lambda ws: (report['blocked'].append({'kind':'WebSocket'}), ws.close()))
                context.add_init_script(constants['GUARD_JS'])
                page = context.new_page()
                page.set_default_timeout(10000)
                page.on('pageerror', lambda e: report['page_errors'].append(type(e).__name__))
                page.goto(ORIGIN+'/')
                page.wait_for_function('()=>!!window.petUI&&!!window.gameplay&&!!window.worldPreview')
                page.evaluate(constants['SETUP_JS'])
                page.evaluate("""()=>{
                  const h=__t210,base=h.state;
                  document.getElementById('t210-offline').append(document.getElementById('pet-recall-panel'));
                  document.getElementById('t210-banner').textContent='T282 OFFLINE / SYNTHETIC — NO ACTUAL GAME';
                  h.state=(epoch=282,withPet=true)=>{const s=base(epoch,withPet);if(withPet){
                    s.world.pets['0:1']={...structuredClone(s.world.pets['1:0']),storage:0,slot:1,generation:9,variant:1,status:1,hp:0,equipment_slots:0};
                    s.latest.push({...s.latest[0],slot:2,generation:9,motion_revision:0});}return s;};
                  h.receipt=(body,status)=>({kind:Object.hasOwn(body,'pocket_slot')?'pet_summon':'pet_recall',request_id:body.request_id,pocket_slot:body.pocket_slot??1,active_slot:body.active_slot,source_generation:body.expected_source.generation,epoch:body.epoch,status});
                  h.live.post=(path,body)=>{h.check(['/api/pets/summon','/api/pets/recall'].includes(path),'unexpected mock POST');
                    h.requests.push({method:'POST',path,body:structuredClone(body),synthetic:true,actual_network:false});
                    return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}));};
                }""")

                def check(expression):
                    page.evaluate("()=>{const h=__t210;h.check("+expression+",'T282 browser assertion')}")

                def seed(epoch=282):
                    page.evaluate('(e)=>__t210.seed(e)', epoch)

                def choose():
                    page.locator('#pet-recall-source').select_option('1')
                    assert page.locator('#pet-recall-confirm').is_enabled()

                def capture(name):
                    panel = page.locator('#t210-offline')
                    panel.screenshot(path=str(out/(name+'.png')))
                    report['screenshots'].append(name+'.png')

                seed();choose();capture('01-selected-dead-zero-slot-pet')
                page.locator('#pet-recall-cancel').click()
                check('h.count()===0&&h.ui.selection===null')
                report['checks'].append('real source select and unsent cancel; variant1 HP0 count0 supported')
                choose();page.locator('#pet-recall-confirm').click(click_count=2,delay=30)
                check("h.count()===1&&Object.keys(h.requests[0].body).sort().join(',')==='active_slot,epoch,expected_source,request_id'&&h.ui.busy&&document.getElementById('pet-summon-confirm').disabled")
                page.evaluate("()=>__t210.settle(0,'pending')")
                page.wait_for_function('!petUI.sending')
                capture('02-pending-shared-lock')
                report['checks'].append('double click one four-field recall POST; shared summon lock')
                page.evaluate("""async()=>{const h=__t210,pets=structuredClone(h.ui.world.pets),source=pets['0:1'];delete pets['0:1'];
                  await h.emit('owner_pets',{revision:h.live.ownerRevision+1,pets,actors_added:[],actors_removed:[{slot:2,generation:9}],pending_cancelled_slots:[]});
                  h.check(h.ui.world.pet_operation.status==='pending'&&h.ui.busy,'53 not success');
                  pets['1:1']={...source,storage:1,slot:1,generation:10,stats_current:false};await h.owner(pets);
                  h.check(h.ui.world.pet_operation.status==='pending'&&h.ui.busy,'8E not success');
                  await h.emit('pet_operation',{operation:h.receipt(h.requests[0].body,'confirmed')});
                }""")
                check("!h.ui.busy&&document.getElementById('pet-recall-status').textContent.includes('已确认收回')")
                capture('03-confirmed-receipt')
                report['checks'].append('normal owner reducer: source removal and pocket conversion remain pending until terminal')
                seed();choose()
                page.evaluate("""async()=>{const h=__t210,pets=structuredClone(h.ui.world.pets);pets['0:1'].projection_revision++;await h.owner(pets)}""")
                check("h.ui.selection===null&&document.getElementById('pet-recall-confirm').disabled")
                page.evaluate("""async()=>{const h=__t210,pets=structuredClone(h.ui.world.pets);for(let i=0;i<20;i++)pets['1:'+i]={...pets['1:0'],slot:i,generation:20+i};await h.owner(pets)}""")
                check("document.getElementById('pet-recall-source').disabled&&h.count()===1")
                capture('04-full-pocket')
                report['checks'].append('full source changes clear selection; full pocket prevents sending')
                seed();choose();page.locator('#pet-recall-confirm').click()
                page.evaluate("async()=>{const h=__t210;await h.emit('pet_operation',{operation:h.receipt(h.requests.filter(r=>r.method==='POST')[1].body,'rejected')});h.settle(1,'pending')}")
                page.wait_for_function('!petUI.sending')
                check("h.ui.world.pet_operation.status==='rejected'&&!h.ui.busy&&h.refreshes===0")
                capture('05-rejected')
                report['checks'].append('rejected terminal outranks late pending HTTP')
                seed();choose();page.locator('#pet-recall-confirm').click()
                page.evaluate("()=>{const h=__t210;h.refreshState=h.state();h.refreshState.world.pet_operation=h.receipt(h.requests.filter(r=>r.method==='POST')[2].body,'unconfirmed');h.settle(2,'error')}")
                page.wait_for_function('__t210.refreshComplete&&!petUI.sending')
                check("h.refreshes===1&&h.count()===3&&h.requests.filter(r=>r.method==='GET').length===1&&h.ui.world.pet_operation.status==='unconfirmed'")
                capture('06-unknown-read-refresh')
                report['checks'].append('unknown transport uses one read refresh and no retry POST')
                seed();choose();page.locator('#pet-recall-confirm').click()
                page.evaluate('()=>__t210.oldStream=__t210.live.generation')
                seed(283)
                page.evaluate("""async()=>{const h=__t210,body=h.requests.filter(r=>r.method==='POST')[3].body;h.settle(3,'confirmed');await Promise.resolve();
                  await h.emit('pet_operation',{operation:h.receipt(body,'confirmed'),epoch:282});
                  await h.emit('pet_operation',{operation:{...h.receipt(body,'confirmed'),epoch:283}},h.oldStream);
                }""")
                check('!h.ui.world.pet_operation&&!h.ui.busy&&h.count()===4')
                report['checks'].append('old epoch HTTP and stream events cannot affect replacement world')
                report['synthetic_results'] = page.evaluate('()=>({requests:__t210.requests,events:__t210.events,forbidden:__t210Forbidden,settled:__t210.settlers.every(s=>s.done)})')
                assert report['synthetic_results']['settled']
                assert not report['synthetic_results']['forbidden']
                assert not report['blocked'] and not report['page_errors']
                assert all(hashlib.sha256(p.read_bytes()).hexdigest()==digest for p,digest in hashes.items())
                report['source_hashes_stable'] = True
                report['status'] = 'passed'
            finally:
                browser.close()
                report['browser_closed'] = True
    except Exception as error:
        report['status'] = 'failed'
        report['error_type'] = type(error).__name__
        raise
    finally:
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('static_files','synthetic_results')},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
