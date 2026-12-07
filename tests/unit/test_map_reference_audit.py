"""Synthetic-only coverage of the read-only map dependency auditor."""
import _paths
from contextlib import redirect_stderr
import importlib.util
import io
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from audit_map_references import Auditor, AuditError, container, main, xmp_envelope

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('t281_fixture', ROOT / 'tests/fixtures/t281-map-reference-audit/make_fixture.py')
fixture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fixture)


class MapReferenceAuditTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'data'
        fixture.write(self.root)

    def scan(self):
        return Auditor(self.root).run()

    def write(self, name, data):
        (self.root / name).write_bytes(data)

    def test_complete_minimal_and_deterministic(self):
        report = self.scan()
        self.assertEqual(report, self.scan())
        self.assertEqual(report['summary']['map_count'], 1)
        self.assertEqual(report['summary']['object_count'], 1)
        m = report['maps'][0]
        self.assertEqual(m['renderer_parser']['status'], 'parsed')
        self.assertEqual(m['objects'][0]['initial_frames'][0]['frame'], 0)
        self.assertEqual(len(m['source']['sha256']), 64)
        self.assertEqual(report['containers']['objects/ob001.an']['frames'][0]['dimensions'], [1, 1])

    def test_checked_in_synthetic_files_match_builders(self):
        folder = ROOT / 'tests/fixtures/t281-map-reference-audit/data'
        for relative in ('map/001.xmp', 'objects/ob001.ina', 'objects/ob001.an', 'tile/1.tile'):
            self.assertEqual((folder / relative).read_bytes(), (self.root / relative).read_bytes())
        self.assertEqual(Auditor(folder).run(), self.scan())

    def test_all_actual_entries_not_registry_or_case_filtered(self):
        self.write('map/999.XMP', fixture.xmp())
        self.assertEqual([m['map_id'] for m in self.scan()['maps']], ['001', '999'])
        self.assertEqual(self.scan()['summary']['registered_maps'], [])

    def test_native_ob_mapping_resolves_decimal_resource(self):
        self.write('map/001.xmp', fixture.xmp(b'ob00001.XSR'))
        m = self.scan()['maps'][0]
        self.assertEqual(m['status'], 'inventoried')
        self.assertEqual(m['renderer_parser']['status'], 'parsed')
        self.assertEqual(m['objects'][0]['mapping'], 'native_type8_decimal_mapping')
        self.assertEqual(m['objects'][0]['resource'], 'ob001')
        self.assertEqual(m['objects'][0]['status'], 'references_in_bounds')

    def test_missing_dependencies_are_not_bounds_success(self):
        (self.root / 'objects/ob001.an').unlink()
        (self.root / 'tile/1.tile').unlink()
        r = self.scan()
        self.assertEqual(r['summary']['file_status']['missing'], 2)
        self.assertIsNone(r['maps'][0]['ground']['invalid_refs'])
        self.assertEqual(r['maps'][0]['objects'][0]['status'], 'invalid_or_unresolved_frames')

    def test_missing_ina(self):
        (self.root / 'objects/ob001.ina').unlink()
        self.assertEqual(self.scan()['maps'][0]['objects'][0]['status'], 'ina_unavailable')

    def test_invalid_name_index_and_unsafe_name(self):
        for raw, status in [(fixture.xmp(ref=1), 'name_index_out_of_bounds'),
                            (fixture.xmp(b'../../bad.xsr'), 'unsupported_resource_name')]:
            with self.subTest(status=status):
                self.write('map/001.xmp', raw)
                self.assertEqual(self.scan()['maps'][0]['objects'][0]['status'], status)

    def test_action_and_step_out_of_bounds(self):
        for args, status in [({'action': 1}, 'missing_action'), ({'step': 1}, 'step_out_of_bounds')]:
            self.write('map/001.xmp', fixture.xmp(**args))
            self.assertEqual(self.scan()['maps'][0]['objects'][0]['status'], status)

    def test_negative_and_large_frame_refs(self):
        for frame in (-1, 2):
            self.write('objects/ob001.ina', fixture.ina(frame=frame))
            r = self.scan()
            self.assertEqual(r['resources']['ob001']['invalid_frame_references'], 1)
            self.assertEqual(r['maps'][0]['objects'][0]['status'], 'invalid_or_unresolved_frames')

    def test_full_action_steps_checked_beyond_initial(self):
        self.write('objects/ob001.ina', fixture.ina(second_frame=9))
        r = self.scan()
        self.assertEqual(r['maps'][0]['objects'][0]['status'], 'references_in_bounds')
        self.assertEqual(r['resources']['ob001']['invalid_frame_references'], 1)
        self.assertEqual(r['summary']['offline_research_candidates'], [])

    def test_full_directions_resolve_failure_not_global_parse_failure(self):
        self.write('objects/ob001.ina', fixture.ina(directions=2, banks=1))
        r = self.scan()['resources']['ob001']
        self.assertEqual(r['status'], 'parsed')
        self.assertEqual(r['invalid_frame_references'], 1)
        self.assertIn('Cannot reflect', r['actions'][0]['steps'][0]['layers'][0]['directions'][1]['error'])

    def test_multilayer_and_named_an_checked(self):
        self.write('objects/ob001.ina', fixture.ina(layers=2, names=['ob001', 'other']))
        r = self.scan()
        self.assertIn('unsupported_layer_configuration', r['resources']['ob001']['issues'])
        self.assertEqual(r['files']['objects/other.an']['status'], 'missing')
        self.assertEqual(len(r['resources']['ob001']['actions'][0]['steps'][0]['layers']), 2)

    def test_unsafe_ina_name_never_read(self):
        self.write('objects/ob001.ina', fixture.ina(names=['../secret']))
        r = self.scan()
        self.assertIn('unsafe_or_unsupported_layer_name:0', r['resources']['ob001']['issues'])
        self.assertFalse(any('secret' in name for name in r['files']))

    def test_secondary_tail_and_unknown_header_are_unresolved(self):
        self.write('map/001.xmp', fixture.xmp(secondary=3, tail=b'unknown', flag=2))
        m = self.scan()['maps'][0]
        self.assertEqual(set(m['issues']), {'secondary_set_unresolved', 'unparsed_xmp_tail', 'unsupported_header_flag'})
        self.assertEqual(m['tail']['bytes'], 7)
        self.assertEqual(m['renderer_parser']['status'], 'parse_failure')

    def test_xmp_every_prefix_truncation_fails_without_public_parse(self):
        data = fixture.xmp()
        for cut in range(len(data)):
            with self.subTest(cut=cut), self.assertRaises((AuditError, struct.error)):
                xmp_envelope(data[:cut])
        self.write('map/001.xmp', data[:41] + struct.pack('<I', 0xffffffff))
        with patch('audit_map_references.parse_map', side_effect=AssertionError('must preflight')):
            self.assertEqual(self.scan()['maps'][0]['status'], 'envelope_failure')

    def test_ina_an_tile_truncation_recorded(self):
        for name, data in [('objects/ob001.ina', fixture.ina()), ('objects/ob001.an', fixture.an()), ('tile/1.tile', fixture.tile())]:
            with self.subTest(name=name):
                self.write(name, data[:-1])
                report = self.scan()
                record = report['resources']['ob001'] if name.endswith('.ina') else report['containers'][name]
                self.assertEqual(record['status'], 'parse_failure')
                self.write(name, data)

    def test_empty_an_frame_and_container_trailing_bytes(self):
        self.assertTrue(container(struct.pack('<IH', 1, 30000), 'an')['frames'][0]['empty'])
        for kind, raw in [('an', fixture.an()), ('tile', fixture.tile())]:
            for data in (raw + b'X', raw[:-1], struct.pack('<I', 0xffffffff)):
                with self.assertRaises(AuditError):
                    container(data, kind)

    def test_marked_container_bounds_do_not_imply_map_rendering_support(self):
        payload = b'\0\0'
        raw = struct.pack('<IHhhHHI', 1, 0x7531, -256, -128, 0, 0, len(payload)) + payload
        self.write('objects/ob001.an', raw)
        report = self.scan()
        item = report['containers']['objects/ob001.an']
        self.assertEqual(item['status'], 'container_valid')
        self.assertEqual(item['renderer_profile'], 'marked_requires_placement_validation')
        self.assertEqual(item['frames'][0]['dimensions'], [0, 0])
        self.assertFalse(item['frames'][0]['empty'])
        self.assertIn('marked_requires_placement_validation', report['resources']['ob001']['issues'])
        self.assertEqual(report['summary']['offline_research_candidates'], [])

    def test_ground_frame_out_of_bounds(self):
        raw = bytearray(fixture.xmp())
        struct.pack_into('<H', raw, 21 + 3 * 5 + 3, 9)
        self.write('map/001.xmp', raw)
        self.assertEqual(self.scan()['maps'][0]['ground']['invalid_refs'], [9])

    def test_symlink_dependency_rejected(self):
        p = self.root / 'objects/ob001.an'
        p.unlink()
        p.symlink_to(self.root / 'objects/ob001.ina')
        self.assertEqual(self.scan()['files']['objects/ob001.an']['status'], 'symlink_rejected')

    def test_unused_name_table_dependency_is_inventoried(self):
        raw = fixture.xmp()
        # Replace the sole object count and remove its record, retaining its declared name.
        self.write('map/001.xmp', raw[:61] + struct.pack('<I', 0))
        r = self.scan()
        self.assertEqual(r['maps'][0]['declared_resources'][0]['object_references'], 0)
        self.assertIn('ob001', r['resources'])

    def test_cli_refuses_source_output_and_overwrite(self):
        for output in (self.root / 'report.json', self.root / 'map/001.xmp'):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(['--data-root', str(self.root), '--output', str(output)])
        output = Path(self.temp.name) / 'report.json'
        output.write_text('keep')
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(['--data-root', str(self.root), '--output', str(output)])
        self.assertEqual(output.read_text(), 'keep')

    def test_import_never_reads_config_or_imports_decode(self):
        code = '''
import builtins, sys
sys.path.insert(0, sys.argv[1])
def deny(event, args):
    if event == 'open' and ('config.local' in str(args[0]) or str(args[0]).endswith('/decode.py')):
        raise AssertionError(args[0])
    if event in ('os.mkdir', 'socket.connect', 'socket.bind'):
        raise AssertionError(event)
sys.addaudithook(deny)
import audit_map_references
assert 'decode' not in sys.modules and 'PIL' not in sys.modules
'''
        result = subprocess.run([sys.executable, '-B', '-c', code, str(ROOT / 'tools')], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
