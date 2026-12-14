"""Replay the S8-D starter receipt in the restored copy before long play."""
from pathlib import Path
import json
import os
import sys
import traceback
from run import Recovery, BASE, BASELINE, ROOT, owned, digest
sys.path.insert(0, str(ROOT))
from server.acceptance.s7a.browser import probe, ui, world, battle


def run():
    check = Recovery(sys.argv[1], None)
    assert check.meta['software_sha256'] == digest(check.app)
    check.health()
    state, = check.query(BASELINE)
    assert state.pop('active') == 0 and all(state[k] == check.meta[k] for k in state)
    assert state['accounts'] == state['characters'] == 2 and state['gold'] == 950
    folder = owned(Path(sys.argv[2]), directory=True, private=True)
    setup = json.loads(owned(folder/'players.json', private=True).read_bytes())
    ui.credentials = setup['accounts']
    ui.NAMES[:2] = setup['names']
    ui.BASE, ui.URL = BASE, BASE+'/?mode=remake'
    ui.ART = folder
    query = """SELECT json_build_object('id',r.request_id,'version',r.version,
                     'epoch',r.epoch,'character',r.character_id::text,'balance',g.balance_after)
               FROM receipts r JOIN gp_ledger g ON r.character_id=g.character_id AND r.version=g.version
               WHERE kind='game' ORDER BY r.version"""
    receipts = check.query(query)
    assert [r['balance'] for r in receipts] == [1000,970,950]
    with world.sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        try:
            pages = []
            for i,k in enumerate('AB'):
                p = ui.open_page(chrome)
                pages.append(p)
                row, = ui.login(p,k)
                assert row['name'] == ui.NAMES[i]
                world.enter(p,ui.NAMES[i],row['id'])
                assert battle.meter(p,'#game-gold')[0] == (950 if i==0 else 0)
            a,b = pages
            for record in receipts:
                url = BASE+'/api/operations/'+record['id']
                one = a.context.request.get(url).json()
                assert one['replayed'] and one['version']==record['version']
                assert a.context.request.get(url).json()==one
                assert b.context.request.get(url).status==404
            r=receipts[0]
            data=dict(request_id=r['id'],epoch=r['epoch'],version=5,entry_generation=1,
                      asset_version=0,action='grant',target='gold')
            assert probe(a,'game',data)['replayed']
            assert probe(a,'game',dict(data,target='equipment'),409)['code']=='ID_CONFLICT'
            assert check.query(query)==receipts
            assert a.locator('#game-bag li[data-kind="8344"][data-qty="2"]').count()==1
            for p in pages:
                ui.logout(p)
            assert not ui.errors
        finally:
            chrome.close()
    assert check.query(BASELINE)==[dict(state,active=0)]
    print('restore: two identities, 950 GP, two potions, three receipts, privacy and replay OK')


if __name__ == '__main__':
    os.umask(0o077)
    try:
        run()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):
            if f.filename.startswith(str(ROOT)): print(Path(f.filename).name, f.lineno)
        raise SystemExit(type(exc).__name__) from None
