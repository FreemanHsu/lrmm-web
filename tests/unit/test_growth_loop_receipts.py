"""Offline replay of the selected T1799 receipts, never a fresh live result."""
import json
import unittest

import _paths
from gameplay import attack_event
from growth_intent import GrowthIntent


def evidence(name):
    path = _paths.ROOT / 'docs/evidence/t1799-growth-loop' / (name + '.json')
    return json.loads(path.read_text())


class GrowthLoopReceipts(unittest.TestCase):
    def test_four_attributes_and_fresh_entry(self):
        record = evidence('allocation')
        before = record['entry']['player']
        previous = before['stats'][:]
        rows = record['rows']
        self.assertEqual(len(rows), before['free_points'])
        for seq, (_, attribute, hp, mp, _, raw) in enumerate(rows, 1):
            # Natural BD regeneration between allocations changes the preimage.
            previous[10:12] = [hp, mp]
            points = before['free_points'] - seq
            expected = dict(level=before['level'], free_points=points + 1, stats=previous)
            intent = GrowthIntent(str(seq), attribute, expected, sequence=seq-1)
            index = (seq - 1) % 4 + 1
            self.assertEqual(intent.payload, bytes((0xbb, 3, index)))
            self.assertEqual(intent.observe(bytes.fromhex(raw), sequence=seq,
                                            level=before['level']), 'confirmed')
            observed = intent.public()['observed']
            self.assertEqual(observed['free_points'], points)
            previous[index] += 1
            self.assertEqual(observed['stats'][1:5], previous[1:5])
            previous = observed['stats']
        self.assertEqual(previous[1:5], [38, 26, 36, 26])
        self.assertTrue(record['closed']['closed'])
        self.assertNotEqual(record['exit']['epoch'], record['fresh']['epoch'])
        for k in ('player', 'skills', 'sp', 'inventory', 'pets', 'quests', 'techniques'):
            self.assertEqual(record['exit'][k], record['fresh'][k])
        self.assertEqual(record['fresh']['player']['stats'][1:5], previous[1:5])

    def test_new_pet_damage_and_authoritative_rollback(self):
        rx = evidence('first-field')['rx']
        hits = [attack_event(bytes.fromhex(raw), 22) for epoch, _, raw in rx
                if epoch == 1131 and raw.startswith('7b')]
        self.assertTrue(any(h['source'] == '1:22' and h['damage'] == 4 for h in hits))
        pet = [bytes.fromhex(raw) for epoch, _, raw in rx if epoch == 1131
               and raw[:4] in ('b800', 'b600', 'bc00', 'bd00')]
        i = next(i for i, packet in enumerate(pet) if packet[0] == 0xb8)
        level, xp, stats = pet[i:i+3]
        self.assertEqual((xp[0], stats[0]), (0xb6, 0xbc))
        self.assertEqual(int.from_bytes(xp[2:], 'little'), 156969)
        self.assertEqual(level[42:50], bytes.fromhex('f2004200f2004200'))
        self.assertEqual(stats[22:30], bytes.fromhex('c7002400f2004200'))

    def test_fresh_skill_recovery_and_new_pet_solo_then_heal(self):
        report = evidence('third-outing')
        current, recovered = report['fire']
        self.assertEqual(current['raw_result'], 0)
        self.assertFalse(current['mp_observed'])
        self.assertEqual(current['status'], 'unconfirmed')
        self.assertEqual(recovered, dict(current, prior_session=True))
        for epoch, expected in [(1156, [13, 15]), (1157, [0, 21, 14])]:
            hits = [attack_event(bytes.fromhex(raw), 22)
                    for e, _, raw in report['rx'] if e == epoch and raw.startswith('7b')]
            self.assertEqual({h['source'] for h in hits}, {'1:22'})
            self.assertEqual([h['damage'] for h in hits], expected)
        hp = report['hp']
        self.assertEqual((hp['target']['slot'], hp['target']['resource']), (1, 197))
        self.assertEqual(hp['observed'], dict(source=True, stat=True, value=96))
        self.assertEqual(hp['state_before']['before'], 89)

    def test_one_random_failure_preserves_other_pets(self):
        from pet_synthesis_execution import parse_synthesis_execution_result
        report = evidence('synthesis')
        before, after = report['before'], report['after']
        self.assertEqual(report['a0Delta'], 1)
        bodies = [bytes.fromhex(b) for _, _, b in report['rx']]
        self.assertEqual([b[0] for b in bodies], [0xc2, 0x91, 0x91, 0xbe, 0xa3])
        self.assertEqual([b[1] for b in bodies[1:3]], [2, 9])
        result = parse_synthesis_execution_result(bodies[-1])
        self.assertEqual(result['outcome'], 'random_failure')
        self.assertEqual(result, report['receipt']['evidence']['result'])
        self.assertEqual(after['player']['gold'], int.from_bytes(bodies[-2][1:], 'little'))
        self.assertEqual(before['player']['gold'] - after['player']['gold'], 2500)
        self.assertEqual({k:v for k,v in before['pets'].items() if k not in ('1:2', '1:9')},
                         after['pets'])

    def test_same_selection_hour_and_independent_relogin(self):
        run = evidence('continuous')
        posts = run['posts']
        self.assertEqual(posts[0][1], 'select')
        self.assertEqual(posts[-1][1], 'logout')
        self.assertGreaterEqual(posts[-2][0] - posts[1][0], 3600)
        self.assertGreaterEqual(run['samples'][-1][0] - run['samples'][0][0], 3600)
        self.assertFalse({'login', 'select', 'logout', 'allocate'} &
                         {action for _, action in posts[1:-1]})
        save = evidence('save-after-hour')
        self.assertLess(save['before']['epoch'], save['closed']['epoch'])
        self.assertLess(save['closed']['epoch'], save['independent']['epoch'])
        self.assertTrue(save['closed']['closed'])
        for field in ('player', 'skills', 'sp', 'pets', 'inventory', 'techniques', 'quests'):
            self.assertEqual(save['before'][field], save['independent'][field])

    def test_same_level_xp_between_level_and_lower_mp_then_regeneration(self):
        sample = evidence('repeat-training')['observations']['petLevelAndRegen']
        level, xp, stats, *regen = map(bytes.fromhex, sample['ordered'])
        self.assertEqual([b[:2] for b in (level, xp, stats)], [b'\xb8\0', b'\xb6\0', b'\xbc\0'])
        self.assertEqual(int.from_bytes(xp[2:], 'little'), 194169)
        self.assertEqual(level[42:50], bytes.fromhex('0201440002014400'))
        self.assertEqual(stats[22:30], bytes.fromhex('02013c0002014400'))
        self.assertEqual([b[:3] for b in regen], [b'\xbd\x00\x0b'] * 4)
        self.assertEqual([int.from_bytes(b[3:], 'little') for b in regen], [62, 64, 66, 68])
        self.assertIn('升级后 MP 回落', sample['capture']['warning'])
        self.assertEqual(sample['postRecovery'], [258, 68, 258, 68])
