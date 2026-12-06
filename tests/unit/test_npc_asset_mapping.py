import _paths
import importlib.util
import unittest
from build_npc_assets import npc_key, parse_npc, source_references, VERIFIED, build_npc_assets
from protocol import crypt, TABLE


class NpcMappingTests(unittest.TestCase):
    def test_namespaced_identity_and_reviewed_scope(self):
        self.assertEqual(npc_key(383), 'npc:383')
        self.assertEqual(VERIFIED[383]['sprite'], 28)
        self.assertEqual(set(VERIFIED), {383})
        for bad in [True, 0, -1, '383', 10000]:
            with self.assertRaises(ValueError):
                npc_key(bad)
        with self.assertRaisesRegex(ValueError, 'Unreviewed'):
            build_npc_assets('/does-not-exist', '/tmp/npc-not-written', [384])

    def test_import_does_not_load_pillow_or_configuration(self):
        # Execute module with an import guard even if the suite already loaded PIL.
        import builtins
        from pathlib import Path
        from unittest.mock import patch
        real_import = builtins.__import__
        def guarded(name, *args, **kwargs):
            if name.split('.')[0] in {'PIL', 'decode', 'settings'}:
                raise AssertionError('Forbidden pure import: ' + name)
            return real_import(name, *args, **kwargs)
        spec = importlib.util.spec_from_file_location('npc_pure_probe', Path(__file__).parents[2]/'tools/build_npc_assets.py')
        with patch('builtins.__import__', side_effect=guarded):
            spec.loader.exec_module(importlib.util.module_from_spec(spec))

    def test_sct_rejects_wrong_identity_or_missing_fields(self):
        for row in ["384\t名字\t28\t5\t0\t51\t0", "383\t名字\t28"]:
            with self.assertRaises(ValueError):
                parse_npc(crypt(row.encode("gb18030"), 123, TABLE[500]), 383)

    def fixture(self):
        layers = [dict(frame=-1, flags=0, raw_aux=[0,0,0], rotation=0, order=[i]*8) for i in range(8)]
        layers[0].update(frame=2, flags=32)
        return dict(directions=8, enabled=[1]+[0]*7, names=['npTest']+['']*7,
                    banks=[5]+[0]*7, strides=[10]+[0]*7,
                    actions=[dict(id=0,direction_offsets=[0]*8,
                                  steps=[dict(offset=496,events=[-1]*5,layers=layers)])])

    def test_original_direction_mirror_and_hidden_layer(self):
        data = self.fixture()
        refs = source_references(data)
        self.assertEqual(refs['0:0'][0]['parts'][0]['frame'], 2)
        self.assertEqual(refs['0:7'][0]['parts'][0]['frame'], 12)
        self.assertTrue(refs['0:7'][0]['parts'][0]['mirror'])
        data['actions'][0]['steps'][0]['layers'][0]['flags'] = 16
        self.assertEqual(source_references(data)['0:0'][0]['parts'], [])

    def test_unsupported_visual_semantics_fail_closed(self):
        for field, value in [('flags', 33), ('raw_aux', [1,0,0])]:
            data = self.fixture()
            data['actions'][0]['steps'][0]['layers'][0][field] = value
            with self.assertRaisesRegex(ValueError, 'Unsupported'):
                source_references(data)
        data = self.fixture()
        data['actions'][0]['steps'][0]['events'][0] = 4
        with self.assertRaisesRegex(ValueError, 'event'):
            source_references(data)


if __name__ == '__main__':
    unittest.main()
