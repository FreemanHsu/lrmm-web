"""T140 actual Chrome OFFLINE/SYNTHETIC owner-pet presentation acceptance.

Inert on import; requires a fresh --output directory under var/. Only static GET
on a dedicated ephemeral loopback port is allowed. Parsed synthetic events use
real LiveConnection and root UI; this does not exercise SSE or backend codecs.
"""
import argparse
from datetime import datetime, timezone
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading
import traceback
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from test_skills_browser import snapshot

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ['web/index.html', 'web/world-player.js', 'web/live-connection.js',
           'web/gameplay-ui.js', 'web/navigation.js', 'gateway/standalone.py',
           'gateway/owner_pet_session.py', 'gateway/pet_view.py', 'gateway/entry.py',
           'docs/CONTRACTS.md', 'tests/browser/test_skills_browser.py',
           'tests/browser/test_owner_pet_browser.py',
           'tests/fixtures/entry-packets.json', 'tests/fixtures/gameplay-fixture.json',
           'tests/fixtures/transition-entry-fixture.json']


def hashes():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCES}


def seed_snapshot():
    from pet_view import PetView
    seed = snapshot()
    packets = json.loads((ROOT / 'tests/fixtures/entry-packets.json').read_text())
    pets = {}
    for packet in packets:
        if packet['op'] != 0x67:
            continue
        projection = PetView.from_packet(bytes.fromhex(packet['data'])).public()
        row = projection['view']
        if (row['storage'], row['slot']) not in ((0, 2), (1, 0), (1, 1)):
            continue
        row.update(generation=7 + len(pets), origin=projection['origin'],
                   projection_revision=projection['revision'], provenance=projection['provenance'],
                   stats_current=projection['stats_current'])
        row['name'] = f"SYNTHETIC {row['storage']}:{row['slot']}"
        if row['storage'] == 0:
            row['variant'] = 0
        pets[f"{row['storage']}:{row['slot']}"] = row
    seed.update(epoch=140, last_event_id=0)
    seed['world'].update(pets=pets, pet_roster_revision=1, entities={}, drops={})
    seed['world']['player']['name'] = 'T140 OFFLINE / SYNTHETIC'
    seed['latest'][0].update(generation=0, motion_revision=0)
    pet = dict(seed['latest'][0], slot=3, generation=pets['0:2']['generation'],
               budget=min(pets['0:2']['budget'], 31), position_source='owner_stationary_report')
    seed['latest'].append(pet)
    return seed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to((ROOT / 'var').resolve()) or out == (ROOT / 'var').resolve() or out.exists():
        parser.error('--output must be a fresh child directory under repository var/')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', started_utc=datetime.now(timezone.utc).isoformat(),
                  offline=True, synthetic=True, actual_browser=True, actual_game_server=False,
                  source_sha256_start=hashes(),
                  commit_start=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  steps=[], screenshots=[], pageerrors=[], console_errors=[], blocked_requests=[],
                  api_network_attempts=[], websocket_attempts=[], static_requests=0,
                  cleanup={'browser_closed': False, 'server_closed': False},
                  limits=['Historical 66/68/4A/46/67 seed with explicit synthetic owner roster/generation and variant.',
                          'BC/53/8F are labels for synthetic parsed owner_pets events; no backend packet or SSE decoding exercised.',
                          'Movement post is a recorder only; no game command, ACK, login, SQL or real server.',
                          'Refresh is real LiveConnection.sync and root controller hydration, not an HTTP reload or reconnect.'])
    server = None

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if urlsplit(self.path).path.startswith('/api'):
                report['api_network_attempts'].append(self.path)
                self.send_error(403)
            else:
                report['static_requests'] += 1
                super().do_GET()

        def do_POST(self):
            report['api_network_attempts'].append(self.path)
            self.send_error(403)

    try:
        seed = seed_snapshot()
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT / 'web')))
        assert server.server_port != 18800
        threading.Thread(target=server.serve_forever, daemon=True).start()
        origin = f'http://127.0.0.1:{server.server_port}'
        report['static_origin'] = origin
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'), headless=True,
                args=['--disable-background-networking', '--disable-component-update', '--no-first-run'])
            try:
                report['browser_version'] = browser.version
                context = browser.new_context(viewport={'width': 1440, 'height': 1100}, service_workers='block')

                def route(r):
                    req = r.request
                    path = urlsplit(req.url).path
                    if req.method == 'GET' and req.url.startswith(origin + '/') and not path.startswith('/api'):
                        r.continue_()
                    else:
                        record = dict(url=req.url, method=req.method)
                        report['blocked_requests'].append(record)
                        if path.startswith('/api'):
                            report['api_network_attempts'].append(record)
                        r.abort()

                context.route('**/*', route)
                context.route_web_socket('**/*', lambda ws: (report['websocket_attempts'].append(ws.url), ws.close()))
                page = context.new_page()
                page.set_default_timeout(15000)
                page.on('pageerror', lambda error: report['pageerrors'].append(str(error)))
                page.on('console', lambda message: report['console_errors'].append(message.text) if message.type == 'error' else None)
                page.goto(origin + '/')
                page.wait_for_function('!!window.worldPreview && !!window.gameplay')
                page.evaluate('''async seed=>{
                  window.testSeed=structuredClone(seed);window.syntheticPosts=[];
                  worldPreview.live.post=async(path,body)=>{syntheticPosts.push({path,body:structuredClone(body),synthetic:true});if(path==='/api/attack'&&window.attackSynthetic){if(body.actor===3){const e=structuredClone(gameplay.world.entities[body.target]);e.hp--;await emitSynthetic({type:'entity',entity:e})}return {status:'pending'}}if(path!=='/api/move')throw Error('Unexpected synthetic command '+path);return {status:'pending'}};
                  window.emitSynthetic=patch=>worldPreview.live.event({id:worldPreview.live.lastId+1,epoch:worldPreview.live.epoch,...patch});
                  window.syncSynthetic=async state=>{await worldPreview.live.sync(structuredClone(state||testSeed),worldPreview.live.generation);worldPreview.setPaused(true)};
                  window.rosterSynthetic=(pets,added=[],removed=[])=>emitSynthetic({type:'owner_pets',revision:worldPreview.live.ownerRevision+1,pets,actors_added:added,actors_removed:removed,pending_cancelled_slots:removed.map(a=>a.slot)});
                  window.motionSynthetic=(slot,generation,target,revision=1)=>({...testSeed.latest[1],slot,generation,target,budget:5,motion_revision:revision,received_ms:worldPreview.live.bridgeNow(),deadline:worldPreview.live.serverNow()+1000});
                  window.nearSynthetic=()=>{const p=worldPreview.sim.player.cell;for(let d=2;d<9;d++)for(const [x,y] of [[p.x+d,p.y],[p.x,p.y+d],[p.x-d,p.y]]){const r=worldPreview.sim.find(p,{x,y});if(r.status==='ok'&&r.path.length>2)return {x,y}}throw Error('No local walkable target')};
                  const badge=document.createElement('div');badge.id='offline-evidence';badge.textContent='T140 OFFLINE / SYNTHETIC · 合成宠物生命周期 · 无游戏服务器 / 无真实API';badge.style='position:fixed;top:0;left:0;right:0;z-index:999999;background:#831f0b;color:#fff;padding:14px;font:bold 20px sans-serif;text-align:center';document.body.append(badge);
                  await syncSynthetic();
                }''', seed)

                def step(message):
                    report['steps'].append(message)

                def shot(name, detail=False):
                    page.locator('#pet-detail' if detail else '#world').scroll_into_view_if_needed()
                    # Chrome can capture a compositor frame before a fixed
                    # overlay catches up with programmatic scrolling.
                    page.evaluate('''async()=>{const badge=document.getElementById('offline-evidence');badge.style.transform='translateZ(0)';await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))}''')
                    assert page.locator('#offline-evidence').bounding_box()['y'] == 0
                    page.screenshot(path=str(out / name))
                    report['screenshots'].append(name)

                assert page.evaluate('worldPreview.live.slots.join()==="0,3" && worldPreview.sim.pets.length===1 && worldPreview.sim.pet.serverSlot===3 && gameplay.petActor(1)===null && gameplay.petActor(2)===null')
                shot('01-sparse-slot3-offline-synthetic.png')
                step('Initial actual sync hydrates only player slot 0 and pet motion slot 3; absent slots 1/2 do not alias array index 0.')

                page.locator('#pet-pocket-grid button[data-slot="0"]').click()
                assert 'SYNTHETIC 1:0' in page.locator('#pet-detail').inner_text()
                page.locator('#pet-pocket-grid button[data-slot="1"]').click()
                assert 'SYNTHETIC 1:1' in page.locator('#pet-detail').inner_text()
                shot('02-detail-switch-offline-synthetic.png', True)
                page.evaluate('''()=>{const pets=structuredClone(worldPreview.live.ownerPets);delete pets['1:1'];return rosterSynthetic(pets)}''')
                assert page.evaluate('gameplay.selectedPet===null')
                assert page.locator('#pet-detail').inner_text() == '点击口袋中的核心查看。'
                step('Real DOM pocket buttons switch detail from slot 0 to 1; removal closes obsolete detail immediately.')

                page.evaluate('''async()=>{const a=worldPreview.sim.pet,t=nearSynthetic();await emitSynthetic({type:'update',...motionSynthetic(3,a.generation,[t.x,t.y])});window.originalPet=a;window.originalMotion=worldPreview.live.motion.get(3);window.pathBefore=JSON.stringify(a);const pets=structuredClone(worldPreview.live.ownerPets);pets['0:2'].hp=71;pets['0:2'].stats[10]=71;pets['0:2'].projection_revision++;pets['0:2'].provenance='stats';pets['0:2'].stats_current=true;gameplay.selectedPet='0:2';gameplay.petDetail();await rosterSynthetic(pets)}''')
                assert page.evaluate('worldPreview.sim.pet===originalPet && JSON.stringify(originalPet)===pathBefore && worldPreview.live.motion.get(3)===originalMotion && originalPet.route.length>0 && gameplay.selectedPet==="0:2"')
                assert 'HP 71/' in page.locator('#pet-detail').inner_text()
                shot('03-stats-preserve-route-offline-synthetic.png', True)
                step('Synthetic BC stats update changes visible HP while preserving exact actor identity, route, segment, budget and transport motion object.')

                page.evaluate('''async()=>{const key=`2:${gameplay.world.player.entity_id}`;gameplay.fighting.add(2);gameplay.attacks.set(key,performance.now());gameplay.hits=[{source:key,target:'4:27',time:performance.now()},{source:'3:'+gameplay.world.player.entity_id,target:'4:27',time:performance.now()}];worldPreview.live.pending=new Set([0,3]);window.acksBefore=worldPreview.live.received.length;const pets=structuredClone(worldPreview.live.ownerPets);delete pets['0:2'];await rosterSynthetic(pets,[],[{slot:3,generation:originalPet.generation}])}''')
                assert page.evaluate('worldPreview.sim.pets.length===0 && !worldPreview.sim.pet && !worldPreview.live.motion.has(3) && gameplay.selectedPet===null && !gameplay.fighting.has(2) && gameplay.attacks.size===0 && gameplay.hits.every(h=>h.source!==`2:${gameplay.world.player.entity_id}`) && !worldPreview.live.pending.has(3) && worldPreview.live.pending.has(0) && worldPreview.live.received.length===acksBefore')
                assert page.locator('#pet-detail').inner_text() == '点击口袋中的核心查看。'
                shot('04-remove-clear-offline-synthetic.png', True)
                step('Synthetic 53 removes actor immediately, closes active detail, clears pet fighting/attack/hit state and slot 3 pending without manufacturing ACK; player pending survives.')

                page.evaluate('''async()=>{const pets=structuredClone(worldPreview.live.ownerPets),row=structuredClone(testSeed.world.pets['0:2']);row.generation=21;row.provenance='conversion';row.stats_current=false;pets['0:2']=row;await rosterSynthetic(pets,[{...motionSynthetic(3,21,testSeed.latest[0].cell,0),deadline:null,position_valid:false,position_source:'owner_projection'}]);window.newPet=worldPreview.sim.pet;window.newBefore=JSON.stringify(newPet);window.transportBefore=JSON.stringify([...worldPreview.live.motion]);window.receivedBefore=worldPreview.live.received.length;await emitSynthetic({type:'update',...motionSynthetic(3,originalPet.generation,[1,1],99)});await emitSynthetic({type:'update',...motionSynthetic(1,99,[1,1],99)})}''')
                assert page.evaluate('newPet!==originalPet && newPet.serverSlot===3 && newPet.generation===21 && JSON.stringify(newPet)===newBefore && JSON.stringify([...worldPreview.live.motion])===transportBefore && worldPreview.live.received.length===receivedBefore && JSON.stringify(newPet.pos)===JSON.stringify(worldPreview.sim.player.pos) && newPet.deadline===null')
                step('Synthetic 8F reuses slot 3 with generation 21 and new actor; late old-generation and empty-slot updates have zero motion/ACK effect; owner projection seed has null deadline.')

                page.evaluate('''async()=>{const t=nearSynthetic();await emitSynthetic({type:'update',...motionSynthetic(3,21,[t.x,t.y],1)});window.positionBefore=JSON.stringify(newPet.pos);worldPreview.advance(100)}''')
                assert page.evaluate('newPet.motionRevision===1 && JSON.stringify(newPet.pos)!==positionBefore && worldPreview.live.received.length===receivedBefore+1')
                shot('05-reused-current-generation-moves-offline-synthetic.png')
                step('Current generation revision 1 reaches real sim.applyUpdate; deterministic real simulation advance changes visible pet position.')

                page.evaluate('''async()=>{await syncSynthetic();window.commandTarget=nearSynthetic();window.commandResult=worldPreview.command(commandTarget)}''')
                page.wait_for_function('syntheticPosts.length===1')
                command = page.evaluate('syntheticPosts[0]')
                assert command['path'] == '/api/move'
                assert [a['slot'] for a in command['body']['actors']] == [0, 3]
                assert [a['generation'] for a in command['body']['actors']] == [0, seed['world']['pets']['0:2']['generation']]
                assert 'targets' not in command['body']
                report['sparse_movement_body'] = command['body']
                page.evaluate('''async()=>{const state=structuredClone(testSeed);state.world.pets['0:2'].variant=1;await syncSynthetic(state);worldPreview.command(nearSynthetic())}''')
                page.wait_for_function('syntheticPosts.length===2')
                command = page.evaluate('syntheticPosts[1]')
                assert [a['slot'] for a in command['body']['actors']] == [0]
                assert page.evaluate('!worldPreview.live.pending.has(3)')
                report['variant1_movement_body'] = command['body']
                step('Actual worldPreview.command generates explicit actors [0,3], using real slot and generation; variant 1 generates only player [0], with no slot 3 pending or positional targets API.')

                page.locator('#pet-pocket-grid button[data-slot="0"]').click()
                page.evaluate('''async()=>{window.preRefreshSim=worldPreview.sim;const state=structuredClone(testSeed);state.epoch++;state.world.pet_roster_revision=9;state.world.pets['0:2'].generation=31;state.latest[1].generation=31;await syncSynthetic(state)}''')
                assert page.evaluate('worldPreview.sim!==preRefreshSim && worldPreview.live.epoch===141 && worldPreview.live.ownerRevision===9 && worldPreview.sim.pet.serverSlot===3 && worldPreview.sim.pet.generation===31 && gameplay.selectedPet===null && worldPreview.live.pending.size===0 && gameplay.fighting.size===0')
                assert page.locator('#pet-detail').inner_text() == '点击口袋中的核心查看。'
                shot('06-snapshot-refresh-offline-synthetic.png')
                step('Fresh synthetic snapshot through actual LiveConnection.sync rebuilds root sim and DOM at epoch 141/revision 9/generation 31, clearing selections and pending.')

                page.evaluate('''async()=>{await emitSynthetic({type:'entity_state',key:`2:${gameplay.world.player.entity_id}`,status:1});const pets=structuredClone(worldPreview.live.ownerPets);pets['0:2'].status=1;pets['0:2'].hp=0;pets['0:2'].stats[10]=0;await rosterSynthetic(pets);pets['1:0'].hp--;pets['1:0'].stats[10]=pets['1:0'].hp;await rosterSynthetic(pets)}''')
                assert page.evaluate("gameplay.world.pets['0:2'].status===1 && gameplay.world.pets['0:2'].hp===0 && worldPreview.live.ownerPets['0:2'].status===1")
                shot('07-death-persists-offline-synthetic.png')
                step('Synthetic 6E death followed by authoritative owner roster containing status=1/hp=0, then another pet stats change, keeps the dead pet dead. This tests correct backend projection consumption, not backend 6E parsing.')

                page.evaluate('''async()=>{await syncSynthetic();window.attackSynthetic=true;await emitSynthetic({type:'entity',entity:{key:'4:27',kind:4,id:27,resource:419,budget:5,status:0,hp:100,max_hp:100,cell:[...testSeed.latest[0].cell],target:[...testSeed.latest[0].cell],level:1,direction:0}})}''')
                page.locator('#monster-list').select_option('4:27')
                page.locator('#pets-attack').check()
                page.locator('#battle-attack').click()
                page.wait_for_function('syntheticPosts.filter(p=>p.path==="/api/attack").length===2')
                attacks = page.evaluate('syntheticPosts.filter(p=>p.path==="/api/attack")')
                assert [p['body']['actor'] for p in attacks] == [3, 2]
                assert attacks[1]['body']['generation'] == seed['world']['pets']['0:2']['generation']
                assert page.evaluate("gameplay.world.entities['4:27'].hp===99")
                page.wait_for_function('!gameplay.busy')
                assert '普通攻击已请求' in page.locator('#battle-status').inner_text()
                shot('08-attack-normal-target-update-offline-synthetic.png')
                step('Real DOM attack with pets enabled survives same target entity replacement/HP update during awaited player post; records player actor 3 then sparse pet active slot 2 with correct generation.')
                report['synthetic_posts'] = page.evaluate('syntheticPosts')
                assert not report['pageerrors'], report['pageerrors']
                assert not report['console_errors'], report['console_errors']
                assert not report['blocked_requests'], report['blocked_requests']
                assert not report['api_network_attempts'] and not report['websocket_attempts']
                report['source_sha256_end'] = hashes()
                report['commit_end'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
                assert report['source_sha256_start'] == report['source_sha256_end'], 'Sources changed during run'
                assert report['commit_start'] == report['commit_end'], 'HEAD changed during run'
                report.update(status='passed', real_api_requests=0, real_websockets=0)
            finally:
                if report['status'] != 'passed':
                    try:
                        page.screenshot(path=str(out / 'failure-offline-synthetic.png'))
                        report['screenshots'].append('failure-offline-synthetic.png')
                    except Exception:
                        pass
                browser.close()
                report['cleanup']['browser_closed'] = True
    except BaseException as error:
        report.update(status='failed', error=str(error), traceback=traceback.format_exc())
        raise
    finally:
        if server:
            server.shutdown()
            server.server_close()
            report['cleanup']['server_closed'] = True
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        report.setdefault('source_sha256_end', hashes())
        report['source_hashes_stable'] = report['source_sha256_start'] == report['source_sha256_end']
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({key: report.get(key) for key in ('status', 'real_api_requests', 'error', 'source_hashes_stable', 'cleanup')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
