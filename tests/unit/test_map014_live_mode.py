"""Offline014 profile checks against original evidence and shared flow behavior."""
import _paths
from contextlib import redirect_stdout
from copy import deepcopy
import io
import gzip
import json
from pathlib import Path
import sys
import subprocess
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(_paths.ROOT / 'tests/browser'))
import test_map113_live as d


class Map014LiveModeTests(unittest.TestCase):
    def state(self, map_id='003'):
        report = json.loads((_paths.ROOT / 'docs/evidence/t912-pet21-prerequisite-failure/report.json').read_text())
        state = deepcopy(next(row['state'] for row in report['steps'] if row['step'] == 'fresh_entry'))
        state['world']['map'] = state['world']['map_collision']['map'] = map_id
        return state

    def test_gates_match_original_attributes_layers_and_current_configuration(self):
        original006 = json.loads((_paths.ROOT / 'docs/evidence/t924-map-frontier/source.json').read_text())
        original014 = json.loads((_paths.ROOT / 'docs/evidence/t942-map014-source.json').read_text())
        maps = original006['maps'] | original014['route_maps']
        current006 = json.loads((_paths.ROOT / 'docs/evidence/t924-map006-config/root-review.json').read_text())
        current014 = json.loads((_paths.ROOT / 'docs/evidence/t942-root/t942-map014-configuration-01.json').read_text())
        rows = current006['selected_gates'] + current014['gates']['rows']
        self.assertEqual(set(d.GATES014), {'003', '006', '023', '014'})
        self.assertEqual({k: v[0] for k, v in d.GATES014.items()},
                         {'003': 102, '006': 101, '023': 102, '014': 103})
        for map_id, (attr, bounds, destination, arrival) in d.GATES014.items():
            with self.subTest(map=map_id):
                self.assertEqual(list(bounds), maps[map_id]['attributes'][str(attr)]['bbox'])
                gate = [r for r in rows if r[:2] == [int(map_id), attr]]
                self.assertEqual(len(gate), 1)
                self.assertEqual(gate[0][2], int(destination))
                layer = [r['id_xmin_xmax_ymin_ymax'][1:] for r in maps[destination]['arrival_layers']
                         if r['id_xmin_xmax_ymin_ymax'][0] == gate[0][3]]
                self.assertEqual(layer, [list(arrival)])
                self.assertTrue(d.box([arrival[0], arrival[2]], arrival))
                self.assertTrue(d.box([arrival[1], arrival[3]], arrival))
                self.assertFalse(d.box([arrival[0] - 1, arrival[2]], arrival))

    def test_profile_bounded_and_fingerprints_only_four_route_maps(self):
        mode = d.MODES['014']
        self.assertEqual(mode['character'], (2, '1707120702'))
        self.assertEqual(mode['starts'], ('003', '006', '023'))
        self.assertEqual((mode['target'], mode['returned']), ('014', '023'))
        self.assertTrue(mode['no_active_pets'])
        self.assertEqual((mode['max_moves'], mode['max_seconds']), (140, 1800))
        self.assertLessEqual(sum(limit for _, limit in mode['approach']) + 4 + 12, mode['max_moves'])
        cache = {p for p in mode['extra'] if p.startswith('web/maps/')}
        self.assertEqual(cache, {f'web/maps/{m}/{name}' for m in mode['gates']
                                for name in ('world-data.js', 'world.json', 'world-validation.json',
                                             'ground-atlas.png', 'objects-atlas.png')})
        self.assertEqual(d.POSTS, {'/api/login', '/api/characters/select', '/api/move', '/api/resync', '/api/logout'})

    def test_same_flow_selects_owned_character_and_skips_completed_approach(self):
        class TargetReached(Exception):
            pass
        for start, expected in (('003', ['003', '006', '023']), ('006', ['006', '023']), ('023', ['023'])):
            with self.subTest(start=start):
                session = Mock()
                state = self.state(start)
                session.wait.return_value = state
                flow = d.Flow(session, Path('unused'), '014')
                walked = []
                def walk(*, gate, limit):
                    self.assertTrue(gate)
                    map_id = state['world']['map']
                    self.assertEqual(limit, dict(flow.mode['approach'])[map_id])
                    walked.append(map_id)
                    state['world']['map'] = state['world']['map_collision']['map'] = d.GATES014[map_id][2]
                    return state
                flow.walk = walk
                flow.view = Mock(side_effect=TargetReached)
                with self.assertRaises(TargetReached):
                    flow.run()
                session.select_owned_character.assert_called_once_with(2, '1707120702')
                self.assertEqual(walked, expected)
                flow.view.assert_called_once_with('entered_014')
                self.assertIsNotNone(flow.reference)

    def test_unknown_starts_stop_before_assets_or_movement(self):
        for map_id in ('014', '002', '057', '114', '025'):
            with self.subTest(map=map_id):
                session = Mock()
                session.wait.return_value = self.state(map_id)
                flow = d.Flow(session, Path('unused'), '014')
                flow.walk = Mock()
                with self.assertRaisesRegex(AssertionError, 'Unknown starting map'):
                    flow.run()
                flow.walk.assert_not_called()
                session.snapshot.assert_not_called()
                self.assertIsNone(flow.reference)

    def test_fresh_owner_no_active_pets_and_asset_guards(self):
        state = self.state()
        flow = d.Flow(Mock(), Path('unused'), '014')
        flow.check(state)
        bad = deepcopy(state)
        bad['world']['player']['name'] = 'arlen1707'
        with self.assertRaisesRegex(AssertionError, 'Unexpected owner'):
            flow.check(bad)
        bad = deepcopy(state)
        pet = next(iter(bad['world']['pets'].values()))
        pet.update(storage=0, slot=0, generation=1)
        bad['world']['pets'] = {'0:0': pet}
        motion = deepcopy(bad['latest'][0])
        motion.update(slot=1, generation=1, motion_revision=0, budget=0)
        bad['latest'].append(motion)
        with self.assertRaisesRegex(AssertionError, 'no active pets'):
            flow.check(bad)
        flow.reference = d.assets(state['world'])
        for field in ('gold', 'vitals'):
            bad = deepcopy(state)
            if field == 'gold':
                bad['world']['player']['gold'] -= 1
            else:
                bad['world']['player']['stats'][10] -= 1
            with self.subTest(field=field), self.assertRaises(AssertionError):
                flow.check(bad)

    def test_damage_after_regeneration_stops_even_above_initial_hp(self):
        state = self.state()
        state['world']['player']['stats'][10] = 55
        flow = d.Flow(Mock(), Path('unused'), '014')
        flow.check(state)
        flow.reference = d.assets(state['world'])
        state['world']['player']['stats'][10] = 58
        flow.check(state)
        state['world']['player']['stats'][10] = 57
        with self.assertRaisesRegex(AssertionError, 'HP decreased since last check'):
            flow.check(state)

    def test_map014_digest_cli_uses_same_driver_without_execution(self):
        with patch.object(sys, 'argv', ['test_map113_live.py', '--map014', '--digest']), \
                patch.object(d, 'source_hashes', return_value={'offline': 'fixture'}) as hashes, \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(d.main(), 0)
        hashes.assert_called_once_with(d.MODES['014']['extra'])
        self.assertEqual(output.getvalue().strip(), d.digest({'offline': 'fixture'}))
        with patch.object(sys, 'argv', ['test_map113_live.py', '--map014', '--map006', '--digest']), \
                patch.object(d, 'source_hashes') as hashes, patch('sys.stderr', new=io.StringIO()):
            with self.assertRaises(SystemExit) as raised:
                d.main()
        self.assertEqual(raised.exception.code, 2)
        hashes.assert_not_called()

    def test_actual023_bend_keeps_reported_native_route_and_makes_progress(self):
        report = json.loads(gzip.decompress((_paths.ROOT / 'docs/evidence/t944-map014-actual01/report.json.gz').read_bytes()))
        state = next(row['state'] for row in report['steps'] if row['step'] == 'failed_current')
        data = dict(state={k: state[k] for k in ('epoch', 'latest', 'world')},
                    previous=report['moves'][-1]['plan'], plan=d.PLAN,
                    root=str(_paths.ROOT))
        script = r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const v=JSON.parse(fs.readFileSync(0,'utf8')),N=require(v.root+'/web/navigation.js');
const s=v.state,nav=new N.Navigation(256,256,Uint8Array.from(Buffer.from(s.world.map_collision.flags_b64,'base64')));
const player={cell:v.previous.target,history:[v.previous.target,v.previous.target,v.previous.target],serverSlot:0,generation:0,action:0,route:[],segment:null};
const w={nav,sim:{player,pets:[]},live:{ready:true,pending:new Set(),epoch:s.epoch,generation:v.previous.stream},planMove:(goal,opts)=>N.planPartyMove(nav,player,[],goal,opts)};
const fn=vm.runInNewContext('('+v.plan+')',{worldPreview:w,WorldNavigation:N,atob:x=>Buffer.from(x,'base64').toString('binary'),Uint8Array,DataView,Error});
const arg={state:s,gate:102,bounds:[160,167,28,35],goal:null};
const plan=fn(arg);assert.deepStrictEqual(JSON.parse(JSON.stringify(plan.goal)),{x:67,y:95});
assert(plan.adjacent_progress.remaining<plan.adjacent_progress.before);
assert.deepStrictEqual(JSON.parse(JSON.stringify(plan.paths[0].reported[0])),{x:66,y:104});
assert.equal(plan.paths[0].local.length,2);assert.equal(plan.paths[0].reported.length,10);
const meta=Buffer.from(s.world.map_collision.metadata_b64,'base64');
for(const path of [plan.paths[0].local,plan.paths[0].reported])for(const p of path)assert(meta.readUInt16LE(2*(p.x*256+p.y))<100);
// A fresh authoritative75 for the proposed neighbour restores original-prefix planning.
player.cell=plan.target;s.latest[0].cell=[67,96];s.latest[0].target=[67,95];
const next=fn(arg);assert(!next.adjacent_progress);assert.equal(next.paths[0].reported.length,9);
// Additional candidates must not bypass stale actor generations.
s.latest[0].generation=99;assert.throws(()=>fn(arg),/No bounded safe/);
'''
        result = subprocess.run(['node', '-e', script], input=json.dumps(data), text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
