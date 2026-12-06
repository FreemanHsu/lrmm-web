"""Opt-in real login/read-only browser verification; main-agent exclusive lease.

No movement/combat/item/equipment actions. Requires the reviewed eight-pet SQL
baseline and an offline owned gateway. Always logs out the session it started.
"""
import argparse,hashlib,json,os,subprocess,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]

def state():
 return json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',default='var/current-client-readonly');parser.add_argument('--verify-skills',action='store_true');args=parser.parse_args()
 OUT=(ROOT/args.output).resolve();assert OUT.is_relative_to(ROOT/'var')
 OUT.mkdir(parents=True,exist_ok=False)
 before=state();assert before['phase']=='offline' and not before['connected']
 expected=json.loads((ROOT/'docs/evidence/t036-core-partial-sql.json').read_text())
 inventory=json.loads((ROOT/'docs/evidence/t036-core-partial-inventory-sql.json').read_text())
 report={'status':'running','actual_game_server':True,'real_browser':True,'read_only_game_actions':True,'ended_offline':False,'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'steps':[],'js_errors':[]}
 sources=['gateway/standalone.py','gateway/entry.py','gateway/equipment.py','web/gameplay-ui.js','web/core-icons.js','web/avatar.js','web/world-player.js','gateway/skills.py','web/skill-ui.js','web/skill-catalog.js',str(Path(__file__).relative_to(ROOT))]
 report['source_sha256']={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in sources}
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
   page=browser.new_page(viewport={'width':1440,'height':1100});page.on('pageerror',lambda e:report['js_errors'].append(str(e)))
   started=False
   try:
    page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.gameplay')
    started=True;page.locator('#live-connect').click()
    page.wait_for_function('worldPreview.live.ready && gameplay.world?.pets_snapshot_complete && gameplay.coreIcons?.ready',timeout=45000)
    world=page.evaluate('JSON.parse(JSON.stringify(gameplay.world))')
    pets=sorted([1,0,p['storage'],p['slot'],p['resource']] for p in world['pets'].values())
    assert pets==sorted(row[:5] for row in expected['pet_rows']) and len(pets)==8
    rows=sorted([d['item'],kind,int(slot),d['count']] for name,kind in [('pocket',0),('equipment',2)] for slot,d in world['inventory'][name].items())
    assert rows==sorted(inventory['rows'])
    report['steps'].append({'step':'live_login_read_only','map':world['map'],'cell':world['player']['cell'],'pets':world['pets'],'inventory':world['inventory'],'player_appearance':world['player']['appearance']})
    assert page.locator('#pet-pocket-grid > *').count()==20
    assert page.locator('#pet-pocket-grid canvas').count()==5
    assert page.locator('#equipment-grid > *').count()==15
    page.locator('#pet-pocket-grid [data-slot="4"]').click()
    assert page.locator('#pet-detail canvas').count()==1
    page.wait_for_function('liveAvatar.current && liveAvatar.image')
    report['appearance']=page.evaluate('({key:liveAvatar.current.key,effect:liveEffects.current?.pack.profile,reason:liveAvatar.reason})')
    page.locator('#pet-pocket-grid').screenshot(path=str(OUT/'actual-pocket.png'))
    page.locator('#pet-detail').screenshot(path=str(OUT/'actual-portrait.png'))
    forbidden=[0x48,0x72,0x7a,0x81,0x84,0x88,0x89,0x98,0xa6]
    if args.verify_skills:
     assert world['skills_snapshot_complete'] and len(world['skills'])==18
     assert next(row for row in world['skills'] if row['skill']==6)['level']==5
     assert all(set(row)=={'skill','level','allocated_sp'} for row in world['skills'])
     page.locator('#skills-toggle').click();page.wait_for_selector('#skills-panel:visible')
     assert page.locator('#skills-list > details').count()==18
     assert page.locator('#skills-points').inner_text()==f"可用技能点 {world['skill_points']}"
     page.locator('#skills-list [data-skill="6"] summary').click()
     assert page.locator('#skills-list [data-skill="6"] summary').inner_text().startswith('治愈术')
     page.locator('#skills-panel').screenshot(path=str(OUT/'actual-skills.png'))
     original_epoch=worldPreviewEpoch(page)
     first_state=state();assert not any(first_state['packet_counts'].get('zone:send:'+str(op),0) for op in forbidden)
     report['skills']={'list':world['skills'],'available_points':world['skill_points'],'mp':world['player']['stats'][11],'first_epoch':original_epoch}
     page.evaluate('worldPreview.live.refresh()')
     page.wait_for_function('worldPreview.live.ready && gameplay.world?.skills_snapshot_complete',timeout=30000)
     refreshed=page.evaluate('({skills:gameplay.world.skills,points:gameplay.world.skill_points,epoch:worldPreview.live.epoch})')
     assert refreshed=={'skills':world['skills'],'points':world['skill_points'],'epoch':original_epoch}
     page.evaluate('async()=>{await worldPreview.live.disconnect();await worldPreview.live.connect()}')
     page.wait_for_function('(old)=>worldPreview.live.ready && worldPreview.live.epoch>old && gameplay.world?.skills_snapshot_complete',arg=original_epoch,timeout=45000)
     latest=page.evaluate('gameplay.world')
     assert latest['skills']==world['skills'] and latest['skill_points']==world['skill_points']
     assert sorted([1,0,p['storage'],p['slot'],p['resource']] for p in latest['pets'].values())==pets
     assert sorted([d['item'],kind,int(slot),d['count']] for name,kind in [('pocket',0),('equipment',2)] for slot,d in latest['inventory'][name].items())==rows
     report['skills'].update(sse_refresh_same_epoch=True,normal_relogin_same_skills_and_assets=True,relogin_epoch=worldPreviewEpoch(page))
    after=state();assert after['epoch']==worldPreviewEpoch(page)
    report['forbidden_send_counts']={str(op):after['packet_counts'].get('zone:send:'+str(op),0) for op in forbidden}
    assert not any(report['forbidden_send_counts'].values())
    assert not report['js_errors'],report['js_errors']
    report.update(status='passed',eight_pet_slots_and_species_match_sql=True,thirty_item_rows_match_sql=True,original_core_icons_and_portrait_visible=True,
                  limits=['Read-only login only; no new live 8A/8B/BC evidence','No Windows same-scene visual comparison'])
   finally:
    if started:page.evaluate('async()=>{await worldPreview.live.disconnect()}')
    report['ended_offline']=state()['phase']=='offline'
    browser.close()
 except BaseException as error:
  report.update(status='failed',error=type(error).__name__+': '+str(error));raise
 finally:
  (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps({k:report.get(k) for k in ['status','actual_game_server','ended_offline','forbidden_send_counts']}))

def worldPreviewEpoch(page):return page.evaluate('worldPreview.live.epoch')

if __name__=='__main__':main()
