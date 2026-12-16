"""Phase 7 social windows in real Chrome with injected snapshots and no game I/O."""
from argparse import ArgumentParser

from experience_controls import SOURCE, close, front
from offline_page import ROOT, run_page
from test_world_shell_offline import VIEWPORTS, seed

FIXTURE = 'tests/browser/social_scenes_fixture.js'
CHAT = '#chat-panel'
SOURCES = (__file__, SOURCE, FIXTURE, 'tests/browser/test_world_shell_offline.py',
           'docs/evidence/t716-pet-heal-actual02/report.json')


def settle(page):
    page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))')


def visible(page, target, *, scroll=False):
    """Check the control itself, including clipping by a scroller or another window."""
    node = page.locator(target) if isinstance(target, str) else target
    node.wait_for(state='visible')
    if scroll:
        node.scroll_into_view_if_needed()
    info = node.evaluate("""el=>{
      const r=el.getBoundingClientRect(),top=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
      return {x:r.x,y:r.y,width:r.width,height:r.height,inside:r.x>=-1&&r.y>=-1&&
       r.right<=innerWidth+1&&r.bottom<=innerHeight+1,reachable:el.contains(top),
       covering:top?.id||top?.tagName};
    }""")
    assert info['inside'] and info['reachable'], (str(target), info)
    return node


def tab(page, name):
    visible(page, f'#social-switch [data-social-tab="{name}"]', scroll=True).click()
    page.locator('#social-'+name).wait_for(state='visible')
    for other in {'chat','party','trade','guild'}-{name}:
        assert page.locator('#social-'+other).is_hidden()


def scene(page, report, out, name, selector=CHAT):
    settle(page)
    node = visible(page, selector)
    info = node.evaluate("""el=>{
      const r=el.getBoundingClientRect(),root=document.documentElement;
      return {x:r.x,y:r.y,width:r.width,height:r.height,scrollX,scrollY,
       fixed:!scrollX&&!scrollY&&root.scrollHeight<=innerHeight&&root.scrollWidth<=innerWidth,
       horizontalOverflow:el.scrollWidth-el.clientWidth};
    }""")
    assert info['fixed'] and info['horizontalOverflow'] <= 1, (name, info)
    report[name] = info
    page.screenshot(path=out/(name+'.png'))


def compose(page, selector, text):
    # Exercise the browser's DOM composition sequence. This does not emulate
    # a system Pinyin candidate window, conversion accuracy, or keyboard layout.
    field = page.locator(selector)
    field.focus()
    field.evaluate("""el=>el.dispatchEvent(new CompositionEvent('compositionstart',
      {bubbles:true,data:''}))""")
    page.keyboard.insert_text(text)
    field.evaluate("""el=>{
      for(const type of ['keydown','keypress','keyup'])el.dispatchEvent(
       new KeyboardEvent(type,{key:'Enter',code:'Enter',isComposing:true,bubbles:true,cancelable:true}));
    }""")
    assert field.input_value() == text
    assert field.evaluate('el=>document.activeElement===el')
    assert page.locator('#chat-send').is_disabled()
    field.evaluate("""(el,text)=>el.dispatchEvent(new CompositionEvent('compositionend',
       {bubbles:true,data:text}))""", text)


def exercise(page, out, report, size):
    shots = report['scenes']
    def shot(label, selector=CHAT):
        scene(page, shots, out, size+'-'+label, selector)

    close(page, 'chat-panel')
    page.evaluate('socialFixture.reset()')
    start = page.evaluate('socialFixture.posts.length')
    page.locator('#world').focus()
    page.keyboard.press('Enter')
    compose(page, '#field-draft', '附近你好')
    assert page.locator(CHAT).is_hidden()
    assert page.locator('#chat-text').input_value() == '附近你好'
    assert page.evaluate('socialFixture.posts.length') == start
    page.locator('#field-draft').press('Escape')
    front(page, 'chat-panel')
    tab(page, 'chat')
    tab(page, 'guild')
    summary = visible(page, '#social-guild').inner_text()
    assert '未加入公会' in summary, (size, summary)
    assert '400 GP' in page.locator('#social-guild').inner_text()
    assert not page.locator('#social-guild :is(button,input,select,a)').count()
    shot('guild')
    count = page.evaluate('socialFixture.checks()')
    page.evaluate("socialFixture.charter('invited')")
    assert '三人同意' in page.locator('#social-guild').inner_text()
    visible(page, '[data-charter="核对拒绝邀请"]', scroll=True).click()
    visible(page, '[data-charter="确认拒绝"]', scroll=True).hover()
    shot('guild-decline-preview')
    visible(page, '[data-charter="取消"]', scroll=True).click()
    assert not page.locator('[data-charter="确认拒绝"]').count()
    visible(page, '[data-charter="核对同意建会"]', scroll=True).click()
    visible(page, '[data-charter="确认同意建会"]', scroll=True).hover()
    shot('guild-agree-preview')
    assert page.evaluate('socialFixture.checks()') == count+2
    page.evaluate("socialFixture.charter('declined')")
    assert not page.locator('[data-charter]').count()
    page.evaluate('socialFixture.charter(null)')
    # End only the guild scenario. This session's unsent chat draft survives.
    page.evaluate('socialFixture.reset(false)')
    tab(page, 'guild')
    page.evaluate("socialFixture.guild('member')")
    guild = page.locator('#social-guild')
    assert '会长 · East' in guild.inner_text() and '只给会员' in guild.inner_text(), (size, guild.inner_text())
    assert not guild.locator('button,input,select,a').count()
    shot('guild-member')
    page.evaluate("socialFixture.channel(1)")
    assert '查询时在线' in guild.inner_text() and '查询时离线' in guild.inner_text()
    hint = guild.locator('#guild-refresh-hint')
    assert hint.inner_text() == '刷新会员名单会清空消息和草稿。'
    field = visible(page, '#guild-text', scroll=True)
    field.fill('中'*64)
    assert page.locator('#guild-send').is_disabled(), ('disabled',field.input_value())
    field.fill('')
    field.evaluate("n=>n.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}))")
    page.keyboard.insert_text('组队集合')
    assert page.locator('#guild-send').is_disabled(), ('disabled',field.input_value())
    page.evaluate("socialFixture.channel(1,true)")
    assert '请刷新会员名单' in hint.inner_text()
    assert field.input_value()=='组队集合' and field.evaluate('n=>document.activeElement===n')
    assert page.locator('#guild-send').is_disabled()
    page.evaluate("socialFixture.channel(2)")
    assert '请刷新会员名单' in hint.inner_text()
    assert field.input_value()=='组队集合' and field.evaluate('n=>document.activeElement===n'), ('draft',field.input_value(),page.evaluate('document.activeElement.id'))
    assert '会内消息2' in guild.inner_text(), guild.inner_text()
    field.evaluate("n=>n.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}))")
    assert visible(page, '#guild-send', scroll=True).is_enabled(), ('commit',field.input_value())
    guild_send = page.locator('#guild-send')
    guild_send.focus()
    page.keyboard.down('Space')
    field.evaluate("""el=>{
      for(const value of ['另一条草稿','组队集合']){
        el.value=value;el.dispatchEvent(new Event('input',{bubbles:true}));
      }
    }""")
    page.keyboard.up('Space')
    assert page.evaluate('socialFixture.posts.length') == start
    assert field.input_value()=='组队集合' and guild_send.is_enabled()
    guild_send.hover()
    page.mouse.down()
    field.evaluate("""el=>{
      for(const edge of ['compositionstart','compositionend'])
        el.dispatchEvent(new CompositionEvent(edge,{bubbles:true}));
    }""")
    page.mouse.up()
    assert field.input_value()=='组队集合' and guild_send.is_enabled()
    assert page.evaluate('socialFixture.posts.length') == start
    shot('guild-channel')
    old = field.element_handle()
    page.evaluate("socialFixture.channelMismatch()")
    assert not old.evaluate("n=>n.isConnected")
    assert not guild.locator('#guild-text,#guild-send,#guild-messages').count()
    assert all(word not in guild.text_content() for word in ('East','会内消息','不应显示','异会','组队集合'))
    assert '待核对' in guild.inner_text()
    assert page.evaluate('socialFixture.posts.length') == start
    shot('guild-mismatch')
    page.evaluate("socialFixture.channel(1)")
    assert visible(page, '#guild-text', scroll=True).input_value() == ''
    assert page.locator('#guild-send').is_disabled()
    assert '会内消息1' in guild.inner_text() and '不应显示' not in guild.text_content()
    assert not page.locator('[data-duty]').count()
    for action, label in [('leave','退出公会'),('remove','移除会员')]:
        page.evaluate('socialFixture.departure',action)
        assert '有公会消息未能显示' not in guild.inner_text()
        visible(page,'[data-admission="核对'+label+'"]',scroll=True).click()
        visible(page,'[data-admission="确认'+label+'"]',scroll=True).hover()
        assert '重新入会' in guild.inner_text()
        shot('guild-departure-'+action)
        visible(page,'[data-admission="取消"]',scroll=True).click()
    page.evaluate("socialFixture.store('available')")
    visible(page,'[data-vault="read"]',scroll=True).click()
    assert '物品占用 0 格' in guild.inner_text(),guild.inner_text()
    assert '我在兵斌附近' in guild.inner_text()
    for old in ('available','reading'):
        page.evaluate("status=>socialFixture.store(status,'late')",old)
        assert not guild.locator('[data-vault]').count()
        assert '物品占用 0 格' in guild.inner_text() and '我在兵斌附近' in guild.inner_text()
    shot('guild-vault')
    for state,word in [('stored','已存入'),('returned','已取回原背包格')]:
        page.evaluate("mode=>socialFixture.store('available',null,mode)",state)
        assert '重登核对一致' not in guild.inner_text()
        visible(page,'[data-vault="read"]',scroll=True).click()
        line = visible(page,guild.get_by_text('重登核对一致'),scroll=True)
        assert word in line.inner_text() and '超级药水' in line.inner_text()
        assert not guild.locator('[data-vault]').count()
        shot('guild-vault-'+state)
    page.evaluate("socialFixture.store('available',null,true)")
    assert '重登核对一致' not in guild.inner_text()
    visible(page,'[data-vault="read"]',scroll=True).click()
    more = visible(page,'.guild-stock summary',scroll=True)
    more.focus()
    page.keyboard.press('Enter')
    rows = guild.locator('.guild-stock tbody tr')
    assert rows.count()==40
    for index,number in ((0,'35'),(19,'54'),(20,'300'),(39,'319')):
        row = visible(page,rows.nth(index),scroll=True)
        cells = row.locator('td').all_inner_texts()
        assert cells[0]==str(index%20) and cells[1] and cells[2]==number, cells
    assert not guild.locator('.guild-stock :is(button,input,select,a)').count()
    visible(page,more,scroll=True)
    shot('guild-vault-full')
    # A channel message at the previous revision arrives between a badge
    # change and the next roster. The new grade is also a non-leader.
    reads = page.evaluate('socialFixture.storeChecks()')
    page.evaluate("""async()=>{
      socialFixture.changeBadge(11);
      await socialFixture.store('closed','channel');
    }""")
    assert not guild.locator('[data-vault],.guild-stock,#guild-text,[data-members]').count()
    assert 'East' not in guild.text_content() and '占用' not in guild.text_content()
    page.evaluate("""async()=>{
      socialFixture.changeBadge(10);
      await socialFixture.store('available','late');
    }""")
    assert not guild.locator('[data-vault],.guild-stock,#guild-text,[data-members]').count()
    assert page.evaluate('socialFixture.storeChecks()') == reads
    shot('guild-vault-stale-grade')
    # The badge changes before the next roster repaint, with Space still down.
    page.evaluate("socialFixture.store('available')")
    reads = page.evaluate('socialFixture.storeChecks()')
    pending = visible(page,'[data-vault="read"]',scroll=True)
    pending.focus()
    page.keyboard.down('Space')
    page.evaluate('socialFixture.changeBadge(4)')
    page.keyboard.up('Space')
    assert not guild.locator('[data-vault],.guild-stock,#guild-text').count()
    assert 'East' not in guild.text_content()
    assert page.evaluate('socialFixture.posts.length') == start
    assert page.evaluate('socialFixture.storeChecks()') == reads
    shot('guild-vault-revoked')
    for status in ('busy','unknown'):
        page.evaluate('socialFixture.store',status)
        assert not rows.count()
        assert '占用 0 格' not in guild.inner_text() and not guild.locator('[data-vault]').count()
        assert ('未取得使用权' if status=='busy' else '勿重复查看') in guild.inner_text()
        page.evaluate("socialFixture.store('available','late')")
        assert not guild.locator('[data-vault]').count()
        assert ('未取得使用权' if status=='busy' else '勿重复查看') in guild.inner_text()
        shot('guild-vault-'+status)
    page.evaluate("socialFixture.invitation('invite')")
    close(page,'chat-panel')
    settle(page)
    point=page.evaluate('socialFixture.heroPoint()')
    page.locator('#world').click(position=point,button='right')
    menu=page.locator('#scene-menu')
    menu.wait_for(state='visible')
    hero=menu.get_by_role('button',name='其他玩家 · East',exact=True)
    if hero.count():
        hero.click()
    visible(page,menu.get_by_role('button',name='邀请加入公会',exact=True)).click()
    visible(page,'[data-admission="确认发出入会邀请"]',scroll=True).hover()
    shot('guild-invite')
    visible(page,'[data-admission="取消"]',scroll=True).click()
    close(page,'chat-panel')
    page.evaluate("socialFixture.invitation('decline', 3000)")
    visible(page,'#social-notice').click()
    visible(page,'[data-admission="核对拒绝入会邀请"]',scroll=True).click()
    visible(page,'[data-admission="确认拒绝入会邀请"]',scroll=True).hover()
    assert '本地答复还剩' in guild.inner_text()
    shot('guild-decline')
    submit = visible(page, '[data-admission="确认拒绝入会邀请"]', scroll=True)
    submit.focus()
    before = page.evaluate('socialFixture.posts.length')
    page.keyboard.down('Space')
    guild.get_by_text('本地答复窗口已关闭', exact=False).wait_for(timeout=4800)
    page.keyboard.up('Space')
    assert not guild.locator('input,button').count()
    assert not page.locator('#social-notice').is_visible()
    assert page.evaluate('socialFixture.posts.length') == before
    shot('guild-decline-ended')
    page.evaluate("socialFixture.invitation('expired')")
    assert '邀请已失效' in guild.inner_text() and not guild.locator('input,button').count(), guild.inner_text()
    for state, label in [('invite_sending', '正在发送'), ('invite_uncertain', '发送结果不明')]:
        page.evaluate('socialFixture.invitation', state)
        assert label in guild.inner_text() and '已提交' not in guild.inner_text()
        assert not guild.locator('input,button').count()
    shot('guild-invite-uncertain')
    # Reordered snapshots from the same roster revision cannot retract write evidence.
    for state, label in [('invite_uncertain', '发送结果不明'), ('declined', '已提交拒绝答复')]:
        page.evaluate('s=>socialFixture.invitation(s,30000,true)', state)
        page.evaluate("socialFixture.invitation('expired',30000,true)")
        assert label in guild.inner_text() and '未发送答复' not in guild.inner_text()
        assert not guild.locator('input,button').count()
        shot('guild-reordered-'+state)
    page.evaluate('socialFixture.departed()')
    page.evaluate("socialFixture.invitation('decline',30000,true)")
    assert not guild.locator('[data-admission]').count()
    assert not page.locator('#social-notice').is_visible()
    assert page.evaluate('socialFixture.posts.length') == before
    shot('guild-reordered-cleared')
    # An old confirmation must disappear as soon as its counterpart is replaced.
    for status,label in [('invite','确认发出入会邀请'),('decline','确认拒绝入会邀请')]:
        page.evaluate('socialFixture.invitation',status)
        if status=='invite':
            close(page,'chat-panel')
            settle(page)
            page.locator('#world').click(position=page.evaluate('socialFixture.heroPoint()'),button='right')
            menu.wait_for(state='visible')
            if hero.count():
                hero.click()
            visible(page,menu.get_by_role('button',name='邀请加入公会',exact=True)).click()
        else:
            assert guild.is_visible() and guild.locator('[data-admission="核对拒绝入会邀请"]').count(), page.evaluate("""()=>{
                const a=socialUI.admission,w=worldPreview.liveWorld;
                return {tab:socialUI.tab,hidden:document.querySelector('#chat-panel').hidden,
                        state:a?.status,gen:a?.generation,owner:w.player.guild.rank,peer:w.entities[a?.key]?.entry_generation,
                        valid:a&&socialUI.canDeclineGuild(a),remaining:socialUI.guildClock.remaining(),
                        text:document.querySelector('#social-guild').innerText.slice(0,120)};
            }""")
            visible(page,'[data-admission="核对拒绝入会邀请"]',scroll=True).click()
        selector=f'[data-admission="{label}"]'
        current=visible(page,selector,scroll=True)
        current.focus()
        before=page.evaluate('socialFixture.posts.length')
        page.keyboard.down('Space')
        page.evaluate('socialFixture.guildAppearance()')
        assert not guild.locator(selector).count()
        assert not page.locator('#social-notice').is_visible()
        assert page.evaluate('!socialUI.admissionDraft')
        page.keyboard.up('Space')
        assert page.evaluate('socialFixture.posts.length')==before
        shot('guild-lost-'+status)
        assert not page.evaluate('socialUI.admissionDraft')
        assert not guild.locator(selector).count()
    page.evaluate("socialFixture.departed()")
    assert '已离会' in guild.inner_text() and not guild.locator('input,button').count(), guild.inner_text()
    shot('guild-departed')
    for action, label in [('apply','申请'),('approve','批准')]:
        page.evaluate('socialFixture.admission',action)
        visible(page,'[data-admission="核对'+label+'入会"]',scroll=True).click()
        visible(page,'[data-admission^="确认"]',scroll=True).hover()
        shot('guild-admission-'+action)
        visible(page,'[data-admission="取消"]',scroll=True).click()
    page.evaluate('socialFixture.admission','submitted')
    assert '须经会长审批' in guild.inner_text() and not page.locator('[data-admission],#guild-text').count()
    for action, label in [('propose','转让'),('accept','接任')]:
        page.evaluate('socialFixture.transfer',action)
        visible(page, '[data-transfer="核对'+label+'会长"]', scroll=True).click()
        assert '失去管理权限' in guild.inner_text()
        assert ('本地接任答复还剩' if action=='accept' else '本地转让确认还剩') in guild.inner_text()
        visible(page,'[data-transfer^="确认"]',scroll=True).hover()
        shot('guild-transfer-'+action)
        visible(page,'[data-transfer="取消"]',scroll=True).click()
        assert not page.locator('[data-transfer^="确认"]').count()
    page.evaluate('socialFixture.transfer','expired')
    assert '邀请已失效' in guild.inner_text() and not page.locator('[data-transfer]').count()
    page.evaluate('socialFixture.duty(false)')
    preview = '[data-duty="核对晋升 · East"]'
    visible(page, preview, scroll=True).click()
    assert '普通会员 → 高级会员' in guild.inner_text()
    visible(page, '[data-duty="确认变更职务"]', scroll=True).hover()
    shot('guild-duty')
    visible(page, '[data-duty="取消"]', scroll=True).click()
    visible(page, preview, scroll=True).click()
    confirm = visible(page, '[data-duty="确认变更职务"]', scroll=True)
    confirm.focus()
    page.keyboard.down('Space')
    page.evaluate('socialFixture.changeBadge(10)')
    page.keyboard.up('Space')
    assert not guild.locator('[data-duty],#guild-text').count()
    assert page.evaluate('socialFixture.posts.length') == start
    shot('guild-duty-revoked')
    page.evaluate('socialFixture.duty(false)')
    visible(page, preview, scroll=True).click()
    page.evaluate('socialFixture.duty(true)')
    assert not page.locator('[data-duty],#guild-text').count()
    assert '重新登录' in guild.inner_text() and 'East' not in guild.text_content()
    page.evaluate("socialFixture.guild('outside')")
    assert not page.locator('#guild-text,#guild-send').count()
    assert '当前未加入公会' in guild.inner_text()
    assert 'East' not in guild.text_content() and '只给会员' not in guild.text_content()
    shot('guild-outside')
    assert page.evaluate('socialFixture.posts.length') == start
    tab(page, 'chat')
    assert page.locator('#chat-text').input_value()=='附近你好'
    visible(page, '#chat-clear', scroll=True).click()
    visible(page, '#chat-channel', scroll=True).select_option('local')
    assert page.locator('#chat-recipient').is_disabled()
    text = page.locator('#chat-text')
    text.fill('中'*64)
    assert page.locator('#chat-send').is_disabled()
    assert '128 / 127' in page.locator('#chat-length').text_content()
    text.fill('')
    compose(page, '#chat-text', '附近你好')
    text.press('Enter')
    text.press_sequentially('iqm')
    assert text.input_value() == '附近你好iqm'
    for selector in ('#skills-panel', '#quest-panel', '#world-map-panel'):
        assert page.locator(selector).is_hidden()
    assert page.evaluate('socialFixture.posts.length') == start
    close(page, 'chat-panel')
    front(page, 'chat-panel')
    tab(page, 'chat')
    assert text.input_value() == '附近你好iqm'
    assert page.locator('#chat-channel').input_value() == 'local'
    send = visible(page, '#chat-send', scroll=True)
    assert send.is_enabled()
    # Leave focus on the button, as with a late commit from a mirrored input.
    send.focus()
    page.keyboard.down('Space')
    text.evaluate("""n=>{n.value='新的草稿';n.dispatchEvent(new Event('input',{bubbles:true}))}""")
    page.keyboard.up('Space')
    assert page.evaluate('socialFixture.posts.length') == start
    assert text.input_value()=='新的草稿'
    visible(page, '#chat-clear', scroll=True).click()
    visible(page, '#chat-channel', scroll=True).select_option('whisper')
    recipient = visible(page, '#chat-recipient', scroll=True)
    recipient.fill('East')
    text.fill('草稿')
    send.hover()
    page.mouse.down()
    recipient.evaluate("""n=>{n.value='West';n.dispatchEvent(new Event('input',{bubbles:true}))}""")
    page.mouse.up()
    assert page.evaluate('socialFixture.posts.length') == start
    assert text.input_value()=='草稿' and recipient.input_value()=='West'
    shot('changed-recipient')
    visible(page, '#chat-clear', scroll=True).click()
    visible(page, '#chat-channel', scroll=True).select_option('local')
    text.fill('附近你好iqm')
    send.click()
    page.wait_for_function('!chatUI.busy && document.querySelector("#chat-messages").textContent.includes("未确认送达")')
    assert send.is_disabled() and text.input_value() == ''
    assert page.locator('#field-draft').input_value() == ''
    assert page.evaluate('socialFixture.posts.length') == start+1
    visible(page, '#chat-messages li', scroll=True)
    shot('local')
    close(page, 'chat-panel')

    # The actual canvas hit-test and right-click menu must expose this hero.
    settle(page)
    point = page.evaluate('socialFixture.heroPoint()')
    page.locator('#world').click(position=point, button='right')
    menu = page.locator('#scene-menu')
    menu.wait_for(state='visible')
    hero = menu.get_by_role('button', name='其他玩家 · East', exact=True)
    if hero.count():
        hero.click()
    add = visible(page, menu.get_by_role('button', name='添加好友', exact=True))
    assert add.is_enabled()
    add.hover()
    shot('menu', '#scene-menu')
    add.click()
    page.wait_for_function('!chatUI.contacts.flight && document.querySelector("#chat-contacts").textContent.includes("East")')
    assert page.locator('#social-chat').is_visible()
    assert page.evaluate('socialFixture.posts.length') == start+2
    assert '刚到桥口' in page.locator('#chat-messages').inner_text()
    assert '等待好友名单或通知' in page.locator('#chat-contacts').inner_text()
    shot('friend-pending')
    page.evaluate('socialFixture.friend()')
    whisper = visible(page, page.locator('#chat-contacts').get_by_role('button', name='私聊', exact=True), scroll=True)
    shot('friends')
    whisper.click()
    assert page.locator('#chat-channel').input_value() == 'whisper'
    assert page.locator('#chat-recipient').input_value() == 'East'
    assert text.evaluate('el=>document.activeElement===el')
    close(page, 'chat-panel')

    page.evaluate('socialFixture.friendInvitation(true)')
    shot('friend-notice', '#social-notice')
    page.locator('#social-notice').click()
    page.locator('#social-chat').wait_for(state='visible')
    contacts = page.locator('#chat-contacts')
    for label in ('同意', '拒绝'):
        assert visible(page, contacts.get_by_role('button', name=label, exact=True), scroll=True).is_enabled()
    contacts.get_by_role('button', name='拒绝', exact=True).click()
    contacts.get_by_text('好友操作结果尚未确认', exact=False).wait_for()
    for label in ('同意', '拒绝'):
        assert contacts.get_by_role('button', name=label, exact=True).is_disabled()
    page.evaluate('socialFixture.friendStatus()')
    contacts.get_by_text('North · 结果未确认', exact=False).wait_for()
    for label in ('同意', '拒绝'):
        assert visible(page, contacts.get_by_role('button', name=label, exact=True), scroll=True).is_disabled()
    assert page.locator('#social-notice').is_hidden()
    assert '请在聊天面板处理' not in page.locator('#chat-status').inner_text()
    shot('friend-uncertain')
    page.evaluate('socialFixture.friendInvitation(false)')
    page.evaluate('socialFixture.friendInvitation(true)')
    assert contacts.get_by_role('button', name='同意', exact=True).is_disabled()
    assert page.evaluate('socialFixture.posts.length') == start+3
    page.evaluate('socialFixture.friendInvitation(false)')
    assert contacts.get_by_role('button', name='同意', exact=True).count() == 0
    close(page, 'chat-panel')

    page.evaluate("socialFixture.party('invitation')")
    shot('party-notice', '#social-notice')
    page.locator('#social-notice').click()
    page.locator('#social-party').wait_for(state='visible')
    for action in ('accept', 'decline'):
        assert visible(page, f'[data-party-action="{action}"]', scroll=True).is_enabled()
    shot('party-request')
    assert '本地答复时限 30 秒' in page.locator('#social-party').inner_text()
    assert '本地答复还剩' in page.locator('#social-party').inner_text()
    before = page.evaluate('socialFixture.posts.length')
    # World replacement may precede the next party projection.
    visible(page, '[data-party-action="accept"]', scroll=True).focus()
    page.keyboard.down('Space')
    page.evaluate("socialFixture.guildAppearance()")
    page.evaluate("socialFixture.party('repeat')")
    page.keyboard.up('Space')
    assert '邀请信息已变化' in page.locator('#social-party').inner_text()
    assert not page.locator('#social-party button').count()
    assert not page.locator('#social-notice').is_visible()
    assert page.evaluate('socialFixture.posts.length') == before
    shot('party-replaced-actor')
    page.evaluate("socialFixture.party('invitation')")
    # The gateway can retire an invitation when a player leaves view.
    # Releasing an old click or Space must never answer a later invitation.
    old = visible(page, '[data-party-action="accept"]', scroll=True)
    old.hover()
    page.mouse.down()
    page.evaluate("socialFixture.party('idle')")
    page.evaluate("socialFixture.party('nextInvitation')")
    page.mouse.up()
    panel = page.locator('#social-party')
    assert 'North 邀请你组队' in panel.inner_text()
    assert page.evaluate('socialFixture.posts.length') == before
    shot('party-new-inviter')
    visible(page, '[data-party-action="decline"]', scroll=True).focus()
    page.keyboard.down('Space')
    page.evaluate("socialFixture.party('idle')")
    page.evaluate("socialFixture.party('invitation')")
    page.keyboard.up('Space')
    assert '邀请你组队' in panel.inner_text() and 'North' not in panel.inner_text()
    assert page.evaluate('socialFixture.posts.length') == before
    page.evaluate("socialFixture.party('nearExpiry')")
    decline = visible(page, '[data-party-action="decline"]', scroll=True)
    decline.focus()
    page.keyboard.down('Space')
    page.locator('#social-party').get_by_text('本地答复窗口已关闭', exact=False).wait_for(timeout=4500)
    page.keyboard.up('Space')
    assert not page.locator('#social-party button').count()
    assert not page.locator('#social-notice').is_visible()
    assert page.evaluate('socialFixture.posts.length') == before
    shot('party-window-ended')
    page.evaluate("socialFixture.party('expired')")
    assert '本地组队邀请已过期' in page.locator('#social-party').inner_text()
    assert not page.locator('#social-party button').count()
    assert not page.locator('#social-notice').is_visible()
    shot('party-expired')
    page.evaluate("socialFixture.party('unknownInvite')")
    panel = page.locator('#social-party')
    assert '组队结果待核' in panel.inner_text() and '请勿重发' in panel.inner_text()
    assert '右击附近玩家' not in panel.inner_text()
    assert not panel.locator('button:enabled').count()
    assert page.locator('#chat-channel option[value=party]').is_disabled()
    assert '发送结果不明' in panel.inner_text() and '已提交' not in panel.inner_text()
    shot('party-unknown-invite')
    for mode,label in [('answerWriting','正在发送接受组队'),('answerFull','入队结果待核'),
                       ('answerLost','发送结果不明'),('declineWritten','已提交拒绝组队')]:
        page.evaluate('mode=>socialFixture.party(mode)',mode)
        info=panel.inner_text()
        assert label in info and '原邀请失效' not in info and '组队邀请被拒绝' not in info,info
        assert ('右击附近玩家' in info)==(mode=='declineWritten')
        assert not panel.locator('button:enabled').count() and not page.locator('#social-notice').is_visible()
        assert page.evaluate('socialFixture.posts.length')==before
        shot('party-'+mode)
    for mode,label in [('leaderSent','已提交组队邀请'),('leaderUnknown','发送结果不明')]:
        page.evaluate('mode=>socialFixture.party(mode)',mode)
        info = panel.inner_text()
        assert 'East' in info and label in info and '请勿重发' in info
        assert ('已提交' in info) == (mode=='leaderSent')
        assert not panel.locator('button:enabled').count()
        assert visible(page,'[data-party-action="leave"]',scroll=True).is_disabled()
        assert page.locator('#chat-channel option[value=party]').is_disabled()
        assert page.evaluate('socialFixture.posts.length') == before
        shot('party-'+mode)
    page.evaluate("socialFixture.party('joined')")
    assert 'East' in page.locator('#social-party').inner_text()
    for action in ('transfer','leave'):
        assert visible(page, f'[data-party-action="{action}"]', scroll=True).is_enabled()
    shot('party')
    # Same-revision HP event before the synthetic HTTP response.
    page.evaluate("socialFixture.nextLeave('missing')")
    visible(page, '[data-party-action="leave"]', scroll=True).click()
    page.locator('#social-status').get_by_text('未能核实发送结果', exact=False).wait_for()
    assert '42/150' in panel.inner_text() and not panel.locator('button:enabled').count()
    shot('party-leave-unknown')
    page.evaluate("socialFixture.party('joined')")
    page.evaluate("socialFixture.nextLeave('completed')")
    visible(page, '[data-party-action="leave"]', scroll=True).click()
    panel.get_by_text('已离开队伍。', exact=True).wait_for()
    assert not panel.locator('.social-row').count()
    shot('party-leave-observed')
    panel = page.locator('#social-party')
    page.evaluate("socialFixture.party('full')")
    assert panel.locator('.social-row').count() == 4
    assert visible(page, panel.locator('h3'), scroll=True).inner_text() == '队伍 4 / 4 · 已满员'
    shot('party-full')
    assert visible(page, '[data-party-action="leave"]', scroll=True).is_enabled()
    page.evaluate("socialFixture.party('joined')")
    assert panel.locator('h3').inner_text() == '队伍 2 / 4'
    tab(page, 'chat')
    page.locator('#chat-channel').select_option('party')
    text.fill('队伍草稿')
    assert send.is_enabled()
    page.evaluate("socialFixture.party('idle')")
    assert text.input_value() == '' and send.is_disabled()
    assert page.locator('#chat-channel').input_value() == 'whisper'
    page.evaluate("socialFixture.party('added')")
    assert page.locator('#chat-channel option[value=party]').is_disabled()
    tab(page, 'party')
    panel = page.locator('#social-party')
    assert '重新登录' in panel.inner_text() and 'North' in panel.inner_text()
    assert panel.locator('.social-row').count() == 3
    assert not panel.locator('button:enabled').count()
    shot('party-added')
    page.evaluate("socialFixture.party('addedAfterNotice')")
    assert '重新登录' in panel.inner_text() and panel.locator('.social-row').count()==3
    assert not panel.locator('button:enabled').count()
    assert page.locator('#chat-channel option[value=party]').is_disabled()
    shot('party-added-after-notice')
    page.evaluate("socialFixture.party('idle')")
    close(page, 'chat-panel')

    page.evaluate("socialFixture.trade('incoming')")
    shot('trade-notice', '#social-notice')
    page.locator('#social-notice').click()
    page.locator('#social-trade').wait_for(state='visible')
    for action in ('accept','reject'):
        assert visible(page, f'[data-trade-action="{action}"]', scroll=True).is_enabled()
    shot('trade-request')
    page.evaluate("socialFixture.trade('open',0)")
    assert '双方尚未报价' in page.locator('#social-trade').inner_text()
    assert not page.locator('[data-trade-action="ready"]').count()
    for selector in ('#trade-gold','#trade-item','#trade-count','[data-trade-action="cancel"]'):
        visible(page, selector, scroll=True)
    options = page.locator('#trade-item option')
    assert options.all_inner_texts() and any(s.endswith('背包槽 79') for s in options.all_inner_texts())
    assert page.locator('#trade-item option[value="79"]').inner_text().endswith('背包槽 79')
    shot('trade-offer')
    submissions=page.evaluate('socialFixture.posts.length')
    for action,selector in [('item','#trade-count'),('gold','#trade-gold')]:
        button=visible(page,f'[data-trade-action="{action}"]',scroll=True)
        button.focus()
        page.keyboard.down('Space')
        page.locator(selector).evaluate("""el=>{
          const value=el.value;
          for(const next of ['',value]){
            el.value=next;
            el.dispatchEvent(new Event('input',{bubbles:true}));
          }
        }""")
        page.keyboard.up('Space')
        settle(page)
        assert page.evaluate('socialFixture.posts.length')==submissions
        assert '报价已变化' in page.locator('#social-status').inner_text()
        assert button.is_enabled() and page.locator(selector).input_value()=='1'
        shot('trade-edited-'+action)
    page.evaluate('worldPreview.liveWorld.player.gold--')
    visible(page,'[data-trade-action="gold"]',scroll=True).click()
    assert '余额已变化' in page.locator('#social-status').inner_text()
    page.evaluate('worldPreview.liveWorld.player.gold++')
    page.locator('#trade-item').select_option('79')
    page.evaluate("""()=>{
      const bag=worldPreview.liveWorld.inventory.pocket;
      bag[79]={...bag[79]};
    }""")
    visible(page,'[data-trade-action="item"]',scroll=True).click()
    assert '背包货位已变化' in page.locator('#social-status').inner_text()
    assert page.evaluate('socialFixture.posts.length')==submissions
    assert page.locator('[data-trade-action="cancel"]').is_enabled()
    shot('trade-replaced-slot')
    page.evaluate("socialFixture.trade('rejected')")
    rejected = page.locator('#social-trade').inner_text()
    assert not page.locator('#social-status').inner_text()
    assert '交易未达成' in rejected and '对方忙或拒绝交易' in rejected
    assert not page.locator('#social-trade button, #social-trade input, .social-offers').count()
    shot('trade-busy')
    page.evaluate("socialFixture.trade('open',5)")
    assert not options.count()
    assert '同种物品不能互换' in page.locator('#social-trade').inner_text()
    assert not page.locator('[data-trade-action="item"]').count()
    assert visible(page, '#trade-gold', scroll=True).is_enabled()
    assert visible(page, '[data-trade-action="ready"]', scroll=True).is_enabled()
    shot('trade-same-item')
    page.evaluate("socialFixture.trade('both_ready',5)")
    visible(page, '[data-trade-action="confirm"]', scroll=True).click()
    commit = visible(page, '[data-trade-action="commit"]', scroll=True)
    assert commit.is_enabled()
    shot('trade-check')
    # Hold the old keyboard activation across a revised quote. It must not
    # reach commit or another action when the browser dispatches keyup.
    commit.focus()
    page.keyboard.down('Space')
    try:
        page.evaluate("socialFixture.trade('conflict',6)")
    finally:
        page.keyboard.up('Space')
    assert commit.is_hidden() or commit.is_disabled()
    assert visible(page, '[data-trade-action="cancel"]', scroll=True).is_enabled()
    shot('trade-repriced')
    close(page, 'chat-panel')
    front(page, 'chat-panel')
    tab(page, 'trade')
    assert commit.is_hidden() or commit.is_disabled()
    close(page, 'chat-panel')
    front(page, 'chat-panel')
    tab(page, 'trade')
    page.evaluate("socialFixture.trade('both_ready',5)")
    visible(page, '[data-trade-action="confirm"]',scroll=True).click()
    panel = page.locator('#social-trade')
    for change, label in [(True,'replaced'),('mismatch','id-mismatch')]:
        if change=='mismatch':
            page.evaluate("socialFixture.trade('both_ready',5)")
            visible(page, '[data-trade-action="confirm"]',scroll=True).click()
        commit = visible(page, '[data-trade-action="commit"]',scroll=True)
        commit.focus()
        page.keyboard.down('Space')
        try:
            page.evaluate("value=>socialFixture.tradeAppearance(value)",change)
        finally:
            page.keyboard.up('Space')
        assert '交易对象已变化' in panel.inner_text() and '5 金币' in panel.inner_text()
        assert not panel.locator('button,input,select').count()
        assert page.evaluate('socialUI.trade.locked && !socialUI.review')
        shot('trade-peer-'+label)
        page.evaluate("socialFixture.tradeAppearance(false)")
    for evidence,phrase in [('assets_only','尚缺成交通知'),('settled_notice','后来收到成交通知'),
                            ('conflict','与本次交易不符')]:
        page.evaluate('socialFixture.lateTrade',evidence)
        text=panel.inner_text()
        assert phrase in text and '交易仍锁定' in text and '5 金币' in text,text
        assert '已成交' not in text and 'sealed' not in text and '尚未收到完整' not in text
        assert not panel.locator('button,input,select').count()
        assert panel.evaluate('n=>n.scrollWidth<=n.clientWidth+1&&!scrollY')
        shot('trade-late-'+evidence)
    for amount in (0,-9):
        page.evaluate('socialFixture.pendingComparison',amount)
        text=panel.inner_text()
        assert f'金币 {amount}，背包变化 {int(bool(amount))} 格' in text and '勿重发' in text,text
        assert '交易结果仍未确认' in text and 'East' not in text and 'sealed' not in text
        assert not panel.locator('button,input,select,.social-offers').count()
        assert panel.evaluate('n=>n.scrollWidth<=n.clientWidth+1&&!scrollY')
        shot('trade-pending-'+str(abs(amount)))
    # Remove the private offer during the actual confirmation key press.
    page.evaluate("socialFixture.trade('both_ready',5)")
    visible(page, '[data-trade-action="confirm"]', scroll=True).click()
    commit = visible(page, '[data-trade-action="commit"]', scroll=True)
    commit.focus()
    page.keyboard.down('Space')
    try:
        page.evaluate('socialFixture.privateTradeLock()')
    finally:
        page.keyboard.up('Space')
    text = panel.inner_text()
    assert '交易状态待核，请勿重发' in text and 'East' not in text and '金币' not in text,text
    assert not page.locator('#social-status').inner_text()
    assert not panel.locator('button,input,select,.social-offers').count()
    assert page.evaluate('socialUI.trade.locked && !socialUI.review && !socialUI.trade.peer')
    shot('trade-private-lock')
    close(page, 'chat-panel')
    page.evaluate("socialFixture.trade('cancelled')")
    page.evaluate("socialFixture.tradeAppearance(false)")
    settle(page)
    posts = page.evaluate('n=>socialFixture.posts.slice(n)', start)
    assert len(posts) == 5, posts
    assert posts[2]['path'] == '/api/chat/contact' and posts[2]['body']['action'] == 'decline'
    assert all(p['path'] == '/api/party' and p['body']['action'] == 'leave' for p in posts[3:])
    assert posts[3]['body']['revision'] < posts[4]['body']['revision']
    assert posts[0]['path'] == '/api/chat/channel' and posts[0]['body']['text'] == '附近你好iqm'
    assert posts[1]['path'] == '/api/chat/contact' and posts[1]['body']['name'] == 'East'
    assert not page.evaluate('__offlineForbidden')
    report['checks'].append(dict(viewport=size, synthetic_posts=['local', 'friend_invite', 'friend_decline', 'leave_missing', 'leave_observed'],
                                 trade_writes=0, party_writes=2, guild_writes=0,
                                 guild_revoked=True, stale_commit=False))


def clerk_item(page, out, report, size):
    panel = page.locator('#social-guild')
    for action,word,count in [('deposit','存入','10 → 9'),('withdraw','取回','9 → 10'),
                              ('reserve','接收准备','9 → 9'),('give','交存','9 → 8'),('take','领取','9 → 10')]:
        start = page.evaluate('socialFixture.clerk.length')
        page.evaluate('action=>socialFixture.clerkItem(action)',action)
        front(page,'chat-panel')
        tab(page,'guild')
        def hit(label):
            node = visible(page,panel.get_by_role('button',name=label,exact=True),scroll=True)
            node.hover()
            node.click()
        hit('核对'+word+' 1 瓶超级药水')
        assert count in panel.inner_text() and '金币不变' in panel.inner_text()
        visible(page,panel.get_by_text('本地确认还剩'),scroll=True)
        if action in ('reserve','give','take'):
            notice = dict(reserve='暂停其他操作',give='无法自行撤回',take='交存的药水')[action]
            info = visible(page,panel.locator('p').filter(has_text=notice),scroll=True)
            assert 'East' in info.inner_text() and info.evaluate('n=>n.scrollWidth<=n.clientWidth+1 && !scrollY')
        scene(page,report['scenes'],out,size+'-clerk-'+action)
        hit('取消')
        assert not panel.get_by_text('确认'+word).count()
        assert page.evaluate('n=>socialFixture.clerk.slice(n)',start)==['preview']
        hit('核对'+word+' 1 瓶超级药水')
        hit('确认'+word)
        visible(page,panel.get_by_text('未移动物品' if action=='reserve' else '请重登后查看'),scroll=True)
        assert not panel.locator('[data-vault-item],[data-vault]').count()
        assert not page.evaluate('__offlineForbidden')
        assert page.evaluate('n=>socialFixture.clerk.slice(n)',start)==['preview','preview',action]
        scene(page,report['scenes'],out,size+'-clerk-'+action+'-check')
        close(page,'chat-panel')
    for stage,phrase in [('stored','交存已核对'),('received','等待会长复核'),('reviewed','其他操作仍暂停'),
                         ('delivered','双方核对完成')]:
        page.evaluate("stage=>socialFixture.clerkItem('pair-'+stage)",stage)
        front(page,'chat-panel')
        tab(page,'guild')
        visible(page,'[data-vault="read"]',scroll=True).click()
        visible(page,panel.get_by_text(phrase),scroll=True)
        assert not panel.locator('[data-vault-item],[data-vault]').count()
        scene(page,report['scenes'],out,size+'-recheck-'+stage)
        close(page,'chat-panel')
    page.evaluate("socialFixture.clerkItem('pair-delivered-donor')")
    front(page,'chat-panel')
    tab(page,'guild')
    visible(page,'[data-vault="read"]',scroll=True).click()
    visible(page,panel.get_by_text('宠物占用'),scroll=True)
    assert '双方核对完成' not in panel.inner_text() and '限制已解除' not in panel.inner_text()
    close(page,'chat-panel')
    start = page.evaluate('socialFixture.storeChecks()')
    page.evaluate("socialFixture.clerkItem('pair-reconciled')")
    front(page,'chat-panel')
    tab(page,'guild')
    notice = visible(page,panel.get_by_text('交接限制已解除'),scroll=True)
    assert notice.evaluate('n=>n.scrollWidth<=n.clientWidth+1 && !scrollY')
    assert not panel.locator('[data-vault-item],[data-vault]').count()
    assert page.evaluate('socialFixture.storeChecks()')==start
    scene(page,report['scenes'],out,size+'-recheck-reconciled')
    close(page,'chat-panel')
    report['checks'].append(dict(viewport=size,clerk_previews=10,clerk_simulated_confirmations=5,
                                 game_writes=0,synthetic=True))


def clerk_expiry(page, out, report):
    # Local synthetic time only, after the real-clock scenes have finished.
    page.clock.install()
    for width,height in VIEWPORTS:
        size = f'{width}x{height}'
        page.set_viewport_size(dict(width=width,height=height))
        page.evaluate("socialFixture.clerkItem('take')")
        front(page,'chat-panel')
        tab(page,'guild')
        panel = page.locator('#social-guild')
        start = page.evaluate('socialFixture.clerk.length')
        review = panel.get_by_role('button',name='核对领取 1 瓶超级药水',exact=True)
        visible(page,review,scroll=True).click()
        confirm = panel.get_by_role('button',name='确认领取',exact=True)
        visible(page,confirm,scroll=True).focus()
        page.keyboard.down('Space')
        try:
            page.clock.fast_forward(31000)
        finally:
            page.keyboard.up('Space')
        assert not confirm.count()
        visible(page,review,scroll=True)
        assert '确认已过期' in page.locator('#social-status').inner_text()
        assert page.evaluate('n=>socialFixture.clerk.slice(n)',start)==['preview']
        assert not page.evaluate('__offlineForbidden')
        scene(page,report['scenes'],out,size+'-clerk-expired')
        close(page,'chat-panel')
        report['checks'].append(dict(viewport=size,clerk_expiry=True,synthetic=True,game_writes=0))


def transfer_expiry(page, out, report):
    # Uses the synthetic browser clock installed for the clerk above.
    for width,height in VIEWPORTS:
        size = f'{width}x{height}'
        page.set_viewport_size(dict(width=width,height=height))
        front(page,'chat-panel')
        tab(page,'guild')
        panel = page.locator('#social-guild')
        for status,label in [('propose','转让'),('accept','接任')]:
            before = page.evaluate('socialFixture.posts.length')
            page.evaluate('socialFixture.transfer',status)
            review = panel.get_by_role('button',name='核对'+label+'会长',exact=True)
            visible(page,review,scroll=True).click()
            confirm = panel.locator('[data-transfer^="确认"]')
            visible(page,confirm,scroll=True).focus()
            page.keyboard.down('Space')
            try:
                page.clock.fast_forward(31000)
            finally:
                page.keyboard.up('Space')
            assert not confirm.count() and not page.evaluate('!!socialUI.transferDraft')
            if status=='propose':
                visible(page,review,scroll=True)
                assert '转让确认已过期' in page.locator('#social-status').inner_text()
            else:
                assert not review.count()
                visible(page,panel.get_by_text('本地接任答复窗口已关闭'),scroll=True)
            assert page.evaluate('socialFixture.posts.length')==before
            assert not page.evaluate('__offlineForbidden')
            scene(page,report['scenes'],out,size+'-transfer-expired-'+status)
            report['checks'].append(dict(viewport=size,transfer_expiry=status,synthetic=True,game_writes=0))
        close(page,'chat-panel')


def verify(page, out, report):
    report.update(synthetic=True, player_time_seconds=0, scenes={}, limits=[
        'DOM composition events only. No system IME candidate interaction.',
        'All social inputs are synthetic, without accounts, network gameplay or settlement.'])
    page.set_default_timeout(5000)
    seed(page)
    page.evaluate((ROOT/FIXTURE).read_text())
    for width, height in VIEWPORTS:
        page.set_viewport_size(dict(width=width, height=height))
        settle(page)
        exercise(page, out, report, f'{width}x{height}')
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        settle(page)
        clerk_item(page,out,report,f'{width}x{height}')
    clerk_expiry(page,out,report)
    transfer_expiry(page,out,report)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(run_page(args.output, 'social-scenes-', SOURCES, verify))
