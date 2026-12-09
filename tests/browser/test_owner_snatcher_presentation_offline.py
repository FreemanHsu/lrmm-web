"""Original owner5lv7 normal-page rendering; synthetic receipt, no game API."""
import argparse,gzip,json
from offline_page import ROOT,run_page
from test_owner_snatcher_offline import SETUP,HISTORY

def verify(page,out,r):
    r.update(synthetic_receipts=True,original_assets=True,limits=['No live skill5 or positive healing proof.','Audio request lifecycle only; Windows timing/mixer and target hurt pose remain unverified.'])
    state=next(x['state'] for x in json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()))['steps'] if x['step']=='fresh_entry')
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    page.evaluate(SETUP.replace("cell:[c[0]+1,c[1]]", "cell:[c[0]+5,c[1]]"),state);page.wait_for_load_state('networkidle')
    page.evaluate('''()=>{window.__sounds=[];ownerSnatcherPresentation.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a};window.__drawn=[];const draw=ownerSnatcherPresentation.drawTargetAfterBody.bind(ownerSnatcherPresentation);ownerSnatcherPresentation.drawTargetAfterBody=(ctx,b,c)=>{const result=draw(ctx,b,c);if(result)__drawn.push({key:b.key,pos:{...b.actor.pos},tick:ownerSnatcherPresentation.current.tick});return result}}''')
    page.locator('#sound-enabled').check()
    if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
    page.locator('#owner-snatcher-select').click();page.locator('#owner-snatcher-confirm').click()
    page.evaluate("()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:50});__fireEvent({type:'vitals',actor_kind:3,index:10,value:60});window.__confirmed=__receipt('confirmed');__fireEvent({type:'skill_operation',operation:__confirmed});worldPreview.render()}")
    check('ownerSnatcherPresentation.current?.tick===0 && ownerSnatcherPresentation.current.effects.length===1 && ownerSnatcherPresentation.casterPose()?.action===3','current three-proof receipt starts one original layer and owner pose')
    check('__sounds.length===1 && __sounds[0].url==="owner-snatcher/0094.wav" && __sounds[0].plays===1','one original94 request')
    check('__drawn.length>0 && __drawn.every(x=>x.key==="4:23" && x.tick===0)','normal target body pass draws original pixels without advancing')
    page.locator('#skills-toggle').click();page.evaluate('worldPreview.advance(500)')
    page.locator('#world').screenshot(path=str(out/'snatcher-500ms-offline.png'))
    check('ownerSnatcherPresentation.current.tick===20 && ownerSnatcherPresentation.current.effects[0].step===10','25ms normal page clock advances original phase')
    page.evaluate("()=>{__fireEvent({type:'skill_operation',operation:__confirmed});worldPreview.render()}")
    check('ownerSnatcherPresentation.current.tick===20 && __sounds.length===1 && __calls.length===1','duplicate and render do not restart sound, phase or request')
    page.evaluate('worldPreview.advance(250)');check('!ownerSnatcherPresentation.casterPose() && ownerSnatcherPresentation.current.tick===30','owner pose ends750ms while target effect continues')
    page.evaluate("()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,hp:0,status:1}})}")
    check('ownerSnatcherPresentation.current.tick===30 && worldPreview.liveWorld.entities["4:23"].hp===0','same-generation death retains finite effect and authoritative zeroHP')
    page.evaluate('worldPreview.advance(1100)');check('ownerSnatcherPresentation.current.tick===74 && ownerSnatcherPresentation.current.effects[0].completed && ownerSnatcherPresentation.current.effects[0].step===0','original1850ms completion')
    page.evaluate('worldPreview.advance(25)');check('!ownerSnatcherPresentation.current && __calls.length===1 && worldPreview.liveWorld.player.stats[11]===50','1875ms cleanup without MP writes or resend')
    page.evaluate("()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,entry_generation:e.entry_generation+1}})}")
    check('__sounds.every(s=>s.stopped) && ownerSnatcherPresentation.soundStates.size===0','target replacement clears sound immediately')
    page.evaluate("async()=>{__fireState.world.skill_operation=__confirmed;await __seedSnatch();__fireEvent({type:'skill_operation',operation:__confirmed})}")
    check('!ownerSnatcherPresentation.current && __sounds.length===1','snapshot terminal cannot replay effect or sound')
    page.evaluate("window.dispatchEvent(new Event('pagehide'))")
    check('ownerSnatcherPresentation.context===null && ownerSnatcherPresentation.soundStates.size===0','pagehide releases presentation')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t997-snatcher-presentation-browser-',(__file__,HISTORY,'tests/browser/test_owner_snatcher_offline.py'),verify))
