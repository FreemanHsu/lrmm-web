"""Offline normal windows, synthetic 111 contact and read-only quest receipts."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, close, SOURCE


def verify(page, out, report):
    seed(page)
    page.set_default_timeout(4000)
    book = page.locator('#quest-journal')
    note = book.locator('figcaption')
    report['cases'] = []
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        page.evaluate("""()=>{
          const w=worldPreview.liveWorld;
          w.quests_snapshot_complete=true;w.quests={165:1,166:1,167:1};
          w.inventory.pocket={65:{slot:65,item:4361,count:10},66:{slot:66,item:4362,count:10}};
          questActionUI.paint();
        }""")
        front(page, 'quest-panel')
        for q, label in enumerate(('布迈的沃普','仅一类达标','剩余时间未知'),165):
            book.locator(f'[data-quest="{q}"]').click()
            image=book.locator('img')
            assert image.get_attribute('src')==f'quest-journal/{q}.png'
            assert image.evaluate('async el=>{await el.decode();return el.naturalWidth===305&&el.naturalHeight===252}')
            assert label in note.inner_text()
            assert not book.locator('figure :is(button,a,input,select)').count()
            note.scroll_into_view_if_needed()
            assert note.evaluate("""el=>{
              const c=el.getBoundingClientRect(),p=el.closest('.play-panel').getBoundingClientRect();
              return c.left>=p.left-1&&c.right<=p.right+1&&c.top>=p.top-1&&c.bottom<=p.bottom+1&&
                     c.bottom<=innerHeight&&el.scrollWidth<=el.clientWidth+1&&!scrollY
            }""")
            page.screenshot(path=out/f'{width}-{q}.png')
            if q==166:
                page.evaluate("()=>{worldPreview.liveWorld.inventory.pocket[66].count=20;questActionUI.paint()}")
                assert '20/20' in note.inner_text() and '仅一类' not in note.inner_text()
        close(page,'quest-panel')
        front(page,'npc-panel')
        assert '沃普' in page.locator('#daily-destination option[value="friendship"]').inner_text()
        page.evaluate("""()=>{
          window.sentQuestions=[];
          npcUI.v.live.post=async(path,body)=>sentQuestions.push([path,body.choice]);
          window.mockContact=choice=>{
            const key='5:5',npc={id:5,key,kind:5,cell:[154,106],resource:271,entry_generation:9};
            const list=choice===34?[[32,'是的，找到了'],[33,'没有'],[34,'任务信息']]:[[22,'一定']];
            const dialog={resource:271,npc:5,request_id:'ask',revision:4,
              text:choice===34?'你找到了所有的碎片了吗？':'我给你友谊的信物，如果你收集10个迷之碎片和20个神秘碎片。怎么样？你想试试吗？',
              speaker_generation:9,inquiry_choices:choice===34?[34]:[],text_encoding_valid:true,
              options:list.map(([id,text])=>({id,text,text_encoding_valid:true}))};
            npcUI.world={...npcUI.world,map:'111',entities:{[key]:npc}};
            npcUI.capabilities={271:{open:true,choices:[2,3,12,34]}};
            npcUI.selected=key;
            npcUI.event({type:'npc_session',state:{dialog},result:{status:'received',request_id:'ask'}});
            npcUI.paint();
          };
          mockContact(34);
        }""")
        buttons = page.locator('#npc-options button')
        assert page.locator('#npc-name').inner_text()=='沃普', 'speaker'
        assert buttons.count()==3 and buttons.first.is_disabled() and buttons.nth(1).is_disabled(), 'menu'
        assert buttons.last.is_enabled(), page.locator('#npc-status').inner_text()
        buttons.last.hover()
        page.screenshot(path=out/f'{width}-question.png')
        buttons.last.focus()
        page.keyboard.down('Space')
        page.evaluate("""()=>{
          npcUI.world.entities['5:5'].entry_generation++;
          npcUI.paint()
        }""")
        page.keyboard.up('Space')
        assert not page.evaluate('sentQuestions')
        page.evaluate('mockContact(34)')
        buttons.last.click()
        assert page.evaluate('sentQuestions')==[['/api/npc/select',34]]
        page.evaluate('mockContact(22)')
        assert buttons.count()==1 and buttons.first.is_disabled()
        assert '未开放' in page.locator('#npc-status').inner_text()
        page.screenshot(path=out/f'{width}-blocked.png')
        assert page.evaluate('sentQuestions.length===1&&!scrollY')
        page.evaluate("""()=>{
          const npc={id:8,key:'5:8',kind:5,cell:[133,89],resource:281,entry_generation:10};
          npcUI.world={...npcUI.world,entities:{[npc.key]:npc}};
          npcUI.selected=npc.key;
          const dialog={resource:281,npc:8,request_id:'ride',revision:5,
            speaker_generation:10,text:'莫纳斯',text_encoding_valid:true,options:[]};
          npcUI.event({type:'npc_session',state:{dialog},result:{status:'received',request_id:'ride'}});
          npcUI.paint();
        }""")
        assert page.locator('#npc-name').inner_text()=='莫纳斯', 'return speaker'
        portrait=page.locator('#npc-figure')
        # The native dialog shows just the title. Verify its sprite source
        # independently of whether the current layout displays a portrait.
        assert page.locator('#npc-name').is_visible() and portrait.evaluate("""async el=>{
          const url=el.style.backgroundImage;
          if(!url.includes('npc/383.png'))return false;
          const image=new Image();
          image.src=url.slice(5,-2);
          await image.decode();
          return image.naturalWidth>0&&image.naturalHeight>0;
        }""")
        page.screenshot(path=out/f'{width}-return.png')
        page.evaluate("""()=>{
          npcUI.event({type:'npc_session',state:{dialog:null},result:{status:'closed',request_id:'ride'}})
        }""")
        close(page,'npc-panel')
        report['cases'].append(dict(viewport=[width,height], inquiry=34, blocked=[22,32,33]))
    report.update(synthetic=True, player_time_seconds=0)


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output,'friendship-',(__file__,SOURCE,
        'tests/browser/test_world_shell_offline.py','docs/evidence/t716-pet-heal-actual02/report.json'),verify))
