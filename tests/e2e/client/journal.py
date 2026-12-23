"""Ordinary player, quest journal/whole-stack movements and receipts on rc6/rc7."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import traceback

from .lab import BASE, ROOT, Installation
from .progression.main import Network, account, OUTPUT
from .extension.evidence import revision
from .workshop.main import Workshop, projected, save, digest
from .storage.main import verify_save
from .desktop import run as d


GROUPS={'main':'主线','side':'支线','bounty':'悬赏','challenge':'挑战'}


def group_name(name):
    if not re.fullmatch(r'journal[1-9][0-9]*',name):
        raise ValueError('fresh journal group')
    return name


def rearranged(bag,uid,slot):
    source,=[x for x in bag if x['id']==uid]
    assert slot!=source['slot'] and slot in range(80)
    return {x['id']:dict(x,slot=slot if x['id']==uid else
                        source['slot'] if x['slot']==slot else x['slot']) for x in bag}


def contents(bag):
    sums=Counter()
    for item in bag:
        sums[item['kind'],bool(item.get('bound'))]+=item['qty']
    return sums


class Journal(Workshop):
    def inspect(self,p,snap,label):
        rows=snap['world']['game']['quests']['rows']
        assert len(set(q['id'] for q in rows))==len(rows)==80
        before=self.r.ui.paths['/api/game']
        select=p.locator('#quest-list')
        assert select.locator('option').count()==80
        found=[]
        longest=max(rows,key=lambda q:len(q['dialog']))['id']
        for q in rows:
            select.select_option(str(q['id']))
            current=select.locator('option:checked')
            assert current.text_content().endswith(f" · {GROUPS[q['category']]} {q['id']} {q['title']}")
            for field in ('map','state','near','allowed'):
                assert current.get_attribute('data-'+field)==str(q[field]).lower()
            cell=','.join(map(str,q['cell']))
            assert p.locator('#quest-npc').text_content()==f"{q['npc']} · {q['map']} ({cell})"
            for key in ('dialog','objective','reward','reason'):
                node=p.locator('#quest-'+key)
                assert node.text_content()==(q[key] or '')
            dims=p.locator('#quest-panel').evaluate("""panel=>['npc','dialog','objective','reward','reason']
                .map(k=>panel.querySelector('#quest-'+k)).filter(n=>n.textContent).map(n=>{
                const r=n.getBoundingClientRect();return {name:n.id,width:r.width,height:r.height,
                 top:r.top,bottom:r.bottom,overflow:n.scrollWidth>n.clientWidth+1||n.scrollHeight>n.clientHeight+1}})""")
            assert p.locator('#quest-submit').is_disabled()==(not q['near'] or q['state']==2 and not q['repeat'])
            if q['id']==longest:
                p.locator('#quest-dialog').scroll_into_view_if_needed()
                self.r.ui.shot(p,label+'-longest')
            found.append(dict(id=q['id'],dims=dims,layout_issue=any(
                r['overflow'] or r['height']==0 or r['width']==0 or i and r['top']<dims[i-1]['bottom']-1
                for i,r in enumerate(dims))))
        save(self.out/(label+'.json'),dict(rows=rows,layout=found))
        assert before==self.r.ui.paths['/api/game']
        self.note('catalog',label=label,longest=longest,groups=dict(Counter(q['category'] for q in rows)),
                  issues=[r['id'] for r in found if r['layout_issue']])
        return rows

    def run(self,site):
        p=self.enter('A',0)
        d.game(p,'grant-gold')
        self.r.market.panel(p)
        for key in ('equipment','supplies'):
            d.game(p,'grant-'+key)
        from tests.e2e.progression.levels import snapshot
        reset=self.r.world.reset
        def bag():
            return snapshot(p)['world']['game']['bag']
        initial=snapshot(p)['world']['game']
        for item in initial['bag']:
            desc=initial['economy']['items'][str(item['kind'])]
            row=p.locator(f"""#game-bag [data-id="{item['id']}"] button""")
            row.click()
            assert row.get_attribute('aria-pressed')=='true'
            assert desc['name'] in row.inner_text() and ('绑定' in row.inner_text())==bool(item.get('bound'))
            assert desc['name'] in p.locator('#item-name').inner_text()
            detail=p.locator('#item-description').text_content()
            assert (desc.get('description') or '') in detail
            if desc.get('level'):
                assert 'Lv.'+str(desc['level']) in detail
            if desc.get('limit',0)>1:
                assert '堆叠上限 '+str(desc['limit']) in detail
            self.note('item',kind=item['kind'],detail=detail)
        self.r.ui.shot(p,'description')
        hp,=[x for x in initial['bag'] if x['kind']==8344]
        mp,=[x for x in initial['bag'] if x['kind']==8345]
        def choose():
            p.locator(f"""#game-bag [data-id="{hp['id']}"] button""").click()
        choose()
        slot,amount=p.locator('#item-slot'),p.locator('#item-amount')
        count=self.r.ui.paths['/api/game']
        for n in (0,81,hp['slot']+1):
            slot.fill(str(n))
            assert all(p.locator('#item-'+key).is_disabled() for key in ('move','split','merge'))
        slot.fill('80')
        for n in (0,hp['qty'],hp['qty']+1):
            amount.fill(str(n))
            assert p.locator('#item-split').is_disabled()
        amount.fill('2')
        self.r.market.panel(p,False)
        self.r.market.panel(p)
        assert self.r.ui.paths['/api/game']==count and initial['bag']==bag()
        for dest in (79,mp['slot']):
            old=bag()
            choose()
            slot.fill(str(dest+1))
            amount.fill('2')
            result=self.confirm(p,'item-move','move',True)
            assert rearranged(old,hp['id'],dest)=={i['id']:i for i in bag()}
            self.note('move',slot=dest,ack=result)
        choose()
        slot.fill('79')
        amount.fill('2')
        receipt=self.confirm(p,'item-split','split',True)
        split=bag()
        assert len(split)==len(initial['bag'])+1 and contents(split)==contents(initial['bag'])
        assert any(x['kind']==8344 and x['qty']==2 and x['slot']==78 and x['bound'] for x in split)
        self.note('split',ack=receipt)
        self.r.market.panel(p)
        result=d.game(p,'item-sort')
        items=sorted(bag(),key=lambda x:x['slot'])
        assert [x['slot'] for x in items]==list(range(len(initial['bag'])))
        assert contents(items)==contents(initial['bag'])
        assert [x['kind'] for x in items]==sorted(x['kind'] for x in items)
        self.note('sort',ack=result,slots=len(items))
        self.r.market.panel(p,False)
        p.locator('#quest-list').select_option('401')
        p.locator('#quest-submit:enabled').wait_for()
        result=d.game(p,'quest-submit')
        self.note('accept',ack=result)
        snap=reset(p)
        rows=self.inspect(p,snap,'first')
        assert any(q['id']==401 and q['state']==1 for q in rows)
        before=projected(snap)
        saved=verify_save(site,snap)
        self.logout(p)
        p=self.enter('A',0,before)
        returned=reset(p)
        assert self.inspect(p,returned,'returned')==rows
        assert verify_save(site,returned)==saved
        self.logout(p)
        return dict(mode='journal',stages=len(rows),recovered=self.drops,saved=saved,
                    groups=dict(Counter(q['category'] for q in rows)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('installation',choices=['rc6','rc7'])
    parser.add_argument('group',type=group_name)
    args = parser.parse_args()
    for key in list(os.environ):
        if key.startswith(('PG','DEBUG','PWDEBUG','S1_','LRMM_')):
            del os.environ[key]
    site = Installation(args.installation)
    assert not site.baseline['active']
    assert site.baseline['rules_digest']==revision(site.baseline['rules_version'],site.proof['catalog'])['digest']
    players = site.players(args.group)
    assert set(players)=={'A'}
    account(site,players['A'][0])
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=OUTPUT,prefix='journal-'))
    print(out,flush=True)
    from server.acceptance.v010.play import route
    ui = route.ui
    ui.ART,ui.BASE,ui.URL,ui.credentials = out,BASE,BASE+'/?mode=remake',players
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        network = Network(out)
        w = Journal(browser,route,out,network)
        try:
            save(out/'run.json',dict(site.proof,group=args.group,system_id=site.system_id,
                 chrome=browser.version,platform=platform.platform(),rules=site.baseline['rules_digest'],
                 scripts={n:digest(Path(__file__).with_name(n)) for n in ('journal.py',)},
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()))
            result = w.run(site)
            assert not ui.errors and not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==2
            assert not site.check()['active']
            save(out/'result.json',result)
            print('verified journal',flush=True)
        finally:
            w.log.close()
            network.file.close()
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__) from None
