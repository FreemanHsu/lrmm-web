"""Finite normal-page handoff integration; synthetic authority, no game network."""
import argparse
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS
from test_quest_action_browser import SETUP

SETUP_TREE = SETUP.replace("worldPreview.data,map=d.map", "MAP_WORLDS['017'],map=d.map").replace("check(map==='057','production map057')", "check(map==='017','production map017')")
SEED = r'''async()=>{
 const h=__t568,live=h.live,s=h.state(1041,'complete');s.entry_generation=4;
 s.world.quests={'1':2,'2':2};s.world.entities={'5:7':{key:'5:7',kind:5,id:7,resource:251,cell:[125,87],budget:0}};
 s.npc_capabilities={251:{open:false,choices:[]}};
 s.quest_handoff={profile:'npc251-tree-handoff-v1',available:true,reason:null,candidates:[{epoch:s.epoch,npc_key:'5:7',expected_resource:251,revision:8,baseline_digest:'a'.repeat(64)}],operations:[],storage_fault:false,blocks_actions:false,prevents_repeat:false,revision:8};
 window.__treeState=s;window.__treeCalls=[];
 live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
 live.post=(path,body)=>new Promise((resolve,reject)=>__treeCalls.push({path,body:structuredClone(body),resolve,reject}));
 window.__treeReply=()=>{const b=__treeCalls[0].body;return {kind:'quest_handoff',request_id:b.request_id,quest:2,npc:7,resource:251,choice:1,status:'reply_observed',may_have_sent:true,initial_sequence:20,write_sequence:21,observed:{sequence:22,texts:['很遗憾，我没有能够完全恢复，到马吉利塔 (X:100,Y:100)找占卜师阿娜斯吧，她可以帮助我']},hidden_count:null,hidden_write_verified:false,persistence_verified:false,original_epoch:b.epoch,entry_generation:4,npc_key:b.npc_key,candidate_revision:b.revision,baseline_digest:b.baseline_digest,operation_revision:3,journal_revision:3,delivery:'may_have_sent',reason:null,prior_session:false,storage_fault:false}};
}'''

def verify(page,out,r):
    r.update(synthetic_authority=True, limits=['No actual A6, A7, hidden progress, recovery or save proof.'])
    page.evaluate(SETUP_TREE);page.evaluate(SEED);page.wait_for_load_state('networkidle')
    def check(js,label):
        if not page.evaluate(js):
            r['failure_state']=page.evaluate("()=>({gate:questHandoffUI.gate(),parentGate:questActionUI.gate(),invalid:questHandoffUI.invalid,status:document.querySelector('[data-role=quest-handoff-status]').textContent,ready:worldPreview.live.ready})")
            raise AssertionError(label)
        r['checks'].append(label)
    panel=page.locator('#quest-panel')
    page.locator('[data-panel-target="quest-panel"]').click()
    check('questActionUI.handoff===questHandoffUI && questHandoffUI.bound.world===worldPreview.liveWorld','normal page shares current hydrated world and composed UI')
    check('questHandoffUI.gate()==="" && !questActionUI.busy','candidate enabled without recursive shared gate')
    preview=page.locator('[data-role="quest-handoff-preview"]');cancel=page.locator('[data-role="quest-handoff-cancel"]');confirm=page.locator('[data-role="quest-handoff-confirm"]')
    preview.click();check('questActionUI.busy && !questActionUI.localBusy && !!worldPreview.skillLearningGate() && !!worldPreview.storageGate() && __treeCalls.length===0','handoff preview blocks competing normal panels without POST')
    panel.screenshot(path=str(out/'preview.png'))
    cancel.click();check('!questActionUI.busy && __treeCalls.length===0','cancel releases composition with zero POST')
    page.evaluate("questActionUI.unknown=true;questActionUI.paint()")
    check('!!questHandoffUI.gate() && document.querySelector("[data-role=quest-handoff-preview]").disabled','old quest uncertainty blocks new handoff')
    page.evaluate("questActionUI.unknown=false;questActionUI.paint()")
    preview.click();page.evaluate("__t568.event({type:'entity',entity:{...worldPreview.liveWorld.entities['5:7']}})")
    check('!questHandoffUI.draft && __treeCalls.length===0','normal entity replacement invalidates unsubmitted preview')
    preview.click();confirm.click()
    check('__treeCalls.length===1 && __treeCalls[0].path==="/api/quests/tree-handoff" && Object.keys(__treeCalls[0].body).length===6 && questActionUI.busy','normal confirm makes one frozen handoff intention')
    page.evaluate("async()=>{const state={...__treeState.quest_handoff,available:false,candidates:[],operations:[__treeReply()],prevents_repeat:true,revision:9};await __t568.event({type:'quest_handoff',state})}")
    check('questHandoffUI.state.operations[0]?.status==="reply_observed" && !questActionUI.busy && !questHandoffUI.invalid','production event transport delivers terminal reply and releases unrelated actions')
    check('document.querySelector("[data-role=quest-handoff-status]").textContent.includes("保存结果尚未核验") && document.querySelector("[data-role=quest-handoff-status]").textContent.includes("尚未核实占卜师的位置") && questHandoffUI.state.operations[0].hidden_count===null','reply cannot claim hidden progress or saved outcome')
    page.evaluate("async()=>{__treeCalls[0].resolve({...__treeReply(),status:'pending',observed:null,operation_revision:2,journal_revision:2});await Promise.resolve();await Promise.resolve()}")
    check('questHandoffUI.state.operations[0].status==="reply_observed" && __treeCalls.length===1','late HTTP pending does not downgrade or resend')
    panel.screenshot(path=str(out/'reply.png'))
    status = page.locator('[data-role="quest-handoff-status"]')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        status.scroll_into_view_if_needed()
        text = status.inner_text()
        assert text.count('X:100,Y:100') == 1 and text.count('无法步行到达') == 1, text
        assert '暂不提供前往路线' in text and confirm.is_disabled()
        assert status.evaluate("""n=>{
          const b=n.getBoundingClientRect(),p=n.closest('.play-panel').getBoundingClientRect();
          return !scrollY && b.top>=p.top && b.bottom<=Math.min(p.bottom+1,innerHeight) &&
            n.scrollWidth<=n.clientWidth+1 && n.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
        }"""), width
        panel.screenshot(path=str(out/f'reply-{width}.png'))
        r['checks'].append(f'blocked dialogue cell, no new route or submission at {width}')
    page.set_viewport_size(dict(width=1440, height=1100))
    page.evaluate("async()=>{const live=worldPreview.live,s=structuredClone(__treeState);s.epoch++;s.last_event_id=live.lastId+1;s.world.map_collision.epoch=s.epoch;s.entry_generation++;s.quest_handoff={...questHandoffUI.state,operations:[{...__treeReply(),prior_session:true}],revision:10};live.close();await live.sync(s,live.generation);worldPreview.setPaused(true)}")
    check('!questActionUI.busy && questHandoffUI.state.operations[0].prior_session && !!questHandoffUI.gate() && __treeCalls.length===1','new entry displays history, prevents repeat, releases unrelated panels')
    check('!worldPreview.skillLearningGate() && !worldPreview.storageGate()','history does not indefinitely lock unrelated normal actions')
    panel.screenshot(path=str(out/'history.png'))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    raise SystemExit(run_page(args.output,'t1041-handoff-browser-',[
        'tests/browser/test_quest_handoff_offline.py','tests/browser/test_quest_action_browser.py','tests/browser/test_world_shell_offline.py'],verify))
