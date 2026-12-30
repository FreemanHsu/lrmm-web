"""Check the actual UI action and receipt when a patrol settles a hit first."""


def field_order(p, control, expected, valid):
    from tests.e2e.combat import browser as battle
    return checked_order(p, battle, control, expected, valid)


def checked_order(p, battle, control, expected, valid):
    # A hit can settle between rendering an enabled button and clicking
    # it. Only a definitive rejection allows a new decision on fresh data.
    world, ui, command, record = battle.world, battle.ui, battle.command, battle.record
    zone = world.state(p)['map']
    requests, current = set(), 0
    for attempt in range(3):
        if attempt:
            assert world.state(p)['map']==zone and battle.health(p)[0]>0
            if not valid():
                record('stale cancelled',control=control,order=expected,retries=attempt-1)
                return None
        with p.expect_response(ui.BASE+'/api/game') as ack:
            result = command(p,control,None)
        reply = ack.value
        body = reply.request.post_data_json
        assert all(body.get(k)==v for k,v in expected.items())
        sent = body['asset_version']
        assert sent>=current and body['request_id'] and body['request_id'] not in requests
        requests.add(body['request_id'])
        if attempt:
            record('stale retry',control=control,order=expected,attempt=attempt,sent=sent)
        # A moving enemy may already have left reach. Return only this
        # rejection to the existing approach loop, without reissuing here.
        if control=='battle-attack' and result.get('code')=='INVALID_TARGET':
            assert reply.status==409 and result==dict(code='INVALID_TARGET',committed=False)
            return result
        if reply.status==200:
            assert not result.get('code') and result['request_id']==body['request_id']
            return result
        assert reply.status==409 and result==dict(code='STALE_ASSETS',committed=False), result
        state = p.context.request.get(ui.BASE+'/api/state')
        assert state.status==200
        current = state.json()['world']['game']['version']
        assert current > sent
        p.wait_for_function("v=>Number(document.querySelector('#battle-panel').dataset.version)>=v",
                            arg=current,timeout=6000)
        record('stale rejected',control=control,order=expected,sent=sent,current=current,**result)
    raise AssertionError(('three consecutive stale rejections',control,expected))


def field_attack(p, kind, instance=None):
    from tests.e2e.combat import browser as battle

    def submit(enemy):
        def selected():
            options = p.locator(f'#monster-list option[data-kind="{kind}"][value="{enemy}"]')
            return (options.count()==1 and p.locator('#monster-list').input_value()==enemy
                    and p.locator('#battle-attack').is_enabled())
        receipt = field_order(p, 'battle-attack', dict(action='attack',target=enemy), selected)
        assert receipt is not None, ('target changed after rejection', kind, enemy)
        return receipt

    return battle.attack(p, kind, instance, submit=submit)
