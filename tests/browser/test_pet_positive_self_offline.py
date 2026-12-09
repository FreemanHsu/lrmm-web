"""T1078 normal I panel; synthetic authority only, to run after root integration.

Uses the existing isolated static-page harness. Never accesses a game API.
"""
import argparse
import gzip
import json
from offline_page import ROOT, run_page
from test_pet_positive_offline import HISTORY, SETUP


def verify(page, out, report):
    report.update(historical_state_replay=True, synthetic_caster_and_receipts=True,
                  limits=['No live self cast, effect, save, audio or Windows acceptance.'])
    raw = json.loads(gzip.decompress((ROOT / HISTORY).read_bytes()))
    state = next(x['state'] for x in raw['steps'] if x['step'] == 'fresh_entry')

    def check(expression, label):
        assert page.evaluate(expression), label
        report['checks'].append(label)

    page.evaluate(SETUP, state)
    page.evaluate("""async()=>{
      const s=__positiveState,row=s.pet_positive_capabilities.casters[0];
      s.pet_positive_capabilities.self_casters=[{...structuredClone(row),profile:{...row.profile,profile_id:'own-pet18-level3-self-pet-v1',target:'self_pet'}}];
      await __seedPositive();
    }""")
    page.locator('#skills-toggle').click()
    page.locator('#pet-positive-select').click()
    page.locator('#pet-positive-target').select_option('self_pet')
    check('!petPositiveUI.hasPreview() && __calls.length===0', 'target switch cancels old owner preview without POST')
    page.locator('#pet-positive-select').click()
    check("petPositiveUI.preview.target.kind===petPositiveUI.preview.caster.slot && petPositiveUI.preview.target.generation===petPositiveUI.preview.caster.generation && petPositiveUI.preview.target.id===worldPreview.liveWorld.player.entity_id && petPositiveUI.preview.target.entry_generation===900", 'self preview freezes same pet slot, generation and owner identity')
    check("!!worldPreview.petTargetGate() && !!worldPreview.ownerSnatcherGate() && !!worldPreview.fireballGate()", 'self preview shares sibling skill lock')
    page.locator('#pet-positive-cancel').click()
    check('!petPositiveUI.busy && __calls.length===0', 'self cancel sends nothing')
    page.locator('#pet-positive-select').click()
    page.locator('#pet-positive-confirm').click()
    check("__calls.length===1 && __calls[0].path==='/api/skill/pet-positive' && document.getElementById('pet-positive-target').disabled", 'normal confirmation sends once and locks target')
    page.evaluate("""()=>{
      const b=__calls[0].body,t=worldPreview.live.bridgeNow();
      window.__selfOp={kind:'pet_positive_self',request_id:b.request_id,epoch:b.epoch,skill:18,level:3,caster:b.caster,target:b.target,expected:{mp:60,cost:16,effect:5},status:'pending',mp_observed:false,result_observed:true,effect_observed:false,raw_result:1,started_ms:t,write_started_ms:t,cooldown_until:t+5000};
      __positiveEvent({type:'pet_positive_operation',operation:structuredClone(__selfOp)});
    }""")
    check("petPositiveUI.operation.status==='pending' && petPositiveUI.busy", 'success response alone remains pending')
    page.evaluate("""()=>{
      __selfOp.mp_observed=true;__selfOp.status='result_observed';
      __positiveEvent({type:'pet_positive_operation',operation:structuredClone(__selfOp)});
    }""")
    check("petPositiveUI.operation.status==='result_observed' && !petPositiveUI.busy && petPositiveUI.operation.effect_observed===false", 'MP plus result completes only result_observed')
    check("worldPreview.liveWorld.pets['0:0'].stats[11]===60 && !worldPreview.liveWorld.skill_effects.effects.length", 'receipt does not mutate world MP or owner effects')
    check("petPositivePresentation.instances.length===0 && /效果状态未知/.test(document.getElementById('pet-positive-status').textContent)", 'self result leaves owner presentation empty and effect unknown')
    page.evaluate("async()=>{__calls[0].resolve({status:'pending'});await Promise.resolve();await Promise.resolve()}")
    check("petPositiveUI.operation.status==='result_observed' && __calls.length===1", 'late HTTP cannot undo result or resend')
    page.locator('#pet-positive-panel').screenshot(path=str(out / 'self-result-desktop.png'))
    page.set_viewport_size({'width': 430, 'height': 932})
    page.locator('#pet-positive-panel').screenshot(path=str(out / 'self-result-mobile.png'))
    check('document.documentElement.scrollWidth<=430', 'mobile panel has no horizontal overflow')
    report['submissions'] = page.evaluate('__calls.map(x=>({path:x.path,body:x.body}))')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 't1078-self-browser-',
                             (__file__, 'tests/browser/test_pet_positive_offline.py', HISTORY), verify))
