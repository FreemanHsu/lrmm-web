"""Speak to a visible person. Keep the old stores and their economic IDs separate."""
from functools import lru_cache
import json

from tests.e2e.items.controls import ROOT, event, state, submit, ui
from tests.e2e.town import checks
from tests.e2e.windows import canvas_point, dismiss, player_cell, walk_to


# Published foot and an independently walked approach. A shared foot can
# have two economic identities, and two different feet can have similar IDs.
LEGACY = {
    ('057', 'shop'): ((100, 104), (100, 105)),
    ('059', 'shop'): ((74, 227), (74, 229)),
    ('057', 'storage'): ((72, 82), (73, 84)),
    ('057', 'assistant'): ((119, 108), (119, 110)),
    ('057', 'quest:401'): ((91, 108), (91, 110)),
}
OFFSET = {'merchant:57', 'merchant:58', 'merchant:62', 'merchant:63', 'merchant:67', 'merchant:68'}
WINDOW = {'buy': 'shop', 'sell': 'shop', 'workshop': 'shop', 'storage': 'storage',
          'pet': 'pets', 'quest': 'quest', 'travel': 'map', 'home': 'npc'}


@lru_cache(maxsize=1)
def people():
    rows = json.loads((ROOT/'server/internal/maps/town.json').read_bytes())
    table = {row['target']: row for row in rows}
    assert len(rows) == len(table) == 85
    original, local = [], []
    for key, n in table.items():
        assert key.endswith(':' + str(n['id']))
        if key.startswith('merchant:'):
            for i, line in enumerate(n['lines']):
                assert i == line['slot']
                (local if line.get('local') else original).append(line)
        if key in checks.GOODS:
            for slot, (kind, price) in checks.GOODS[key].items():
                row = n['lines'][slot]
                assert (row['kind'], row['price']) == (kind, price)
    assert (len(original), sum(r.get('price', 0) > 0 for r in original), len(local)) == (1530, 284, 9)
    assert sum(r['price'] > 0 for r in local) == 9
    return table


def location(zone, target):
    if (zone, target) in LEGACY:
        return LEGACY[zone, target]
    if target == 'travel':
        from tests.e2e.campaign.maps import ZONES
        stop = tuple(ZONES[zone]['stop']['cell'])
        return ((91, 108) if zone == '057' else stop), stop
    person = people()[target]
    assert person['map'] == zone, (zone, target)
    return tuple(person['foot']), tuple(person['stand'])


def contact(p, action, target=None):
    def matches(response):
        if response.url != ui.BASE + '/api/npc':
            return False
        body = response.request.post_data_json
        return body['action'] == action and (not target or body['target'] == target)
    return p.expect_response(matches)


def option(p, target, branch):
    return p.locator(f'#npc-options button[data-target="{target}"][data-branch="{branch}"]')


def menu(p, target, stand=None):
    dismiss(p)
    zone = p.locator('#world').get_attribute('data-map')
    foot, dest = location(zone, target)
    stand = tuple(stand) if stand is not None else dest
    walk_to(p, stand)
    dismiss(p)
    assert player_cell(p) == stand
    p.wait_for_timeout(160)
    canvas = p.locator('#world')
    point = canvas_point(p, foot, (3 if target in OFFSET else 0, -30))
    canvas.hover(position=point)
    p.wait_for_function("()=>document.querySelector('#world').style.cursor==='pointer'")
    with contact(p, 'open') as opened:
        canvas.click(position=point)
    assert opened.value.status == 200, (zone, target, foot, stand, opened.value.status)
    first = opened.value.json()
    p.locator('#window-npc').wait_for()
    options = p.locator('#npc-options button[data-target]')
    options.first.wait_for()
    choices = options.evaluate_all("ns=>ns.map(n=>[n.dataset.target,n.dataset.branch])")
    own = [branch for key, branch in choices if key == target]
    assert own and first['branch'] == '' and first['revision'] > 0
    if target in people():
        assert own == people()[target]['branches'], (target, own)
    if foot == (100, 104) and zone == '057':
        assert first['target'] == 'shop'
        assert choices[:3] == [['shop', x] for x in ('buy', 'sell', 'workshop')]
        assert [b for k, b in choices if k == 'merchant:90'] == ['buy', 'sell']
    elif target in people():
        assert first['target'] == target
    event('person', zone=zone, foot=foot, stand=stand, target=target,
          initial=first['target'], near=first['near'], choices=choices)
    return first


def projected(p, expected, *, closed=False):
    """Read immediately after the HTTP reply. An obsolete first frame must fail."""
    w = state(p)
    g = w['game']
    c, counter = g['contact'] or {}, g['economy'].get('counter') or {}
    event('contact projection', expected=expected, closed=closed, seq=g['contact_seq'],
          revision=c.get('revision'), target=c.get('target'), branch=c.get('branch'),
          near=c.get('near'), counter=counter.get('npc'), counter_revision=counter.get('revision'))
    return w


def selected(p, target, branch, *, near=True, revision=None):
    w = projected(p, revision)
    g = w['game']
    c = g['contact']
    assert c and c['target'] == target and c['branch'] == branch
    assert c['near'] is near and g['contact_seq'] == c['revision']
    if revision is not None:
        assert c['revision'] == revision
    e = g['economy']
    assert c['expires'] > e['now_ms']
    if target.startswith(('merchant:', 'maker:', 'clerk:')):
        counter = e['counter']
        assert counter['npc'] == target and counter['map'] == w['map']
        assert counter['near'] is near and counter['revision'] == c['revision']
        assert bool(counter['quote']) == (near and (branch != 'buy' or bool(counter['lines'])))
        expected = [(i['slot'], i['kind'], str(i['price']))
                    for i in people()[target].get('lines', []) if i.get('price', 0) > 0]
        assert [(i['slot'], i['kind'], i['price']) for i in counter['lines']] == expected
    else:
        assert not e.get('counter')
    event('desk', cid=w['player']['id'], zone=w['map'], cell=w['player']['cell'],
          target=target, branch=branch, revision=c['revision'], near=near)
    return w


def choose(p, target, branch, *, near=True):
    button = option(p, target, branch)
    with contact(p, 'choose', target) as chosen:
        button.click()
    response = chosen.value
    request = response.request.post_data_json
    assert response.status == 200, (target, branch, response.status)
    c = response.json()
    assert c['target'] == target and c['branch'] == request['branch'] == branch
    assert c['revision'] > request['contact_revision'] > 0 and c['near'] is near
    window = WINDOW.get(branch, 'npc')
    if window != 'npc':
        p.locator('#window-npc').wait_for(state='hidden')
    p.locator('#window-' + window).wait_for()
    if branch == 'home' or branch.startswith('to:'):
        # The first level already has a visible window. Wait for the actual
        # confirmation controls even if the HTTP response arrived before SSE.
        p.locator('#town-cancel').wait_for()
    if window in ('shop', 'storage') and target in people():
        p.locator(f'#window-{window}[data-target="{target}"]').wait_for()
    return selected(p, target, branch, near=near, revision=c['revision'])


def visit(p, target, branch, *, stand=None, near=True):
    menu(p, target, stand)
    return choose(p, target, branch, near=near)


def ended(p, revision):
    w = projected(p, revision, closed=True)
    g = w['game']
    assert g['contact'] is None and not g['economy'].get('counter')
    assert g['contact_seq'] > revision
    event('ended', cid=w['player']['id'], revision=revision, seq=g['contact_seq'])


def write(p, button, *, proof=None, lost=False, **fields):
    """Only UI commits count. Archive projections, never quotes or request envelopes."""
    w = state(p)
    c = w['game']['contact']
    op = fields['action']
    assert c and c['near'] and c['revision'] == w['game']['contact_seq']
    branch = 'to:' + fields['target'] if op == 'journey' else checks.BRANCH[op]
    assert c['branch'] == branch
    ack = submit(p, button, lost=lost, replay=True, contact_revision=c['revision'], **fields)
    assert ack['version'] == w['game']['version'] + 1
    extra = dict(proof(state(p)) if callable(proof) else proof or {})
    if 'npc' in fields:
        extra['npc'] = fields['npc']
    event('write', cid=w['player']['id'], operation=op, speaker=c['target'],
          revision=c['revision'], version=ack['version'], result=ack['result'], **extra)
    return ack
