"""Offline 057 replay. Four synthetic peers, six remote pets, no game connection."""
from argparse import ArgumentParser
import json
from urllib.parse import urlsplit

from offline_page import GUARD, ROOT, request_kind, run_page, static_files

SAMPLE = 'docs/evidence/t704-learning-playable-actual02/report.json'
JS = 'tests/browser/party_frame_fixture.js'


def fixture():
    data = json.loads((ROOT / SAMPLE).read_text())
    old = next(row['state'] for row in data['steps'] if row['step'] == 'fresh_entry')
    s = {key: old[key] for key in ('world','latest','epoch','phase','ready','bridge_ms','delay_ms')}
    s.update(map='057', synthetic=True, offline=True, last_event_id=0, metrics=[],
             chat=dict(epoch=s['epoch'], active=True, messages=[], request_count=0,
                       request_limit=256, message_limit=128))
    w = s['world']
    w.update(map='057', entities={}, drops={}, pets={}, inventory_operation=None, skill_operation=None,
             combat={'target': None, 'events': []})
    w['player'].update(name='West', cell=[104,106])
    s['latest'] = [s['latest'][0]]
    s['latest'][0].update(cell=[104,106], target=[104,106])
    return s


def extra_page(first, report):
    browser = first.context.browser
    context = browser.new_context(viewport={'width':1440,'height':900}, service_workers='block')
    url = urlsplit(first.url)
    origin = f'{url.scheme}://{url.netloc}'
    allowed = {'/'+str(p.relative_to(ROOT/'web')) for p in static_files()}
    requests = []
    def route(r):
        requests.append(1)
        if len(requests) <= 512 and request_kind(r.request.method, r.request.url, origin, allowed) == 'static':
            return r.continue_()
        report['blocked'].append('unexpected request')
        r.abort()
    def block(ws):
        report['blocked'].append('WebSocket')
        ws.close()
    context.route('**/*', route)
    context.route_web_socket('**/*', block)
    context.add_init_script(GUARD)
    page = context.new_page()
    page.set_default_timeout(20000)
    page.on('pageerror', lambda e:report['errors'].append(str(e)))
    page.on('console', lambda m:report['errors'].append(m.text) if m.type == 'error' else None)
    page.goto(origin+'/index.html', wait_until='networkidle')
    page.wait_for_function('!!window.worldPreview && !!window.gameplay')
    return page


def setup(page, reference):
    page.set_viewport_size({'width':1440,'height':900})
    if reference:
        # Original render path from 6f2ff31f, with the same assets and object layers.
        page.evaluate("""()=>{
          MapObjectRenderer.drawBase=(ctx,atlas,world,camera)=>{
            ctx.fillStyle='#263331';
            ctx.fillRect(0,0,ctx.canvas.width,ctx.canvas.height);
            MapObjectRenderer.drawGround(ctx,atlas,world,camera);
          };
        }""")
    page.evaluate((ROOT / JS).read_text(), fixture())
    page.wait_for_function('partyBench.ready()')
    page.wait_for_load_state('networkidle')
    page.locator('#play-tools [aria-controls="chat-panel"]').click()
    page.locator('#social-switch [data-social-tab="party"]').click()
    page.locator('#social-party .social-row').nth(3).wait_for(state='visible')


def measure(pages, report):
    epoch = pages[0].evaluate('Date.now() + 1000')
    for page in pages:
        page.evaluate('epoch=>{partyBench.start(epoch)}', epoch)
    for page in pages:
        page.wait_for_function('!!partyBench.result', timeout=45000)
    checks = [p.evaluate('partyBench.result') for p in pages]
    for row in checks:
        assert row['visible'] and row['frames'] >= 60 and row['roles'] == [4,6,17], row
        assert row['map'] == '057' and row['size'] == [1440,900] and row['forbidden'] == 0
        assert row['feedbackCount'] == 6 and row['tabsOK'], row
    overlap = min(r['endMs'] for r in checks) - max(r['startMs'] for r in checks)
    assert overlap >= 0.8 * max(r['elapsed'] for r in checks), checks
    report['checks'].append(dict(pages=len(pages), overlap_ms=overlap, samples=checks))
    print('contexts',len(pages),'frame ms', [c['frame'] for c in checks],flush=True)


def verify(page, out, report):
    setup(page, report['reference'])
    report.update(synthetic=True, player_time_seconds=0, real_accounts=0)
    report['drawing'] = page.evaluate('partyBench.instrument()')
    print('draw', report['drawing'], flush=True)
    drawing = report['drawing']
    assert drawing['drawEntity']['calls'] == 12*10 and drawing['draw']['calls'] > 0
    assert drawing['getImageData']['calls'] == drawing['putImageData']['calls'] == 0
    assert (drawing['drawImage']['calls'] > 12*300) == report['reference']
    measure([page], report)
    if report['single']:
        return
    pages = [page]
    try:
        for _ in range(4):
            other = extra_page(page, report)
            pages.append(other)
            setup(other, report['reference'])
        measure(pages, report)
        for p in pages:
            assert not p.evaluate('__offlineForbidden')
    finally:
        for p in pages[1:]:
            p.context.close()


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--single', action='store_true')
    parser.add_argument('--reference', action='store_true', help='Replay the unbuffered ground renderer')
    args = parser.parse_args()
    def run(page, out, report):
        report.update(single=args.single, reference=args.reference)
        verify(page, out, report)
    raise SystemExit(run_page(args.output, 'party-frames-', (__file__,JS,SAMPLE), run))
