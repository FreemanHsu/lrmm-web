"""Check the visible normal F1 route inside a synthetic offline skill page."""
from experience_controls import SOURCE, front, close

SHORTCUT_SOURCES = ('tests/browser/skill_shortcut.py', SOURCE)


def preview_shortcut(page, skill, confirm):
    close(page, 'skills-panel')
    front(page, 'system-panel')
    page.locator('#quickbar-source').select_option(f'skill:{skill}:0')
    page.locator('#quickbar-target').select_option('0')
    page.locator('#quickbar-bind').click()
    close(page, 'system-panel')
    page.locator('#world').focus()
    page.keyboard.press('F1')
    button = page.locator(confirm)
    assert button.is_enabled() and button.evaluate("""el=>{
        const r=el.getBoundingClientRect();
        return !scrollY && document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el;
    }"""), (skill, 'confirmation unreachable')
