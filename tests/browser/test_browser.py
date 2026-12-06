"""Offline preview smoke test using an isolated, headless Chrome profile."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
import json
out=Path(__file__).resolve().parents[2]/'web'
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=CHROME,headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1100});errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto((out/'animation.html').as_uri());page.wait_for_function("document.querySelector('#status').textContent.includes('动作表已加载')")
 assert page.locator('#character-action option').count()==9
 assert page.locator('#pet-action option').count()==6
 page.locator('#pause').click();page.wait_for_timeout(50)
 before=page.locator('#character-current').inner_text();page.wait_for_timeout(200)
 assert page.locator('#character-current').inner_text()==before
 page.locator('#restart').click();page.wait_for_timeout(40)
 assert '时间步 1/24' in page.locator('#character-current').inner_text()
 page.locator('#step').click();page.wait_for_timeout(40)
 assert '时间步 2/24' in page.locator('#character-current').inner_text()
 page.locator('#character-action').select_option('2');page.locator('#character-direction').select_option('7');page.wait_for_timeout(40)
 assert '675 ms' in page.locator('#character-info').inner_text()
 assert '镜像' in page.locator('#character-sequence').text_content()
 page.locator('#pet-action').select_option('4');page.wait_for_timeout(40)
 assert '#53' in page.locator('#pet-sequence').text_content()
 # Verify all 120 choices remain renderable without JS failures.
 for name in ['character','pet']:
  count=page.locator(f'#{name}-action option').count()
  for a in range(count):
   page.locator(f'#{name}-action').select_option(str(a))
   for d in range(8):page.locator(f'#{name}-direction').select_option(str(d))
 page.locator('#character-action').select_option('1');page.locator('#character-direction').select_option('0')
 page.locator('#pet-action').select_option('1');page.locator('#pet-direction').select_option('0')
 page.locator('#speed').select_option('2');page.locator('#loop').uncheck();page.locator('#pause').click();page.wait_for_timeout(650)
 assert '时间步 24/24' in page.locator('#character-current').inner_text()
 assert '时间步 18/18' in page.locator('#pet-current').inner_text()
 page.locator('#pause').click();page.locator('#speed').select_option('1');page.locator('#loop').check();page.locator('#restart').click();page.wait_for_timeout(40)
 page.screenshot(path=str(out/'browser-check.png'),full_page=True)
 assert not errors,errors
 report={'offline_file_url':True,'action_direction_combinations':120,'pause':True,'step':True,'restart':True,'mirror':True,'death_direction_offset':True,'rate_and_one_shot':True,'js_errors':errors}
 (out/'browser-validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
 browser.close()
