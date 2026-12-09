"""Offline geometry only; no session/send authorization is exercised here."""
import _paths
import copy
from dataclasses import asdict, FrozenInstanceError
import json
from pathlib import Path
import unittest

from owner_motion_envelope import motion_envelope

VECTORS = Path(__file__).resolve().parents[1] / 'fixtures/owner_motion_envelope.json'


class OwnerMotionEnvelopeTests(unittest.TestCase):
    def args(self):
        return [dict(cell=[8, 8], target=[12, 8]), [14, 8], bytearray(400), [0] * 400, 20, 20]

    def test_shared_fixed_vectors(self):
        for row in json.loads(VECTORS.read_text()):
            with self.subTest(row['name']):
                width, height = row['width'], row['height']
                flags, attrs = bytearray(width * height), [0] * (width * height)
                for x, y, value in row.get('flags_patch', []):
                    flags[x * height + y] = value
                for x, y, value in row.get('attrs_patch', []):
                    attrs[x * height + y] = value
                for f, a in ((flags, attrs), (bytes(flags), tuple(attrs))):
                    result = motion_envelope(row['motion'], row['destination'], f, a, width, height)
                    value = None if result is None else json.loads(json.dumps(asdict(result)))
                    self.assertEqual(value, row['expected'])

    def test_original_score_can_leave_endpoint_rectangle(self):
        # Independent original-score arithmetic: (9,9) is reachable as an
        # alternative from (8,8)->(12,8), despite lying off the direct row.
        def score(p, t):
            dx, dy = abs(p[0] - t[0]), abs(p[1] - t[1])
            d = max(dx, dy)
            return d if d <= 1 else d + dx + dy
        self.assertEqual(score((8, 8), (12, 8)), 8)
        self.assertEqual(score((9, 9), (12, 8)), 7)
        args = self.args()
        self.assertIsNotNone(motion_envelope(*args))
        args[3][9 * 20 + 9] = 100
        self.assertIsNone(motion_envelope(*args))

    def test_malformed_inputs_fail_closed(self):
        for index, values in ((0, [None, [], {}, {'cell': [8, 8]}]),
                              (1, [None, {}, [1], [1, 2, 3], [True, 8], [8.0, 8], [float('nan'), 8]]),
                              (2, [None, [], [0] * 400, bytes(399), bytes(401), memoryview(bytes(400))]),
                              (3, [None, bytes(400), [0] * 399, [0] * 401]),
                              (4, [True, False, 0, -1, 257, 20.0, float('nan'), None, '20']),
                              (5, [True, 0, 257, 20.0, float('inf'), None])):
            for value in values:
                args = self.args()
                args[index] = value
                with self.subTest(index=index, value=repr(value)[:50]):
                    self.assertIsNone(motion_envelope(*args))
        for field in ('cell', 'target'):
            for value in (None, [True, 8], [8.0, 8], [float('nan'), 8], [8], [8, 8, 8], {'x': 8, 'y': 8}):
                args = self.args()
                args[0][field] = value
                self.assertIsNone(motion_envelope(*args))
        for value in (True, -1, 65536, 0.0, float('nan'), None, '0'):
            args = self.args()
            args[3][399] = value  # Validate metadata even outside the square.
            self.assertIsNone(motion_envelope(*args))

    def test_detached_immutable_result_and_no_input_writes(self):
        args = self.args()
        original = copy.deepcopy(args)
        result = motion_envelope(*args)
        self.assertEqual(args, original)
        with self.assertRaises(FrozenInstanceError):
            result.bound = 0
        with self.assertRaises(TypeError):
            result.cell[0] = 12
        args[0]['cell'][0] = 12
        args[1][0] = 19
        args[2][0] = 1
        args[3][0] = 100
        self.assertEqual((result.cell, result.target, result.destination), ((8, 8), (12, 8), (14, 8)))

    def test_time_and_local_reached_cannot_forge_stationarity(self):
        args = self.args()
        args[0].update(deadline=0, elapsed=999999, rtt=0, reached=True, arrival=True)
        result = motion_envelope(*args)
        self.assertEqual(result.cell, (8, 8))
        self.assertEqual(result.target, (12, 8))
        args[0]['target'] = [8, 8]
        self.assertIsNone(motion_envelope(*args))

    def test_destination_is_a_cell_not_a_moving_target_record(self):
        # The caller must reject moving monsters BEFORE extracting a cell;
        # geometry cannot infer target stationarity from a bare destination.
        args = self.args()
        args[1] = dict(cell=[14, 8], target=[15, 8])
        self.assertIsNone(motion_envelope(*args))


if __name__ == '__main__':
    unittest.main()
