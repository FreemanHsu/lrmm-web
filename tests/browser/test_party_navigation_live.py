"""Root opt-in: owned normal party movement, two exits, recovery and logout.

Reuses OwnedSession and the same product plan/progress adapter as skill tests.
No attack, skill, pickup, NPC, pet transfer or economic action is permitted.
"""
import argparse
import hashlib
import json
import subprocess
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, stable_assets, source_hashes
from test_pet_heal_live import complete, writes
from test_fireball_live import walk as shared_walk, PLAN, differences

EXTRA=(__file__,'tests/browser/test_fireball_live.py','tests/browser/test_pet_heal_live.py')

def walk(x,goal,**kwargs):
    return shared_walk(x,goal,allow_collision_replan=True,**kwargs)

def run(x):
    p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.worldPreview?.planMove')
    s=x.snapshot('fresh_gateway');require(s['phase']=='offline' and not s['connected'],'Gateway occupied')
    x.click('#character-login','/api/login',{'select_character':True})
    s=x.wait(lambda s:s['phase']=='selecting');x.snapshot('roster',s)
    require(any(c['slot']==0 and c['name']=='arlen1707' and c['type']==0 for c in s['character_selection']['characters']),'Owned character unavailable')
    p.locator('#character-selection input[value="0"]').check()
    x.write('/api/characters/select',dict(epoch=s['epoch'],selection_id=s['character_selection']['selection_id'],slot=0,name='arlen1707'),lambda:p.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click())
    before=x.wait(complete);x.snapshot('before_navigation',before)
    require(before['world']['map'] in ('111','112'),'Expected owned connected maps')
    require(set(k for k in before['world']['pets'] if k.startswith('0:'))=={'0:0','0:1','0:2'},'Three current pets required')
    s=walk(x,[22,178],transition='111') if before['world']['map']=='112' else before
    x.snapshot('entered_111',s)
    # Ordinary finite route establishes the same eastbound formation that
    # exposed actual01's native obstacle. No reference position is injected.
    walk(x,[168,128]);walk(x,[176,128])
    preview=p.evaluate(PLAN,{'x':184,'y':124});x.report['obstacle_preview']=preview
    x.snapshot('before_obstacle');x.shot('before-obstacle')
    require(preview and preview['shortened'] and preview['cell']=={'x':181,'y':126},'Current formation differs from reproduced obstacle; stop')
    walk(x,[184,124]);x.snapshot('after_obstacle');x.shot('party-past-obstacle')
    require(p.evaluate('worldPreview.moveProgress()')=='reached','Whole party has not reached the requested segment')
    s=walk(x,[209,120],transition='112');x.snapshot('returned_112',s)
    epoch=s['epoch'];x.write('/api/resync',dict(epoch=epoch),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
    s=x.wait(lambda s:complete(s) and s['epoch']>epoch,timeout=60);x.snapshot('recovered',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed a business command')
    x.shot('recovered');final=x.snapshot('pre_logout')
    require(complete(final) and final['world']['map']=='112' and final['epoch']==s['epoch'],'Final entry changed')
    x.report['asset_differences']=differences(stable_assets(before['world']),stable_assets(final['world']))
    allowed={'/api/login','/api/characters/select','/api/move','/api/resync'}
    require(all(q['path'] in allowed for q in x.report['requests']),'Unexpected game operation')
    x.report['recovery_no_replay']=True;x.close()
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser error or source drift')
    x.report.update(status='observed_party_exit_recovery_requires_asset_review',source_hashes_stable=True);x.save()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--output',required=True);p.add_argument('--gateway-pid',type=int,required=True);a=p.parse_args()
    require(a.execute and a.gateway_pid>0,'Explicit root-owned execution required')
    out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t733-party-actual'),'Fresh dedicated output required');out.mkdir(exist_ok=False)
    r=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,ended_offline=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['Finite owned movement only; never moves pets by local state mutation.','Reached is a local reference; exit proof requires new authoritative map entry.','Asset differences retained for root review, not automatically ignored.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,r,extra_sources=EXTRA)
        try:run(x)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200] if type(e) is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb') as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if r['status'].startswith('observed_') else 1
if __name__=='__main__':raise SystemExit(main())
