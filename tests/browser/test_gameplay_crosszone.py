"""Real normal walking: 112 return gate ->111 ->112, with current gameplay state."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
OUT=Path(__file__).resolve().parents[2]/'web'
with sync_playwright()as p:
 b=p.chromium.launch(executable_path=CHROME,headless=True)
 page=b.new_page(viewport={'width':1500,'height':1400});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.gameplay');page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=20000)
 state=lambda:page.evaluate('worldPreview.live.get("/api/state")')
 def walk(goal,transition=False):
  return page.evaluate('''async ({goal,transition})=>{const w=worldPreview,epoch=w.live.epoch;for(let n=0;n<600;n++){if(w.live.epoch!==epoch&&transition)return 'transition';if(!w.live.ready)throw Error('not ready');if(w.live.pending.size||[w.sim.player,...w.sim.pets].some(a=>a.route.length)){await new Promise(r=>setTimeout(r,100));continue}const r=w.nav.find(w.sim.player.cell,goal);if(r.status!=='ok')throw Error('no route');if(r.path.length<=1)return 'arrived';let t=r.path[1];for(let i=Math.min(6,r.path.length-1);i>0;i--){const q=w.nav.findNative(w.sim.player.cell,r.path[i]);if(q.status==='ok'&&q.path.length<10){t=r.path[i];break}}w.command(t);await new Promise(r=>setTimeout(r,250))}throw Error('walk timeout')}''',{'goal':goal,'transition':transition})
 report={'actual_server':True,'before':state()};assert report['before']['map']=='112'
 normalize=lambda s:{n:sorted((int(slot),i['item'],i['count'])for slot,i in s['world']['inventory'][n].items())for n in ('pocket','equipment')}
 try:
  walk({'x':22,'y':178},True);page.wait_for_function('worldPreview.live.ready&&worldPreview.data.map==="111"',timeout=15000);report['on_111']=state();assert report['on_111']['transport']['zone_port']==20167;assert normalize(report['before'])==normalize(report['on_111']);print('RETURNED 111',report['on_111']['world']['player']['cell'],flush=True)
  before=state();page.locator('#live-coast').click();page.wait_for_function('worldPreview.live.ready&&worldPreview.data.map==="112"',timeout=60000);after=state();report['crossing']={'before':before,'after':after}
  assert after['transport']['zone_port']==20168;assert after['transport']['zone_connections']==before['transport']['zone_connections']+1;assert after['packet_counts']['login:send:21']==before['packet_counts']['login:send:21'];assert after['retry']==before['retry'];assert normalize(before)==normalize(after)
  assert after['world']['combat']['target']is None and not after['world']['pickup_pending'];assert page.evaluate('gameplay.selected===null&&gameplay.selectedDrop===null');print('CROSSED 111 ->112',after['world']['player']['cell'],flush=True)
  walk({'x':55,'y':160});page.wait_for_function('Object.values(gameplay.world.entities).some(e=>e.kind===4)',timeout=20000);before=state();page.locator('#live-fault').click();page.wait_for_function('(e)=>worldPreview.live.ready&&worldPreview.live.epoch>e',arg=before['epoch'],timeout=30000);after=state();report['recovery']={'before':before,'after':after};assert after['map']=='112'and after['transport']['zone_port']==20168;assert normalize(before)==normalize(after);assert len(after['world']['pets'])==6
  page.wait_for_function('Object.values(gameplay.world.entities).some(e=>e.kind===4)',timeout=10000)
  report['nearby_after_recovery']=state();assert all(e['received_ms']>=report['nearby_after_recovery']['world']['clock']['received_ms']for e in report['nearby_after_recovery']['world']['entities'].values());walk({'x':36,'y':178});report['final']=state();page.screenshot(path=str(OUT/'gameplay-crosszone.png'),full_page=True);assert not errors
 finally:
  report['final']=state();report['js_errors']=errors;(OUT/'gameplay-crosszone-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));b.close()
