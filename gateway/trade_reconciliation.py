"""Read-only pair audit of two decoded trade-1 records and two fresh worlds.

No account, filesystem, transport, unlock or recovery calls. The caller must
establish same-exchange provenance and independent logins, as the 1707 server
does not give the two parties a common receipt serial.
"""
import hashlib
import json
import re

from gameplay import inventory_entry
from ordinary_pickup import strict_equal
from pet_revive_scroll import _inventory
from player_trade import ITEM_LIMITS, MAX_BALANCE, MAX_OFFER, number, plain, public_item, require


def receipt_path(journal, record):
    """Content-address a terminal trade-1 record without putting names in the path."""
    require(record['status'] in ('confirmed', 'cancelled', 'rejected'))
    # Same canonical JSON and trailing newline as AtomicJSONStore.
    data = json.dumps(record, sort_keys=True, allow_nan=False, separators=(',', ':')) + '\n'
    digest = hashlib.sha256(data.encode('ascii')).hexdigest()
    return journal.with_name(f'{journal.stem}-receipt-{digest}.json')


def _image(image):
    require(type(image) is dict and set(image) == {'gold', 'inventory'}
            and number(image['gold'], MAX_BALANCE))
    _inventory(image['inventory'])


def _offer(offer):
    require(type(offer) is dict and set(offer) == {'items', 'gold'}
            and number(offer['gold'], MAX_OFFER) and type(offer['items']) is list
            and len(offer['items']) <= 1 and all(plain(row) for row in offer['items']))


def _name(name):
    return type(name) is str and name.isprintable() and 1 <= len(name.encode('gb18030')) <= 12


def _validate(record):
    # Stay independent of the session module, which imports the network client.
    require(type(record) is dict and set(record) == {
        'version', 'owner', 'peer', 'entry', 'epoch', 'request_id', 'before',
        'mine', 'theirs', 'slot', 'status', 'after'})
    require(record['version'] == 'trade-1' and _name(record['owner'])
            and number(record['entry']) and number(record['epoch'])
            and type(record['request_id']) is str
            and re.fullmatch('[a-zA-Z0-9_-]{1,80}', record['request_id'])
            and record['status'] in ('confirmed', 'rejected', 'cancelled', 'unconfirmed')
            and (record['after'] is None) == (record['status'] == 'unconfirmed'))
    peer = record['peer']
    require(type(peer) is dict and set(peer) == {'key', 'name', 'entry_generation'}
            and _name(peer['name']) and number(peer['entry_generation'], minimum=1)
            and type(peer['key']) is str and re.fullmatch('3:(0|[1-9][0-9]{0,3})', peer['key'])
            and int(peer['key'][2:]) <= 1023)
    _image(record['before'])
    if record['after'] is not None:
        _image(record['after'])
    _offer(record['mine'])
    _offer(record['theirs'])
    require(number(record['slot'], 79) if record['mine']['items'] else record['slot'] is None)


def _reentry(world):
    require(type(world) is dict and world.get('pets_snapshot_complete') is True)
    player = world['player']
    require(type(player) is dict and _name(player['name']))
    image = dict(inventory=world['inventory'], gold=player['gold'])
    _image(image)
    # 68 is also the completion barrier for the owner's pet snapshot.
    if 'initial_sections' in world:
        section = world['initial_sections']['0x68']
        require(type(section) is dict and number(section['bytes'], 2 + 95 * 13, 2)
                and type(section['payload_hex']) is str
                and len(section['payload_hex']) == section['bytes'] * 2)
        raw = bytes.fromhex(section['payload_hex'])
        require(len(raw) == section['bytes'])
        fresh = strict_equal(inventory_entry(b'\x68' + raw), image['inventory'])
    else:
        fresh = None
    return image, fresh


def _debit(record):
    """Deduct precisely the agreed source on a scratch mapping, never an input row."""
    mine, theirs = record['mine'], record['theirs']
    before = record['before']
    require(mine['gold'] <= before['gold']
            and before['gold'] - mine['gold'] + theirs['gold'] <= MAX_BALANCE)
    pocket = before['inventory']['pocket'].copy()
    if theirs['items']:
        received = theirs['items'][0]
        limit = ITEM_LIMITS[received['item']]
        require(len(pocket) < 80)
        if limit > 1:
            same = [public_item(row) for row in pocket.values() if row['item'] == received['item']]
            require(all(map(plain, same))
                    and sum(row['count'] for row in same) + received['count'] <= limit)
    if mine['items']:
        offer, slot = mine['items'][0], str(record['slot'])
        source = pocket.get(slot)
        require(source and plain(public_item(source)) and offer['count'] <= source['count']
                and source == dict(offer, slot=record['slot'], count=source['count']))
        remaining = source['count'] - offer['count']
        if remaining:
            pocket[slot] = dict(source, count=remaining)
        else:
            del pocket[slot]
    return pocket


def _changed(a, b):
    return [k for k in a.keys() | b.keys() if a.get(k) != b.get(k)]


def _credit_matches(debited, current, incoming):
    changed = _changed(debited, current)
    if not incoming:
        return not changed
    if len(changed) != 1:
        return False
    key = changed[0]
    expected = dict(incoming[0], slot=int(key))
    if key in debited:
        prior = debited[key]
        if (ITEM_LIMITS[expected['item']] == 1
                or prior != dict(expected, count=prior['count'])):
            return False
        expected['count'] += prior['count']
    return (expected['count'] <= ITEM_LIMITS[expected['item']]
            and current.get(key) == expected)


def _side(record, image, fresh):
    before = record['before']
    old, new = before['inventory'], image['inventory']
    gold_delta = image['gold'] - before['gold']
    residual = gold_delta + record['mine']['gold'] - record['theirs']['gold']
    equipment = len(_changed(old['equipment'], new['equipment']))
    pocket = _credit_matches(_debit(record), new['pocket'], record['theirs']['items'])
    return dict(gold_delta=gold_delta, gold_difference_vs_offer=residual,
                pocket_changes=len(_changed(old['pocket'], new['pocket'])),
                equipment_changes=equipment, pocket_matches_offer=pocket,
                matches_offer=pocket and not equipment and residual == 0,
                matches_before=strict_equal(image, before),
                matches_after=None if record['after'] is None else strict_equal(image, record['after']),
                matches_entry_inventory=fresh)


def reconcile_trade(a_record, b_record, a_world, b_world, *, independent_reentry=False):
    """Return only fixed classifications, booleans and signed counts, never an action."""
    if independent_reentry is not True:
        return dict(status='unknown', reason='reentry_not_attested')
    try:
        for record in (a_record, b_record):
            _validate(record)
        a, b = _reentry(a_world), _reentry(b_world)
    except (KeyError, ValueError, TypeError):
        return dict(status='unknown', reason='missing_or_invalid_evidence')
    if (a_record['owner'] == b_record['owner']
            or a_record['owner'] != b_record['peer']['name']
            or b_record['owner'] != a_record['peer']['name']
            or a_world['player']['name'] != a_record['owner']
            or b_world['player']['name'] != b_record['owner']):
        return dict(status='conflict', reason='identity_mismatch')
    x, y = a_record['mine'], b_record['mine']
    if not strict_equal(x, b_record['theirs']) or not strict_equal(y, a_record['theirs']):
        return dict(status='conflict', reason='offer_mismatch')
    if (not any((x['items'], y['items'], x['gold'], y['gold']))
            or x['items'] and y['items'] and x['items'][0]['item'] == y['items'][0]['item']):
        return dict(status='unknown', reason='unsupported_exchange')
    try:
        sides = [_side(a_record, *a), _side(b_record, *b)]
    except ValueError:
        return dict(status='conflict', reason='source_or_capacity_mismatch')
    report = dict(sides=sides, net_gold_loss=-sum(s['gold_delta'] for s in sides))
    settled = all(s['matches_offer'] for s in sides)
    unchanged = all(s['matches_before'] for s in sides)
    statuses = {a_record['status'], b_record['status']}
    if any(s['matches_entry_inventory'] is False or s['matches_after'] is False for s in sides):
        return dict(report, status='conflict', reason='snapshot_mismatch')
    if (not (settled or unchanged) or 'confirmed' in statuses and not settled
            or statuses.intersection(('rejected', 'cancelled')) and not unchanged
            or len(statuses - {'unconfirmed'}) > 1):
        return dict(report, status='conflict', reason='outcome_mismatch')
    if 'unconfirmed' in statuses:
        return dict(report, status='unknown', reason='incomplete_receipts')
    if statuses == {'confirmed'}:
        return dict(report, status='confirmed', reason='both_receipts_match')
    return dict(report, status='unchanged', reason='both_preimages_match')
