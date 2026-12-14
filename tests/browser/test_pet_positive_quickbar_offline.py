"""Normal page pet18 quickbar preferences/preview; synthetic state, zero live API."""
import argparse,gzip,json
from offline_page import ROOT,run_page
from experience_controls import SOURCE,front,close
from test_pet_positive_offline import SETUP,HISTORY

def verify(page,out,r):
 s=next(x['state']for x in json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()))['steps']if x['step']=='fresh_entry')
 r.update(synthetic_state=True,limits=['No real pet18 cast, random outcome, persistence or Windows acceptance.','Only normal browser preferences and zero-POST preview/cancel.'])
 def check(expr,label):
  assert page.evaluate(expr),label
  r['checks'].append(label)
 page.evaluate(SETUP,s)
 check('quickbarIntegration.sources().some(s=>s.kind==="pet-skill"&&s.id===18&&s.caster===0)','normal page exposes only current supported caster18 source')
 front(page,'system-panel')
 page.locator('#quickbar-source').select_option('pet-skill:18:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click()
 check('JSON.stringify(quickbarIntegration.ui.bindings[0])===JSON.stringify({kind:"pet-skill",id:18,caster:0})&&__calls.length===0','normal source dropdown binds exact three fields without POST')
 close(page,'system-panel');page.keyboard.press('F1')
 check('petPositiveUI.preview?.caster.slot===0&&petPositiveUI.preview?.target.kind===3&&petPositiveUI.preview?.target.entry_generation===900&&__calls.length===0','normal F1 opens current caster owner preview without POST')
 check('!!quickbarIntegration.gate()&&!!worldPreview.petTargetGate()','preview retains shared skill lock')
 page.locator('#pet-positive-cancel').click();check('!petPositiveUI.busy&&__calls.length===0','normal cancel releases preview with zero POST')
 page.locator('[data-quickbar-slot="0"]').click();check('!!petPositiveUI.preview&&__calls.length===0','normal slot click reopens preview with zero POST');page.locator('#pet-positive-cancel').click()
 page.evaluate('''()=>{const src=document.querySelector('[data-quickbar-slot="0"]'),dst=document.querySelector('[data-quickbar-slot="1"]'),dataTransfer=new DataTransfer();src.dispatchEvent(new DragEvent('dragstart',{bubbles:true,dataTransfer}));dst.dispatchEvent(new DragEvent('drop',{bubbles:true,dataTransfer}));src.dispatchEvent(new DragEvent('dragend',{bubbles:true,dataTransfer}))}''')
 check('JSON.stringify(quickbarIntegration.ui.bindings[1])===JSON.stringify(quickbarIntegration.ui.bindings[0])&&!petPositiveUI.busy&&__calls.length===0','normal drag copies preference only and leaves original binding')
 page.evaluate('window.__staleDrag=quickbarIntegration.ui.dragPayload(quickbarIntegration.ui.bindings[0]);__seedPositive()')
 check('quickbarIntegration.ui.drop(2,__staleDrag)===false&&quickbarIntegration.ui.bindings[2]===null&&__calls.length===0','new hydration invalidates dangling drag without restoring intent')
 page.reload(wait_until='networkidle');page.wait_for_function('!!window.worldPreview&&!!window.gameplay');page.evaluate(SETUP,s)
 check('quickbarIntegration.ui.bindings[0]?.id===18&&quickbarIntegration.ui.bindings[1]?.id===18&&!petPositiveUI.busy&&__calls.length===0','normal browser reload restores bindings only, never preview or POST')
 page.locator('[data-quickbar-slot="0"]').click();check('petPositiveUI.preview?.caster.slot===0&&__calls.length===0','restored preference resolves fresh current caster')
 page.locator('#pet-positive-cancel').click();page.set_viewport_size({'width':430,'height':932})
 check('document.documentElement.scrollWidth<=430','430px normal page has no horizontal overflow')
 page.locator('[aria-label="快捷栏当前页"]').screenshot(path=str(out/'pet18-quickbar-offline.png'))
 r['submissions']=page.evaluate('__calls.length')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1026-positive-quickbar-',(__file__,SOURCE,'tests/browser/test_pet_positive_offline.py',HISTORY),verify))
