"""Isolated replay of pet 18 failure and replacement of a selected companion."""
import argparse
import gzip
import json

from offline_page import ROOT, run_page
from test_pet_positive_offline import HISTORY, SETUP
from test_world_shell_offline import VIEWPORTS


FAIL = """async()=>{
 const request=__calls.at(-1),b=request.body,t=worldPreview.live.bridgeNow();
 const op={kind:'pet_positive',request_id:b.request_id,epoch:b.epoch,skill:18,level:3,
  caster:b.caster,target:b.target,expected:{mp:60,cost:16,effect:5},status:'pending',
  mp_observed:false,result_observed:false,effect_observed:false,raw_result:null,
  started_ms:t,write_started_ms:t,cooldown_until:t+5000};
 await __positiveEvent({type:'pet_positive_operation',operation:structuredClone(op)});
 Object.assign(op,{status:'failed',result_observed:true,raw_result:0});
 await __positiveEvent({type:'pet_positive_operation',operation:structuredClone(op)});
 request.resolve({status:'pending'});
}"""

REPLACE = """async()=>{
 const live=worldPreview.live,p=worldPreview.liveWorld.pets['0:0'];
 const row=structuredClone(petPositiveUI.capabilities.casters[0]);
 await __positiveEvent({type:'pet_positive_state',capabilities:{casters:[]},operation:null});
 p.generation+=50;live.motion.get(1).generation=p.generation;
 row.caster.generation=row.profile.pet_generation=p.generation;
 await __positiveEvent({type:'pet_positive_state',capabilities:{casters:[row]},operation:null});
}"""


def verify(page, out, report):
    report.update(synthetic=True, player_time_seconds=0)
    history = json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()))
    state = next(e['state'] for e in history['steps'] if e['step']=='fresh_entry')
    page.evaluate(SETUP, state)
    page.locator('#skills-toggle').click()
    caster = page.locator('#pet-positive-caster')
    preview = page.locator('#pet-positive-select')
    confirm = page.locator('#pet-positive-confirm')
    status = page.locator('#pet-positive-status')
    for count,(width,height) in enumerate(VIEWPORTS,1):
        page.set_viewport_size(dict(width=width,height=height))
        preview.click()
        confirm.click()
        page.evaluate(FAIL)
        assert '未观察到扣除 MP' in status.inner_text()
        page.evaluate(REPLACE)
        assert '原出战槽 1 → 本人' in status.inner_text()
        assert preview.is_disabled() and confirm.is_disabled()
        assert not caster.input_value() and '重新选择施法宠' in caster.locator('option:checked').inner_text()
        assert caster.evaluate("""el=>{
          const r=el.getBoundingClientRect();
          return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el&&
                 document.documentElement.scrollWidth<=innerWidth;
        }""")
        page.screenshot(path=out/f'{width}-reselect.png')
        caster.select_option('0')
        preview.click()
        assert page.evaluate("""()=>petPositiveUI.preview.caster.generation===
          worldPreview.liveWorld.pets['0:0'].generation && petPositiveUI.preview.mp===60""")
        page.locator('#pet-positive-cancel').click()
        assert page.evaluate('__calls.length')==count and not page.evaluate('__reads')
        report['checks'].append(dict(width=width,manual_reselection=True,extra_submissions=0))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output,'pet-positive-reselect-',
        (__file__, 'tests/browser/test_pet_positive_offline.py', 'tests/browser/test_world_shell_offline.py',
         HISTORY), verify))
