"""Ordinary Q journal on synthetic offline authority, no connected account."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, close, SOURCE


def verify(page, out, report):
    seed(page)
    page.set_default_timeout(3500)
    book=page.locator('#quest-journal')
    image,note=book.locator('img'),book.locator('figcaption')
    select=book.get_by_role('combobox',name='核对凯利合成材料')
    page.evaluate("""()=>{
      const w=worldPreview.liveWorld,base=w.inventory.pocket[0];
      window.kellySeed=()=>{
        w.quests={169:2,170:1};w.quests_snapshot_complete=true;
        w.inventory.pocket=Object.fromEntries([4286,4293,8017,8018,8019,8017].map(
          (item,slot)=>[slot,{...base,slot,item,count:1}]));
        questActionUI.paint();
      };
    }""")
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        page.evaluate('kellySeed()')
        front(page,'quest-panel')
        book.locator('[data-quest="170"]').click()
        assert image.get_attribute('src')=='quest-journal/170.png'
        assert image.evaluate('async el=>{await el.decode();window.kellySheet=el;return el.naturalWidth===305}')
        assert select.locator('option').count()==8
        assert '龙之炎 ×1' in note.inner_text()
        for i,name in enumerate(('龙之炎','暗之魔法书','独角兽之角','天使之翼','昆虫化石','生命之花','鬼魂的宝藏','钢铁之心')):
            select.select_option(index=i)
            text=note.inner_text()
            assert name in text and '小玻璃瓶 ×2' in text and '大玻璃瓶 ×1' in text
            assert ('名称冲突' in text)==(i>=6) and '制作暂未开放' in text
            for item in (select,note):
                item.scroll_into_view_if_needed()
                assert item.evaluate("""el=>{
                  const r=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
                  return r.left>=p.left&&r.right<=p.right+1&&r.bottom<=p.bottom+1&&r.top>=p.top&&
                    r.bottom<=innerHeight&&!scrollY&&el.scrollWidth<=el.clientWidth+1&&
                    document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el;
                }"""),(width,i,text)
            if i in (0,6,7):
                page.screenshot(path=out/f'{width}-{i}.png')
        select.evaluate("""el=>{
          window.oldKelly=el;worldPreview.liveWorld.inventory.pocket[1].count=4;questActionUI.paint();
        }""")
        assert image.evaluate('el=>el===kellySheet')
        assert '钢铁之心 ×4' in note.inner_text() and select.evaluate('el=>el===oldKelly')
        page.evaluate('worldPreview.liveWorld.quests[104]=2;questActionUI.paint()')
        assert '钢铁之心 ×4' in note.inner_text()
        page.evaluate('oldKelly.selectedIndex=0;oldKelly.onchange()')
        assert '钢铁之心 ×4' in note.inner_text()
        page.evaluate('worldPreview.liveWorld.quests_snapshot_complete=false;questActionUI.paint()')
        assert book.is_hidden()
        page.evaluate('kellySeed()')
        assert '龙之炎 ×1' in note.inner_text()
        page.evaluate('delete worldPreview.liveWorld.quests[169];questActionUI.paint()')
        assert select.count()==0 and '玻璃瓶' not in note.inner_text()
        page.evaluate('worldPreview.liveWorld.quests={169:2,170:2};questActionUI.paint()')
        for q in (170,169):
            book.locator(f'[data-quest="{q}"]').click()
            assert '无需再次交药' in note.inner_text() and select.count()==0
        assert not page.evaluate('__offlineForbidden')
        close(page,'quest-panel')
        report['checks'].append(dict(width=width,height=height,families=8,conflicts=2))
    report.update(synthetic=True,live=False)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'kelly-guide-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','docs/evidence/t716-pet-heal-actual02/report.json'),verify))
