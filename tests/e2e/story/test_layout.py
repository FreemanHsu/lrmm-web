"""Require the actual control hit targets at every recorded size."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tests.e2e.story import layout


class Geometry(unittest.TestCase):
    def test_map_and_follow(self):
        common = dict(action='story direction', cid='7', number=145, zone='059')
        rows = [dict(common, width=w, height=h, state=0, npc='农场主', cell=[91, 112],
                     choices=['059', '057', '059'], text='追踪 · 水果外卖 · 059 农场主') for w, h in layout.SIZES]
        layout.directions(rows, '7', False)
        rows.append(dict(common, width=1360, height=920, state=1, npc='水果商贩', cell=[189, 80],
                         choices=['063', '057', '063'], text='追踪 · 水果外卖 · 063 水果商贩'))
        layout.directions(rows, '7', True)
        for change in [dict(cid='8'), dict(choices=['063', '057', '057']), dict(state=True),
                       dict(text=rows[0]['text']), dict(cell=[91, 112]), dict(npc='农场主')]:
            with self.subTest(change=change), self.assertRaises(AssertionError):
                layout.directions(rows[:-1]+[dict(rows[-1], **change)], '7', True)

    def test_all_controls(self):
        sizes = [(part, *size) for size in layout.SIZES for part in ('index', 'card')]
        sizes += [('confirm', *size) for size in layout.SIZES]
        rows = [
            dict(action='story viewport', cid='7', part=part, width=w, height=h,
                 controls=[dict(id=name, rect=[7, 9, 43, 25], hit=True, enabled=True)
                           for name in layout.BUTTONS[part]],
                 blocks=[dict(id=name, client=171, scroll=171, height=68, readable=True)
                         for name in layout.BLOCKS[part]]) for part, w, h in sizes]
        layout.verify(rows, '7')
        covered = deepcopy(rows)
        locate, = [v for v in covered[0]['controls'] if v['id'] == '#quest-locate']
        locate['hit'] = False
        with self.assertRaises(AssertionError):
            layout.verify(covered, '7')
        with self.assertRaises(AssertionError):
            layout.verify(rows[1:], '7')
        for i, section, patch in [(0, 'controls', dict(hit=False)), (1, 'blocks', dict(readable=False)),
                                  (2, 'controls', dict(enabled=False)), (6, 'controls', dict(rect=[0, 3, 450, 12])),
                                  (8, 'blocks', dict(scroll=199))]:
            broken = deepcopy(rows)
            broken[i][section][0].update(patch)
            with self.subTest(index=i), self.assertRaises(AssertionError):
                layout.verify(broken, '7')


if __name__ == '__main__':
    unittest.main()
