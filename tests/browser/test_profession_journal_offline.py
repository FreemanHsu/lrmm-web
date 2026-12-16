"""Quest captions, server-only rows and item updates. Synthetic state, no services."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, close, SOURCE


def verify(page, out, report):
    seed(page)
    page.set_default_timeout(3500)
    book = page.locator('#quest-journal')
    image, note = book.locator('img'), book.locator('figcaption')
    page.evaluate("""()=>{
      const w=worldPreview.liveWorld;
      w.inventory.pocket=Object.fromEntries([178,178,4428,4411,106,4442,4420,4421,4423,4422,179,180,180].map(
        (item,slot)=>[slot,{...w.inventory.pocket[0],slot,item,count:slot===4?5:1}]));
      w.pets={'1:1':{storage:1,slot:1,resource:490,level:65,generation:9201}};
      w.pets_snapshot_complete=true;
      window.journalSeed=(type,quests)=>{
        Object.assign(w.player,{type,level:50});w.quests=quests;
        w.pets['1:1'].level=65;w.inventory.pocket[4].count=5;questActionUI.paint();
      };
      window.journalEdit=key=>{
        if(key==='pet')w.pets['1:1'].level=66;
        if(key==='stale')w.pets_snapshot_complete=false;
        if(key==='fresh')w.pets_snapshot_complete=true;
        if(key==='bag')w.inventory.pocket[4].count=10;
        if(key==='role')w.player.type=1;
        if(key==='closed')w.quests[136]=2;
        if(key==='partial')w.quests_snapshot_complete=false;
        if(key==='full')w.quests_snapshot_complete=true;
        questActionUI.paint();
      };
    }""")
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        page.evaluate("journalSeed(0,{114:1,117:1,118:1,119:1})")
        front(page,'quest-panel')
        seen=[]
        for role,ids in ((0,[114,117,118,119]),(1,[122,123,124,125]),(2,[128,129,130,131]),
                         (3,[132,133,134,135,136,137]),(3,[106,107,139,140,142,143,145,146])):
            quests={str(i):2 if i in (106,132) else 1 for i in ids}
            page.evaluate('([type,log])=>journalSeed(type,log)',[role,quests])
            assert book.locator('button').count()==len(ids)
            for q in ids:
                button=book.locator(f'[data-quest="{q}"]')
                button.click()
                assert button.get_attribute('aria-pressed')=='true'
                assert image.get_attribute('src')==f'quest-journal/{q}.png'
                assert image.evaluate("""async el=>{await el.decode();window.sheetBefore=el;
                    return el.naturalWidth===305&&el.naturalHeight===252}""")
                text=note.inner_text()
                if q in (106,107):
                    assert '背包槽 · 项链 0、1，腰带 10，戒指 11、12' in text
                    assert '脚本将请求扣除 5 件' in text and '未开放交付' in text
                    for source,key,slot in ((12,79,79),(79,79,12),(79,80,80),(80,12,12)):
                        page.evaluate("""([source,key,slot])=>{
                          const pocket=worldPreview.liveWorld.inventory.pocket,row=pocket[source];
                          delete pocket[source];
                          pocket[key]={...row,slot};
                          questActionUI.paint();
                        }""",[source,key,slot])
                        assert image.evaluate('el=>el===window.sheetBefore')
                        detail=note.inner_text()
                        if key==slot==79:
                            assert detail==text.replace('戒指 11、12','戒指 11、79')
                        elif key==12:
                            assert detail==text
                        else:
                            assert '待同步' in detail and '背包槽' not in detail and '请求扣除' not in detail
                    assert not book.locator('button:not([data-quest])').count()
                if q in (114,117,118,119,122,123,124,125,128,129,130,131,134,135,136,137):
                    assert '只读' in text and '未开放交付' in text
                for token in {
                    106:['日志已完成','请保留三类圣物的全部物品','背包保留 · 祝福项链 ×2、女神的腰带 ×1、精灵的戒指 ×2'],107:['15 点奖励未启用','项链 ×2'],114:['115 开始'],117:['红蝙蝠龙 ×0'],
                    122:['白色荒野（167，65）','4428） 1 / 1'],124:['三种宠物'],131:['印章(5) 1 / 5'],
                    132:['已完成'],133:['输入装置 1 / 2'],135:['呀呀鸟之翼 0 / 1'],
                    136:['钢铁 5 / 10'],140:['熟的香柚 1 / 10'],142:['被封印的箱子 1 / 1'],
                    143:['永久移除'],145:['记录冲突'],146:['记录冲突']}.get(q,[]):
                    assert token in text,(q,text)
                note.scroll_into_view_if_needed()
                assert note.evaluate("""el=>{
                  const r=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
                  return r.left>=p.left&&r.right<=p.right+1&&r.bottom<=p.bottom+1&&r.top>=p.top&&
                    r.bottom<=innerHeight&&!scrollY&&el.scrollWidth<=el.clientWidth+1&&
                    document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el;
                }"""),(width,q)
                if q in (106,107,124,131,136,146):
                    page.screenshot(path=out/f'{width}-{q}.png')
                if q==131:
                    assert text.count('蓝龙的王冠 · 蓝龙')==1 and '象牙海岸（112），另见希南的秘密通道（181）' in text
                if q==135:
                    assert text.count('掉落线索 · 双子峡谷（036）')==1 and '苏夫来克的部品 · 苏夫来克' in text and '苏夫来克之手 · 苏夫来克' in text
                if q==136:
                    assert '白色荒野（035）' in text and '钢铁 · 伊夫来克' in text
                if q==117:
                    for key,token in [('pet','红蝙蝠龙 ×1'),('stale','名单待同步'),('fresh','红蝙蝠龙 ×1')]:
                        page.evaluate('key=>journalEdit(key)',key)
                        assert token in note.inner_text() and image.evaluate('el=>el===sheetBefore')
                if q==136:
                    for key,token in [('bag','钢铁 10 / 10'),('role','核对角色类型')]:
                        page.evaluate('key=>journalEdit(key)',key)
                        if key=='bag':
                            assert '钢铁 · 伊夫来克' not in note.inner_text() and '铁 · 伊夫来克' in note.inner_text()
                        assert token in note.inner_text() and image.evaluate('el=>el===sheetBefore')
                    page.evaluate('([type,log])=>journalSeed(type,log)',[role,quests])
                    page.evaluate("journalEdit('closed')")
                    assert '日志已完成' in note.inner_text() and '背包持有' not in note.inner_text()
                seen.append(q)
        page.evaluate("journalSeed(3,{145:1})")
        route = page.locator('#quest-routes button')
        status = page.locator('#quest-action-status')
        assert route.is_enabled() and '水果商贩' in route.inner_text(), route.all_inner_texts()
        old = route.element_handle()
        previous = page.locator('#daily-destination').input_value()
        route.focus()
        page.keyboard.down('Space')
        try:
            page.evaluate("journalSeed(3,{145:1,146:1})")
        finally:
            page.keyboard.up('Space')
        assert route.is_disabled() and '暂停交付' in route.inner_text()
        assert '任务记录冲突' in note.inner_text() and '暂停交付' in status.inner_text()
        assert '水果箱子 ×1、10年的克拉卡斯果实 ×0' in note.inner_text()
        assert '送至黑尔斯波' not in status.inner_text()
        old.evaluate('el=>el.click()')
        assert page.locator('#daily-destination').input_value()==previous
        assert not page.locator('#npc-panel').is_visible()
        route.scroll_into_view_if_needed()
        page.screenshot(path=out/f'{width}x{height}-fruit-conflict.png')
        page.evaluate("journalSeed(3,{145:2,146:1})")
        assert route.is_disabled() and '找克拉卡斯的叶子' in page.locator('#quest-routes').inner_text()
        box=book.locator('[data-quest="145"]')
        assert '日志完成 · 待核' in box.inner_text()
        assert '进行中 · 待核' in book.locator('[data-quest="146"]').inner_text()
        box.click()
        assert '暂停交付' in note.inner_text() and '8000' in note.inner_text()
        page.evaluate("""()=>{
          window.fruitSheet=document.querySelector('#quest-journal img');
          const bag=worldPreview.liveWorld.inventory.pocket;
          for(const [slot,item] of [[13,4424],[14,4425],[79,4426]])
            bag[slot]={...bag[8],slot,item};
          questActionUI.paint();
        }""")
        assert image.evaluate('el=>el===window.fruitSheet')
        assert '水果箱子 ×1、10年的克拉卡斯果实 ×1' in note.inner_text()
        assert '水果外卖日志已完成' not in status.inner_text()
        note.scroll_into_view_if_needed()
        page.screenshot(path=out/f'{width}x{height}-fruit-log.png')
        page.evaluate("""()=>{
          const bag=worldPreview.liveWorld.inventory.pocket;
          for(const slot of [13,14,79])delete bag[slot];
          questActionUI.paint();
        }""")
        assert '10年的克拉卡斯果实 ×0' in note.inner_text()
        page.evaluate("journalSeed(3,{146:1})")
        assert book.locator('button').count()==1 and '叶子' in note.inner_text()
        assert route.is_disabled() and '暂停交付' in route.inner_text()
        page.evaluate("journalSeed(3,{145:2,146:2})")
        assert route.count()==0 and '记录冲突' in note.inner_text()
        page.evaluate("journalSeed(3,{145:1})")
        page.evaluate("""()=>{
          worldPreview.liveWorld.inventory.pocket[8].duration=1;
          questActionUI.paint();
        }""")
        assert route.is_disabled() and '核对背包' in route.inner_text()
        assert '普通水果箱子' in note.inner_text() and '送至黑尔斯波' not in status.inner_text()
        page.evaluate("""()=>{
          worldPreview.liveWorld.inventory.pocket[8].duration=0;
          questActionUI.paint();
        }""")
        assert route.is_enabled() and '交给' in note.inner_text()
        page.evaluate("journalEdit('partial')")
        assert book.is_hidden()
        page.evaluate("journalEdit('full')")
        assert book.is_visible() and not page.evaluate('__offlineForbidden')
        close(page,'quest-panel')
        report['checks'].append(dict(width=width,height=height,quests=seen))
    report.update(synthetic=True,live=False)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'profession-journal-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','docs/evidence/t716-pet-heal-actual02/report.json'),verify))
