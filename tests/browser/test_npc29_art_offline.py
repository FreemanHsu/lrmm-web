"""Original NPC29 on normal057 with explicit synthetic placement; entity29 is resource265."""
import argparse,json
from copy import deepcopy
from offline_page import ROOT,run_page
HISTORY='docs/evidence/t1064-loading01/report.json'

def verify(page,out,r):
 rows=json.loads((ROOT/HISTORY).read_text())['steps']
 s=deepcopy(next(q['state'] for q in rows if q['step']=='fresh_entry'))
 w=s['world'];assert w['map']=='057'
 key=next('5:'+str(i) for i in range(63,-1,-1) if '5:'+str(i) not in w['entities']);cell=[w['player']['cell'][0]+7,w['player']['cell'][1]]
 w['entities'][key]=dict(key=key,id=int(key[2:]),kind=5,resource=29,cell=cell,entry_generation=s['entry_generation'])
 r.update(synthetic_entity=True,historical_map_snapshot=True,actual_game_server=False,limits=['Synthetic resource29 on historical742 map; original entity29 actually has resource265. No live visit or shop test.','Original normal art only; no Windows phase parity.'])
 page.evaluate('''async s=>{s.world.clock.received_ms=performance.now();for(const m of s.latest)m.received_ms=performance.now();const live=worldPreview.live;live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
 const badge=document.createElement('p');badge.textContent='离线显示验证 · 资源29位置为合成夹具；原实体29为资源265 · 无新实服或商店请求';badge.style='background:#8b1616;color:white;padding:8px';document.querySelector('.map-area').prepend(badge);
 window.__npc29Draws=[];const original=gameplay.sprite.bind(gameplay);gameplay.sprite=(resource,a,status,key,kind,...rest)=>{const result=original(resource,a,status,key,kind,...rest);if(resource===29&&kind===5)__npc29Draws.push({resource,key,result});return result};}''',s)
 page.wait_for_load_state('networkidle');page.wait_for_function('()=>gameplay.images["npc:29"]?.complete&&gameplay.images["npc:29"].naturalWidth===143')
 assert page.evaluate('gameplay.actorAssets["npc:29"].name')=='防具商人';r['checks'].append('normal NPC namespace loads original np010 atlas/name')
 page.locator('#world').scroll_into_view_if_needed();box=page.locator('#world').bounding_box();point=page.evaluate('c=>worldPreview.screen({x:c[0],y:c[1]})',cell)
 dx=(640-point['x'])*box['width']/1280;dy=(410-point['y'])*box['height']/820;x=box['x']+box['width']/2;y=box['y']+box['height']/2
 page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+dx,y+dy,steps=8);page.mouse.up();page.evaluate('__npc29Draws=[];worldPreview.render()')
 assert any(q['key']==key and q['result'] for q in page.evaluate('__npc29Draws'));r['checks'].append('normal canvas renders synthetic NPC29 from original art')
 assert page.evaluate('k=>gameplay.world.entities[k].cell',key)==cell;r['checks'].append('normal camera pan preserves synthetic entity position')
 assert page.evaluate('worldPreview.liveWorld.map')=='057';r['checks'].append('normal057 map retained without new service capability')
 page.locator('.map-area').screenshot(path=str(out/'npc29-original-synthetic-placement.png'))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1065-npc29-browser-',(__file__,HISTORY),verify))
