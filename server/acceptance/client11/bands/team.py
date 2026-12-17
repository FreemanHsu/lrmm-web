"""Candidate edition of v010/party6. Only read the client's own party polls."""
import hashlib
import json
import re
import time

from server.acceptance import audit
from server.acceptance.client11.lab import ROOT
from server.acceptance.client11.party.main import click, social
from server.acceptance.s7c.browser import balances, settlements_sql
from server.acceptance.v010.party6_check import BOSS, HP, PLAN, verify
from server.acceptance.v010.web_audit import web_audit
from .journeys import levels, ui, world

HOME = (59,63)


def ledger(ids, site):
    rows = {r['id']:r for r in site.query(audit.accounts_sql(ids,recovered=True))}
    assert len(set(ids)) == len(ids) and set(rows) == set(ids)
    audit.check(rows)
    return rows


def deaths(ids, site):
    # The S7-C projection accepts exactly three IDs. Repeat our own first ID
    # to pad a short IN-list. Preserve one transaction for all six seats.
    parts = []
    for i in range(0,len(ids),3):
        batch = ids[i:i+3]
        parts.append('('+settlements_sql(batch+[batch[0]]*(3-len(batch)),recovered=True)+')')
    out = {}
    for d in site.query(' UNION ALL '.join(parts)):
        assert d == out.setdefault(d['id'],d)
    return out


def pristine(accounts, site):
    ids = [a['ids'][1] for a in accounts]
    assert len(set(ids)) == 6
    assert all(re.fullmatch('[1-9][0-9]{0,18}',cid) for cid in ids)
    pairs = ','.join("("+cid+",'"+hashlib.sha256(a['account'].encode()).hexdigest()+"')"
                     for a,cid in zip(accounts,ids))
    sql = f"""WITH wanted(id,h) AS (VALUES {pairs})
        SELECT count(*) FROM wanted w JOIN characters c ON c.id=w.id
        JOIN login_leases l ON l.account=c.account
        WHERE c.slot=1 AND encode(sha256(convert_to(c.account,'UTF8')),'hex')=w.h
        AND (l.expires_at IS NULL OR l.expires_at<=now())"""
    assert site.query(sql) == [6]
    for r in ledger(ids,site).values():
        assert r['receipts'] == 1 and r['level']==180 and r['map']=='094' and r['cell']==[59,53]
        assert r['wallet']=='25000' and r['state']['bound_gold']==25000
        assert [g['reason'] for g in r['gp']]==['high_fixture']
        assert not r['picks'] and not r['kills'] and not r['trades']
    assert not deaths(ids,site)


def enter(browser, account, index, net):
    p = ui.open_page(browser)
    net.listen(p,'ABCDEF'[index])
    chars = ui.login(p,'ABCDEF'[index])
    assert len(chars)==2 and {c['id'] for c in chars}==set(account['ids'])
    hero, = [c for c in chars if c['slot']==1]
    spec = levels.PLAN[1][index%2]
    assert hero['id']==account['ids'][1] and (hero['level'],hero['type'])==spec[:2]
    world.enter(p,hero['name'],hero['id'],'094')
    world.wait(p,map='094',layer=102,pets=3)
    assert p.locator('#game-auto').get_attribute('aria-pressed')=='false'
    levels.market.panel(p)
    for kind in spec[-2:]:
        levels.market.choose(p,kind)
        levels.cmd(p,'item-equip')
    levels.market.panel(p,False)
    levels.cmd(p,'game-auto')
    g = levels.snapshot(p)['world']['game']
    assert g['auto'] and (g['weapon'],g['armor'])==spec[-2:]
    levels.move(p,*HOME)
    return p


def action(p,kind,target=''):
    if not p.locator('#party-panel').is_visible():
        p.locator('#party-toggle').click()
    control=f'#party-body button[data-action="{kind}"]'
    if target:
        control+=f'[data-target="{target}"]'
    if kind=='leave':
        p.once('dialog',lambda d:d.accept() if d.type=='confirm' and d.message=='确认退出当前队伍？' else d.dismiss())
    body=click(p,control,'party')
    assert body['action']==kind
    if target:
        assert body['target']==target
    p.locator('#party-close').click()


def roster(pages,ids):
    rows=[]
    for p in pages:
        data=social(p)
        row=data['party']
        assert data['team']==(len(ids)>1)
        if len(ids)==1:
            assert not row['id'] and not row['members'] and not row['leader']
            return dict(id='',version=0,mode='round')
        assert row['leader']==ids[0] and row['id']
        assert [m['id'] for m in row['members']]==ids
        assert all(m['online'] and m['level']==180 and 0<m['hp']<=m['max_hp']
                   and 0<=m['mp']<=m['max_mp'] for m in row['members'])
        rows.append(row)
    assert len({(r['id'],r['version'],r['mode']) for r in rows})==1
    return rows[0]


def ready(pages,ids):
    for p in pages:
        for _ in range(9):
            hp,limit = levels.battle.health(p)
            assert hp>0
            if hp==limit:
                break
            levels.use(p,4338)
        assert hp==limit
        levels.arrive(p,'094',HOME)
    # Wait for the natural 30s boss respawn. Never attack another encounter.
    option = f'#monster-list option[data-kind="{BOSS}"]'
    for p in pages:
        p.locator(option).wait_for(state='attached',timeout=65000)
    targets = {levels.battle.choose(p,BOSS) for p in pages}
    enemy, = targets
    for cid,p in zip(ids,pages):
        snap = levels.snapshot(p)['world']
        assert set(snap['entities']) == set(ids)-{cid}
        assert snap['player']['id']==cid and tuple(snap['player']['cell'])==HOME
        m, = [r for r in snap['monsters'] if r['id']==enemy]
        assert m['kind']==BOSS and m['level']==180 and m['boss'] and m['hp']==m['max_hp']==HP
        assert m['state']=='patrol'
    return enemy


def fight(pages,ids,active,prior,site,base_xp):
    team = roster(pages,ids)
    enemy = ready(pages,ids)
    assert enemy not in prior
    before = ledger(ids,site)
    opening = balances(pages)
    offsets = []
    started = time.monotonic()
    for p in pages[:active]:
        offsets.append(0 if not offsets else round(time.monotonic()-started,4))
        assert p.locator('#monster-list').input_value() == enemy
        with p.expect_response(ui.BASE+'/api/game') as fired:
            levels.cmd(p,'battle-attack')
        body = fired.value.request.post_data_json
        assert fired.value.status==200 and body['action']=='attack' and body['target']==enemy
    offsets.extend([None]*(len(ids)-active))
    leader = pages[0]
    target = leader.locator(f'#monster-list option[value="{enemy}"]')
    pots = 0
    while target.count():
        assert time.monotonic()-started<150
        hp,limit = levels.battle.health(leader)
        assert hp>0
        if hp*2<limit:
            levels.use(leader,4338)
            pots += 1
        leader.wait_for_timeout(150)
    elapsed = time.monotonic()-started
    for p in pages:
        levels.battle.victory(p,enemy,timeout=7000)
        assert levels.battle.health(p)[0]>0
    deadline = time.monotonic()+12
    while True:
        current = deaths(ids,site)
        if enemy in current and current[enemy]['unclaimed']==0:
            break
        assert time.monotonic()<deadline
        leader.wait_for_timeout(250)
    assert set(current)==set(prior)|{enemy}
    assert all(current[k]==v for k,v in prior.items())
    for p in pages:
        p.locator('#drop-list option[data-mine=true]').first.wait_for(state='detached')
    after = ledger(ids,site)
    report = verify(current[enemy],ids,active,team,before,after,opening,balances(pages),
                    base_xp,elapsed,offsets)
    report.update(boss=BOSS,zone='094',hp=HP,combat_potions=pots,
                  template=[levels.PLAN[1][k%2][1] for k in range(len(ids))],
                  kill_sha256=hashlib.sha256(enemy.encode()).hexdigest())
    prior.update(current)
    return report


def run(browser,accounts,site,net):
    book = json.loads((ROOT/'server/content/v010.json').read_bytes())
    assert book['id']==site.proof['catalog']
    curve = web_audit.curve(ROOT/'server/internal/combat/catalog.go')
    base_xp = ((curve[180]-curve[179])//108)*4
    pristine(accounts,site)
    pages, ids, prior, reports = [], [], {}, []
    for count,active in PLAN:
        while len(pages)<count:
            k = len(pages)
            page = enter(browser,accounts[k],k,net)
            pages.append(page)
            ids.append(accounts[k]['ids'][1])
            if k==1:
                action(pages[0],'create')
            if k:
                action(pages[0],'invite',ids[k])
                action(page,'accept')
                for p in (pages[0],page):
                    p.locator('#party-title').filter(has_text=f'{k+1} / 6').wait_for(state='attached')
        assert len({p.context for p in pages})==count
        report = fight(pages,ids,active,prior,site,base_xp)
        reports.append(report)
        print('checked',count,active,report['totals'],flush=True)
        (ui.ART/f'party6-{count}-{active}.json').write_text(json.dumps(report,indent=2)+'\n')
        ui.shot(pages[0],f'party6-{count}-{active}')
    assert len(prior)==len(PLAN)
    for key in ('hero_xp','pet_xp','total_xp','gp'):
        assert reports[1]['totals'][key]==reports[-1]['totals'][key]
    solo = reports[0]
    for row in reports:
        row['relative_to_solo'] = {
            k:round(v/solo['per_active_per_second'][k],4)
            for k,v in row['per_active_per_second'].items()
        }
    # Dissolve through ordinary controls before reloading each participant.
    for p in reversed(pages):
        if social(p)['team']:
            action(p,'leave')
        assert not social(p)['team']
    proof = []
    for cid,p in zip(ids,pages):
        snap = world.reset(p)
        assert snap['world']['player']['id']==cid
        captured = web_audit.capture(snap,book,curve)
        checked = web_audit.verify(captured,site.query(web_audit.query_sql(captured)))
        proof.append(dict(level=180,quests=[],ledger=checked))
    for p in pages:
        ui.logout(p)
        p.context.close()
    # Reopen every role in a new context. A reload alone cannot prove persistence.
    for k,cid in enumerate(ids):
        p=ui.open_page(browser)
        net.listen(p,'ABCDEF'[k])
        hero,=[c for c in ui.login(p,'ABCDEF'[k]) if c['id']==cid]
        world.enter(p,hero['name'],cid,'094')
        assert not social(p)['team']
        captured=web_audit.capture(world.reset(p),book,curve)
        verified=web_audit.verify(captured,site.query(web_audit.query_sql(captured)))
        assert verified==proof[k]['ledger']
        proof[k]['relogin']=True
        ui.logout(p)
        p.context.close()
    assert deaths(ids,site)==prior
    assert sum(r['kills'] for r in ledger(ids,site).values())==len(PLAN)
    data = dict(synthetic=True,net_time_credit=0,package=site.proof["package"],manifest=book["id"],
                chrome=browser.version,contexts=6,encounters=reports)
    (ui.ART/'party6.json').write_text(json.dumps(data,indent=2)+'\n')
    return proof
