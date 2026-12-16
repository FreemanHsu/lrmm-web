"""Read-only log and live counts in the ordinary task window, using synthetic state."""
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
          w.quests={2:2,9:1,120:1,169:1};
          Object.assign(w.player,{type:1,level:8});
          Object.assign(w.inventory.pocket[0],{item:338,count:2});
          Object.assign(w.inventory.pocket[1],{item:369,count:1});
          questActionUI.paint();
        }""")
        front(page,'quest-panel')
        assert book.locator('button').count()==4
        assert not book.locator('[data-quest="3"]').count()
        book.locator('[data-quest="2"]').click()
        assert '未列入' not in note.inner_text()
        page.evaluate('()=>{delete worldPreview.liveWorld.quests[9];questActionUI.paint()}')
        assert '「树之诅咒」未列入' in note.inner_text(),note.inner_text()
        assert '尚未核实占卜师的位置' in note.inner_text()
        assert '掉落线索' not in note.inner_text() and not note.locator('button,a').count()
        note.scroll_into_view_if_needed()
        assert note.evaluate('n=>n.scrollWidth<=n.clientWidth+1 && !scrollY')
        page.screenshot(path=out/f'tree-handoff-{width}.png')
        page.evaluate('()=>{worldPreview.liveWorld.quests[9]=1;questActionUI.paint()}')
        for q,first,next_text,change in (
            (9,'绞纱 ×2','绞纱 ×4','w.inventory.pocket[0].count=4'),
            (120,'当前 8 级','当前 10 级','w.player.level=10'),
            (169,'药水 0 / 1','药水 1 / 1','w.inventory.pocket[1].item=8019')):
            book.locator(f'[data-quest="{q}"]').click()
            assert image.get_attribute('src')==f'quest-journal/{q}.png'
            assert image.evaluate('async el=>{await el.decode();window.oldSheet=el;return el.naturalWidth===305&&el.naturalHeight===252}')
            assert first in note.inner_text(),note.inner_text()
            page.evaluate('()=>{const w=worldPreview.liveWorld;'+change+';questActionUI.paint()}')
            assert image.evaluate('el=>el===oldSheet')
            assert next_text in note.inner_text(),note.inner_text()
            note.scroll_into_view_if_needed()
            assert note.evaluate("""el=>{
              const c=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
              return c.left>=p.left&&c.right<=p.right+1&&c.top>=p.top&&c.bottom<=p.bottom+1&&
                     c.bottom<=innerHeight&&el.scrollWidth<=el.clientWidth+1
            }""")
            if q==9:
                assert '卡奥斯宝盒 ×0' in note.inner_text() and '绞纱（338）' in note.inner_text()
                assert '木牌怪' not in note.inner_text()
                page.evaluate("()=>{worldPreview.liveWorld.inventory.pocket[1].item=178;questActionUI.paint()}")
                assert '古德草原（021），另见狂风地牢（247）' in note.inner_text()
                assert '木牌怪' in note.inner_text() and '可见' not in note.inner_text()
                assert image.evaluate('el=>el===oldSheet')
                page.screenshot(path=out/f'tree-{width}.png')
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          w.quests={2:2,3:1,4:2,5:1,6:2,11:1,12:2};
          questActionUI.paint();
        }""")
        assert book.locator('button').count()==7
        book.locator('[data-quest="2"]').click()
        assert '可在任务簿查看' in note.inner_text() and '未列入' not in note.inner_text()
        for q,award in ((3,'5 个自由点'),(4,'3000 GP'),(5,'5 个自由点'),
                        (6,'5000 GP'),(11,'10000 GP'),(12,'5 个自由点')):
            book.locator(f'[data-quest="{q}"]').click()
            assert image.evaluate('async el=>{await el.decode();return el.naturalWidth===305}')
            assert '未启用图示的 '+award in note.inner_text()
            assert ('背包持有' in note.inner_text())==(q in (3,5,11))
            assert ('掉落线索' in note.inner_text())==(q in (3,5,11))
            if q==3:
                assert note.inner_text().count('马吉利塔西海岸（006）')==1
                assert note.inner_text().count('小丑怪、望远镜晃晃')==3
                page.screenshot(path=out/f'fruit-{width}.png')
        ids=[*range(189,199),*range(212,216)]
        page.evaluate("""ids=>{
          const w=worldPreview.liveWorld;
          w.quests=Object.fromEntries(ids.map(id=>[id,1]));
          w.player.level=95;
          w.inventory.pocket=Object.fromEntries([8622,8622,8623,8624,8633].map((item,slot)=>
              [slot,{slot,item,count:slot+1}]));
          questActionUI.paint();
        }""",ids)
        assert book.locator('button').count()==14
        for q in ids:
            book.locator(f'[data-quest="{q}"]').click()
            assert image.get_attribute('src')==f'quest-journal/{q}.png'
            assert image.evaluate('async el=>{await el.decode();window.oldSheet=el;return el.naturalWidth===305&&el.naturalHeight===252}')
            if q<=192:
                assert '扣 10 个' in note.inner_text() and '未核实独立击杀' in note.inner_text()
            elif q<=198:
                assert ('原矿' if q<=194 else '结晶体') in note.inner_text()
            else:
                assert '交付条件待核对' in note.inner_text() and '背包持有' not in note.inner_text()
            if q in (189,193,198):
                before,after,edit={
                  189:('持有 3 / 10','持有 6 / 10','w.inventory.pocket[0].count=4'),
                  193:('当前 95 级','当前 96 级','w.player.level=96'),
                  198:('土黄 5','土黄 40','w.inventory.pocket[4].count=40')
                }[q]
                assert before in note.inner_text(),note.inner_text()
                page.evaluate('()=>{const w=worldPreview.liveWorld;'+edit+';questActionUI.paint()}')
                assert after in note.inner_text() and image.evaluate('el=>el===oldSheet')
            note.scroll_into_view_if_needed()
            assert note.evaluate("""el=>{
                const r=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
                return r.left>=p.left&&r.right<=p.right+1&&r.bottom<=p.bottom+1&&
                       r.top>=p.top&&r.bottom<=innerHeight&&!scrollY&&el.scrollWidth<=el.clientWidth+1
            }"""),(width,q)
            if q in (189,193,198,215):
                page.screenshot(path=out/f'stones-{q}-{width}.png')
        report['checks'].append(f'{width}x{height} 14 stone sheets, level, split stacks, item grade, unverified tasks')
        page.evaluate('()=>{worldPreview.liveWorld.quests_snapshot_complete=false;questActionUI.paint()}')
        assert book.is_hidden()
        page.evaluate('()=>{worldPreview.liveWorld.quests_snapshot_complete=true;questActionUI.paint()}')
        assert book.is_visible()
        close(page,'quest-panel')
        assert not page.evaluate('__offlineForbidden')
        report['checks'].append(f'{width}x{height} original sheets, inventory, level, six inactive awards, hidden incomplete log, no API')
    report.update(synthetic=True,live=False)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'tree-journal-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','docs/evidence/t716-pet-heal-actual02/report.json'),verify))
