"""Exercise the pinned minimap with both combat windows open, without a server."""
import sys

from experience_controls import SOURCE, front, close
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed


def drag_title(page, panel, left):
    box = panel.locator('.window-title').bounding_box()
    start = panel.bounding_box()['x']
    page.mouse.move(box['x']+12, box['y']+16)
    page.mouse.down()
    page.mouse.move(box['x']+12+left-start, box['y']+16, steps=9)
    page.mouse.up()
    assert abs(panel.bounding_box()['x']-left) <= 1


def verify(page, out, report):
    seed(page)
    toggle = page.locator('#minimap-toggle')
    mini = page.locator('#minimap-panel')
    combat = page.locator('#command-panel')
    skills = page.locator('#skills-panel')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        initial = mini.is_visible()
        front(page, 'command-panel')
        front(page, 'skills-panel')
        for expected in (not initial, initial):
            page.keyboard.press('n')
            assert mini.is_visible() == expected
            assert toggle.get_attribute('aria-expanded') == str(expected).lower()
            assert skills.get_attribute('data-front') is not None
        start = combat.bounding_box()['x']
        drag_title(page, combat, 300)
        for expected in (not initial, initial):
            toggle.click(timeout=2000)
            assert mini.is_visible() == expected
            assert combat.is_visible() and skills.is_visible()
            assert abs(combat.bounding_box()['x']-300) <= 1
            assert page.evaluate('scrollY') == 0
        page.screenshot(path=out/f'{width}-drag.png')
        drag_title(page, combat, start)
        close(page, 'command-panel')
        assert skills.is_visible()
        toggle.click(timeout=2000)
        assert mini.is_visible() != initial
        toggle.click(timeout=2000)
        assert mini.is_visible() == initial
        close(page, 'skills-panel')
        report['checks'].append(f'{width}x{height} keyboard, drag, fold, pointer')


if __name__ == '__main__':
    raise SystemExit(run_page(sys.argv[1], 'minimap-stack-',
                              ('tests/browser/test_minimap_stack_offline.py', SOURCE,
                               'tests/browser/test_world_shell_offline.py',
                               'docs/evidence/t716-pet-heal-actual02/report.json'), verify))
