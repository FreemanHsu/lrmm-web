"""rc6high/rc7high. Only UI writes, local read-only state and ledger checks."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import traceback

from ..fixture import high_accounts
from ..lab import BASE, ROOT, Installation
from ..progression.main import Network
from ..storage.main import Session, verify_save
from ..workshop.main import OUTPUT, projected, save, digest
from ..extension.evidence import revision
from ..petchecks.main import snap, pet_move
from ..party.main import ORIGIN
from ..desktop import run as d
from ..walking.main import here, wait_crew
from .checks import keys, selection, single, trace

CARD='#battle-hud .party-card'
WATCH="""()=>{
 const events=[];
 for(const type of ['keydown','pointerdown','pointerup','pointermove','click']){
  document.addEventListener(type,e=>{
   if(!e.isTrusted||(type==='pointermove'&&!e.buttons))return;
   const target=e.target.closest('.party-card')?'card':e.target.id;
   events.push([type,type==='keydown'?e.code:type==='pointermove'?e.buttons:e.button,
               e.ctrlKey,e.shiftKey,target,e.clientX,e.clientY]);
  },true);
 }
 window.groupTrace=events;
}"""


def status(p):
    return p.evaluate("""()=>({
      list:document.querySelector('#pet-list').value,
      multiple:document.querySelector('#pet-list').multiple,
      selected:[...document.querySelectorAll('#battle-hud .party-card.selected')].map(e=>e.dataset.id),
      focus:document.activeElement.id,
      message:document.querySelector('#battle-status').textContent
    })""")


def mapping(p):
    return keys(p.evaluate("""()=>[...document.querySelectorAll('#skill-quick button')].map((b,i)=>
       [document.querySelector('#skill-list').options[i].value,b.id,b.textContent])"""))


def positions(p):
    return {a['id']:a['cell'] for a in d.pet_rows(p) if a['place']=='team'}


class Group(Session):
    def run(self,site,row):
        p=self.open_slot(row,'C',0)
        d.arrive(p,'057','91,110')
        p.locator('#skill-list').select_option('fireball')
        d.game(p,'skill-learn')
        p.locator('#quick-fireball:enabled').wait_for()
        base=mapping(p)
        ids=[a['id'] for a in sorted(snap(p)['world']['pets'],key=lambda a:a['slot'])]
        assert len(set(ids))==len(ids)==3
        a,b,c=ids
        pet_move(self,p,a,'team',2,c)
        pet_move(self,p,a,'team',0,c)
        for first in (True,False):
            phase='initial' if first else 'relogin'
            sends=[]
            def record(req):
                if req.url in (BASE+'/api/game',BASE+'/api/move'):
                    body=req.post_data_json
                    sends.append([body['action'],body.get('target')])
            p.on('request',record)
            p.evaluate(WATCH)
            p.locator('#center').click()
            p.wait_for_timeout(350)
            cards=p.locator(CARD)
            def verify(label,uid):
                observation=status(p)
                self.note(phase+'-'+label,observed=observation,requests=sends)
                selection(observation,uid)
                assert mapping(p)==base and not sends
            cards.nth(1).click()
            verify('one',a)
            if first:
                for n in (2,2):
                    cards.nth(n).click(modifiers=['Shift'])
                    verify('shift',b)
                p.keyboard.press('Backquote')
                verify('all',b)
                for n in range(1,9):
                    p.keyboard.press('ControlLeft+Digit'+str(n))
                    verify('store-'+str(n),b)
                field=p.locator('#path-x')
                field.fill('')
                field.press('Digit1')
                assert field.input_value()=='1'
                verify('editor',b)
                p.locator('#center').click()
                world=p.locator('#world')
                world.scroll_into_view_if_needed()
                box=world.bounding_box()
                def point(x,y):
                    return box['x']+box['width']*x,box['y']+box['height']*y
                p.mouse.move(*point(.32,.28))
                p.mouse.down(button='right')
                p.mouse.move(*point(.68,.67),steps=15)
                p.mouse.up(button='right')
                verify('rectangle',b)
                self.r.ui.shot(p,'rectangle')
            cards.nth(3).click()
            for n in (1,2,3,4,6,7,8,5):
                p.keyboard.press('Digit'+str(n))
                if n==1:
                    p.locator('#battle-status').filter(has_text='请选择怪物').wait_for(state='attached')
                verify('recall-'+str(n),c)
            if first:
                # Default group 5 includes the owner in the legacy client.
                # Observe a normal ground click separately from the single-pet button.
                self.r.world.cell(p,96,110)
                d.arrive(p,'057','96,110')
                self.note('ground',requests=sends,hero=here(p),pets=positions(p))
                assert [r[0] for r in sends]==['move']
                d.move(p,'057',91,110)
                p.wait_for_timeout(800)
                sends.clear()
                home=positions(p)
                assert all(home.values())
                cards.nth(1).click()
                cards.nth(2).click(modifiers=['Shift'])
                p.keyboard.press('Digit7')
                verify('subset',b)
                p.locator('#pet-move').click()
                assert p.locator('#world').get_attribute('data-pet-move')==b
                self.r.world.cell(p,95,114)
                expected=dict(home,**{b:'95,114'})
                wait_crew(p,ids,[tuple(map(int,expected[i].split(','))) for i in ids])
                after=positions(p)
                single(home,after,b,'95,114',sends)
                assert here(p)==(91,110)
                self.note('subset-move',before=home,after=after,requests=sends)
                self.r.ui.shot(p,'single')
                req,ack=d.press(p,'#pet-follow','game')
                assert req['target']==b and ack['result']=='宠物跟随'
                wait_crew(p,ids,[tuple(map(int,home[i].split(','))) for i in ids])
                sends.clear()
                fire=p.locator('#quick-fireball')
                fire.drag_to(p.locator('#skill-quick button').nth(1))
                verify('overwrite',b)
                fire.click(button='right')
                verify('clear',b)
                p.locator('#center').click()
                p.keyboard.press('Tab')
                verify('page',b)
                p.keyboard.press('Shift+Tab')
                verify('reverse',b)
            p.wait_for_timeout(300)
            events=p.evaluate('window.groupTrace')
            save(self.out/(phase+'.json'),dict(events=events,bindings=mapping(p)))
            trace(events,first)
            assert not sends and mapping(p)==base
            self.r.ui.shot(p,phase)
            end=snap(p)
            p.remove_listener("request",record)
            self.r.ui.logout(p)
            if first:
                saved=verify_save(site,end)
                p.reload()
                chars=self.r.ui.login(p,'C')
                hero,=[v for v in chars if v['id']==row['ids'][0]]
                self.r.world.enter(p,hero['name'],hero['id'])
                renewed=snap(p)
                assert projected(renewed)==projected(end) and renewed['epoch']>end['epoch']
            else:
                assert verify_save(site,end)==saved
                p.context.close()
        return dict(saved=saved,bindings=base,ids=ids,legacy_groups_observed=False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6high','rc7high'])
    parser.add_argument('group',choices=['high15','high16'])
    args=parser.parse_args()
    for key in list(os.environ):
        if key.startswith(('PG','S1_','LRMM_','DEBUG','PWDEBUG')):
            del os.environ[key]
    site=Installation(args.installation)
    assert not site.baseline['active'] and BASE==ORIGIN
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    rows=high_accounts(site,args.group,storage=True)[2:3]
    ids=','.join(r['ids'][0] for r in rows)
    assert site.query(f"""SELECT count(*) FROM characters c JOIN character_assets a ON a.character_id=c.id
        WHERE c.id IN ({ids}) AND c.slot=0 AND a.state->>'version'='1'
        AND NOT EXISTS (SELECT FROM kill_settlements WHERE character_id=c.id)""")==[1]
    players={k:(r['account'],r['password']) for k,r in zip('C',rows,strict=True)}
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=OUTPUT,prefix='groupkeys-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui=route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials=out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        w=Group(browser,route,out,Network(out))
        try:
            save(out/'run.json',dict(site.proof,group=args.group,chrome=browser.version,
                 platform=platform.platform(),system_id=site.system_id,rules=site.baseline['rules_digest'],
                 synthetic=True,net_time_credit=0,
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            result=w.run(site,rows[0])
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==2
            assert not site.check()['active']
            save(out/'result.json',result)
            print('verified groupkeys',flush=True)
        finally:
            w.log.close()
            w.net.file.close()
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        for frame in traceback.extract_tb(error.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(error).__name__) from None
