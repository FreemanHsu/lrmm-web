"""T327 independent byte oracle and one targeted 057 rebuild, no research imports."""
import _paths
from _map_catalog import check_export
import sys
from collections import Counter
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import build_world
import map_region_assets as legacy
import map_registered_regions as regions

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'var/t327'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def byte_oracle(data):
    """Sequential reader, independent of parse_map, manifest and REGION_FIELDS."""
    source = io.BytesIO(data)
    def number(size, signed=False):
        raw = source.read(size)
        if len(raw) != size:
            raise AssertionError('oracle short read')
        return int.from_bytes(raw, 'little', signed=signed)
    header = [number(1), number(4), number(4), number(4), number(4), number(2), number(2)]
    source.seek(header[3] * header[4] * 5, 1)
    names = number(4)
    source.seek(names * 16, 1)
    objects = number(4)
    source.seek(objects * 34, 1)
    offset = source.tell()
    count = number(1)
    ordered = []
    for _ in range(count):
        ordered.append(dict(label=number(2, True), xmin=number(2, True), xmax=number(2, True),
                            ymin=number(2, True), ymax=number(2, True)))
    background_offset = source.tell()
    background = number(1)
    return dict(offset=offset, regions=ordered, background_offset=background_offset,
                background=background, suffix=source.read())


class RegisteredRegionsReviewAssets(unittest.TestCase):
    def test_original_oracle_drift_and_targeted_057_build(self):
        loaded_before = set(sys.modules)
        self.assertIn('LRMM_CLIENT_ROOT', os.environ)
        self.assertIn('LRMM_CONFIG', os.environ)
        self.assertFalse(Path(os.environ['LRMM_CONFIG']).exists())
        root = Path(os.environ['LRMM_CLIENT_ROOT']) / 'data'
        OUT.mkdir(parents=True, exist_ok=True)
        source = {f'map/{mid}.xmp': (root/f'map/{mid}.xmp').read_bytes()
                  for mid in ('057', '111', '112', '130', '176')}
        source['script/map.sct'] = (root/'script/map.sct').read_bytes()
        cipher = bytes(json.loads((REPO/'gateway/cipher-table.json').read_bytes()))
        # Equivalent cipher expressed as a precomputed repeating 256-byte key.
        key = bytes(v ^ cipher[247] ^ cipher[500] for v in cipher[::-2])
        plain = bytes(value ^ key[index % 256] for index, value in enumerate(source['script/map.sct']))
        self.assertEqual(digest(plain), legacy.SCT_PLAIN_SHA256)
        report = {'scope': 'independent original byte oracle plus one 057 optional build',
                  'source_sha256': {p: digest(data) for p, data in source.items()}, 'maps': {}}
        manifest = json.loads(regions.MANIFEST.read_bytes())
        for mid, count in (('057', 5), ('111', 3), ('112', 8), ('130', 6)):
            data = source[f'map/{mid}.xmp']
            oracle = byte_oracle(data)
            parsed = build_world.parse_map(data)
            calls = []
            def read(path):
                calls.append(path)
                return source[path]
            result = regions.prepare(mid, data, parsed, read, profile=regions.PROFILE)
            self.assertEqual(calls, ['script/map.sct'])
            self.assertEqual(result['ordered_regions'], oracle['regions'])
            self.assertEqual(len(oracle['regions']), count)
            self.assertEqual(result['tail']['offset'], oracle['offset'])
            self.assertEqual(result['tail']['background_offset'], oracle['background_offset'])
            self.assertEqual(type(result['tail']['background_byte']), int)
            self.assertEqual(result['tail']['background_byte'], oracle['background'])
            self.assertEqual(bytes.fromhex(result['tail']['suffix_hex']), oracle['suffix'])
            self.assertEqual(result['tail']['suffix_sha256'], digest(oracle['suffix']))
            self.assertEqual(result['tail']['suffix_bytes'], 108 if mid == '057' else 0)
            lines = plain.splitlines(keepends=True)
            matching = [(i, line) for i, line in enumerate(lines) if line.startswith(str(int(mid)).encode()+b'\t')]
            self.assertEqual(len(matching), 1)
            i, row = matching[0]
            self.assertEqual(manifest['maps'][mid]['sct_row'],
                             dict(line=i+1, offset=sum(map(len, lines[:i])), hex=row.hex()))
            self.assertEqual(row.rstrip(b'\r\n').split(b'\t')[5], b'0')
            self.assertEqual(result['static_label'], 0)
            for at in (0, 21, oracle['offset'], oracle['background_offset'], len(data)-1):
                changed = data[:at] + bytes([data[at] ^ 1]) + data[at+1:]
                with self.assertRaisesRegex(ValueError, 'source identity'):
                    regions.prepare(mid, changed, parsed, lambda _: self.fail('drift read SCT'), profile=regions.PROFILE)
            report['maps'][mid] = result
        for at in (0, 1228, len(source['script/map.sct'])-1):
            sct = source['script/map.sct']
            changed = sct[:at] + bytes([sct[at] ^ 1]) + sct[at+1:]
            with self.assertRaisesRegex(ValueError, 'SCT source identity'):
                regions.prepare('057', source['map/057.xmp'], build_world.parse_map(source['map/057.xmp']),
                                lambda _: changed, profile=regions.PROFILE)
        old = legacy.prepare('176', source['map/176.xmp'], build_world.parse_map(source['map/176.xmp']),
                             source.__getitem__, profile=legacy.PROFILE)
        archived = json.loads((REPO/'docs/evidence/t322-root-verification/assets.json').read_text())
        self.assertEqual(old, archived['metadata'])
        report['legacy_176_metadata_matches'] = True
        original_read = Path.read_bytes
        reads = Counter()
        def audited_read(path):
            self.assertNotIn('research_', str(path))
            self.assertNotIn('/tests/fixtures/', str(path))
            data = original_read(path)
            if path.is_relative_to(root):
                rel = str(path.relative_to(root))
                reads[rel] += 1
                if rel in ('map/057.xmp', 'script/map.sct'):
                    self.assertEqual(reads[rel], 1, 'validated source re-read')
                previous = report['source_sha256'].setdefault(rel, digest(data))
                self.assertEqual(previous, digest(data))
            return data
        with patch.object(Path, 'read_bytes', audited_read), contextlib.redirect_stdout(io.StringIO()):
            world = build_world.build('057', output_dir=OUT/'optional-057', region_profile=regions.PROFILE)
        self.assertEqual(reads['map/057.xmp'], 1)
        self.assertEqual(reads['script/map.sct'], 1)
        self.assertEqual(world['region_metadata'], report['maps']['057'])
        validation = json.loads((OUT/'optional-057/world-validation.json').read_text())
        self.assertEqual(validation['unparsed_tail_bytes'], 108)
        self.assertEqual(validation['region_metadata']['tail']['background_byte'], 9)
        self.assertEqual(validation['region_metadata'], world['region_metadata'])
        report['build_source_reads'] = dict(reads)
        report['output_sha256'] = {p.name: digest(p.read_bytes()) for p in sorted((OUT/'optional-057').iterdir())}
        root_report = json.loads((REPO/'docs/evidence/t326-root-verification/assets.json').read_text())
        expected = root_report['maps']['057']['output_sha256']
        self.assertEqual(set(report['output_sha256']), set(expected))
        for name, sha in expected.items():
            check_export(self, name, (OUT/'optional-057'/name).read_bytes(), sha,
                         'e2d4b2a2a8f49d6618032d96892cac2f480d0a62')
        after = {p: digest((root/p).read_bytes()) for p in report['source_sha256']}
        self.assertEqual(after, report['source_sha256'])
        report['sources_unchanged'] = True
        self.assertFalse(any(name.startswith('research_') for name in set(sys.modules) - loaded_before))
        (OUT/'review-report.json').write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2)+'\n')


if __name__ == '__main__':
    unittest.main()
