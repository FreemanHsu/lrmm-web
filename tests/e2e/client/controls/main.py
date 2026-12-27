"""Supplement the prepared desktop run. Writes use only ordinary UI controls."""
import argparse
from copy import deepcopy
import hashlib
from pathlib import Path
import platform
import re
import tempfile
import traceback

from tests.e2e.client import lab
from tests.e2e.client.compat.peer import ledger
from tests.e2e.client.desktop import run as desktop
from tests.e2e.client.party import main as flow

ui = flow.ui
REVIEW = lab.ROOT/'tests/fixtures/client/review/review.tsv'
CARD = '#battle-hud .party-card'
MINI = '#minimap-canvas'


def expected(w):
    g,h = w['game'],w['player']
    def row(key, level, hp, hpmax, mp, mpmax, xp, xpmax, actual=None):
        return dict(key=key, level=level, hp=f'HP {hp} / {hpmax}', mp=f'MP {mp} / {mpmax}',
                    xp=(f'实际 Lv.{actual}' if actual else '累计经验')+f' {xp} / {xpmax}' if xpmax else '')
    result = [row('',h['level'],h['stats']['hp'],g['max_hp'],h['stats']['mp'],g['max_mp'],
                  h['experience'],g['next_xp']),None,None,None]
    for pet in g['pets']['list']:
        if pet['place']!='team':
            continue
        n = pet['slot']+1
        assert 1<=n<=3 and result[n] is None
        result[n] = row(pet['id'],pet['effective_level'],pet['effective_hp'],pet['effective_max_hp'],
                        pet['effective_mp'],pet['effective_max_mp'],pet['xp'],pet['next_xp'],pet['level'])
    return result


def compare(rows, seen):
    assert len(rows)==len(seen)==4
    for i,(want,got) in enumerate(zip(rows,seen)):
        if want is None:
            assert got is None
            continue
        assert got and got['hover'] and got['hit']
        assert got['name'].endswith(' Lv.'+str(want['level']))
        if i:
            assert got['name'].startswith(f'宠{i} ')
        for name in ('key','hp','mp','xp'):
            assert got[name]==want[name], (i,name,got[name],want[name])


def portrait(w, index, row, want):
    g = w['game']
    pet = next((p for p in g['pets']['list'] if p['place']=='team' and p['slot']==index-1),None) if index else None
    ident = pet['id'] if index else w['player']['id']
    kind = str(pet['kind']) if index else 'hero'
    lines = [row['name']]
    if index:
        lines.append(f"实际 Lv.{pet['level']} · 有效 Lv.{pet['effective_level']}")
        xp = f"经验 {pet['xp']} / {pet['next_xp']}" if pet['next_xp'] else '满级'
    else:
        assert row['name'].startswith(w['player']['name']+' ')
        xp = want['xp']
    assert row['title']=='\n'.join(lines+[want['hp'],want['mp'],xp])
    image = row['portrait']
    assert (image['actor'],image['kind'])==(ident,kind)
    assert image['size']==[32,32] and image['opaque']>0 and image['colors']>1 and image['hit']
    assert re.fullmatch('[0-9a-f]{64}',image['digest'])
    return kind,image['digest']


def retired(card):
    assert card.is_hidden() and not card.get_attribute('data-id')
    assert not card.get_attribute('title') and not card.locator('canvas.party-portrait').count()


def cards(p, state, label, pixels):
    rows = expected(state['world'])
    seen = []
    nodes = p.locator(CARD)
    assert nodes.count()==4
    for i in range(4):
        n = nodes.nth(i)
        if n.is_hidden():
            retired(n)
            seen.append(None)
            continue
        n.evaluate("c=>c.scrollIntoView({block:'center',behavior:'instant'})")
        face = n.locator('canvas.party-portrait')
        face.wait_for()
        assert face.count()==1
        p.wait_for_function("""index=>{
            const c=document.querySelectorAll('#battle-hud .party-card')[index].querySelector('canvas.party-portrait');
            return c?.getContext('2d').getImageData(0,0,32,32).data.some((v,i)=>i%4===3&&v);
        }""", arg=i)
        box = face.bounding_box()
        p.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2)
        row = n.evaluate("""async c=>{
            const f=c.querySelector('canvas.party-portrait'), box=f.getBoundingClientRect();
            const center=document.elementFromPoint(box.x+box.width/2,box.y+box.height/2);
            const text=name=>{const n=c.querySelector(name);return n.hidden?'':n.textContent};
            const bytes=f.getContext('2d').getImageData(0,0,32,32).data,colors=new Set();
            let opaque=0;
            for(let j=0;j<bytes.length;j+=4)if(bytes[j+3]){
                opaque++;colors.add((bytes[j]<<16)|(bytes[j+1]<<8)|bytes[j+2]);
            }
            const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
                 b=>b.toString(16).padStart(2,'0')).join('');
            return {name:text('strong'),hp:text('.hp'),mp:text('.mp'),xp:text('.xp'),key:c.dataset.id||'',
              hover:c.matches(':hover'), hit:c.contains(center),title:c.title,
              portrait:{actor:f.dataset.actor,kind:f.dataset.kind,size:[f.width,f.height],colors:colors.size,
                        opaque,digest,hit:c.contains(center)&&box.width>0&&box.height>0}};
        }""")
        kind,digest = portrait(state['world'],i,row,rows[i])
        assert pixels.setdefault(kind,digest)==digest, 'same artwork changed after seat/entry transition'
        seen.append(row)
    assert len(set(pixels.values()))==len(pixels), 'all species and the hero must use distinct art'
    compare(rows,seen)
    flow.log('cards',label=label,seen=seen,entry=state['entry_generation'])
    ui.shot(p,'cards-'+label)
    return [row['key'] if row else None for row in rows[1:]]


def seat(p, pet, location, slot):
    p.locator('#pet-list').select_option(pet)
    p.locator('#pet-slot').fill(str(slot+1) if slot is not None else '')
    req,ans = desktop.press(p,'#pet-'+location,'game')
    assert req['target']==pet and req['action']=='pet_'+location
    assert slot is None or req['slot']==slot
    flow.log('seat',place=location,pet=pet,slot=req['slot'],version=ans['version'])
    return req['slot']


def roster(p, state, pixels):
    order = cards(p,state,'initial',pixels)
    assert None not in order and len(set(order))==3
    for i,method in enumerate(['Enter','Space','click']):
        card = p.locator(CARD).nth(i+1)
        if method=='click':
            card.click()
        else:
            card.press(method)
        assert p.locator('#pet-list').input_value()==order[i]
        assert p.locator(CARD+'.selected').get_attribute('data-id')==order[i]
    p.locator(CARD).nth(1).click(modifiers=['Shift'])
    assert p.locator(CARD+'.selected').count()==1
    assert p.locator('#pet-list').input_value()==order[0]
    p.locator(CARD).nth(3).click()
    # Changing the selection must invalidate the pending single-pet pointer.
    p.locator('#pet-move').click()
    p.locator('#world[data-pet-move]').wait_for()
    p.locator('#pet-list').select_option(order[0])
    assert not p.locator('#world[data-pet-move]').count()
    for i,key in enumerate(order):
        seat(p,key,'pocket',None)
        retired(p.locator(CARD).nth(i+1))
        assert p.locator('#pet-move').is_disabled() and p.locator('#pet-follow').is_disabled()
    empty = flow.refresh(p)
    assert cards(p,empty,'empty',pixels)==[None]*3
    for i,key in enumerate(order):
        assert seat(p,key,'team',None)==i
        assert p.locator(CARD).nth(i+1).get_attribute('data-id')==key
    seat(p,order[0],'team',2)
    prediction = deepcopy(state)
    for pet in prediction['world']['game']['pets']['list']:
        if pet['place']=='team':
            pet['slot']=2-pet['slot']
    assert cards(p,prediction,'live-swap',pixels)==order[::-1]
    swapped = flow.refresh(p)
    assert cards(p,swapped,'swap',pixels)==order[::-1]
    seat(p,order[0],'team',0)
    return order


def mini(p, key):
    p.locator('#center').click()
    p.keyboard.press('n')
    panel = p.locator('#minimap-panel')
    panel.wait_for()
    p.locator(MINI).wait_for()
    flow.log('minimap-open',player=key,legend=p.locator('#minimap-legend').inner_text())


def projection(p, x, y, native=True):
    p.locator('#minimap-position').filter(has_text=f'({x}, {y})').wait_for()
    p.locator(MINI+f'[aria-label*="当前位置 {x}，{y}"]').wait_for()
    p.wait_for_timeout(380)
    # The customer-visible marker must be painted near the real player, not just named in the legend.
    pixels = p.locator(MINI).evaluate("""(c,[x,y,native])=>{
        const w=c.width,h=c.height,s=Math.min((w-24)/16384,(h-24)/8192);
        const u=(x+y+1)*32,v=(y-x+1)*16;
        const a=native?Math.trunc(u*278/16384)*w/280:(w-16384*s)/2+u*s;
        const b=native?(Math.trunc(v*139/8192)+68)*h/140:(h-8192*s)/2+(4080+v)*s;
        const bytes=c.getContext('2d').getImageData(a-9,b-9,19,19).data;
        let total=0;
        for(let i=0;i<bytes.length;i+=4)if(native?bytes[i]===0&&bytes[i+1]===255&&bytes[i+2]===0:
            bytes[i]===255&&bytes[i+1]===242&&bytes[i+2]===165) total++;
        return total;
    }""",[x,y,native])
    assert pixels>0
    flow.log('marker',x=x,y=y,native=native,pixels=pixels)


def hint(p,x,y,text):
    box = p.locator(MINI).bounding_box()
    p.mouse.move(box['x']+x*box['width']/280,box['y']+y*box['height']/140)
    tip = p.locator('#minimap-tip')
    tip.filter(has_text=text).wait_for()
    assert tip.inner_text()==text
    flow.log('minimap-hint',x=x,y=y,text=text)


def maps(a,b):
    fail = []
    def missing(route):
        fail.append(route.request.url)
        route.abort()
    b.route(lab.BASE+'/minimap/atlas.png',missing,times=1)
    mini(b,'B')
    assert len(fail)==1 and b.locator('#minimap-legend').inner_text().startswith('● 自己')
    projection(b,91,110,False)
    assert b.locator('#minimap-tip').is_hidden()
    ui.shot(b,'fallback-blocked-atlas')
    b.keyboard.press('Escape')
    b.locator('#minimap-panel').wait_for(state='hidden')
    a.bring_to_front()
    mini(a,'A')
    assert a.locator('#minimap-legend').inner_text().startswith('■ 自己')
    a.locator('#walk-destination').select_option('003')
    a.locator('#minimap-legend span').filter(has_text='马吉利塔北部（本段目标）').first.wait_for()
    projection(a,91,110)
    title = a.locator('#minimap-panel h2').first
    box = title.bounding_box()
    assert box
    start = a.locator('#minimap-panel').bounding_box()
    commands = (ui.paths['/api/game'],ui.paths['/api/move'])
    x,y = box['x']+20,box['y']+box['height']/2
    a.mouse.move(x,y)
    a.mouse.down()
    a.mouse.move(x-65,y+31,steps=8)
    a.mouse.up()
    end = a.locator('#minimap-panel').bounding_box()
    assert commands==(ui.paths['/api/game'],ui.paths['/api/move'])
    flow.log('heading-drag-observation',start=start,end=end)
    hint(a,150,36,'原版提示 · 马吉利塔北部方向')
    ui.shot(a,'native-exit')
    hint(a,168,68,'原版提示 · 道具制造者')
    hint(a,5,5,'悬停查看原版地点提示')
    with a.expect_response(lab.BASE+'/api/move') as moving:
        a.locator('#path-x').fill('96')
        a.locator('#path-y').fill('110')
        a.locator('#path-go').click()
    assert moving.value.status==200
    desktop.arrive(a,'057','96,110')
    projection(a,96,110)
    desktop.move(a,'057',91,110)
    projection(a,91,110)
    a.locator('#center').click()
    a.keyboard.press('n')
    a.locator('#minimap-panel').wait_for(state='hidden')


def gestures(a,b,other):
    a.bring_to_front()
    a.locator('#center').click()
    a.locator(f'#nearby-players [data-peer="{other}"]').wait_for()
    w = a.locator('#world')
    rect = w.bounding_box()
    x,y = rect['x']+rect['width']/2,rect['y']+rect['height']/2
    before = (ui.paths['/api/game'],ui.paths['/api/move'])
    a.mouse.move(x-40,y-70)
    a.mouse.down(button='right')
    a.mouse.move(x+50,y+45,steps=9)
    a.mouse.up(button='right')
    if a.locator('#player-menu').is_visible():
        a.keyboard.press('Escape')
    # Both actors at the same cell. The scene chooses a visible peer first.
    a.mouse.click(x,y-16,button='right')
    menu = a.locator('#player-menu')
    menu.locator('strong').filter(has_text=ui.NAMES[1]).wait_for()
    assert [n.strip() for n in menu.locator('button').all_inner_texts()]==['查看位置','关闭']
    ui.shot(a,'right-click')
    ui.logout(b)
    b.context.close()
    menu.wait_for(state='hidden')
    assert not menu.locator('button').count()
    assert not a.locator('#nearby-players [data-peer]').count()
    assert before==(ui.paths['/api/game'],ui.paths['/api/move'])
    flow.log('right-menu-revoked',commands=0)


def no_shortcuts(p):
    before = ui.paths['/api/game'],ui.paths['/api/move']
    keys = p.locator('#skill-quick button').evaluate_all('xs=>xs.map(x=>[x.id,x.textContent,x.title])')
    options = p.locator('#skill-list option').evaluate_all('xs=>xs.map(x=>[x.value,x.textContent.split(" · ")[0],x.dataset.mp])')
    assert len(keys)==len(options)>=9
    for i,(key,caption,title) in enumerate(keys):
        skill,name,mp = options[i]
        assert key=='quick-'+skill and title==f'{name} · {mp} MP'
        assert caption.startswith(str(i+1)+' ') if i<9 else not re.match(r'^[1-9] ',caption)
    field = p.locator('#path-x')
    field.fill('')
    field.press('1')
    assert field.input_value()=='1'
    field.press('Escape')
    p.locator('#center').click()
    p.keyboard.press('Control+1')
    if p.locator('#field-keys').is_checked():
        p.keyboard.press('Digit1')
        assert p.locator('#battle-panel').get_attribute('data-fighter') == 'hero'
        p.keyboard.press('Backquote')
        assert p.locator('#battle-panel').get_attribute('data-fighter') == 'all'
    p.wait_for_timeout(300)
    assert (ui.paths['/api/game'],ui.paths['/api/move'])==before
    flow.log('fixed-hotkeys',rows=keys,commands=0)
    return keys


def quantity(p):
    return sum(int(v) for v in p.locator('#game-bag li[data-kind="8345"]').evaluate_all(
        "items=>items.map(n=>n.dataset.qty)"))


def potion(p):
    mp = lambda: desktop.meter(p,CARD+':first-child .mp')
    before = quantity(p),mp()
    assert before[0]>0
    p.locator('#economy-toggle').click()
    item = p.locator('#game-bag li[data-kind="8345"]').first
    item.locator('button').click()
    target = item.get_attribute('data-id')
    req,ans = desktop.press(p,'#item-use','game')
    assert req['action']=='use' and req['target']==target and not req.get('mode')
    amount = int(re.fullmatch(r'恢复 ([1-9]\d*) MP',ans['result'])[1])
    after = quantity(p),mp()
    assert after==(before[0]-1,before[1]+amount)
    p.locator('#economy-toggle').click()
    flow.log('manual-item',before=before,after=after,item=target,request=req['request_id'])


def nearby(p, count=2):
    expr = """n=>{
        const [x,y]=document.querySelector('#world').dataset.cell.split(',').map(Number);
        const list=[...document.querySelectorAll('#monster-list option')].map(o=>{
          const [u,v]=o.dataset.cell.split(',').map(Number);
          return [o.value,Math.max(Math.abs(u-x),Math.abs(v-y))];
        }).filter(([,d])=>d<=5).sort((a,b)=>a[1]-b[1]);
        return list.length>=n?list.slice(0,n).map(a=>a[0]):null;
    }"""
    return p.wait_for_function(expr,arg=count,timeout=35000).json_value()


def switch(p, actions):
    x,y = nearby(p)
    assert x!=y
    start = len(actions)
    for enemy in (x,y):
        p.locator('#monster-list').select_option(enemy)
        req,_ = desktop.press(p,'#battle-attack','game')
        assert req['target']==enemy and req['action']=='attack'
        assert p.locator('#battle-panel').get_attribute('data-target')==enemy
        p.wait_for_function("id=>document.querySelectorAll('#pet-list option[data-place=team]').length===3 && "
                            "[...document.querySelectorAll('#pet-list option[data-place=team]')].every(o=>o.dataset.target===id)",
                            arg=enemy,timeout=2000)
        if enemy==x:
            p.locator('#assist-potion').check()
            assert p.locator('#assist-potion').is_checked()
    assert not p.locator('#assist-potion').is_checked()
    desktop.game(p,'battle-stop')
    p.wait_for_timeout(1700)
    assert not p.locator('#battle-panel').get_attribute('data-target')
    assert not p.locator('#pet-list option[data-target]:not([data-target=""])').count()
    assert actions[start:]==['attack','attack','stop']
    flow.log('retarget-stop',from_id=x,to_id=y,actions=actions[start:])


def quick(p, actions):
    p.locator('#quick-fireball:enabled').wait_for()
    if desktop.meter(p,CARD+':first-child .mp')<15:
        potion(p)
    keys = no_shortcuts(p)
    assert keys[0][0]=='quick-fireball'
    victim, = nearby(p,1)
    p.locator('#monster-list').select_option(victim)
    p.locator('#center').click()
    mp = desktop.meter(p,CARD+':first-child .mp')
    mark = len(actions)
    with p.expect_response(lab.BASE+'/api/game') as sent:
        p.keyboard.press('F1')
    r = sent.value
    req,ans = r.request.post_data_json,r.json()
    assert r.status==200 and ans['request_id']==req['request_id'] and '15 MP' in ans['result']
    assert (req['action'],req['key'],req['target'])==('cast','fireball',victim)
    p.locator('#quick-fireball:disabled').wait_for()
    p.keyboard.press('F1')
    p.wait_for_timeout(250)
    assert actions[mark:]==['cast']
    assert desktop.meter(p,CARD+':first-child .mp')==mp-15
    ui.shot(p,'keyboard-cast')
    p.locator('#skill-status[data-casting=""]').wait_for(state='attached')
    p.locator('#quick-fireball:enabled').wait_for()
    flow.log('cast',target=victim,request=req['request_id'],mp_before=mp,spent=15,cooldown_copies=0)
    potion(p)


def run(browser, site):
    actions = []
    def record(r):
        if r.url in (lab.BASE+'/api/game',lab.BASE+'/api/move'):
            cmd=r.post_data_json
            actions.append(cmd['action'])
            flow.log('command', **{k:cmd[k] for k in ('request_id','action','entry_generation','key','target','mode','slot') if k in cmd})
    def open_player(k):
        p = ui.open_page(browser)
        hero, = ui.login(p,k)
        assert hero['name']==ui.NAMES['AB'.index(k)] and hero['map']=='057' and hero['cell']==[91,110]
        if k=='A':
            p.on('request',record)
        p.locator('#character-selection label').filter(has_text=hero['name']).click()
        with p.expect_response(lab.BASE+'/api/characters/select') as result:
            ui.click(p,'进入游戏')
        assert result.value.status==202
        ui.phase(p,'online')
        desktop.arrive(p,'057','91,110')
        return p,hero['id']
    a,aid = open_player('A')
    first = flow.refresh(a)
    assert len([r for r in desktop.pet_rows(a) if r['place']=='team' and int(r['hp'])>0])==3
    assert quantity(a)>=(2 if desktop.meter(a,CARD+':first-child .mp')<15 else 1)
    assert int(a.locator('#skill-list option[value=fireball]').get_attribute('data-level'))>0
    assert ui.paths['/api/login']==1
    pixels = {}
    order = roster(a,first,pixels)
    b,bid = open_player('B')
    assert aid!=bid
    maps(a,b)
    gestures(a,b,bid)
    a.locator('#pet-list').select_option(order[0])
    a.locator('#pet-move').click()
    assert a.locator('#world').get_attribute('data-pet-move')==order[0]
    before = len(actions)
    desktop.walk(a,'003')
    assert actions[before:]==['navigate']
    assert not a.locator('#world[data-pet-move]').count()
    assert not a.locator('#walk-destination option[value="003"]').count()
    assert a.locator('#walk-destination option[value="057"]').count()==1
    assert a.locator('#world').get_attribute('data-pets')=='3'
    field = flow.refresh(a)
    assert cards(a,field,'north',pixels)==order
    mini(a,'A')
    hint(a,111,113,'原版提示 · 马吉利塔方向')
    assert '马吉利塔北部方向' not in a.locator('#minimap-tip').inner_text()
    a.keyboard.press('Escape')
    desktop.move(a,'003',27,182)
    switch(a,actions)
    quick(a,actions)
    desktop.walk(a,'057')
    desktop.move(a,'057',91,110)
    saved = flow.refresh(a)
    assert cards(a,saved,'returned',pixels)==order
    ui.logout(a)
    a.context.close()
    a,new_id = open_player('A')
    state = flow.refresh(a)
    assert new_id==aid and state['epoch']>saved['epoch']
    assert cards(a,state,'relogin',pixels)==order
    assert flow.assets(state)==flow.assets(saved)
    assert not a.locator('#assist-potion').is_checked()
    no_shortcuts(a)
    ui.logout(a)
    a.context.close()
    assert not ui.errors and not ui.paths['/live-connection.js']
    assert ui.paths['/api/login']==ui.paths['/api/logout']==3
    assert site.check()['active']==0
    own,observer = ledger(site,[aid,bid])
    for row in (own,observer):
        assert row['map']=='057' and row['cell']==[91,110]
    assert int(own['wallet'])==int(state['world']['player']['gold'])
    assert own['receipts']==state['world']['game']['version']
    return dict(portraits=pixels,actions=actions,owner=own,observer=observer,slots=order,
                exclusions='see README.md for unavailable controls and manual checks')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',choices=[n for n in lab.PINS if re.fullmatch(r'rc\d+',n)])
    parser.add_argument('group')
    args=parser.parse_args()
    assert lab.BASE==flow.ORIGIN and re.fullmatch(r'desktop(?:-[a-z0-9]+)*',args.group)
    site=lab.Installation(args.installation)
    assert not site.baseline['active']
    ui.BASE,ui.URL=lab.BASE,desktop.URL
    ui.credentials=site.players(args.group)
    assert set(ui.credentials)==set('AB') and len({u for u,_ in ui.credentials.values()})==2
    salt=hashlib.sha256((args.installation+'/'+args.group).encode()).hexdigest()[:6]
    ui.NAMES[:2]=['晨雨'+salt,'暮雪'+salt]
    ui.ART=Path(tempfile.mkdtemp(prefix='controls-',dir=lab.LAB))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=False,args=['--no-proxy-server'])
        try:
            flow.save('run',dict(site.proof,cluster=site.system_id,platform=platform.platform(),
                                group=args.group,chrome=browser.version,script=lab.digest(Path(__file__)),
                                source=lab.digest(REVIEW),viewport=[1360,920]))
            flow.save('result',run(browser,site))
            print('finished controls',flush=True)
        finally:
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):
            print(Path(f.filename).name,f.lineno,f.name,flush=True)
        raise SystemExit(type(exc).__name__) from None
