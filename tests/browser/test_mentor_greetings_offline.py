"""Offline browser regression for the approach to each mentor and read-only responses."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, close, SOURCE


def verify(page, out, report):
    seed(page)
    page.set_default_timeout(3200)
    page.evaluate("""()=>{
      window.calls=[];
      window.approach=([resource,role,x,y])=>{
        const npc={id:6,key:'5:6',kind:5,cell:[x,y],resource,entry_generation:29};
        const w=worldPreview.liveWorld;
        const state={world:{...w,player:{...w.player,type:role},map:'057',entities:{'5:6':npc}},
          npc_capabilities:{[resource]:{open:true,choices:[2]}}};
        npcUI.sync(state);
        npcUI.setWalking(true);
        worldPreview.live.post=async(path,body)=>{calls.push({path,body})};
        window.reply=()=>{
          const dialog={resource,npc:6,request_id:calls.at(-1).body.request_id,revision:1,text:'初次见面',
           text_encoding_valid:true,options:[{id:2,text:'继续',text_encoding_valid:true}]};
          npcUI.sync({...state,npc_session:{dialog}});
        };
      };
    }""")
    button = page.locator('#npc-open')
    coverage = page.locator('#npc-coverage')
    count = 0
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        front(page, 'npc-panel')
        for resource, role, name, x, y in ((207,1,'波伊',128,86),(265,2,'简',88,131),
                                         (322,1,'芬莉',70,126),(269,1,'迪特',152,47)):
            page.evaluate('approach', [resource, role, x, y])
            page.locator('#npc-list').select_option('5:6')
            button.hover()
            assert button.is_disabled() and '导航结束' in coverage.inner_text()
            page.evaluate('npcUI.setWalking(false)')
            assert page.evaluate('calls.length') == count and button.is_enabled()
            assert '仅限'+name in coverage.inner_text() and '只能查看问候' in coverage.inner_text()
            button.click()
            count += 1
            assert page.evaluate('calls.length') == count
            call = page.evaluate('calls.at(-1)')
            assert call['path'] == '/api/npc/open' and call['body']['expected_resource'] == resource
            assert call['body']['npc_generation'] == 29 and 'choice' not in call['body']
            page.evaluate('reply()')
            hint = page.locator('#npc-route-hint')
            assert '未接取任务' in hint.inner_text() and hint.evaluate('h=>h.scrollHeight<=h.clientHeight')
            assert page.locator('#npc-options button').is_disabled()
            page.locator('#npc-close').click(trial=True)
            assert page.evaluate('()=>!scrollY&&document.documentElement.scrollHeight<=innerHeight')
            if resource == 207:
                page.screenshot(path=out/f'greeting-{width}.png')
        close(page, 'npc-panel')
        report['checks'].append(f'{width}x{height} four mentors, walking guard, single open, blocked follow-up and close visibility')
    report.update(synthetic=True, live=False)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'mentor-greetings-', (__file__, SOURCE,
        'tests/browser/test_world_shell_offline.py', 'docs/evidence/t716-pet-heal-actual02/report.json'), verify))
