from pathlib import Path
import sys,json,subprocess
R=Path('/Users/jun/Repos/lrmm-web');sys.path.insert(0,str(R/'tests/browser'))
from offline_page import run_page
old={n:subprocess.check_output(['git','show','dbf443d5:web/'+n],cwd=R).decode()for n in ('index.html','play-shell.js','world-player.js')}
def verify(page,out,r):
 r['current_canvas']=page.locator('#world').bounding_box();page.screenshot(path=str(out/'current-layout.png'))
 def intercept(route):
  n=route.request.url.rsplit('/',1)[-1]
  route.fulfill(status=200,body=old[n],content_type='text/html'if n.endswith('.html')else'application/javascript')
 page.route('**/index.html',intercept);page.route('**/play-shell.js',intercept);page.route('**/world-player.js',intercept)
 page.reload(wait_until='networkidle');page.wait_for_function('!!window.worldPreview && !!window.gameplay')
 r['baseline_commit']='dbf443d5';r['baseline_canvas']=page.locator('#world').bounding_box();page.screenshot(path=str(out/'baseline-layout.png'))
 r['baseline_over_350']=r['baseline_canvas']['y']>=350
 r['checks'].append('Compared exact previous index/shell/world-player with unchanged remaining static assets; no game traffic')
 print({k:r[k]for k in ('current_canvas','baseline_canvas','baseline_over_350')})
raise SystemExit(run_page('var/t1462-layout-probe-01','t1462-layout-probe-',('var/t1462/layout_probe.py',),verify))
