"""Offline Chrome checks for movement blocking chat and guild actions without losing drafts."""
from argparse import ArgumentParser

from offline_page import ROOT, run_page
from test_social_scenes_offline import (
    FIXTURE, SOURCES, VIEWPORTS, close, compose, front, scene, seed, settle, tab, visible,
)


def move(page, phase):
    page.evaluate("""phase=>{
      const live=worldPreview.live;
      live.movingPost=phase==='sending'?{epoch:live.epoch}:null;
      live.movementUncertain=phase==='ok'?null:{epoch:live.epoch};
      worldPreview.render();
    }""", phase)
    settle(page)


def verify(page, out, report):
    report.update(synthetic=True, actual_accounts=0, player_time_seconds=0, scenes={})
    page.set_default_timeout(4000)
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text())
    page.evaluate("""()=>{
      const post=worldPreview.live.post;
      socialFixture.requests=[];
      worldPreview.live.post=(path,body)=>{
        socialFixture.requests.push([path,body.token===null]);
        return post(path,body);
      };
    }""")
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        page.evaluate('socialFixture.reset()')
        front(page, 'chat-panel')
        tab(page, 'chat')
        start = page.evaluate('socialFixture.posts.length')
        page.evaluate('socialFixture.requests.length=0')
        field = page.locator('#chat-text')
        recipient = page.locator('#chat-recipient')
        recipient.fill('East')
        compose(page, '#chat-text', '桥口等你')
        send = visible(page, '#chat-send', scroll=True)
        assert send.is_enabled()
        send.focus()
        notices = page.locator('#field-log .chat-status').count()
        page.keyboard.down('Space')
        move(page, 'sending')
        page.keyboard.up('Space')
        assert send.is_disabled() and field.input_value() == '桥口等你', 'whisper draft'
        assert page.locator('#field-log .chat-status').count() == notices, 'transient movement in field log'
        move(page, 'lost')
        assert recipient.input_value() == 'East' and '移动结果待核对' in page.locator('#chat-length').inner_text()
        page.evaluate('socialFixture.friendInvitation(true)')
        decline = page.locator('#chat-contacts').get_by_role('button', name='拒绝', exact=True)
        assert decline.is_disabled()
        scene(page, report['scenes'], out, f'{width}-private')
        move(page, 'ok')
        assert send.is_enabled() and decline.is_enabled()
        assert field.input_value() == '桥口等你' and recipient.input_value() == 'East'
        page.evaluate('socialFixture.friendInvitation(false)')
        page.locator('#chat-clear').click()
        page.locator('#chat-channel').select_option('local')
        compose(page, '#chat-text', '集合')
        move(page, 'sending')
        assert send.is_disabled() and field.input_value() == '集合'
        move(page, 'ok')
        assert send.is_enabled()
        assert '正在发送移动' not in page.locator('#field-log').text_content(), 'ordinary move logged as chat'
        page.locator('#chat-clear').click()
        tab(page, 'guild')
        page.evaluate('socialFixture.channel(1)')
        text = visible(page, '#guild-text', scroll=True)
        text.fill('请在城里集合')
        guild_send = visible(page, '#guild-send', scroll=True)
        assert guild_send.is_enabled()
        guild_send.hover()
        page.mouse.down()
        move(page, 'sending')
        page.mouse.up()
        assert guild_send.is_disabled() and text.input_value() == '请在城里集合', 'guild draft'
        move(page, 'lost')
        page.evaluate('socialFixture.channel(2)')
        guild = page.locator('#social-guild')
        assert '移动结果待核对' in guild.inner_text() and '会内消息2' in guild.inner_text()
        refresh = guild.locator('[data-members]')
        assert refresh.is_disabled() and guild_send.is_disabled()
        assert text.input_value() == '请在城里集合'
        scene(page, report['scenes'], out, f'{width}-guild')
        move(page, 'ok')
        assert refresh.is_enabled() and guild_send.is_enabled()
        assert text.input_value() == '请在城里集合'
        page.evaluate('socialFixture.reset()')
        tab(page, 'guild')
        page.evaluate('socialFixture.duty(false)')
        duty = visible(page, '[data-duty]', scroll=True)
        assert duty.is_enabled()
        move(page, 'lost')
        assert duty.is_disabled() and refresh.is_disabled()
        page.evaluate('socialFixture.duty(true)')
        move(page, 'ok')
        assert not guild.locator('[data-duty]').count()
        page.evaluate("socialFixture.transfer('accept')")
        visible(page, '[data-transfer="核对接任会长"]', scroll=True).click()
        confirm = visible(page, '[data-transfer="确认接任会长"]', scroll=True)
        confirm.focus()
        page.keyboard.down('Space')
        move(page, 'lost')
        page.keyboard.up('Space')
        assert confirm.is_disabled() and '本地接任答复还剩' in guild.inner_text()
        cancel = visible(page, '[data-transfer="取消"]', scroll=True)
        assert cancel.is_enabled()
        scene(page, report['scenes'], out, f'{width}-transfer')
        cancel.click()
        assert not confirm.count()
        assert guild.locator('[data-transfer="核对接任会长"]').is_disabled()
        page.evaluate("socialFixture.transfer('expired')")
        move(page, 'ok')
        assert not guild.locator('[data-transfer]').count()
        page.evaluate("socialFixture.store('available')")
        vault = visible(page, '[data-vault="read"]', scroll=True)
        assert vault.is_enabled()
        move(page, 'sending')
        assert vault.is_disabled()
        move(page, 'ok')
        assert vault.is_enabled()
        page.evaluate("socialFixture.invitation('decline')")
        move(page, 'lost')
        assert guild.locator('[data-admission]').first.is_disabled()
        move(page, 'ok')
        assert guild.locator('[data-admission]').first.is_enabled()
        assert page.evaluate('socialFixture.posts.length') == start
        assert page.evaluate('socialFixture.requests') == [['/api/guild/transfer', True]]
        assert not page.evaluate('__offlineForbidden')
        close(page, 'chat-panel')
        report['checks'].append(dict(width=width, private=True, local=True, incoming=True,
                                     guild=True, roleChanged=True, mock_previews=1, writes=0))


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', required=True)
    raise SystemExit(run_page(parser.parse_args().output, 'social-move-', (__file__, *SOURCES), verify))
