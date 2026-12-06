"""T082 opt-in own-account login and normal relogin only; no gameplay intents.

Records manager result whitelist, never authentication payload/identity/ticket.
Requires a fresh output path and root's exclusive lease with gateway offline.
"""
import argparse,hashlib,json,os,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
from test_selfheal_live import assets
from test_selfheal_visual_live import state,force_own_logout,ORIGIN
ROOT=Path(__file__).resolve().parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 out=(ROOT/a.output).resolve();assert out.is_relative_to(ROOT/'var');out.mkdir(parents=True,exist_ok=False)
 first=state();assert first['phase']=='offline' and not first['connected']
 expected=json.loads((ROOT/'docs/evidence/t063-selfheal-live.json').read_text())['before']['assets']
 eventfile=ROOT/'var/standalone-events.ndjson';offset=eventfile.stat().st_size
 files=['gateway/client.py','gateway/standalone.py','web/world-player.js','web/index.html','tests/browser/test_manager_login_live.py']
 hashes=lambda:{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files}
 report={'status':'running','actual_game_server':True,'read_only_gameplay':True,'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
         'source_sha256':hashes(),'logins':[],'requests':[],'errors':[],'ended_offline':False}
 started=False
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
   try:
    page=browser.new_page(viewport={'width':1440,'height':1100});page.on('pageerror',lambda e:report['errors'].append(str(e)))
    page.on('request',lambda r:report['requests'].append(r.url.split(ORIGIN)[-1]) if r.method=='POST' else None)
    page.goto(ORIGIN+'/');page.wait_for_function('!!window.worldPreview && !!window.gameplay')
    for attempt in (1,2):
     before=state();started=True
     if attempt==1:page.locator('#live-connect').click()
     else:page.evaluate('worldPreview.live.connect()')
     page.wait_for_function('worldPreview.live.ready && gameplay.world.skills_snapshot_complete',timeout=45000)
     current=state();world=current['world'];assert assets(world)==expected
     result=current['transport']['manager_login_result'];assert result in (1,2)
     notice=page.locator('#login-notice').inner_text();assert notice==('登录记录已切换至本次会话。' if result==2 else '')
     counts={k:v for k,v in current['packet_counts'].items() if k.startswith('zone:send:') and k not in ('zone:send:None','zone:send:100','zone:send:105')}
     assert counts=={},counts
     report['logins'].append({'number':attempt,'epoch':current['epoch'],'manager_result':result,'additional_retries':current['retry']-before['retry'],
                             'map':world['map'],'cell':world['player']['cell'],'stats':world['player']['stats'],'gold':world['player']['gold'],'assets_unchanged':True,'notice':notice})
     if attempt==1:page.locator('#session-status').screenshot(path=str(out/'session-status.png'))
     if attempt==2:assert world['player']['gold']==report['logins'][0]['gold']
     page.evaluate("document.getElementById('live-disconnect').onclick()");assert state()['phase']=='offline'
     assert page.locator('#login-notice').inner_text()==''
    assert not report['errors'] and hashes()==report['source_sha256']
    assert all(path in ('/api/login','/api/logout') for path in report['requests'])
    report.update(status='passed',browser=browser.version,observed_result2=any(r['manager_result']==2 for r in report['logins']),
                  first_attempt_both=all(r['additional_retries']==0 for r in report['logins']),source_hashes_stable=True)
   finally:
    if started:report['ended_offline']=force_own_logout()
    browser.close()
 except BaseException as e:report.update(status='failed',error=type(e).__name__+': '+str(e));raise
 finally:
  if started and not report['ended_offline']:
   try:report['ended_offline']=force_own_logout()
   except Exception as e:report['cleanup_error']=type(e).__name__
  with eventfile.open('rb') as f:f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
  report['events']=[e for e in rows if e.get('type') in ('login_status','phase','gold')]
  report['limits']=['Two owned login episodes only; no multi-account social or deliberately concurrent duplicate login','Earlier T055/T074 rejection result codes were not recorded and remain unknown','Results0/3/4/billing/invalid shapes covered offline only; no account failure manufactured']
  (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps({k:report.get(k) for k in ('status','observed_result2','first_attempt_both','ended_offline','error')},ensure_ascii=False))
if __name__=='__main__':main()
