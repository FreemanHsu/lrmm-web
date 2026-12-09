"""Original NPC265 at actual recorded entity5:29 on normal057; historical replay only."""
import argparse,json
from copy import deepcopy
from offline_page import ROOT,run_page
HISTORY='docs/evidence/t1064-loading01/report.json'

def verify(page,out,r):
 rows=json.loads((ROOT/HISTORY).read_text())['steps']
 s=deepcopy(next(q['state'] for q in rows if q['step']=='fresh_entry'))
 w=s['world'];assert w['map']=='057'
 key='5:29';entity=w['entities'][key];assert entity['kind']==5 and entity['resource']==265 and entity['cell']==[88,131];cell=entity['cell']
 r.update(synthetic_entity=False,historical_map_snapshot=True,actual_game_server=False,limits=['Recorded actual742 entity5:29 resource265/cell88,131; historical replay, no new login or NPC service.','Original normal art only; no Windows phase parity.'])
 page.evaluate('''async s=>{s.world.clock.received_ms=performance.now();for(const m of s.latest)m.received_ms=performance.now();const live=worldPreview.live;live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
 const badge=document.createElement('p');badge.textContent='历史742原实体回放 · 实体5:29／资源265／原坐标88,131 · 无新实服或NPC服务请求';badge.style='background:#8b1616;color:white;padding:8px';document.querySelector('.map-area').prepend(badge);
 window.__npc265Draws=[];const original=gameplay.sprite.bind(gameplay);gameplay.sprite=(resource,a,status,key,kind,...rest)=>{const result=original(resource,a,status,key,kind,...rest);if(resource===265&&kind===5)__npc265Draws.push({resource,key,result});return result};}''',s)
 page.wait_for_load_state('networkidle');page.wait_for_function('()=>gameplay.images["npc:265"]?.complete&&gameplay.images["npc:265"].naturalWidth===208')
 assert page.evaluate('gameplay.actorAssets["npc:265"].name')=='阿弗莱德';r['checks'].append('normal NPC namespace loads original np012 atlas/name')
 page.locator('#world').scroll_into_view_if_needed();box=page.locator('#world').bounding_box();point=page.evaluate('c=>worldPreview.screen({x:c[0],y:c[1]})',cell)
 dx=(640-point['x'])*box['width']/1280;dy=(410-point['y'])*box['height']/820;x=box['x']+box['width']/2;y=box['y']+box['height']/2
 page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+dx,y+dy,steps=8);page.mouse.up();page.evaluate('__npc265Draws=[];worldPreview.render()')
 assert any(q['key']==key and q['result'] for q in page.evaluate('__npc265Draws'));r['checks'].append('normal canvas renders recorded NPC265 from original art')
 assert page.evaluate('k=>gameplay.world.entities[k].cell',key)==cell;r['checks'].append('normal camera pan preserves recorded entity position')
 assert page.evaluate('worldPreview.liveWorld.map')=='057';r['checks'].append('normal057 map retained without new service capability')
 page.locator('.map-area').screenshot(path=str(out/'npc265-original-recorded-position.png'))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1069-npc265-browser-',(__file__,HISTORY),verify))
