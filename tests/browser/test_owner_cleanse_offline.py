"""Normal I/F1 cleanse self/pet flow; synthetic packets, no game connection."""
import argparse
import gzip
import json
from offline_page import ROOT, run_page

HISTORY = 'docs/evidence/t995-snatcher-observe01/report.json.gz'
SETUP = r'''async state=>{
 const live=worldPreview.live;window.__cleanseState=structuredClone(state);
 const s=__cleanseState,w=s.world;s.epoch=1727;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
 w.player.name='OFFLINE CLEANSE';w.player.stats[11]=180;w.skill_operation=null;w.combat.target=null;w.entities={};w.drops={};
 w.skill_effects.effects=[{skill:23,effect:8},{skill:24,effect:9},{skill:31,effect:15}];w.skill_effects.known_absent=[];
 w.player.effects=w.skill_effects.effects.map(r=>({kind:r.skill,slot:r.effect}));
 s.owner_cleanse_capability={skill:25,level:3,target:'self_or_owned_pet',mp_cost:60,max_distance:8,duration_ms:0,cooldown_ms:5000};
 window.__seedCleanse=async()=>{w.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(structuredClone(s),live.generation);worldPreview.setPaused(true);gameplay.paint()};
 await __seedCleanse();window.__calls=[];window.__reads=0;
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 live.refresh=()=>{__reads++;return Promise.resolve()};
 window.__receipt=(status='pending',ends=[])=>{const b=__calls.at(-1).body,self=b.target.kind===3,expected=self?[{skill:23,effect:8},{skill:31,effect:15}]:[],matched=expected.filter(r=>ends.some(e=>e.skill===r.skill&&e.effect===r.effect));return {kind:'owner_cleanse',epoch:b.epoch,request_id:b.request_id,skill:25,level:3,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost:60,effects:expected},status,cast_confirmed:status==='confirmed',mp_observed:status==='confirmed',success_observed:status==='confirmed',effects_complete:self,ended_effects_observed:ends,expected_effects_ended_observed:matched,expected_effects_all_ended_observed:!!expected.length&&matched.length===expected.length,effect_end_causality_proven:false,started_ms:123,...(status==='confirmed'?{raw_result:1}:{})}};
 window.__cleanseEvent=e=>live.event({...e,epoch:live.epoch,id:Math.max(live.lastId,ownerCleanseUI.eventId||0)+1});
 const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 解毒术 · 无实服请求';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('skills-panel').prepend(banner);
}'''


def verify(page, out, report):
    report.update(historical_state_replay=True, synthetic_effects_and_receipts=True,
                  limits=['No live cast, poison removal, randomness, recovery or save acceptance.',
                          'No original cleanse animation, audio or Windows verification.'])
    source = json.loads(gzip.decompress((ROOT / HISTORY).read_bytes()))
    state = next(row['state'] for row in source['steps'] if row['step'] == 'fresh_entry')

    def check(expression, label):
        assert page.evaluate(expression), label
        report['checks'].append(label)

    def panel():
        if page.locator('#skills-panel').is_hidden():
            page.locator('#skills-toggle').click()

    page.evaluate(SETUP, state)
    page.wait_for_load_state('networkidle')
    panel()
    report['preflight'] = page.evaluate('''()=>({gate:ownerCleanseUI.gate(),
      profile:ownerCleanseUI.getProfile(),owner:worldPreview.live.motion.get(0),
      pets:ownerCleanseUI.available().map(p=>({slot:p.slot,generation:p.generation,resource:p.resource}))})''')
    assert report['preflight']['gate'] == '', report['preflight']
    check("!Object.hasOwn(worldPreview.live.motion.get(0),'motion_revision') && ownerCleanseUI.available().length===3",
          'actual production owner motion shape accepted with three owned pet choices')
    page.locator('#owner-cleanse-select').click()
    check('ownerCleanseUI.preview?.target.kind===3 && __calls.length===0', 'normal self preview sends nothing')
    check('!!worldPreview.ownerSnatcherGate() && !!worldPreview.fireballGate() && !!worldPreview.petHealGate() && !!worldPreview.selfEvasionGate()',
          'self preview excludes sibling skill selections')
    check("()=>['/api/move','/api/move-actor','/api/attack','/api/skill/owner-snatcher','/api/skill/fireball'].every(path=>{try{worldPreview.live.beforePost(path);return false}catch(e){return e.serverRejected===true}})&&__calls.length===0",
          'shared transport blocks competing move attack and skill endpoints')
    page.locator('#skills-toggle').click()
    check('!ownerCleanseUI.busy && __calls.length===0', 'closing skill panel cancels unsent cleanse')
    panel()
    page.locator('#quickbar-source').select_option('skill:25:0')
    page.locator('#quickbar-target').select_option('0')
    page.locator('#quickbar-bind').click()
    page.locator('#quickbar-bind').blur()
    page.keyboard.press('F1')
    check('ownerCleanseUI.preview?.target.kind===3 && __calls.length===0', 'F1 previews self without auto submit')
    page.locator('#owner-cleanse-cancel').click()
    check('!ownerCleanseUI.busy && __calls.length===0', 'cancelled quickbar preview sends nothing')
    page.locator('#owner-cleanse-select').click()
    page.locator('#owner-cleanse-confirm').click()
    check("__calls.length===1 && __calls[0].path==='/api/skill/owner-cleanse' && JSON.stringify(Object.keys(__calls[0].body).sort())===JSON.stringify(['epoch','expected','request_id','target']) && JSON.stringify(__calls[0].body.target)===JSON.stringify({kind:3,id:22,generation:0,resource:0})",
          'one fixed self request with no private identity fields')
    page.evaluate("()=>{window.__pending=__receipt();__cleanseEvent({type:'skill_operation',operation:__pending});__cleanseEvent({type:'vitals',actor_kind:3,index:11,value:120});window.__confirmed=__receipt('confirmed');__cleanseEvent({type:'skill_operation',operation:__confirmed})}")
    check('ownerCleanseUI.operation?.cast_confirmed && !ownerCleanseUI.busy && ownerCleanseUI.operation.ended_effects_observed.length===0 && worldPreview.liveWorld.skill_effects.effects.length===3',
          'MP and success receipt confirm cast without locally clearing poison')
    page.evaluate("async()=>{__calls[0].resolve(__pending);await Promise.resolve();await Promise.resolve()}")
    check('ownerCleanseUI.operation.status==="confirmed" && __calls.length===1', 'late pending HTTP cannot undo confirmed SSE')
    page.evaluate("()=>__cleanseEvent({type:'skill_operation',operation:__receipt('confirmed',[{skill:25,effect:10}])})")
    check('ownerCleanseUI.operation.expected_effects_ended_observed.length===0 && !ownerCleanseUI.operation.expected_effects_all_ended_observed',
          '25 effect10 end is not poison-removal proof')
    page.evaluate("()=>{const effects={...worldPreview.liveWorld.skill_effects,effects:[{skill:24,effect:9}],known_absent:[8,15,10]};__cleanseEvent({type:'skill_effects',state:effects});__cleanseEvent({type:'skill_operation',operation:__receipt('confirmed',[{skill:25,effect:10},{skill:23,effect:8},{skill:31,effect:15}])})}")
    check('ownerCleanseUI.operation.expected_effects_all_ended_observed && ownerCleanseUI.operation.effect_end_causality_proven===false && worldPreview.liveWorld.skill_effects.effects.length===1 && worldPreview.liveWorld.skill_effects.effects[0].effect===9',
          'late exact poison ends append while effect9 and causality boundary remain')
    page.locator('#owner-cleanse-status').screenshot(path=str(out / 'cleanse-self-confirmed-offline.png'))
    page.locator('#owner-cleanse-target').select_option('pet0')
    page.locator('#owner-cleanse-select').click()
    check("ownerCleanseUI.preview?.target.kind===0 && document.getElementById('owner-cleanse-preview').textContent.includes('不能宣称无毒或全清')", 'owned pet preview preserves unknown effect-table boundary')
    page.locator('#owner-cleanse-confirm').click()
    check('__calls.length===2 && __calls[1].body.target.kind===0 && __calls[1].body.target.id===22 && __calls[1].body.target.generation===1 && __calls[1].body.target.resource===543',
          'pet request binds current owner entity slot generation and resource')
    page.evaluate("async()=>{__cleanseEvent({type:'vitals',actor_kind:3,index:11,value:60});window.__petConfirmed=__receipt('confirmed',[{skill:23,effect:8},{skill:25,effect:10}]);__cleanseEvent({type:'skill_operation',operation:__petConfirmed});__calls[1].resolve(__petConfirmed);await Promise.resolve();await Promise.resolve()}")
    check('ownerCleanseUI.operation.cast_confirmed && ownerCleanseUI.operation.effects_complete===false && ownerCleanseUI.operation.expected_effects_all_ended_observed===false && !ownerCleanseUI.busy',
          'pet confirmation with observed ends never becomes full-table poison clearance')
    page.evaluate("async()=>{await worldPreview.live.refresh();__cleanseEvent({type:'skill_operation',operation:__petConfirmed});__cleanseEvent({type:'skill_operation',operation:__petConfirmed})}")
    check('__calls.length===2 && worldPreview.liveWorld.player.stats[11]===60', 'read refresh and duplicate receipts cause no extra debit or POST')
    page.set_viewport_size({'width':430,'height':932})
    page.locator('#owner-cleanse-status').screenshot(path=str(out / 'cleanse-pet-mobile-offline.png'))
    page.evaluate("async()=>{__cleanseState.epoch++;__cleanseState.world.map_collision.epoch=__cleanseState.epoch;__cleanseState.world.skill_effects.epoch=__cleanseState.epoch;__cleanseState.world.skill_operation={...__petConfirmed,prior_session:true};await __seedCleanse()}")
    check('__calls.length===2 && !ownerCleanseUI.busy && ownerCleanseUI.previousOperation?.prior_session===true && !ownerCleanseUI.operation',
          'new entry shows historical pet receipt without replay')
    report['submissions'] = page.evaluate('__calls.map(x=>({path:x.path,body:x.body}))')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 't1007-cleanse-browser-', (__file__, HISTORY), verify))
