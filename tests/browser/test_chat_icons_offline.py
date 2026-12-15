"""Original local cache, isolated social fixture. No real players or game network."""
from argparse import ArgumentParser
from test_social_scenes_offline import (FIXTURE, SOURCES, ROOT, VIEWPORTS, seed, close,
                                        front, tab, settle, visible, scene, run_page)


def verify(page, out, report):
    report.update(synthetic=True, player_time_seconds=0, scenes={})
    page.set_default_timeout(5000)
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text())
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        close(page, 'chat-panel')
        page.evaluate('socialFixture.reset()')
        front(page, 'chat-panel')
        tab(page, 'chat')
        first = page.evaluate('socialFixture.posts.length')
        gallery = page.locator('#chat-gallery')
        assert gallery.is_hidden()
        visible(page, '#chat-channel', scroll=True).select_option('local')
        summary = gallery.locator('summary')
        buttons = gallery.locator('button')
        draft = page.locator('#chat-text')
        assert buttons.count() == 15
        for i in range(15):
            visible(page, summary, scroll=True).click()
            code = '@'+chr(97+i)
            button = visible(page, buttons.nth(i), scroll=True)
            assert button.inner_text() == code
            if i == 0:
                scene(page, report['scenes'], out, f'{width}-grid')
                assert page.locator('#chat-icons').evaluate('el=>el.scrollWidth<=el.clientWidth')
                assert buttons.evaluate_all('els=>new Set(els.map(el=>el.offsetTop)).size') == 3
            button.hover()
            state = button.evaluate("""el=>{
              const p=getComputedStyle(el,'::before');
              return [p.animationName, p.backgroundPositionY,p.backgroundImage.endsWith('/chat-emotes/icons.png")')];
            }""")
            assert state == [f'chat-ze{i:02}' if i < 9 else 'none', f'{-56*i}px', True], (i,state)
            if i % 2:
                button.press('Space')
            else:
                button.click()
            assert draft.input_value() == code and page.locator('#field-draft').input_value() == code
            assert page.locator('#chat-length').get_attribute('data-chat-icon') == str(i)
            assert not gallery.evaluate('el=>el.open')
            assert page.evaluate('socialFixture.posts.length') == first
            if i < 14:
                visible(page, '#chat-clear', scroll=True).click()
                assert draft.input_value() == ''
        scene(page, report['scenes'], out, f'{width}-draft')
        visible(page, '#chat-send', scroll=True).click()
        page.wait_for_function('n=>socialFixture.posts.length===n+1', arg=first)
        assert page.evaluate("socialFixture.posts.at(-1).body.text") == '@o'
        assert page.locator('#chat-messages [data-chat-icon="14"]').count()==1
        page.evaluate("""()=>{
          const rows=['@a','@h','@o','@p','@A','@a ','@a','@a'];
          chatUI.apply({...chatUI.chat,messages:rows.map((text,i)=>({text,id:i+1,
            epoch:chatUI.chat.epoch,channel:i===6?'whisper':i===7?'party':'local',
            direction:'incoming',sender:'East',status:'received'}))});
        }""")
        assert page.locator('#chat-messages [data-chat-icon]').evaluate_all(
            'els=>els.map(e=>e.dataset.chatIcon)') == ['0','7','14']
        visible(page, '#chat-messages', scroll=True)
        scene(page, report['scenes'], out, f'{width}-received')
        page.emulate_media(reduced_motion='reduce')
        visible(page, summary, scroll=True).click()
        buttons.first.hover()
        assert buttons.first.evaluate("e=>getComputedStyle(e,'::before').animationName")=='none'
        draft.fill('保留')
        assert buttons.first.is_disabled()
        page.evaluate("""()=>chatUI.apply({...chatUI.chat,channels:{local:false,party_revision:null}})""")
        assert gallery.is_hidden() and draft.input_value()=='' and not gallery.evaluate('el=>el.open')
        assert page.evaluate('socialFixture.posts.length')==first+1
        page.emulate_media(reduced_motion='no-preference')
        report['checks'].append(dict(width=width,height=height,icons=15,posted=1))
        settle(page)


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'chat-icons-',(*SOURCES,__file__),verify))
