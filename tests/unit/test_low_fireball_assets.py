"""T767 output boundaries and staged publication, without original client assets."""
import _paths
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import build_low_fireball_assets as builder
from ina import FormatError


class LowFireballOutputTests(unittest.TestCase):
    def setUp(self):
        base = builder.ROOT / 'var/t767-build/unit'
        base.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.project = self.base / 'project'
        self.publish = self.project / 'web/fireball-low'
        self.isolated = self.project / 'var/t767-build/new'
        self.source = self.base / 'source'
        self.source.mkdir()
        self.pack = dict(profile=builder.PROFILE, source_sha256={}, synthetic=True)
        self.wavs = {f'{number:04}.wav': f'synthetic{number}'.encode() for number in (85, 86, 87)}
        patch = mock.patch.object(builder, 'ROOT', self.project)
        patch.start()
        self.addCleanup(patch.stop)
        patch = mock.patch.object(builder, 'build_pack', side_effect=lambda *a, **k: (copy.deepcopy(self.pack), dict(self.wavs)))
        self.mock_pack = patch.start()
        self.addCleanup(patch.stop)

    def test_scope_existing_symlinks_and_source_overlap_rejected_before_read(self):
        for output in (self.project / 'web/fireball-low/nested', self.project / 'web/other',
                       self.project / 'var/t767-build', self.source / 'new', self.project):
            with self.subTest(output=output), self.assertRaises(FormatError):
                builder.build_low_fireball_assets(self.source, output)
        self.isolated.mkdir(parents=True)
        with self.assertRaisesRegex(FormatError, 'new'):
            builder.build_low_fireball_assets(self.source, self.isolated)
        alias = self.project / 'var/t767-build/alias'
        alias.symlink_to(self.source, target_is_directory=True)
        with self.assertRaisesRegex(FormatError, 'symlink'):
            builder.build_low_fireball_assets(self.source, alias)
        with self.assertRaises(FormatError):
            builder.build_low_fireball_assets(self.source, alias / 'child')
        for source in (self.project, self.publish / 'inside', self.publish):
            with self.subTest(source=source), self.assertRaisesRegex(FormatError, 'overlap'):
                builder.build_low_fireball_assets(source, self.publish)
        self.mock_pack.assert_not_called()

    def test_exact_publish_fixed_files_and_js_last(self):
        builder.build_low_fireball_assets(self.source, self.publish)
        original = {name: (self.publish / name).read_bytes() for name in builder.OUTPUTS}
        unrelated = self.publish / 'untouched'
        unrelated.write_bytes(b'keep')
        replaced = []
        replace = Path.replace

        def record(path, target):
            replaced.append(path.name)
            return replace(path, target)

        with mock.patch.object(Path, 'replace', record):
            builder.build_low_fireball_assets(self.source, self.publish)
        self.assertEqual(replaced, list(builder.OUTPUTS))
        self.assertEqual(replaced[-1], 'low-fireball-assets.js')
        self.assertEqual(original, {name: (self.publish / name).read_bytes() for name in builder.OUTPUTS})
        self.assertEqual(unrelated.read_bytes(), b'keep')
        manifest = json.loads(original['manifest.json'])
        self.assertEqual(manifest['output_sha256'], {name: builder.sha(raw) for name, raw in original.items()
                                                    if name != 'manifest.json'})

    def test_unsafe_publish_entries_rejected_before_read(self):
        self.publish.mkdir(parents=True)
        for name in builder.OUTPUTS:
            file = self.publish / name
            file.symlink_to(self.source / 'missing')
            with self.assertRaisesRegex(FormatError, 'symlink'):
                builder.build_low_fireball_assets(self.source, self.publish)
            file.unlink()
            file.mkdir()
            with self.assertRaisesRegex(FormatError, 'directory'):
                builder.build_low_fireball_assets(self.source, self.publish)
            file.rmdir()
        self.mock_pack.assert_not_called()

    def test_every_staging_failure_keeps_existing_pack_and_no_partial_new_pack(self):
        builder.build_low_fireball_assets(self.source, self.publish)
        original = {name: (self.publish / name).read_bytes() for name in builder.OUTPUTS}
        write = Path.write_bytes
        for failed in builder.OUTPUTS:
            def fail(path, raw):
                if path.name == failed:
                    write(path, raw[:3])
                    raise OSError('injected staged write failure')
                return write(path, raw)
            for output in (self.publish, self.isolated):
                with self.subTest(failed=failed, output=output), mock.patch.object(Path, 'write_bytes', fail):
                    with self.assertRaises(OSError):
                        builder.build_low_fireball_assets(self.source, output)
                self.assertFalse(self.isolated.exists())
                self.assertFalse(list(output.parent.glob('.low-fireball-*')))
                self.assertEqual(original, {name: (self.publish / name).read_bytes() for name in builder.OUTPUTS})

    def test_validation_failure_and_racing_output_do_not_publish(self):
        self.mock_pack.side_effect = FormatError('bad source')
        with self.assertRaises(FormatError):
            builder.build_low_fireball_assets(self.source, self.isolated)
        self.assertFalse(self.isolated.parent.exists())
        def race(*args, **kwargs):
            self.isolated.mkdir(parents=True)
            (self.isolated / 'owned').write_bytes(b'other writer')
            return copy.deepcopy(self.pack), dict(self.wavs)
        self.mock_pack.side_effect = race
        with self.assertRaisesRegex(FormatError, 'appeared'):
            builder.build_low_fireball_assets(self.source, self.isolated)
        self.assertEqual(list(p.name for p in self.isolated.iterdir()), ['owned'])
        self.assertFalse(list(self.isolated.parent.glob('.low-fireball-*')))

    def test_javascript_escapes_html_and_exports_frozen_name(self):
        js = builder.javascript(dict(value='</script>&'))
        self.assertNotIn('</script>', js)
        self.assertNotIn('&', js.split('const pack=', 1)[1].split(';', 1)[0])
        self.assertIn('root.LRMM_LOW_FIREBALL_ASSETS=pack;', js)


if __name__ == '__main__':
    unittest.main()
