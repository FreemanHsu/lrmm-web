"""A is the actual platform being tested. B only accepts the in-game invitation."""
import argparse
import json
import os
import re
import secrets
import tempfile
import time
from pathlib import Path

from server.acceptance import audit
from server.acceptance.client11 import lab
from server.acceptance.client11.desktop import run as desktop
from server.acceptance.client11.party import main as party
from server.acceptance.s1 import browser as ui


def ledger(site, ids):
    assert len(ids)==len(set(ids))==2
    rows={r['id']:r for r in site.query(audit.accounts_sql(ids,recovered=True))}
    assert set(rows)==set(ids)
    audit.check(rows)
    return [{k:rows[i][k] for k in ('wallet','bank','experience','kills','picks','trades','map','cell','receipts')}
            for i in ids]


def prepare(site, browser, group, path):
    assert not path.exists()
    suffix=''.join(secrets.choice('清泉雪山夜明月风云雨林木星海') for _ in range(6))
    ui.NAMES=['行者'+suffix,'同行'+suffix]
    ids=[]
    for i,k in enumerate('AB'):
        p=ui.open_page(browser)
        assert not ui.login(p,k)
        cid=ui.create(p,i)
        ids.append(cid)
        p.locator('#character-selection label').filter(has_text=ui.NAMES[i]).click()
        ui.click(p,'进入游戏')
        ui.phase(p,'online')
        p.locator(f'#world[data-player="{cid}"]').wait_for()
        if k=='A':
            desktop.game(p,'grant-gold')
            p.locator('#economy-toggle').click()
            desktop.game(p,'grant-supplies')
            p.locator('#economy-toggle').click()
            if p.locator('#game-auto').get_attribute('aria-pressed')=='false':
                desktop.game(p,'game-auto')
            desktop.game(p,'pet-grant-2')
            desktop.deploy(p)
        desktop.walk(p,'003')
        desktop.move(p,'003',40,187)
        ui.logout(p)
        p.context.close()
    assert not ui.errors and site.check()['active']==0
    before=ledger(site,ids)
    for r in before:
        assert r['map']=='003' and r['cell']==[40,187] and r['kills']==0 and not r['trades']
    lab.save(path,dict(site.proof,cluster=site.system_id,ids=ids,group=group,before=before,names=ui.NAMES))
    print('Two ordinary players prepared at 003. No platform credit.',flush=True)


def receive(site, browser, seed):
    assert site.system_id==seed['cluster'] and seed['package']==site.proof['package']
    ids=seed['ids']
    ui.NAMES=seed['names']
    before=ledger(site,ids)
    assert before==seed['before']
    p=ui.open_page(browser)
    role,=ui.login(p,'B')
    assert role['id']==ids[1] and role['name']==ui.NAMES[1]
    p.locator('#character-selection label').filter(has_text=role['name']).click()
    ui.click(p,'进入游戏')
    ui.phase(p,'online')
    desktop.arrive(p,'003','40,187')
    p.locator('#social-toggle').click()
    p.locator('#social-chat').click()
    print('Peer ready. Type 你好 in nearby chat, then invite the only peer.',flush=True)
    chat=p.locator('#chat-messages li[data-channel=nearby]').filter(
        has=p.locator('small').filter(has_text=re.compile('附近 '+re.escape(ui.NAMES[0])+'$')),
        has_text=re.compile('你好$'))
    chat.locator('p').wait_for(timeout=900000)
    assert chat.count()==1 and chat.locator('p').inner_text()=='你好'
    ui.shot(p,'ime')
    p.locator('#social-close').click()
    p.locator('#trade-toggle').click()
    p.locator('#trade-accept').wait_for(timeout=240000)
    t=party.social(p)['trade']
    assert t['phase']=='invited' and t['from']==ids[0] and not t['history']
    assert party.click(p,'#trade-accept','trade')['key']==t['id']
    p.locator('#trade-cancel').wait_for()
    opened=party.social(p)['trade']
    assert opened['phase']=='open' and opened['id']==t['id']
    ui.shot(p,'open')
    print('Offer open. Cancel from A.',flush=True)
    p.locator('#trade-toggle[data-active=false]').wait_for(timeout=150000)
    assert time.time()*1000<opened['expires']
    after=party.social(p)['trade']
    assert after['phase']=='idle' and not after['history']
    ui.shot(p,'closed')
    ui.logout(p)
    p.context.close()
    assert not ui.errors and ui.paths['/api/logout']==1
    lab.save(ui.ART/'peer.json',dict(invite=t,open=opened,after=after,logout=True,nearby=True))
    print('Peer logged out. Move, defeat one amber, refresh A and log out.',flush=True)


def verify(site, seed, path):
    proof=json.loads(lab.owned(path/'run.json',private=True).read_bytes())
    assert proof['group']==seed['group'] and proof['cluster']==seed['cluster']==site.system_id
    assert proof['package']==seed['package']==site.proof['package']
    assert proof['action']=='receive'
    record=json.loads(lab.owned(path/'peer.json',private=True).read_bytes())
    assert record['logout'] and record['nearby']
    t=record['invite']
    assert t['from']==seed['ids'][0] and t['id']==record['open']['id']
    assert [record[k]['phase'] for k in ('invite','open','after')]==['invited','open','idle']
    assert not record['after']['history']
    assert site.check()['active']==0
    a,b=ledger(site,seed['ids'])
    assert b==seed['before'][1] and not a['trades'] and a['map']=='003'
    assert int(a['experience'])>0 and a['kills'] and a['receipts']>seed['before'][0]['receipts']
    assert int(a['wallet'])>int(seed['before'][0]['wallet'])
    lab.save(path/'accounting.json',dict(before=seed['before'],after=[a,b]))
    print('No trade settlement. A kills, XP, GP, picks',a['kills'],a['experience'],a['wallet'],a['picks'])


def run(site, group, action, prior=None):
    assert re.fullmatch(r'(safari|windows|chrome)[1-9][0-9]*',group)
    assert site.check()['active']==0
    seed=site.credentials(group+'-roles')
    if action=='verify':
        assert prior and re.fullmatch('compat-[a-z0-9_]{8}',prior)
        verify(site,json.loads(lab.owned(seed,private=True).read_bytes()),
               lab.owned(lab.LAB/prior,directory=True,private=True))
        return
    for key in list(os.environ):
        if key.startswith(('DEBUG','PWDEBUG','S1_','PG','LRMM_')):
            del os.environ[key]
    ui.BASE,ui.URL=lab.BASE,lab.BASE+'/?mode=remake'
    ui.credentials=site.players(group)
    assert set(ui.credentials)==set('AB')
    ui.ART=Path(tempfile.mkdtemp(prefix='compat-',dir=lab.LAB))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',args=['--no-proxy-server'])
        lab.save(ui.ART/'run.json',dict(site.proof,cluster=site.system_id,group=group,action=action,
                                      peer_chrome=browser.version))
        if action=='prepare':
            prepare(site,browser,group,seed)
        elif action=='receive':
            receive(site,browser,json.loads(lab.owned(seed,private=True).read_bytes()))
        browser.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('site',choices=tuple(lab.PINS))
    parser.add_argument('group')
    parser.add_argument('action',choices=('prepare','receive','verify'))
    parser.add_argument('--prior')
    a=parser.parse_args()
    run(lab.Installation(a.site),a.group,a.action,a.prior)
