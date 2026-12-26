"""Three fresh Chrome contexts. Controls drive play, probes only check boundaries."""
import json
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.e2e.combat import browser as battle
from tests.e2e.windows import station

world, ui = battle.world, battle.ui
ART = ROOT / 'var/s7/social'
ART.mkdir(parents=True, exist_ok=True)
ui.ART = ART


def player(browser, i):
    p = world.page(browser)
    p.on('dialog', lambda d: d.accept())
    assert ui.login(p, chr(65+i)) == []
    cid = ui.create(p, i)
    world.enter(p, ui.NAMES[i], cid)
    p.locator('#social-toggle').wait_for()
    return p, cid


def panel(p, tab='chat'):
    if not p.locator('#chat-panel').is_visible():
        p.locator('#social-toggle').click()
    p.locator('#social-'+tab).click()


def submit(p, selector, status=200):
    with p.expect_response(ui.BASE+'/api/social') as r:
        p.locator(selector).click()
    assert r.value.status == status, (selector, r.value.status, r.value.json().get('code'))
    p.locator('#social-name:enabled').wait_for(state='attached')
    return r.value.request.post_data_json


def row(group, name):
    return f'#social-list [data-group="{group}"][data-name="{name}"]'


def add(a, b):
    panel(a, 'friends')
    a.locator('#social-name').fill(ui.NAMES[1])
    submit(a, '#social-request')
    panel(b, 'friends')
    submit(b, row('incoming', ui.NAMES[0])+' [data-action=accept]')
    for p, name in [(a, ui.NAMES[1]), (b, ui.NAMES[0])]:
        p.locator(row('friends', name)).filter(has_text='在线').wait_for()


def send(p, channel, text, target='', status=200):
    panel(p)
    p.locator('#social-channel').select_option(channel)
    if target:
        p.locator('#chat-recipient').fill(target)
    p.locator('#chat-text').fill(text)
    return submit(p, '#chat-send', status)


def seen(p, text):
    panel(p)
    line = p.locator('#chat-messages p').filter(has_text=text)
    line.wait_for()
    assert line.count() == 1


def probe(p, path, fields, expected=200):
    api = p.context.request
    headers = {'Origin': ui.BASE, 'X-CSRF-Token': api.get(ui.BASE+'/api/config').json()['csrf']}
    answer = api.post(ui.BASE+'/api/'+path, headers=headers, data=fields)
    assert answer.status == expected, (path, answer.status)
    return answer.json()


def view(p, before=''):
    state = p.context.request.get(ui.BASE+'/api/state').json()
    fields = {k:state[k] for k in ('epoch','entry_generation')}
    return probe(p, 'social/view', dict(fields, before=before))


def travel(p, zone):
    if p.locator('#chat-panel').is_visible():
        p.locator('#social-close').click()
    station(p)
    p.locator('#travel-list').select_option(zone)
    battle.command(p, 'travel-submit')
    world.wait(p, map=zone, moving='false')
    p.locator('#social-toggle').wait_for()


def run(browser):
    pairs = [player(browser, i) for i in range(3)]
    a,b,c = pages = [pair[0] for pair in pairs]
    an,bn,_ = ui.NAMES[:3]
    marker = secrets.token_hex(6)
    private = ['密语'+marker, '异地'+marker, '留言'+marker, '回信'+marker]
    hidden = '离场'+marker
    packets = []
    stream = c.context.new_cdp_session(c)
    stream.send('Network.enable')
    stream.on('Network.eventSourceMessageReceived', lambda e:packets.append(e['data']))
    world.reset(c)
    world.wait(c, peers=2)
    panel(b,'friends')
    submit(b,'#social-privacy')
    send(a,'private','陌生'+marker,bn,403)
    add(a,b)
    body = send(a,'private',private[0],bn)
    probe(a,'social',body)
    assert probe(a,'social',dict(body,text='改'),409)['code']=='ID_CONFLICT'
    seen(b,private[0])
    send(b,'private',private[3],an)
    seen(a,private[3])
    panel(b,'friends')
    submit(b,row('friends',an)+' [data-action=block]')
    send(a,'private','屏蔽'+marker,bn,403)
    submit(b,row('blocked',an)+' [data-action=unblock]')
    add(a,b)
    world.record('friends, consent, private replay and block')
    send(a,'nearby','同场'+marker)
    seen(c,'同场'+marker)
    c.locator('#social-close').click()
    battle.command(c,'grant-gold')
    travel(c,'130')
    world.wait(c,peers=0)
    send(a,'nearby',hidden)
    send(b,'world','广播'+marker)
    seen(c,'广播'+marker)
    assert not view(c)['nearby']
    state = world.reset(c)
    assert an not in json.dumps(state,ensure_ascii=False) and bn not in json.dumps(state,ensure_ascii=False)
    for channel in ('team','guild','announcement'):
        probe(c,'social',dict(action='send',request_id=secrets.token_hex(8),text='无权',channel=channel,
                              epoch=state['epoch'],entry_generation=state['entry_generation']),403)
    probe(c,'social/view',dict(epoch=state['epoch'],entry_generation=state['entry_generation'],character_id=pairs[0][1]),400)
    a.locator('#social-close').click()
    battle.command(a,'grant-gold')
    travel(a,'111')
    assert probe(a,'social',body,409)['code']=='STALE_ENTRY'
    send(a,'private',private[1],bn)
    seen(b,private[1])
    ui.logout(b)
    panel(a,'friends')
    a.locator(row('friends',bn)).filter(has_text='离线').wait_for()
    send(a,'private',private[2],bn)
    assert ui.login(b,'B')[0]['id']==pairs[1][1]
    world.enter(b,bn,pairs[1][1])
    seen(b,private[2])
    world.offline(c,1500)
    travel(c,'057')
    world.wait(c,peers=1)
    seen(c,'广播'+marker)
    def isolated():
        source = [c.content(),*packets]
        for page in (view(c),view(c,'9223372036854775807')):
            source.append(json.dumps(page,ensure_ascii=False))
        assert all(word not in part for part in source for word in private+[hidden])
    isolated()
    assert packets
    submit(b,'#social-clear')
    assert not view(b)['messages']
    seen(a,private[2])
    msgs = view(a)['messages']
    ids = [int(m['id']) for m in msgs]
    assert ids==sorted(set(ids))
    assert all(int(m['id'])<ids[-1] for m in view(a,str(ids[-1]))['messages'])
    world.record('scope, third party, history, disconnect, personal clear', frames=len(packets))
    subprocess.run(['server/s1','restart','e2e'],check=True,timeout=120)
    for i,p in enumerate(pages):
        assert p.context.request.get(ui.BASE+'/api/state').status==401
        p.reload()
        ui.phase(p,'offline')
        assert all(word not in p.content() for word in private)
        assert ui.login(p,chr(65+i))[0]['id']==pairs[i][1]
        world.enter(p,ui.NAMES[i],pairs[i][1],['111','057','057'][i])
    seen(a,private[2])
    assert view(a)['friends'][0]['online']
    assert not view(b)['messages'] and view(b)['deny_strangers']
    isolated()
    for p in pages:
        ui.logout(p)
    assert not ui.errors and not ui.paths['/live-connection.js'],ui.errors
    world.record('restart, leases, identity, history, permissions')
    (ART/'report.json').write_text(json.dumps(dict(browser=browser.version,accounts=3,
        sse_frames=len(packets),events=world.events),indent=2)+'\n')


if __name__=='__main__':
    world.main(run)
