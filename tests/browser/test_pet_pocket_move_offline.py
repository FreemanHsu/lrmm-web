"""T290 finite Chrome check: normal production page, in-memory transport only.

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
    if out.exists() or not out.name.startswith('t290-pet-pocket-move-browser-'):
        parser.error('output must be a fresh t290-pet-pocket-move-browser-* directory')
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
    source_files = [ROOT/p for p in ('web/index.html','web/pet-ui.js','tests/browser/test_pet_pocket_move_offline.py','tests/browser/test_pet_summon_offline.py','tests/js/pet_pocket_move_rows.json')]
    source_hashes = lambda: {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files}
    report['source_start'] = source_hashes()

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
        report['static_files'][relative] = dict(path=str(candidate), sha256=digest, body_sha256=digest,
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
                rows = json.loads((ROOT/'tests/js/pet_pocket_move_rows.json').read_text())
                page.evaluate("""rows=>{
                  const h=__t210,base=h.state;
                  document.getElementById('t210-offline').append(document.getElementById('pet-recall-panel'),document.getElementById('pet-move-panel'));
                  document.getElementById('t210-banner').textContent='T290 OFFLINE / SYNTHETIC — NO ACTUAL GAME';
                  h.rows=rows;
                  h.state=(epoch=290)=>{const s=base(epoch);s.world.pets=structuredClone(rows);return s};
                  h.receipt=(b,status)=>({kind:'pet_pocket_move',epoch:b.epoch,request_id:b.request_id,source_slot:b.source_slot,target_slot:b.target_slot,source_generation:b.expected_source.generation,target_generation:b.expected_target?.generation??null,status});
                  h.live.post=(path,body)=>{h.check(path==='/api/pets/move','unexpected mock POST');h.requests.push({method:'POST',path,body:structuredClone(body),synthetic:true,actual_network:false});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}));};
                }""", rows)

                def check(expression):
                    page.evaluate("()=>{const h=__t210;h.check("+expression+",'T290 browser assertion')}")

                def seed(epoch=290):
                    page.evaluate('(e)=>__t210.seed(e)', epoch)

                def choose(target='1'):
                    page.locator('#pet-move-source').select_option('0')
                    page.locator('#pet-move-target').select_option(target)
                    assert page.locator('#pet-move-confirm').is_enabled()

                def capture(name):
                    page.locator('#t210-offline').screenshot(path=str(out/(name+'.png')))
                    report['screenshots'].append(name+'.png')

                seed();choose();capture('01-move-dead-zero-equipment-pet')
                assert '整只移动' in page.locator('#pet-move-preview').inner_text()
                page.locator('#pet-move-cancel').click()
                check('h.count()===0&&h.ui.selection===null')
                choose('19');capture('02-swap-both-names-and-slots')
                assert 'Synthetic A' in page.locator('#pet-move-preview').inner_text()
                assert 'Synthetic B' in page.locator('#pet-move-preview').inner_text()
                report['checks'].append('normal controls preview move/swap; HP0 count0 and unsent cancel')
                page.locator('#pet-move-confirm').click(click_count=2,delay=30)
                check("h.count()===1&&Object.keys(h.requests[0].body).sort().join(',')==='epoch,expected_source,expected_target,request_id,source_slot,target_slot'&&h.ui.busy&&document.getElementById('pet-summon-source').disabled&&document.getElementById('pet-recall-source').disabled&&JSON.stringify(h.ui.world.pets)===JSON.stringify(h.rows)")
                capture('03-pending-shared-lock')
                report['checks'].append('double click one exact-six-field swap request; no optimistic roster change; shared lock')
                page.evaluate("""async()=>{const h=__t210,pets=structuredClone(h.ui.world.pets);delete pets['1:0'];await h.owner(pets);h.check(h.ui.world.pet_operation.status==='pending','source removal not confirmation');pets['1:0']=structuredClone(h.rows['1:19']);pets['1:0'].slot=0;await h.owner(pets);h.check(h.ui.world.pet_operation.status==='pending','single 67 not confirmation');await h.emit('pet_operation',{operation:h.receipt(h.requests[0].body,'confirmed')});}""")
                check("!h.ui.busy&&!h.ui.sending&&document.getElementById('pet-move-status').textContent.includes('已确认')")
                capture('04-confirmed-before-http')
                report['checks'].append('real owner reducer cannot infer success; confirmed SSE unlocks before HTTP settles')
                seed();choose();page.locator('#pet-move-confirm').click()
                page.evaluate("()=>__t210.settle(0,'error')")
                check("h.ui.sending&&h.ui.flight.request_id===h.requests[1].body.request_id&&h.refreshes===0")
                page.evaluate("async()=>{const h=__t210;await h.emit('pet_operation',{operation:h.receipt(h.requests[1].body,'conflict')});h.settle(1,'pending')}")
                check("h.ui.busy&&h.ui.world.pet_operation.status==='conflict'")
                capture('05-conflict')
                report['checks'].append('late old HTTP cannot clear next flight; conflict remains locked')
                seed();choose();page.locator('#pet-move-confirm').click()
                page.evaluate("()=>{const h=__t210;h.refreshState=h.state();h.refreshState.world.pet_operation=h.receipt(h.requests[2].body,'unconfirmed');h.settle(2,'error')}")
                page.wait_for_function('__t210.refreshComplete&&!petUI.sending')
                check("h.refreshes===1&&h.count()===3&&h.requests.filter(r=>r.method==='GET').length===1&&h.ui.world.pet_operation.status==='unconfirmed'")
                capture('06-unconfirmed-read-refresh')
                report['checks'].append('unknown HTTP reads once and never retries POST')
                seed();choose('19')
                page.evaluate("async()=>{const h=__t210,pets=structuredClone(h.ui.world.pets);pets['1:19'].projection_revision++;await h.owner(pets)}")
                check("h.ui.selection===null&&document.getElementById('pet-move-confirm').disabled")
                seed()
                page.evaluate("""async()=>{const h=__t210,pets=structuredClone(h.ui.world.pets),b=structuredClone(pets['1:0']);b.slot=b.origin.slot=19;b.generation=99;b.record_hex=b.origin.record_hex='0113'+b.record_hex.slice(4,184)+'ffffffff'+b.record_hex.slice(192);pets['1:19']=b;await h.owner(pets)}""")
                page.locator('#pet-move-source').select_option('0')
                assert page.locator('#pet-move-target option[value="0"]').is_disabled()
                assert page.locator('#pet-move-target option[value="19"]').is_disabled()
                report['checks'].append('changed target clears choice; same slot and own-time-only swap are disabled')
                seed();choose();page.locator('#pet-move-confirm').click()
                page.evaluate('()=>__t210.oldStream=__t210.live.generation')
                seed(291)
                page.evaluate("""async()=>{const h=__t210,b=h.requests.filter(r=>r.method==='POST')[3].body;h.settle(3,'confirmed');await Promise.resolve();await h.emit('pet_operation',{operation:h.receipt(b,'confirmed'),epoch:290});await h.emit('pet_operation',{operation:{...h.receipt(b,'confirmed'),epoch:291}},h.oldStream)}""")
                check('!h.ui.world.pet_operation&&!h.ui.busy&&h.count()===4')
                report['checks'].append('old epoch HTTP and old stream SSE leave new world untouched')
                seed(292);choose();page.locator('#pet-move-confirm').click()
                page.evaluate("""async()=>{const h=__t210,pets=structuredClone(h.ui.world.pets),row=pets['1:0'];
                  await h.emit('pet_operation',{operation:h.receipt(h.requests.filter(r=>r.method==='POST')[4].body,'pending')});
                  delete pets['1:0'];await h.owner(pets);
                  row.slot=row.origin.slot=1;row.generation=100;
                  row.record_hex=row.origin.record_hex='0101'+row.record_hex.slice(4);
                  pets['1:1']=row;await h.owner(pets);h.settle(4,'confirmed');}""")
                page.wait_for_function('!petUI.busy')
                report['race_probe'] = page.evaluate('()=>({gate:petUI.gate(),ready:worldPreview.live.ready,sourceDisabled:document.getElementById("pet-move-source").disabled,selection:!!petUI.selection,operation:petUI.world.pet_operation})')
                assert not report['race_probe']['gate'] and not report['race_probe']['sourceDisabled'], report['race_probe']
                page.locator('#pet-move-source').select_option('19')
                page.locator('#pet-move-target').select_option('2')
                page.locator('#pet-move-confirm').click()
                page.evaluate("""async()=>{const h=__t210,a=h.requests.filter(r=>r.method==='POST')[4].body;
                  await h.emit('pet_operation',{operation:h.receipt(a,'confirmed')});h.settle(5,'pending');}""")
                page.wait_for_function('!petUI.sending')
                check("h.ui.busy&&h.ui.world.pet_operation.request_id===h.requests.filter(r=>r.method==='POST')[5].body.request_id&&inventoryTransferUI.locked()")
                page.evaluate("async()=>{const h=__t210;await h.emit('pet_operation',{operation:h.receipt(h.requests.filter(r=>r.method==='POST')[4].body,'confirmed')})}")
                check("h.ui.busy&&h.ui.world.pet_operation.status==='pending'&&h.count()===6")
                capture('07-old-confirmed-sse-cannot-unlock-new-pending')
                report['checks'].append('HTTP-confirmed A then new B pending: delayed A SSE cannot unlock B before or after B HTTP settles')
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
        report['source_end'] = source_hashes()
        report['source_start_end_equal'] = report['source_start'] == report['source_end']
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('static_files','synthetic_results')},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
