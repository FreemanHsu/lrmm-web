"""Open game controls through visible launchers, including nested windows."""
import re

PARENTS = {'equipment': 'bag', 'shop': 'bag', 'storage': 'bag', 'collection': 'pets'}
# Service and social buttons toggle their content directly instead of using aria-controls.
TOGGLES = {
    'shop': '#shop-open', 'storage': '#storage-open', 'chat': '#social-toggle',
    'party': '#party-toggle', 'trade': '#trade-toggle', 'guild': '#guild-toggle',
    'minimap': '#minimap-toggle',
}


def dismiss(page, *, keep=(), only=()):
    """Close front to back. Closing the bag also closes its service windows."""
    names = page.locator('[data-window]:visible').evaluate_all(
        'els=>els.sort((a,b)=>Number(b.style.zIndex)-Number(a.style.zIndex)).map(e=>e.dataset.window)')
    for name in names:
        if name in keep or (only and name not in only):
            continue
        window = page.locator('#window-' + name)
        if window.is_visible():
            window.locator(':scope > header button[aria-label^="关闭"]').click()
            window.wait_for(state='hidden')


def panels(page, *names):
    """Show only the requested windows and their launchers, or close all."""
    if not page.locator('#window-role').count():
        return False
    dialogue = bool(page.locator('#window-npc').count())
    parents = [PARENTS[name] for name in names if name in PARENTS
               and not (dialogue and name in ('shop', 'storage'))]
    wanted = dict.fromkeys([*parents, *names])
    dismiss(page, keep=wanted)
    for name in wanted:
        window = page.locator('#window-' + name)
        if window.is_hidden():
            if dialogue and name in ('shop', 'storage'):
                counter(page, name)
            else:
                launcher = TOGGLES.get(name, f'[aria-controls="window-{name}"]')
                page.locator(launcher + ':visible').first.click()
            window.wait_for()
        fold = window.locator(':scope > header button[aria-expanded=false]')
        if fold.count():
            fold.click()
    return True


def expose(page, selector):
    target = page.locator(selector).first
    if target.is_visible() or not page.locator('#window-role').count():
        return
    name = target.evaluate("el=>el.closest('[data-window]')?.dataset.window")
    if name:
        panels(page, name)
        target.wait_for()


def player_cell(page):
    canvas = page.locator('#world[data-moving=false]')
    canvas.wait_for(timeout=120000)
    return tuple(map(int, canvas.get_attribute('data-cell').split(',')))


def canvas_point(page, cell, offset=(0, 0)):
    """Map a displayed cell and native pixel offset to a position on the CSS canvas."""
    return page.locator('#world').evaluate("""(c,[[x,y],[ox,oy]])=>{
        const [a,b]=c.dataset.cell.split(',').map(Number),dx=x-a,dy=y-b;
        return {x:(.5+(32*(dx+dy)+ox)/c.width)*c.clientWidth,
                y:(.5+(16*(dy-dx)+oy)/c.height)*c.clientHeight};
    }""", [cell, offset])


def walk_to(page, cell):
    """Walk through the displayed coordinate controls on the current map."""
    if player_cell(page) == tuple(cell):
        return
    expose(page, '#path-x')
    x, y = cell
    page.locator('#path-x').fill(str(x))
    page.locator('#path-y').fill(str(y))
    with page.expect_response('**/api/move') as move:
        page.locator('#path-go').click()
    assert move.value.status == 200, move.value.json()
    page.locator(f'#world[data-moving=false][data-cell="{x},{y}"]').wait_for(timeout=120000)


def talk(page, target, foot, branch=None):
    """Click an opaque point 30 native pixels above the foot, then the real dialogue option."""
    kind = target.split(':')[0]
    branch = branch or kind
    dismiss(page)
    player_cell(page)
    # The canvas eases a final step over 100 ms after the displayed cell stops.
    page.wait_for_timeout(150)
    canvas = page.locator('#world')
    point = canvas_point(page, foot, (0, -30))
    canvas.hover(position=point)
    page.wait_for_function("()=>document.querySelector('#world').style.cursor==='pointer'")
    canvas.click(position=point)
    dialog = page.locator('#window-npc')
    if target == 'quest:1' and page.locator('#quest-list option[value="1"]').get_attribute('data-state') == '0':
        for step, label in enumerate(('我来帮你！','什么秘密？','哇！太可怕了！','我会帮你的！'), 2):
            prompt = dialog.locator(f'button[data-target="quest:1"][data-branch="intro{step}"]')
            assert prompt.inner_text() == label
            with page.expect_response('**/api/npc') as reply:
                prompt.click()
            assert reply.value.status == 200 and reply.value.json()['branch'] == f'intro{step}'
            assert page.locator('#window-quest').is_hidden()
        dialog.get_by_role('button', name='好的，我现在就去').wait_for()
    option = dialog.locator(f'button[data-target="{target}"][data-branch="{branch}"]')
    option.wait_for()
    with page.expect_response(lambda r: r.url.endswith('/api/npc') and
                              r.request.post_data_json['action'] == 'choose') as selected:
        option.click()
    result = selected.value.json()
    assert selected.value.status == 200 and result['target'] == target and result['branch'] == branch, result
    assert result['near'] and result['revision'] > selected.value.request.post_data_json['contact_revision']
    dialog.wait_for(state='hidden')
    window = {'travel': 'map', 'pet': 'pets', 'assistant': 'pets'}.get(kind, kind)
    page.locator('#window-' + window).wait_for()


def counter(page, key='shop', branch=None):
    """The bag launcher can locate a counter, but cannot grant access."""
    assert key in ('shop', 'storage')
    panels(page, 'bag')
    here = player_cell(page)
    page.locator(f'#{key}-open').click()
    if not page.locator('#window-npc').count():  # pinned pre-dialogue clients
        return
    assert page.locator('#window-' + key).is_hidden()
    notice = page.locator('#npc-notice').inner_text()
    point = re.search(r'\((\d+),\s*(\d+)\)', notice)
    assert point, notice
    foot = tuple(map(int, point.groups()))
    approach = foot
    if page.locator('#world').get_attribute('data-map') == '057':
        assert foot == {'shop': (100, 104), 'storage': (72, 82)}[key]
        approach = {'shop': (100, 105), 'storage': (73, 84)}[key]
    if max(abs(a-b) for a,b in zip(here, approach)) > 1:
        x, y = approach
        page.locator(f'#world[data-moving=false][data-cell="{x},{y}"]').wait_for(timeout=120000)
    assert page.locator('#window-' + key).is_hidden()
    talk(page, key, foot, branch or ('buy' if key == 'shop' else 'storage'))


def station(page):
    """Call at a station, including travel shared with the town guide."""
    if not page.locator('#window-npc').count():
        expose(page, '#travel-list')
        return
    from tests.e2e.campaign.maps import ZONES
    zone = page.locator('#world').get_attribute('data-map')
    stop = ZONES[zone]['stop']['cell']
    walk_to(page, stop)
    talk(page, 'travel', (91, 108) if zone == '057' else stop)
