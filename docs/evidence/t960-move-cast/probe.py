#!/usr/bin/env python3
"""Offline only. Reads exact source files; no service, browser, credentials or DB."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess

ROOT = Path('/Users/jun/Repos/lrmm-web')
OUT = Path(__file__).resolve().parent
ASM = Path('/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm')
checks = []
def check(name, value, **details):
    assert value, (name, details)
    checks.append(dict(name=name, passed=True, **details))

spec=importlib.util.spec_from_file_location('movement_guard',ROOT/'gateway/movement_guard.py')
guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
flags=bytes(256*256)
near=lambda c,t,m:guard.reported_near(dict(cell=c,target=t),m,8,flags,256,256)
check('bounded_remaining_motion_can_be_in_range_without_arrival',near([100,100],[104,100],[106,100]))
check('far_start_near_target_still_rejected',not near([80,100],[104,100],[106,100]))
check('two_near_endpoints_are_not_enough',not near([92,100],[108,100],[100,100]))
check('stationary_in_range_unchanged',near([100,100],[100,100],[108,100]))
check('stationary_out_of_range_rejected',not near([100,100],[100,100],[109,100]))
def score(p,t):
    dx,dy=abs(p[0]-t[0]),abs(p[1]-t[1]);d=max(dx,dy)
    return d+dx+dy if d>1 else d
# All lower-score cells, not merely the nominal native/A* path: dynamic
# blocking may select any remaining lower-score candidate, or stop.
enumerated=0
for dx in range(-12,13):
    for dy in range(-12,13):
        if max(abs(dx),abs(dy))<=1:continue
        start=(dx,dy);s=score(start,(0,0));bound=s//2
        for x in range(-bound,bound+1):
            for y in range(-bound,bound+1):
                if score((x,y),(0,0))<=s:
                    assert max(abs(x),abs(y))<=bound
                    enumerated+=1
check('long_segment_score_sublevel_chebyshev_bound',True,enumerated_cells=enumerated)
# A reachable declining-score alternative can leave the endpoint rectangle.
check('endpoint_rectangle_is_not_a_native_invariant',score((1,1),(4,0))<score((0,0),(4,0)))
js=r'''const N=require(process.argv[1]);
const nav=new N.Navigation(256,256,new Uint8Array(65536));
const sim=new N.Simulation(nav,{x:100,y:100},{x:100,y:100},{petCount:0});
sim.player.serverSlot=0;sim.player.generation=0;
const plan=N.planPartyMove(nav,sim.player,[],{x:104,y:100});
const wire={cell:[100,100],target:[104,100],budget:5,deadline:123};
sim.applyUpdate({slot:0,cell:{x:100,y:100},target:{x:104,y:100},budget:5,deadline:123,at:0});
sim.tick(5000);
process.stdout.write(JSON.stringify({progress:N.partyMoveProgress(plan,[sim.player]),local:sim.player.cell,wire}));'''
simulation=json.loads(subprocess.check_output(['node','-e',js,str(ROOT/'web/navigation.js')],text=True))
check('production_local_reached_does_not_rewrite_wire',simulation['progress']=='reached' and simulation['wire']['cell']!=simulation['wire']['target'],simulation=simulation)
asm=ASM.read_text()
headers=list(re.finditer(r'^([0-9a-f]{8}) <([^\n]+)>:',asm,re.M))
wanted={'080a1f60','080a2120','080a2450','080a27d0','0808a730','080a37a0','080b39a0','080dfee0','0807bb70','0807a460'}
excerpts={m[1]:dict(symbol=m[2],assembly=asm[m.start():headers[i+1].start() if i+1<len(headers) else len(asm)]) for i,m in enumerate(headers) if m[1] in wanted}
check('original_asm_matches_T039_pin',hashlib.sha256(ASM.read_bytes()).hexdigest()=='dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea')
check('move_sets_actual_moving_flag', 'mov\tbyte ptr [ebx + 0x1aed4], 0x1' in excerpts['080a1f60']['assembly'])
for address in ['080a37a0','080b39a0','080dfee0','0807bb70']:
    text=excerpts[address]['assembly']
    check('no_direct_movement_gate_or_stop_'+address,'0x1aed4' not in text and '<XHERO::Stop()>' not in text)
check('skill_precondition_other_flag_not_moving_flag','0x1aed7' in excerpts['080a37a0']['assembly'])
files=['docs/CURRENT.md','docs/CONTRACTS.md','docs/tasks/T039-pickup-motion-review.md','docs/tasks/T941-owner-weaken-live-flow.md','docs/tasks/T948-weaken-current-approach.md','docs/research/t941-movement-interruption.md','docs/evidence/original-comparison.json','gateway/monster_stun_session.py','gateway/movement_guard.py','gateway/owner_move_plan.py','gateway/map_collision.py','gateway/standalone.py','web/navigation.js','web/world-player.js','web/live-connection.js','web/monster-stun-ui.js','tests/browser/test_fireball_live.py','tests/browser/test_owner_weaken_live.py','tests/browser/test_return_scroll_live.py']
sources=[dict(path=str(ROOT/f),sha256=hashlib.sha256((ROOT/f).read_bytes()).hexdigest()) for f in files]
exe=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe')
sources.append(dict(path=str(exe),sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),scope='hash only; client behavior uses existing original-comparison evidence and production stepper'))
source=dict(schema=1,base_commit='852526b0',scope='read-only finite offline audit',sources=sources,original_server=dict(path=str(ASM),sha256=hashlib.sha256(ASM.read_bytes()).hexdigest(),excerpts=excerpts),limitations=['No strict server arrival inferred','No live service or browser run','Negative instruction checks are bounded static evidence, not execution proof'])
(OUT/'source.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
(OUT/'checks.json').write_text(json.dumps(dict(status='passed_offline',checks=checks),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status='passed_offline',checks=len(checks),enumerated_cells=enumerated),ensure_ascii=False))
