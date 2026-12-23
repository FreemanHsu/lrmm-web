"""rc6/rc7 / relations / three empty synthetic players. Ordinary Chrome controls only."""
import argparse
from pathlib import Path
import platform
import subprocess
import tempfile
import time
import traceback

from ..lab import BASE, ROOT, Installation
from ..party.main import OUTPUT, assets, click, digest, log, panel, refresh, save, social, ui
from ..social import main as s
from ..competition.main import hold
from .checks import fresh, roster, guild_guard, reject, prefix, check_writes, group_name, transition, reply_fields

SOCIAL=BASE+'/api/social'
VIEW=SOCIAL+'/view'
GUILD=BASE+'/api/guild'
ENDPOINTS={BASE+'/api/'+path for path in ('social','guild','trade','party')}


def resume(p,held,code):
    route,cmd=held
    with p.expect_response(route.request.url) as reply:
        route.continue_()
    r=reply.value
    assert r.request.post_data_json==cmd
    reject(r.status,r.json(),code)
    log('denied',action=cmd['action'],request_id=cmd['request_id'],status=r.status,code=code)


def panels_off(p):
    s.close(p)
    for name in ('party','trade'):
        node=p.locator('#'+name+'-close')
        if node.is_visible():
            node.click()


def party(p):
    if not p.locator('#party-panel').is_visible():
        panels_off(p)
        p.locator('#party-toggle').click()
    p.locator('#party-panel').wait_for()


def act_party(p,kind,target='',*,current=None):
    party(p)
    selector=f'#party-body [data-action="{kind}"]'
    if target:
        selector+=f'[data-target="{target}"]'
    if kind in ('invite','transfer','remove','leave'):
        assert current and current['party']['self']==p.locator('#world').get_attribute('data-player')
        group=current['party']
        assert group['id'] and group['version']>0
        selector+=f'[data-key="{group["id"]}"]:enabled'
    cmd=click(p,selector,'party')
    if current:
        assert cmd['key']==group['id'] and cmd['party_version']==group['version']
    assert cmd['action']==kind and cmd.get('target','')==target
    log('party',action=kind,target=target,party_version=cmd['party_version'])


def checked_team(p,expected,leader,offline=(),*,after=None):
    party(p)
    # A new command must not use an invite button which survived an old poll.
    # Wait for the visible roster first, then observe a subsequent ordinary poll.
    if expected:
        p.locator('#party-title').filter(has_text=f'{len(expected)} / 6').wait_for()
        p.locator(f'#party-body [data-member="{leader}"] .party-line > span').filter(has_text='队长').wait_for()
    else:
        p.locator('#party-body [data-action=create]').wait_for()
    assert p.locator('#party-body [data-member]').count()==len(expected)
    for uid in expected:
        online=str(uid not in offline).lower()
        p.locator(f'#party-body [data-member="{uid}"][data-online="{online}"]').wait_for()
    state=social(p)
    key=roster(state,expected,leader,offline)
    if expected:
        transition(state,after)
    for uid in expected:
        node=p.locator(f'#party-body [data-member="{uid}"]')
        node.wait_for()
        absent=uid in offline
        assert node.get_attribute('data-online')==str(not absent).lower()
        role=node.locator('.party-line > span').inner_text().split(' · ')
        assert ('队长' if uid==leader else '队员') in role
        for meter in ('hp','mp'):
            bar=node.locator('.'+meter)
            assert bar.is_hidden()==absent
            if not absent:
                row,=[m for m in state['party']['members'] if m['id']==uid]
                assert bar.text_content()==f'{meter.upper()} {row[meter]} / {row["max_"+meter]}'
        if absent:
            assert '席位保留至' in node.inner_text()
    log('roster',party=key,version=state['party']['version'],members=list(expected),leader=leader,offline=list(offline))
    return state


def timed_out_view(p,token):
    panels_off(p)
    p.bring_to_front()
    s.draft(p,'team',token)
    if not p.locator('#minimap-panel').is_visible():
        p.locator('#minimap-toggle').click()
    p.locator('#minimap-canvas[aria-label*="同屏队友 2 人"]').wait_for()
    delayed=[]
    p.route(VIEW,lambda route:delayed.append(route),times=1)
    with p.expect_request(VIEW):
        p.wait_for_timeout(50)
    for _ in range(50):
        if delayed:
            break
        p.wait_for_timeout(20)
    route,=delayed
    start=time.monotonic()
    p.locator('#minimap-canvas:not([aria-label*="同屏队友"])').wait_for(timeout=6000)
    elapsed=time.monotonic()-start
    assert '同屏队友' not in p.locator('#minimap-legend').inner_text()
    assert p.locator('#chat-text').input_value()==token
    ui.shot(p,'expired-markers')
    route.abort()
    p.locator('#party-body [data-member]').first.wait_for(state='detached')
    p.locator('#chat-panel').wait_for(state='hidden')
    assert not p.locator('#chat-text').input_value() and not p.locator('#party-body [data-member]').count()
    assert not p.locator('#social-list [data-name]').count()
    p.locator('#minimap-canvas[aria-label*="同屏队友 2 人"]').wait_for()
    p.locator('#minimap-toggle').click()
    s.chat(p)
    assert not p.locator('#chat-text').input_value() and p.locator('#social-channel').input_value()=='nearby'
    log('view-timeout',held_seconds=elapsed,cleared_on_failed_poll=True,markers_back=True)


def directory(p,key,name,intro,size):
    assert not s.guild(p)
    card=p.locator(f'#guild-body [data-guild="{key}"]')
    assert f'{name} · {size} 人' in card.inner_text() and intro in card.inner_text()
    assert not p.locator('#guild-body [data-member], #guild-notice-text').count()


def edit(p,key,field,text,expected=None):
    # The client discards form fields on version changes. Synchronize before typing.
    if expected:
        p.locator(f'#guild-body[data-version="{expected}"]').wait_for()
    initial=s.guild(p)
    assert initial['id']==key and len(text)==120
    if expected:
        assert initial['version']==expected
    entry=p.locator('#guild-'+field)
    button=p.locator('#guild-'+field+'-save')
    entry.fill(text+'界')
    assert entry.get_attribute('aria-invalid')=='true' and button.is_disabled()
    ui.shot(p,'too-long-'+field)
    entry.fill(text)
    assert entry.get_attribute('aria-invalid')=='false' and button.is_enabled()
    version=initial['version']
    selector=f'#guild-body[data-version="{version}"] [data-action="{field}"][data-key="{key}"]'
    cmd=s.request(p,selector,field,'guild')
    assert cmd['text']==text and cmd['guild_version']==version
    current=s.guild(p)
    assert current['version']>version and current[field]==text and text in p.locator('#guild-'+field+'-text').text_content()
    log('length',field=field,rejected=121,accepted=120,version=current['version'])
    return current['version']


def leader_only(p):
    assert '会长退出前须先转让会长' in p.locator('#guild-body').inner_text()
    assert not p.locator('#guild-body [data-action=leave]').count()
    assert p.locator('#guild-disband').is_visible()


class Run(s.Session):
    def __init__(self,browser):
        super().__init__(browser)
        self.sent=[]
        self.received=[]
        self.replies=[]
        self.pending={}
        self.names=ui.NAMES[:3]

    def enter(self,k):
        p=self.pages[k]=ui.open_page(self.browser)
        stream=p.context.new_cdp_session(p)
        stream.send('Network.enable')
        stream.on('Network.eventSourceMessageReceived',lambda e:self.frame(e['data']))

        def dialog(d):
            expected=self.pending.pop(k,None)
            if expected and d.type=='confirm' and d.message==expected:
                d.accept()
            else:
                self.errors.append('unexpected dialog')
                d.dismiss()

        def observe(req):
            if req.url in ENDPOINTS:
                cmd=req.post_data_json
                self.sent.append(cmd['request_id'])
                log('submit',player=k,action=cmd['action'],request_id=cmd['request_id'],
                    endpoint=req.url.split('/')[-1],guild_version=cmd.get('guild_version'),
                    party_version=cmd.get('party_version'),channel=cmd.get('channel'))
            elif req.url in (BASE+'/api/game',BASE+'/api/move'):
                self.errors.append('unexpected gameplay write')

        def receive(reply):
            if reply.url in ENDPOINTS:
                cmd=reply.request.post_data_json
                try:
                    data=reply.json()
                except Exception:
                    data={}
                    self.errors.append('unreadable reply')
                fields=reply_fields(cmd['request_id'],reply.status,data)
                self.replies.append(dict(fields,player=k,action=cmd['action']))
                self.received.append(cmd['request_id'])
                log('reply',**self.replies[-1])
                if reply.status==200 and fields['received_id']!=cmd['request_id']:
                    self.errors.append('unmatched reply')

        p.on('request',observe)
        p.on('response',receive)
        p.on('dialog',dialog)
        idx='ABC'.index(k)
        chars=ui.login(p,k)
        if k in self.ids:
            hero,=chars
            assert hero['name']==self.names[idx] and hero['id']==self.ids[k]
        else:
            assert not chars
            self.ids[k]=ui.create(p,idx)
        p.locator('#character-selection label').filter(has_text=self.names[idx]).click()
        with p.expect_response(BASE+'/api/characters/select') as reply:
            ui.click(p,'进入游戏')
        assert reply.value.status==202
        ui.phase(p,'online')
        state=refresh(p)
        assert state['world']['map']=='057' and state['world']['player']['id']==self.ids[k]
        assert assets(state)==self.initial.setdefault(k,assets(state))
        p.locator('#social-toggle').wait_for()
        log('entered',key=k,epoch=state['epoch'],cid=self.ids[k])
        return p

    def expect(self,k,message):
        assert not self.pending and not self.errors
        self.pending[k]=message

    def friends(self):
        a,b,c=self.pages.values()
        an,bn,cn=self.names
        for p in (a,b,c):
            state=social(p)
            assert not any(state[x] for x in ('friends','incoming','outgoing','blocked','team','guild'))
            s.chat(p,'friends')
        # Deliberately race two real requests for the same unordered pair.
        b.locator('#social-name').fill(an)
        pending=hold(b,'#social-request','request',SOCIAL)
        a.locator('#social-name').fill(bn)
        s.request(a,'#social-request','request')
        resume(b,pending,'SOCIAL_STATE')
        incoming=s.contact('incoming',an)
        outgoing=s.contact('outgoing',bn)
        b.locator(incoming).wait_for()
        pending=hold(b,incoming+' [data-action=accept]','accept',SOCIAL)
        s.request(a,outgoing+' [data-action=cancel]','cancel')
        resume(b,pending,'SOCIAL_STATE')
        for p in (a,b):
            page=social(p)
            assert not any(page[x] for x in ('friends','incoming','outgoing'))
        s.friendship(a,b,'reject')
        s.friendship(a,b,'accept')
        a.locator('#social-name').fill(cn)
        s.request(a,'#social-request','request')
        s.request(c,incoming+' [data-action=accept]','accept')
        for i,name in enumerate((bn,bn,cn)):
            s.chat(a,'friends')
            a.locator(s.contact('friends',name)+' [data-action=private]').click()
            assert a.locator('#chat-recipient').input_value()==name
            assert a.locator('#social-channel').input_value()=='private'
            assert a.locator('#chat-text:focus').count()==1
            assert a.locator('#chat-text').input_value()==(self.token if i==1 else '')
            if not i:
                a.locator('#chat-text').fill(self.token)
        private='仅给丙'+self.token
        a.locator('#chat-text').fill(private)
        cmd=s.request(a,'#chat-send','send')
        assert cmd['channel']=='private' and cmd['target']==cn
        s.seen(c,private)
        s.hidden(b,[private])
        self.expect('A',f'确认删除好友「{bn}」？')
        s.chat(a,'friends')
        s.request(a,s.contact('friends',bn)+' [data-action=remove]','remove')
        assert {r['name'] for r in social(a)['friends']}=={cn} and not social(b)['friends']
        assert not social(a)['blocked'] and not social(b)['blocked']
        ui.shot(a,'friend-removed')
        world='同行'+self.token
        s.send(c,'world',world)
        for p in (a,b):
            s.seen(p,world)
            assert p.locator('#social-channel option[value=announcement]').is_disabled()
        log('friends-race-delete',focus=True,world_received=2)

    def parties(self):
        a,b,c=self.pages.values()
        x,y,z=self.ids.values()
        for p in (a,b,c):
            panels_off(p)
            p.locator('#world[data-peers="2"]').wait_for()
        panel(a)
        panel(b)
        click(a,f'#trade-body [data-action=invite][data-target="{y}"]','trade')
        b.locator('#trade-cancel').filter(has_text='拒绝交易').wait_for()
        click(b,'#trade-cancel','trade')
        for p in (a,b):
            p.locator('#trade-toggle[data-active=false]').wait_for()
            assert social(p)['trade']['phase']=='idle'
            panels_off(p)
        act_party(a,'create')
        solo=checked_team(a,[x],x)
        act_party(a,'invite',y,current=solo)
        act_party(b,'reject')
        a.locator(f'#party-body [data-action=invite][data-target="{y}"]').wait_for()
        solo=checked_team(a,[x],x)
        assert not solo['party']['outgoing']
        act_party(a,'invite',y,current=solo)
        act_party(b,'accept')
        pair=checked_team(a,[x,y],x,after=solo)
        act_party(a,'invite',z,current=pair)
        act_party(c,'accept')
        before=checked_team(a,[x,y,z],x,after=pair)
        checked_team(c,[x,y,z],x)
        panels_off(c)
        self.leave('C')
        reserved=checked_team(a,[x,y,z],x,[z],after=before)
        ui.shot(a,'reserved')
        c=self.enter('C')
        back=checked_team(a,[x,y,z],x,after=reserved)
        assert back['party']['id']==before['party']['id']
        checked_team(c,[x,y,z],x)
        timed_out_view(a,'不送出'+self.token)
        self.expect('A',f'确认把队长转交给「{self.names[1]}」？')
        current=checked_team(a,[x,y,z],x)
        assert current['party']['version']==back['party']['version']
        act_party(a,'transfer',y,current=current)
        switched=checked_team(a,[x,y,z],y,after=current)
        owner=checked_team(b,[x,y,z],y,after=current)
        assert switched['party']['version']==owner['party']['version']
        assert not a.locator('#party-body [data-action=remove],#party-body [data-action=transfer]').count()
        ui.shot(b,'new-leader')
        for p in (a,c):
            panels_off(p)
        old,stale,new=['队伍'+k+self.token for k in ('原','旧','新')]
        scope=s.send(c,'team',old)['scope']
        s.seen(a,old)
        s.draft(c,'team',stale)
        held=hold(c,'#chat-send','send',SOCIAL)
        assert held[1]['scope']==scope
        self.expect('B',f'确认移除队员「{self.names[2]}」？')
        act_party(b,'remove',z,current=owner)
        resume(c,held,'SOCIAL_DENIED')
        c.locator('#social-channel option[value=team]:disabled').wait_for(state='attached')
        assert c.locator('#chat-text').input_value()=='' and c.locator('#social-channel').input_value()=='nearby'
        assert not s.hidden(c,[old,stale])['team']
        assert not s.hidden(a,[stale])['party']['outgoing']
        ui.shot(c,'removed')
        removed=checked_team(b,[x,y],y,after=owner)
        act_party(b,'invite',z,current=removed)
        act_party(c,'accept')
        now=checked_team(c,[x,y,z],y,after=removed)
        assert now['team_scope'] and scope!=now['team_scope']
        panels_off(c)
        s.hidden(c,[old,stale])
        assert s.send(c,'team',new)['scope']==now['team_scope']
        s.seen(a,new)
        previous=removed
        remaining=[x,y,z]
        for key,p in (('C',c),('A',a),('B',b)):
            current=checked_team(p,remaining,y,after=previous)
            self.expect(key,'确认退出当前队伍？')
            act_party(p,'leave',current=current)
            previous=current
            remaining.remove(self.ids[key])
            assert not self.pending
            checked_team(p,[],'')
            panels_off(p)
            s.hidden(p,[old,new,stale])
        log('team-exit',old_scope_denied=True,reserved_login=True)

    def guilds(self):
        a,b,c=self.pages.values()
        x,y,z=self.ids.values()
        ids=[x,y,z]
        name=self.name
        intro='公开简介'
        for p in (a,b):
            assert not s.guild(p)
            p.locator('#guild-title').fill(name)
            p.locator('#guild-intro').fill(intro)
        held=hold(b,'#guild-create','create',GUILD)
        created=s.act(a,'create')
        assert created['title']==held[1]['title']==name
        resume(b,held,'GUILD_NAME_TAKEN')
        new=s.guild(a)
        key=new['id']
        assert new['name']==name
        s.validate_roles(new,key,{x:'leader'})
        leader_only(a)
        directory(b,key,name,intro,1)
        s.act(b,'apply',key)
        b.locator(f'#guild-body [data-action=withdraw][data-key="{key}"]').wait_for()
        assert not b.locator(f'#guild-body [data-action=apply][data-key="{key}"]').count()
        a.locator(f'#guild-body [data-action=approve][data-target="{y}"]').wait_for()
        s.act(b,'withdraw',key)
        a.locator(f'#guild-body [data-action=approve][data-target="{y}"]').wait_for(state='detached')
        assert not s.guild(a)['applicants']
        s.act(b,'apply',key)
        s.act(a,'approve',key,y)
        s.act(a,'promote',key,y)
        s.roles(b,key,{x:'leader',y:'deputy'})
        assert not b.locator('#guild-intro').count() and not b.locator('#guild-disband').count()
        long_intro=('新简介'+self.token).ljust(120,'介')
        notice=('会内'+self.token).ljust(120,'告')
        version=edit(a,key,'intro',long_intro)
        edit(b,key,'notice',notice,expected=version)
        directory(c,key,name,long_intro,2)
        s.hidden(c,[notice])
        ui.shot(c,'public-directory')
        s.act(b,'invite',key,z)
        invitation=c.locator(f'#guild-body [data-action=decline][data-key="{key}"]')
        invitation.wait_for()
        s.act(b,'revoke',key,z)
        invitation.wait_for(state='detached')
        assert not social(c)['guild_view']['invitations']
        for answer in ('decline','accept'):
            s.act(b,'invite',key,z)
            invitation.wait_for()
            s.act(c,answer,key)
            if answer=='decline':
                b.locator(f'#guild-body [data-action=invite][data-target="{z}"]').wait_for()
        full={x:'leader',y:'deputy',z:'member'}
        g=s.roles(b,key,full)
        assert g['intro']==long_intro and g['notice']==notice
        s.roles(c,key,full)
        assert not c.locator('#guild-body [data-action=kick],#guild-intro,#guild-notice').count()
        stale='失效公告'+self.token
        b.locator('#guild-notice').fill(stale)
        old=hold(b,'#guild-notice-save','notice',GUILD)
        assert old[1]['guild_version']==g['version'] and old[1]['text']==stale
        s.act(a,'demote',key,y)
        resume(b,old,'STALE_GUILD')
        simple={x:'leader',y:'member',z:'member'}
        assert s.roles(b,key,simple)['notice']==notice and not b.locator('#guild-notice').count()
        s.hidden(c,[stale])
        s.roles(a,key,simple)
        leader_only(a)
        ui.shot(a,'leader-restrictions')
        self.expect('A',f'确认把「{name}」的会长转让给「{self.names[1]}」？')
        s.act(a,'transfer',key,y)
        target={x:'member',y:'leader',z:'member'}
        s.roles(a,key,target)
        assert a.locator('#guild-leave').is_visible() and not a.locator('#guild-intro').count()
        s.roles(b,key,target)
        leader_only(b)
        self.expect('B',f'确认将「{self.names[2]}」移出公会？')
        s.act(b,'kick',key,z)
        assert not s.guild(c)
        assert not s.hidden(c,[notice])['guild']
        s.act(c,'apply',key)
        s.act(b,'approve',key,z)
        s.roles(a,key,target)
        self.expect('A',f'确认退出「{name}」？')
        s.act(a,'leave',key)
        s.act(a,'apply',key)
        s.act(b,'approve',key,x)
        s.roles(a,key,target)
        secret='解散前'+self.token
        s.send(a,'guild',secret)
        for p in (b,c):
            s.seen(p,secret)
        s.draft(c,'guild','不外发'+self.token)
        version=guild_guard(s.roles(b,key,target),key,name,ids,y)
        review=b.locator('#guild-review')
        writes=len(self.sent)
        b.locator('#guild-disband').click()
        assert f'解散「{name}」？全部 3 名成员将离会，无法撤销。' in review.inner_text()
        ui.shot(b,'cancel-disband')
        b.locator('#guild-disband-cancel').click()
        assert review.is_hidden() and len(self.sent)==writes
        assert guild_guard(s.guild(b),key,name,ids,y)==version
        assert b.locator('#guild-body').get_attribute('data-version')==str(version)
        b.locator('#guild-disband').click()
        confirm=f'#guild-review [data-action=disband][data-key="{key}"]'
        assert review.is_visible() and b.locator(confirm).count()==1
        sent=s.request(b,confirm,'disband','guild')
        assert sent['key']==key and sent['guild_version']==version and len(self.sent)==writes+1
        c.locator('#social-channel option[value=guild]:disabled').wait_for(state='attached')
        assert c.locator('#social-channel').input_value()=='nearby' and not c.locator('#chat-text').input_value()
        self.retired=(name,notice,stale,secret)
        for p in (a,b,c):
            self.retirement(p)
        log('disband',guild=key,version=version,cancelled_first=True)
        return key

    def retirement(self,p):
        assert not s.guild(p)
        page=s.hidden(p,self.retired)
        assert not page['guild'] and not page['guild_scope'] and not page['team']
        assert not page['guild_view']['current'] and not page['guild_view']['guild']
        assert not page['guild_view']['applications'] and not page['guild_view']['invitations']
        assert not p.locator('#guild-notice-save,#guild-disband,#guild-body [data-member]').count()

    def relog(self):
        for k in 'ABC':
            self.leave(k)
        x,y,z=self.ids.values()
        for k in 'ABC':
            p=self.enter(k)
            self.retirement(p)
            state=social(p)
            assert [v['id'] for v in state['friends']]=={'A':[z],'B':[],'C':[x]}[k]
            assert not state['incoming'] and not state['outgoing']
            ui.shot(p,'returned-'+k)
            log('relogin-clean',player=k,remaining_friends=len(state['friends']))

    def history(self):
        a,b,c=self.pages.values()
        an,bn,_=self.names
        for p in (a,b):
            s.chat(p)
        # Only these two accounts participate in the volume sample.
        # Separate windows by the last confirmed response, never by client clock edits.
        last=time.monotonic()
        texts=[]
        for batch in range(6):
            remain=10.3-(time.monotonic()-last)
            if remain>0:
                a.wait_for_timeout(1000*remain)
            for sender,recipient in ((a,bn),(b,an)):
                for _ in range(5 if batch<5 else 1):
                    msg=f'翻阅{len(texts):02d}'+self.token
                    s.send(sender,'private',msg,recipient)
                    texts.append(msg)
                if not batch and sender==a:
                    s.draft(a,'private','被限流'+self.token,bn)
                    s.request(a,'#chat-send','send',error=(429,'RATE_LIMITED'))
                    a.locator('#chat-clear').click()
            last=time.monotonic()
        s.seen(a,texts[-1])
        s.seen(b,texts[-1])
        s.hidden(c,texts+['被限流'+self.token])
        feed=a.locator('#chat-messages')
        ids=lambda:feed.locator('li').evaluate_all('els=>els.map(n=>n.dataset.id)')
        before=ids()
        assert len(before)==50 and a.locator('#social-older').is_visible()
        feed.focus()
        a.keyboard.press('Home')
        a.wait_for_function("()=>document.querySelector('#chat-messages').scrollTop<2")
        old=feed.evaluate('n=>[n.scrollTop,n.scrollHeight]')
        with a.expect_response(lambda r:r.url==VIEW and bool(r.request.post_data_json.get('before'))) as page:
            a.locator('#social-older').click()
        assert page.value.status==200 and page.value.request.post_data_json['before']==before[0]
        feed.locator('li').nth(50).wait_for()
        after=ids()
        prefix(before,after)
        top,height=feed.evaluate('n=>[n.scrollTop,n.scrollHeight]')
        assert abs(top-old[0]-(height-old[1]))<=2
        rows=feed.locator('li p').all_text_contents()
        assert all(rows.count(t)==1 for t in texts) and '被限流'+self.token not in rows
        ui.shot(a,'history')
        log('history',latest=len(before),older=len(after)-len(before),private=len(texts),rate_limited=1,
            anchor_error=abs(top-old[0]-(height-old[1])))
        feed.focus()
        a.keyboard.press('End')
        bottom="()=>{const x=document.querySelector('#chat-messages');return x.scrollHeight-x.scrollTop-x.clientHeight<2}"
        a.wait_for_function(bottom)
        s.send(b,'private','尾页'+self.token,an)
        s.seen(a,'尾页'+self.token)
        a.wait_for_function(bottom)
        log('bottom-follow')

    def inventory(self,p):
        names=['chat-panel','party-panel','trade-panel','guild-panel']
        nodes={}
        start=len(self.sent)
        panels_off(p)
        for name in names:
            if name=='chat-panel':
                s.chat(p)
            elif name=='guild-panel':
                s.guild(p)
            elif name=='party-panel':
                party(p)
            else:
                panel(p)
            parent=p.locator('#'+name)
            parent.wait_for()
            nodes[name]=parent.locator('button,input,textarea,select').evaluate_all(
                """els=>els.map(x=>[x.id,x.dataset.action||'',x.tagName,x.disabled])
                     .filter(([id,action])=>id||action)""")
            ui.shot(p,'controls-'+name)
            panels_off(p)
        assert len(self.sent)==start
        save('visible-panels',nodes)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('installation',choices=['rc6','rc7'])
    ap.add_argument('group',type=group_name)
    ap.add_argument('--history',action='store_true')
    args=ap.parse_args()
    site=Installation(args.installation)
    ui.credentials=site.players(args.group)
    fresh(args.group,ui.credentials)
    ui.BASE,ui.URL=BASE,BASE+'/?mode=remake'
    assert OUTPUT.resolve()==OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    ui.ART=Path(tempfile.mkdtemp(prefix='relations-',dir=OUTPUT))
    print(ui.ART,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=['--no-proxy-server'])
        run=Run(browser)
        try:
            save('run',dict(site.proof,group=args.group,system_id=site.system_id,
                 rules=site.baseline['rules_digest'],platform=platform.platform(),chrome=browser.version,
                 head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 scripts={f.name:digest(f) for f in Path(__file__).parent.glob('*.py')},
                 history=args.history,net_time_credit=0))
            for k in 'ABC':
                run.enter(k)
            save('roles',dict(ids=run.ids,names=run.names))
            run.inventory(run.pages['A'])
            run.friends()
            run.parties()
            key=run.guilds()
            run.relog()
            assert not run.pending and not run.errors and not ui.errors
            check_writes(run.sent,run.received)
            save('core',dict(guild=key,disbanded=True,relogins=3,writes=len(run.sent)))
            if args.history:
                run.history()
            for k in 'ABC':
                run.leave(k)
            assert run.frames and not run.pending and not run.errors and not ui.errors
            assert not ui.paths['/live-connection.js']
            assert ui.paths['/api/login']==ui.paths['/api/logout']==ui.paths['/api/characters/select']==7
            check_writes(run.sent,run.received)
            site.check()
            save('result',dict(ids=run.ids,guild=key,retired=True,history=args.history,
                 frames=run.frames,writes=len(run.sent),logins=7))
            print('verified relations',flush=True)
        except Exception:
            save('failure',dict(submitted=run.sent,received=run.received,replies=run.replies,
                 unanswered=[rid for rid in run.sent if rid not in run.received]))
            for k,p in run.pages.items():
                if not p.is_closed() and p.locator('#world').is_visible():
                    ui.shot(p,'failure-'+k)
            raise
        finally:
            browser.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename.startswith(str(ROOT)):
                print(Path(frame.filename).name,frame.lineno,frame.name)
        raise SystemExit(type(exc).__name__) from None
