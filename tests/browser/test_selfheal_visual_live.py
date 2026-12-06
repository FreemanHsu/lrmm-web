"""T074 opt-in exclusive ONE live self-heal presentation + passive gold.

No movement, NPC, item/pet manipulation or purchase. Never synthesizes skill
results or changes visual clocks. Only read-only observation wraps presentation.
Root must confirm gateway code/ownership and record a lease before running.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request
from playwright.sync_api import sync_playwright
from test_selfheal_live import assets

ROOT=Path(__file__).resolve().parents[2]
ORIGIN='http://127.0.0.1:18800'
def state():return json.load(urllib.request.urlopen(ORIGIN+'/api/state',timeout=5))
def force_own_logout():
 config=json.load(urllib.request.urlopen(ORIGIN+'/api/config',timeout=5))
 request=urllib.request.Request(ORIGIN+'/api/logout',data=b'{}',headers={'Content-Type':'application/json','X-Bridge-Token':config['token']},method='POST')
 with urllib.request.urlopen(request,timeout=15) as response:response.read()
 end=time.monotonic()+10
 while time.monotonic()<end:
  s=state()
  if s['phase']=='offline' and not s['connected']:return True
  time.sleep(.1)
 return False

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True);args=parser.parse_args()
 out=(ROOT/args.output).resolve();assert out.is_relative_to(ROOT/'var');out.mkdir(parents=True,exist_ok=False)
 initial=state();assert initial['phase']=='offline' and not initial['connected']
 expected=json.loads((ROOT/'docs/evidence/t063-selfheal-live.json').read_text())['before']['assets']
 report=dict(status='running',actual_game_server=True,synthetic_events=False,one_cast=True,requests=[],errors=[],ended_offline=False,
             commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
 files=['gateway/entry.py','gateway/standalone.py','gateway/skill_session.py','gateway/skill_intent.py','gateway/client.py',
        'web/index.html','web/world-player.js','web/avatar.js','web/selfheal-presentation.js','web/gameplay-ui.js','web/live-connection.js',
        'web/selfheal/selfheal-assets.js','web/selfheal/0095.wav','tests/browser/test_selfheal_visual_live.py']
 hashes=lambda:{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files}
 report['source_sha256']=hashes();started=False;browser=None
 def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
   try:
    page=browser.new_page(viewport={'width':1440,'height':1100},service_workers='block');page.on('pageerror',lambda e:report['errors'].append(str(e)))
    def request(r):
     if r.method=='POST':
      path=r.url.split(ORIGIN)[-1];report['requests'].append({'path':path,'body':r.post_data_json if path=='/api/skill/self-heal' else None})
    page.on('request',request)
    page.goto(ORIGIN+'/');page.wait_for_function('!!window.gameplay && !!selfHealPresentation.pack')
    page.evaluate('''()=>{
     window.presentationEvents=[];window.audioEvents=[];window.poseSamples=[];
     const presentation=selfHealPresentation,observe=presentation.observe.bind(presentation),factory=presentation.audioFactory;
     presentation.observe=(operation,context)=>{const accepted=observe(operation,context);if(accepted){presentationEvents.push({request_id:operation.request_id,status:operation.status,at:performance.now(),pose:presentation.pose()});const start=performance.now();const timer=setInterval(()=>{poseSamples.push({elapsed:performance.now()-start,pose:presentation.pose(),active:!!presentation.current,tick:presentation.current?.tick});if(performance.now()-start>2400)clearInterval(timer)},25)}return accepted};
     presentation.audioFactory=url=>{const a=factory(url),row={url,playing:0,ended:0,error:0};audioEvents.push(row);a.addEventListener('playing',()=>{row.playing++;row.duration=a.duration});a.addEventListener('ended',()=>row.ended++);a.addEventListener('error',()=>row.error++);return a};
    }''')
    started=True;page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready && gameplay.world.skills_snapshot_complete',timeout=45000)
    before=state();w=before['world'];assert assets(w)==expected
    stats=w['player']['stats'];assert stats[10]>0 and stats[11]>=70 and w['player']['type']==0
    assert any(s['skill']==6 and s['level']==5 for s in w['skills'])
    assert isinstance(w['player']['gold'],int)
    assert page.locator('#gold-balance').inner_text()==f"金币 {w['player']['gold']:,} GP"
    report['before']={'epoch':before['epoch'],'map':w['map'],'cell':w['player']['cell'],'stats':stats,'gold':w['player']['gold'],'assets':assets(w)};save()
    assert page.evaluate('presentationEvents.length===0')
    page.locator('#sound-enabled').check();page.locator('#sound-volume').fill('0.35');page.locator('#sound-volume').dispatch_event('input')
    page.locator('#skills-toggle').click();page.locator('#skill-self-select').click();page.locator('#skill-self-cast').click()
    page.wait_for_function('presentationEvents.length===1',timeout=15000)
    operation=page.evaluate('gameplay.world.skill_operation');assert operation['status']=='confirmed'
    assert page.evaluate('selfHealPresentation.current!==null')
    page.locator('#world').screenshot(path=str(out/'actual-selfheal-world.png'))
    page.wait_for_function('audioEvents.length===1 && audioEvents[0].playing===1',timeout=5000)
    page.wait_for_function('poseSamples.length>0 && poseSamples.at(-1).elapsed>=2350',timeout=5000)
    page.wait_for_function('audioEvents[0].ended===1',timeout=5000)
    after=state();assert assets(after['world'])==expected and after['world']['player']['gold']==w['player']['gold']
    assert after['packet_counts'].get('zone:send:152',0)==1
    samples=page.evaluate('poseSamples');assert any(s['pose'] and s['pose']['action']==3 and s['pose']['direction']==0 for s in samples)
    assert any(s['elapsed']>=750 and s['pose'] is None and s['active'] for s in samples)
    assert samples[-1]['active'] is False
    report.update(operation=operation,presentation=page.evaluate('presentationEvents'),audio=page.evaluate('audioEvents'),pose_samples=samples,
                  after={'epoch':after['epoch'],'stats':after['world']['player']['stats'],'gold':after['world']['player']['gold'],'assets_unchanged':True})
    assert report['audio'][0]['error']==0 and report['audio'][0]['ended']==1
    page.evaluate('worldPreview.live.refresh()');page.wait_for_function('worldPreview.live.ready',timeout=15000)
    assert page.evaluate('presentationEvents.length===1 && selfHealPresentation.current===null')
    assert state()['packet_counts'].get('zone:send:152',0)==1
    report['refresh_no_replay']=True
    epoch=after['epoch'];page.evaluate('async()=>{await worldPreview.live.disconnect();await worldPreview.live.connect()}')
    page.wait_for_function('old=>worldPreview.live.ready && worldPreview.live.epoch>old',arg=epoch,timeout=45000)
    again=state();assert assets(again['world'])==expected and again['world']['player']['gold']==w['player']['gold']
    assert again['packet_counts'].get('zone:send:152',0)==0
    assert page.evaluate('presentationEvents.length===1 && selfHealPresentation.current===null')
    assert page.locator('#gold-balance').inner_text()==f"金币 {w['player']['gold']:,} GP"
    report['relogin']={'epoch':again['epoch'],'stats':again['world']['player']['stats'],'gold':again['world']['player']['gold'],'assets_unchanged':True,'no_replay':True}
    forbidden=[r for r in report['requests'] if r['path'] not in ('/api/login','/api/logout','/api/skill/self-heal')]
    assert not forbidden and len([r for r in report['requests'] if r['path']=='/api/skill/self-heal'])==1
    assert not report['errors'] and hashes()==report['source_sha256']
    report.update(status='passed',browser=browser.version,source_hashes_stable=True)
    report['limits']=['One own skill6/lv5 live successful presentation; no new rejection/partial boundary sample','Gold initial snapshot and refresh/relogin only; no BE purchase or spend sampled','Actual browser audio playing/ended events, not human listening or Windows frame comparison','Native RGB565/static speed timing model, other skills/types unsupported']
   finally:
    # Cleanup precedes evidence write; even disk failure must release our session.
    if started:report['ended_offline']=force_own_logout()
    browser.close();browser=None
 except BaseException as e:report.update(status='failed',error=type(e).__name__+': '+str(e));raise
 finally:
  if started and not report['ended_offline']:
   try:report['ended_offline']=force_own_logout()
   except Exception as e:report['cleanup_error']=type(e).__name__
  save();print(json.dumps({k:report.get(k) for k in ('status','ended_offline','error')},ensure_ascii=False))
if __name__=='__main__':main()
