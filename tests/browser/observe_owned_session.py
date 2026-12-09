"""Root-owned normal login/snapshot/optional resync/logout; no asset intentions.

Uses the shared exact-request guard, capture and normal close. Observation is
not an ACK, gameplay acceptance, or proof of persistence until root compares it.
"""
import argparse
import hashlib
import json
import subprocess
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, source_hashes
from test_pet_target_live import read_rows, ready

OWNED = {0:'arlen1707', 2:'1707120702'}
EXTRA = (__file__, 'tests/browser/test_pet_target_live.py')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true');parser.add_argument('--slot',type=int,choices=OWNED,required=True)
    parser.add_argument('--output',required=True);parser.add_argument('--gateway-pid',type=int,required=True)
    parser.add_argument('--resync',action='store_true');args=parser.parse_args()
    require(args.execute and args.gateway_pid>0,'Explicit root-owned execution required')
    out=(ROOT/args.output).resolve();require(out.parent==ROOT/'var' and not out.exists(),'Fresh direct var output required');out.mkdir()
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size
    report=dict(status='running',actual_game_server=True,synthetic_events=False,character_slot=args.slot,
                gateway_pid_attested=args.gateway_pid,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                limits=['No business action or new acknowledgement; compare actual state separately.'])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,report,extra_sources=EXTRA)
        try:
            x.page.goto(ORIGIN+'/',wait_until='domcontentloaded');x.page.wait_for_function('!!window.worldPreview?.live')
            x.select_owned_character(args.slot,OWNED[args.slot]);s=x.wait(ready);x.snapshot('fresh_entry',s);x.shot('fresh-entry')
            if args.resync:
                epoch=s['epoch'];x.write('/api/resync',dict(epoch=epoch),lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
                s=x.wait(lambda s:ready(s) and s['epoch']>epoch,timeout=60);x.snapshot('recovered',s);x.shot('recovered')
            x.snapshot('final_assets');x.close();report['status']='observed_normal_entry_and_close'
        except Exception as error:
            report.update(status='failed',failure=dict(type=type(error).__name__,message=str(error)[:1200]if isinstance(error,AssertionError)else''))
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:
                if x.owned and report['requests'] and report['requests'][-1]['path']=='/api/logout':report['cleanup_error']='SentLogoutUnverifiedNoRetry'
                else:x.close()
            except Exception as error:report['cleanup_error']=type(error).__name__
            data=''.join(json.dumps(row,ensure_ascii=False)+'\n'for row in read_rows(raw,offset)).encode()
            (out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
            report['source_hashes_stable']=source_hashes(EXTRA)==x.source
            allowed={'/api/login','/api/characters/select','/api/resync','/api/logout'}
            report['zero_business_intents']=all(q['path']in allowed for q in report['requests'])
            x.save();browser.close()
    print(json.dumps({k:report.get(k)for k in ('status','failure','ended_offline','cleanup_error','zero_business_intents')}))
    return 0 if report['status']=='observed_normal_entry_and_close'and report.get('ended_offline')and report['source_hashes_stable']and not report.get('errors')and not report.get('cleanup_error')else 1

if __name__=='__main__':raise SystemExit(main())
