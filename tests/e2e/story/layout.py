"""Visible page, card and hand-in controls on three actual courier viewports."""
from itertools import combinations
import math

from tests.e2e.story.rules import same


SIZES = [(375, 780), (1024, 768), (1360, 920)]
SCOPES = {'index': '#window-quest', 'card': '#quest-card-view', 'confirm': '#window-npc',
          'follow': '#battle-panel'}
BUTTONS = {
    'index': ['#quest-tab-world', '#quest-tab-general',
              *(f'#quest-index button[data-id="{i}"]' for i in range(141, 146)),
              '#quest-list', '#quest-track', '#quest-card', '#quest-story', '#quest-locate',
              '#quest-go', '#quest-submit', '#path-x', '#path-y', '#path-go',
              '#quest-scroll-up', '#quest-scroll', '#quest-scroll-down',
              '#window-quest > header button[aria-expanded]', '#window-quest > header button[aria-label^="关闭"]'],
    'follow': ['#quest-follow'],
    'card': ['#quest-card-close'],
    'confirm': ['#story-submit', '#story-back', '#story-cancel', '#window-npc > header button[aria-label^="关闭"]'],
}
BLOCKS = {
    'follow': [],
    'index': ['#quest-index', '#quest-detail'],
    'card': ['#quest-card-view', '#quest-card-terms', '#quest-card-image'],
    'confirm': ['#npc-text', '#npc-options', '#story-cost', '#story-warning'],
}


def separate(a, b):
    left, top, right, bottom = a['rect']
    x, y, end_x, end_y = b['rect']
    dx, dy = min(right, end_x) - max(left, x), min(bottom, end_y) - max(top, y)
    assert dx <= 0 or dy <= 0, ('overlapping controls', a['id'], b['id'], dx, dy)


def check(row):
    kind, width, height = row['part'], row['width'], row['height']
    assert (width, height) in SIZES
    same([v['id'] for v in row['controls']], BUTTONS[kind])
    same([v['id'] for v in row['blocks']], BLOCKS[kind])
    # The tracking strip shares the field with the shortcut bar. Inside
    # windows, every visible button, select and input must be accounted for.
    others = row['neighbors']
    if kind == 'follow':
        assert others and len(set(o['id'] for o in others)) == len(others)
    else:
        same(others, [])
    for button in row['controls'] + others:
        left, top, right, bottom = button['rect']
        assert all(type(v) in (int, float) and math.isfinite(v) for v in button['rect'])
        assert -1 <= left < right <= width+1 and -1 <= top < bottom <= height+1, button
    for a, b in combinations(row['controls'], 2):
        separate(a, b)
    for button in row['controls']:
        assert button['hit'] is True, (kind, width, button)
        assert button['enabled'] is (button['id'] != '#quest-submit'), button
        for other in others:
            separate(button, other)
    for region in row['blocks']:
        assert region['height'] > 0 and 0 < region['client'] <= region['scroll'] <= region['client']+1
        assert region['readable'] is True


MEASUREMENT = """([buttons,blocks,root])=>{
        const scope=document.querySelector(root),known=new Set();
        const geometry=id=>{
            const el=document.querySelector(id),r=el.getBoundingClientRect();
            if(!scope.contains(el)||known.has(el))throw Error('wrong control scope: '+id);
            known.add(el);
            const hit=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);
            return {id,rect:[r.left,r.top,r.right,r.bottom],hit:el.contains(hit),enabled:!el.disabled};
        };
        const readable=id=>{
            const el=document.querySelector(id);
            const fits=el.scrollHeight<=el.clientHeight+1||['auto','scroll'].includes(getComputedStyle(el).overflowY);
            return {id,client:el.clientWidth,scroll:el.scrollWidth,height:el.clientHeight,readable:fits};
        };
        const controls=buttons.map(geometry),neighbors=[];
        let index=0;
        for(const el of scope.querySelectorAll('button,select,input,a[href],[role="button"]')){
            if(known.has(el)||!el.checkVisibility()||getComputedStyle(el).pointerEvents==='none')continue;
            const r=el.getBoundingClientRect();
            let x=Math.max(0,r.left),y=Math.max(0,r.top),w=Math.min(innerWidth,r.right),h=Math.min(innerHeight,r.bottom);
            // Only visible rows in the quest directory participate. Offscreen
            // rows retain nonempty DOM rectangles under the other controls.
            for(let parent=el.parentElement;parent;parent=parent.parentElement){
                const style=getComputedStyle(parent),rect=parent.getBoundingClientRect();
                if(style.overflowX!=='visible'){x=Math.max(x,rect.left);w=Math.min(w,rect.right)}
                if(style.overflowY!=='visible'){y=Math.max(y,rect.top);h=Math.min(h,rect.bottom)}
            }
            const label=/^[a-z-]+$/.test(el.id)?el.id:el.tagName;
            if(w>x&&h>y)neighbors.push({id:'other-'+(++index)+'-'+label,rect:[x,y,w,h]});
        }
        return {width:innerWidth,height:innerHeight,controls,neighbors,blocks:blocks.map(readable)};
    }"""


def measure(p, cid, part, *, state=None):
    from tests.e2e.items.controls import event, ui
    row = p.evaluate(MEASUREMENT, [BUTTONS[part], BLOCKS[part], SCOPES[part]])
    row.update(part=part)
    assert p.locator('#world').is_visible() and not p.get_by_placeholder('账号').is_visible()
    assert not p.get_by_placeholder('密码').is_visible()
    label = f'story-follow-{state}' if part == 'follow' else 'story-145-' + part
    ui.shot(p, label + '-' + str(row['width']))
    event('story viewport', cid=cid, **row)
    check(row)


def advance(p, width, height):
    if p.viewport_size != dict(width=width, height=height):
        p.set_viewport_size(dict(width=width, height=height))
    # Let both the floating window fit and the final layout pass complete.
    p.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))')
    assert p.viewport_size == dict(width=width, height=height)


def confirm(p, w):
    from tests.e2e.items.controls import preview
    initial = p.viewport_size
    with preview(p, 'actual courier confirmation controls across three sizes'):
        for width, height in SIZES:
            advance(p, width, height)
            measure(p, w['player']['id'], 'confirm')
        advance(p, **initial)


def verify(events, cid, done):
    records = [e for e in events if e['action'] == 'story viewport']
    same([(e['cid'], e['part'], e['width'], e['height']) for e in records],
         [(cid, part, *size) for size in SIZES for part in ('index', 'follow', 'card')] +
         [(cid, 'confirm', *size) for size in SIZES] +
         ([(cid, 'follow', 1360, 920)] if done else []))
    for e in records:
        check(e)


def directions(events, cid, done):
    # The first three visits are local. The fourth is a remote goal after
    # restoring the parcel in a vault, before crossing the first south gate.
    rows = [e for e in events if e['action'] == 'story direction']
    same([[e['state'], e['width'], e['height']] for e in rows],
         [[0, *size] for size in SIZES] + ([[1, 1360, 920]] if done else []))
    for e in rows:
        if e['state']:
            dest, cell, name = '063', [189, 80], '水果商贩'
        else:
            dest, cell, name = '059', [91, 112], '农场主'
        same([e['cid'], e['number'], e['zone'], e['npc'], e['cell'], e['choices']],
             [cid, 145, '059', name, cell, [dest, '057', dest]])
        assert all(part in e['text'] for part in ('水果外卖', dest, name))
