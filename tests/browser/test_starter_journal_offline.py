"""Starter quest sheets are read-only. The scene uses synthetic server rows."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, close, SOURCE


def verify(page, out, report):
    seed(page)
    page.set_default_timeout(4000)
    book = page.locator('#quest-journal')
    note = book.locator('figcaption')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          w.quests_snapshot_complete=true;w.quests={104:1};
          w.inventory.pocket[65]={slot:65,item:8423,count:1};
          delete w.inventory.pocket[66];
          questActionUI.paint();
        }""")
        front(page, 'quest-panel')
        assert book.locator('button').count() == 1 and not book.locator('[data-quest="162"]').count()
        page.evaluate("""()=>{
          worldPreview.liveWorld.quests={161:1,162:1,163:1};questActionUI.paint()
        }""")
        for q, label in enumerate(['购买新手皮甲', '原图要求带回合成宠物', '背包现有 1 枚'], 161):
            row = book.locator(f'[data-quest="{q}"]')
            row.click()
            if q == 162:
                assert '狩猎' in row.inner_text()
            image = book.locator('img')
            assert image.get_attribute('src') == f'quest-journal/{q}.png'
            assert image.evaluate('async el=>{await el.decode();return el.naturalWidth===305&&el.naturalHeight===252}')
            text = note.inner_text()
            assert label in text and '999 枚' in text and '日志不显示个人击杀数' in text, text
            assert not book.locator('figure :is(button,a,input,select)').count()
            note.scroll_into_view_if_needed()
            assert note.evaluate("""el=>{
              const c=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
              return c.left>=p.left-1&&c.right<=p.right+1&&c.top>=p.top-1&&c.bottom<=p.bottom+1&&
                     c.bottom<=innerHeight&&el.scrollWidth<=el.clientWidth+1&&!scrollY
            }""")
            page.screenshot(path=out/f'{q}-{width}.png')
            report['checks'].append(dict(viewport=[width, height], quest=q, read_only=True))
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          w.inventory.pocket[66]={slot:66,item:8423,count:1};questActionUI.paint();
        }""")
        assert '背包现有 2 枚' in note.inner_text()
        book.locator('img').evaluate("el=>el.dispatchEvent(new Event('error'))")
        assert '原版任务页未载入' in book.inner_text() and '999 枚' in note.inner_text()
        assert not book.locator('figure :is(button,a,input,select)').count()
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;w.quests[163]=2;questActionUI.paint();
        }""")
        assert '日志已结束' in note.inner_text() and '999' not in note.inner_text()
        page.evaluate("()=>{worldPreview.liveWorld.quests_snapshot_complete=false;questActionUI.paint()}")
        assert book.is_hidden()
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;w.quests={};w.quests_snapshot_complete=true;questActionUI.paint();
        }""")
        assert book.is_hidden() and not book.locator('button').count()
        close(page, 'quest-panel')
    report.update(synthetic=True, player_time_seconds=0)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'starter-journal-', (__file__, SOURCE,
        'tests/browser/test_world_shell_offline.py', 'docs/evidence/t716-pet-heal-actual02/report.json'), verify))
