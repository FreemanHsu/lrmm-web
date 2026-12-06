"""Final normal login, server-save comparison and visual delivery (no combat)."""
from pathlib import Path
import json,hashlib,sys
from playwright.sync_api import sync_playwright
import os
CHROME=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'web'
if len(sys.argv)!=2:raise SystemExit('Usage: test_gameplay_final.py /path/to/fresh-readonly-sql-export.tsv')
before=json.loads((OUT/'gameplay-before-final-logout.json').read_text())
rows=[]
for line in Path(sys.argv[1]).read_text().splitlines():
 columns=line.split('\t')
 if len(columns)==4 and all(c.isdigit()for c in columns):rows.append(list(map(int,columns)))
assert rows,'No SQL records'
( ROOT/'var/inventory-sql-final.json').write_text(json.dumps({'query':'SELECT item_idx,socket_type,socket_num,count FROM gamedata.u_item WHERE id_idx=1 AND hero_order=0 ORDER BY socket_type,socket_num','rows':rows},indent=2))
def norm(s):return {n:sorted([int(slot),i['item'],i['count']]for slot,i in s['world']['inventory'][n].items())for n in ('pocket','equipment')}
sql={n:sorted([slot,item,count]for item,kind,slot,count in rows if kind==t)for n,t in [('pocket',0),('equipment',2)]}
assert norm(before)==sql,(norm(before),sql)
with sync_playwright()as p:
 b=p.chromium.launch(executable_path=CHROME,headless=True)
 page=b.new_page(viewport={'width':1500,'height':1400});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.gameplay');page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=20000)
 page.wait_for_function('gameplay.icons.complete&&gameplay.icons.naturalWidth>0&&Object.values(gameplay.images).every(i=>i.complete&&i.naturalWidth>0)')
 after=page.evaluate('worldPreview.live.get("/api/state")');assert norm(after)==sql
 assert after['map']=='112'and after['world']['player']['cell']==[36,178]
 assert after['world']['combat']['target']is None and not after['world']['pickup_pending'];assert len(after['world']['pets'])==6
 assert page.locator('#bag-grid [data-slot="5"]').get_attribute('data-item')=='6162';assert page.locator('#bag-grid [data-slot="6"]').get_attribute('data-count')=='3'
 gone=page.evaluate('''async()=>{try{await gameplay.post('/api/pickup',{drop_id:0});return null}catch(e){return e.message}}''');assert gone and '消失'in gone
 page.wait_for_timeout(1000);page.screenshot(path=str(OUT/'gameplay-final.png'),full_page=True);page.locator('#world').screenshot(path=str(OUT/'gameplay-final-world.png'));page.locator('#bag-grid').screenshot(path=str(OUT/'gameplay-final-inventory.png'))
 assert not errors,errors
 files=['gateway/gameplay.py','gateway/standalone.py','gateway/entry.py','web/gameplay-ui.js','web/world-player.js','web/live-connection.js','web/index.html','tools/build_gameplay_assets.py']
 report={'actual_server':True,'original_client_required':False,'entry':'http://127.0.0.1:18800','checks':{'independent_login':True,'crosszone_111_112_and_recovery':'gameplay-crosszone-validation.json','real_kill_drop_pickup_stack':'gameplay-browser-validation.json','combat_ground_inventory_disconnects':'gameplay-recovery-validation.json','logout_sql_relogin_exact_slots_items_counts':True,'vanished_item_rejected':gone,'parser_session_tests':21,'map_parser_tests':7,'three_map_paths':144,'pet_routes':12,'native_trajectories':28,'browser_replays':7,'js_errors':errors},'persisted_inventory':sql,'new_items':[{'item':6162,'name':'邪恶佩斯项链','slot':5,'count':1},{'item':107,'name':'西斯塔娜之魂','slot':6,'count':3}],'before_logout':before,'final':after,'sha256':{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in files}}
 (OUT/'gameplay-delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({'sql_rows':len(rows),'slot_count':len(sql['pocket']),'saved_items':report['new_items'],'final_map':after['map'],'final_cell':after['world']['player']['cell'],'hp':after['world']['player']['hp'],'epoch':after['epoch'],'js_errors':errors},ensure_ascii=False));b.close()
