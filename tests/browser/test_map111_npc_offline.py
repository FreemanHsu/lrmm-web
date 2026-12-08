"""Normal world replay of actual T716 NPC89/271, original art, offline pan only."""
import argparse
import json
from offline_page import ROOT,run_page

HISTORY='docs/evidence/t716-pet-heal-actual02/report.json'
def verify(page,out,r):
    report=json.loads((ROOT/HISTORY).read_text());state=next(x['state'] for x in report['steps'] if x['step']=='before_cast')
    r.update(historical_snapshot_replay=True,limits=['No new live NPC interaction or Windows parity.','Camera pan only; original entity cells retained.'])
    page.evaluate('''async s=>{const live=worldPreview.live;s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
      const badge=document.createElement('div');badge.textContent='OFFLINE / T716 原快照 · NPC 原图 · 零实服请求';badge.style='background:#8b1616;color:white;padding:8px';document.querySelector('.map-area').prepend(badge);
      window.__npcDraws=[];const draw=gameplay.sprite.bind(gameplay);gameplay.sprite=(resource,a,status,key,kind,...rest)=>{const result=draw(resource,a,status,key,kind,...rest);if(kind===5&&[89,271].includes(resource))__npcDraws.push({resource,key,result});return result};
    }''',state)
    page.wait_for_load_state('networkidle')
    for resource,name in ((271,'沃普'),(89,'仓库管理员')):
        page.wait_for_function('r=>gameplay.images["npc:"+r]?.complete && gameplay.images["npc:"+r].naturalWidth>0',arg=resource)
        target=page.evaluate('r=>Object.values(gameplay.world.entities).find(e=>e.kind===5&&e.resource===r)',resource)
        assert target and page.evaluate('r=>gameplay.actorAssets["npc:"+r].name',resource)==name
        page.locator('#world').scroll_into_view_if_needed();box=page.locator('#world').bounding_box()
        point=page.evaluate('c=>worldPreview.screen({x:c[0],y:c[1]})',target['cell'])
        dx=(640-point['x'])*box['width']/1280;dy=(410-point['y'])*box['height']/820
        x=box['x']+box['width']/2;y=box['y']+box['height']/2
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+dx,y+dy,steps=8);page.mouse.up()
        page.evaluate('__npcDraws=[];worldPreview.render()')
        draws=page.evaluate('__npcDraws');assert any(x['resource']==resource and x['key']==target['key'] and x['result'] for x in draws)
        page.locator('#world').screenshot(path=str(out/f'npc-{resource}-original-offline.png'))
        r['checks'].append(f'NPC{resource} {name}: current entity identity, original atlas, normal Y-sorted canvas and user camera pan')
    current=page.evaluate('Object.values(gameplay.world.entities).filter(e=>e.kind===5).map(e=>[e.key,e.resource,e.cell])')
    expected=[[e['key'],e['resource'],e['cell']] for e in state['world']['entities'].values() if e['kind']==5]
    assert current==expected;r['checks'].append('Offline camera inspection preserves all actual NPC cells and identities')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    return run_page(a.output,'t721-map111-browser-',[__file__,HISTORY],verify)
if __name__=='__main__':raise SystemExit(main())
