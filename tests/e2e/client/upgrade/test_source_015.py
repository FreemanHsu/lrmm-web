"""Offline publication compatibility. Never open a profile or start a service."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .. import lab
from ..calendarcheck import rules
from ..extension import build
from ..source_catalog import HEAD_CONTENT, prior_edition, source_catalog
from .run import PINS


class Source015(unittest.TestCase):
    def test_pinned_recovery_tools(self):
        for name, expected in PINS.items():
            if name.startswith('acceptance/v010/recovery/'):
                self.assertEqual(lab.digest(lab.ROOT/'server'/name), expected, name)

    def test_publication_boundary(self):
        current = source_catalog()
        prior = prior_edition(current)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            path = folder/'prior.json'
            path.write_bytes((json.dumps(prior, ensure_ascii=False, indent=2)+'\n').encode())
            self.assertEqual(lab.digest(path), PINS['content/v010.json'])
            diff = json.loads(build.go('run', './cmd/catalog', str(path)))
            self.assertEqual(diff, dict(before=prior['counts'], after=current['counts'],
                                        changed=['companions', 'encounters', 'extension', 'homes', 'market', 'pace', 'passages', 'quests', 'save_profile', 'story', 'town'], **{'from':lab.CONTENT, 'to':HEAD_CONTENT}))
            self.assertEqual(dict(diff['before'], encounters=8052, monsters=320, pets=298, recipes=130, items=447, quests=94), diff['after'])
            # Observations of the historical package still require its exact pin.
            with self.assertRaises(AssertionError):
                rules.book()
            with patch.object(rules, 'CAT', path):
                self.assertEqual(rules.book()[1]['cell'], [89, 108])
            self.assertEqual(rules.source_book()[1]['cell'], [163, 89])

            virtual = lab.ROOT/'server/internal/release/source_015_test.go'
            self.assertFalse(virtual.exists())
            overlay = folder/'overlay.json'
            source = Path(__file__).with_name('source_015.go.in')
            overlay.write_text(json.dumps({'Replace': {str(virtual):str(source)}}))
            output = build.go('test', '-mod=readonly', '-count=1', '-v', '-overlay', str(overlay),
                              '-run', '^TestSourceUpgrade015$', './internal/release',
                              '-args', '-prior-015', str(path))
            self.assertIn(b'--- PASS: TestSourceUpgrade015 ', output)
            self.assertFalse(virtual.exists())

    def test_reject_undeclared_change(self):
        pub = source_catalog()
        pub['catalog']['quests'][0]['xp'] += 1
        with self.assertRaises(AssertionError):
            prior_edition(pub)
