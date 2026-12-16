"""Read-only replay of gate plans on local web caches. Defaults to 031/038."""
import base64
import hashlib
import json
import subprocess
import sys

from check_travel_art import DIFF_038, ROOT, WEB, check, read, table

sys.path.insert(0, str(ROOT / 'gateway'))
from map_collision import MapCollisionSession, load_collision
from map_regions import NativeCounterOperation

# The original suites exercise the primary exits from every arrival layer.
CASES = {'031': ({101: '067', 102: '033'}, {'067': 101, '033': 102}),
         '038': ({101: '036', 102: '036', 103: '060'}, {'036': 101, '060': 103})}


# Exercise both crossings explicitly with --crossings.
CROSSINGS = {'014':{102}, '023':{103}, '035':{102}, '036':{101,104},
             '038':{102}, '082':{103}, '083':{103}}
CAVERN = {
    '081': ({101: '082', 102: '060'}, {'082': 101, '060': 102}),
    '082': ({101: '083', 102: '081', 103: '083'}, {'083': 101, '081': 102}),
    '083': ({101: '082', 102: '084', 103: '082'}, {'082': 101, '084': 102}),
    '084': ({101: '085', 102: '083'}, {'085': 101, '083': 102}),
    '085': ({101: '084', 102: '086'}, {'084': 101, '086': 102}),
    '086': ({101: '085', 102: '087'}, {'085': 101, '087': 102}),
    '087': ({101: '086'}, {'086': 101}),
}
NPC_COUNTS = {'014':4, '023':2, '035':2, '036':2, '031': 4, '038': 3, '081': 0, '082': 0, '083': 0, '084': 4,
              '085': 1, '086': 1, '087': 1}


def cache(zone):
    folder = WEB / 'maps' / zone
    world = read(folder / 'world.json')
    raw = (folder / 'world-data.js').read_bytes()
    prefix = f'window.MAP_WORLDS = window.MAP_WORLDS || {{}}; window.MAP_WORLDS["{zone}"] = '
    script = raw.decode().strip()
    check(script.startswith(prefix) and script.endswith(';') and
          json.loads(script[len(prefix):-1]) == world, f'{zone} web cache mismatch')
    integrity = 'sha256-' + base64.b64encode(hashlib.sha256(raw).digest()).decode()
    return world, integrity


def verify(zone, version, flags, attrs, regions):
    delta = DIFF_038 if zone == '038' else ()
    changes = 'cells,objects34' if delta else 'objects34'
    check(version['id'] == zone and version['changed_segments'] == changes and
          int(version['attr']) == 0 and
          len(set(delta)) == len(delta) == int(version['flag_bit0']) == int(version['other_grid']), f'{zone} delta count')
    for x, y in delta:
        i = x * 256 + y
        check(flags[i] == 7 and attrs[i] == 0, f'{zone} unexpected difference cell {(x, y)}')
        check(not any(r['xmin'] <= x <= r['xmax'] and r['ymin'] <= y <= r['ymax'] for r in regions),
              f'{zone} registered region intersects difference cell {(x, y)}')
    return delta


def fixture(zone, *, crossings=False):
    data, integrity = cache(zone)
    version = next(r for r in table('research/s0/h/client-maps.tsv') if r['id'] == zone)
    server = next(r for r in table('research/s0/c/maps.csv') if r['id'] == zone)
    grid, flags, sha = load_collision(data, zone)
    identical = zone not in CASES
    if identical:
        check(sha == server['sha256'] and version['changed_segments'] == '', f'{zone} map difference')
    else:
        check(sha != server['sha256'], f'{zone} expected map difference')
    check(sha == version['client_sha256'] and version['web_pin'] == 'match',
          f'{zone} version')
    gates = [r for r in table('research/s0/c/gates.csv') if r['status'] == 'verified']
    if crossings:
        incoming = {int(r['layer']):r['origin'].zfill(3) for r in gates if r['destination'].zfill(3)==zone}
        outgoing = [(r['destination'].zfill(3),int(r['attr'])) for r in gates if r['origin'].zfill(3)==zone]
        check(set(incoming)=={a for _,a in outgoing} and CROSSINGS[zone]<=set(incoming), 'gate pairing')
    else:
        incoming, primary = CAVERN[zone] if zone in CAVERN else CASES[zone]
        outgoing = primary.items()
    arrivals, exits = [], []
    for layer, source in incoming.items():
        row, = [r for r in gates if r['origin'].zfill(3) == source and
                r['destination'].zfill(3) == zone and int(r['layer']) == layer]
        bounds = json.loads(row['arrival_bounds'])
        boxes = [[r[k] for k in ('xmin', 'xmax', 'ymin', 'ymax')]
                 for r in data['region_metadata']['ordered_regions'] if r['label'] == layer]
        check(boxes == [bounds] == json.loads(server['layers'])[str(layer)], f'{zone} layer {layer}')
        arrivals.append(dict(layer=layer, source=source, attr=int(row['attr']), bounds=bounds,
                             cells=int(row['arrival_cells']), alternate=layer in CROSSINGS.get(zone,())))
    for to, attr in outgoing:
        row, = [r for r in gates if r['origin'].zfill(3) == zone and
                r['destination'].zfill(3) == to and int(r['attr']) == attr]
        exits.append(dict(to=to, attr=attr, bounds=json.loads(row['exit_bounds']),
                          arrivalLayer=int(row['layer']), arrival=json.loads(row['arrival_bounds'])))

    # Assemble only the pure collision projection, with no transport or events.
    local = MapCollisionSession()
    local.world, local.epoch, local.entry_generation = {'map': zone}, 1, 1
    local.collision_base_flags, local.collision_map_sha256 = flags, sha
    projections = {}
    places = [(int(r['birth_zone_x']), int(r['birth_zone_y'])) for r in table('research/s0/c/npc.csv')
              if r['birth_zone_idx'].zfill(3) == zone]
    check(len(places) == NPC_COUNTS[zone], f'{zone} NPC count')
    for mode, centers in [('base', []), ('npc', places)]:
        for x, y in centers:
            grid.apply_native(NativeCounterOperation('npc_place', x, y))
        projection, current, attrs = local._collision_projection(grid, len(centers), False)
        delta = () if identical else verify(zone, version, current, attrs, data['region_metadata']['ordered_regions'])
        projections[mode] = projection
    return dict(data={k: data[k] for k in ('map', 'width', 'height', 'region_metadata')},
                allowObstructedArrival=zone in CAVERN or crossings, places=places, integrity=integrity,
                secondary=sorted(CROSSINGS.get(zone,())),
                delta=delta, arrivals=arrivals, exits=exits, projections=projections)


NODE = r"""
'use strict';
const assert = require('node:assert/strict');
const D = require('./web/daily-route.js'), N = require('./web/navigation.js');
const C = require('./web/map-collision.js');
const input = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const {data, delta} = input, map = data.map;
if(!['014','023'].includes(map))assert.equal(input.integrity, globalThis.FRONTIER_MAPS[map].integrity);
const results = [];
for (const [mode, projection] of Object.entries(input.projections)) {
  const collision = C.decode(projection, data, 1);
  const nav = new N.Navigation(256, 256, collision.flags);
  nav.replaceCollision(collision.flags);
  const metadata = Buffer.from(collision.metadata);
  const attr = p => metadata.readUInt16LE(2 * nav.id(p));
  const motion = new Map(), live = {ready:true, epoch:1, generation:1, pending:new Set(),
    collision:{status:'active', current:collision}, slots:[0], motion, ownerRevision:1};
  const world = {map, player:{entity_id:1, type:0, name:'offline', hp:10, status:0},
    owner_motion_eligibility:{epoch:1, entry_generation:1}};
  for (const exit of input.exits) {
    const edge = D.edge(map, exit.to, input.secondary.includes(exit.attr));
    for (const [key,value] of Object.entries(exit)) assert.deepEqual(edge[key], value);
    // Identical stationary solo frames at a shared cell produce the same suffix.
    // Keep only the resulting native path, never reuse a live dispatch proof.
    const segments = new Map();
    function step(start) {
      if (segments.has(nav.id(start))) return segments.get(nav.id(start));
      const sim = new N.Simulation(nav, start, start, {petCount:0});
      Object.assign(sim.player, {serverSlot:0, generation:0, motionRevision:1});
      const pair = [start.x,start.y];
      motion.set(0, {slot:0, generation:0, motion_revision:1, position_valid:true, cell:pair, target:pair});
      const frame = {data, world, nav, sim, live, collision};
      if (D.atExit(frame,edge)) return null;
      const plan = D.plan(frame,edge);
      if (!nav.walkable(start)) {
        assert.equal(plan.status,'no-route');
        assert(!plan.goal);
        return false;
      }
      assert.equal(plan.status, 'ok', JSON.stringify([map,mode,start,exit.to,plan.reason]));
      const move = N.planPartyMove(nav,sim.player,[],plan.goal,{route:'native',maxSteps:8,maxNativeSteps:9});
      assert(D.valid(frame,plan,move) && plan.remaining < plan.previousRemaining);
      const path = move.path.slice(1);
      assert(path.length && path.every(p => nav.walkable(p)));
      segments.set(nav.id(start),path);
      return path;
    }
    for (const entry of input.arrivals) {
      const from = D.edge(entry.source,map,entry.alternate);
      assert.equal(from.to,map);
      assert.equal(from.attr,entry.attr);
      assert.equal(from.arrivalLayer,entry.layer);
      assert.deepEqual(from.arrival,entry.bounds);
      const lengths = [], counts = [], ends = new Set(), blocked = [];
      let clearance = Infinity;
      const [left,right,top,bottom] = entry.bounds;
      for (let x=left; x<=right; x++) for (let y=top; y<=bottom; y++) {
        const cells = [{x,y}];
        assert(attr(cells[0]) < 100);
        if (!nav.walkable(cells[0])) {
          assert(input.allowObstructedArrival);
          assert(mode==='npc' && input.places.some(([a,b])=>Math.max(Math.abs(x-a),Math.abs(y-b))<=1));
          assert.equal(step(cells[0]),false);
          blocked.push([x,y]);
          continue;
        }
        let count = 0, next;
        while ((next = step(cells.at(-1)))) {
          assert(++count < 64, 'daily segment budget');
          cells.push(...next);
        }
        assert(cells.slice(0,-1).every(p => attr(p) < 100));
        assert.equal(attr(cells.at(-1)),exit.attr);
        ends.add(nav.id(cells.at(-1)));
        for (const p of cells) for (const [a,b] of delta)
          clearance = Math.min(clearance, Math.max(Math.abs(p.x-a),Math.abs(p.y-b)));
        lengths.push(cells.length-1);
        counts.push(count);
      }
      assert(lengths.length>0);
      assert.equal(lengths.length+blocked.length,entry.cells);
      assert(clearance > 0, 'difference cell reached');
      const span = values => [Math.min(...values), Math.max(...values)];
      results.push({map,mode,blocked,layer:entry.layer,to:exit.to,attr:exit.attr,starts:lengths.length,
        steps:span(lengths),segments:span(counts),ends:[...ends].map(n=>[n>>8,n%256]),clearance});
    }
  }
}
console.log(JSON.stringify(results));
"""


def audit(cases=CASES):
    rows = []
    for zone in cases:
        data = fixture(zone,crossings=cases is CROSSINGS)
        run = subprocess.run(['node', '-e', NODE], cwd=ROOT, input=json.dumps(data),
                             text=True, stdout=subprocess.PIPE, check=True, timeout=120)
        rows.extend(json.loads(run.stdout))
    return rows


if __name__ == '__main__':
    suites = {():CASES, ('--cavern',):CAVERN, ('--crossings',):CROSSINGS}
    if tuple(sys.argv[1:]) not in suites:
        raise SystemExit('usage: client_terrain_audit.py [--cavern | --crossings]')
    for row in audit(suites[tuple(sys.argv[1:])]):
        print(json.dumps(row))
