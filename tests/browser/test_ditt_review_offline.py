"""Synthetic 115 review through the ordinary windows. No network or assets transferred."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, close, SOURCE


def verify(page, out, report):
    seed(page)
    page.set_default_timeout(3200)
    page.evaluate("""()=>{
      const w=worldPreview.liveWorld;
      Object.assign(w.player,{type:0,level:31});
      Object.assign(w,{quests:{115:1},pets_snapshot_complete:true});
      w.pets['1:19']={slot:19,storage:1,generation:111,level:1,variant:1,resource:488};
      questActionUI.paint();
      const npc={id:6,key:'5:6',kind:5,cell:[152,47],resource:269,entry_generation:29};
      const state={world:{...w,map:'057',entities:{'5:6':npc}},npc_capabilities:{269:{open:true,choices:[3,12,22]}}};
      window.reviewPosts=[];
      window.mentorTest=()=>{
        npcUI.sync(state);
        worldPreview.live.post=async(path,body)=>{reviewPosts.push({path,body})};
      };
      window.reviewReply=id=>{
        const dialog={resource:269,npc:6,request_id:'fixture',revision:id,text:'带着你的1级红蝙蝠龙再来找我吧',
         text_encoding_valid:true,options:[{id,text:id===12?'给你1级红蝙蝠龙':'合成测试选项',text_encoding_valid:true}]};
        npcUI.sync({...state,npc_session:{dialog}});
      };
    }""")
    for i, (width, height) in enumerate(VIEWPORTS):
        page.set_viewport_size(dict(width=width, height=height))
        page.keyboard.press('q')
        page.locator('#quest-journal [data-quest="115"]').click()
        note = page.locator('#quest-journal figure figcaption')
        assert note.is_visible() and '26 级及以上' in note.inner_text(), note.inner_text()
        assert '当前 1 级，待复活' in note.inner_text(), note.inner_text()
        page.screenshot(path=out/f'log-{width}.png')
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          window.savedDittPets=w.pets;
          w.pets={'0:2':{...w.pets['1:19'],storage:0,slot:2,variant:0,level:26}};
          questActionUI.paint();
        }""")
        assert '口袋达标 0 只' in note.inner_text() and '出战槽 3，当前 26 级。请先收回' in note.inner_text()
        page.screenshot(path=out/f'active-{width}.png')
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          w.pets={'1:19':{...w.pets['0:2'],storage:1,slot:19,generation:113}};
          questActionUI.paint();
        }""")
        assert '达标 1 只。当前 26 级' in note.inner_text() and '出战槽' not in note.inner_text()
        page.evaluate('worldPreview.liveWorld.pets=savedDittPets;questActionUI.paint()')
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          w.pets['1:18']={...w.pets['1:19'],slot:18,generation:112,level:26};
          questActionUI.paint();
        }""")
        assert '达标 1 只' in note.inner_text() and '全部同种宠物' in note.inner_text()
        page.screenshot(path=out/f'duplicate-{width}.png')
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          w.quests={143:1};
          w.pets['1:18'].resource=w.pets['1:19'].resource=61;
          questActionUI.paint();
        }""")
        blocked = page.locator('#quest-routes button', has_text='核对宠物口袋')
        assert blocked.is_visible() and blocked.is_disabled()
        assert '全部达Q拉' in note.inner_text()
        page.screenshot(path=out/f'guild-{width}.png')
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          w.quests={115:1};
          w.pets['1:19'].resource=488;
          delete w.pets['1:18'];
          questActionUI.paint();
        }""")
        page.keyboard.press('Escape')
        front(page, 'npc-panel')
        page.evaluate('mentorTest()')
        page.locator('#npc-list').select_option('5:6')
        assert '不会交宠' in page.locator('#npc-coverage').inner_text()
        page.locator('#npc-open').click()
        posts = page.evaluate('reviewPosts')
        assert len(posts) == i+1 and posts[-1]['path'] == '/api/npc/open'
        body = posts[-1]['body']
        assert body['npc_generation'] == 29 and body['expected_resource'] == 269 and 'choice' not in body
        for choice in (3, 12, 22):
            page.evaluate('reviewReply', choice)
            option = page.locator('#npc-options button')
            option.hover()
            assert option.is_disabled()
            hint = page.locator('#npc-route-hint')
            assert '26 级' in hint.inner_text() and hint.evaluate('h=>h.scrollHeight<=h.clientHeight')
            assert ('移除全部同种口袋宠' in hint.inner_text()) == (choice == 12)
            page.locator('#npc-close').click(trial=True)
            assert page.evaluate('()=>!scrollY&&document.documentElement.scrollHeight<=innerHeight')
            if choice == 12:
                page.screenshot(path=out/f'dialog-{width}.png')
        assert page.evaluate('reviewPosts.length') == i+1
        page.evaluate('mentorTest()')
        close(page, 'npc-panel')
        report['checks'].append(f'{width}x{height} journal, deployed and recalled dragon, duplicate pet warnings for 115/143, read, disabled options and close hit-test')
    report.update(synthetic=True, live=False)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'ditt-review-', (__file__, SOURCE,
        'tests/browser/test_world_shell_offline.py', 'docs/evidence/t716-pet-heal-actual02/report.json'), verify))
