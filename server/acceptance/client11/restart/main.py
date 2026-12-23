"""11C02. A single ordinary UI mutation, clean restart and independent readback."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback

from .. import drain, recovery
from ..lab import BASE, ROOT, Installation, digest, owned, save
from . import checks as c, linked

API = BASE+'/api/'


def frozen(site, folder, phase):
    assert site.check()==site.baseline and site.baseline['active']==0
    path = folder/phase
    snap = recovery.snapshot(site,path)
    operations = recovery.operators(site,path)
    assert site.check()==snap[0]==site.baseline
    return (*snap,operations)


def restart(site):
    c.restore_name(site.root.name)
    assert site.root==c.LAB/site.root.name and site.proof['package']==c.PINS[site.root.name]
    assert not os.path.lexists(site.profile/'network.json')
    assert site.check()==site.baseline and site.baseline['active']==0
    # Recheck the restore marker immediately before control stop.
    marker = c.read(c.LAB,site.root.name+'-source')
    assert marker['system_id']==site.system_id and marker['package']==site.proof['package']
    started = time.monotonic()
    recovery.command(site.root,'stop')
    c.stopped(site.root)
    off = time.monotonic()
    recovery.command(site.root,'start')
    current = Installation(site.root.name)
    assert current.proof==site.proof and current.system_id==site.system_id
    assert current.baseline==site.baseline and not set(current.pids).intersection(site.pids)
    return current,dict(stop_seconds=off-started,ready_seconds=time.monotonic()-off,
                        before=site.pids,after=current.pids)


def state(context):
    r = context.request.get(API+'state',max_redirects=0)
    assert r.status==200
    snap = r.json()
    assert snap['ready'] and snap['phase']=='online' and not snap['world']['motion']['moving']
    return snap


def invalid(context):
    # GET only. Do not recreate a command, send a password, or replay a write.
    r = context.request.get(API+'state',max_redirects=0)
    assert r.status==401 and r.json()=={'code':'SESSION_EXPIRED','committed':False}
    assert any(k['name'].endswith('_sid') for k in context.cookies(API+'state'))
    return r.status


def enter(ui, browser, hero, epoch):
    p = ui.open_page(browser)
    role, = ui.login(p,'A')
    assert role==hero
    p.locator('#character-selection label').filter(has_text=role['name']).click()
    with p.expect_response(API+'characters/select') as event:
        ui.click(p,'进入游戏')
    assert event.value.status==202
    ui.phase(p,'online')
    p.locator('#world[data-player="'+hero['id']+'"][data-map="'+hero['map']+'"][data-moving=false]').wait_for(timeout=50000)
    snap = state(p.context)
    assert snap['world']['player']==hero and snap['epoch']==epoch
    assert p.locator('#game-auto').get_attribute('aria-pressed')==str(snap['world']['game']['auto']).lower()
    return p,snap


def leave(ui,p,prior):
    with p.expect_response(API+'logout') as event:
        ui.logout(p)
    reply = event.value
    assert reply.status==200
    answer = reply.json()
    assert answer==dict(phase='offline',revoked=True,saved_version=answer['saved_version'])
    assert answer['saved_version']>=prior['version']>0
    assert p.context.request.get(API+'state',max_redirects=0).status==401
    payload = reply.request.post_data_json
    p.context.close()
    assert payload['epoch']==prior['epoch'] and payload['entry_generation']==prior['entry_generation']
    assert 0<payload['version']<=answer['saved_version']
    return linked.receipt(payload['epoch'],payload['request_id'],answer['saved_version'])


def mutate(p,before):
    frames = []
    def observe(event):
        e = json.loads(event['data'])
        if e.get('request_id') and e.get('type')=='world':
            frames.append((e['request_id'],e['id'],e['epoch'],e['state']['world']['game']['version']))
    session = p.context.new_cdp_session(p)
    session.send('Network.enable')
    session.on('Network.eventSourceMessageReceived',observe)
    # Re-open a stream under observation. The previous login must be retained.
    with p.expect_response(API+'state') as initial:
        p.reload()
    assert initial.value.status==200
    base = initial.value.json()
    assert base['epoch']==before['epoch'] and base['world']['player']==before['world']['player']
    assert base['world']['game']['version']==before['world']['game']['version']
    current = before['world']['game']['auto']
    p.locator('#game-auto[aria-pressed="'+str(current).lower()+'"]').wait_for()
    with p.expect_response(API+'game') as event:
        p.locator('#game-auto').click()
    reply = event.value
    assert reply.status==200
    ack = reply.json()
    p.locator('#game-auto[aria-pressed="'+str(not current).lower()+'"]').wait_for()
    p.locator('#battle-panel[data-version="'+str(ack['version'])+'"]').wait_for()
    after = state(p.context)
    rid = c.check_action(base,after,reply.request.post_data_json,ack)
    hit, = [f for f in frames if f[0]==rid]
    assert base['last_event_id']<hit[1]<=after['last_event_id']
    assert hit[2:]==(base['epoch'],ack['version'])
    session.detach()
    return after,ack,hit[1]


def lookup(p,ack):
    response = p.context.request.get(API+'operations/'+ack['request_id'],max_redirects=0)
    assert response.status==200 and response.json()==dict(ack,replayed=True)


def exercise(site, browser, ui, folder, actor, final, expected):
    from ..party.main import assets
    from server.acceptance.v010.web_audit import web_audit as audit
    catalog = json.loads((ROOT/'server/content/v010.json').read_bytes())
    assert catalog['id']==c.CONTENT
    curve = audit.curve(ROOT/'server/internal/combat/catalog.go')
    player = ui.credentials['A'][0]
    hero = final['assets']['hero']
    initial = None

    def ledger(epoch,request=None,saved=None):
        row, = site.query(c.query(actor['cid'],request))
        c.check_row(row,actor,player,epoch,request,initial,saved)
        return row

    def record(phase, row):
        rows = site.query(linked.receipt_query(actor['cid'],expected))
        linked.match_receipts(actor['cid'],expected,rows)
        assert row['saved']==rows[-1]['saved_version'] and row['epoch']==rows[-1]['epoch']
        save(folder/phase/'receipts.json',dict(owner=row['owner'],logouts=rows,game=row['receipt'],games=row['games'],
             unchanged=row['unchanged'],auto=row['auto'],version=row['version']))

    def capture(snap, label):
        proof = audit.capture(snap,catalog,curve)
        rows = site.query(audit.query_sql(proof))
        result = audit.verify(proof,rows)
        save(folder/(label+'.json'),dict(proof=proof,rows=rows))
        return proof,result

    epoch = actor['epoch']
    initial = ledger(epoch)
    before = frozen(site,folder,'before')
    record('before',initial)
    p,snap = enter(ui,browser,hero,epoch+1)
    assert assets(snap)==final['assets'] and snap['world']['game']['auto']==initial['auto']
    first,old = capture(snap,'entry')
    # Retain only this isolated test session in an ephemeral cookie jar. No storage_state or trace.
    witness = browser.new_context(service_workers='block')
    witness.add_cookies([k for k in p.context.cookies(API+'state') if k['name'].endswith('_sid')])
    witness_state = state(witness)
    assert witness_state['epoch']==epoch+1 and witness_state['world']['player']==hero
    assert site.check()==dict(site.baseline,active=1)
    updated,ack,event = mutate(p,snap)
    rid = ack['request_id']
    assert assets(updated)==dict(final['assets'],version=actor['version']+1)
    second,new = capture(updated,'changed')
    c.verify_projection(first,second)
    lookup(p,ack)
    expected.append(leave(ui,p,updated))
    saved = expected[-1]['saved_version']
    revoked = [invalid(witness)]
    closed = ledger(epoch+1,rid,saved)
    committed = frozen(site,folder,'committed')
    record('committed',closed)
    c.difference(before,committed,increment=True)
    save(folder/'increment.json',dict(before=old,after=new,request_sha256=c.fingerprint(rid),
         logout=expected[-1],event=event,version=ack['version'],auto=closed['auto'],saved_version=saved,epoch=epoch+1))
    assert not ui.errors and ui.paths['/api/game']==ui.paths['/api/login']==ui.paths['/api/logout']==1
    assert ledger(epoch+1,rid,saved)==closed
    drained = drain.verify(site,folder/'committed')
    linked.quiet(drained,c.read(folder/'committed','leases'),c.read(folder,'run'),committed[0])
    assert digest(c.LAB/(site.root.name+'-source.json'))==c.read(folder,'source')['marker']
    site,timings = restart(site)
    assert frozen(site,folder,'restarted')==committed
    assert ledger(epoch+1,rid,saved)==closed
    record('restarted',closed)
    revoked.append(invalid(witness))
    save(folder/'restart.json',timings)
    p,snap = enter(ui,browser,hero,epoch+2)
    assert assets(snap)==assets(updated)
    lookup(p,ack)
    assert capture(snap,'readback')==(second,new)
    revoked.append(invalid(witness))
    witness.close()
    assert state(p.context)['epoch']==epoch+2
    expected.append(leave(ui,p,snap))
    final_saved = expected[-1]['saved_version']
    end = ledger(epoch+2,rid,final_saved)
    assert end==dict(closed,epoch=epoch+2,saved=final_saved)
    complete = frozen(site,folder,'final')
    record('final',end)
    c.difference(committed,complete,increment=False)
    assert ledger(epoch+2,rid,final_saved)==end
    assert not ui.errors and not ui.paths['/live-connection.js']
    assert ui.paths['/api/login']==ui.paths['/api/characters/select']==ui.paths['/api/logout']==2
    assert ui.paths['/api/game']==1 and not ui.paths['/api/move']
    return dict(action='auto',writes=1,version_before=actor['version'],version_after=end['version'],
                auto_before=initial['auto'],auto_after=end['auto'],old_state=[200,*revoked],
                logouts=expected[-2:],saved_versions=[saved,final_saved],epochs=[epoch,epoch+1,epoch+2],
                readback=new,active=0,relogin=True,credit_seconds=0)


def main():
    c.gate()
    parser = argparse.ArgumentParser()
    parser.add_argument('installation')
    parser.add_argument('group')
    parser.add_argument('--prior',required=True,type=Path)
    parser.add_argument('--hold-for-recovery',action='store_true',
                        help='Keep the tool session alive until recovery stops this exact restored server')
    args = parser.parse_args()
    c.restore_name(args.installation)
    c.group_name(args.group)
    c.directory(args.prior,c.OUTPUT,'progression')
    for k in list(os.environ):
        if k.startswith(('PG','DEBUG','PWDEBUG','LRMM_','S1_')):
            del os.environ[k]
    site = Installation(args.installation)
    assert site.baseline['active']==0
    actor,final = c.provenance(site,args.prior)
    players = site.players(args.group)
    assert set(players)=={'A','B'} and players['A'][0]!=players['B'][0]
    assert all(len(pair)==2 and all(isinstance(v,str) and v for v in pair) for pair in players.values())
    # Preflight the exact restored actor and the single allowed two-person group before claiming.
    preflight, = site.query(c.query(actor['cid']))
    c.check_row(preflight,actor,players['A'][0],actor['epoch'],None,None,None)
    meta = dict(site.proof,system_id=site.system_id,rules=site.baseline['rules_digest'],
                prior=args.prior.name,prior_sha256=digest(args.prior/'result.json'))
    source = linked.source(meta,actor)
    assert source['owner']==preflight['owner']
    expected = [source[k]['logout'] for k in ('seed','restored')]
    linked.match_receipts(actor['cid'],expected,site.query(linked.receipt_query(actor['cid'],expected)))
    assert preflight['saved']==expected[-1]['saved_version']
    assert site.check()==site.baseline
    from server.acceptance.s1 import browser as ui
    folder = Path(tempfile.mkdtemp(prefix='restart-',dir=c.OUTPUT))
    print(folder,flush=True)
    ui.ART,ui.BASE,ui.URL,ui.credentials = folder,BASE,BASE+'/?mode=remake',{'A':players['A']}
    # Single exclusive claim per restored run, even if a response or the interpreter is lost.
    claim = c.OUTPUT/('restart-claim-'+args.prior.name+'.json')
    save(claim,dict(folder=folder.name))
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            save(folder/'source.json',source)
            save(folder/'run.json',dict(meta,source_sha256=digest(folder/'source.json'),platform=platform.platform(),
                 chrome=browser.version,head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={p.name:digest(p) for p in Path(__file__).parent.glob('*.py')}))
            result = exercise(site,browser,ui,folder,actor,final,expected)
        finally:
            ui.credentials.clear()
            browser.close()
    save(folder/'result.json',result)
    from .verify import verify
    assert verify(folder)==result
    print('PASS 11C02 one increment, restart, independent login',flush=True)
    if args.hold_for_recovery:
        # Some terminal sessions reap background children on exit. Do not contact or change the
        # running instance here. Only wait for recovery to remove the original PID marker.
        pid = c.read(folder,'restart')['after'][0]
        print('Ready for a separate recovery command',flush=True)
        while os.path.lexists(site.profile/'server.pid'):
            try:
                if int(owned(site.profile/'server.pid').read_text())!=pid:
                    break
            except FileNotFoundError:
                break
            time.sleep(3)


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__) from None
