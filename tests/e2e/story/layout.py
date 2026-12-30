"""Visible page, card and hand-in controls on three actual courier viewports."""
from tests.e2e.story.rules import same


SIZES = [(375, 780), (1024, 768), (1360, 920)]
BUTTONS = {
    'index': ['#quest-tab-world', '#quest-tab-general', '#quest-index button[data-id="145"]',
              '#quest-list', '#quest-track', '#quest-card', '#quest-story', '#quest-locate'],
    'card': ['#quest-card-close'],
    'confirm': ['#story-submit', '#story-back', '#story-cancel'],
}
BLOCKS = {
    'index': ['#quest-index', '#quest-detail'],
    'card': ['#quest-card-view', '#quest-card-terms', '#quest-card-image'],
    'confirm': ['#npc-text', '#npc-options', '#story-cost', '#story-warning'],
}


def check(row):
    kind, width, height = row['part'], row['width'], row['height']
    assert (width, height) in SIZES
    same([v['id'] for v in row['controls']], BUTTONS[kind])
    same([v['id'] for v in row['blocks']], BLOCKS[kind])
    for button in row['controls']:
        left, top, right, bottom = button['rect']
        assert -1 <= left < right <= width+1 and -1 <= top < bottom <= height+1
        assert button['hit'] is True and button['enabled'] is True
    for region in row['blocks']:
        assert region['height'] > 0 and 0 < region['client'] <= region['scroll'] <= region['client']+1
        assert region['readable'] is True


def measure(p, cid, part):
    from tests.e2e.items.controls import event, ui
    row = p.evaluate("""([buttons,blocks])=>{
        const geometry=id=>{
            const el=document.querySelector(id),r=el.getBoundingClientRect();
            const hit=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);
            return {id,rect:[r.left,r.top,r.right,r.bottom],hit:el.contains(hit),enabled:!el.disabled};
        };
        const readable=id=>{
            const el=document.querySelector(id);
            const fits=el.scrollHeight<=el.clientHeight+1||['auto','scroll'].includes(getComputedStyle(el).overflowY);
            return {id,client:el.clientWidth,scroll:el.scrollWidth,height:el.clientHeight,readable:fits};
        };
        return {width:innerWidth,height:innerHeight,controls:buttons.map(geometry),blocks:blocks.map(readable)};
    }""", [BUTTONS[part], BLOCKS[part]])
    row.update(part=part)
    assert p.locator('#world').is_visible() and not p.get_by_placeholder('账号').is_visible()
    assert not p.get_by_placeholder('密码').is_visible()
    ui.shot(p, 'story-145-' + part + '-' + str(row['width']))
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


def verify(events, cid):
    records = [e for e in events if e['action'] == 'story viewport']
    same([(e['cid'], e['part'], e['width'], e['height']) for e in records],
         [(cid, part, *size) for size in SIZES for part in ('index', 'card')] +
         [(cid, 'confirm', *size) for size in SIZES])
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
