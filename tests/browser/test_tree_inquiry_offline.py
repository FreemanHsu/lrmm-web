"""Synthetic quest questions in the normal NPC panel. No service connections."""
from argparse import ArgumentParser
from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed
from experience_controls import front, SOURCE


def verify(page, out, report):
    seed(page)
    front(page, 'npc-panel')
    page.set_default_timeout(3000)
    assert page.locator('#daily-destination option[value="odin"]').text_content() == '黑尔斯波入口 · 奥丁（只询问）'
    page.evaluate("""()=>{
      window.sentQuestions=[];
      npcUI.v.live.post=async(path,body)=>sentQuestions.push([path,body.expected_resource,body.choice]);
      window.showQuestion=elder=>{
        const resource=elder?286:270, key='5:6', cell=elder?[45,39]:[153,156];
        const npc={id:6,key,kind:5,cell,resource,entry_generation:29};
        const options=(elder?[[2,'更多关于黄金玻璃瓶'],[3,'魔法的镜子'],[4,'如何得到魔法的镜子']]:
          [[2,'好吧，请继续']]).map(([id,text])=>({id,text,text_encoding_valid:true}));
        const dialog={resource,npc:6,request_id:'question',revision:3,text:elder?'你要问我什么？':'黄金鸟的故事',
          speaker_generation:29,inquiry_choices:elder?[2,3]:[2],text_encoding_valid:true,options};
        npcUI.world={...npcUI.world,map:elder?'052':'002',entities:{[key]:npc}};
        npcUI.capabilities={[resource]:{open:true,choices:[2,3,4,12]}};
        npcUI.selected=key;
        npcUI.event({type:'npc_session',state:{dialog},result:{status:'received',request_id:'question'}});
        npcUI.paint();
      };
    }""")
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        for elder in (False, True):
            page.evaluate('elder=>{sentQuestions.length=0;showQuestion(elder)}', elder)
            name = '村长老奶奶' if elder else '奥丁'
            assert page.locator('#npc-name').inner_text() == name
            assert page.locator('#npc-speaker').is_visible()
            assert page.locator('#npc-panel .window-title select').is_hidden()
            assert '可继续询问' in page.locator('#npc-status').inner_text()
            assert page.locator('#npc-status').evaluate('(n)=>n.scrollHeight<=n.clientHeight')
            assert '只询问' in page.locator('#npc-route-hint').inner_text()
            options = page.locator('#npc-options button')
            assert options.evaluate_all('bs=>bs.map(b=>b.disabled)') == ([False,False,True] if elder else [False])
            page.screenshot(path=out/f'{width}-{name}.png')
            options.nth(int(elder)).click()
            assert page.evaluate('sentQuestions') == [['/api/npc/select', 286 if elder else 270, 3 if elder else 2]]
            page.evaluate("""()=>{
              npcUI.world.entities['5:6'].entry_generation++;
              document.querySelector('#npc-options button').click();
              npcUI.paint();
            }""")
            assert page.locator('#npc-options button:enabled').count() == 0
            assert page.evaluate('sentQuestions.length') == 1
            report['checks'].append(f'{width}×{height} {name} nameplate, question, stale reply blocked')
        page.evaluate("""()=>{
          const dialog={resource:259,npc:6,request_id:'reply',revision:4,text_encoding_valid:true,options:[],
            text:'*** 继续任务之前, 你需要到黑尔斯波入口去找奥丁(X：195，Y：76)'};
          npcUI.world.map='060';
          Object.assign(npcUI.world.entities['5:6'],{resource:259,cell:[75,58]});
          npcUI.event({type:'npc_session',state:{dialog},result:{status:'received',request_id:'reply'}});
        }""")
        assert '195，Y：76' in page.locator('#npc-text').inner_text()
        assert '153，156' in page.locator('#npc-route-hint').inner_text()
        assert '没有提供选项' in page.locator('#npc-status').inner_text()
        assert page.locator('#npc-options button').count() == 0
        assert page.locator('#npc-route-hint').evaluate('(n)=>n.scrollHeight<=n.clientHeight')
        page.locator('#npc-close').click(trial=True)
        page.screenshot(path=out/f'{width}-隋拉.png')
        report['checks'].append(f'{width}×{height} original clue, route coordinates and close')
    report.update(synthetic=True, live=False)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'tree-inquiry-', (__file__, SOURCE,
        'tests/browser/test_world_shell_offline.py', 'docs/evidence/t716-pet-heal-actual02/report.json'), verify))
