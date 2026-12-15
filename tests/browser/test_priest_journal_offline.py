"""Verify read-only priest sheets and log changes on the normal panel, offline."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, close, SOURCE


def verify(page, out, report):
    seed(page)
    page.set_default_timeout(3500)
    book = page.locator('#quest-journal')
    note = book.locator('figcaption')
    image = book.locator('img')
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          w.quests={104:1};
          questActionUI.paint();
        }""")
        front(page,'quest-panel')
        assert book.locator('button').count()==1 and not book.locator('[data-quest="109"]').count()
        page.evaluate("""()=>{
          worldPreview.liveWorld.quests={109:1,110:1,111:1,112:1,113:1};
          questActionUI.paint();
        }""")
        assert book.locator('button').count()==5
        for q,label in enumerate(['20 级，标题写 30 级','运动猫','斯凯波','翁克来斯','风特思'],109):
            book.locator(f'[data-quest="{q}"]').click()
            assert image.get_attribute('src')==f'quest-journal/{q}.png'
            assert image.evaluate('async el=>{await el.decode();return el.naturalWidth===305&&el.naturalHeight===252}')
            text = note.inner_text()
            assert label in text and '暂不开放交付' in text and '奖励随机' in text,text
            assert not book.locator('figure :is(button,a,input,select)').count()
            note.scroll_into_view_if_needed()
            assert note.evaluate("""el=>{
              const c=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
              return c.left>=p.left&&c.right<=p.right+1&&c.top>=p.top&&c.bottom<=p.bottom+1&&
                     c.bottom<=innerHeight&&el.scrollWidth<=el.clientWidth+1&&!scrollY
            }""")
            page.screenshot(path=out/f'priest-{q}-{width}.png')
            report['checks'].append(f'{width}x{height} sheet {q}, read-only notice in panel')
        page.evaluate('()=>{worldPreview.liveWorld.quests[113]=2;questActionUI.paint()}')
        assert '随机奖励需另核' in note.inner_text(),note.inner_text()
        page.evaluate('()=>{delete worldPreview.liveWorld.quests[113];questActionUI.paint()}')
        assert not book.locator('[data-quest="113"]').count()
        assert '随机奖励需另核' not in book.inner_text()
        close(page,'quest-panel')
    report.update(synthetic=True,live=False)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'priest-journal-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','docs/evidence/t716-pet-heal-actual02/report.json'),verify))
