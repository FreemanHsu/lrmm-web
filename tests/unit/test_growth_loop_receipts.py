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
