"""Dose and scroll checks on the instance actually selected by the player."""
import secrets

from tests.e2e.items import exchange
from tests.e2e.items.controls import (
    bag, cash, charge, consumed, count, event, petmap, preview, reject, save, select_item,
    social, stack, state, submit, ui, world,
)
from tests.e2e.windows import dismiss, expose

DOSES = {4367:('hp',30,252),4375:('mp',10,168),4368:('hp',60,315),
         4370:('hp',240,441),4376:('mp',20,231)}


def review(p, item, message, *, cancel=False):
    with preview(p,'item review'):
        p.locator('#item-use').click()
        p.locator('#item-review').wait_for()
        detail = p.locator('#item-review-detail').inner_text()
        assert message in detail and f'第 {item["slot"]+1} 格' in detail and f'×{item["qty"]}' in detail
        assert p.locator('#item-confirm').is_enabled()
        if cancel:
            ui.shot(p,'review-'+str(item['kind']))
            p.locator('#item-cancel').click()
            p.locator('#item-review').wait_for(state='hidden')


def meter(w, target, stat):
    if target == 'hero':
        return w['player']['stats'][stat], w['game']['max_'+stat]
    pet = petmap(w)[target]
    assert pet['place'] == 'team' and pet['effective_hp'] > 0
    return pet['effective_'+stat], pet['effective_max_'+stat]


def target_layout(p):
    """Measure real glyph and hit rectangles inside the open native dialog."""
    size = p.viewport_size
    for width,height in [(1024,768),(320,720),(1360,920)]:
        p.set_viewport_size(dict(width=width,height=height))
        p.wait_for_timeout(180)
        box = p.locator('#medicine-targets').evaluate("""dlg=>{
            const bounds=dlg.getBoundingClientRect();
            const within=(a,b)=>a.left>=b.left-1 && a.top>=b.top-1 &&
               a.right<=b.right+1 && a.bottom<=b.bottom+1;
            const rows=Array.from(dlg.querySelectorAll('#medicine-roster button')).map(btn=>{
                const b=btn.getBoundingClientRect(),label=btn.lastElementChild;
                const text=label.getBoundingClientRect(),css=getComputedStyle(label);
                const range=document.createRange();
                range.selectNodeContents(label);
                const lines=Array.from(range.getClientRects()).filter(r=>r.width);
                return {top:b.top,width:b.width,lines:new Set(lines.map(r=>Math.round(r.top))).size,
                    wrap:css.whiteSpace!=='nowrap',
                    fits:label.scrollWidth<=label.clientWidth && label.scrollHeight<=label.clientHeight &&
                         within(text,b) && within(b,bounds) && lines.every(r=>within(r,b)),
                    hit:btn.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))};
            });
            return {width:innerWidth,rows,inside:bounds.left>=0 && bounds.top>=0 &&
               bounds.right<=innerWidth && bounds.bottom<=innerHeight &&
               dlg.scrollWidth<=dlg.clientWidth && dlg.scrollHeight<=dlg.clientHeight};
        }""")
        ui.shot(p,'hotbar-targets-'+str(width))
        event('medicine layout',**box)
        assert box['width'] == width and box['inside'] and len(box['rows']) == 2
        hero, pet = box['rows']
        for row in box['rows']:
            assert row['fits'] and row['hit'] and row['wrap'] and row['lines'] >= 1, (width,row)
        if width == 320:
            assert pet['top'] > hero['top']
        else:
            assert pet['top'] == hero['top'] and pet['lines'] >= 2
    if p.viewport_size != size:
        p.set_viewport_size(size)


def same_kind_denial(p, pet, other):
    """Probe between the real click and display of the response.

    The second target is full and unconfirmed. Even a clock miss may not
    consume a dose, and a late probe may never count as a cooldown refusal.
    """
    observed = []
    def after_first(route):
        res = route.fetch()
        assert res.status == 200
        first = route.request.post_data_json
        fields = {k:first[k] for k in ('epoch','entry_generation','version')}
        body = dict(fields, asset_version=res.json()['version'], request_id=secrets.token_hex(16),
                    action='pet_hp', target=pet, other=other)
        observed.append(social.probe(p,'game',body,409))
        route.fulfill(response=res)
    p.route(ui.BASE+'/api/game',after_first,times=1)
    return observed


def dose(p, uid, target, *, full=False, shared=None, replay=False, care=False):
    w = state(p)
    item = bag(w)[uid]
    kind = item['kind']
    stat, amount, delay = DOSES[kind]
    initial, maximum = meter(w,target,stat)
    assert (initial == maximum) == full
    e = w['game']['economy']
    definition = e['items'][str(kind)]
    assert definition['medicine'] == dict(stat=stat,amount=amount,delay_ms=delay)
    assert definition['limit'] == 999
    text = select_item(p, uid)
    assert f'{stat.upper()} +{amount}' in text and f'{delay} 毫秒' in text
    p.locator('#item-target').select_option(target)
    assert p.locator('#item-target').input_value() == target
    p.locator('#item-use:enabled').wait_for(timeout=5000)
    fields = (dict(action='use',target=uid) if target == 'hero'
              else dict(action='pet_'+stat,target=target,other=uid))
    button = 'item-use'
    if care:
        assert target != 'hero' and not full
        dismiss(p)
        expose(p,'#pet-list')
        p.locator('#pet-link-care').click()
        p.locator('#pet-list').select_option(target)
        p.locator('#pet-supply').select_option(uid)
        selected = p.locator('#pet-supply option:checked').evaluate('n=>({...n.dataset})')
        assert all(int(selected[k]) == item[k] for k in ('kind','slot','qty'))
        button = 'pet-administer'
        p.locator('#pet-administer').scroll_into_view_if_needed()
    if full:
        reject(p,'CONFIRM_FULL',**fields)
        review(p,item,'已满',cancel=True)
        review(p,item,'已满')
        fields['confirm'] = True
        button = 'item-confirm'
    if shared:
        assert full and target == 'hero'
        probe = same_kind_denial(p,*shared)
    if not full:
        ui.shot(p,'use-'+str(kind)+('-hero' if target=='hero' else '-pet'))
    result = submit(p,button,replay=replay,**fields)
    if shared:
        assert probe == [dict(code='ITEM_COOLDOWN',committed=False)], probe
        event('cross-stack cooldown', primary=uid, secondary=shared[1], code='ITEM_COOLDOWN')
    now = state(p)
    consumed(w,now,uid,result)
    effect = min(amount,maximum-initial)
    assert meter(now,target,stat) == (initial+effect,maximum)
    assert f'恢复 {effect} {stat.upper()}' in result['result']
    hero, pets = w['player'], petmap(w)
    if target == 'hero':
        hero = dict(hero,stats={**hero['stats'], stat:initial+effect})
    elif effect:
        pet = pets[target]
        # Combat values are projected. The durable increment need not be
        # identical when actual and effective level are different.
        stored = (initial+effect)*pet['max_'+stat]//maximum
        pets[target] = {**pet, stat:stored, 'effective_'+stat:initial+effect}
    assert now['player'] == hero and pets == petmap(now)
    economy = now['game']['economy']
    clocks = dict(e['medicine_ready'])
    clocks[str(kind)] = ready = economy['medicine_ready'][str(kind)]
    assert clocks == economy['medicine_ready']
    assert e['now_ms'] <= ready-delay-1 <= economy['now_ms']
    event('medicine', version=result['version'], kind=kind, item=uid, target=target,
          stat=stat, start=initial, maximum=maximum, effect=effect, ready=ready)
    dismiss(p)


def prepare_mana(p, rabbit):
    w = state(p)
    assert cash(w) == (745,745)
    reject(p,'PET_NOT_TEAM',action='pet_mp',target=rabbit,other=stack(w,4376)['id'])
    from tests.e2e.pets import browser as pets
    pets.pet(p,rabbit,'team',0)
    dismiss(p)
    w = state(p)
    assert meter(w,'hero','mp') == (50,50)
    reject(p,'ALREADY_FULL',action='use',target=stack(w,8345)['id'])
    reject(p,'INVALID_TARGET',action='pet_hp',target=rabbit,other=stack(w,4376)['id'])
    expose(p,'#skill-list')
    p.locator('#skill-list').select_option('focus')
    result = submit(p,'skill-learn',action='learn',key='focus')
    charge(w,state(p),result,-10,-10)
    for i in range(3):
        p.locator('#skill-cast:enabled').wait_for(timeout=20000)
        submit(p,'skill-cast',action='cast',key='focus')
        assert meter(state(p),'hero','mp') == (50-7*(i+1),50)
    pet_mp, limit = meter(w,rabbit,'mp')
    assert pet_mp == limit >= 20
    for i in range(4):
        p.locator('#innate-1:enabled').wait_for(timeout=16000)
        submit(p,'innate-1',action='cast',key='innate',other=rabbit)
        assert meter(state(p),rabbit,'mp') == (pet_mp-5*(i+1),limit)
    p.wait_for_timeout(900)
    dismiss(p)
    uid = stack(w,4376,True)['id']
    dose(p,uid,'hero',replay=True)
    dose(p,uid,rabbit,care=True)
    restored = state(p)
    assert meter(restored,'hero','mp') == (49,50) and meter(restored,rabbit,'mp') == (limit,limit)
    assert stack(restored,4376,True)['qty'] == 1 and count(restored,8345) == 10
    assert cash(restored) == (735,735)
    event('both magic users', wallet=735, hero_mp=49, pet_mp=limit)

    # A fourth bottle makes the same-kind/other-stack counterexample
    # independent of the two effective treatments and the storage sample.
    exchange.buy(p,{66:1},bound=True)
    uid = stack(state(p),4368,True)['id']
    spare = exchange.split(p,uid)
    with preview(p,'hotbar target and cancellation'):
        button = p.locator(f'#game-bag li[data-id="{uid}"] button')
        hot = p.locator('#hotbar-10')
        button.drag_to(hot)
        hot.locator('.item-icon[data-kind="4368"]').wait_for()
        assert hot.locator('b').inner_text() == '4'
        dismiss(p)
        p.keyboard.press('F10')
        p.locator('#medicine-targets').wait_for()
        actors = p.locator('#medicine-roster button')
        assert actors.evaluate_all('xs=>xs.map(x=>x.dataset.id)') == ['hero',rabbit]
        ui.shot(p,'hotbar-targets')
        target_layout(p)
        p.locator('#medicine-cancel').click()
        hot.click()
        p.locator(f'#medicine-roster button[data-id="{rabbit}"]').click()
        p.locator('#item-review').wait_for()
        detail = p.locator('#item-review-detail').inner_text()
        assert '出战1' in detail and 'HP' in detail and '×3' in detail
        p.locator('#item-cancel').click()
        p.locator('#item-review').wait_for(state='hidden')
    dose(p,spare,'hero',full=True,shared=(rabbit,uid),replay=True)
    w = state(p)
    assert stack(w,4368,True)['qty'] == 3 and uid == stack(w,4368,True)['id']
    reject(p,'NO_ITEM',action='pet_hp',target=rabbit,other=spare)
    reject(p,'ALREADY_FULL',action='use',target=stack(w,8344)['id'])
    assert cash(w) == (700,700)
    save('supplied.json',dict(remaining=w['game']['bag'], mp=limit,
                              ready=w['game']['economy']['medicine_ready']))


def home(p):
    dismiss(p)
    w = state(p)
    assert w['player']['map'] != '057'
    scroll = stack(w,8593,True)
    uid = scroll['id']
    assert count(w,431,True) == 1
    reject(p,'CONFIRM_RETURN',action='use',target=uid)
    select_item(p,uid)
    review(p,scroll,'057（91,110）',cancel=True)
    review(p,scroll,'057（91,110）')
    receipt = submit(p,'item-confirm',action='use',target=uid,confirm=True)
    world.wait(p,map='057',cell='91,110',moving='false')
    now = state(p)
    consumed(w,now,uid,receipt)
    assert now['player']['entry_layer'] == 254 and count(now,431,True) == 1
    reject(p,'ALREADY_HOME',action='use',target=uid,confirm=True)
    dismiss(p)
    event('return', origin=w['player']['map'], wallet=cash(now), remaining=count(now,8593))


def revive(p, tame, wild):
    w = state(p)
    a, b = petmap(w)[tame], petmap(w)[wild]
    assert a['kind'] == b['kind'] == 85 and tame != wild
    assert a['bound'] and a['hp'] > 0 and b['petrified'] and not b.get('bound')
    assert a['place'] == b['place'] == 'pocket'
    scroll = stack(w,8115,True)
    uid = scroll['id']
    assert scroll['qty'] == 10 and count(w,434,True) == 1
    reject(p,'PET_ALIVE',action='pet_scroll',target=tame,other=uid)
    reject(p,'PET_DEAD',action='pet_hp',target=wild,other=stack(w,4368,True)['id'])
    select_item(p,uid)
    opts = p.locator('#item-target option').evaluate_all('xs=>xs.map(o=>o.value)')
    assert opts == ['',wild] and p.locator('#item-use').is_disabled()
    p.locator('#item-target').select_option(wild)
    review(p,scroll,'使用后宠物也将绑定',cancel=True)
    review(p,scroll,'使用后宠物也将绑定')
    result = submit(p,'item-confirm',action='pet_scroll',target=wild,other=uid,replay=True)
    now = state(p)
    consumed(w,now,uid,result)
    revived = petmap(now)[wild]
    assert petmap(now)[tame] == a and count(now,434,True) == 1
    assert not revived.get('petrified') and revived['bound'] and revived['place'] == 'pocket'
    assert revived['hp'] == b['max_hp'] and revived['mp'] == b['max_mp']
    assert revived['slot'] == b['slot'] and count(now,8115) == 9
    reject(p,'PET_ALIVE',action='pet_scroll',target=wild,other=uid)
    event('same species revival', tame=tame,wild=wild,version=result['version'])
    dismiss(p)
