"""NPC300 original art on the normal113 page; explicit synthetic NPC placement."""
import argparse,json
from copy import deepcopy
from offline_page import ROOT,run_page
HISTORY='docs/evidence/t799-map113-actual03/report.json'

def verify(page,out,r):
 rows=json.loads((ROOT/HISTORY).read_text())['steps']
 s=deepcopy(next(q['state'] for q in rows if (q['state'].get('world') or {}).get('map')=='113'))
 w=s['world'];key=next('5:'+str(i) for i in range(63,-1,-1) if '5:'+str(i) not in w['entities']);cell=[w['player']['cell'][0]+7,w['player']['cell'][1]]
 assert all(0<=v<256 for v in cell)
 w['entities'][key]=dict(key=key,id=int(key[2:]),kind=5,resource=300,cell=cell,entry_generation=s.get('entry_generation',w.get('entity_generation',0)))
 r.update(synthetic_entity=True,historical_map_snapshot=True,actual_game_server=False,limits=['Synthetic300 location on historical113; no actual current NPC visibility or service.', 'Normal page original atlas/label only; no Windows phase parity.'])
 page.evaluate('''async s=>{s.world.clock.received_ms=performance.now();for(const m of s.latest)m.received_ms=performance.now();const live=worldPreview.live;live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
 const badge=document.createElement('p');badge.textContent='离线显示验证 · NPC300位置为合成夹具 · 无实服或服务请求';badge.style='background:#8b1616;color:white;padding:8px';document.querySelector('.map-area').prepend(badge);
 window.__npc300Draws=[];const original=gameplay.sprite.bind(gameplay);gameplay.sprite=(resource,a,status,key,kind,...rest)=>{const result=original(resource,a,status,key,kind,...rest);if(resource===300&&kind===5)__npc300Draws.push({resource,key,result});return result};}''',s)
 page.wait_for_load_state('networkidle');page.wait_for_function('()=>gameplay.images["npc:300"]?.complete&&gameplay.images["npc:300"].naturalWidth===545')
 assert page.evaluate('gameplay.actorAssets["npc:300"].name')=='卡勒尼';r['checks'].append('normal NPC namespace loads original np073 atlas/name')
 page.locator('#world').scroll_into_view_if_needed();box=page.locator('#world').bounding_box();point=page.evaluate('c=>worldPreview.screen({x:c[0],y:c[1]})',cell)
 dx=(640-point['x'])*box['width']/1280;dy=(410-point['y'])*box['height']/820;x=box['x']+box['width']/2;y=box['y']+box['height']/2
 page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+dx,y+dy,steps=8);page.mouse.up();page.evaluate('__npc300Draws=[];worldPreview.render()')
 assert any(q['key']==key and q['result'] for q in page.evaluate('__npc300Draws'));r['checks'].append('normal Y-sorted canvas draws NPC300 after ordinary camera pan')
 assert page.evaluate('k=>gameplay.world.entities[k].cell',key)==cell;r['checks'].append('pan leaves synthetic entity identity and cell unchanged')
 assert page.evaluate('worldPreview.liveWorld.map')=='113';r['checks'].append('existing map113 renders without adding a world or service')
 page.locator('.map-area').screenshot(path=str(out/'npc300-original-synthetic-placement.png'))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1055-npc300-browser-',(__file__,HISTORY),verify))
