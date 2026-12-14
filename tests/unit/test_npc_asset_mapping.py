import _paths
import importlib.util
import unittest
from build_npc_assets import npc_key, parse_npc, source_references, VERIFIED, FRONTIER_NPCS, build_npc_assets
from protocol import crypt, TABLE


class NpcMappingTests(unittest.TestCase):
    def test_namespaced_identity_and_reviewed_scope(self):
        self.assertEqual(npc_key(383), 'npc:383')
        self.assertEqual(VERIFIED[383]['sprite'], 28)
        self.assertEqual(set(VERIFIED)-set(FRONTIER_NPCS), {9,10,16,17,18,19,28,29,32,33,38,39,57,58,60,66,70,77,80,84,89,90,91,201,207,210,217,220,223,250,251,256,260,263,265,267,269,270,271,300,377,383,686,742,963,978,981,1152,1577})
        for resource, sprite, menu in ((58,2,2),(60,10,2),(66,68,2),(217,24,51),(220,24,51),(250,24,51),(263,24,51),(270,24,51)):
            self.assertEqual((VERIFIED[resource]['sprite'], VERIFIED[resource]['menu_type']), (sprite,menu))
        for resource in (16,17,28):
            self.assertEqual(npc_key(resource), f'npc:{resource}')
            self.assertEqual((VERIFIED[resource]['sprite'], VERIFIED[resource]['menu_type']), (3,4))
        for bad in [True, 0, -1, '383', 10000]:
            with self.assertRaises(ValueError):
                npc_key(bad)
        for resource in (384,1348,1420):
            with self.assertRaisesRegex(ValueError, 'Unreviewed'):
                build_npc_assets('/does-not-exist', '/tmp/npc-not-written', [resource])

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

    def test_type4_multiline_header_keeps_name_and_type(self):
        row = '28\t恢复宠物\t3\t5\t0\t4\t1\r\n正文\t\t\t\t\t\t\r\n恢复宠物@合成\t\t\t\t\t\t\r\n'
        meta = parse_npc(crypt(row.encode('gb18030'),123,TABLE[500]),28)
        self.assertEqual((meta['resource'],meta['sprite'],meta['menu_type'],meta['body_count']), (28,3,4,1))
        self.assertEqual(meta['name'], '恢复宠物')
        self.assertEqual(meta['loop_delay_flag'], 5)

    def test_multiline_rejects_missing_extra_or_malformed_rows(self):
        header = '28\t恢复宠物\t3\t5\t0\t4\t1\r\n'
        text = '正文\t\t\t\t\t\t\r\n'
        for row in ('', header, header+text, header+text*3,
                    header+text+'菜单\tBAD\t\t\t\t\t\r\n',
                    header.replace('\t4\t1', '\t51\t1')+text*2,
                    header.replace('\t4\t1', '\t2\t1')+text*2):
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse_npc(crypt(row.encode('gb18030'),123,TABLE[500]),28)

    def test_service_layouts_are_exact_and_do_not_accept_other_type2_or3_npcs(self):
        cases = ((84, 3, 4, ['正文','正文','','正文','正文','菜单'], [7]*6),
                 (90, 2, 2, ['正文','正文','菜单'], [1,6,7]))
        for resource, kind, count, texts, widths in cases:
            header = f'{resource}\t名字\t4\t5\t0\t{kind}\t{count}\r\n'
            rows = [text+'\t'*(width-1) for text,width in zip(texts,widths)]
            valid = header+'\r\n'.join(rows)+'\r\n'
            encode = lambda text: crypt(text.encode('gb18030'),123,TABLE[500])
            self.assertEqual(parse_npc(encode(valid),resource)['menu_type'],kind)
            mutations = [header+'\r\n'.join(rows[:-1]), valid+'额外\t\t\t\t\t\t\r\n',
                         valid.replace('菜单','菜单\tBAD'), valid.replace('正文','正文\t',1),
                         valid.replace(f'\t{kind}\t{count}', f'\t{kind}\t{count+1}',1),
                         valid.replace(str(resource)+'\t','85\t',1)]
            if resource == 84:
                mutations.append(valid.replace('\r\n'+rows[2]+'\r\n','\r\n',1))
            for text in mutations:
                with self.subTest(resource=resource,text=text), self.assertRaises(ValueError):
                    parse_npc(encode(text),resource if not text.startswith('85\t') else 85)

    def test_map003_exact_art_layouts_do_not_expand_service_shapes(self):
        encode = lambda text: crypt(text.encode('gb18030'),123,TABLE[500])
        for resource, kind, count, rows in ((38,8,1,2),(963,1,6,6)):
            header = f'{resource}\t名字\t5\t5\t0\t{kind}\t{count}\r\n'
            body = '正文'+'\t'*6+'\r\n'
            valid = header+body*rows
            self.assertEqual(parse_npc(encode(valid),resource)['body_count'],count)
            for text in (header+body*(rows-1), header+body*(rows+1),
                         valid.replace('正文','',1), valid.replace('正文','正文\tBAD',1),
                         valid.replace(f'\t{kind}\t{count}',f'\t{kind}\t{count+1}',1)):
                with self.subTest(resource=resource,text=text), self.assertRaises(ValueError):
                    parse_npc(encode(text),resource)
            other = 37 if resource == 38 else 960
            with self.assertRaisesRegex(ValueError,'Unsupported'):
                parse_npc(encode(valid.replace(str(resource)+'\t',str(other)+'\t',1)),other)
            if resource == 963:
                # N0962 is now displayable, but never with N0963's substituted body.
                with self.assertRaisesRegex(ValueError, 'Changed frontier NPC art source'):
                    parse_npc(encode(valid.replace('963\t', '962\t', 1)), 962)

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
