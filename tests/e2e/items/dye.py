"""S18C. Two fresh players, one merchant, real hair pixels and durable receipts.

The page is only read through visible controls, its public 2D canvas, resource
timings and authenticated HTTP responses. No overrides of renderer or clock.
"""
import base64
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT/'web/assets'
ART = ROOT/'var/items/dye'
COLORS = {806: 8569, 807: 23017, 808: 22176}
DEFAULT = (8569, 10719)
SLOTS = {806: 76, 807: 77, 808: 78}
STAND = ((91, 110), (94, 110))
# Native pixels about the foot point. The peer HP bar begins above this crop.
BOX = (-64, -82, 128, 88)


@lru_cache(maxsize=2)
def catalog(web):
    raw = (web/'avatar-assets.js').read_text().split('=', 1)[1].strip().rstrip(';')
    return json.loads(raw)


def atlas(web, hero, bank, head):
    weapon = 5911+hero if bank else 0
    pack = catalog(web)[f'{hero}:{weapon}:0:{DEFAULT[hero]}']
    path = pack['atlas'] if head == DEFAULT[hero] else f'appearance/dye-{hero}-{bank}-{head}.png'
    return path, pack


def crops(web, hero, bank, head, action, direction):
    from PIL import Image
    path, pack = atlas(web, hero, bank, head)
    cols, w, h = (pack[k] for k in ('atlas_columns', 'tile_width', 'tile_height'))
    left, top, width, height = BOX
    tiles, frames = {}, {}
    with Image.open(web/path) as sheet:
        assert sheet.mode == 'RGBA' and sheet.width == cols*w
        for clip in pack['clips']:
            facing = clip['direction']
            if clip['action'] != action or direction not in (None, facing):
                continue
            for order, step in enumerate(clip['steps']):
                n = step['tile']
                if n not in tiles:
                    x = n % cols*w + pack['anchor'][0] + left
                    y = n // cols*h + pack['anchor'][1] + top
                    tiles[n] = memoryview(sheet.crop((x, y, x+width, y+height)).tobytes()).cast('I')
                frames[facing, order] = n, tiles[n]
    return frames


def masks(want, other_tint, other_gear):
    # Identify the tint independently by comparing two published images of
    # the SAME pose, then check the unchanged body and the weapon separately.
    hair, body, equipment = [], [], []
    for n, (a, b, c) in enumerate(zip(want, other_tint, other_gear, strict=True)):
        if a >> 24 == 255:
            (hair if a != b else body).append((n, a))
        if a != c:
            if a >> 24 == 255:
                equipment.append((n, a, True))
            elif c >> 24 == 255:
                equipment.append((n, c, False))
    return hair, body, equipment


@lru_cache(maxsize=3)
def references(web, hero, bank, head, action, direction):
    # Open sheets sequentially, retain only sampled opaque pixels per pose.
    other = DEFAULT[hero] if head != DEFAULT[hero] else COLORS[807]
    want = crops(web, hero, bank, head, action, direction)
    tint = crops(web, hero, bank, other, action, direction)
    gear = crops(web, hero, 1-bank, head, action, direction)
    assert want.keys() == tint.keys() == gear.keys()
    candidates = {}
    for k, (tile, pixels) in want.items():
        key = (k[0], tile)
        if key in candidates:
            continue
        assert tile == tint[k][0]
        hair, body, equipment = masks(pixels, tint[k][1], gear[k][1])
        assert len(hair) >= 250 and len(body) >= 250 and equipment
        candidates[key] = (hair, body, equipment)
    assert candidates
    return candidates


def scores(frame, probes):
    hair, body, equipment = probes
    return (sum(frame[i] == v for i, v in hair)/len(hair),
            sum(frame[i] == v for i, v in body)/len(body),
            sum((frame[i] == v) == expected for i, v, expected in equipment)/len(equipment))


def closest(frame, choices):
    found = []
    for (direction, tile), probes in choices.items():
        ratios = scores(frame, probes)
        found.append((min(ratios), sum(ratios), direction, tile, ratios, list(map(len, probes))))
    _, _, direction, tile, ratios, counts = max(found)
    return dict(direction=direction, tile=tile, pixels=counts,
                hair=round(ratios[0], 5), body=round(ratios[1], 5), weapon=round(ratios[2], 5))


def matches(row):
    return row['hair'] >= .97 and row['body'] >= .97 and row['weapon'] >= .90


def verify_ledger(row, uses, hero, wallet):
    assert row['wallet'] == str(wallet) and row['head'] == COLORS[uses[-1]['kind']]
    assert (row['map'], row['entry_layer'], tuple(row['cell'])) == ('057', 254, STAND[hero])
    assert sum(g['delta'] for g in row['gp'] if g['delta'] < 0) == -100*len(uses)
    assert len({v['id'] for v in uses}) == len(uses)
    orders = {}
    for use in uses:
        uid, version = use['id'], use['version']
        added, removed = [entry for entry in row['items'] if entry['item_id'] == uid]
        assert added['prior'] is None and added['current_state'] == removed['prior']
        assert removed['current_state'] is None and added['version'] < removed['version'] == version
        orders[added['version']] = orders.get(added['version'], 0)+1
        item = removed['prior']
        assert (item['place'], item['kind'], item['slot'], item['qty']) == ('bag', use['kind'], use['slot'], 1)
        assert [x['item_id'] for x in row['items'] if x['version'] == version] == [uid]
        assert not any(g['version'] == version for g in row['gp'])
        assert sum(v == version for v, _ in row['operations']) == 1
    for version, amount in orders.items():
        assert [(g['reason'], g['delta']) for g in row['gp'] if g['version'] == version] == [('buy', -100*amount)]
    assert not any(i['kind'] in COLORS for i in row['state']['bag'])


def snapshot(p):
    response = p.context.request.get(ui.BASE+'/api/state')
    assert response.status == 200
    return response.json()


def summary(p):
    data = snapshot(p)
    result = market.battle.summary(data)
    e = data['world']['game']['economy']
    result.update({k: e[k] for k in ('gear', 'bank', 'vault', 'bound_gold', 'effective')})
    assert result['hero'] == data['characters'][0]
    return result


def save(name, data):
    (ART/(name+'.json')).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


def watch(p, images, requests):
    def image(response):
        path = urlsplit(response.url).path[1:]
        if path.startswith(('appearance/', 'character-creation/')) and path.endswith('.png'):
            images.append((path, response.status))

    def command(request):
        if request.url == ui.BASE+'/api/game':
            body = request.post_data_json
            requests.append((body['action'], body['request_id']))

    p.on('response', image)
    p.on('request', command)


def timings(p):
    return p.evaluate("""()=>performance.getEntriesByType('resource')
        .filter(r=>['/appearance/','/character-creation/','/avatar-assets.js','/gear-motion.js']
            .some(k=>r.name.startsWith(location.origin+k)))
        .map(r=>({path:new URL(r.name).pathname,ms:Math.round(r.duration),
            transfer:r.transferSize,encoded:r.encodedBodySize}))""")


def portrait(p, selector, hero, head):
    src = f'character-creation/type{hero}-head{head}-rgb565.png'
    image = p.locator(selector)
    image.wait_for()
    image.scroll_into_view_if_needed()
    p.wait_for_function("""([selector,src])=>{
        const image=document.querySelector(selector);
        return image?.getAttribute('src')===src && image.complete && image.naturalWidth>0 &&
            image.naturalHeight>0 && image.getBoundingClientRect().width>0;
    }""", arg=[selector, src])
    return src


def crop(p, delta):
    data = p.locator('#world').evaluate("""(c,[[dx,dy],[left,top,w,h]])=>{
        const a=c.getContext('2d').getImageData(Math.round(c.width/2)+dx+left,Math.round(c.height/2)+dy+top,w,h);
        let s='';
        for(let i=0;i<a.data.length;i+=4096)s+=String.fromCharCode(...a.data.subarray(i,i+4096));
        return {pixels:btoa(s),moving:c.dataset.moving,cell:c.dataset.cell};
    }""", [delta, BOX])
    pixels = memoryview(base64.b64decode(data.pop('pixels'))).cast('I')
    return pixels, data


def rendered(p, hero, bank, head, direction, own, target, label):
    dx, dy = (target[i]-own[i] for i in (0, 1))
    offset = (32*(dx+dy), 16*(dy-dx))
    expected = references(WEB, hero, bank, head, 0, direction)
    p.bring_to_front()
    dismiss(p)
    p.mouse.move(2, 2)
    start = time.monotonic()
    while True:
        pixels, state = crop(p, offset)
        best = closest(pixels, expected)
        if matches(best):
            break
        assert time.monotonic()-start < 12, (label, state, head, best)
        p.wait_for_timeout(125)
    elapsed = round((time.monotonic()-start)*1000)
    ui.shot(p, label)
    return dict(**best, wait_ms=elapsed)


def witness(pages, ids, images, hero, head, label, bank=1, armor=5905):
    p, peer = pages[hero], pages[1-hero]
    state = snapshot(p)['world']
    assert state['player']['head'] == head and tuple(state['player']['cell']) == STAND[hero]
    weapon = 5911+hero if bank else 0
    assert (state['game']['weapon'], state['game']['armor']) == (weapon, armor)
    direction = state['motion']['direction']
    assert not state['motion']['moving']
    local = rendered(p, hero, bank, head, direction, STAND[hero], STAND[hero], label+'-owner')
    seen = rendered(peer, hero, bank, head, direction, STAND[1-hero], STAND[hero], label+'-peer')
    visible = snapshot(peer)
    world.check_public(visible, ids[hero])
    public = visible['world']['entities'][ids[hero]]
    assert (public['head'], public['weapon'], public['armor'], public['direction']) == (head, weapon, armor, direction)
    assert tuple(public['cell']) == STAND[hero]
    path, _ = atlas(WEB, hero, bank, head)
    assert all(any(url == path and status == 200 for url, status in log) for log in images)
    world.record('visible', label=label, atlas=path, local=local, peer=seen)


def stroll(p, head):
    expected = references(WEB, 1, 1, head, 1, None)
    p.bring_to_front()
    expose(p, '#path-x')
    p.locator('#path-x').fill('104')
    p.locator('#path-y').fill('110')
    with p.expect_response(ui.BASE+'/api/move') as move:
        p.locator('#path-go').click()
    assert move.value.status == 200
    p.locator('#world[data-moving=true]').wait_for()
    samples = []
    while len(samples) < 15:
        pixels, state = crop(p, (0, 0))
        if state['moving'] != 'true':
            break
        score = closest(pixels, expected)
        samples.append(dict(**score, cell=state['cell']))
        if len(samples) == 1:
            ui.shot(p, 'walk-brown')
        if len({s['tile'] for s in samples if matches(s)}) >= 2:
            break
        p.wait_for_timeout(48)
    world.record('walking', samples=samples)
    assert len({s['tile'] for s in samples if matches(s)}) >= 2
    world.wait(p, cell='104,110', moving='false')
    walk_to(p, STAND[1])
    dismiss(p)
    world.wait(p, peers=1, moving='false')


def shop(p, kinds):
    p.bring_to_front()
    counter(p)
    before = summary(p)
    initial = {i['id'] for i in before['bag']}
    wanted = []
    for kind in kinds:
        slot = SLOTS[kind]
        field = p.locator(f'#shop-buy input[data-kind="{kind}"][data-slot="{slot}"]')
        assert field.get_attribute('max') == '1' and field.get_attribute('data-price') == '100'
        market.basket(p, slot, 1)
        wanted.append(dict(slot=slot, qty=1, price='100'))
    cost = 100*len(kinds)
    ui.shot(p, 'shop-'+str(before['hero']['type'])+'-'+str(before['version']))
    with p.expect_response(ui.BASE+'/api/game') as purchase:
        result = market.command(p, 'buy-submit')
    body = purchase.value.request.post_data_json
    assert body['action'] == 'buy' and body['lines'] == wanted and body['price'] == str(cost)
    assert body['npc'] == '57' and body['contact_revision'] > 0 and body['quote']
    assert result['version'] == before['version']+1
    market.panel(p, False)
    after = summary(p)
    added = [i for i in after['bag'] if i['id'] not in initial]
    assert sorted(i['kind'] for i in added) == sorted(kinds)
    assert all(i['qty'] == 1 for i in added)
    assert int(before['hero']['gold'])-market.gold(p) == cost
    assert after['hero']['gold'] == str(market.gold(p))
    world.record('purchase', hero=before['hero']['type'], cost=cost, version=result['version'],
                 items=[(i['kind'], i['id'], i['slot']) for i in added])


def replay(route):
    # Keep the same request id and unmodified bytes for both deliveries.
    first, repeated = route.fetch(), route.fetch()
    assert first.status == repeated.status == 200
    assert repeated.json() == dict(first.json(), replayed=True)
    route.fulfill(response=repeated)


def preview(p, item, hero, head, next_head):
    market.panel(p)
    choice = p.locator('#game-bag li[data-id="'+item['id']+'"]')
    assert int(choice.get_attribute('data-slot')) == item['slot']
    choice.locator('button').click()
    assert p.locator('#item-use').inner_text() == '试色'
    p.locator('#item-use').click()
    review = p.locator('#item-review[open]')
    review.wait_for()
    portrait(p, '#item-before', hero, head)
    portrait(p, '#item-after', hero, next_head)
    text = review.locator('#item-review-detail').inner_text()
    assert ui.NAMES[hero] in text and f"第 {item['slot']+1} 格" in text
    assert ('相同' in text) == (head == next_head)
    assert review.locator('#item-cancel').evaluate('n=>document.activeElement===n')
    review.locator('#item-confirm:enabled').wait_for()
    assert review.evaluate("""n=>{
        const b=n.getBoundingClientRect();
        return b.top>=0&&b.left>=0&&b.bottom<=innerHeight&&b.right<=innerWidth;
    }""")


def apply(p, hero, kind, images, requests, *, second=False, duplicate=False):
    p.bring_to_front()
    before = summary(p)
    current, head = before['hero']['head'], COLORS[kind]
    bottles = sorted((i for i in before['bag'] if i['kind'] == kind), key=lambda i:i['slot'])
    assert len(bottles) == (2 if second else 1)
    item = bottles[-1]
    label = f'use-{hero}-{kind}-{before["version"]}'
    start = len(images)
    sent = len(requests)
    preview(p, item, hero, current, head)
    ui.shot(p, label+'-preview')
    if second:
        p.keyboard.press('Escape')
    else:
        p.locator('#item-cancel').click()
    p.locator('#item-review').wait_for(state='hidden')
    assert summary(p) == before and len(requests) == sent
    preview(p, item, hero, current, head)
    assert not [x for x in images[start:] if x[0].startswith('appearance/')]
    if duplicate:
        p.route(ui.BASE+'/api/game', replay, times=1)
    with p.expect_response(ui.BASE+'/api/game') as response:
        receipt = market.command(p, 'item-confirm')
    body = response.value.request.post_data_json
    assert body['action'] == 'use' and body['confirm'] and body['target'] == item['id']
    assert not {'other','color','head','amount','slot'}.intersection(body)
    assert requests[sent:] == [('use', receipt['request_id'])]
    assert receipt['version'] == before['version']+1 and bool(receipt.get('replayed')) == duplicate
    assert '染色药' in receipt['result']
    after = summary(p)
    assert after['hero']['head'] == head and after['version'] == receipt['version']
    assert after['bag'] == [i for i in before['bag'] if i['id'] != item['id']]
    for key in ('gold','cell','entry_layer','stats','level'):
        assert after['hero'][key] == before['hero'][key]
    for key in ('bound_gold','gear','effective','vault'):
        assert after[key] == before[key]
    assert market.gold(p) == int(after['hero']['gold'])
    assert not p.locator('#game-bag li[data-id="'+item['id']+'"]').count()
    assert market.count(p, kind) == len(bottles)-1
    portrait(p, '#bag-character', hero, head)
    ui.shot(p, label+'-bag')
    dismiss(p)
    db = audit.accounts([after['hero']['id']])[after['hero']['id']]
    assert (db['head'], db['wallet'], db['cell'], db['state']['version']) == (
        head, after['hero']['gold'], after['hero']['cell'], after['version'])
    use = dict(id=item['id'], slot=item['slot'], version=after['version'], kind=kind)
    world.record('dye', hero=hero, before=current, after=head, stored=db['head'], wallet=db['wallet'],
                 replay=duplicate, cancelled=True, **use)
    return use


def badge(p, hero, label):
    # Both of the round classic badges use the original fixed class icon.
    # The hair-aware illustration in the bag is checked independently.
    p.bring_to_front()
    panels(p, 'role')
    for selector, pseudo in (('#battle-hud .party-card:first-child', '::before'), ('#role-face', None)):
        node = p.locator(selector)
        node.wait_for()
        picture = node.evaluate("""(n,pseudo)=>{
            const s=getComputedStyle(n,pseudo);
            return [new URL(s.backgroundImage.slice(5,-2)).pathname,s.backgroundPosition,s.width,s.height];
        }""", pseudo)
        assert picture == ['/ui/faces.png', f'{-40*hero}px 0px', '40px', '40px'], (selector, picture)
    assert ui.NAMES[hero] in p.locator('#role-name').inner_text()
    ui.shot(p, label+'-badges')
    dismiss(p)


def dressed(pages, ids, images):
    b = pages[1]
    head = COLORS[807]
    for part, bank, armor in [('weapon', 0, 5905), ('armor', 0, 0)]:
        b.bring_to_front()
        market.command(b, 'unequip-'+part)
        dismiss(b)
        witness(pages, ids, images, 1, head, 'remove-'+part, bank, armor)
    for kind, armor in [(5912, 0), (5905, 5905)]:
        b.bring_to_front()
        market.choose(b, kind)
        market.command(b, 'item-equip')
        dismiss(b)
        witness(pages, ids, images, 1, head, 'restore-'+str(kind), 1, armor)


def reenter(p, hero, before, label):
    p.bring_to_front()
    saved = before['hero']
    assert ui.login(p, 'AB'[hero]) == [saved]
    portrait(p, '#character-selection label img', hero, saved['head'])
    ui.shot(p, label+'-selection')
    world.enter(p, ui.NAMES[hero], saved['id'])
    assert summary(p) == before
    market.panel(p)
    portrait(p, '#bag-character', hero, saved['head'])
    ui.shot(p, label+'-bag')
    dismiss(p)
    world.record('reenter', label=label, head=saved['head'], wallet=saved['gold'],
                 map=saved['map'], cell=saved['cell'], layer=saved['entry_layer'])


def performance(p, images, label, expected):
    p.bring_to_front()
    # Measure in foreground. CPU contention may vary across the isolated runs.
    gaps = p.evaluate("""()=>new Promise(done=>{
        const samples=[];
        function count(t){
            samples.push(t);
            if(samples.length<31)requestAnimationFrame(count);
            else done(samples.slice(1).map((v,i)=>Math.round(v-samples[i])));
        }
        requestAnimationFrame(count);
    })""")
    resources = timings(p)
    save(label, dict(images=images, timing=resources, frame_ms=gaps))
    active = {u for u, _ in images if u.startswith('appearance/dye-')}
    assert all(s in (200, 304) for _, s in images) and active == expected, (label, active)
    world.record('loaded', label=label, dye=sorted(active), frames=len(gaps),
                 median_ms=sorted(gaps)[len(gaps)//2], max_ms=max(gaps),
                 encoded=sum(r['encoded'] for r in resources if r['path'].startswith('/appearance/dye-')))


def run(browser):
    pages = [world.page(browser), world.page(browser)]
    a, b = pages
    ids, images, requests, uses = [], [[], []], [[], []], [[], []]
    for i, p in enumerate(pages):
        p.bring_to_front()
        p.set_viewport_size(dict(width=1024, height=768))
        watch(p, images[i], requests[i])
        assert ui.login(p, 'AB'[i]) == []
        ids.append(ui.create(p, i))
        portrait(p, '#character-selection label img', i, DEFAULT[i])
        world.enter(p, ui.NAMES[i], ids[i])
    assert len(set(ids)) == 2
    for i, p in enumerate(pages):
        p.bring_to_front()
        world.wait(p, peers=1)
        market.starter(p, i)
        shop(p, [806] if i == 0 else [806, 807, 808])
        if i == 1:
            shop(b, [807])
        walk_to(p, STAND[i])
        dismiss(p)
        world.wait(p, peers=1, moving='false')
    for i, p in enumerate(pages):
        witness(pages, ids, images, i, DEFAULT[i], 'initial-'+str(i))
        badge(p, i, 'initial-'+str(i))
    assert not any(u.startswith('appearance/dye-') for log in images for u, _ in log)

    # Same color still consumes exactly one bottle. Pick the second of two
    # brown bottles by visible slot rather than by the first matching kind.
    uses[0].append(apply(a, 0, 806, images[0], requests[0], duplicate=True))
    witness(pages, ids, images, 0, DEFAULT[0], 'same-indigo')
    uses[1].append(apply(b, 1, 807, images[1], requests[1], second=True, duplicate=True))
    witness(pages, ids, images, 1, COLORS[807], 'brown')
    stroll(b, COLORS[807])
    dressed(pages, ids, images)
    for kind, label in [(808, 'olive'), (806, 'indigo'), (807, 'back-to-brown')]:
        uses[1].append(apply(b, 1, kind, images[1], requests[1]))
        witness(pages, ids, images, 1, COLORS[kind], label)
    badge(b, 1, 'dyed')
    saved = [summary(p) for p in pages]
    expected = {atlas(WEB, 1, bank, head)[0] for bank, head in
                [(1, COLORS[807]), (0, COLORS[807]), (1, COLORS[808]), (1, COLORS[806])]}
    for i, p in enumerate(pages):
        performance(p, images[i], 'timings-initial-'+str(i), expected)
    ui.logout(b)
    world.wait(a, peers=0)
    reenter(b, 1, saved[1], 'reselect')
    world.wait(a, peers=1)
    witness(pages, ids, images, 1, COLORS[807], 'rejoined')

    # A service restart must discard both sessions and retain both heroes.
    for log in images:
        log.clear()
    subprocess.run(['server/s1', 'restart', 'e2e'], check=True, timeout=120)
    for i, p in enumerate(pages):
        p.bring_to_front()
        with p.expect_response(ui.BASE+'/api/state') as expired:
            p.reload()
        assert expired.value.status == 401
        ui.phase(p, 'offline')
        reenter(p, i, saved[i], 'cold-'+str(i))
    for i, p in enumerate(pages):
        world.wait(p, peers=1)
        witness(pages, ids, images, i, saved[i]['hero']['head'], 'cold-'+str(i))
        performance(p, images[i], 'timings-cold-'+str(i), {atlas(WEB, 1, 1, COLORS[807])[0]})
    for p in pages:
        p.bring_to_front()
        ui.logout(p)
    rows = audit.reconcile(saved, ART/'ledger.json')
    for i, uid in enumerate(ids):
        verify_ledger(rows[uid], uses[i], i, [900, 600][i])
    assert not ui.errors, ui.errors
    world.record('reconciled', heads=[rows[uid]['head'] for uid in ids],
                 gp=[rows[uid]['wallet'] for uid in ids], uses=uses)
    save('report', dict(browser=browser.version, events=world.events,
                        screenshots=sorted(f.name for f in ART.glob('*.png'))))


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    from tests.e2e.market import browser as market
    from tests.e2e.windows import counter, dismiss, expose, panels, walk_to
    from tests.integration import audit
    world, ui = market.world, market.ui
    ART.mkdir(parents=True, exist_ok=True)
    ui.ART = ART
    world.main(run)
