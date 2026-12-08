"""Replay T716 actual entry on normal page; no business/network writes."""
import argparse
import json
from offline_page import ROOT, run_page
from live_owned_session import OwnedSession
from types import SimpleNamespace

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--report',required=True);a=p.parse_args()
    source=(ROOT/a.report).resolve();assert source.is_relative_to(ROOT/'var') or source.is_relative_to(ROOT/'docs/evidence')
    def verify(page,out,r):
        s=next(x['state'] for x in json.loads(source.read_text())['steps'] if x['step']=='fresh_entry')
        page.evaluate('''async s=>{const live=worldPreview.live;s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(s,live.generation);worldPreview.setPaused(true)}''',s)
        page.wait_for_load_state('networkidle');OwnedSession.panel(SimpleNamespace(page=page),'skills')
        page.locator('#pet-heal-choice').select_option('1')
        r['diagnostic']=page.evaluate('''()=>({gate:petHealUI.gate(),shared:worldPreview.petHealGate(),bound:petHealUI.bound(),liveReady:worldPreview.live.ready,available:petHealUI.available().map(p=>p.slot),choice:petHealUI.selectedKey,status:document.getElementById('pet-heal-status').textContent,owner:petHealUI.stationary(0,0),target:petHealUI.stationary(2,petHealUI.selected()?.generation)})''')
        page.locator('#skills-panel').screenshot(path=str(out/'actual-entry-replay-offline.png'))
        assert r['diagnostic']['gate']=='',r['diagnostic'];r['checks'].append('Actual entry enables correct own-pet selection')
        page.locator('#pet-heal-select').click();assert page.evaluate('petHealUI.preview?.target.slot===1');r['checks'].append('Actual target preview through normal page')
        page.locator('#pet-heal-cancel').click();assert page.evaluate('!petHealUI.busy');r['checks'].append('Actual entry cancel stays idle')
    return run_page(a.output,'t714-pet-heal-browser-',[__file__,str(source.relative_to(ROOT))],verify)
if __name__=='__main__':raise SystemExit(main())
