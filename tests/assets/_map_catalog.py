"""Independent map registry expectation. Rendering a map does not grant entry."""

REGISTERED_MAPS = frozenset({
    '002', '003', '006', '014', '017', '023', '025', '057',
    '059', '063', '111', '112', '113', '114', '130',
})


def check_export(test, name, raw, historical_sha, revision, *, archived=False):
    """Verify current bytes, then reproduce the earlier catalog stamp in memory."""
    import hashlib
    import json
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    def digest(data):
        return hashlib.sha256(data).hexdigest()

    if archived:
        test.assertEqual(digest(raw), historical_sha, name)
        return
    current_file = json.loads((root / 'assets-manifest.json').read_bytes())['files'][name]
    test.assertEqual({'sha256': digest(raw), 'bytes': len(raw)}, current_file, name)
    if not name.endswith('.png'):
        path = 'tools/map-registered-regions.json'
        current = (root / path).read_bytes()
        previous = subprocess.check_output(['git', 'show', revision + ':' + path], cwd=root)
        now, old = json.loads(current), json.loads(previous)
        current_maps, old_maps = now.pop('maps'), old.pop('maps')
        test.assertEqual(now, old)
        test.assertEqual({k: current_maps[k] for k in old_maps}, old_maps)
        test.assertIn(name.split('/')[1] if name.startswith('maps/') else '057', old_maps)
        stamp = digest(current).encode()
        test.assertEqual(raw.count(stamp), 1, name)
        raw = raw.replace(stamp, digest(previous).encode(), 1)
    test.assertEqual(digest(raw), historical_sha, name)
