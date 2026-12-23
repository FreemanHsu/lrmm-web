"""Real Chrome observations on the prepared desktop pair. No game API calls."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import tempfile
import traceback

from PIL import Image

from server.acceptance.client11 import lab
from server.acceptance.client11.walking.checks import followers, zone
from server.acceptance.client11.compat.peer import ledger
from server.acceptance.client11.controls.main import seat
from server.acceptance.client11.desktop import run as d
from server.acceptance.client11.drain import assert_idle
from server.acceptance.client11.party import main as flow
from server.acceptance.s1 import browser as ui

HERE = Path(__file__).parent
WEB = lab.ROOT/'web'
TRACE = "window[Symbol.for('client11.layers.trace')]"
MINI = '#minimap-canvas'
HOME = (91,110)
HIDE = (82,107)
STEPS = [(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0)]
A = '/appearance/type0-hb000-hw000-a0-w5911-c8569-hair-layer4-v2/atlas.png'
BARE = A.replace('hw000','unarmed').replace('w5911','w0')
B = BARE.replace('type0-hb000','type1-hb100').replace('8569','10719')


def fixtures():
    world = json.JSONDecoder().raw_decode((WEB/'world-data.js').read_text().split(' = ',2)[2])[0]
    o, = [r for r in world['objects'] if r['id']==376]
    t = world['textures'][o['texture']]
    assert o['visible'] and o['fade_enabled'] and o['category']==0
    assert [o['x']+t['dx'],o['y']+t['dy'],o['y']]==[5893,274,560]
    assert [t[k] for k in ['sx','sy','w','h']]==[536,1807,303,387]
    atlas = json.loads((lab.ROOT/'server/internal/maps/atlas.json').read_text())
    ground = base64.b64decode(atlas['zones']['057']['ground'])
    for x,y in [HOME,HIDE]+[(91+i,110+j) for i in range(-3,4) for j in range(-3,4)]:
        assert ground[x*32+y//8]>>(y%8)&1
    packs = json.loads((WEB/'avatar-assets.js').read_text().split('=',1)[1].strip().rstrip(';'))
    packs = {'/'+v['atlas']:v for v in packs.values() if '/'+v['atlas'] in (A,BARE,B)}
    assert len(packs)==3
    return packs


def clips(frames,pack):
    index = {}
    for clip in pack['clips']:
        if clip['action'] in (0,1):
            for step in clip['steps']:
                index.setdefault(step['tile'],set()).add((clip['action'],clip['direction']))
    hits = {str(i):set() for i in range(8)}
    for f in frames:
        for v in f['images']:
            if v['path']!='/'+pack['atlas']:
                continue
            assert v['alpha']==1 and [v['w'],v['h']]==[pack['tile_width'],pack['tile_height']]
            tile = v['sy']//v['h']*pack['atlas_columns'] + v['sx']//v['w']
            for action,direction in index.get(tile,()):
                if action==1:
                    hits[str(direction)].add(tile)
    return {k:sorted(v) for k,v in hits.items()}


def markers(data, ids):
    slots = data['slots']
    assert data['owner'] and data['legend'].startswith('■ 自己')
    assert [(s['slot'],s['id']) for s in slots]==sorted(ids.items())
    assert len(data['probes'])==len(ids)
    cells=followers(zone(data['map']),tuple(data['cell']))
    for s,p in zip(slots,data['probes']):
        assert s['hp']>0 and s['slot']==p['slot'] and p['hits']>=3, p
        assert tuple(s['cell'])==cells[s['slot']]
    for i,count in enumerate(data['total']):
        assert (count>12)==(i in ids), (i,count)
        assert ('◜ '+str(i+1) in data['legend'])==(i in ids)
    label = '出战宠物 '+ '、'.join(str(i+1) for i in sorted(ids))
    assert (label in data['aria']) if ids else ('出战宠物' not in data['aria'])


gaps=[]


def minimap(p, label, ids):
    panel=p.locator('#minimap-panel')
    if not panel.is_visible():
        p.locator('#minimap-toggle').click()
    p.locator(MINI).wait_for()
    p.locator('#minimap-legend').filter(has_text='■ 自己').wait_for()
    p.wait_for_timeout(460)
    data=p.locator(MINI).evaluate((HERE/'pixels.js').read_text())
    flow.save(label,data)
    ui.shot(p,label)
    try:
        markers(data,ids)
    except AssertionError:
        gaps.append(label)
        flow.log("marker-gap",label=label)
    p.locator('#minimap-toggle').click()
    panel.wait_for(state='hidden')
    return data


def read(p,label):
    frames=p.evaluate('()=>{const t='+TRACE+';if(t.errors)throw Error("trace");return t.frames.splice(0)}')
    flow.save('frames-'+label,frames)
    return frames


def wait_pack(p, path):
    p.wait_for_function("src=>"+TRACE+".frames.slice(-2).length===2&&"+TRACE+
                        ".frames.slice(-2).every(f=>f.images.some(x=>x.path===src))",arg=path)


def settled(p,label,path):
    p.wait_for_timeout(310)
    wait_pack(p,path)
    frames=read(p,label)
    assert all([v['path'] for v in f['images'] if '/type0-' in v['path']]==[path] for f in frames[-2:])
    ui.shot(p,label)
    return frames


def transition(a,b,part,kind,uid,restore,weapon,armor,label):
    if restore:
        a.locator(f'#game-bag li[data-id="{uid}"][data-kind="{kind}"] button').click()
        cmd,_=d.press(a,'#item-equip','game')
    else:
        cmd,_=d.press(a,'#unequip-'+part,'game')
    assert cmd['target']==uid and cmd['action']==('equip' if restore else 'unequip')
    a.locator(f'#world[data-weapon="{weapon}"][data-armor="{armor}"]').wait_for()
    path=A if weapon else BARE
    for p,k in ((a,'A'),(b,'B')):
        p.bring_to_front()
        settled(p,k+label,path)
    a.bring_to_front()


def layers(a,b):
    a.locator('#economy-toggle').click()
    items={}
    for part,kind in [('weapon',5911),('armor',5905)]:
        items[part]=a.locator(f'#gear-list [data-kind="{kind}"]').get_attribute('data-id')
        assert items[part]
    transition(a,b,'weapon',5911,items['weapon'],False,0,5905,'unarmed')
    transition(a,b,'armor',5905,items['armor'],False,0,0,'plain')
    transition(a,b,'weapon',5911,items['weapon'],True,5911,0,'armed')
    transition(a,b,'armor',5905,items['armor'],True,5911,5905,'restored')
    a.locator('#economy-toggle').click()
    return items


def compare_pixels(f,image):
    obj=f['fade']
    assert abs(obj['alpha']-128/255)<.0001
    assert f['order'].index(A)<f['order'].index('376')
    assert len(obj['probes'])==2
    for p in obj['probes']:
        src=image.getpixel((536+p['x']-obj['x'],1807+p['y']-obj['y']))
        assert src[3]==255
        expected=[round((128*s+127*b)/255) for s,b in zip(src,p['before'])]
        assert max(abs(v-w) for v,w in zip(p['after'],expected))<=3, (p,src)
        assert p['before']!=p['after']


def shade(a,b):
    a.bring_to_front()
    a.locator('#center').click()
    for p in (a,b):
        read(p,'pre-'+('owner' if p==a else 'observer'))
    a.wait_for_timeout(180)
    d.move(a,'057',*HIDE)
    a.wait_for_timeout(350)
    a.evaluate('()=>'+TRACE+'.readPixels(true)')
    a.wait_for_timeout(180)
    a.evaluate('()=>'+TRACE+'.readPixels(false)')
    inside=settled(a,'inside',A)
    frames=[f for f in inside if f.get('fade',{}).get('probes')]
    assert len(frames)>=2
    with Image.open(WEB/'objects-atlas.png') as src:
        image=src.convert('RGBA')
        for frame in frames:
            compare_pixels(frame,image)
    b.bring_to_front()
    remote=settled(b,'observer',A)
    assert all(f['fade']['alpha']==1 for f in remote[-2:])
    a.bring_to_front()
    d.move(a,'057',*HOME)
    outside=settled(a,'outside',A)
    assert all(f['fade']['alpha']==1 for f in outside[-2:])
    samples=[f['fade']['alpha'] for f in inside+outside if 'fade' in f]
    assert samples[0]==samples[-1]==1 and min(samples)<.51
    return dict(probes=len(frames),samples=len(samples),alpha=sorted(set(samples)))


def enter(browser,k):
    p=ui.open_page(browser)
    p.evaluate((HERE/'observe.js').read_text())
    hero,=ui.login(p,k)
    assert hero['name']==ui.NAMES['AB'.index(k)] and hero['map']=='057' and hero['cell']==list(HOME)
    p.locator('#character-selection label').filter(has_text=hero['name']).click()
    ui.click(p,'进入游戏')
    ui.phase(p,'online')
    d.arrive(p,'057','91,110')
    p.locator('#social-toggle').wait_for()
    wait_pack(p,A if k=='A' else B)
    return p,hero['id']


def slots(p):
    rows=[r for r in d.pet_rows(p) if r['place']=='team']
    assert len(rows)==3 and sorted(int(r['kind']) for r in rows)==[2,5,5]
    assert all(int(r['hp'])>0 for r in rows)
    return {int(r['slot']):r['id'] for r in rows}


def travel(p,zone,ids):
    read(p,'before-'+zone)
    d.walk(p,zone)
    p.wait_for_timeout(400)
    snap=minimap(p,'map-'+zone,ids)
    frames=read(p,'entered-'+zone)
    base='/' if zone=='057' else '/maps/'+zone+'/'
    ground=base+'ground-atlas.png'
    start=next(i for i,f in enumerate(frames) if f['ground']==ground)
    for f in frames[start:]:
        assert f['ground']==ground and all(v==base+'objects-atlas.png' for v in f['objects'])
        assert f['map'] in (None,zone) or f==frames[start]
    assert A in frames[start]['order'] and snap['map']==zone
    return int(snap['entry'])


def run(browser,site,packs):
    a,aid=enter(browser,'A')
    order=slots(a)
    assert len(order)==3
    assert a.locator('#world').get_attribute('data-weapon')=='5911'
    assert a.locator('#world').get_attribute('data-armor')=='5905'
    actions=[]
    def record(req):
        if req.url in [lab.BASE+'/api/game',lab.BASE+'/api/move']:
            body=req.post_data_json
            actions.append({k:body[k] for k in ('action','target','slot','request_id','entry_generation','x','y') if k in body})
            flow.log('submit',**actions[-1])
    a.on('request',record)
    v0=int(a.locator('#battle-panel').get_attribute('data-version'))
    first=minimap(a,'initial',order)
    assert len([row for row in d.pet_rows(a) if row['place']=='pocket'])<=17
    assert a.locator('#game-bag li').count()<=78
    for width,height in [(1280,720),(1366,768),(1440,900),(1920,1080)]:
        a.set_viewport_size(dict(width=width,height=height))
        minimap(a,'viewport-'+str(width),order)
    a.set_viewport_size(dict(width=1360,height=920))
    assert not actions
    for i in (2,1,0):
        seat(a,order[i],'pocket',None)
        minimap(a,'recall-'+str(i),{j:order[j] for j in range(i)})
    for i in (0,1,2):
        seat(a,order[i],'team',i)
        minimap(a,'deploy-'+str(i),{j:order[j] for j in range(i+1)})
    assert slots(a)==order
    b,bid=enter(browser,'B')
    b.locator('#world[data-peer-pets="3"]').wait_for()
    minimap(b,'observer-empty',{})
    a.bring_to_front()
    a.locator('#world[data-peers="1"]').wait_for()
    restored=layers(a,b)
    for p in (a,b):
        read(p,'start-'+('a' if p==a else 'b'))
    for dx,dy in STEPS:
        d.move(a,'057',91+3*dx,110+3*dy)
        d.move(a,'057',*HOME)
    directions={}
    for p,k in [(a,'A'),(b,'B')]:
        p.bring_to_front()
        directions[k]=clips(settled(p,'walk-'+k,A),packs[A])
    flow.save('directions',directions)
    fade=shade(a,b)
    ui.logout(b)
    b.context.close()
    a.bring_to_front()
    north=travel(a,'003',order)
    home=travel(a,'057',order)
    assert int(first['entry'])<north<home
    d.move(a,'057',*HOME)
    assert slots(a)==order
    minimap(a,'returned',order)
    saved=flow.refresh(a)
    ui.logout(a)
    a.context.close()
    a,new=enter(browser,'A')
    assert new==aid and slots(a)==order
    minimap(a,'relogin',order)
    final=flow.refresh(a)
    assert final['epoch']>saved['epoch'] and flow.assets(final)==flow.assets(saved)
    ui.logout(a)
    a.context.close()
    b,new=enter(browser,'B')
    assert new==bid and not d.pet_rows(b)
    minimap(b,'observer-relogin',{})
    ui.logout(b)
    b.context.close()
    assert not ui.errors and site.check()['active']==0
    leases=assert_idle(site)
    owner,peer=ledger(site,[aid,bid])
    for r in (owner,peer):
        assert r['map']=='057' and r['cell']==list(HOME)
    assert owner['receipts']==final['world']['game']['version']==v0+10
    game=[c for c in actions if 'request_id' in c]
    assert [c['action'] for c in game]==['pet_pocket']*3+['pet_team']*3+['unequip']*2+['equip']*2
    assert len({c['request_id'] for c in game})==len(game)
    return dict(markerGaps=gaps,leases=leases,owner=owner,peer=peer,actions=actions,fade=fade,slots=order,
                restored=restored,directions=directions,missing={k:[i for i,v in x.items() if not v]
                for k,x in directions.items()},limits='see README.md')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',choices=[v for v in lab.PINS if re.fullmatch(r'rc[0-9]+',v)])
    parser.add_argument('group',nargs='?',default='desktop')
    args=parser.parse_args()
    assert re.fullmatch('desktop(?:-[a-z0-9]+)*',args.group) and lab.BASE==flow.ORIGIN
    packs=fixtures()
    site=lab.Installation(args.installation)
    assert site.baseline['active']==0
    ui.credentials=site.players(args.group)
    ui.BASE,ui.URL=lab.BASE,d.URL
    salt=hashlib.sha256((args.installation+'/'+args.group).encode()).hexdigest()[:6]
    ui.NAMES[:2]=['晨雨'+salt,'暮雪'+salt]
    ui.ART=Path(tempfile.mkdtemp(prefix='layers-',dir=lab.LAB))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=False,args=['--no-proxy-server'])
        try:
            flow.save('run',dict(site.proof,cluster=site.system_id,chrome=browser.version,
                                group=args.group,source={p.name:lab.digest(p) for p in HERE.iterdir() if p.is_file()}))
            result=run(browser,site,packs)
            flow.save('result',result)
            print('Marker gaps',gaps,'Missing movement directions',result['missing'],flush=True)
            assert not gaps, 'inspect markerGaps'
        finally:
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        for f in traceback.extract_tb(error.__traceback__):
            print(Path(f.filename).name,f.lineno,f.name,flush=True)
        raise SystemExit(type(error).__name__) from None
