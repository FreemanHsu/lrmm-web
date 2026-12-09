"""Normal NPC300 page composition; synthetic authority, never a live result."""
import argparse
import struct
import sys
from offline_page import ROOT, run_page
from test_quest_action_browser import SETUP

sys.path.insert(0, str(ROOT / 'gateway'))
from npc300_guidance import GuidanceIntent

SETUP_113 = SETUP.replace('worldPreview.data,map=d.map', "MAP_WORLDS['113'],map=d.map").replace("check(map==='057','production map057')", "check(map==='113','production map113')")
SEED = r'''async()=>{
 const h=__t568,live=h.live,s=h.state(1059,'complete');s.entry_generation=4;
 s.world.quests={'165':2,'167':1};
 s.world.entities['5:7'].resource=300;
 const c={epoch:s.epoch,npc_key:'5:7',expected_resource:300,revision:8,action:'check_passage',expected:{quests:structuredClone(s.world.quests),gold:s.world.player.gold,inventory:structuredClone(s.world.inventory)}};
 s.npc_session.dialog={npc:7,resource:300,revision:8,request_id:'synthetic-read',text:'这个地方很危险，你想去吗？',text_encoding_valid:true,options:[{id:2,text:'是的，我想',text_encoding_valid:true}]};
 s.npc_capabilities={300:{open:true,choices:[12]}};
 s.npc300_guidance={candidate:c,operation:null};
 window.__guidanceState=s;window.__guidanceCalls=[];
 live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
 live.post=(path,body)=>new Promise((resolve,reject)=>__guidanceCalls.push({path,body:structuredClone(body),resolve,reject}));
}'''


def verify(page, out, report):
    report.update(synthetic_authority=True, limits=['No actual NPC, A6, A7, 42, recovery or save proof.'])
    page.evaluate(SETUP_113)
    page.evaluate(SEED)
    page.wait_for_load_state('networkidle')

    def check(js, label):
        if not page.evaluate(js):
            report['failure_state'] = page.evaluate("()=>({gate:npc300GuidanceUI.gate(),busy:questActionUI.busy,state:npc300GuidanceUI.state,status:npc300GuidanceUI.nodes.status.textContent,entry:worldPreview.memberContext()?.entry_generation})")
            raise AssertionError(label)
        report['checks'].append(label)

    check('questActionUI.guidance===npc300GuidanceUI && !questActionUI.busy && npc300GuidanceUI.canPreview(npcUI.flow.dialog)', 'current normal-page source and shared gate enable the exact menu')
    if page.locator('#npc-panel').is_hidden():
        page.locator('[data-panel-target="npc-panel"]').click()
    page.locator('#npc-options [data-choice="2"]').click()
    check('!document.getElementById("quest-panel").hidden && !!npc300GuidanceUI.draft && questActionUI.busy && !!worldPreview.storageGate() && !!worldPreview.skillLearningGate() && !questActionUI.localBusy && __guidanceCalls.length===0', 'normal original option opens confirmation and blocks competing actions without a POST')
    panel = page.locator('#quest-panel')
    panel.screenshot(path=str(out / 'preview.png'))
    page.locator('[data-role="npc300-guidance-cancel"]').click()
    check('!questActionUI.busy && __guidanceCalls.length===0', 'cancel releases shared gates with zero POST')
    page.locator('[data-role="npc300-guidance-preview"]').click()
    page.locator('[data-role="npc300-guidance-confirm"]').click()
    check('__guidanceCalls.length===1 && __guidanceCalls[0].path==="/api/quests/npc300-guidance" && Object.keys(__guidanceCalls[0].body).length===7 && questActionUI.busy', 'one normal confirmation submits the seven-field intent')
    body = page.evaluate('__guidanceCalls[0].body')
    model = GuidanceIntent(body['request_id'], body['action'], body['expected'], npc=7, sequence=20)
    model.mark_write_started(sequence=21)
    pending = model.public()
    rows = [(0, '你没有废墟通行证或者友谊的信物'), (12, '友谊的信物？')]
    packet = struct.pack('<BHB', 0xa7, 7, 2) + b''.join(struct.pack('<H', i) + t.encode('gb18030') + b'\0' for i, t in rows)
    model.observe(packet, sequence=22)
    extra = {k: body[k] for k in ('epoch', 'npc_key', 'revision')}
    receipt = model.public() | extra | {'write_started': True}
    page.evaluate("async op=>{await __t568.event({type:'npc300_guidance',state:{candidate:null,operation:op}})}", receipt)
    check('npc300GuidanceUI.state.operation?.status==="reply_observed" && !questActionUI.busy && !npc300GuidanceUI.invalid', 'actual model no-pass synthetic receipt releases the composed lock')
    check('npc300GuidanceUI.nodes.status.textContent.includes("保存结果尚未核验") && !npc300GuidanceUI.nodes.status.textContent.includes("已确认任务165开始")', 'original reply is displayed without invented quest or persistence success')
    page.evaluate("async op=>{__guidanceCalls[0].resolve(op);await Promise.resolve();await Promise.resolve()}", pending | extra | {'write_started': True})
    check('npc300GuidanceUI.state.operation?.status==="reply_observed" && __guidanceCalls.length===1', 'late pending HTTP cannot downgrade the terminal event or resend')
    panel.screenshot(path=str(out / 'reply.png'))
    page.evaluate("async op=>{await __t568.event({type:'npc_session',state:{pending:null,uncertain:false,dialog:{...op.observed.dialog,resource:300,revision:9,request_id:op.request_id}}})}", receipt)
    if page.locator('#npc-panel').is_hidden():
        page.locator('[data-panel-target="npc-panel"]').click()
    page.locator('#npc-options [data-choice="12"]').click()
    check('__guidanceCalls.length===2 && __guidanceCalls[1].path==="/api/npc/select" && __guidanceCalls[1].body.choice===12', 'only the real no-pass menu enables the normal read12 request')
    page.evaluate("async()=>{const c={...__guidanceState.npc300_guidance.candidate,revision:10,action:'ask_guidance'};await __t568.event({type:'npc300_guidance',state:{candidate:c,operation:npc300GuidanceUI.state.operation}})}")
    check('!npc300GuidanceUI.canPreview(npcUI.flow.dialog)', 'new32 candidate cannot use the earlier12 dialog')
    page.evaluate("async()=>{await __t568.event({type:'npc_session',state:{pending:null,uncertain:false,dialog:{npc:7,resource:300,revision:10,request_id:__guidanceCalls[1].body.request_id,text:'您可以从布买的沃普那里获得。',text_encoding_valid:true,options:[{id:32,text:'我要怎么做呢？',text_encoding_valid:true}]}}});__guidanceCalls[1].resolve({status:'received'});await Promise.resolve();await Promise.resolve()}")
    page.locator('#npc-options [data-choice="32"]').click()
    page.locator('[data-role="npc300-guidance-confirm"]').click()
    check('__guidanceCalls.length===3 && __guidanceCalls[2].body.action==="ask_guidance" && __guidanceCalls[2].path==="/api/quests/npc300-guidance"', 'normal32 option joins the separate confirmation path exactly once')
    body2 = page.evaluate('__guidanceCalls[2].body')
    model2 = GuidanceIntent(body2['request_id'], body2['action'], body2['expected'], npc=7, sequence=30)
    model2.mark_write_started(sequence=31)
    model2.observe(struct.pack('<BHB', 0x42, 165, 1), sequence=32)
    model2.observe(struct.pack('<BHBH', 0xa7, 7, 1, 0) + '你可以问沃普，他会告诉你的'.encode('gb18030') + b'\0', sequence=33)
    receipt2 = model2.public() | {k: body2[k] for k in ('epoch', 'npc_key', 'revision')} | {'write_started': True}
    page.evaluate("async op=>{await __t568.event({type:'quests_state',complete:true,quests:{'165':1,'167':1}});await __t568.event({type:'npc300_guidance',state:{candidate:null,operation:op}});__guidanceCalls[2].resolve(op);await Promise.resolve();await Promise.resolve()}", receipt2)
    check('npc300GuidanceUI.state.operation?.result==="restarted" && !questActionUI.busy && worldPreview.liveWorld.quests["165"]===1', 'model-backed42 and A7 confirm the synthetic restart without changing unrelated quests')
    panel.screenshot(path=str(out / 'guidance-result.png'))
    page.evaluate("async()=>{const s=structuredClone(__guidanceState);s.epoch++;s.entry_generation++;s.world.map_collision.epoch=s.epoch;s.last_event_id=worldPreview.live.lastId+1;s.npc_session.dialog=null;s.npc300_guidance={candidate:null,operation:{...npc300GuidanceUI.state.operation,prior_session:true}};worldPreview.live.close();await worldPreview.live.sync(s,worldPreview.live.generation);worldPreview.setPaused(true)}")
    check('npc300GuidanceUI.history?.prior_session && !questActionUI.busy && __guidanceCalls.length===3', 'new entry keeps receipt as history and releases unrelated actions')
    panel.screenshot(path=str(out / 'history.png'))
    state = page.evaluate("()=>({...__guidanceState,world:structuredClone(worldPreview.liveWorld),last_event_id:worldPreview.live.lastId,npc300_guidance:{candidate:null,operation:structuredClone(npc300GuidanceUI.history)},npc_session:{pending:null,dialog:null,uncertain:false}})")
    state['epoch'] += 1
    state['world']['map_collision']['epoch'] = state['epoch']
    report['synthetic_posts_before_reload'] = page.evaluate('__guidanceCalls.map(x=>({path:x.path,body:x.body}))')
    page.reload(wait_until='networkidle')
    page.wait_for_function('!!window.worldPreview && !!window.gameplay')
    page.evaluate("async s=>{s.world.clock.received_ms=performance.now();for(const m of s.latest)m.received_ms=performance.now();worldPreview.live.close();await worldPreview.live.sync(s,worldPreview.live.generation);worldPreview.setPaused(true)}", state)
    check('npc300GuidanceUI.history?.prior_session && !questActionUI.busy && __offlineForbidden.length===0', 'actual browser reload hydrates synthetic history without any API POST or replay')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 't1059-npc300-browser-', [__file__, 'tests/browser/test_quest_action_browser.py', 'gateway/npc300_guidance.py'], verify))
