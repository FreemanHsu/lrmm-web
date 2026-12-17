"""Five isolated 094 encounters. Gameplay uses the ordinary Chrome UI only."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
if not __debug__ or ROOT != Path('/Users/jun/.codex/worktrees/server-v0-10/lrmm-web') or ROOT != Path.cwd():
    raise SystemExit('Requires the designated worktree and assertions')
sys.path.insert(0, str(ROOT))
from server.acceptance import audit
from server.acceptance.s7b import browser as party
from server.acceptance.s7c.browser import balances, settlements_sql
from server.acceptance.v010.party import digest, launch, levels, query, safe, ui, web_audit, world
from server.acceptance.v010.party6_check import BOSS, HP, PLAN, verify

HOME = (59,63)


def ledger(ids, manifest):
    rows = {r['id']:r for r in query(audit.accounts_sql(ids),manifest)}
    assert len(set(ids)) == len(ids) and set(rows) == set(ids)
    audit.check(rows)
    return rows


def deaths(ids, manifest):
    # The S7-C projection accepts exactly three IDs. Repeat our own first ID
    # to pad a short IN-list. Preserve one transaction for all six seats.
    parts = []
    for i in range(0,len(ids),3):
        batch = ids[i:i+3]
        parts.append('('+settlements_sql(batch+[batch[0]]*(3-len(batch)))+')')
    out = {}
    for d in query(' UNION ALL '.join(parts),manifest):
        assert d == out.setdefault(d['id'],d)
    return out


def pristine(accounts, manifest):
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
    assert query(sql,manifest) == [6]
    for r in ledger(ids,manifest).values():
        assert r['receipts'] == 1 and r['level']==180 and r['map']=='094' and r['cell']==[59,53]
        assert r['wallet']=='25000' and r['state']['bound_gold']==25000
        assert [g['reason'] for g in r['gp']]==['high_fixture']
        assert not r['picks'] and not r['kills'] and not r['trades']
    assert not deaths(ids,manifest)


def enter(browser, account, index):
    p = ui.open_page(browser)
    p.on('dialog',lambda d:d.accept())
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


def roster(pages,ids):
    if len(ids)==1:
        party.check_roster(pages[0],[])
        return dict(id='',version=0,mode='round')
    group = party.view(pages[0])['party']['id']
    assert group
    rows = [party.check_roster(p,ids,ids[0],group) for p in pages]
    assert len({(r['version'],r['mode']) for r in rows})==1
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


def fight(pages,ids,active,prior,manifest,base_xp):
    team = roster(pages,ids)
    enemy = ready(pages,ids)
    assert enemy not in prior
    before = ledger(ids,manifest)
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
        current = deaths(ids,manifest)
        if enemy in current and current[enemy]['unclaimed']==0:
            break
        assert time.monotonic()<deadline
        leader.wait_for_timeout(250)
    assert set(current)==set(prior)|{enemy}
    assert all(current[k]==v for k,v in prior.items())
    for p in pages:
        p.locator('#drop-list option[data-mine=true]').first.wait_for(state='detached')
    after = ledger(ids,manifest)
    report = verify(current[enemy],ids,active,team,before,after,opening,balances(pages),
                    base_xp,elapsed,offsets)
    report.update(boss=BOSS,zone='094',hp=HP,combat_potions=pots,
                  template=[levels.PLAN[1][k%2][1] for k in range(len(ids))],
                  kill_sha256=hashlib.sha256(enemy.encode()).hexdigest())
    prior.update(current)
    return report


def run(browser,accounts,package):
    book = json.loads((ROOT/'server/content/v010.json').read_bytes())
    manifest = book['id']
    curve = web_audit.curve(ROOT/'server/internal/combat/catalog.go')
    base_xp = ((curve[180]-curve[179])//108)*4
    pristine(accounts,manifest)
    pages, ids, prior, reports = [], [], {}, []
    for count,active in PLAN:
        while len(pages)<count:
            k = len(pages)
            page = enter(browser,accounts[k],k)
            pages.append(page)
            ids.append(accounts[k]['ids'][1])
            if k==1:
                party.act(pages[0],'create')
            if k:
                party.join(pages[0],page,ids[k])
                party.close(pages[0])
                party.close(page)
        assert len({p.context for p in pages})==count
        report = fight(pages,ids,active,prior,manifest,base_xp)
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
        if party.view(p)['team']:
            party.act(p,'leave')
            party.close(p)
    proof = []
    for cid,p in zip(ids,pages):
        snap = world.reset(p)
        assert snap['world']['player']['id']==cid
        captured = web_audit.capture(snap,book,curve)
        checked = web_audit.verify(captured,query(web_audit.query_sql(captured),manifest))
        proof.append(dict(level=180,quests=[],ledger=checked))
    for p in pages:
        ui.logout(p)
    assert deaths(ids,manifest)==prior
    assert sum(r['kills'] for r in ledger(ids,manifest).values())==len(PLAN)
    data = dict(synthetic=True,net_time_credit=0,package=package,manifest=manifest,
                chrome=browser.version,contexts=6,encounters=reports)
    (ui.ART/'party6.json').write_text(json.dumps(data,indent=2)+'\n')
    return proof


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('package',type=Path)
    cli.add_argument('credentials',type=Path,nargs=3)
    args = cli.parse_args()
    assert args.package==args.package.resolve() and args.package==Path('/Users/jun/lrmm-v010')
    assert digest(args.package/'lrmm')==digest(ROOT/'var/s1/lrmm')
    subprocess.run(['shasum','-a','256','-c','SHA256SUMS'],cwd=args.package,check=True,stdout=subprocess.DEVNULL)
    package = digest(args.package/'SHA256SUMS')
    batches = [levels.private_accounts(f) for f in args.credentials]
    assert len({r['account'] for batch in batches for r in batch})==9
    assert len({cid for batch in batches for r in batch for cid in r['ids']})==18
    accounts = [r for batch in batches for r in batch[:2]]
    credentials = {key:(r['account'],r['password']) for key,r in zip('ABCDEF',accounts)}
    launch(lambda browser:run(browser,accounts,package),credentials,'party')


if __name__=='__main__':
    safe(main)
