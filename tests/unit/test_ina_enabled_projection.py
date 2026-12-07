"""Pure profile gate and finite original-machine-code evidence checks."""
import _paths
import hashlib
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from ina import FormatError, parse_ina_bytes
from ina_enabled_projection import PROFILE, load_map_ina, project_ob138_enabled
from audit_map_references import Auditor
from build_world import build

EVIDENCE = Path(__file__).resolve().parents[2]/'docs/evidence/t295-map-resource-gaps.json'


class EnabledProjectionTest(unittest.TestCase):
    def test_unknown_profile_rejected_before_io(self):
        for call in (lambda: load_map_ina('ob138', b'', b'', profile='other'),
                     lambda: Auditor('/missing', ina_profile='other'),
                     lambda: build('057', ina_profile='other')):
            with self.assertRaisesRegex(FormatError, 'Unknown'):
                call()

    def test_identity_gate_and_default_strict(self):
        for data in (b'', bytes(4600), struct.pack('<I', 0x10000002)+bytes(4596)):
            with self.assertRaisesRegex(FormatError, 'identity'):
                project_ob138_enabled(data, bytes(554158))
        with patch('ina_enabled_projection.project_ob138_enabled', side_effect=AssertionError('not routed')):
            for profile, name in ((None, 'ob138'), (PROFILE, 'ob362'), (PROFILE, 'other')):
                with self.assertRaises(FormatError):
                    load_map_ina(name, b'', b'', profile=profile)

    def test_strict_parser_still_requires_disabled_tail(self):
        header = struct.pack('<I', 0x10000001)+bytes([1])+bytes(7)+bytes(400)
        header += struct.pack('<8I2I8I', *([1]+[0]*7+[1, 1]+[0]*8))
        full = header+struct.pack('<IIi5h', 0, 1, 0, *([-1]*5))+bytes(64)
        self.assertEqual(len(parse_ina_bytes(full)['actions'][0]['steps'][0]['layers']), 8)
        for missing in (1, 12, 56, 57):
            with self.assertRaises(FormatError):
                parse_ina_bytes(full[:-missing])

    def test_finite_native_fixture_and_control_flow(self):
        raw = EVIDENCE.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), '8b236de5676ce9dfea00d8dcceb644108e4eea47de56b9838ca2e227b820480f')
        fixture = json.loads(raw)
        windows = fixture['native_windows']
        self.assertEqual((len(windows), sum(w['bytes'] for w in windows)), (13, 1157))
        def at(va, size):
            for w in windows:
                start = int(w['start_va'], 16)
                if start <= va and va+size <= start+w['bytes']:
                    return bytes.fromhex(w['hex'])[va-start:va-start+size]
            self.fail(f'uncovered address {va:x}')
        for w in windows:
            b = bytes.fromhex(w['hex'])
            self.assertEqual(len(b), w['bytes'])
            self.assertEqual(hashlib.sha256(b).hexdigest(), w['sha256'])
        # Zero the allocated step memory: xor eax,eax; rep stosd, then rep stosb.
        self.assertEqual(at(0x45b51a, 4), bytes.fromhex('33c0f3ab'))
        self.assertEqual(at(0x45b523, 2), bytes.fromhex('f3aa'))
        # Enabled-only AN loading: test byte [eax+1], jump to next layer.
        self.assertEqual(at(0x45b686, 7), bytes.fromhex('8a480184c97418'))
        # Search starts at physical layer0, compares order before advancing.
        self.assertEqual(at(0x45b904, 9), bytes.fromhex('33ed0fbe383bf9740e'))
        self.assertEqual(at(0x45b934, 5), bytes.fromhex('8a480184c9'))
        # fread target is real relative call, not a guessed zero-fill contract.
        for va in (0x45b57c, 0x45b59e, 0x45b5a9, 0x45b5f2):
            call = at(va, 5)
            self.assertEqual(call[0], 0xe8)
            self.assertEqual(va+5+struct.unpack('<i', call[1:])[0], 0x4f8cce)


if __name__ == '__main__':
    unittest.main()
