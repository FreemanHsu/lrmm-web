"""Run ONLY as the owner of the isolated 11D lab. Requires a freshly reviewed plan."""
import argparse
import json
import os
import sys
import traceback

from .deploy import OLD, NEW, READ, load, publish, downgrade, save
from . import admin, evidence
from tests.e2e.client.lab import BASE


def run(token,pin):
    folder,sites = load(token,pin)
    assert all(not os.path.lexists(s.root/'var') for s in sites.values())
    old,new = sites['old'],sites['new']
    for key in list(os.environ):
        if key.startswith(('PG','LRMM_','S1_','DEBUG','PWDEBUG')):
            os.environ.pop(key)
    from . import play
    from .play import ui, party, snapshot
    web = old.root/'web'
    # Previously signed packages retain their original file layout.
    if (web/'src').is_dir():
        connection_path, entry_path = 'src/core/connection.js', 'src/ui/entry.js'
    else:
        connection_path, entry_path = 'remake-connection.js', 'remake.js'
    connection = (web/connection_path).read_text()
    assert 'X-LRMM-Content' in connection and 'location.reload()' in connection
    assert "'resume'" in (web/entry_path).read_text()
    old.setup()
    old.start()
    old.provision('journey',2)
    ui.ART,ui.BASE,ui.URL = folder,BASE,BASE+'/?mode=remake'
    ui.credentials = old.players('journey')
    with ui.sync_playwright() as pw:
        def launch():
            return pw.chromium.launch(executable_path=ui.CHROME,headless=True,
                   args=['--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE ::1, EXCLUDE 127.0.0.1','--disable-background-networking'])
        browser = launch()
        save(folder/'run.json',dict(plan=pin,chrome=browser.version,origin=BASE,token=token))
        p = play.page(browser,OLD)
        cid = play.enter(p)
        assert play.client_assets(p)==(249,0)
        baseline = play.play(p,folder/'amber',5)
        ui.logout(p)
        p.context.close()
        p = play.page(browser,OLD)
        play.enter(p,expected=cid,epoch=2)
        assert party.assets(snapshot(p))==baseline
        play.book(p,5)
        waiting,prior = admin.login(browser,old)
        admin.preview(waiting,prior,'casual')
        frozen = play.freeze(p,cid,folder)
        print('401 complete. Publishing to fresh restore.',flush=True)
        publish(folder,old,new)
        assert admin.click(waiting,'#confirm','confirm',401)['code']=='SESSION_EXPIRED'
        waiting.context.close()
        play.resume(p,frozen,cid,baseline,folder)
        browser.close()

        print('Fresh Chrome, permissions, presets, expired drafts.',flush=True)
        browser = launch()
        pending = admin.controls(browser,new,folder)
        p = play.page(browser)
        play.enter(p,expected=cid,epoch=4)
        assert play.client_assets(p)==(250,1) and party.assets(snapshot(p))==baseline
        play.expired(p,pending,folder)
        print('Hunting 232 and delivering 901.',flush=True)
        upgraded = play.play(p,folder/'mountain',232)
        assert upgraded['grants']['quest:401'] and upgraded['grants']['quest:901']
        assert all(any(pet['id']==prior['id'] and pet['kind']==prior['kind'] for pet in upgraded['pets'])
                   for prior in baseline['pets'])
        assert not ui.errors
        both = play.trade(browser,p)
        save(folder/'post-trade.json',both)
        browser.close()

        def relog(label):
            clean = launch()
            logins = {}
            for key in 'AB':
                row = both[key]
                p = play.page(clean,READ if label=='recovered' else NEW)
                epoch = (5 if key=='A' else 2)+int(label=='recovered')
                play.enter(p,key,expected=row['hero']['id'],epoch=epoch)
                current = snapshot(p)
                if label=='recovered' and key=='A':
                    pet, = (r for r in row['pets'] if r['kind']==232)
                    assert pet['core_rate']==40 and pet['core_pity']==25
                    row = dict(row,pets=[dict(r,core_rate=0,core_pity=0) if r['kind']==232 else r
                                         for r in row['pets']])
                    dex = current['world']['game']['pets']['dex']
                    assert dex['recipes_total']==121
                    record, = (r for r in dex['pets'] if r['kind']==232)
                    assert record['core_rate']==record['core_pity']==0
                assert party.assets(current)==row and play.client_assets(p)==(250,1)
                if key=='A':
                    for quest,kind in [(401,5),(901,232)]:
                        p.locator('#quest-list').select_option(str(quest))
                        assert p.locator('#quest-submit').is_disabled()
                        play.book(p,kind,disabled=label=="recovered" and kind==232)
                ui.shot(p,label+'-'+key)
                ui.logout(p)
                logins[key] = p.timeline
                p.context.close()
            clean.close()
            assert not ui.errors
            save(folder/(label+'.json'),dict(reloaded=['A','B'],unchanged=True,logins=logins))

        relog('published')
        # The read edition has no 232 core counter. Check both the independently
        # reloaded player views and the entire stopped-writing rehearsal world.
        totals, = new.query("""SELECT json_build_object('characters',count(*),
            'pending_232',count(*) FILTER (WHERE (state::jsonb->'pity') ? '232'))
            FROM character_assets""")
        evidence.retirement(both,totals)
        save(folder/'retirement.json',totals)
        print('Blocking incompatible downgrade. Opening separate compatible restore.',flush=True)
        read = sites['read']
        downgrade(folder,new,sites['reject'],read)
        relog('recovered')
        assert read.check()['active']==0
        read.call('stop')
        assert all(not os.path.lexists(s.data/'postmaster.pid') and
                   not os.path.lexists(s.profile/'server.pid') for s in sites.values())
        result = dict(plan=pin,old=old.proof,new=new.proof,disabled=read.proof,amber=True,increment=True,
                      permissions=True,trade=True,recovered=True,stopped=True)
        save(folder/'report.json',result)
        print(json.dumps(result))


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('token')
    ap.add_argument('pin')
    try:
        run(**vars(ap.parse_args()))
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith('/Users/jun/.codex/worktrees/client-11/lrmm-web/server/'):
                print(frame.filename.rsplit('/',2)[-2:],frame.lineno,file=sys.stderr)
        if hasattr(exc,'stderr') and exc.stderr:
            # The controller has no password arguments. Do not print request contents.
            stderr = exc.stderr
            if isinstance(stderr,bytes):
                stderr = stderr.decode(errors='replace')
            print(stderr[-400:],file=sys.stderr)
        raise SystemExit(type(exc).__name__+' (no credit, inspect stage files and owned PIDs)') from None
