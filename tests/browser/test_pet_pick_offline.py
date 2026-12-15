"""Visible pet target picker, synthetic state only, no gameplay transport."""
from argparse import ArgumentParser
import json
from offline_page import ROOT,run_page
from experience_controls import front,SOURCE
from test_pet_target_offline import HISTORY,SETUP,profile
from test_world_shell_offline import VIEWPORTS


def verify(page,out,r):
    state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='before_recall')
    p=state['world']['pets']['0:0']
    caster=dict(slot=0,generation=p['generation'],resource=p['resource'],level=p['level'])
    state['pet_target_capabilities']={'casters':[dict(caster=caster,profile=profile(caster),cooldown_until=0)]}
    state['world']['player']['entity_id']=8191
    page.evaluate(SETUP,state)
    assert page.evaluate('petTargetUI.bound() && petTargetUI.actor===8191')
    front(page,'skills-panel')
    near=page.locator('#pet-target-nearest')
    preview=page.locator('#pet-target-select')
    confirm=page.locator('#pet-target-confirm')
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        page.evaluate("""()=>{
          gameplay.chooseMonster(null);
          const m=gameplay.world.entities['4:23'];delete m.target;
          gameplay.paint();petTargetUI.paint();
        }""")
        assert preview.is_disabled() and confirm.is_disabled()
        page.evaluate("""()=>{
          const m=gameplay.world.entities['4:23'];
          window.originalCell=m.cell;
          m.cell=[m.cell[0]+8,m.cell[1]];
          petTargetUI.paint();
        }""")
        near.click(timeout=2300)
        status=page.locator('#pet-target-status')
        assert '9 格' in status.inner_text() and preview.is_disabled() and confirm.is_disabled()
        x,y=page.evaluate('originalCell')
        far=f'泡泡龙（{x+8}，{y}）'
        near_text=f'泡泡龙（{x}，{y}）'
        assert far in status.inner_text() and near_text not in status.inner_text(), status.inner_text()
        page.screenshot(path=out/f'{width}-range.png')
        assert page.evaluate('!gameplay.selected && __calls.length===0')
        page.evaluate("()=>{gameplay.world.entities['4:23'].cell=originalCell;petTargetUI.paint()}")
        assert '八格内有静止怪物' in status.inner_text() and '9 格' not in status.inner_text()
        assert near_text in status.inner_text() and far not in status.inner_text()
        assert preview.is_disabled() and confirm.is_disabled()
        assert page.evaluate('!gameplay.selected && __calls.length===0')
        page.evaluate("""()=>{
          const m=gameplay.world.entities['4:23'];
          m.target=[m.cell[0]+1,m.cell[1]];
          petTargetUI.paint();
        }""")
        assert '没有已确认静止位置' in status.inner_text() and '八格内有' not in status.inner_text()
        assert '泡泡龙' not in status.inner_text()
        page.evaluate("()=>{delete gameplay.world.entities['4:23'].target;petTargetUI.paint()}")
        assert '八格内有静止怪物' in status.inner_text()
        assert near_text in status.inner_text()
        assert status.evaluate("""e=>{
          const b=e.getBoundingClientRect(),p=e.closest('.play-panel').getBoundingClientRect();
          return b.top>=p.top && b.bottom<=p.bottom+1 && e.scrollWidth<=e.clientWidth+1 && !scrollY;
        }""")
        assert page.evaluate('!gameplay.selected && __calls.length===0')
        page.screenshot(path=out/f'{width}-available.png')
        near.click(timeout=2300)
        assert page.evaluate("gameplay.selected==='4:23' && __calls.length===0 && !petTargetUI.busy")
        assert preview.is_enabled() and confirm.is_disabled()
        preview.click()
        assert confirm.is_enabled() and near.is_disabled()
        assert page.evaluate("""()=>['nearest','select','confirm','cancel'].every(k=>{
          const b=document.getElementById('pet-target-'+k),r=b.getBoundingClientRect();
          return r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth&&
             document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===b;
        })&&scrollY===0""")
        page.screenshot(path=out/f'{width}.png')
        page.evaluate("""()=>{
          const m=gameplay.world.entities['4:23'];
          m.motion_revision=(m.motion_revision??0)+1;
          petTargetUI.paint();
        }""")
        assert confirm.is_disabled() and preview.is_enabled()
        assert '目标位置' in status.inner_text() and '重新预览' in status.inner_text()
        preview.click()
        assert confirm.is_enabled()
        page.evaluate("""()=>{const m=gameplay.world.entities['4:23'];
          m.target=[m.cell[0]+1,m.cell[1]];petTargetUI.paint()}""")
        assert confirm.is_disabled() and preview.is_disabled()
        assert '目标尚无静止位置' in page.locator('#pet-target-status').text_content()
        assert '目标已开始移动' in status.inner_text()
        page.screenshot(path=out/f'{width}-moving.png')
        near.click()
        assert page.evaluate("!petTargetUI.busy && __calls.length===0")
        r['checks'].append(dict(width=width,height=height,requests=0))


if __name__=='__main__':
    arg=ArgumentParser(description=__doc__)
    arg.add_argument('--output',required=True)
    raise SystemExit(run_page(arg.parse_args().output,'pet-pick-',
        (__file__,SOURCE,HISTORY,'tests/browser/test_pet_target_offline.py',
         'tests/browser/test_world_shell_offline.py','gateway/pet_target_skill.py'),verify))
