"""Three historical owned pets, synthetic active placement and poses, original base art."""
import argparse,json
from offline_page import ROOT,run_page
from test_pet_target_offline import SETUP
HISTORY='docs/evidence/t899-pet20-root/actual02/report.json'

def verify(page,out,r):
    state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='before_cast')
    rows=[next(p for p in state['world']['pets'].values()if p['resource']==n)for n in (341,327,278)]
    state['pet_target_capabilities']={'casters':[]}
    r['limits']=['Historical actual owned identities; synthetic active slots, position and animation only.','No real summons, game commands, Windows or original combat timing/audio claim.']
    page.evaluate(SETUP,state)
    page.evaluate('''async pets=>{
      const s=structuredClone(__petSeed),w=s.world,base=s.latest.find(m=>m.slot===1),owner=s.latest.find(m=>m.slot===0),c=owner.cell;
      w.pets={};w.entities={};s.latest=[owner];const offsets=[[-3,-2],[1,-3],[3,1]];
      pets.forEach((p,i)=>{p.storage=0;p.slot=i;p.generation=800+i;w.pets['0:'+i]=p;const cell=[c[0]+offsets[i][0],c[1]+offsets[i][1]];s.latest.push({...base,slot:i+1,active_slot:i,generation:p.generation,cell,target:cell,position_valid:true})});
      await __petSync(s);gameplay.selected=null;gameplay.paint();window.__petDraws=[];
      const original=gameplay.sprite.bind(gameplay);gameplay.sprite=(resource,...args)=>{const ok=original(resource,...args);if([341,327,278].includes(resource))__petDraws.push([resource,ok]);return ok};
    }''',rows)
    page.wait_for_function('[341,327,278].every(n=>gameplay.images[n]?.complete&&gameplay.images[n].naturalWidth>0)')
    r['checks'].append('normal actor loader loads all three exact current-pet atlases')
    for action,direction in ((0,0),(1,3),(2,7),(3,2),(4,5),(5,1)):
        result=page.evaluate('''({action,direction})=>{for(const a of worldPreview.sim.pets){a.action=action;a.direction=direction;a.elapsed=0;worldPreview.liveWorld.pets['0:'+(a.serverSlot-1)].status=action===5?1:0}const before=JSON.stringify(worldPreview.liveWorld);__petDraws=[];worldPreview.render();return {draws:__petDraws,unchanged:before===JSON.stringify(worldPreview.liveWorld),calls:__calls.length}}''',dict(action=action,direction=direction))
        assert sorted(result['draws'])==[[n,True]for n in (278,327,341)] and result['unchanged'] and result['calls']==0,result
        r['checks'].append(f'three owned-slot bodies action{action}/direction{direction} render original assets without fallback or authority writes')
        if action in (0,2):page.locator('#world').screenshot(path=str(out/f'current-pets-action{action}.png'))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t910-pet-art-',(__file__,'tests/browser/test_pet_target_offline.py',HISTORY),verify))
