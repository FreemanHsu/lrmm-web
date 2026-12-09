"""Replay the captured pre-cast UI, with static snapshots and no game access."""
import argparse,json
from offline_page import ROOT,run_page
from test_pet_target_live import intent
REPORT='docs/evidence/t919-pet21-actual01/report.json'
def verify(page,out,r):
    archived=json.loads((ROOT/REPORT).read_text())
    s=next(x['state']for x in archived['steps']if x['step']=='fresh_entry')
    body=intent(s,'own-pet21-level7-v1')
    page.evaluate('''async s=>{const l=worldPreview.live;l.close();s.last_event_id=l.lastId||0;s.world.clock.received_ms=performance.now();for(const m of s.latest)m.received_ms=performance.now();await l.sync(s,l.generation);worldPreview.setPaused(true);window.__calls=[];l.post=(path,body)=>{__calls.push({path,body});throw Error('No POST in snapshot preview')};const b=document.createElement('p');b.textContent='OFFLINE SNAPSHOT · no live cast';document.getElementById('pet-target-panel').prepend(b)}''',s)
    if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
    def snapshot(stage):
        r.setdefault('ui',[]).append(dict(stage=stage,**page.evaluate('''()=>({gate:petTargetUI.gate(),available:petTargetUI.available(),selected:petTargetUI.selectedSlot,monsters:[...document.querySelector('#monster-list').options].map(o=>({value:o.value,disabled:o.disabled})),casters:[...document.querySelector('#pet-target-caster').options].map(o=>({value:o.value,disabled:o.disabled})),selectDisabled:document.querySelector('#pet-target-select').disabled,confirmDisabled:document.querySelector('#pet-target-confirm').disabled})''')))
    snapshot('before_selection')
    page.locator('#monster-list').select_option('4:'+str(body['target']['id']),timeout=1000)
    page.locator('#pet-target-caster').select_option(str(body['caster']['slot']),timeout=1000)
    snapshot('selected')
    page.locator('#pet-target-select').click(timeout=1000)
    snapshot('preview')
    assert page.evaluate('petTargetUI.preview?.profile.level===7 && __calls.length===0')
    r['checks'].append('Frozen real pre-cast target and caster can preview through normal UI with zero POST')
    page.locator('#pet-target-panel').screenshot(path=str(out/'preview.png'))
    page.locator('#pet-target-cancel').click();assert page.evaluate('__calls.length===0')
    r['limits']=['Historical live snapshot replay only; no network, current game, elapsed world movement or actual skill result.']
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t919-pet-snapshot-',(__file__,REPORT,'tests/browser/test_pet_target_live.py'),verify))
