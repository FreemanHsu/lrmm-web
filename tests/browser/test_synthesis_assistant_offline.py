"""Menu hints and a local NPC replacement in an isolated, synthetic 057."""
import argparse

from experience_controls import front
from offline_page import run_page
from test_pet_synthesis_execution_offline import SETUP


def verify(page, out, report):
    report['fixture'] = page.evaluate(SETUP)
    page.evaluate("""()=>{
      const h=__t661,seed=h.state;
      h.state=epoch=>{
        const s=seed(epoch);
        h.check(s.world.map==='057','town');
        s.world.entities['5:7'].entry_generation=4;
        s.pet_synthesis_service={service:null,pending:null,result:null,revision:0,uncertain:false};
        return s;
      };
    }""")
    cases = report['checks'] = []
    for i, (width, height) in enumerate(((1280,720), (1366,768), (1440,900), (1920,1080))):
        page.set_viewport_size(dict(width=width, height=height))
        page.evaluate('epoch=>__t661.seed(epoch)', 800+i)
        front(page, 'pet-synthesis-panel')
        status = page.locator('#pet-synthesis-status')
        button = page.locator('#pet-synthesis-open')
        assert '关闭或变化' not in status.inner_text()
        page.locator('#pet-synthesis-list').select_option('5:7')
        assert all(t in status.inner_text() for t in ('宠物复活服务', '合成技能', '改名', '卖宠'))
        assert button.is_enabled()
        button.hover()
        for loc in (button, status, page.locator('#pet-synthesis-list')):
            assert loc.evaluate("""el=>{
              const r=el.getBoundingClientRect();
              return r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth&&
                el.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));
            }""")
        tag = f'{width}x{height}'
        page.screenshot(path=str(out/f'{tag}-guide.png'))
        button.focus()
        page.keyboard.down('Space')
        page.evaluate("""()=>{
          const h=__t661;
          h.ui.world.entities['5:7'].entry_generation++;
          h.ui.event({type:'entity', epoch:h.live.epoch});
        }""")
        page.keyboard.up('Space')
        assert button.is_disabled() and '改名' not in status.inner_text()
        assert page.locator('#pet-synthesis-list').input_value() == ''
        assert page.locator('#pet-synthesis-window').is_hidden()
        assert page.evaluate('__t661.posts.length===0 && __t661.refreshes===0 && scrollY===0')
        page.screenshot(path=str(out/f'{tag}-retired.png'))
        cases.append(dict(size=tag, guide=True, retired=True, requests=0))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 'assistant-', [
        'tests/browser/test_synthesis_assistant_offline.py',
        'tests/browser/test_pet_synthesis_execution_offline.py',
        'tests/browser/test_pet_revive_payment_offline.py',
        'tests/browser/experience_controls.py', 'web/pet-synthesis-ui.js'], verify))
