"""Read-only journal interactions after normal login and character creation."""
import argparse
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import traceback

from ..lab import BASE, ROOT, Installation
from ..desktop.run import Desktop, VIEWS, GEOMETRY, layout_issues
from ..party.main import ui, refresh, save, digest, OUTPUT
from ..progression.main import account
from ..panels.checks import category
from .checks import group, sample, issues, coverage, FIELDS

DETAIL=Path(__file__).with_name('detail.js')
ACTIONS=('game','move','social','party','guild','trade')
SHELL="""()=>{const box=document.querySelector('#battle-panel');
 const visible=id=>{const n=document.getElementById(id),r=n.getBoundingClientRect();
 return {rendered:!!n.getClientRects().length,hit:n.contains(document.elementFromPoint(
   r.left+r.width/2,r.top+r.height/2)),top:r.top,height:r.height}};
 return {focus:document.activeElement.id,scroll:box.scrollTop,max:box.scrollHeight-box.clientHeight,
  document:[scrollX,scrollY],choice:document.querySelector('#quest-list').value,
  list:visible('quest-list'),hero:visible('battle-hud'),chat:visible('social-toggle'),
  quick:visible('skill-quick'),world:visible('world'),modal:document.querySelectorAll('dialog[open]').length}}"""


def guard(p, attempts):
    def reject(route):
        attempts.append(route.request.url.rsplit('/',1)[-1])
        route.abort()
    p.route(re.compile('^'+re.escape(BASE)+'/api/('+'|'.join(ACTIONS)+')$'),reject)


def projection(state):
    w=state['world']
    assert w['map']=='057' and w['player']['cell']==[91,110] and not w['game']['version']
    return dict(player=w['player'],quests=w['game']['quests'],bag=w['game']['bag'],
                pets=w['game']['pets']['list'],version=w['game']['version'])


def inspect(p,view,state):
    width,height=view
    rows=state['world']['game']['quests']['rows']
    choices={row['id']:row for row in rows}
    ids=sample(rows)
    report=dict(view=[width,height],epoch=state['epoch'],longest=ids[-1],
                categories=sorted({choices[k]['category'] for k in ids}),
                selected=[],issues=[],steps=[],shots={},metrics=[],details=[])
    def expect(ok,label):
        if not ok:
            report['issues'].append(label)
    def shot(label):
        name=f'{width}-{label}'
        ui.shot(p,name)
        report['shots'][label]=digest(ui.ART/(name+'.png'))
    def step(label):
        rec=p.evaluate(SHELL)
        report['steps'].append(dict(label=label,**rec))
        expect(rec['document']==[0,0],label+'-document-scroll')
        return rec
    def measure(selector,label,center=False):
        n=p.locator(selector)
        if center:
            n.evaluate("""n=>{const box=document.querySelector('#battle-panel');
                const b=box.getBoundingClientRect(),r=n.getBoundingClientRect();
                box.scrollTop+=r.top-b.top+(r.height-box.clientHeight)/2}""")
        metrics=n.evaluate(GEOMETRY)
        errors=layout_issues(view,metrics)
        report['metrics'].append(dict(label=label,selector=selector,metrics=metrics,issues=errors))
        report['issues'].extend(label+'-'+e for e in errors)
        return metrics
    def jump(name,label):
        sel='#jump-'+name
        measure(sel,label)
        p.locator(sel).click()
        rec=step(label)
        expect(rec['focus']==sel[1:],label+'-focus')
        return rec

    select=p.locator('#quest-list')
    select.locator('option').first.wait_for(state='attached')
    expect(select.locator('option').count()==80,'catalog-count')
    p.locator('#center').click()
    step('start')
    p.keyboard.press('q')
    step('legacy-q')
    shot('key')
    jump('quest-panel','open')
    measure('#quest-list','list',True)
    select.select_option('1')
    world=p.locator('#world')
    p.wait_for_timeout(250)
    x,y=world.evaluate('c=>[c.clientWidth/2,(.5-72/c.height)*c.clientHeight]')
    world.click(position=dict(x=x,y=y))
    rec=step('npc-401')
    expect(rec['choice']=='401','canvas-npc')
    shot('npc')
    for key in ids:
        row=choices[key]
        measure('#quest-list',f'choice-{key}',True)
        select.focus()
        select.select_option(str(key))
        v=p.locator('#quest-panel').evaluate(DETAIL.read_text())
        report['selected'].append(int(v['id']))
        report['details'].append(v)
        report['issues'].extend(str(key)+'-'+err for err in issues(row,v))
        for field in FIELDS:
            if not v['fields'][field]['text']:
                continue
            measure('#quest-'+field,f'{key}-{field}',True)
            if key==ids[-1] and field in ('dialog','reward'):
                focused=p.locator('#quest-panel').evaluate(DETAIL.read_text())['fields'][field]
                report['long-'+field]=focused
                expect(bool(focused['lines']) and all(x['hit'] for x in focused['lines'] if x['width']>0),
                       'long-'+field+'-line-hit')
                shot('long-'+field)
        measure('#quest-submit',f'{key}-submit',True)
        if key==401:
            shot('submit')
    measure('#quest-dialog','before-wheel',True)
    before=step('wheel-start')
    panel=p.locator('#battle-panel').bounding_box()
    p.mouse.move(panel['x']+panel['width']*.55,panel['y']+panel['height']*.55)
    p.mouse.wheel(0,-240 if before['scroll']>150 else 240)
    p.wait_for_timeout(350)
    after=step('wheel-end')
    expect(after['scroll']!=before['scroll'] or before['max']==0,'wheel-no-effect')
    expect(after['choice']==str(ids[-1]),'wheel-changed-choice')
    shot('wheel')
    measure('#quest-list','cancel-list',True)
    select.click()
    p.keyboard.press('Escape')
    cancel=step('escape')
    expect(cancel['choice']==str(ids[-1]),'escape-changed-choice')
    shot('escape')
    p.locator('#social-toggle').click()
    p.locator('#social-chat').click()
    field=p.locator('#chat-text')
    field.click()
    chat=step('chat-focus')
    for key in ('q','m','n','1'):
        field.press(key)
    typed=step('chat-typed')
    expect(field.input_value()=='qmn1' and typed['focus']=='chat-text','chat-input')
    expect(typed['choice']==chat['choice'] and typed['scroll']==chat['scroll'],'chat-shortcut')
    expect(p.locator('#minimap-panel').is_hidden(),'chat-map')
    shot('chat')
    field.press('Escape')
    expect(p.locator('#chat-panel').is_hidden(),'chat-escape')
    expect(step('chat-escape')['focus']=='social-toggle','chat-return')
    battle=jump('battle-hud','battle')
    expect(battle['hero']['hit'],'battle-hidden')
    shot('battle')
    expect(jump('quest-panel','return')['choice']==str(ids[-1]),'switch-choice')
    jump('battle-hud','end')
    report['screenshot_count']=len(report['shots'])
    save(str(width),report)
    print(width,'selected',report['selected'],'issues',report['issues'],flush=True)
    return report


def run(site,browser):
    desktop=Desktop(browser,ui.ART)
    reports=[]
    attempts=[]
    epochs=[]
    baseline=None
    for index,view in enumerate([*VIEWS.items(),(1280,720)]):
        desktop.view=view
        p=desktop.connect('A',fresh=index==0)
        guard(p,attempts)
        state=refresh(p)
        if baseline is None:
            baseline=projection(state)
        assert projection(state)==baseline and state['epoch'] not in epochs
        epochs.append(state['epoch'])
        if index<4:
            reports.append(inspect(p,view,state))
            again=refresh(p)
            assert again['epoch']==state['epoch'] and projection(again)==baseline
            assert again['world']['player']['id']==desktop.identity['A']
        else:
            p.locator('#jump-quest-panel').click()
            p.locator('#quest-list').select_option(str(reports[0]['longest']))
            p.locator('#quest-dialog').scroll_into_view_if_needed()
            ui.shot(p,'independent')
        ui.logout(p)
        p.context.close()
        save('write-check',dict(attempts=attempts,counts={k:ui.paths['/api/'+k] for k in ACTIONS}))
        assert not attempts and not any(ui.paths['/api/'+k] for k in ACTIONS)
    found=coverage(reports)
    final=site.check()
    assert not final['active'] and final['characters']==site.baseline['characters']+1
    assert all(final[k]==site.baseline[k] for k in ('accounts','gold','bank'))
    cid=int(desktop.identity['A'])
    count,=site.query(f"""SELECT json_build_object('game',count(*) FILTER(WHERE kind='game'),
        'logout',count(*) FILTER(WHERE kind='logout')) FROM public.receipts WHERE account=(SELECT account FROM public.characters WHERE id={cid})""")
    assert count==dict(game=0,logout=5)
    assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==5
    assert not ui.errors and not ui.paths['/live-connection.js']
    save('result',dict(epochs=epochs,attempts=attempts,receipts=count,issues=found,
                       widths=list(VIEWS),same_projection=True,independent=True,
                       shots=sum(r['screenshot_count'] for r in reports)))
    if found:
        raise SystemExit('Review recorded geometry or interaction issues')
    print('Verified current controls only',flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['winpc2','winpc3','winpc4'])
    parser.add_argument('group',type=group)
    args=parser.parse_args()
    site=Installation(args.installation)
    assert not site.baseline['active']
    ui.credentials=site.players(args.group)
    assert set(ui.credentials)=={'A'}
    account(site,ui.credentials['A'][0])
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    ui.BASE,ui.URL=BASE,BASE+'/?mode=remake'
    ui.ART=Path(tempfile.mkdtemp(prefix='panelviews-',dir=OUTPUT))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            save('run',dict(site.proof,group=args.group,system_id=site.system_id,
                platform=platform.platform(),chrome=browser.version,
                scripts={f.name:digest(f) for f in [Path(__file__),DETAIL,DETAIL.with_name('checks.py')]},
                head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            run(site,browser)
        finally:
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__+' '+category(exc)) from None
