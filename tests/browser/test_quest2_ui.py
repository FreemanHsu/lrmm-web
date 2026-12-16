"""T606 OFFLINE/SYNTHETIC quest-2 normal-page Chrome acceptance (root only).

Import/--help are inert. Reuses T568 strict random-loopback server, native fetch,
resource SHA audit and cleanup. No gateway/game/SQL/login. --asset-root supplies
read-only populated normal web assets, all tracked sources matching --baseline.
All outputs stay in this checkout's var. This proves UI wiring, not live play.
"""
import argparse
import copy
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).with_name('test_quest_action_browser.py')


def load_runner():
    spec = importlib.util.spec_from_file_location('t606_t568_runner', BASE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fresh_output(value):
    out = (ROOT / value).resolve()
    if out.parent != ROOT / 'var' or not out.name.startswith('t606-quest2-browser-') or out.exists():
        raise ValueError('output must be fresh var/t606-quest2-browser-* in this checkout')
    return out


def build_fixture():
    """Pure synthetic 42/A7/85 replay; production model creates UI receipts.

    T592-shaped complete inventory, deliberately altered first354 decoration/
    count plus second354 stack. This is not a real snapshot or independent
    verification of the model. No sockets, processes, accounts or writes.
    """
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from gameplay import inventory_delta
        from quest_consumption import ConsumptionQuestIntent
    finally:
        sys.path.pop(0)
    evidence = json.loads((ROOT / 'docs/evidence/t600-quest2-consumption-source.json').read_text())
    samples = {s['name']: bytes.fromhex(s['response_hex']) for s in evidence['samples']}
    def item(slot, resource, count=1, **fields):
        return dict(slot=slot, item=resource, count=count, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0) | fields
    rows = [item(0, 8326, duration=10800), item(1, 8593, 99), item(2, 8115, 10)]
    rows += [item(i, n) for i, n in enumerate([5904, 5905, 5906, 5907, 5908, 5908, 5909, 5909, 5910, 3704], 3)]
    rows += [item(13, 356), item(14, 354, 2, option=7, option_level=2, synergy=4, synergy_level=1), item(15, 355), item(16, 354, 3)]
    expected = dict(quests={'1': 2}, gold=282476,
                    inventory=dict(pocket={str(r['slot']): r for r in rows}, equipment={}))
    after = dict(rows[14], count=1)
    update = bytes((0x85, 14, 1)) + struct.pack('<HHBBIBB', *(after[k] for k in ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')))
    packets = [struct.pack('<BHB', 0x42, 2, 1), samples['accept'], update, bytes.fromhex('850f00'), bytes.fromhex('850d00')]
    use = ConsumptionQuestIntent('synthetic-accept', 'accept', expected, npc=3, sequence=0)
    pending, inventory, steps = use.public(), copy.deepcopy(expected['inventory']), []
    for sequence, packet in enumerate(packets, 1):
        projection = None
        if packet[0] == 0x42:
            projection = dict(type='quests_state', complete=True, quests={'1': 2, '2': 1})
        elif packet[0] == 0x85:
            slot, row = inventory_delta(packet)
            if row is None:
                inventory['pocket'].pop(str(slot))
            else:
                inventory['pocket'][str(slot)] = row
            projection = dict(type='inventory_delta', slot=slot, item=row)
        use.observe(packet, sequence=sequence, inventory=inventory)
        steps.append(dict(synthetic=True, packet_hex=packet.hex(), projection=projection, operation=use.public()))
    rejection = ConsumptionQuestIntent('synthetic-reject', 'submit',
        dict(expected, quests={'1': 2, '2': 1}, inventory=copy.deepcopy(inventory)), npc=3, sequence=0)
    rejection.observe(samples['refusal'], sequence=1, inventory=inventory)
    return dict(synthetic=True, actual_game=False, expected=expected, pending=pending,
                steps=steps, after=inventory, rejection=rejection.public(), refusal_hex=samples['refusal'].hex())


SETUP = r"""()=>{
 const live=worldPreview.live,ui=questActionUI,copy=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T606 '+label)};
 check(live instanceof LiveConnection&&ui instanceof QuestActionUI,'production instances');
 check(live.get===LiveConnection.prototype.get&&live.post===LiveConnection.prototype.post,'production fetch');
 const banner=document.createElement('p');banner.id='t606-banner';
 banner.style='background:#8b1616;color:white;padding:10px;font-weight:bold';
 banner.textContent='T606 · OFFLINE / SYNTHETIC 任务2 · NO ACTUAL GAME';
 document.getElementById('quest-panel').prepend(banner);
 const h=window.__t606=window.__t568={live,ui,check,events:[],checks:[],eventId:0,
  menu(choice){return {npc:3,resource:251,revision:choice,request_id:'synthetic-menu-'+choice,
   text:'SYNTHETIC 神树 · '+(choice===2?'你是来帮我的吗？':choice===101?'寻找恢复之叶':'你有没有带来恢复之叶？'),text_encoding_valid:true,
   options:[{id:choice,text:choice===2?'我可以帮你':choice===101?'我在哪里可以找到它？':'带来了',text_encoding_valid:true}]}},
  state(epoch=606,stage='accept'){
   const d=MAP_WORLDS['017'],map='017',cell=[124,87],f=h.fixture;
   const quests=stage==='accept'?{'1':2}:{'1':2,'2':stage==='complete'?2:1};
   const inventory=copy(stage==='accept'?f.expected.inventory:f.after);
   const pets=Object.fromEntries([208,208,208,341,327,278].map((resource,slot)=>['1:'+slot,
    {storage:1,slot,generation:1,variant:0,equipment_slots:3,hp:10,max_hp:10,resource,level:1,status:0}]));
   return {epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,
     profile:MapCollision.PROFILE,map_sha256:d.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,
     flags_b64:d.flags_b64,metadata_b64:d.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},
     clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},
     player:{entity_id:9,name:'SYNTHETIC T606',type:0,color:8569,level:10,free_points:24,
      stats:[17,5,15,5,0,0,0,0,0,0,44,15,44,15],hp:44,max_hp:44,mp:15,max_mp:15,gold:282476,appearance:0,budget:4},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[{skill:1,level:1,allocated:4}],skill_points:5,pet_roster_revision:1,pets,
     quests_snapshot_complete:true,quests,inventory,
     entities:{'5:3':{key:'5:3',kind:5,id:3,resource:251,cell:[125,87],budget:0}},drops:{},pickup_pending:{},combat:{target:null}},
    npc_capabilities:{251:{open:true,choices:[2,33]}},npc_session:{dialog:null,pending:null,uncertain:false},
    quest_action:{candidate:null,operation:null}};
  },
  async seed(epoch,stage='accept'){live.close();live.lastId=h.eventId;await live.sync(h.state(epoch,stage),live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'production hydration')},
  async event(e,epoch=live.epoch,generation=live.generation){e={...copy(e),epoch,id:++h.eventId};h.events.push({event:e,synthetic:true,generation});await live.event(e,generation)},
  async menuEvent(choice){const d=h.menu(choice);await h.event({type:'npc_session',state:{dialog:d,pending:null,uncertain:false}});
   const w=worldPreview.liveWorld,action=choice===101?'accept':'submit';
   const candidate=[101,32].includes(choice)?{epoch:live.epoch,npc_key:'5:3',expected_resource:251,revision:d.revision,action,
    expected:{quests:copy(w.quests),gold:w.player.gold,inventory:copy(w.inventory)}}:null;
   await h.event({type:'quest_action',state:{candidate,operation:null}});
  },
  receipt(body,op){return {...copy(op),request_id:body.request_id,epoch:body.epoch,npc_key:body.npc_key,revision:body.revision,write_started:true}},
  async emit(body,op){await h.event({type:'quest_action',state:{candidate:null,operation:h.receipt(body,op)}})},
  async step(body,index){const step=h.fixture.steps[index];if(step.projection)await h.event(step.projection);await h.emit(body,step.operation)},
  done(name){h.checks.push({name,passed:true,synthetic:true})},
  assets(){const w=worldPreview.liveWorld;return copy({gold:w.player.gold,pets:w.pets,inventory:w.inventory,quests:w.quests})}
 };
 return {normal_index:true,production_ui:true,production_fetch:true,production_event_path:true,synthetic:true,actual_game:false,
  event_source:'Synthetic model receipts/decoded projections through LiveConnection.event; no wire SSE'};
}"""


def scenarios(page, out, report, api):
    runner = load_runner()
    for path in (Path(__file__), BASE, ROOT / 'gateway/quest_consumption.py', ROOT / 'docs/evidence/t600-quest2-consumption-source.json'):
        report['source_sha256'][str(path)] = runner.sha(path)
    report['fixture'] = fixture = build_fixture()
    report['request_budget'] = dict(total=1024, seconds=180, exact_api=9, exact_quest_posts=3, exact_state_gets=1)
    page.evaluate('(fixture)=>{__t606.fixture=fixture}', fixture)
    def check(expression):
        page.evaluate('()=>__t606.check(' + expression + ',' + json.dumps(expression) + ')')
    def panel(name):
        if not page.locator('#' + name + '[data-front]').count():
            page.locator('[data-panel-target="' + name + '"]').click()
    def capture(name, full=False):
        panel('quest-panel')
        target = page.locator('#quest-panel')
        target.scroll_into_view_if_needed()
        assert target.locator('#t606-banner').is_visible()
        if full:
            page.screenshot(path=str(out / name), full_page=True)
        else:
            target.screenshot(path=str(out / name))
        report['screenshots'].append(name)
    def done(name):
        page.evaluate('(n)=>__t606.done(n)', name)
    def select_tree():
        panel('npc-panel')
        # The compact reply keeps the selector folded under Daily Routes.
        if page.locator('#npc-list').is_hidden():
            page.locator('#npc-routes:not([open]) > summary').click()
        page.locator('#npc-list').select_option('5:3')
    def open_menu(action):
        select_tree()
        assert page.locator('#npc-open').is_enabled()
        base = dict(epoch=page.evaluate('worldPreview.live.epoch'), npc_key='5:3', expected_resource=251)
        api.arm('/api/npc/open', base)
        page.locator('#npc-open').click()
        page.wait_for_function('!npcUI.busy')
        if action == 'accept':
            page.evaluate('()=>__t606.menuEvent(2)')
            api.arm('/api/npc/select', dict(base, revision=2, choice=2))
            page.locator('#npc-options [data-choice="2"]').click()
            page.wait_for_function('!npcUI.busy')
        page.evaluate('(c)=>__t606.menuEvent(c)', 101 if action == 'accept' else 32)
    def preview(choice):
        # Leave the log behind the NPC window and scrolled away from confirmation.
        panel('quest-panel')
        page.locator('#quest-panel').evaluate('p=>p.scrollTop=p.scrollHeight')
        panel('npc-panel')
        page.locator(f'#npc-options [data-choice="{choice}"]').click()
        assert page.locator('#quest-panel[data-front]').count() == 1
        assert page.locator('#quest-action-preview').is_visible()
        assert page.locator('#quest-journal').is_hidden()
        assert page.locator('#quest-action-confirm').evaluate('''b=>{
            const r=b.getBoundingClientRect();
            return b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));
        }''')
        assert page.locator('#quest-action-confirm').is_enabled()
    def send():
        expected = page.evaluate('structuredClone(questActionUI.draft.candidate)')
        api.arm('/api/quests/action', expected, hold=True)
        count = len(report['api_requests'])
        page.locator('#quest-action-confirm').click()
        page.wait_for_function('!!questActionUI.request')
        deadline = time.monotonic() + 3
        while len(report['api_requests']) == count and time.monotonic() < deadline:
            page.wait_for_timeout(20)
        assert len(report['api_requests']) == count + 1 and len(api.pending) == 1
        page.locator('#quest-action-confirm').evaluate('(b)=>b.click()')
        return report['api_requests'][-1]['body']
    def step(body, index):
        page.evaluate('([b,i])=>__t606.step(b,i)', [body, index])
    def count(path):
        return sum(r['path'] == path for r in report['api_requests'])

    page.evaluate('()=>__t606.seed(606)')
    page.wait_for_function('gameplay.images["npc:251"]?.complete && gameplay.images["npc:251"].naturalWidth>0')
    open_menu('accept')
    preview(101)
    detail = page.locator('#quest-action-details').inner_text()
    assert '声音的起源 × 5' in detail and '首个物品槽消耗' in detail
    assert '领取会消耗三颗珠子各一颗' in detail
    capture('01-normal-menu-decorated-first-stack-preview.png', full=True)
    before_cancel = len(report['api_requests'])
    page.locator('#quest-action-cancel').click()
    assert len(report['api_requests']) == before_cancel and count('/api/quests/action') == 0
    check('!questActionUI.busy')
    done('normal017/NPC251 open→2→101 preview; all matching beads counted; cancel zero additional POST')

    preview(101)
    before = page.evaluate('()=>__t606.assets()')
    body = send()
    page.evaluate('(b)=>__t606.emit(b,__t606.fixture.pending)', body)
    api.settle({'status': 'pending'})
    page.wait_for_function('questActionUI.flight===null')
    for index in range(4):
        step(body, index)
        check('questActionUI.operation.status==="pending" && questActionUI.busy')
        assert '服务器已确认领取任务2' not in page.locator('#quest-action-status').inner_text()
    assert count('/api/quests/action') == 1
    check('inventoryTransferUI.locked() && equipmentUI.gate()!==""')
    capture('02-42-a7-two85-still-pending.png')
    step(body, 4)
    page.wait_for_function('!questActionUI.busy')
    after = page.evaluate('()=>__t606.assets()')
    assert after == dict(before, inventory=fixture['after'], quests={'1': 2, '2': 1})
    assert after['inventory']['pocket']['14']['option'] == 7 and after['inventory']['pocket']['14']['count'] == 1
    assert after['inventory']['pocket']['16'] == before['inventory']['pocket']['16']
    assert '服务器已确认领取任务2' in page.locator('#quest-action-status').inner_text()
    assert page.locator('#quest-journal [aria-pressed=true]').get_attribute('data-quest') == '2'
    assert page.locator('#quest-journal img').get_attribute('src') == 'quest-journal/2.png'
    capture('03-all-three85-confirmed-exact-assets.png')
    page.locator('#quest-journal [data-quest="1"]').click()
    page.evaluate('questActionUI.paint()')
    assert page.locator('#quest-journal [aria-pressed=true]').get_attribute('data-quest') == '1'
    done('one accept POST; 42+A7+two85 pending; final85 confirms exact first-slot consumption; other assets unchanged')

    open_menu('submit')
    preview(32)
    assert '恢复之叶 × 0' in page.locator('#quest-action-details').inner_text()
    before = page.evaluate('()=>__t606.assets()')
    body = send()
    page.evaluate('(b)=>__t606.emit(b,__t606.fixture.rejection)', body)
    api.settle({'status': 'rejected'})
    page.wait_for_function('!questActionUI.busy')
    assert page.evaluate('()=>__t606.assets()') == before
    text = page.locator('#quest-action-status').inner_text()
    assert '服务器未接受此次提交' in text and '我需要恢复之叶，在大头鹰那里可以得到' in text
    capture('04-missing357-original-refusal.png')
    done('in-progress open→32; missing357 permits one submit; exact original refusal leaves assets unchanged')

    page.evaluate('()=>__t606.seed(607)')
    open_menu('accept')
    preview(101)
    body = send()
    for index in range(4):
        step(body, index)
    old_generation = page.evaluate('worldPreview.live.generation')
    page.evaluate('()=>__t606.event({type:"phase",phase:"offline"})')
    check('!worldPreview.live.ready && document.getElementById("quest-action-confirm").disabled')
    # A disconnect closes the play shell. Capture the actual recovery screen.
    assert page.locator('[data-panel-target="quest-panel"]').is_hidden()
    assert page.locator('#quest-action-confirm').is_hidden()
    assert count('/api/quests/action') == 3
    interrupted = '05-interrupted-no-complete-receipt.png'
    page.screenshot(path=str(out / interrupted))
    report['screenshots'].append(interrupted)
    restored = page.evaluate('b=>{const h=__t606,s=h.state(608,"submit"),op=h.receipt(b,h.fixture.steps[3].operation);op.status="unconfirmed";op.prior_session=true;s.quest_action.operation=op;return s}', body)
    api.arm('/api/state', response=restored)
    page.evaluate('()=>worldPreview.live.refresh()')
    page.wait_for_function('worldPreview.live.ready && worldPreview.live.epoch===608')
    api.settle({'status': 'confirmed'})
    page.wait_for_function('questActionUI.flight===null')
    check('questActionUI.operation===null && questActionUI.previousOperation.status==="unconfirmed" && !questActionUI.busy')
    restored_assets = page.evaluate('()=>__t606.assets()')
    text_before = page.locator('#quest-action-status').inner_text()
    assert '进行中' in text_before and '上次任务操作记录' in text_before and '服务器已确认领取' not in text_before
    assert '不要再次提交' in text_before and page.locator('#quest-action-confirm').is_disabled()
    page.evaluate('async ([b,g])=>{const h=__t606,op=h.receipt(b,h.fixture.steps[4].operation);await h.event({type:"quest_action",state:{candidate:null,operation:op}},607);await h.event({type:"quest_action",state:{candidate:null,operation:{...op,epoch:608}}},608,g)}', [body, old_generation])
    assert page.locator('#quest-action-status').inner_text() == text_before
    assert page.evaluate('()=>__t606.assets()') == restored_assets
    assert restored_assets['inventory'] == fixture['after']
    assert count('/api/state') == 1 and count('/api/quests/action') == 3
    capture('06-new-epoch-restores-not-old-ack.png')
    done('one interruption/refresh/state GET; full snapshot restores task/assets, not absent85; late HTTP/epoch/stream never confirm or resend')

    page.evaluate('()=>__t606.seed(609,"complete")')
    select_tree()
    assert page.locator('#npc-open').is_disabled()
    assert '按 Q 核对后续询问。确认询问可能写入任务进度。' in page.locator('#npc-coverage').inner_text()
    assert '请使用下方独立预览并确认' in page.locator('#quest-action-status').inner_text()
    assert page.locator('[data-role="quest-handoff-confirm"]').is_disabled()
    page.locator('#npc-open').evaluate('(b)=>b.click()')
    check('questActionUI.operation===null && questActionUI.previousOperation===null && !questActionUI.busy')
    assert '已完成（以当前任务日志为准）' in page.locator('#quest-action-status').inner_text()
    assert '服务器已确认' not in page.locator('#quest-action-status').inner_text()
    assert '已完成 · 世界 #2' in page.locator('#quest-journal button[data-quest="2"]').inner_text()
    capture('07-complete-hidden10-open-protected.png', full=True)
    done('completed snapshot only displays task state; ordinary NPC251 open disabled to protect hidden switch10')
    report['synthetic_results'] = page.evaluate('()=>({checks:__t606.checks,events:__t606.events,streams:__t568Streams,forbidden:__t568Forbidden})')
    assert len(report['synthetic_results']['checks']) == 5 and not report['synthetic_results']['forbidden']
    assert len(report['api_requests']) == 9 and count('/api/quests/action') == 3
    assert not api.expected and not api.pending and all(r['settled'] for r in report['api_requests'])
    assert any('017' in path for path in report['static_requests']), 'map017 must actually load'
    assert '/npc/251.png' in report['static_requests'], 'NPC251 atlas must actually load'
    report['loaded_resources'] = list(report['static_requests'])
    page.evaluate('()=>worldPreview.live.close()')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, help='Reviewed production web Git commit')
    parser.add_argument('--output', required=True, help='Fresh var/t606-quest2-browser-* in this checkout')
    parser.add_argument('--asset-root', type=Path, help='Read-only populated production web directory, e.g. ./web')
    args = parser.parse_args(argv)
    try:
        fresh_output(args.output)
    except ValueError as error:
        parser.error(str(error))
    runner = load_runner()
    runner.__file__ = str(Path(__file__).resolve())
    runner.fresh_output, runner.SETUP, runner.scenarios = fresh_output, SETUP, scenarios
    previous = os.environ.get('LRMM_WEB_ROOT')
    if args.asset_root:
        os.environ['LRMM_WEB_ROOT'] = str(args.asset_root.resolve())
    try:
        return runner.main(['--baseline', args.baseline, '--output', args.output])
    finally:
        if previous is None:
            os.environ.pop('LRMM_WEB_ROOT', None)
        else:
            os.environ['LRMM_WEB_ROOT'] = previous


if __name__ == '__main__':
    raise SystemExit(main())
