"""Normal world replay of actual T716 NPC89/271, original art, offline pan only."""
import argparse
import json
from offline_page import ROOT,run_page

HISTORY='docs/evidence/t716-pet-heal-actual02/report.json'
TOWN_HISTORY='docs/evidence/t836-stack-family-actual01/report.json'
CHOICE_HISTORY='docs/evidence/t937-weaken-actual02/report.json'
def verify(page,out,r,*,town=False,choice=False):
    history=CHOICE_HISTORY if choice else TOWN_HISTORY if town else HISTORY
    targets=((256,'选择之镜'),(260,'技能创始人')) if choice else ((269,'合成能手'),(686,'宠物管理员')) if town else ((271,'沃普'),(89,'仓库管理员'))
    report=json.loads((ROOT/history).read_text());state=next(x['state'] for x in report['steps'] if x['step']==('allocation_result' if choice else 'fresh_entry' if town else 'before_cast'))
    r.update(historical_snapshot_replay=True,limits=['No new live NPC interaction or Windows parity.','Camera pan only; original entity cells retained.'])
    page.evaluate('''async ({s,ids,label})=>{const live=worldPreview.live;s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
      const badge=document.createElement('div');badge.textContent=label;badge.style='background:#8b1616;color:white;padding:8px';document.querySelector('.map-area').prepend(badge);
      window.__npcDraws=[];const draw=gameplay.sprite.bind(gameplay);gameplay.sprite=(resource,a,status,key,kind,...rest)=>{const result=draw(resource,a,status,key,kind,...rest);if(kind===5&&ids.includes(resource))__npcDraws.push({resource,key,result});return result};
    }''',dict(s=state,ids=[row[0]for row in targets],label='OFFLINE / '+('T937' if choice else 'T836' if town else 'T716')+' 原快照 · NPC 原图 · 零实服请求'))
    page.wait_for_load_state('networkidle')
    for resource,name in targets:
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
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True)
    modes=p.add_mutually_exclusive_group();modes.add_argument('--town057',action='store_true');modes.add_argument('--choice-mirror',action='store_true');a=p.parse_args()
    return run_page(a.output,'t943-choice-browser-' if a.choice_mirror else 't839-town-browser-' if a.town057 else 't721-map111-browser-',[__file__,CHOICE_HISTORY if a.choice_mirror else TOWN_HISTORY if a.town057 else HISTORY],lambda page,out,r:verify(page,out,r,town=a.town057,choice=a.choice_mirror))
if __name__=='__main__':raise SystemExit(main())
