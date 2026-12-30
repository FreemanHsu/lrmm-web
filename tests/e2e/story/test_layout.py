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

    @staticmethod
    def sample():
        sizes = [(part, *size) for size in layout.SIZES for part in ('index', 'follow', 'card')]
        sizes += [('confirm', *size) for size in layout.SIZES] + [('follow', 1360, 920)]
        return [
            dict(action='story viewport', cid='7', part=part, width=w, height=h,
                 controls=[dict(id=name, rect=[7, 9+20*i, 43, 25+20*i], hit=True, enabled=name!='#quest-submit')
                           for i, name in enumerate(layout.BUTTONS[part])],
                 neighbors=[dict(id='other-1', rect=[43, 9, 77, 25])] if part == 'follow' else [],
                 blocks=[dict(id=name, client=171, scroll=171, height=68, readable=True)
                         for name in layout.BLOCKS[part]]) for part, w, h in sizes]

    def test_all_controls(self):
        rows = self.sample()
        layout.verify(rows, '7', True)
        layout.verify(rows[:-1], '7', False)
        covered = deepcopy(rows)
        locate, = [v for v in covered[0]['controls'] if v['id'] == '#quest-locate']
        locate['hit'] = False
        with self.assertRaises(AssertionError):
            layout.verify(covered, '7', True)
        for missing in (rows[1:], rows[:-1]):
            with self.assertRaises(AssertionError):
                layout.verify(missing, '7', True)
        for i, section, patch in [(0, 'controls', dict(hit=False)), (2, 'blocks', dict(readable=False)),
                                  (2, 'controls', dict(enabled=False)), (9, 'controls', dict(rect=[0, 3, 450, 12])),
                                  (11, 'blocks', dict(scroll=199)), (1, 'controls', dict(hit=False)),
                                  (1, 'neighbors', dict(rect=[42, 9, 77, 25]))]:
            broken = deepcopy(rows)
            broken[i][section][0].update(patch)
            with self.subTest(index=i), self.assertRaises(AssertionError):
                layout.verify(broken, '7', True)
        for i, row in enumerate(rows):
            for j, control in enumerate(row['controls']):
                with self.subTest(name=control['id'], part=i), self.assertRaises(AssertionError):
                    changed = deepcopy(row)
                    changed['controls'][j]['hit'] = False
                    layout.check(changed)

    def test_disjoint_centers_still_overlap(self):
        row = self.sample()[0]
        controls = {v['id']: v for v in row['controls']}
        left, right = controls['#quest-story'], controls['#quest-locate']
        # The 375px failure. Even if a future hit report claimed both centers
        # succeeded, a geometric overlap or a one-pixel sliver must fail.
        right['rect'] = [264, 451, 324, 474]
        for edge in [323.984375, 265]:
            with self.subTest(edge=edge), self.assertRaises(AssertionError):
                left['rect'] = [229.328125, 451, edge, 474]
                layout.check(row)
        left['rect'] = [229.328125, 451, 264, 474]
        layout.check(row)
        controls['#quest-submit']['enabled'] = True
        with self.assertRaises(AssertionError):
            layout.check(row)
        controls['#quest-submit']['enabled'] = False
        row['neighbors'] = [dict(id='unexpected', rect=[15, 604, 65, 632])]
        with self.assertRaises(AssertionError):
            layout.check(row)


if __name__ == '__main__':
    unittest.main()
