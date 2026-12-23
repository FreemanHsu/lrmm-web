"""No browser, service, account, credential or database access."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests.e2e.client.lab import ROOT
from server.contract.entry import verify
from .main import audit, delta, hero, installed_scripts, ui


class EntryTest(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT/'web/index.html').read_text()

    def test_actual_entry(self):
        generated = json.loads((ROOT/'assets-manifest.json').read_text())
        for src in verify(self.html):
            self.assertTrue(src in generated or (ROOT/'web'/src).is_file(), src)

    def test_rejects_missing_duplicate_and_reordered_scripts(self):
        for broken in (self.html.replace("<script src='src/world/avatar.js' defer></script>", ""),
                       self.html.replace("src='src/world/navigation.js' defer", "src='src/world/navigation.js' async"),
                       self.html.replace("href='styles/game.css'", "href='missing.css'"),
                       self.html.replace("src='src/ui/entry.js'", "src='missing.js'"),
                       self.html.replace("src='src/gameplay/assist.js'", "src='src/gameplay/panel.js'"),
                       self.html.replace("src='src/ui/entry.js'", "src='src/core/connection.js'").replace(
                           "src='src/core/connection.js'", "src='src/ui/entry.js'", 1)):
            with self.assertRaises(AssertionError):
                verify(broken)

    def test_signed_flat_entry_does_not_relax_current_contract(self):
        old = json.loads((ROOT/'tests/fixtures/client/flat-entry.json').read_text())
        html = ''.join(f"<link rel='stylesheet' href='{path}'>" for path in old['styles'])
        html += ''.join(f"<script src='{path}' defer></script>" for path in old['scripts'])
        with TemporaryDirectory() as tmp:
            self.assertEqual(installed_scripts(Path(tmp), html), old['scripts'])
            with self.assertRaises(AssertionError):
                installed_scripts(Path(tmp), html.replace(" defer", " async", 1))
        with self.assertRaises(AssertionError):
            installed_scripts(ROOT/'web', html)

    def test_hero_and_funds(self):
        c = dict(id='1', name=ui.NAMES[3], slot=0, template='3', type=3, head=605,
                 map='057', cell=[91,110], entry_layer=254, content_version=2,
                 level=1, experience='0', gold='1000', stats=dict(str=5,dex=5,aim=5,luck=6,hp=100,mp=50))
        hero(c, 3, '1', 1000)
        for change in (dict(slot=1),dict(content_version=1),dict(head=8569),dict(gold='2000')):
            with self.assertRaises(AssertionError):
                hero({**c, **change}, 3, '1', 1000)
        before = dict(accounts=2, characters=0, active=0, gold=0, bank=0)
        after = dict(before, characters=4, gold=4000)
        self.assertEqual(delta(before, after)['gold'], 4000)
        for change in (dict(active=1), dict(gold=5000), dict(bank=1), dict(characters=5)):
            with self.assertRaises(AssertionError):
                delta(before, {**after, **change})

    def test_no_mutation_checks(self):
        s = dict(epoch=1, selection_id=1, phase='online', ready=True, entry_generation=1,
                 receipts=[], characters=[], world=dict(player=dict(gold='0'), game=dict(version=1)))
        self.assertEqual(audit(s), audit(dict(s, last_event_id=3)))
        for change in (dict(epoch=2),dict(entry_generation=2),dict(receipts=[dict(request_id='x')]),
                       dict(world=dict(player=dict(gold='1'), game=dict(version=1)))):
            self.assertNotEqual(audit(s), audit({**s, **change}))


if __name__ == '__main__':
    unittest.main()
