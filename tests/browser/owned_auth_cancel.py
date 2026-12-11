"""Cancel-only proof for root-owned authentication attempts; no transport.

Reuses the original T1033 authentication protocol validation. Selection/adoption
continues to use that original stricter validator, without any fallback here.
The gateway stops after six failed attempts; this verifier has the same bound.
"""
from copy import deepcopy


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def cancel_boundary(initial, current, requests, rows):
    """Prove only cancellation of an owned, world-free selecting connection.

    Earlier close observations may be missing: this never authorizes selecting
    a character, adopting a game session, or claiming those closes completed.
    Input rows must come from the existing bounded, redacted auth journal reader.
    """
    from collections import Counter
    require(len(requests) == 1 and requests[0]['path'] == '/api/login'
            and requests[0]['body'] == {'select_character': True}
            and requests[0].get('http_status') == 200, 'One owned login and no selection/business dispatch required')
    require(initial['mode'] == 'standalone' and initial['phase'] == 'offline'
            and initial['world'] is None and initial['pending'] is None
            and initial['ready'] is False and initial['connected'] is False
            and initial['latest'] == [] and initial['transport']['zone_connections'] == 0,
            'Owned initial offline boundary required')
    require(type(initial['epoch']) is int and type(initial['retry']) is int
            and type(current['retry']) is int, 'Integer authentication identities required')
    first, retry = initial['epoch']+1, initial['retry']
    last = current['epoch']; count = last-first+1
    require(type(last) is int and 1 <= count <= 6
            and current['retry'] == retry+count-1, 'Authentication epoch/retry chain exceeds bound')
    require(current['mode'] == 'standalone' and current['phase'] == 'selecting' and current['connected'] is True
            and not current['ready'] and current['world'] is None and current['pending'] is None
            and current['latest'] == [], 'Cleanup/adoption is limited to a world-free selecting session')
    transport = current['transport']; selection = current['character_selection']
    require(transport['manager_login_result'] == 1 and transport['zone_connections'] == 0
            and transport['zone_port'] is None and transport['handoffs'] == []
            and selection['epoch'] == last and selection['status'] == 'waiting'
            and type(selection['selection_id']) is int and selection['selection_id'] > 0, 'Exact authenticated no-zone selection required')
    require(rows and rows[-1]['id'] == current['last_event_id']
            and all(first <= row['epoch'] <= last for row in rows), 'Old or unrelated epoch in current journal tail')
    allowed = {'phase', 'protocol', 'login_status', 'character_selection',
               'starter_reward', 'storage_session', 'shop_session',
               'pet_revive_service', 'pet_synthesis_service'}
    require(all(row['type'] in allowed and type(row['id']) is int
                and type(row['epoch']) is int
                and initial['last_event_id'] < row['id'] <= current['last_event_id']
                and initial['bridge_ms'] <= row['bridge_ms'] <= current['bridge_ms'] for row in rows)
            and all(a['id'] < b['id'] and a['bridge_ms'] <= b['bridge_ms']
                    and a['epoch'] <= b['epoch'] for a, b in zip(rows, rows[1:])),
            'Ordered bounded redacted authentication events required')
    rejects = timeouts = 0
    safe = [row for row in rows if row['type'] in ('phase','protocol','login_status','character_selection')]
    for epoch in range(first, last+1):
        part = [row for row in safe if row['epoch'] == epoch]
        phases = [row for row in part if row['type'] == 'phase']
        statuses = [row for row in part if row['type'] == 'login_status']
        require(len(statuses) == 1 and statuses[0]['stage'] == 'manager_auth'
                and statuses[0]['shape'] == 'valid' and type(statuses[0]['result']) is int
                and statuses[0]['result'] in (0,1), 'One original valid manager0/1 result required')
        result = statuses[0]['result']; base_retry = retry+epoch-first
        expected = [('login',base_retry), ('characters',base_retry)]
        if result == 1:
            expected.append(('selecting',base_retry))
        if epoch < last:
            expected.append(('reconnecting',base_retry+1))
            reason = 'LoginRejected' if result == 0 else 'TimeoutError'
            require(phases and phases[-1].get('reason') == reason
                    and phases[-1].get('attempt') == epoch-first+1, 'Original bounded authentication failure reason missing')
            if result == 0:
                rejects += 1
            else:
                timeouts += 1
        else:
            require(result == 1, 'Current manager authentication not successful')
        require([(row['phase'],row['retry']) for row in phases] == expected, 'Unexpected authentication phase chain')
        protocol = [row for row in part if row['type'] == 'protocol']
        counts = Counter((row['role'],row['direction'],row['opcode']) for row in protocol)
        required = {('login','send',10):1, ('login','receive',11):1,
                    ('login','send',21):1, ('login','receive',22):1,
                    ('login','send',27):1, ('login','receive',28):1,
                    ('manager','send',0):1, ('manager','receive',0):1}
        if result == 1:
            required.update({('manager','send',2):1, ('manager','receive',2):1})
        optional = {('manager','receive',7), ('manager','receive',9)}
        require(all(counts[key] == value for key,value in required.items())
                and all(key in required or key in optional and value == 1 for key,value in counts.items()),
                'Only original login/manager authentication protocol allowed; no zone/business')
        auth_receive = next(row for row in protocol if (row['role'],row['direction'],row['opcode']) == ('manager','receive',0))
        require(auth_receive['bytes'] == 2 and auth_receive['id'] < statuses[0]['id']
                and phases[0]['id'] < protocol[0]['id'] and phases[1]['id'] < auth_receive['id'], 'Original manager result ordering differs')
        if result == 1:
            request_list = next(row for row in protocol if (row['role'],row['direction'],row['opcode']) == ('manager','send',2))
            receive_list = next(row for row in protocol if (row['role'],row['direction'],row['opcode']) == ('manager','receive',2))
            require(statuses[0]['id'] < request_list['id'] < receive_list['id'] < phases[2]['id'], 'Original authenticated roster sequence differs')
        if epoch < last:
            require(statuses[0]['id'] < phases[-1]['id'], 'Failure precedes original authentication result')
        if epoch == last:
            require(current['packet_counts'] == {f'{role}:{direction}:{opcode}':n for (role,direction,opcode),n in counts.items()},
                    'Current packet counts differ from full original authentication tail')
            selections = [row['selection'] for row in part if row['type'] == 'character_selection']
            require(selections and selections[-1] == {key:selection[key] for key in ('epoch','selection_id','status')}, 'Original current selection boundary missing')
    previous = initial['transport']['last_close'] if count == 1 else dict(epoch=last-1,complete=True,roles=['login','manager'])
    require(transport['last_close'] == previous, 'Current previous-close identity differs')
    return dict(context=dict(epoch=last,retry=current['retry'],last_close=deepcopy(previous)),
                selection_id=selection['selection_id'],cleanup_only=True,character_selection_authorized=False,
                earlier_close_observations_complete=False,
                manager_rejections=rejects,authentication_timeouts=timeouts,events=deepcopy(safe))

