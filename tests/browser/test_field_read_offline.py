"""Exercise read-only field dialogues on the desktop HUD. Synthetic replies only."""
import argparse

from offline_page import run_page
from test_world_shell_offline import VIEWPORTS, seed


def verify(page, out, report):
    seed(page)
    panel = page.locator('#npc-panel')
    page.evaluate('window.originalFlow=npcUI.flow')
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        for resource, name, text, options, hint in (
            (1149, '哨兵', '您需要废墟通行证才能进去。', ['是的', '不去了'], '通行证'),
            (235, '莫纳斯', '请选择目的地。', ['离线目的地'+str(i) for i in range(6)], '未开放传送'),
            (298, '卡兰斯', '是否前往下一层？', ['下一层'], '不会消耗物品'),
        ):
            page.evaluate("""([resource,text,labels])=>{
              npcUI.flow={dialog:{npc:1,resource,revision:1,request_id:'offline-'+resource,
                text,text_encoding_valid:true,options:labels.map((text,i)=>({id:i+2,text,text_encoding_valid:true}))}};
              npcUI.paint();
            }""", [resource, text, options])
            # The desktop wrapper can use display:contents. Wait on the actual text.
            body = panel.locator('#npc-text')
            body.wait_for(state='visible')
            assert body.inner_text() == text
            assert panel.locator('#npc-name').inner_text() == name
            assert hint in panel.locator('#npc-route-hint').inner_text()
            buttons = panel.locator('#npc-options button')
            assert buttons.all_inner_texts() == options
            assert panel.locator('#npc-options button:enabled').count() == 0
            buttons.last.scroll_into_view_if_needed()
            page.wait_for_function("""()=>{
              const r=document.getElementById('npc-panel').getBoundingClientRect();
              return r.width===380&&r.height===438&&r.bottom<=document.getElementById('field-chat').getBoundingClientRect().top;
            }""", timeout=2500)
            for node in (body, panel.locator('#npc-route-hint'), buttons.last, panel.locator('#npc-close')):
                assert node.evaluate("""n=>{
                  const r=n.getBoundingClientRect();
                  return r.left>=0 && r.right<=innerWidth && r.top>=0 && r.bottom<=innerHeight &&
                    n.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)) && scrollY===0;
                }"""), (width, resource, node)
            panel.locator('#npc-close').hover()
            if resource == 1149:
                page.screenshot(path=out/f'guard-{width}.png')
            report['checks'].append(dict(width=width, height=height, resource=resource, disabled=len(options)))
            page.evaluate('npcUI.flow=originalFlow;npcUI.paint()')
            assert body.is_hidden()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output')
    raise SystemExit(run_page(parser.parse_args().output, 't1802-field-',
                              ['tests/browser/test_field_read_offline.py',
                               'tests/browser/test_world_shell_offline.py'], verify))
