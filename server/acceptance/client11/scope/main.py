"""Observe the A6 scope of a disposable two-player Chrome session. No verdicts."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re
import secrets
import tempfile
from urllib.parse import urlsplit

from server.acceptance.client11 import lab
from server.acceptance.client11.boundaries.contracts import contracts
from server.acceptance.client11.boundaries.run import identity
from server.acceptance.client11.compat.peer import ledger
from server.acceptance.client11.party import main as flow
from server.acceptance.client11.social import main as social
from server.acceptance.s1 import browser as ui
from .catalog import COUNTS, SCREENS, observe, rows

READS = {'social/view','characters/templates'}
GAME = ('grant:gold','grant:equipment','grant:supplies','quest_start:401','pet_grant:2','pet_team')
ORDER = {
    'A': [*('game/'+cmd for cmd in GAME),'guild/create','guild/approve','party/create','party/invite'],
    'B': ['guild/apply','party/accept'],
}


class Fence:
    """Only allow the next ordinary setup action from each separate context."""
    def __init__(self, key):
        self.queue = ['login','characters/create','characters/select',*ORDER[key],
                      'logout','login','characters/select','logout']
        self.sent, self.blocked, self.expected = [], 0, {}
        self.reads = Counter()

    def permit(self, path, body):
        if path in READS:
            self.reads[path] += 1
            return True
        token = path
        if path in ('game','guild','party'):
            token += '/'+body.get('action','')
            if path == 'game' and token != 'game/pet_team':
                token += ':'+str(body.get('target',''))
        elif path not in ('login','characters/create','characters/select','logout'):
            return False
        if not self.queue or self.queue[0] != token:
            return False
        if token in ('game/pet_team','guild/apply','guild/approve','party/invite','party/accept',
                     'characters/select') and token not in self.expected:
            return False
        if any(body.get(k) != v for k,v in self.expected.get(token,{}).items()):
            return False
        self.sent.append(self.queue.pop(0))
        return True

    def route(self, route):
        req = route.request
        path = urlsplit(req.url).path.removeprefix('/api/')
        if req.method == 'GET' or (req.method == 'POST' and self.permit(path, req.post_data_json)):
            return route.fallback()  # includes the context's localhost-only guard
        self.blocked += 1
        return route.abort()

    def report(self):
        return dict(sent=self.sent, blocked=self.blocked, reads=self.reads, remaining=self.queue)


# A nonempty rect means rendered, not necessarily unobscured or inside a scrollport.
# Options use the parent select for visibility. Never read form values or markup.
SCAN = r"""root=>{
 const selector='button,summary,input,textarea,select,option,a[href],[role="button"],[role="menuitem"],[role="tab"],[data-action]';
 const controls=Array.from(root.querySelectorAll(selector), n=>{
   const parent=n.tagName==='OPTION'?n.closest('select'):n;
   const hidden=n.closest('[hidden]')||!parent||!parent.getClientRects().length||
     getComputedStyle(parent).visibility!=='visible';
   const disabled=n.matches(':disabled')||parent?.matches(':disabled')||n.closest('[inert],[aria-disabled="true"]');
   const label=[n.tagName==='SELECT'?'':n.textContent,n.getAttribute('aria-label'),
     n.title,n.placeholder,n.getAttribute('aria-keyshortcuts')].filter(Boolean).join(' ').trim();
   return {tag:n.tagName,id:n.id||parent?.id||'',action:n.dataset.action||'',label,
     state:hidden?'hidden':disabled?'disabled':'enabled'};
 });
 const lines=root.innerText.split(/\n/).map(x=>x.trim()).filter(Boolean);
 return {controls,lines};
}"""


def snapshot(p, label, snaps):
    root, anchor, role = SCREENS[label]
    assert label not in snaps
    p.locator(root).wait_for()
    node = p.locator(anchor).first
    node.wait_for()
    node.scroll_into_view_if_needed()
    data = p.locator(root).evaluate(SCAN)
    assert data['controls']
    data.update(role=role, root=root, anchor=anchor,
                hints=[i for i,t in enumerate(data['lines']) if re.search(
                    '只|仅|未开放|未支持|不可|不允许|无法|限制|不提供|禁止|最多|需|尚未|暂不|不支持|上限|未学习',t)])
    assert not any(value in str(data) for pair in ui.credentials.values() for value in pair)
    lab.save(ui.ART/(label+'.json'), data)
    ui.shot(p,label)
    snaps[label] = data


def enter(browser, key, fence, snaps, cid=None):
    p = ui.open_page(browser)
    p.route(re.compile('^'+re.escape(lab.BASE+'/api/')), fence.route)
    index = 'AB'.index(key)
    if cid is None and key == 'A':
        p.locator('#entry-music summary').click()
        snapshot(p,'login',snaps)
    roster = ui.login(p, key)
    if cid is None:
        assert not roster
        if key == 'A':
            ui.click(p,'创建新角色')
            p.locator('button[data-template="0"]').wait_for()
            snapshot(p,'create',snaps)
            ui.click(p,'返回选角')
        cid = ui.create(p,index)
        if key == 'A':
            snapshot(p,'select',snaps)
    else:
        c, = roster
        assert c['id'] == cid and c['map'] == '057' and c['name'] == ui.NAMES[index]
        assert int(c['gold']) == (1000 if key == 'A' else 0)
    fence.expected['characters/select'] = {'character_id':cid}
    p.locator('#character-selection label').filter(has_text=ui.NAMES[index]).click()
    ui.click(p,'进入游戏')
    identity(p,cid)
    return p,cid


def observe_initial(a,bid,snaps):
    a.locator(f'#nearby-players [data-peer="{bid}"]').wait_for()
    for label in ('scene','battle','skills','quest','music'):
        snapshot(a,label,snaps)
    a.locator('#world').click(button='right')
    a.locator('#player-menu strong').filter(has_text=ui.NAMES[1]).wait_for()
    snapshot(a,'peer',snaps)
    a.locator('#player-menu button').filter(has_text='关闭').click()
    a.locator('#trade-toggle').click()
    snapshot(a,'trade',snaps)
    a.locator('#trade-close').click()
    for tab,label in [('chat','chat'),('friends','friends')]:
        social.chat(a,tab)
        snapshot(a,label,snaps)
    social.close(a)


def prepare(a, guard, snaps):
    flow.game(a,'grant-gold')
    a.locator('#economy-toggle').click()
    for control in ('grant-equipment','grant-supplies'):
        flow.game(a,control)
    a.locator('#game-bag li[data-kind="5911"] button').click()
    snapshot(a,'inventory',snaps)
    for service,label in [('shop','shop'),('storage','store')]:
        a.locator('#'+service+'-open').click()
        a.locator('#'+service+'-quote').filter(has_text='报价有效').wait_for()
        snapshot(a,label,snaps)
    a.locator('#economy-toggle').click()
    a.locator('#quest-list').select_option('401')
    flow.game(a,'quest-submit')
    assert a.locator('#quest-submit').inner_text() == '交付任务'
    snapshot(a,'accepted',snaps)
    flow.game(a,'pet-grant-2')
    pet = a.locator('#pet-list option[data-kind="2"]')
    uid = pet.get_attribute('data-id')
    assert uid and pet.get_attribute('data-place') == 'pocket'
    a.locator('#pet-list').select_option(uid)
    snapshot(a,'pet',snaps)
    guard.expected['game/pet_team'] = {'target':uid}
    a.locator('#pet-slot').fill('')
    flow.game(a,'pet-team')
    assert pet.get_attribute('data-place') == 'team'
    snapshot(a,'teamPet',snaps)
    return uid


def groups(a,b,ids,guards,snaps):
    assert not social.guild(a)
    snapshot(a,'found',snaps)
    name = '远行'+secrets.token_hex(4)
    a.locator('#guild-title').fill(name)
    a.locator('#guild-intro').fill('一起远行')
    social.act(a,'create')
    g = social.guild(a)
    assert g['name'] == name
    key = g['id']
    assert not social.guild(b)
    b.locator(f'#guild-body [data-action=apply][data-key="{key}"]').wait_for()
    snapshot(b,'directory',snaps)
    guards['B'].expected['guild/apply'] = {'key':key}
    social.act(b,'apply',key)
    guards['A'].expected['guild/approve'] = {'key':key,'target':ids['B']}
    social.act(a,'approve',key,ids['B'])
    roles = {ids['A']:'leader',ids['B']:'member'}
    for p,label in [(a,'chief'),(b,'member')]:
        social.roles(p,key,roles)
        snapshot(p,label,snaps)
        social.close(p)
        p.locator('#party-toggle').click()
    flow.click(a,'#party-body [data-action=create]','party')
    bid = ids['B']
    guards['A'].expected['party/invite'] = {'target':bid}
    flow.click(a,f'#party-body [data-action=invite][data-target="{bid}"]','party')
    accept = b.locator('#party-body [data-action=accept]')
    invitation = accept.get_attribute('data-key')
    assert invitation
    guards['B'].expected['party/accept'] = {'key':invitation}
    flow.click(b,'#party-body [data-action=accept]','party')
    for p,label in [(a,'lead'),(b,'mate')]:
        p.locator('#party-title').filter(has_text='2 / 6').wait_for()
        snapshot(p,label,snaps)
        p.locator('#party-close').click()
    assert {m['id'] for m in flow.social(a)['party']['members']} == set(ids.values())
    if not a.locator('#minimap-panel').is_visible():
        a.locator('#minimap-toggle').click()
    snapshot(a,'map',snaps)
    a.locator('#minimap-toggle').click()
    return key,roles


def verify_assets(state, cid, gp, uid):
    data = flow.assets(state)
    hero = data['hero']
    assert hero['id'] == cid and hero['map'] == '057' and hero['cell'] == [91,110]
    assert int(hero['gold']) == gp and data['version'] == (len(GAME) if uid else 0)
    if uid:
        pet, = data['pets']
        assert pet['id'] == uid and pet['place'] == 'team' and data['quests']['401'] == 1
        assert data['bag'] and all(data['grants'][k] for k in ('gold','equipment','supplies','pet'))
    else:
        assert not data['pets'] and not data['bag']
    return data


def journey(browser,guards,snaps):
    pages, ids = {}, {}
    for k in 'AB':
        pages[k],ids[k] = enter(browser,k,guards[k],snaps)
    a,b = pages.values()
    observe_initial(a,ids['B'],snaps)
    uid = prepare(a,guards['A'],snaps)
    guild,roles = groups(a,b,ids,guards,snaps)
    before = {}
    for k,p in pages.items():
        s = flow.refresh(p)
        before[k] = dict(epoch=s['epoch'], assets=verify_assets(
            s,ids[k],1000 if k=='A' else 0,uid if k=='A' else None))
        ui.logout(p)
        p.context.close()
    lab.save(ui.ART/'before.json',before)
    after = {}
    for k in 'AB':
        p,_ = enter(browser,k,guards[k],snaps,ids[k])
        s = flow.refresh(p)
        data = verify_assets(s,ids[k],1000 if k=='A' else 0,uid if k=='A' else None)
        assert s['epoch'] > before[k]['epoch'] and before[k]['assets'] == data
        g = social.roles(p,guild,roles)
        snapshot(p,('chief' if k=='A' else 'member')+'Again',snaps)
        social.close(p)
        after[k] = dict(epoch=s['epoch'], assets=data, guild=g['id'], role=roles[ids[k]])
        ui.logout(p)
        p.context.close()
    lab.save(ui.ART/'after.json',after)
    assert not ui.errors and all(not g.queue and not g.blocked for g in guards.values())
    assert snaps.keys() == SCREENS.keys()
    return list(ids.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',choices=['rc6','rc7'])
    parser.add_argument('group',nargs='?',default='scope')
    args = parser.parse_args()
    assert re.fullmatch(r'scope(?:-[a-z0-9]+)?',args.group)
    items, checks = rows(), contracts()
    site = lab.Installation(args.candidate)
    assert site.baseline['active'] == 0 and flow.ORIGIN == lab.BASE
    ui.credentials = site.players(args.group)
    assert set(ui.credentials) == {'A','B'}
    ui.BASE, ui.URL = lab.BASE, lab.BASE+'/?mode=remake'
    ui.ART = Path(tempfile.mkdtemp(prefix=f'scope-{args.candidate}-',dir=lab.LAB))
    print(ui.ART,flush=True)
    guards, snaps = {k:Fence(k) for k in 'AB'}, {}
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome',args=[
            '--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE ::1'])
        lab.save(ui.ART/'run.json',dict(site.proof,chrome=browser.version,headless=True,
                 baseline=site.baseline,source=checks,system=site.system_id,
                 scripts={f.name:hashlib.sha256(f.read_bytes()).hexdigest()
                          for f in Path(__file__).parent.glob('*.py')}))
        try:
            ids = journey(browser,guards,snaps)
        finally:
            browser.close()
            lab.save(ui.ART/'requests.json',{k:v.report() for k,v in guards.items()})
    after = site.check()
    for key,delta in dict(active=0,characters=2,accounts=0,gold=1000,bank=0).items():
        assert after[key] == site.baseline[key]+delta, key
    accounts = ledger(site,ids)
    for account,gp,n in zip(accounts,[1000,0],[len(GAME),0]):
        assert int(account['wallet']) == gp and int(account['bank']) == 0
        assert account['receipts'] == n and account['cell'] == [91,110] and account['map'] == '057'
        assert not any(account[k] for k in ('kills','picks','trades'))
    lab.save(ui.ART/'rows.json',[observe(r,snaps) for r in items])
    lab.save(ui.ART/'observed.json',dict(counts=COUNTS,screens=list(snaps),accounts=accounts,
             after=after,verdict=None,limits='仅当前角色与场景。未尝试未开放动作，未证明后端拒绝。'))
    print('Observed',len(items),'review rows,',len(snaps),'screens. No automatic verdicts.')


if __name__ == '__main__':
    main()
