"""T799/T810 root-only bounded ordinary map flow (default113; --map114, --map006, --map014 or explicit one-way --map023).

Import / --digest are offline. Only --execute launches Chrome. No historical
asset preimage, game configuration, SQL, process control or synthetic events.
"""
import argparse
import base64
from copy import deepcopy
import hashlib
import json
import subprocess
import sys
import time
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, stable_assets, source_hashes
from test_pet_heal_live import complete, writes
from test_fireball_live import differences

EXTRA = (__file__, 'tests/browser/test_pet_heal_live.py', 'tests/browser/test_fireball_live.py',
         'docs/research/t791-next-map-frontier.md', 'docs/evidence/t795-map113-source.json',
         'tools/map-registered-regions.json', 'assets-manifest.json',
         'web/maps/111/world-data.js', 'web/maps/111/world.json',
         'web/maps/112/world-data.js', 'web/maps/112/world.json',
         'web/maps/113/world-data.js', 'web/maps/113/world.json',
         'web/maps/113/world-validation.json', 'web/maps/113/ground-atlas.png',
         'web/maps/113/objects-atlas.png')
POSTS = {'/api/login', '/api/characters/select', '/api/move', '/api/resync', '/api/logout'}
MAX_MOVES, MAX_SECONDS = 80, 900
GATES = {'112': (101, (20, 24, 174, 182), '111', (199, 207, 114, 129)),
         '111': (151, (159, 173, 21, 25), '113', (117, 129, 224, 229)),
         '113': (151, (117, 130, 230, 234), '111', (160, 173, 26, 30))}

# Same driver and verifier; mode changes only the reviewed route/data/budgets.
GATES114 = {'111': GATES['111'],
            '113': (152, (226, 229, 57, 65), '114', (29, 33, 196, 204)),
            '114': (101, (25, 28, 198, 206), '113', (216, 225, 58, 65))}
EXTRA114 = EXTRA + ('docs/evidence/t803-map114-source.json',
                    'web/maps/114/world-data.js', 'web/maps/114/world.json',
                    'web/maps/114/world-validation.json', 'web/maps/114/ground-atlas.png',
                    'web/maps/114/objects-atlas.png')
GATES006 = {'003': (102, (69,78,27,30), '006', (50,62,215,219)),
            '006': (103, (48,63,220,226), '003', (70,77,33,36))}
EXTRA006 = (__file__, 'tests/browser/test_pet_heal_live.py', 'tests/browser/test_fireball_live.py',
            'docs/research/t924-next-playable-map.md', 'docs/evidence/t924-map006-config/root-review.json',
            'tools/map-registered-regions.json', 'assets-manifest.json',
            'web/maps/003/world-data.js', 'web/maps/003/world.json',
            'web/maps/006/world-data.js', 'web/maps/006/world.json',
            'web/maps/006/world-validation.json', 'web/maps/006/ground-atlas.png',
            'web/maps/006/objects-atlas.png')

# T924 original003/006/023 bounds plus T942 preferred014 gate pair only.
GATES014 = {'003': GATES006['003'],
            '006': (101, (230,234,182,193), '023', (28,35,168,177)),
            '023': (102, (160,167,28,35), '014', (149,154,217,225)),
            '014': (103, (147,155,226,231), '023', (160,167,37,42))}
EXTRA014 = (__file__, 'tests/browser/test_pet_heal_live.py', 'tests/browser/test_fireball_live.py',
            'docs/research/t924-next-playable-map.md', 'docs/evidence/t924-map-frontier/source.json',
            'docs/evidence/t924-map006-config/root-review.json',
            'docs/research/t942-map014.md', 'docs/evidence/t942-map014-source.json',
            'docs/evidence/t942-root/t942-map014-configuration-01.json',
            'tools/map-registered-regions.json', 'assets-manifest.json') + tuple(
                f'web/maps/{map_id}/{name}' for map_id in ('003','006','023','014')
                for name in ('world-data.js','world.json','world-validation.json',
                             'ground-atlas.png','objects-atlas.png'))

# T1663 reuses only the two original approach gates;023 has no onward edge.
GATES023 = {'003': GATES014['003'], '006': GATES014['006'], '023': None}
EXTRA023 = (__file__, 'tests/browser/test_pet_heal_live.py', 'tests/browser/test_fireball_live.py',
            'docs/research/t924-next-playable-map.md', 'docs/evidence/t924-map-frontier/source.json',
            'docs/evidence/t924-map006-config/root-review.json',
            'docs/evidence/t942-root/t942-map014-configuration-01.json',
            'tools/map-registered-regions.json', 'assets-manifest.json') + tuple(
                f'web/maps/{map_id}/{name}' for map_id in ('003','006','023')
                for name in ('world-data.js','world.json','world-validation.json',
                             'ground-atlas.png','objects-atlas.png'))

MODES = {
    '023': dict(gates=GATES023, starts=('003','006','023'), target='023', returned='023',
                character=(2,'1707120702'), no_active_pets=True, one_way=True,
                approach=(('003',48),('006',40)), interior=(),
                max_moves=140, max_seconds=1800, extra=EXTRA023,
                output_prefix='t1663-map023-actual', route='003->006->023'),
    '014': dict(gates=GATES014, starts=('003','006','023'), target='014', returned='023',
                character=(2,'1707120702'),no_active_pets=True,
                approach=(('003',48),('006',40),('023',36)),
                interior=((0,-6),(-4,-6),(4,-6),(0,-4)),
                max_moves=140,max_seconds=1800,extra=EXTRA014,
                output_prefix='t944-map014-actual',route='003->006->023->014->023'),
    '006': dict(gates=GATES006, starts=('003',), target='006', returned='003',
                character=(2,'1707120702'),approach=(('003',48),),interior=((0,-6),(-4,-6),(4,-6),(0,-4)),
                max_moves=64,max_seconds=900,extra=EXTRA006,
                output_prefix='t927-map006-actual',route='003->006->003'),
    '113': dict(gates=GATES, starts=('112', '111'), target='113', returned='111',
                approach=(('112', 24), ('111', 40)), interior=((0,-6),(-4,-6),(4,-6),(0,-4)),
                max_moves=MAX_MOVES, max_seconds=MAX_SECONDS, extra=EXTRA,
                output_prefix='t799-map113-actual', route='112->111->113->111'),
    '114': dict(gates=GATES114, starts=('111', '113'), target='114', returned='113',
                approach=(('111', 40), ('113', 64)), interior=((6,0),(6,-4),(6,4),(4,0)),
                max_moves=120, max_seconds=1500, extra=EXTRA114,
                output_prefix='t810-map114-actual', route='111->113->114->113'),
}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                   allow_nan=False).encode()).hexdigest()


def assets(world):
    # Same shared complete projection as T784, without importing its item tests.
    value = stable_assets(world)
    value['player']['stats'] = deepcopy(world['player']['stats'])
    value['initial_44'] = deepcopy(world['initial_sections']['0x44'])
    value['synthesis_techniques'] = deepcopy(world['synthesis_techniques'])
    return value


def protected(value):
    """Only time/vital fields are separated for explicit below-bound review."""
    v = deepcopy(value); v.pop('map')
    v['player'].pop('hp', None); v['player'].pop('mp', None)
    v['player']['stats'][10:12] = [None, None]
    for group in ('pocket', 'equipment'):
        for row in v['inventory'][group].values(): row['duration'] = None
    for row in v['pets'].values():
        row['stats'][10:12] = [None, None]
        row['equipment_durations'] = [None] * len(row['equipment_durations'])
    return v


def box(cell, bounds):
    return len(cell) == 2 and bounds[0] <= cell[0] <= bounds[1] and bounds[2] <= cell[1] <= bounds[3]


def party_motion(s):
    """Owner proof is explicit; native pet76 uses its current slot generation.

    Standalone.authoritative_update only adds position_valid to slot0. Fresh
    pet entry has that flag, but replacing it with a decoded76 need not retain
    it. An explicit invalid/resync flag still fails for every participant.
    """
    active = {}
    for key, pet in s['world']['pets'].items():
        if pet['storage'] != 0:continue
        slot, generation = pet['slot'], pet.get('generation')
        require(type(slot) is int and 0 <= slot <= 2 and key == f'0:{slot}'
                and type(generation) is int and generation > 0, 'Invalid active pet identity')
        active[slot+1] = generation
    rows = s['latest']; slots = [m.get('slot') for m in rows]
    require(all(type(slot) is int for slot in slots) and len(slots) == len(set(slots))
            and set(slots) == {0, *active}, 'Current complete party motions required')
    for m in rows:
        slot = m['slot']
        require(m.get('position_valid', True) is True and not m.get('position_requires_resync'),
                'Explicit invalid party motion')
        if slot == 0:
            require(m.get('position_valid') is True and type(m.get('generation')) is int
                    and m['generation'] >= 0, 'Authoritative owner position required')
        else:
            require(type(m.get('generation')) is int and m['generation'] == active[slot]
                    and type(m.get('motion_revision')) is int and m['motion_revision'] >= 0,
                    'Current pet motion generation required')
        require(all(type(m.get(k)) is list and len(m[k]) == 2
                    and all(type(v) is int and 0 <= v <= 255 for v in m[k])
                    for k in ('cell', 'target'))
                and type(m.get('budget')) is int and 0 <= m['budget'] <= (31 if slot else 32)
                and type(m.get('deadline')) is int and 0 <= m['deadline'] <= 0xffffffff
                and type(m.get('received_ms')) in (int,float) and m['received_ms'] >= 0,
                'Complete native party motion fields required')


def current(s, gates=GATES, character='arlen1707'):
    require(complete(s) and s['connected'] and s['pending'] is None, 'Fresh ready owner required')
    w = s['world']; c = w['map_collision']
    require(w['map'] in gates and w['player']['name'] == character and w['player']['type'] == 0
            and w['player']['hp'] > 0 and w['player'].get('status') != 1, 'Unexpected owner/map/death')
    require(w.get('synthesis_techniques_complete') is True and isinstance(w['initial_sections'].get('0x44'), dict), 'Full44/techniques required')
    require(not w['combat']['target'] and not w['pickup_pending'], 'Combat or pickup stops navigation')
    for key in ('inventory_operation', 'skill_operation', 'pet_operation', 'shop_operation'):
        require(not w.get(key) or w[key].get('status') in ('confirmed', 'rejected'), 'Unresolved/unknown asset operation')
    require(c['status'] == 'active' and c['epoch'] == s['epoch'] and c['map'] == w['map']
            and c['width'] == c['height'] == 256
            and len(base64.b64decode(c['metadata_b64'], validate=True)) == 131072, 'Current original collision required')
    party_motion(s)
    return s


# T726/T733 normal planMove/command adapter, with a private planning-only gate
# mask. The product nav/simulation are never mutated. Both simulated-reference
# and last-authoritative native routes are checked for EVERY commanded actor.
PLAN = r'''v=>{
 const w=worldPreview,l=w.live,members=[w.sim.player,...w.sim.pets];
 if(!l.ready||l.pending.size||l.epoch!==v.state.epoch||members.some(a=>a.action||a.route.length||a.segment))throw Error('Party not idle');
 const c=v.state.world.map_collision,bytes=Uint8Array.from(atob(c.metadata_b64),x=>x.charCodeAt(0)),meta=new DataView(bytes.buffer);
 const monsters=Object.values(v.state.world.entities).filter(e=>e.kind===4&&e.status!==1);
 const inBox=(p,b)=>b&&p.x>=b[0]&&p.x<=b[1]&&p.y>=b[2]&&p.y<=b[3];
 const allowed=p=>p.x>=0&&p.x<256&&p.y>=0&&p.y<256&&
   (meta.getUint16(2*(p.x*256+p.y),true)<100||v.gate!==null&&meta.getUint16(2*(p.x*256+p.y),true)===v.gate&&inBox(p,v.bounds));
 const safe=new WorldNavigation.Navigation(256,256,w.nav.flags.slice());
 for(let x=0;x<256;x++)for(let y=0;y<256;y++)if(!allowed({x,y}))safe.flags[x*256+y]|=7;
 const from=w.sim.player.cell,goals=[];
 if(v.goal)goals.push({x:v.goal[0],y:v.goal[1]});
 else for(let x=v.bounds[0];x<=v.bounds[1];x++)for(let y=v.bounds[2];y<=v.bounds[3];y++)goals.push({x,y});
 const routes=goals.filter(p=>allowed(p)&&safe.walkable(p)&&(v.goal||meta.getUint16(2*(p.x*256+p.y),true)===v.gate)).map(p=>safe.find(from,p)).filter(r=>r.status==='ok'&&r.path.length>1);
 routes.sort((a,b)=>a.path.length-b.path.length);
 if(!routes.length)throw Error('No safe goal route');
 const options={route:'astar',maxSteps:8,maxNativeSteps:9};
 const checked=goal=>{
   const plan=w.planMove(goal,options);if(plan.status!=='ok'||plan.path.length<2)return null;
   const paths=[];let ok=true;
   for(const actor of plan.actors){
     const a=members.find(m=>m.serverSlot===actor.slot),m=v.state.latest.find(m=>m.slot===actor.slot),to={x:actor.target[0],y:actor.target[1]};
     if(!a||!m||a.generation!==actor.generation||m.generation!==actor.generation){ok=false;break;}
     const local=w.nav.findNative(a.cell,to,actor.slot?1:0),reported=w.nav.findNative({x:m.cell[0],y:m.cell[1]},to,actor.slot?1:0);
     if(local.status!=='ok'||reported.status!=='ok'||local.path.length>17||reported.path.length>49||!local.path.every(allowed)||!reported.path.every(allowed)){ok=false;break;}
     paths.push({slot:actor.slot,local:local.path,reported:reported.path});
   }
   return ok?{goal,options,paths,stream:l.generation,body:{epoch:l.epoch,actors:plan.actors},target:plan.target,start:[from.x,from.y]}:null;
 };
 for(const route of routes){for(let i=Math.min(8,route.path.length-1);i>0;i--){
   const plan=checked(route.path[i]);if(plan)return plan;
 }}
 // A reported75 retains the previous segment start. At a bend, all A* prefix
 // targets can stall from that exact start although an adjacent step is safe.
 // Try only eight neighbours, with the SAME native checks and strictly less
 // remaining cost to an already reviewed goal. Never rewrite reported cells.
 const cost=path=>path.slice(1).reduce((n,b,i)=>n+Math.hypot(b.x-path[i].x,b.y-path[i].y),0);
 const before=Math.min(...routes.map(r=>cost(r.path))),alternatives=[];
 for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++){
   if(!dx&&!dy)continue;
   const goal={x:from.x+dx,y:from.y+dy};if(!allowed(goal)||!safe.walkable(goal))continue;
   const plan=checked(goal);if(!plan||plan.target.x!==goal.x||plan.target.y!==goal.y)continue;
   let remaining=Infinity;
   for(const route of routes){const r=safe.find(goal,route.path[route.path.length-1]);if(r.status==='ok')remaining=Math.min(remaining,cost(r.path));}
   if(remaining<before-1e-6)alternatives.push({...plan,adjacent_progress:{before,remaining}});
 }
 alternatives.sort((a,b)=>a.adjacent_progress.remaining-b.adjacent_progress.remaining||a.goal.x-b.goal.x||a.goal.y-b.goal.y);
 if(alternatives.length)return alternatives[0];
 // Explicit single-owner planning bridge only after BOTH old candidate sets
 // failed. Never mutate sim/latest or dispatch the predicted second segment.
 if(v.allow_bounded_detour===true&&members.length===1&&w.sim.pets.length===0&&
    members[0].serverSlot===0&&v.state.latest.length===1&&v.state.latest[0].slot===0&&
    Object.values(v.state.world.pets).every(p=>p.storage===1)){
   const m=v.state.latest[0],same=(a,b)=>a.x===b.x&&a.y===b.y;
   const reported={x:m.target[0],y:m.target[1]},bridges=[];
   // A hypothetical normal75 start is the last proved target, not a replacement
   // of the actual reported cell. Require the local completed endpoint too.
   if(same(from,reported))for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++){
     if(!dx&&!dy)continue;
     const goal={x:from.x+dx,y:from.y+dy};
     if(!allowed(goal)||!safe.walkable(goal)||meta.getUint16(2*(goal.x*256+goal.y),true)>=100)continue;
     const first=checked(goal);
     if(!first||!same(first.target,goal)||first.body.actors.length!==1||
        first.body.actors[0].slot!==0||first.paths.length!==1||first.paths[0].local.length!==2)continue;
     const hypothetical={...members[0],cell:{...goal},history:[...members[0].history],action:null,route:[],segment:null};
     const nextRoutes=routes.map(r=>safe.find(goal,r.path[r.path.length-1])).filter(r=>r.status==='ok'&&r.path.length>1);
     nextRoutes.sort((a,b)=>a.path.length-b.path.length);
     let second=null;
     for(const route of nextRoutes){for(let i=Math.min(8,route.path.length-1);i>0;i--){
       const requested=route.path[i],plan=WorldNavigation.planPartyMove(w.nav,hypothetical,[],requested,options);
       if(plan.status!=='ok'||plan.path.length<2||plan.actors.length!==1||plan.actors[0].slot!==0||
          plan.actors[0].generation!==m.generation)continue;
       const to={x:plan.actors[0].target[0],y:plan.actors[0].target[1]};
       const local=w.nav.findNative(goal,to,0),nativeReported=w.nav.findNative(reported,to,0);
       if(local.status!=='ok'||nativeReported.status!=='ok'||local.path.length>17||nativeReported.path.length>49||
          !local.path.every(allowed)||!nativeReported.path.every(allowed))continue;
       let remaining=Infinity;
       for(const original of routes){const r=safe.find(to,original.path[original.path.length-1]);if(r.status==='ok')remaining=Math.min(remaining,cost(r.path));}
       if(remaining<before-1e-6){second={requested,target:to,local:local.path,reported:nativeReported.path,remaining};break;}
     }if(second)break;}
     if(second){
       const firstRemaining=Math.min(...nextRoutes.map(r=>cost(r.path)));
       bridges.push({...first,planning_only:{kind:'bounded_one_owner_detour',predicted_only:true,
         original_remaining:before,first_remaining:firstRemaining,assumed_next_reported_cell:reported,
         assumed_next_local_cell:goal,second,second_dispatched:false}});
     }
   }
   bridges.sort((a,b)=>a.planning_only.first_remaining-b.planning_only.first_remaining||
     a.planning_only.second.remaining-b.planning_only.second.remaining||a.goal.x-b.goal.x||a.goal.y-b.goal.y);
   if(bridges.length)return bridges[0];
 }
 throw Error('No bounded safe normal party segment');
}'''


class Flow:
    def __init__(self, session, raw, mode='113', *, asset_check=None):
        self.x, self.raw = session, raw
        self.mode = MODES[mode]
        self._bounded_detour_mode = mode == '023'
        self._detour_maps = set()
        self.asset_check = asset_check
        self.started = time.monotonic(); self.moves = 0; self.reference = None
        self.previous_hp = None

    def check(self, s):
        require(time.monotonic() - self.started <= self.mode['max_seconds'], 'Total time budget exhausted')
        current(s, self.mode['gates'], self.mode.get('character',(0,'arlen1707'))[1])
        if self.mode.get('no_active_pets'):
            require(all(p['storage'] != 0 for p in s['world']['pets'].values()),
                    'This route requires no active pets')
            hp = s['world']['player']['stats'][10]
            require(self.previous_hp is None or hp >= self.previous_hp,
                    'Owner HP decreased since last check; stop for root review')
        if self.reference is not None:
            now = assets(s['world']); before = self.reference
            require(protected(now) == protected(before), 'Protected assets changed; stop for root review')
            for group in ('pocket', 'equipment'):
                for slot, row in now['inventory'][group].items():
                    require(0 <= row['duration'] <= before['inventory'][group][slot]['duration'], 'Unexpected inventory duration increase')
            for key, row in now['pets'].items():
                old = before['pets'][key]
                require(all(0 <= a <= b for a,b in zip(row['equipment_durations'],old['equipment_durations'])), 'Pet duration increase')
                require(all(old['stats'][i] <= row['stats'][i] <= row['stats'][i+2] for i in (10,11)), 'Pet vitals decreased; stop for root review')
            require(all(before['player']['stats'][i] <= now['player']['stats'][i] <= now['player']['stats'][i+2] for i in (10,11)), 'Owner vitals decreased')
        require(set(writes(s)) <= {'zone:send:100','zone:send:105','zone:send:114'}, 'Unexpected game write')
        if self.mode.get('one_way'):
            require(set(s['world']['pets']) == {f'1:{i}' for i in range(6)}
                    and all(p['storage'] == 1 and p['slot'] == i
                            for i in range(6) for p in [s['world']['pets'][f'1:{i}']]),
                    'One-way023 requires exact six pocket pets')
            require(callable(self.asset_check), 'One-way023 requires root complete asset_check callback')
            proof = self.asset_check(deepcopy(s))
            require(type(proof) is dict and proof.get('full_assets_verified') is True
                    and type(proof.get('epoch')) is int and proof['epoch'] == s['epoch'],
                    'Current complete root asset proof required')
        if self.mode.get('no_active_pets'):
            self.previous_hp = s['world']['player']['stats'][10]
        return s

    def idle(self):
        self.x.page.wait_for_function('''()=>{const w=window.worldPreview;return w?.live.ready&&!w.live.pending.size&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length&&!a.segment)}''', timeout=20000)
        return self.check(self.x.state())

    def walk(self, *, gate=False, goal=None, limit=32):
        x, p = self.x, self.x.page
        initial = self.idle(); epoch = initial['epoch']; map_id = initial['world']['map']
        require(self.mode['gates'][map_id] is not None, 'Terminal map has no permitted onward movement')
        attr, bounds, destination, arrival = self.mode['gates'][map_id]
        seen = set()
        for _ in range(limit):
            s = self.idle()
            require(s['epoch'] == epoch and s['world']['map'] == map_id, 'Unexpected route entry')
            if goal is not None and p.evaluate('g=>worldPreview.sim.player.cell.x===g[0]&&worldPreview.sim.player.cell.y===g[1]',goal):return s
            require(self.moves < self.mode['max_moves'], 'Movement budget exhausted')
            preview = p.evaluate('v=>{try{return {plan:('+PLAN+')(v)}}catch(e){return {error:String(e.message)}}}', dict(state=s,gate=attr if gate else None,bounds=bounds if gate else None,goal=goal,allow_bounded_detour=self._bounded_detour_mode and map_id not in self._detour_maps))
            require('plan' in preview, 'Navigation preview refused: '+str(preview.get('error','unknown'))[:100])
            plan = preview['plan']
            signature = (tuple(plan['start']), plan['target']['x'], plan['target']['y'])
            require(signature not in seen, 'Repeated segment; no speculative resend'); seen.add(signature)
            if 'planning_only' in plan:
                require(self._bounded_detour_mode and self.mode.get('one_way') is True
                        and map_id not in self._detour_maps and len(plan['body']['actors']) == 1
                        and plan['body']['actors'][0]['slot'] == 0,
                        'One explicit owner detour per map in023 one-way mode only')
                # Consume before dispatch; uncertain/failed writes never retry.
                self._detour_maps.add(map_id)
                x.report.setdefault('bounded_detour_plans', []).append(dict(epoch=epoch,map=map_id,plan=deepcopy(plan)))
                x.save()
            offset = self.raw.stat().st_size
            reply = x.write('/api/move', plan['body'], lambda:p.evaluate('p=>worldPreview.command(p.goal,p.options)',plan))
            self.moves += 1
            p.wait_for_function('e=>worldPreview.live.epoch!==e||!["pending","moving"].includes(worldPreview.moveProgress())',arg=epoch,timeout=20000)
            after = x.state()
            if after['epoch'] == epoch and gate and box([plan['target']['x'],plan['target']['y']],bounds):
                after = x.wait(lambda q: complete(q) and q['epoch'] != epoch,timeout=35)
            if after['epoch'] != epoch:
                require(gate, 'Unexpected interior transition')
                after = x.wait(lambda q: complete(q) and q['world']['map'] == destination,timeout=40)
                self.check(after)
                self.validate_gate_arrival(s, after, arrival)
                rows = [r for r in after['transitions'] if r['epoch'] == after['epoch']]
                require(len(rows)==1 and rows[0]['from_map']==map_id and rows[0]['to_map']==destination and rows[0]['previous_epoch']==epoch, 'Current transition record missing')
                delta=lambda k:after['packet_counts'].get(k,0)-s['packet_counts'].get(k,0)
                require(delta('zone:receive:102')==1 and delta('zone:send:105')==1
                        and delta('zone:receive:176')+delta('zone:receive:177')>=1, 'Actual B0/B1/66/69 barrier missing')
                proof=self.raw_proof(offset,after,entry=True)
                x.report.setdefault('transitions',[]).append(dict(before_epoch=epoch,after_epoch=after['epoch'],gate=attr,transition=rows[0],proof=proof))
                x.snapshot('entered_'+destination,after);return after
            self.check(after)
            progress=p.evaluate('worldPreview.moveProgress()')
            if progress=='invalidated' and after['world']['map_collision']['revision']>s['world']['map_collision']['revision']:
                # Newly visible NPCs invalidate the product's cached collision
                # plan, while an already acknowledged72 still animates normally.
                # Wait only: never resend. Check the original intent with the
                # product's own exact actor/generation/endpoint comparator.
                p.wait_for_function('v=>worldPreview.live.epoch!==v.epoch||WorldNavigation.partyMoveProgress({status:"ok",actors:v.actors},[worldPreview.sim.player,...worldPreview.sim.pets])!=="moving"',arg=plan['body'],timeout=20000)
                after=self.check(x.state())
                require(after['epoch']==epoch and after['world']['map']==map_id
                        and p.evaluate('v=>worldPreview.live.generation===v.stream && WorldNavigation.partyMoveProgress({status:"ok",actors:v.body.actors},[worldPreview.sim.player,...worldPreview.sim.pets])==="reached"',plan), 'Changed collision did not finish original party target')
                x.report.setdefault('collision_plan_invalidations',[]).append(dict(request_id=reply['request_id'],before_revision=s['world']['map_collision']['revision'],after_revision=after['world']['map_collision']['revision'],original_party_target_reached=True,no_resend=True))
            else:require(progress=='reached', 'Party stopped or context changed; no automatic retry')
            for actor in plan['body']['actors']:
                m=next(m for m in after['latest'] if m['slot']==actor['slot'])
                require(m.get('request_id')==reply['request_id'] and m['target']==actor['target'] and m['generation']==actor['generation'], 'Matching actual actor feedback missing')
            require(writes(after)==writes(s)|{'zone:send:114':writes(s).get('zone:send:114',0)+1}, 'Move sent unexpected command')
            proof=self.raw_proof(offset,after,entry=False)
            x.report.setdefault('moves',[]).append(dict(plan=plan,reply=reply,proof=proof));x.snapshot('move_'+str(self.moves),after)
        raise AssertionError('Finite route limit exhausted')

    def validate_gate_arrival(self, before, after, arrival):
        # Default map modes retain their exact reviewed destination boxes.
        # A narrowly owned flow may instead verify its original B0/B1/entry
        # contract here, without copying or weakening the navigation loop.
        require(after['epoch'] == before['epoch']+1 and after['retry'] == before['retry']
                and box(after['world']['player']['cell'],arrival), 'Unexpected actual gate arrival')

    def raw_proof(self, offset, state, *, entry):
        with self.raw.open('rb') as f:
            f.seek(offset); rows=[json.loads(line) for line in f if line.strip()]
        selected=[r for r in rows if bytes.fromhex(r['data'])[:1] in (b'\x75',b'\x66',b'\xb0')]
        if entry:
            sys.path.insert(0,str(ROOT/'gateway'))
            try:
                from entry import map_entry
                decoded=[map_entry(bytes.fromhex(r['data']),r['received_ms']) for r in selected if r['epoch']==state['epoch'] and r['data'].startswith('66')]
            finally:sys.path.pop(0)
            require(any(r['map']==state['world']['map'] and r['player']['cell']==state['world']['player']['cell'] for r in decoded), 'Raw new66 map/cell missing')
        else:require(any(r['epoch']==state['epoch'] and r['data'].startswith('75') for r in selected), 'Raw actual75 absent')
        return selected

    def run(self):
        x,p=self.x,self.x.page
        mode=self.mode;target=mode['target'];returned=mode['returned']
        require(not mode.get('one_way') or callable(self.asset_check),
                'One-way023 requires root complete asset_check before authentication')
        p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.worldPreview?.planMove')
        x.select_owned_character(*mode.get('character',(0,'arlen1707')));s=x.wait(complete)
        require(s['world']['map'] in mode['starts'], 'Unknown starting map; no movement')
        self.check(s);self.reference=assets(s['world']);x.snapshot('fresh_assets',s)
        for map_id,limit in mode['approach']:
            if s['world']['map']==map_id:s=self.walk(gate=True,limit=limit)
        require(s['world']['map']==target,'Target entry missing')
        self.view('entered_'+target)
        if mode.get('one_way'):
            return self.finish_one_way()
        # Small actual interior goal selected from current entry, original nav,
        # no other gates. PLAN rechecks original collision for every segment.
        s=self.idle();cell=s['world']['player']['cell'];goal=None
        for dx,dy in mode['interior']:
            candidate=[cell[0]+dx,cell[1]+dy]
            # Pure preview failures select another of four finite goals; no
            # movement is sent until a safe original-navigation route exists.
            value=p.evaluate('v=>{try{return ('+PLAN+')(v)}catch(e){return null}}',
                             dict(state=s,gate=None,bounds=None,goal=candidate))
            if value is not None:goal=candidate;break
        require(goal is not None,'No safe bounded interior goal')
        self.walk(goal=goal,limit=4);self.view('interior_'+target)
        before=self.idle();x.snapshot('before_refresh',before);n=len(x.report['requests'])
        p.reload(wait_until='domcontentloaded');s=self.idle();self.view('refreshed_'+target)
        require(s['epoch']==before['epoch'] and s['transport']==before['transport'] and writes(s)==writes(before)
                and len(x.report['requests'])==n, 'Refresh changed entry or replayed a command')
        x.report['refresh_zero_POST']=True;x.snapshot('after_refresh',s)
        epoch=s['epoch'];old_retry=s['retry'];before_recovery=deepcopy(s);offset=self.raw.stat().st_size
        x.write('/api/resync',dict(epoch=epoch),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
        s=x.wait(lambda q:complete(q) and q['epoch']>epoch,timeout=60);self.check(s)
        require(s['epoch']==epoch+1 and s['retry']==old_retry+1 and s['world']['map']==target
                and writes(s)=={'zone:send:100':1,'zone:send:105':1}
                and s['transport']['last_close']['complete'], 'Recovery wrong owner/map, incomplete close or replay')
        x.report['recovery_no_replay']=True
        x.report['recovery_raw66']=self.raw_proof(offset,s,entry=True)
        x.report['recovery_asset_differences']=differences(assets(before_recovery['world']),assets(s['world']))
        x.snapshot('recovered_assets',s);self.view('recovered_'+target)
        self.walk(gate=True,limit=12);self.view('returned_'+returned)
        final=self.check(x.snapshot('final_assets'));require(final['world']['map']==returned,'Return missing')
        x.report['asset_differences']=differences(self.reference,assets(final['world']))
        x.report['moves_total']=self.moves;x.close()
        require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors or source drift')
        counts={path:sum(r['path']==path for r in x.report['requests']) for path in POSTS}
        require(all(r['path'] in POSTS for r in x.report['requests']) and counts=={'/api/login':1,'/api/characters/select':1,'/api/move':self.moves,'/api/resync':1,'/api/logout':1}, 'Exact request budget differs')
        x.report.update(status='observed_map'+target+'_roundtrip_requires_asset_review',source_hashes_stable=True);x.save()

    def finish_one_way(self):
        # No interior experiment, return trip, reload or recovery in this mode.
        x=self.x
        final=self.check(x.snapshot('final_assets'))
        require(final['world']['map']==self.mode['target']=='023', 'One-way terminal map missing')
        x.report['asset_differences']=differences(self.reference,assets(final['world']))
        x.report['moves_total']=self.moves
        x.close()
        require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source, 'Browser errors or source drift')
        counts={path:sum(r['path']==path for r in x.report['requests']) for path in POSTS}
        require(all(r['path'] in POSTS for r in x.report['requests']) and counts=={
                '/api/login':1,'/api/characters/select':1,'/api/move':self.moves,
                '/api/resync':0,'/api/logout':1}, 'Exact one-way request budget differs')
        x.report.update(status='observed_map023_one_way_requires_root_review',source_hashes_stable=True,
                        one_way=True,full_assets_callback_required=True)
        x.save()
        return final

    def view(self,label):
        s=self.check(self.x.state())
        self.x.page.wait_for_function('v=>worldPreview.live.ready&&worldPreview.live.epoch===v.epoch&&worldPreview.data.map===v.map',arg=dict(epoch=s['epoch'],map=s['world']['map']),timeout=20000)
        self.x.shot(label)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--digest',action='store_true');parser.add_argument('--execute',action='store_true')
    parser.add_argument('--output');parser.add_argument('--gateway-pid',type=int);parser.add_argument('--source-digest')
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--map114',action='store_true',help='T810: start111/113, visit114, return113')
    modes.add_argument('--map006',action='store_true',help='T927: owned slot2 starts003, visits006 and returns003')
    modes.add_argument('--map014',action='store_true',help='T944: owned slot2 starts003/006/023, visits014 and returns023; no active pets')
    modes.add_argument('--map023',action='store_true',help='T1663: slot2 six pocket pets,003/006/023 to023 only; root asset callback required')
    a=parser.parse_args();mode_id='023' if a.map023 else '014' if a.map014 else '006' if a.map006 else '114' if a.map114 else '113';mode=MODES[mode_id]
    source=source_hashes(mode['extra'])
    if a.digest:
        require(not a.execute,'Digest is offline only');print(digest(source));return 0
    require(not mode.get('one_way'), 'Use Flow(..., mode=\"023\", asset_check=...) with root complete assets; standalone CLI cannot authenticate')
    require(a.execute and a.gateway_pid and a.gateway_pid>0 and a.source_digest==digest(source),'Explicit root execution and frozen source digest required')
    require(a.output,'Fresh output required');out=(ROOT/a.output).resolve()
    require(out.parent==ROOT/'var' and out.name.startswith(mode['output_prefix']),'Dedicated output required');out.mkdir(exist_ok=False)
    raw=ROOT/'var/transition-packets.ndjson';require(raw.is_file() and not raw.is_symlink(),'Root packet capture required');offset=raw.stat().st_size
    report=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,ended_offline=False,
                source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                limits=[f"{mode['max_moves']} moves / {mode['max_seconds']}s; only {mode['route']}, one refresh and one owned resync.",
                        'Full duration and vital differences require root review; no SQL persistence or Windows claim.',
                        'No NPC, combat, item, pet control, random result or other-map coverage.'])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser']=browser.version;x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,report,extra_sources=mode['extra'])
        try:Flow(x,raw,mode_id).run()
        except Exception as error:
            report.update(status='failed',failure=dict(type=type(error).__name__,message=str(error)[:220] if type(error)is AssertionError else ''))
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as error:report['cleanup_error']=type(error).__name__;report['status']='failed_cleanup'
            with raw.open('rb') as f:f.seek(offset);data=f.read()
            (out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if report['status'].startswith('observed_') else 1


if __name__=='__main__':raise SystemExit(main())
