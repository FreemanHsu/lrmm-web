"""Offline tests. No browser, player, account or DB is opened."""
import ast
from pathlib import Path
import unittest

from . import run


class DesktopTests(unittest.TestCase):
    def test_layout_exceptions(self):
        metrics = dict(viewport=[1280, 720], box=[0, 0, 30, 26], page=[1280, 720], scroll=[0, 0], hit=True)
        for changes, expected in [
            ({}, []), ({'box': [1270, 400, 30, 40]}, ['clipped']),
            ({'box': [12, 5, 0, 25]}, ['clipped']), ({'hit': False}, ['occluded']),
            ({'page': [1280, 760]}, ['document-scroll']),
            ({'scroll': [0, 4]}, ['document-scroll']), ({'viewport': [1366, 768]}, ['viewport'])]:
            self.assertEqual(run.layout_issues((1280, 720), metrics | changes), expected)

    def test_coverage(self):
        rows = [dict(width=w, scene=s, issues=[]) for w in run.VIEWS for s in run.SCENES]
        self.assertEqual(len(rows), 80)
        self.assertEqual(run.validate(rows, run.VIEWS), [])
        rows[4]['issues'] = ['occluded']
        self.assertEqual(len(run.validate(rows, run.VIEWS)), 1)
        for invalid in [rows[:-1], rows + [rows[-1]], rows[:-1] + [rows[0]]]:
            with self.assertRaises(AssertionError):
                run.validate(invalid, run.VIEWS)

    def test_scene_calls_and_no_direct_commands(self):
        tree = ast.parse(Path(run.__file__).read_text())
        scenes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                self.assertNotIn(node.func.attr, {'post', 'fetch', 'dispatch_event', 'query', 'execute'})
                self.assertNotIn('force', [a.arg for a in node.keywords])
                if node.func.attr == 'mark':
                    self.assertTrue(node.keywords)
                    scenes.append(node.args[1].value)
        self.assertCountEqual(scenes, run.SCENES)

    def test_scoped_origin(self):
        self.assertEqual(run.URL, 'http://[::1]:18974/?mode=remake')
        self.assertEqual(run.VIEWS, {1280: 720, 1366: 768, 1440: 900, 1920: 1080})


if __name__ == '__main__':
    unittest.main()
