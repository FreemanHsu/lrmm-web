"""Opt-in REAL SERVER: consume exactly one ordinary 3704 via the webpage.

Requires main-agent exclusive account lease. Never automatically retries use.
Full HP still consumes one per original rules. Other assets are compared exactly
(excluding elapsed duration); failure records observations and logs out normally.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'var/hp-live';OUT.mkdir(parents=True,exist_ok=True)
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
def stable(inv):
    return {kind:{slot:{k:v for k,v in item.items() if k!='duration'} for slot,item in rows.items()} for kind,rows in inv.items()}

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=CHROME,headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1100});errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    report={'actual_server':True,'real_browser':True,'status':'running','steps':[],
            'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'source_sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
             ('gateway/standalone.py','gateway/consumables.py','web/gameplay-ui.js','web/index.html',str(Path(__file__).relative_to(ROOT)))}}
    def state():return page.evaluate('worldPreview.live.get("/api/state")')
    def record(label):
        s=state();w=s.get('world')
        report['steps'].append({'step':label,'epoch':s['epoch'],'phase':s['phase'],
          'inventory':copy.deepcopy(w['inventory']) if w else None,
          'hp':w['player']['hp'] if w else None,'max_hp':w['player']['max_hp'] if w else None,
          'map':w['map'] if w else None,'cell':w['player']['cell'] if w else None,
          'operation':w.get('inventory_operation') if w else None})
        (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        return s
    def login():
        page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=40000)
    def logout():
        page.locator('#live-disconnect').click();page.wait_for_function('!worldPreview.live.ready && !worldPreview.liveMode')
    try:
        page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.gameplay')
        assert state()['phase']=='offline','Another session is active'
        login();before=record('before');w=before['world'];item=w['inventory']['pocket']['18']
        assert item['item']==3704 and item['count']>=2 and all(item[k]==0 for k in ('duration','option','option_level','synergy','synergy_level'))
        count=before['packet_counts'].get('zone:send:132',0)
        page.locator('#bag-grid [data-slot="18"]').click()
        assert '满血也会消耗' in page.locator('#inventory-status').inner_text()
        page.locator('#inventory-cancel').click()
        assert state()['packet_counts'].get('zone:send:132',0)==count
        report['cancel_did_not_send']=True
        bad={'epoch':before['epoch'],'request_id':'live-stale-hp','source_slot':18,'expected':dict(item,count=item['count']+1)}
        rejection=page.evaluate('''async obj=>{try{await worldPreview.live.post('/api/inventory/use-hp',obj);return null}catch(e){return e.message}}''',bad)
        assert rejection and state()['packet_counts'].get('zone:send:132',0)==count
        report['stale_selection_rejection']=rejection
        page.locator('#bag-grid [data-slot="18"]').click();page.locator('#inventory-use-hp').click()
        page.wait_for_function("gameplay.world?.inventory_operation?.kind==='use_hp' && gameplay.world.inventory_operation.status==='confirmed'",timeout=15000)
        used=record('one_potion_confirmed');expected=stable(w['inventory']);expected['pocket']['18']['count']-=1
        assert stable(used['world']['inventory'])==expected
        assert used['world']['player']['hp']==used['world']['player']['max_hp']
        assert used['packet_counts'].get('zone:send:132',0)==count+1
        obj={'epoch':used['epoch'],'request_id':used['world']['inventory_operation']['request_id'],'source_slot':18,'expected':item}
        result=page.evaluate('obj=>worldPreview.live.post("/api/inventory/use-hp",obj)',obj)
        assert result['status']=='confirmed' and state()['packet_counts'].get('zone:send:132',0)==count+1
        report['duplicate_id_did_not_resend']=True
        page.reload();page.wait_for_function('!!window.gameplay');login()
        refreshed=record('page_refresh');assert refreshed['epoch']==used['epoch'] and stable(refreshed['world']['inventory'])==expected
        page.locator('#bag-grid').screenshot(path=str(OUT/'used-potion.png'))
        logout();login();saved=record('relogged')
        assert stable(saved['world']['inventory'])==expected
        assert (saved['world']['map'],saved['world']['player']['cell'])==(w['map'],w['player']['cell'])
        old=page.evaluate('''async obj=>{try{await worldPreview.live.post('/api/inventory/use-hp',obj);return null}catch(e){return e.message}}''',obj)
        assert old;report['old_epoch_rejected']=old
        assert not errors,errors
        report.update(status='passed',consumed=1,hp_before=w['player']['hp'],hp_after=used['world']['player']['hp'],
                      js_errors=errors,limits=['3704 only; other consumables not covered','server-state/map refusal not induced','pending-disconnect and SQL are separate checks'])
    except Exception as error:
        report.update(status='failed',error=type(error).__name__+': '+str(error),js_errors=errors)
        try:record('failure_observed_state')
        except Exception:pass
        raise
    finally:
        try:
            page.evaluate('worldPreview.live.post("/api/logout",{})')
            report['ended_offline']=record('normal_logout')['phase']=='offline'
        finally:
            (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
            print(json.dumps({k:report.get(k) for k in ('status','consumed','hp_before','hp_after','ended_offline')},ensure_ascii=False))
            browser.close()
