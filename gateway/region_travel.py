"""Bind six free NPC directions to verified scripts, menu history and map entry."""
from dataclasses import dataclass, field
import hashlib

from movement_guard import reported_near


@dataclass(frozen=True)
class Direction:
    source: str
    resource: int
    npc_cell: tuple
    destination: str
    bounds: tuple  # x_min, x_max, y_min, y_max, inclusive
    candidate: int  # Never an authorization on its own.
    layer: int = field(default=254, init=False)
    write_enabled: bool = field(default=False, init=False)


# Independent forward and return records. 183 and 184 share geometry and names.
DIRECTIONS = (
    Direction('057', 355, (159, 104), '183', (198, 205, 122, 132), 2),
    Direction('057', 355, (159, 104), '184', (198, 205, 122, 132), 3),
    Direction('183', 356, (206, 126), '057', (88, 94, 107, 113), 2),
    Direction('184', 357, (206, 126), '057', (88, 94, 107, 113), 2),
    Direction('059', 218, (160, 69), '115', (57, 69, 54, 67), 22),
    Direction('115', 254, (148, 119), '059', (140, 147, 137, 144), 12),
)


def direction(source, resource, destination):
    """Return a static direction even if the client has not imported its assets."""
    if type(source) is str and type(resource) is int and type(destination) is str:
        for d in DIRECTIONS:
            if (d.source, d.resource, d.destination) == (source, resource, destination):
                return d
    raise ValueError('没有对应的传送方向记录')


@dataclass(frozen=True)
class MenuObservation:
    route: Direction
    epoch: int
    entry_generation: int
    npc_key: str
    npc_generation: int
    revision: int
    level: int
    # Local evidence only. Do not publish a character, dialog or connection.
    _character: tuple = field(repr=False)
    _context: tuple = field(repr=False)


def _integer(value, low=1, high=2**53-1):
    return type(value) is int and low <= value <= high


def _cell(cell):
    return type(cell) is list and len(cell) == 2 and all(_integer(n, 0, 255) for n in cell)


def _character(bridge):
    if (bridge.ready is not True or bridge.loaded is not True or bridge.phase != 'online'
            or bridge.client is None or bridge.client.zone is None or type(bridge.world) is not dict
            or not _integer(bridge.epoch) or not _integer(bridge.entry_generation)):
        raise ValueError('入图尚未完成')
    selected = bridge.client.character
    player = bridge.world.get('player')
    collision = bridge.world.get('map_collision')
    if (type(collision) is not dict or collision.get('status') != 'active'
            or collision.get('map') != bridge.world.get('map')
            or not _integer(collision.get('revision'), 0)
            or not _integer(collision.get('epoch')) or collision['epoch'] != bridge.epoch
            or not _integer(collision.get('entry_generation'))
            or collision['entry_generation'] != bridge.entry_generation):
        raise ValueError('当前地图碰撞投影未确认')
    if (type(player) is not dict or type(selected) is not dict
            or not _integer(selected.get('slot'), 0, 2)
            or not _integer(player.get('entity_id'), 0, 8191)
            or type(player.get('name')) is not str or not player['name']
            or not _integer(player.get('type'), 0, 255)
            or not _integer(selected.get('type'), 0, 255)
            or selected.get('name') != player['name'] or selected['type'] != player['type']):
        raise ValueError('选角身份不符')
    return selected['slot'], player['name'], player['type']


def _contact(bridge, d, npc_key, npc_generation):
    character = _character(bridge)
    world = bridge.world
    entity = world['entities'].get(npc_key) if type(npc_key) is str else None
    if (type(entity) is not dict or not _integer(entity.get('id'), 0, 63)
            or npc_key != f"5:{entity['id']}" or entity.get('key') != npc_key
            or not _integer(entity.get('kind'), 5, 5)
            or not _integer(entity.get('resource'), d.resource, d.resource)
            or not _integer(npc_generation) or not _integer(entity.get('entry_generation'))
            or entity['entry_generation'] != npc_generation
            or not _cell(entity.get('cell')) or tuple(entity['cell']) != d.npc_cell):
        raise ValueError('当前 NPC 身份或出生位置不符')
    p = world['player']
    motion = bridge.latest.get(0)
    if (not _integer(p.get('level'), 1, 1000) or not _integer(p.get('hp'), 1, 65535)
            or not _integer(p.get('status', 0), 0, 0)
            or bridge.pending is not None or bridge.inventory_intent is not None
            or world['pickup_pending'] or world['combat']['target'] is not None
            or bridge.motion_proof is not True or bridge.motion_attack_tainted is not False
            or type(motion) is not dict or motion.get('position_valid') is not True
            or motion.get('position_requires_resync', False) is not False
            or not _cell(motion.get('cell')) or not _cell(motion.get('target'))
            or (bridge.width, bridge.height) != (256, 256)
            or not isinstance(bridge.flags, (bytes, bytearray)) or len(bridge.flags) != 65536
            or not reported_near(motion, d.npc_cell, 16, bridge.flags, bridge.width, bridge.height)):
        raise ValueError('请先停战并靠近传送人，等待位置确认')
    return (id(bridge.client), id(bridge.client.zone), id(world), id(entity), id(bridge.dialog_session),
            p['entity_id'], world['map_collision']['revision'], tuple(motion['cell']),
            tuple(motion['target']), motion.get('received_ms'), character, p['level'],
            bridge.epoch, bridge.entry_generation, npc_generation)


def menu_plan(bridge, *, npc_key, expected_resource, npc_generation, destination, revision):
    """Observe a candidate without consuming or authorizing its option."""
    world = bridge.world
    d = direction(world.get('map'), expected_resource, destination)
    contact = _contact(bridge, d, npc_key, npc_generation)
    entity = world['entities'][npc_key]
    flow = bridge.dialog_session
    dialog = flow.dialog
    if (flow.uncertain is not False or flow.pending is not None or type(dialog) is not dict
            or not _integer(revision) or not _integer(flow.revision) or not _integer(dialog.get('revision'))
            or revision != flow.revision or revision != dialog['revision']
            or not _integer(dialog.get('npc'), entity['id'], entity['id'])
            or not _integer(dialog.get('resource'), d.resource, d.resource)
            or type(dialog.get('request_id')) is not str):
        raise ValueError('对话未确认或版本不符')
    prior = flow.requests.get(dialog['request_id'])
    items, options = dialog.get('items'), dialog.get('options')
    if (type(prior) is not dict or prior.get('status') != 'received'
            or not _integer(prior.get('npc'), entity['id'], entity['id'])
            or not _integer(prior.get('resource'), d.resource, d.resource)
            or type(items) is not list or not items or type(options) is not list
            or items[1:] != options or dialog.get('text_encoding_valid') is not True
            or any(type(i) is not dict or not _integer(i.get('id'), 0, 65535)
                   or i.get('text_encoding_valid') is not True
                   or type(i.get('text')) is not str for i in items)
            or any(not _integer(i.get('id'), 1, 65535) or not i['text'].strip() for i in options)
            or len({i['id'] for i in options}) != len(options)
            or not any(i['id'] == d.candidate for i in options)):
        raise ValueError('缺少唯一有效的候选菜单项')
    context = contact + (dialog['request_id'], tuple((i['id'], i['text']) for i in items))
    return MenuObservation(d, bridge.epoch, bridge.entry_generation, npc_key, npc_generation,
                           revision, world['player']['level'], _character(bridge), context)


def menu_current(bridge, observation):
    """Does this *observation* still hold? A match grants no permission."""
    if type(observation) is not MenuObservation:
        return False
    try:
        return observation == menu_plan(
            bridge, npc_key=observation.npc_key, expected_resource=observation.route.resource,
            npc_generation=observation.npc_generation, destination=observation.route.destination,
            revision=observation.revision)
    except ValueError:
        return False


def arrival_matches(bridge, observation):
    """Compare the next complete transition with a candidate; no attribution.

    A new zone connection and entity id can be legitimate. Neither location
    nor this check identifies the triggering request or proves any payment.
    """
    if type(observation) is not MenuObservation:
        return False
    try:
        character = _character(bridge)
    except ValueError:
        return False
    t, d = bridge.transition, observation.route
    if (type(t) is not dict or d not in DIRECTIONS or character != observation._character
            or id(bridge.client) != observation._context[0]
            or bridge.epoch != observation.epoch + 1
            or bridge.entry_generation != observation.entry_generation + 1
            or t.get('from_map') != d.source or t.get('to_map') != d.destination
            or not _integer(t.get('epoch')) or t['epoch'] != bridge.epoch or not _integer(t.get('previous_epoch'))
            or t['previous_epoch'] != observation.epoch or type(t.get('completed_ms')) not in (int, float)
            or not 0 <= t['completed_ms'] < 2**53
            or bridge.world.get('map') != d.destination or not _cell(t.get('cell'))):
        return False
    left, right, top, bottom = d.bounds
    x, y = t['cell']
    return left <= x <= right and top <= y <= bottom

# Previous A6 choice -> digest of ordered A7 items including the body.
# Original 1707 D060 §1/2, D062 §1, D063 §1/2. No supplied destination codes.
_RETURN = '04ca65d4202cc2537d51522113f37ded40a23a037e657fc173869fd1b1596f06'
PAGES = {
    218: {1: '599632c51aa3456dd4c8ef824a3a7cb32315da8af2bcc6b503b46094d78fb1e6',
          2: '756ec50fc047ba588ba3c58ad1408c442d9d2e6dfa1d91a4513f734bd6edd619',
          12: '9e92414116f1838cb5df2d64066972049398f4cf8e1014ccf2ad20b3b6fc22f4'},
    254: {1: '659398214a265e475d8e75bffb5279effa4addffee397f2191b0b775626aef5f',
          2: '683ffe7eb5a4962a046bf76b9bad1dd499c07d24ab1d7ad7153ff5fbebed7fcb'},
    355: {1: '736563c7469a59f810e5cb8e8900f628d5ebf4f3b08cccf2de2eb4d802a1006a'},
    356: {1: _RETURN}, 357: {1: _RETURN},
}
CHOICES = {218: (2, 12, 13, 22), 254: (2, 12), 355: (2, 3), 356: (2,), 357: (2,)}


@dataclass(frozen=True)
class TravelGuard:
    route: Direction
    npc_key: str
    generation: int
    choice: int
    revision: int
    contact: tuple = field(repr=False)
    observation: MenuObservation | None = None

    def current(self, bridge, request_id):
        flow = bridge.dialog_session
        pending = flow.pending
        if (not pending or pending['request_id'] != request_id or pending['closed']
                or pending['choice'] != self.choice or pending['resource'] != self.route.resource
                or pending['status'] != 'pending' or flow.uncertain or flow.revision != self.revision
                or getattr(flow, 'travel_binding', None) != (request_id, self.contact)):
            return False
        try:
            return self.contact == _contact(bridge, self.route, self.npc_key, self.generation)
        except (AttributeError, KeyError, TypeError, ValueError):
            return False


def prepare_travel(bridge, entity, generation, choice, revision):
    """Check before consuming the A7. Recheck live context under the send lock."""
    resource = entity['resource']
    if resource not in PAGES:
        return None
    flow = bridge.dialog_session
    routes = [d for d in DIRECTIONS if d.resource == resource and d.source == bridge.world['map']]
    if not routes or not _integer(generation) or entity.get('entry_generation') != generation:
        raise ValueError('传送人已经变化，请重新选择')
    key = entity['key']
    route = next((d for d in routes if d.candidate == choice), routes[0])
    contact = _contact(bridge, route, key, generation)
    observation = None
    if choice != 1:
        dialog = flow.dialog
        if (choice not in CHOICES[resource] or not dialog or flow.revision != revision
                or dialog['resource'] != resource or dialog['npc'] != entity['id']
                or getattr(flow, 'travel_binding', None) != (dialog['request_id'], contact)):
            raise ValueError('传送对话已变化，请重新打开')
        prior = flow.requests[dialog['request_id']]
        items = dialog['items']
        ordered = tuple((i['id'], i['text']) for i in items)
        if (prior['status'] != 'received' or items[1:] != dialog['options']
                or any(i.get('text_encoding_valid') is not True for i in items)
                or hashlib.sha256(repr(ordered).encode()).hexdigest() != PAGES[resource].get(prior['choice'])
                or sum(i['id'] == choice for i in items[1:]) != 1):
            raise ValueError('未核实的传送菜单，请关闭对话')
        if choice == route.candidate:
            level = bridge.world['player']['level']
            if resource == 355 and not (1 + 50*(choice-2) <= level <= 50*(choice-1)):
                raise ValueError('请选择当前等级对应的牧场')
            observation = menu_plan(bridge, npc_key=key, expected_resource=resource,
                                    npc_generation=generation, destination=route.destination, revision=revision)
    return TravelGuard(route, key, generation, choice, flow.revision, contact, observation)


def project_region_menu(bridge, entity):
    """Expose only choices that pass the same checks as selection at receipt."""
    flow = bridge.dialog_session
    dialog = flow.dialog
    if not dialog or dialog.get('resource') not in CHOICES:
        return
    dialog.pop('region_menu', None)
    if not entity or flow.pending or flow.uncertain:
        return
    resource = dialog['resource']
    generation = entity.get('entry_generation')
    if entity.get('resource') != resource or not _integer(generation):
        return
    choices = []
    for choice in CHOICES[resource]:
        if not any(o.get('id') == choice for o in dialog['options']):
            continue
        try:
            prepare_travel(bridge, entity, generation, choice, dialog['revision'])
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        choices.append(choice)
    if choices:
        dialog['region_menu'] = dict(map=bridge.world['map'], level=bridge.world['player']['level'],
                                     generation=generation, choices=choices)
